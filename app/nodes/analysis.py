from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from langgraph.types import Send

from app.analysis.skills import canonicalize_skills, extract_skills
from app.analysis.stats import build_stats, compute_all
from app.config import get_settings
from app.llm import LLMOutputError, structured_call
from app.nodes.common import error, is_no_llm_error, now_iso, plan_of, request_of
from app.prompts import BATCH_SYSTEM, BRIEF_SYSTEM, batch_user, brief_user
from app.rendering.markdown import render_brief
from app.schemas import BatchExtraction, BriefNarrative, MarketBrief, RunNotes
from app.text import compact_money, title_case_role


def prepare_batches(state: dict) -> dict:
    settings = get_settings()
    plan = plan_of(state)
    postings = [p for p in state.get("postings", []) if p.get("relevant", True)]
    postings.sort(key=lambda p: p.get("created") or "", reverse=True)
    truncated = len(postings) > settings.max_postings
    if truncated:
        postings = postings[: settings.max_postings]
    batches = [
        postings[i: i + settings.batch_size]
        for i in range(0, len(postings), settings.batch_size)
    ]
    fetch_stats = {**state.get("fetch_stats", {}), "truncated": truncated}
    return {"batches": batches, "fetch_stats": fetch_stats}


def route_batches(state: dict):
    batches = state.get("batches", [])
    if not batches:
        return "merge_analysis"
    return [
        Send("analyse_batch", {"batch": batch, "batch_index": index})
        for index, batch in enumerate(batches)
    ]


def _fallback_items(batch: list[dict]) -> list[dict]:
    items = []
    for posting in batch:
        text = f"{posting.get('title', '')} {posting.get('description', '')}"
        items.append(
            {
                "posting_id": str(posting.get("id")),
                "skills": sorted(extract_skills(text)),
                "seniority": None,
                "salary_mentions": [],
                "demand_signals": [],
            }
        )
    return items


def analyse_batch(state: dict) -> dict:
    batch = state.get("batch", [])
    batch_index = state.get("batch_index", 0)
    if not batch:
        return {"batch_results": [{"batch_index": batch_index, "items": [], "mode": "empty"}]}

    try:
        extraction = structured_call(BatchExtraction, BATCH_SYSTEM, batch_user(batch))
        items = [item.model_dump() for item in extraction.items]
        by_id = {str(item.get("posting_id")): item for item in items}
        # Ensure every posting gets a result, even if the model skipped it.
        complete = []
        for posting in batch:
            item = by_id.get(str(posting.get("id")))
            if item is None:
                item = _fallback_items([posting])[0]
            complete.append(item)
        return {"batch_results": [{"batch_index": batch_index, "items": complete, "mode": "llm"}]}
    except LLMOutputError as exc:
        return {
            "batch_results": [{"batch_index": batch_index, "items": _fallback_items(batch), "mode": "fallback"}],
            "errors": [] if is_no_llm_error(exc) else [error("analyse_batch", exc, batch_index=batch_index)],
        }
    except Exception as exc:
        return {
            "batch_results": [{"batch_index": batch_index, "items": _fallback_items(batch), "mode": "fallback"}],
            "errors": [error("analyse_batch", exc, batch_index=batch_index)],
        }


def merge_analysis(state: dict) -> dict:
    plan = plan_of(state)
    fetched_stats = state.get("fetch_stats", {})
    postings = state.get("postings", [])

    extracted: dict[str, dict] = {}
    for batch_result in state.get("batch_results", []):
        for item in batch_result.get("items", []):
            extracted[str(item.get("posting_id"))] = item

    enriched: list[dict] = []
    for posting in postings:
        item = extracted.get(str(posting.get("id"))) or {}
        skills = canonicalize_skills(item.get("skills") or [])
        for skill in sorted(extract_skills(f"{posting.get('title', '')} {posting.get('description', '')}")):
            if skill not in skills:
                skills.append(skill)
        description = posting.get("description") or ""
        mentions = item.get("salary_mentions") or []
        if mentions:
            description = f"{description} Salary: {'; '.join(mentions)}"
        enriched.append(
            {
                **posting,
                "skills": skills,
                "seniority": item.get("seniority"),
                "description": description,
            }
        )

    stats = build_stats(
        enriched,
        plan.model_dump(),
        market_count=fetched_stats.get("market_count"),
        fetched=int(fetched_stats.get("fetched", 0)),
        duplicates_removed=int(fetched_stats.get("duplicates_removed", 0)),
        truncated=bool(fetched_stats.get("truncated")),
    )
    analysis = compute_all(stats, plan.model_dump())
    return {"postings": enriched, "stats": stats, "analysis": analysis}


def _run_notes(state: dict, brief_as_of: str) -> dict:
    settings = get_settings()
    request = request_of(state)
    clarification = state.get("clarification") or {}
    fetch_stats = state.get("fetch_stats", {})
    stats = state.get("stats", {})
    comp = stats.get("compensation", {})

    assumptions: list[str] = []
    assumptions += clarification.get("assumptions", [])
    assumptions += comp.get("assumptions", [])
    assumptions += stats.get("notes", [])
    if state.get("attempts", 0) >= settings.max_search_attempts:
        assumptions.append(
            f"Only {fetch_stats.get('relevant', 0)} relevant postings were found after "
            f"{state.get('attempts', 0)} broadening attempts; findings are directional."
        )
    if fetch_stats.get("truncated"):
        assumptions.append(f"Posting set was capped at {settings.max_postings} before analysis.")
    if not settings.has_llm():
        assumptions.append("LLM key not configured; deterministic extraction and templates were used.")
    if not request.seniority:
        assumptions.append("Seniority was not specified; assumed mid-level.")

    started = state.get("started_at")
    duration = 0.0
    if started:
        try:
            duration = round(
                (datetime.now(timezone.utc) - datetime.fromisoformat(started)).total_seconds(), 2
            )
        except ValueError:
            duration = 0.0

    notes = RunNotes(
        questions=[q for q in clarification.get("questions", [])],
        assumptions=list(dict.fromkeys(assumptions)),
        postings_fetched=int(fetch_stats.get("fetched", 0)),
        duplicates_removed=int(fetch_stats.get("duplicates_removed", 0)),
        postings_analysed=int(fetch_stats.get("relevant", 0)),
        retries_used=int(state.get("attempts", 0)),
        broadening=state.get("broadening_log", []),
        errors=_dedupe_errors(state.get("errors", [])),
        api_calls=int(state.get("api_calls", 0)),
        cache_hits=int(state.get("cache_hits", 0)),
        model=settings.llm_model,
        fallback_model=settings.llm_fallback_model,
        prompt_version=settings.prompt_version,
        data_source=settings.data_source,
        generated_at=brief_as_of or now_iso(),
        duration_seconds=duration,
    )
    return notes.model_dump()


def _dedupe_errors(errors: list[dict]) -> list[dict]:
    seen: set[tuple] = set()
    unique: list[dict] = []
    for item in errors:
        key = (item.get("stage"), item.get("error"))
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def _numbers(text: str) -> set[str]:
    values = set()
    for match in re.findall(r"\d[\d,]*(?:\.\d+)?", text or ""):
        values.add(match.replace(",", ""))
    return values


def _allowed_numbers(stats: dict, analysis: dict) -> set[str]:
    blob = " ".join(
        [
            json_dumps(stats),
            json_dumps(analysis.get("insights", [])),
            json_dumps(analysis.get("recommendation", {})),
            analysis.get("summary", ""),
            analysis.get("outlook", {}).get("reason", ""),
            str(datetime.now(timezone.utc).year),
        ]
    )
    return _numbers(blob)


def json_dumps(value) -> str:
    return json.dumps(value, default=str, ensure_ascii=False)


def _safe_text(text: str, allowed: set[str]) -> bool:
    return _numbers(text).issubset(allowed)


def _sentence_count(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if s])


def _usable_text(text: str, minimum_words: int = 4) -> bool:
    """Reject one-word narrative fields that add no information."""
    stripped = (text or "").strip()
    return len(stripped) >= 20 and len(stripped.split()) >= minimum_words


def _append_caveats(summary: str, caveats: list[str]) -> str:
    """Attach data-quality caveats without adding a fourth sentence."""
    if not caveats:
        return summary
    base = (summary or "").rstrip()
    if base and base[-1] in ".!?":
        base = base[:-1]
    return f"{base}; caveat: {'; '.join(caveats)}."


def _polish_analysis(state: dict, stats: dict, analysis: dict) -> tuple[dict, list[dict]]:
    settings = get_settings()
    if not settings.has_llm():
        return analysis, []
    try:
        narrative = structured_call(
            BriefNarrative,
            BRIEF_SYSTEM,
            brief_user(
                stats,
                analysis.get("outlook", {}).get("verdict", "Competitive"),
                analysis.get("insights", []),
                analysis.get("recommendation", {}),
            ),
            temperature=0.2,
        )
    except LLMOutputError as exc:
        return analysis, [error("write_brief_narrative", exc)]
    except Exception as exc:
        return analysis, [error("write_brief_narrative", exc)]

    allowed = _allowed_numbers(stats, analysis)
    if _safe_text(narrative.summary, allowed) and 2 <= _sentence_count(narrative.summary) <= 3:
        analysis["summary"] = narrative.summary.strip()

    statements = {insight.get("key"): insight for insight in analysis.get("insights", [])}
    for key, statement in (narrative.insight_statements or {}).items():
        insight = statements.get(key)
        if insight and _usable_text(statement, 3) and _safe_text(statement, allowed):
            insight["statement"] = statement.strip()

    verdict = analysis.get("outlook", {}).get("verdict", "")
    if (
        _usable_text(narrative.outlook_reason)
        and narrative.outlook_reason.strip().lower() != verdict.lower()
        and "verdict" not in narrative.outlook_reason.lower()
        and _numbers(narrative.outlook_reason)
        and _safe_text(narrative.outlook_reason, allowed)
    ):
        analysis.setdefault("outlook", {})["reason"] = narrative.outlook_reason.strip()
    if _usable_text(narrative.recommendation_rationale) and _safe_text(
        narrative.recommendation_rationale, allowed
    ):
        analysis.setdefault("recommendation", {})["rationale"] = narrative.recommendation_rationale.strip()
    return analysis, []


def write_brief(state: dict) -> dict:
    request = request_of(state)
    plan = plan_of(state)
    stats = state.get("stats") or {}
    analysis = state.get("analysis") or {}
    fetch_stats = state.get("fetch_stats", {})

    if not stats:
        stats = build_stats([], plan.model_dump(), market_count=fetch_stats.get("market_count"))
    if not analysis:
        analysis = compute_all(stats, plan.model_dump())

    analysis, polish_errors = _polish_analysis(state, stats, analysis)
    as_of = stats.get("as_of") or now_iso()
    run_notes = _run_notes(state, as_of)
    if polish_errors:
        run_notes["errors"] = list(run_notes.get("errors", [])) + polish_errors
    demand = stats.get("demand", {})
    compensation = stats.get("compensation", {})
    market_count = fetch_stats.get("market_count") or demand.get("market_count")

    summary = analysis.get("summary", "")
    disclosure = float(compensation.get("disclosure_rate") or 0)
    skill_coverage = float(stats.get("skill_coverage") or 0)
    summary_lower = summary.lower()
    caveats: list[str] = []
    if (
        compensation.get("median") is not None
        and disclosure < 0.5
        and "disclose pay" not in summary_lower
    ):
        caveats.append(f"only {disclosure:.0%} of ads disclose pay, so the band is directional")
    if (
        0 < skill_coverage < 0.5
        and "skill shares" not in summary_lower
        and "usable evidence" not in summary_lower
    ):
        caveats.append(f"skill shares cover the {skill_coverage:.0%} of postings with usable evidence")
    location_match = float(demand.get("location_match") or 0)
    if location_match < 0.8 and "location" not in summary_lower:
        caveats.append(
            f"only {location_match:.0%} of postings name the target location, so demand is an upper bound"
        )
    if caveats and "caveat:" not in summary_lower:
        summary = _append_caveats(summary, caveats)
    summary = compact_money(summary, compensation.get("currency", ""))

    brief = MarketBrief(
        role=title_case_role(request.role),
        location=plan.location_query or request.location,
        country=plan.country,
        currency=compensation.get("currency", ""),
        period="year",
        as_of=as_of,
        summary=summary,
        market_size_estimate=market_count,
        demand=demand,
        compensation=compensation,
        skills=stats.get("skills", []),
        skill_coverage=stats.get("skill_coverage", 0.0),
        insights=analysis.get("insights", []),
        recommendations=analysis.get("recommendation", {}),
        hiring_outlook=analysis.get("outlook", {"verdict": "Competitive", "reason": "No analysis available."}),
        run_notes=run_notes,
        method=analysis.get("method", []),
    )
    brief_dict = brief.model_dump(mode="json")
    result: dict = {
        "brief": brief_dict,
        "brief_markdown": render_brief(brief_dict),
        "run_notes": run_notes,
    }
    if polish_errors:
        result["errors"] = polish_errors
    return result
