from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    model_config = ConfigDict(extra="ignore")


# ---------------------------------------------------------------------------
# Intake and human-in-the-loop
# ---------------------------------------------------------------------------


class HiringRequest(_Model):
    role: str = ""
    location: str = ""
    seniority: str | None = None
    work_mode: str | None = None
    currency: str | None = None
    country: str | None = None
    raw_text: str | None = None


class Question(_Model):
    field: str
    question: str
    options: list[str] = Field(default_factory=list)
    why: str = ""


class ClarityAssessment(_Model):
    needs_clarification: bool
    questions: list[Question] = Field(default_factory=list, max_length=3)
    assumptions: list[str] = Field(default_factory=list)
    reason: str = ""


class QuestionAnswer(_Model):
    field: str
    question: str
    answer: str


class ClarificationRecord(_Model):
    rounds: int = 0
    questions: list[QuestionAnswer] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


class SearchPlan(_Model):
    title_variants: list[str] = Field(default_factory=list)
    country: str = ""
    location_query: str = ""
    max_days_old: int = 30
    target_postings: int = 30
    title_only: bool = True
    distance_km: int | None = None
    relevance_terms: list[str] = Field(default_factory=list)
    exclude_terms: list[str] = Field(default_factory=list)
    notes: str = ""


class Posting(_Model):
    id: str
    title: str
    company: str = "Unknown"
    location: str = ""
    created: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_is_predicted: bool | None = None
    currency: str = ""
    description: str = ""
    url: str = ""
    source_query: str = ""
    skills: list[str] = Field(default_factory=list)
    seniority: str | None = None
    remote: bool | None = None
    relevant: bool = True
    relevance_reason: str = ""


class BatchItem(_Model):
    posting_id: str
    skills: list[str] = Field(default_factory=list)
    seniority: str | None = None
    salary_mentions: list[str] = Field(default_factory=list)
    demand_signals: list[str] = Field(default_factory=list)


class BatchExtraction(_Model):
    items: list[BatchItem] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------


class EmployerStat(_Model):
    employer: str
    count: int


class SkillStat(_Model):
    skill: str
    count: int
    share: float
    category: str = "technical"


class DemandStats(_Model):
    market_count: int | None = None
    fetched: int = 0
    deduped: int = 0
    relevant: int = 0
    duplicates_removed: int = 0
    median_age_days: float | None = None
    stale_share: float = 0.0
    recent_14d_share: float = 0.0
    employer_count: int = 0
    top_employers: list[EmployerStat] = Field(default_factory=list)
    top5_share: float = 0.0
    top1_share: float = 0.0
    remote_share: float = 0.0
    location_match: float = 0.0


class CompensationStats(_Model):
    currency: str = ""
    period: str = "year"
    n_disclosed: int = 0
    median: float | None = None
    p25: float | None = None
    p75: float | None = None
    disclosure_rate: float = 0.0
    predicted_share: float = 0.0
    n_predicted: int = 0
    assumptions: list[str] = Field(default_factory=list)


class Insight(_Model):
    key: str
    statement: str
    confidence: Literal["High", "Medium", "Low"]
    evidence_count: int = 0
    evidence_ids: list[str] = Field(default_factory=list)
    rationale: str = ""


class HiringOutlook(_Model):
    verdict: Literal["Favourable", "Competitive", "Hard to fill"]
    reason: str
    inputs: dict = Field(default_factory=dict)


class Recommendation(_Model):
    title: str
    title_variants: list[str] = Field(default_factory=list)
    salary_band_low: float | None = None
    salary_band_high: float | None = None
    currency: str = ""
    top_skills: list[str] = Field(default_factory=list)
    rationale: str = ""


class RunNotes(_Model):
    questions: list[QuestionAnswer] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    postings_fetched: int = 0
    duplicates_removed: int = 0
    postings_analysed: int = 0
    retries_used: int = 0
    broadening: list[dict] = Field(default_factory=list)
    errors: list[dict] = Field(default_factory=list)
    api_calls: int = 0
    cache_hits: int = 0
    model: str = ""
    fallback_model: str = ""
    prompt_version: str = ""
    data_source: str = ""
    generated_at: str = ""
    duration_seconds: float = 0.0


class MarketBrief(_Model):
    role: str
    location: str
    country: str
    currency: str
    period: str = "year"
    as_of: str
    summary: str
    market_size_estimate: int | None = None
    demand: DemandStats
    compensation: CompensationStats
    skills: list[SkillStat] = Field(default_factory=list)
    skill_coverage: float = 0.0
    insights: list[Insight] = Field(default_factory=list)
    recommendations: Recommendation
    hiring_outlook: HiringOutlook
    run_notes: RunNotes
    method: list[str] = Field(default_factory=list)


class AnalysisStats(_Model):
    as_of: str
    role: str = ""
    demand: DemandStats
    compensation: CompensationStats
    skills: list[SkillStat] = Field(default_factory=list)
    skill_coverage: float = 0.0
    truncated: bool = False
    notes: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    market_count: int | None = None


class BriefNarrative(_Model):
    summary: str = Field(min_length=20, max_length=900)
    insight_statements: dict[str, str] = Field(default_factory=dict)
    recommendation_rationale: str = ""
    outlook_reason: str = ""
