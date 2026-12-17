"""Run 15 cold pricing extractions, then replay the same requests offline."""

import argparse
import asyncio
import json
import socket
import time
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import patch

import httpx
from groq import AsyncGroq

from core.config import get_settings
from core.llm import complete
from db.cache import LocalLLMCache
from jobs.groq_probe import Pricing, pricing_messages

CASES = (
    ("Bracket", "community sports leagues", (8, 23, 48)),
    ("Shelfr", "independent bookstores", (9, 27, 55)),
    ("Spline", "commercial construction", (15, 36, 70)),
    ("Rosterbird", "volunteer scheduling", (7, 22, 42)),
    ("Solder", "electronics prototyping", (10, 24, 52)),
    ("Turnstile", "member-supported museums", (18, 37, 73)),
    ("Fieldplot", "small farms and growers", (6, 19, 38)),
    ("Shortwave Studio", "podcast production teams", (11, 26, 57)),
    ("Relaypack", "local fulfillment services", (17, 39, 76)),
    ("Macaron", "independent bakeries", (13, 32, 61)),
    ("Lattice", "legal document teams", (16, 41, 81)),
    ("Bookshift", "after-school programs", (14, 31, 62)),
    ("Routeberry", "field maintenance", (19, 43, 89)),
    ("Alto Notes", "music teachers", (5, 18, 35)),
    ("Foliohub", "gallery inventory", (20, 45, 92)),
)


async def run(directory: Path, *, offline: bool) -> dict[str, Any]:
    started = time.monotonic()
    cache = LocalLLMCache(directory)
    attempts = 0
    statuses: Counter[int] = Counter()
    if not offline and any(directory.glob("*.json")):
        raise ValueError("The live run requires an empty cache directory")

    async def outbound(request: httpx.Request) -> None:
        nonlocal attempts
        attempts += 1

    async def response_received(response: httpx.Response) -> None:
        statuses[response.status_code] += 1

    def deny_network(*args: Any, **kwargs: Any) -> None:
        nonlocal attempts
        attempts += 1
        raise AssertionError("Network access was attempted during offline replay")

    async def extract(index: int, client: AsyncGroq | None) -> dict[str, Any]:
        workspace, market, prices = CASES[index]
        messages = pricing_messages(workspace, sections=2 + index % 4)
        page = messages[0]["content"].replace(f"# {workspace} | Plans and billing",
                                              f"# {workspace} | Pricing for {market}")
        for old, new in zip((12, 29, 59), prices):
            page = page.replace(f"USD {old} per seat", f"USD {new} per seat")
        messages[0]["content"] = page

        usage: dict[str, Any] = {}
        try:
            result = await complete(
                messages, size="medium", output_type=Pricing, temperature=0,
                max_completion_tokens=1024, reasoning_effort="low",
                prompt_version="phase-1.1-extraction-v2",
                client=client, cache=cache, cache_only=offline, usage_callback=usage.update,
            )
            expected = dict(zip(("Starter", "Team", "Business"), prices))
            if {tier.name: tier.monthly_usd for tier in result.tiers} != expected:
                raise ValueError("Extracted tiers or prices differ from the page")
            if offline and (not usage["cache_hit"] or not usage["original_usage"]["input_tokens"]):
                raise ValueError("Replay lost cache provenance")
        except Exception as exc:
            return {"case": workspace, "error": type(exc).__name__, "usage": usage}
        return {"case": workspace, "usage": usage}

    if offline:
        with ExitStack() as stack:
            for target in ("socket.socket.connect", "socket.socket.connect_ex", "socket.getaddrinfo"):
                stack.enter_context(patch(target, deny_network))
            calls = await asyncio.gather(*(extract(index, None) for index in range(len(CASES))))
    else:
        key = get_settings().groq_api_key
        if key is None:
            raise RuntimeError("GROQ_API_KEY is not set")
        transport = httpx.AsyncClient(event_hooks={"request": [outbound], "response": [response_received]})
        async with AsyncGroq(api_key=key.get_secret_value(), max_retries=0,
                             timeout=30, http_client=transport) as client:
            calls = await asyncio.gather(*(extract(index, client) for index in range(len(CASES))))

    failures = [{"case": call["case"], "error": call["error"]} for call in calls if "error" in call]
    return {
        "requests": len(calls), "successes": len(calls) - len(failures), "failures": failures,
        "outbound_attempts": attempts, "statuses": dict(statuses),
        "latency_seconds": round(time.monotonic() - started, 3),
        "cache_hits": sum(bool(call["usage"].get("cache_hit")) for call in calls),
        **{field: sum(call["usage"].get(field, 0) for call in calls)
           for field in ("input_tokens", "output_tokens", "estimated_cost_usd")},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("live", "replay"))
    parser.add_argument("directory", type=Path)
    arguments = parser.parse_args()
    offline = arguments.mode == "replay"
    report = asyncio.run(run(arguments.directory, offline=offline))
    print(json.dumps(report, indent=2))
    if report["failures"] or (offline and (report["outbound_attempts"] or report["estimated_cost_usd"])):
        raise SystemExit(1)
