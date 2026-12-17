"""Send one pricing extraction and check Batch access with the configured key."""

import json
import math
import time
from datetime import datetime, timezone
from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from core.config import get_settings
from core.models import select_model

BASE_URL = "https://api.groq.com/openai/v1"
class Tier(BaseModel):
    name: str
    monthly_usd: int
    quote: str


class Pricing(BaseModel):
    currency: Literal["USD"]
    tiers: list[Tier] = Field(min_length=3, max_length=3)


def pricing_messages(workspace: str, sections: int) -> list[dict[str, str]]:
    page = [
        f"# {workspace} | Plans and billing",
        "Starter — USD 12 per seat per month. Includes one shared workspace and CSV imports.",
        "Team — USD 29 per seat per month. Includes approval workflows and version history.",
        "Business — USD 59 per seat per month. Includes SAML, audit logs, and priority support.",
        "Annual subscriptions are prepaid. Taxes and optional usage charges are billed separately.",
    ]
    topics = ("Workspace permissions", "Billing contacts", "Guest invitations", "Data export",
              "Invoice reconciliation", "Inventory reports", "Project archives", "Access reviews")
    for index in range(sections):
        topic = topics[index % len(topics)]
        page.append(
            f"## {topic} — help article {410 + index}\n"
            f"Administrators at {workspace} can review their workspace settings before inviting "
            "colleagues. A workspace owner can transfer responsibility to an existing member. "
            "Changes take effect on the next renewal date and appear on the invoice summary. "
            "When a department shares a workspace, confirm that the backup owner can reach the "
            "billing page. If a member has already accepted an invitation, use the access review "
            "page to update their role. Report exports include the workspace name and the time "
            "the report was requested. Contact support with the invoice number if a credit or "
            "seat adjustment looks incorrect. Learn more in the administrator guide."
        )
    return [{"role": "user", "content": (
        "Extract exactly the three self-serve tiers and monthly USD prices from this pricing "
        "page. For each tier, quote the phrase that shows its price. Ignore help articles.\n\n"
        + "\n\n".join(page)
    )}]


def probe() -> dict[str, Any]:
    key = get_settings().groq_api_key
    if key is None:
        raise RuntimeError("GROQ_API_KEY is not set")
    model = select_model("medium")
    messages = [
        {"role": "system", "content": "Return only JSON matching this schema: "
         + json.dumps(Pricing.model_json_schema(), sort_keys=True)},
        *pricing_messages("Harbor Ledger", sections=73),
    ]
    estimate = sum(math.ceil(len(message["content"].encode()) / 4.4) + 8 for message in messages)
    record = {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "model": model.id,
        "estimated_input_tokens": estimate,
        "estimate_method": "UTF-8 bytes / 4.4 plus 8 tokens per message",
        "max_completion_tokens": 512,
    }
    with httpx.Client(base_url=BASE_URL, timeout=30, transport=httpx.HTTPTransport(retries=0),
                      headers={"Authorization": f"Bearer {key.get_secret_value()}"}) as client:
        record["extraction"] = measure(client, "POST", "/chat/completions", json={
            "model": model.id, "messages": messages, "temperature": 0,
            "response_format": {"type": "json_object"}, "max_completion_tokens": 512,
        })
        record["batch_list"] = measure(client, "GET", "/batches")
        if record["batch_list"].get("status") == 200:
            # A nonexistent input file lets us check create authorization without submitting work.
            record["batch_create_missing_file"] = measure(client, "POST", "/batches", json={
                "input_file_id": "file_00000000000000000000000000",
                "endpoint": "/v1/chat/completions", "completion_window": "24h",
            })
    return record


def measure(client: httpx.Client, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
    started = time.monotonic()
    try:
        response = client.request(method, path, **kwargs)
    except httpx.RequestError as exc:
        return {"transport_error": type(exc).__name__, "latency_seconds": time.monotonic() - started}
    result = {
        "status": response.status_code,
        "latency_seconds": round(time.monotonic() - started, 3),
        "headers": {k: v for k, v in response.headers.items()
                    if k.startswith("x-ratelimit-") or k in {"retry-after", "date"}},
    }
    try:
        body = response.json()
    except ValueError:
        body = {}
    if not response.is_success:
        result["rejection"] = body.get("error") or response.reason_phrase
    if path == "/chat/completions":
        result["usage"] = body.get("usage")
        if response.is_success:
            choice = body["choices"][0]
            result["finish_reason"] = choice["finish_reason"]
            try:
                Pricing.model_validate_json(choice["message"]["content"])
            except (ValidationError, TypeError):
                result["schema_valid"] = False
            else:
                result["schema_valid"] = True
    return result


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
