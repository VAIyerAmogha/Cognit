"""Small checkpoint contracts for the spike and Phase 1 graphs."""
from datetime import datetime
from typing import Annotated, Literal, TypedDict
from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
class Competitors(BaseModel):
    competitors: list[Name] = Field(min_length=3, max_length=3)
class EditedList(BaseModel):
    edited_list: list[Name] = Field(min_length=1, max_length=3)
class Summary(BaseModel):
    summary: str = Field(min_length=1, max_length=500)
class SpikeState(TypedDict):
    idea: str
    draft: list[str]
    edited_list: list[str]
    summary: str
    as_of: str
    cost_so_far: float


class ResearchState(TypedDict, total=False):
    run_id: str
    project_id: str
    mode: Literal["live", "as_of"]
    as_of: datetime
    corpus_version_id: str
    idea: str
    round: int
    query_ids: list[str]
    candidate_ids: list[str]
    new_finds_per_round: list[int]
    stop_reason: str | None
    checklist: list[str]
    approved_ids: list[str]
    pricing_page_ids: dict[str, str]
    pricing_failures: dict[str, str]
    tier_set_ids: dict[str, str]
    snapshot_ids: list[str]
    report_id: str | None
    prediction_ids: list[str]
    cost_so_far: float
    input_tokens: int
    output_tokens: int
    tokens_so_far: int
    errors: list[str]
