from __future__ import annotations

from datetime import datetime, timezone

from app.schemas import ClarificationRecord, HiringRequest, SearchPlan


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def request_of(state: dict) -> HiringRequest:
    return HiringRequest.model_validate(state.get("request") or {})


def plan_of(state: dict) -> SearchPlan:
    return SearchPlan.model_validate(state.get("plan") or {})


def clarification_of(state: dict) -> ClarificationRecord:
    return ClarificationRecord.model_validate(state.get("clarification") or {})


def error(stage: str, exc: Exception | str, **extra) -> dict:
    return {
        "stage": stage,
        "error": str(exc)[:800],
        "at": now_iso(),
        **extra,
    }


def is_no_llm_error(exc: Exception | str) -> bool:
    return "No LLM API key" in str(exc)
