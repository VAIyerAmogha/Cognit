"""Typed MongoDB documents for the shared knowledge base."""

from datetime import datetime, timezone
from typing import Annotated, ClassVar, Literal
from uuid import uuid4

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, NonNegativeFloat, NonNegativeInt, model_validator

Mode = Literal["live", "as_of"]
PageSource = Literal["live", "wayback"]
PageType = Literal["pricing", "changelog", "blog", "careers", "corpus", "other"]
Reader = Literal["jina", "firecrawl", "wayback-raw"]
Id = Annotated[str, Field(min_length=1, max_length=256)]
Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


def now() -> datetime:
    return datetime.now(timezone.utc)


class Fields(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Record(Fields):
    model_config = ConfigDict(populate_by_name=True)
    collection: ClassVar[str]
    id: Id = Field(default_factory=lambda: uuid4().hex, alias="_id")
    stored_at: AwareDatetime = Field(default_factory=now)


class Evidence(Fields):
    source_url: str
    source: str
    captured_at: AwareDatetime
    quote: str | None = None


class TextFact(Evidence):
    value: str


class YearFact(Evidence):
    value: int


class StatusSignal(Evidence):
    signal: str


class Project(Record):
    collection = "projects"
    idea: str
    feature_checklist: list[str] = Field(default_factory=list)
    watch_enabled: bool = False
    created_at: AwareDatetime = Field(default_factory=now)


class DatasetMembership(Fields):
    in_dataset: bool
    category: str
    ai_native: bool | None = None
    cohort: str


class PricingURL(Evidence):
    url: str
    valid_from: AwareDatetime
    valid_to: AwareDatetime | None = None


class Competitor(Record):
    collection = "competitors"
    # A product identity can include a product slug for companies sharing one domain.
    canonical_key: Id
    name: str
    kind: Literal["product", "company"] = "product"
    parent_company: str | None = None
    domain: str | None = None
    former_names: list[str] = Field(default_factory=list)
    former_domains: list[str] = Field(default_factory=list)
    status: Literal["alive", "dead", "acquired", "unknown"] = "unknown"
    status_confidence: Literal["high", "medium", "low"] | None = None
    status_evidence: list[StatusSignal] = Field(default_factory=list)
    one_liner: TextFact | None = None
    target_customer: TextFact | None = None
    founded_year: YearFact | None = None
    dataset: DatasetMembership | None = None
    pricing_url_timeline: list[PricingURL] = Field(default_factory=list)


class ChecklistFact(Evidence):
    value: Literal["yes", "no", "unknown"]


class ProjectCompetitor(Record):
    collection = "project_competitors"
    project_id: Id
    competitor_id: Id
    relevance: Annotated[float, Field(ge=0, le=1)] | None = None
    reason: str | None = None
    segment: str | None = None
    checklist: dict[str, ChecklistFact] = Field(default_factory=dict)
    added_by: Literal["agent", "user"]
    review: Literal["pending", "approved", "removed", "added"] = "pending"


class CapturedRecord(Record):
    source: str
    captured_at: AwareDatetime


class PageText(CapturedRecord):
    collection = "pages"
    source: PageSource
    url: str
    reader: Reader
    content_hash: Hash
    text: str


class Snapshot(CapturedRecord):
    collection = "snapshots"
    source: PageSource
    url: str
    page_type: PageType
    competitor_id: Id | None = None
    reader: Reader
    content_hash: Hash | None = None
    text_ref: Id | None = None
    raw_html_ref: Hash | None = None


class PricingObservation(CapturedRecord):
    collection = "pricing_observations"
    source: PageSource
    competitor_id: Id
    snapshot_id: Id
    url: str
    fingerprint: Hash | None = None
    tier_set_id: Id | None = None
    quality: Literal["high", "medium", "low", "missing"]
    fetch_region: str
    reader: Reader


class PricingTierSet(CapturedRecord):
    collection = "pricing_tier_sets"
    source: PageSource
    competitor_id: Id
    snapshot_id: Id
    fingerprint: Hash


class PricingTier(Record):
    collection = "pricing_tiers"
    tier_set_id: Id
    competitor_id: Id
    tier_name: str
    currency: str | None = None
    price_monthly: NonNegativeFloat | None = None
    price_annual_monthly: NonNegativeFloat | None = None
    annual_price_status: Literal["found", "derived", "unknown"] = "unknown"
    unit: str | None = None
    limits: dict[str, str | int | float | bool] = Field(default_factory=dict)
    free_tier: bool = False
    free_trial: bool = False
    contact_sales: bool = False
    grounded: bool = False


class LLMUsage(Fields):
    input_tokens: NonNegativeInt = 0
    output_tokens: NonNegativeInt = 0
    cached_input_tokens: NonNegativeInt = 0
    total_tokens: NonNegativeInt = 0
    estimated_cost_usd: NonNegativeFloat = 0
    reported: bool = False


class LLMCacheEntry(Record):
    collection = "llm_cache"
    model_id: str
    prompt_version: str
    input_hash: Hash
    settings_hash: Hash
    content: str
    usage: LLMUsage


class SearchHit(Evidence):
    title: str
    snippet: str = ""
    snapshot_id: Id | None = None


class SearchResult(CapturedRecord):
    collection = "search_results"
    query: str
    request_hash: Hash
    mode: Mode
    as_of: AwareDatetime | None = None
    corpus_version_id: Id | None = None
    hits: list[SearchHit] = Field(default_factory=list)

    @model_validator(mode="after")
    def historical_context(self) -> "SearchResult":
        if self.mode == "as_of" and (self.as_of is None or self.corpus_version_id is None):
            raise ValueError("Historical search requires as_of and a corpus version ID")
        return self


class ArchiveCapture(Fields):
    captured_at: AwareDatetime
    original_url: str
    status: int | None = None
    digest: str | None = None
    mimetype: str | None = None


class ArchiveIndex(CapturedRecord):
    collection = "wayback_index"
    source: Literal["wayback"] = "wayback"
    url: str
    request_hash: Hash
    captures: list[ArchiveCapture] = Field(default_factory=list)


class CorpusVersion(Record):
    collection = "corpus_versions"
    market: str
    version: str
    as_of: AwareDatetime
    source: Literal["wayback"] = "wayback"
    seed_rule: str


class CorpusPage(CapturedRecord):
    collection = "corpus_pages"
    source: Literal["wayback"] = "wayback"
    corpus_version_id: Id
    snapshot_id: Id
    url: str


class Run(Record):
    collection = "runs"
    project_id: Id
    mode: Mode
    as_of: AwareDatetime
    corpus_version_id: Id | None = None
    stage: str
    stop_reason: str | None = None
    counts: dict[str, NonNegativeInt] = Field(default_factory=dict)
    started_at: AwareDatetime = Field(default_factory=now)
    finished_at: AwareDatetime | None = None
    cost_usd: NonNegativeFloat = 0
    input_tokens: NonNegativeInt = 0
    output_tokens: NonNegativeInt = 0
    guard_violations: NonNegativeInt = 0
    result_ids: dict[str, list[Id]] = Field(default_factory=dict)
