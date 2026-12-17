"""Shared Groq admission, retries, validated caching and usage accounting."""

import asyncio
import hashlib
import json
import logging
import math
from collections.abc import Callable, Mapping
from concurrent.futures import Future
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from threading import Lock
from typing import Any, Hashable, Literal, TypeVar

from groq import APIStatusError, AsyncGroq
from langsmith import traceable
from pydantic import BaseModel
from tenacity import AsyncRetrying, retry_if_exception, stop_after_attempt, wait_random_exponential

from core.config import configure_tracing, get_settings
from core.groq_limits import CapacityError, GroqLimiter
from core.models import Model, Size, select_model
from db.cache import LLMCache, LocalLLMCache, MongoLLMCache
from db.client import get_database
from db.records import LLMCacheEntry, LLMUsage

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)
UsageCallback = Callable[[dict[str, Any]], None]
_jitter = wait_random_exponential(multiplier=1, max=30)
_limiter: GroqLimiter | None = None
_limiter_lock = Lock()
_flights: dict[tuple[Hashable, str], Future[LLMCacheEntry]] = {}
_flights_lock = Lock()


class CacheMissError(LookupError):
    """A cache-only request had no matching entry."""


def get_limiter() -> GroqLimiter:
    global _limiter
    with _limiter_lock:
        if _limiter is None:
            settings = get_settings()
            _limiter = GroqLimiter(settings.groq_model_limits, settings.groq_max_concurrency)
        return _limiter


def retryable(exc: BaseException) -> bool:
    return isinstance(exc, APIStatusError) and (exc.status_code == 429 or 500 <= exc.status_code < 600)


def retry_after_seconds(headers: Mapping[str, str]) -> float:
    value = headers.get("retry-after")
    if not value:
        return 0
    try:
        seconds = float(value)
    except ValueError:
        try:
            seconds = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            return 0
    return max(0, seconds) if math.isfinite(seconds) else 0


def retry_wait(state: Any) -> float:
    exc = state.outcome.exception()
    delay = retry_after_seconds(exc.response.headers) if isinstance(exc, APIStatusError) else 0
    return max(float(_jitter(state)), delay)


def log_limits(headers: Mapping[str, str]) -> None:
    log.info("Groq rate limits: %s", {k: v for k, v in headers.items() if k.startswith("x-ratelimit-")})


def compact_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value: Any) -> str:
    return hashlib.sha256(compact_json(value).encode()).hexdigest()


def estimate_input(messages: list[dict[str, str]]) -> int:
    # Leave headroom for message framing and short prompts with a high punctuation ratio.
    return 32 + sum(12 + math.ceil(len(message["content"].encode()) / 4) for message in messages)


def usage_from_result(result: dict[str, Any], model: Model, estimated_input: int) -> LLMUsage:
    raw = result.get("usage") or {}
    reported = raw.get("prompt_tokens") is not None and raw.get("completion_tokens") is not None
    if reported:
        input_tokens = raw["prompt_tokens"]
        output_tokens = raw["completion_tokens"]
    else:
        input_tokens = estimated_input
        output_tokens = sum(
            math.ceil(len((choice["message"].get("content") or "").encode()) / 4)
            + math.ceil(len((choice["message"].get("reasoning") or "").encode()) / 4)
            for choice in result["choices"]
        )
    cached = min(input_tokens, (raw.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
    return LLMUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_input_tokens=cached,
        total_tokens=raw.get("total_tokens") or input_tokens + output_tokens,
        estimated_cost_usd=model.cost(input_tokens, output_tokens, cached),
        reported=reported,
    )


@traceable(
    process_inputs=lambda inputs: {k: v for k, v in inputs.items()
                                   if k not in {"client", "route", "estimated_input"}},
    run_type="llm", name="Groq", metadata={"ls_provider": "groq"},
)
async def _request(
    client: Any, route: Model, estimated_input: int, **kwargs: Any,
) -> dict[str, Any]:
    limiter = get_limiter()
    estimated_tokens = estimated_input + kwargs["max_completion_tokens"]
    async for attempt in AsyncRetrying(
        stop=stop_after_attempt(4), retry=retry_if_exception(retryable),
        wait=retry_wait, sleep=limiter.sleep, reraise=True,
    ):
        with attempt:
            reservation = await limiter.reserve(route.id, estimated_tokens)
            headers: Mapping[str, str] = {}
            actual_tokens = None
            try:
                try:
                    raw = await client.chat.completions.with_raw_response.create(**kwargs)
                except APIStatusError as exc:
                    headers = exc.response.headers
                    limiter.finish(reservation, actual_tokens=None, headers=headers,
                                   cooldown=retry_after_seconds(headers), rate_limited=exc.status_code == 429)
                    reservation = None
                    if exc.status_code == 413:
                        raise CapacityError(
                            f"Groq rejected {route.id} request as oversized (HTTP 413, "
                            f"local estimate {estimated_tokens} tokens)"
                        ) from exc
                    if retryable(exc):
                        limiter.check_retry(route.id, estimated_tokens)
                    raise
                headers = raw.headers
                parsed = await raw.parse()
                result = parsed.model_dump()
                usage = usage_from_result(result, route, estimated_input)
                if usage.reported:
                    actual_tokens = usage.total_tokens - usage.cached_input_tokens
                result["usage_metadata"] = usage.model_dump(include={"input_tokens", "output_tokens", "total_tokens"})
                result["cognit_usage"] = usage.model_dump()
                return result
            finally:
                if reservation is not None:
                    limiter.finish(reservation, actual_tokens=actual_tokens, headers=headers)
                log_limits(headers)
    raise RuntimeError("Groq retry loop ended unexpectedly")


def notify_usage(callback: UsageCallback | None, usage: LLMUsage, *, cache_hit: bool) -> None:
    if callback is None:
        return
    original = usage.model_dump()
    current = (
        {"input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0,
         "total_tokens": 0, "estimated_cost_usd": 0.0, "reported": False}
        if cache_hit else original
    )
    callback({**current, "cache_hit": cache_hit, "original_usage": original})


def validate_content(content: str, output_type: type[T] | None) -> T | str:
    if not isinstance(content, str) or not content.strip():
        raise ValueError("LLM response content is empty")
    return output_type.model_validate_json(content) if output_type else content


async def fetch(
    client: Any, model: Model, kwargs: dict[str, Any],
) -> dict[str, Any]:
    configure_tracing()
    estimated_input = estimate_input(kwargs["messages"])
    if isinstance(client, AsyncGroq):
        client = client.with_options(max_retries=0)
    if client is not None:
        return await _request(client, model, estimated_input, **kwargs)
    key = get_settings().groq_api_key
    if key is None:
        raise RuntimeError("GROQ_API_KEY is not set")
    async with AsyncGroq(api_key=key.get_secret_value(), max_retries=0, timeout=30) as owned:
        return await _request(owned, model, estimated_input, **kwargs)


def default_cache() -> LLMCache:
    settings = get_settings()
    if settings.mongodb_uri is not None:
        return MongoLLMCache(get_database())
    return LocalLLMCache(settings.local_cache_dir / "llm")


async def complete(
    messages: list[dict[str, str]], *,
    size: Size = "small",
    output_type: type[T] | None = None,
    as_of: date | None = None,
    client: Any = None,
    usage_callback: UsageCallback | None = None,
    prompt_version: str = "v1",
    temperature: float = 1.0,
    max_completion_tokens: int = 1024,
    reasoning_effort: Literal["low", "medium", "high"] | None = None,
    cache: LLMCache | None = None,
    cache_only: bool = False,
) -> T | str:
    """Return validated content. Cache hits report zero new tokens and estimated spend."""
    model = select_model(size, as_of)
    if not math.isfinite(temperature) or not 0 <= temperature <= 2:
        raise ValueError("temperature must be between 0 and 2")
    if float(temperature).is_integer():
        temperature = int(temperature)
    if max_completion_tokens < 1:
        raise ValueError("max_completion_tokens must be positive")
    if not prompt_version.strip():
        raise ValueError("prompt_version must be nonempty")
    schema = output_type.model_json_schema() if output_type else None
    input_hash = digest(messages)
    kwargs = {
        "model": model.id,
        "messages": [dict(message) for message in messages],
        "max_completion_tokens": max_completion_tokens,
        "temperature": temperature,
    }
    if reasoning_effort is not None:
        kwargs["reasoning_effort"] = reasoning_effort
    if schema is not None:
        kwargs["response_format"] = {"type": "json_object"}
        kwargs["messages"].insert(0, {
            "role": "system", "content": "Return only JSON matching this schema: " + compact_json(schema),
        })
    options = {k: v for k, v in kwargs.items() if k not in {"model", "messages"}}
    if schema is not None:
        options["schema_message"] = kwargs["messages"][0]["content"]
    settings_hash = digest(options)
    key = digest([model.id, prompt_version, input_hash, settings_hash])
    if cache is None:
        cache = default_cache()

    def replay(entry: LLMCacheEntry) -> T | str:
        result = validate_content(entry.content, output_type)
        notify_usage(usage_callback, entry.usage, cache_hit=True)
        return result

    if cache_only:
        entry = await cache.get(key)
        if entry is None:
            raise CacheMissError(f"No cached {model.id} response for {key}")
        return replay(entry)

    flight_key = (cache.scope, key)
    with _flights_lock:
        flight = _flights.get(flight_key)
        owner = flight is None
        if owner:
            flight = Future()
            _flights[flight_key] = flight
    if not owner:
        return replay(await asyncio.shield(asyncio.wrap_future(flight)))

    try:
        entry = await cache.get(key)
        if entry is not None:
            result = replay(entry)
        else:
            response = await fetch(client, model, kwargs)
            usage = LLMUsage.model_validate(response["cognit_usage"])
            notify_usage(usage_callback, usage, cache_hit=False)
            choice = response["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError("LLM response did not finish normally")
            content = choice["message"]["content"]
            result = validate_content(content, output_type)
            entry = LLMCacheEntry(
                id=key, model_id=model.id, prompt_version=prompt_version, input_hash=input_hash,
                settings_hash=settings_hash, content=content, usage=usage,
            )
            await cache.put(entry)
        flight.set_result(entry)
        return result
    except BaseException as exc:
        flight.set_exception(exc)
        raise
    finally:
        with _flights_lock:
            del _flights[flight_key]
