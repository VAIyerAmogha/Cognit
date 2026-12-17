"""Process-wide admission for Groq attempts, keyed by provider model ID."""

import asyncio
import math
import re
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from threading import Lock

from core.config import GroqLimits


class CapacityError(ValueError):
    """The estimated request cannot fit within the model's capacity."""


class DailyQuotaError(RuntimeError):
    """The model has insufficient daily capacity for another attempt."""


_DURATION = re.compile(r"(\d+(?:\.\d+)?)(ms|h|m|s)")
_SECONDS = {"ms": 0.001, "s": 1, "m": 60, "h": 3600}


def reset_seconds(value: str | None) -> float | None:
    if not value:
        return None
    parts = _DURATION.findall(value)
    if "".join(number + unit for number, unit in parts) != value:
        return None
    return sum(float(number) * _SECONDS[unit] for number, unit in parts)


def header_count(headers: Mapping[str, str], name: str) -> int | None:
    try:
        value = int(headers[name])
    except (KeyError, ValueError):
        return None
    return max(0, value)


@dataclass(eq=False, frozen=True)
class Reservation:
    model_id: str
    tokens: int
    day: int


@dataclass
class ModelBudget:
    limits: GroqLimits
    updated_at: float
    day: int
    requests: float = field(init=False)
    tokens: float = field(init=False)
    tpm: int = field(init=False)
    rpd: int = field(init=False)
    daily_requests: int = 0
    daily_tokens: int = 0
    provider_requests: int | None = None
    provider_requests_reset: float = 0
    blocked_until: float = 0
    pending: set[Reservation] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.requests = self.request_burst
        self.tpm = self.limits.tokens_per_minute
        self.rpd = self.limits.requests_per_day
        self.tokens = self.tpm

    @property
    def request_burst(self) -> int:
        return min(3, self.limits.requests_per_minute)

    def refresh(self, now: float, day: int) -> None:
        elapsed = now - self.updated_at
        self.requests = min(self.request_burst, self.requests + elapsed * self.limits.requests_per_minute / 60)
        self.tokens = min(self.tpm, self.tokens + elapsed * self.tpm / 60)
        self.updated_at = now
        if day != self.day:
            self.day = day
            self.daily_requests = self.daily_tokens = 0
        if now >= self.provider_requests_reset:
            self.provider_requests = None

    def check_daily(self, model_id: str, tokens: int) -> None:
        if self.daily_requests >= self.rpd or self.provider_requests == 0:
            raise DailyQuotaError(f"{model_id} daily request quota exhausted")
        if self.daily_tokens + tokens > self.limits.tokens_per_day:
            raise DailyQuotaError(f"{model_id} has insufficient daily tokens for a {tokens}-token attempt")

    def apply_headers(self, headers: Mapping[str, str], now: float) -> None:
        tpm = header_count(headers, "x-ratelimit-limit-tokens")
        rpd = header_count(headers, "x-ratelimit-limit-requests")
        if tpm:
            self.tpm = min(self.limits.tokens_per_minute, tpm)
            self.tokens = min(self.tokens, self.tpm)
        if rpd:
            self.rpd = min(self.limits.requests_per_day, rpd)
        remaining_tokens = header_count(headers, "x-ratelimit-remaining-tokens")
        if remaining_tokens is not None:
            reserved = sum(attempt.tokens for attempt in self.pending)
            # Late responses must not give back capacity observed or reserved by other workers.
            self.tokens = min(self.tokens, max(0, remaining_tokens - reserved))
        remaining_requests = header_count(headers, "x-ratelimit-remaining-requests")
        if remaining_requests is not None:
            available = max(0, remaining_requests - len(self.pending))
            if self.provider_requests is not None:
                available = min(available, self.provider_requests)
            self.provider_requests = available
            reset = reset_seconds(headers.get("x-ratelimit-reset-requests"))
            self.provider_requests_reset = now + (reset if reset is not None else 86_400)


def wake(future: asyncio.Future[None]) -> None:
    if not future.done():
        future.set_result(None)


class GroqLimiter:
    def __init__(
        self,
        limits: Mapping[str, GroqLimits],
        max_concurrency: int,
        *,
        monotonic: Callable[[], float] = time.monotonic,
        wall_time: Callable[[], float] = time.time,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.limits = limits
        self.max_concurrency = max_concurrency
        self.clock = monotonic
        self.wall_time = wall_time
        self.sleep = sleep
        self.lock = Lock()
        self.models: dict[str, ModelBudget] = {}
        self.active = 0
        self.waiters: set[asyncio.Future[None]] = set()

    def day(self) -> int:
        return math.floor(self.wall_time() / 86_400)

    async def reserve(self, model_id: str, tokens: int) -> Reservation:
        while True:
            waiter = None
            with self.lock:
                now, day = self.clock(), self.day()
                if model_id not in self.models:
                    self.models[model_id] = ModelBudget(self.limits.get(model_id, GroqLimits()), now, day)
                budget = self.models[model_id]
                budget.refresh(now, day)
                if tokens > budget.tpm:
                    raise CapacityError(f"{model_id} estimated {tokens} tokens exceeds its {budget.tpm} TPM capacity")
                budget.check_daily(model_id, tokens)
                delay = max(
                    budget.blocked_until - now,
                    (1 - budget.requests) * 60 / budget.limits.requests_per_minute,
                    (tokens - budget.tokens) * 60 / budget.tpm,
                )
                if delay <= 1e-8:
                    if self.active < self.max_concurrency:
                        reservation = Reservation(model_id, tokens, day)
                        budget.pending.add(reservation)
                        budget.requests -= 1
                        budget.tokens -= tokens
                        budget.daily_requests += 1
                        budget.daily_tokens += tokens
                        if budget.provider_requests is not None:
                            budget.provider_requests -= 1
                        self.active += 1
                        return reservation
                    waiter = asyncio.get_running_loop().create_future()
                    self.waiters.add(waiter)
            if waiter is None:
                await self.sleep(delay)
            else:
                try:
                    await waiter
                finally:
                    with self.lock:
                        self.waiters.discard(waiter)

    def finish(
        self,
        reservation: Reservation,
        *,
        actual_tokens: int | None,
        headers: Mapping[str, str],
        cooldown: float = 0,
        rate_limited: bool = False,
    ) -> None:
        with self.lock:
            now = self.clock()
            budget = self.models[reservation.model_id]
            budget.refresh(now, self.day())
            budget.pending.remove(reservation)
            self.active -= 1
            if actual_tokens is not None:
                difference = reservation.tokens - actual_tokens
                budget.tokens = min(budget.tpm, budget.tokens + difference)
                if reservation.day == budget.day:
                    budget.daily_tokens += -difference
            budget.apply_headers(headers, now)
            if rate_limited:
                if not cooldown and header_count(headers, "x-ratelimit-remaining-tokens") == 0:
                    cooldown = reset_seconds(headers.get("x-ratelimit-reset-tokens")) or 0
                budget.blocked_until = max(budget.blocked_until, now + cooldown)
            for waiter in self.waiters:
                waiter.get_loop().call_soon_threadsafe(wake, waiter)
            self.waiters.clear()

    def check_retry(self, model_id: str, tokens: int) -> None:
        with self.lock:
            budget = self.models[model_id]
            budget.refresh(self.clock(), self.day())
            budget.check_daily(model_id, tokens)
