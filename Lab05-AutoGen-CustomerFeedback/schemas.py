"""Pydantic v2 data contracts for Lab 05 Customer Feedback Multi-Agent System."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator


ValidationStatus = Literal["VALID", "INVALID_INPUT", "INCOMPLETE_OR_NON_ENGLISH"]
Polarity = Literal["positive", "neutral", "negative", "mixed"]
Priority = Literal["P1", "P2", "P3"]
ExecutionMode = Literal["nim_round_robin", "nim_selector", "replay_mock", "fallback", "rejected"]
ReportStatus = Literal["COMPLETED", "PARTIAL_SYNTHESIS", "DEGRADED_FALLBACK", "REJECTED_INPUT"]


class FeedbackItem(BaseModel):
    """Normalized customer feedback input and pre-flight validation state."""

    feedback_id: str
    raw_text: str
    clean_text: str
    char_count: int
    ascii_ratio: float
    validation_status: ValidationStatus
    error_code: str | None = None
    warning: str | None = None


class SentimentResult(BaseModel):
    """Structured output produced by Sentiment_Analyst."""

    polarity: Polarity
    emotion: str = Field(min_length=1, max_length=60)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_quote: str = Field(min_length=1, max_length=300)


class ComplaintItem(BaseModel):
    """Single grounded customer complaint extracted by Complaint_Analyst."""

    complaint_id: str = Field(pattern=r"^C\d+$")
    category: str = Field(min_length=1, max_length=60)
    root_cause: str = Field(min_length=1, max_length=240)
    severity: int = Field(ge=1, le=5)
    evidence_quote: str = Field(min_length=1, max_length=300)

    def verify_evidence(self, source_text: str) -> bool:
        """Return True if evidence_quote appears in source_text (case-insensitive)."""
        quote = " ".join(self.evidence_quote.lower().split())
        haystack = " ".join(source_text.lower().split())
        return bool(quote) and quote in haystack


class ComplaintList(BaseModel):
    """Collection of grounded complaints (0..10 items)."""

    complaints: list[ComplaintItem] = Field(default_factory=list, max_length=10)


class ActionItem(BaseModel):
    """Prioritized remediation action produced by Recommendation_Agent."""

    action_id: str = Field(pattern=r"^A\d+$")
    linked_complaint_id: str = Field(min_length=1, max_length=40)
    priority: Priority
    owner_team: str = Field(min_length=1, max_length=80)
    action_text: str = Field(min_length=1, max_length=300)
    rationale: str = Field(min_length=1, max_length=300)

    @field_validator("linked_complaint_id")
    @classmethod
    def _normalize_link(cls, value: str) -> str:
        return value.strip()


class RecommendationPlan(BaseModel):
    """Collection of prioritized recommendations (1..5 items)."""

    actions: list[ActionItem] = Field(min_length=1, max_length=5)
    summary: str = Field(min_length=1, max_length=500)


class TurnRecord(BaseModel):
    """Single logged turn in the multi-agent group chat."""

    turn_index: int
    agent_name: str
    message_type: str
    content: str
    duration_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    schema_valid: bool = True
    error_code: str | None = None


class ExecutionLog(BaseModel):
    """Audit trail for a single orchestration session with secrets masked."""

    session_id: str
    scenario_name: str
    execution_mode: ExecutionMode
    round_count: int
    refinement_count: int
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    total_latency_ms: float
    termination_reason: str
    errors: list[str] = Field(default_factory=list)
    turns: list[TurnRecord] = Field(default_factory=list)


class ConsolidatedReport(BaseModel):
    """Final validated deliverable combining sentiment, complaints, and actions."""

    schema_version: str = "1.0"
    session_id: str
    scenario_name: str
    feedback: FeedbackItem
    status: ReportStatus
    execution_mode: ExecutionMode
    termination_reason: str
    sentiment: SentimentResult | None = None
    complaints: list[ComplaintItem] = Field(default_factory=list)
    recommendations: RecommendationPlan | None = None
    refinement_notes: list[str] = Field(default_factory=list)
    saved_files: dict[str, str] = Field(default_factory=dict)
