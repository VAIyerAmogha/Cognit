"""Model routing and prices pinned on 2026-12-17.

Prices per million (input, cached input, output):
https://console.groq.com/docs/model/openai/gpt-oss-20b
https://console.groq.com/docs/model/openai/gpt-oss-120b
Cutoff source: https://deploymentsafety.openai.com/gpt-oss/tacit-knowledge-and-troubleshooting
The card states June 2024; use month-end conservatively.
"""
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Literal

Size = Literal['small', 'medium', 'large']

@dataclass(frozen=True)
class Model:
    id: str
    training_cutoff: date
    input_per_million: float
    cached_input_per_million: float
    output_per_million: float
    stated_cutoff: str = 'June 2024'

    def cost(self, input_tokens: int, output_tokens: int, cached_input_tokens: int = 0) -> float:
        return (
            (input_tokens - cached_input_tokens) * self.input_per_million
            + cached_input_tokens * self.cached_input_per_million
            + output_tokens * self.output_per_million
        ) / 1_000_000

GPT_OSS_20B = Model('openai/gpt-oss-20b', date(2024, 6, 30), 0.17, 0.09, 0.36)
GPT_OSS_120B = Model('openai/gpt-oss-120b', date(2024, 6, 30), 0.33, 0.17, 0.71)

MODELS: dict[Size, Model] = {
    'small': GPT_OSS_20B,
    'medium': GPT_OSS_20B,
    'large': GPT_OSS_120B,
}

def select_model(size: Size, as_of: date | None = None) -> Model:
    model = MODELS[size]
    if isinstance(as_of, datetime):
        as_of = as_of.astimezone(timezone.utc).date() if as_of.tzinfo else as_of.date()
    if as_of is not None and model.training_cutoff > as_of:
        raise ValueError('Model training cutoff is after as_of')
    return model
