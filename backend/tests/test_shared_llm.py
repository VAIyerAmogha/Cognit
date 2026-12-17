import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from groq import APIStatusError
from pydantic import BaseModel, ValidationError

from core import llm
from core.config import GroqLimits
from core.groq_limits import CapacityError, DailyQuotaError, GroqLimiter, reset_seconds
from core.models import GPT_OSS_20B, GPT_OSS_120B
from db.cache import LocalLLMCache

MESSAGES = [{"role": "user", "content": "Extract the base price."}]


class Answer(BaseModel):
    answer: int


class OtherAnswer(BaseModel):
    answer: str


@pytest.fixture
def limiter(monkeypatch, tmp_path):
    def build(concurrency=3, **limits):
        clock = SimpleNamespace(now=0.0)

        async def sleep(seconds):
            clock.now += seconds
            await asyncio.sleep(0)

        gate = GroqLimiter(
            {model.id: GroqLimits(**limits) for model in (GPT_OSS_20B, GPT_OSS_120B)}, concurrency,
            monotonic=lambda: clock.now, wall_time=lambda: clock.now, sleep=sleep,
        )
        monkeypatch.setattr(llm, "get_limiter", lambda: gate)
        monkeypatch.setattr(llm, "configure_tracing", lambda: None)
        monkeypatch.setattr(llm, "default_cache", lambda: LocalLLMCache(tmp_path))
        monkeypatch.setenv("LANGSMITH_TRACING", "false")
        return clock, gate

    return build


def reply(content='{"answer":42}'):
    return SimpleNamespace(headers={}, parse=AsyncMock(return_value=SimpleNamespace(
        model_dump=lambda: {
            "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            "usage": {"prompt_tokens": 80, "completion_tokens": 20, "total_tokens": 100,
                      "prompt_tokens_details": {"cached_tokens": 10}},
        },
    )))


def fake_client(create):
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
        with_raw_response=SimpleNamespace(create=create),
    )))


def error(status, **headers):
    response = httpx.Response(
        status, headers=headers, request=httpx.Request("POST", "https://fake.example"),
    )
    return APIStatusError("fake", response=response, body=None)


def test_model_id_sharing_and_independent_budgets(limiter):
    clock, _ = limiter(requests_per_minute=1)
    dispatches = []

    async def create(**kwargs):
        dispatches.append((kwargs["model"], clock.now))
        return reply()

    async def run():
        client = fake_client(create)
        for size in ("small", "large", "medium"):
            await llm.complete([*MESSAGES, {"role": "user", "content": size}], size=size, client=client)

    asyncio.run(run())
    assert dispatches == [(GPT_OSS_20B.id, 0), (GPT_OSS_120B.id, 0), (GPT_OSS_20B.id, 60)]


def test_reconciles_usage_and_provider_remaining_tokens(limiter):
    clock, gate = limiter(tokens_per_minute=600)

    async def run():
        first = await gate.reserve(GPT_OSS_20B.id, 500)
        gate.finish(first, actual_tokens=100, headers={
            "x-ratelimit-limit-tokens": "500", "x-ratelimit-remaining-tokens": "250",
        })
        second = await gate.reserve(GPT_OSS_20B.id, 300)
        assert clock.now == pytest.approx(6)
        gate.finish(second, actual_tokens=130, headers={})
        with pytest.raises(CapacityError, match="500 TPM"):
            await gate.reserve(GPT_OSS_20B.id, 501)

    asyncio.run(run())
    assert reset_seconds("2h24m0s") == 8640
    assert reset_seconds("1ms") == 0.001


def test_retry_charging_and_timing(limiter, monkeypatch):
    clock, gate = limiter(requests_per_day=3)
    monkeypatch.setattr(llm, "_jitter", lambda state: 0.5)
    observed = []
    responses = iter((error(429, **{"retry-after": "11"}), error(503), reply()))

    async def create(**kwargs):
        observed.append(clock.now)
        response = next(responses)
        if isinstance(response, Exception):
            raise response
        return response

    async def run():
        client = fake_client(create)
        await llm.complete(MESSAGES, client=client, max_completion_tokens=32)
        with pytest.raises(DailyQuotaError, match="request"):
            await llm.complete([], client=client, max_completion_tokens=32)

    asyncio.run(run())
    assert observed == [0, 11, 11.5]
    budget = gate.models[GPT_OSS_20B.id]
    assert budget.daily_requests == 3
    assert budget.daily_tokens == 2 * (llm.estimate_input(MESSAGES) + 32) + 90


def test_daily_tokens_roll_over_and_provider_daily_capacity_applies(limiter):
    clock, gate = limiter(tokens_per_day=120)

    async def run():
        first = await gate.reserve(GPT_OSS_20B.id, 90)
        gate.finish(first, actual_tokens=75, headers={})
        with pytest.raises(DailyQuotaError, match="daily tokens"):
            await gate.reserve(GPT_OSS_20B.id, 46)
        clock.now = 86_400
        second = await gate.reserve(GPT_OSS_20B.id, 90)
        gate.finish(second, actual_tokens=50, headers={
            "x-ratelimit-remaining-requests": "0", "x-ratelimit-reset-requests": "30s",
        })
        with pytest.raises(DailyQuotaError, match="request"):
            await gate.reserve(GPT_OSS_20B.id, 20)
        clock.now += 31
        third = await gate.reserve(GPT_OSS_20B.id, 20)
        gate.finish(third, actual_tokens=None, headers={})

    asyncio.run(run())


def test_global_concurrency_releases_on_cancellation(limiter):
    _, gate = limiter(concurrency=2)

    async def run():
        starts = asyncio.Queue()
        release = asyncio.Event()

        async def create(**kwargs):
            await starts.put(kwargs["model"])
            await release.wait()
            return reply()

        client = fake_client(create)
        tasks = [
            asyncio.create_task(llm.complete([{"role": "user", "content": str(index)}],
                                             size=size, client=client))
            for index, size in enumerate(("small", "large", "medium"))
        ]
        assert await starts.get() == GPT_OSS_20B.id
        assert await starts.get() == GPT_OSS_120B.id
        await asyncio.sleep(0)
        assert starts.empty()
        tasks[0].cancel()
        with pytest.raises(asyncio.CancelledError):
            await tasks[0]
        assert await starts.get() == GPT_OSS_20B.id
        release.set()
        await asyncio.gather(*tasks[1:])

    asyncio.run(asyncio.wait_for(run(), 3))
    assert gate.active == 0


def test_concurrent_cache_provenance_and_identity(limiter, tmp_path):
    limiter()
    create = AsyncMock(return_value=reply())
    calls = []

    async def run():
        options = dict(client=fake_client(create), output_type=Answer, temperature=0)
        responses = await asyncio.gather(*(
            llm.complete(MESSAGES, **options, cache=LocalLLMCache(tmp_path), usage_callback=calls.append)
            for _ in range(12)
        ))
        assert all(response.answer == 42 for response in responses)
        options.update(cache=LocalLLMCache(tmp_path), cache_only=True, temperature=0.0)
        assert (await llm.complete(MESSAGES, size="medium", **options)).answer == 42
        for different in ({"size": "large"}, {"temperature": 0.4}, {"output_type": OtherAnswer},
                          {"reasoning_effort": "low"},
                          {"prompt_version": "new"}, {"max_completion_tokens": 512}):
            with pytest.raises(llm.CacheMissError):
                await llm.complete(MESSAGES, **(options | different))
        with pytest.raises(llm.CacheMissError):
            await llm.complete([{"role": "user", "content": "different"}], **options)
        with pytest.raises(ValueError, match="cutoff"):
            await llm.complete(MESSAGES, **options, as_of=date(2024, 6, 29))

    asyncio.run(run())
    assert create.await_count == 1
    expected_cost = (70 * 0.17 + 10 * 0.09 + 20 * 0.36) / 1_000_000
    live, = [call for call in calls if not call["cache_hit"]]
    assert live["estimated_cost_usd"] == pytest.approx(expected_cost)
    assert (live["input_tokens"], live["output_tokens"]) == (80, 20)
    for cached in (call for call in calls if call["cache_hit"]):
        assert cached["input_tokens"] == cached["output_tokens"] == cached["estimated_cost_usd"] == 0
        assert cached["original_usage"] == live["original_usage"]


def test_invalid_response_is_charged_and_does_not_fill_cache(limiter, tmp_path):
    limiter()
    create = AsyncMock(side_effect=[reply('{"wrong":42}'), reply()])
    usage = []

    async def run():
        options = dict(output_type=Answer, client=fake_client(create), cache=LocalLLMCache(tmp_path),
                       usage_callback=usage.append)
        with pytest.raises(ValidationError):
            await llm.complete(MESSAGES, **options)
        with pytest.raises(llm.CacheMissError):
            await llm.complete(MESSAGES, **options, cache_only=True)
        assert (await llm.complete(MESSAGES, **options)).answer == 42

    asyncio.run(run())
    assert create.await_count == 2
    assert len(usage) == 2 and all(call["estimated_cost_usd"] > 0 for call in usage)
