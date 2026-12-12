from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from app.analysis.dedupe import dedupe_postings
from app.analysis.relevance import apply_relevance
from app.config import get_settings
from app.llm import LLMOutputError, structured_call, tool_call
from app.location import SUPPORTED_COUNTRIES, resolve_country
from app.nodes.common import error, is_no_llm_error, plan_of, request_of
from app.prompts import FETCH_SYSTEM, PLAN_SYSTEM, fetch_user, plan_user
from app.schemas import SearchPlan
from app.text import title_case_role
from app.tools.adzuna import search_jobs

_VARIANT_HINTS = [
    ("software engineer", ["Software Engineer", "Software Developer", "Backend Engineer", "Full Stack Engineer", "Application Developer"]),
    ("full stack", ["Full Stack Engineer", "Full Stack Developer", "Software Engineer", "Backend Engineer"]),
    ("backend", ["Backend Engineer", "Backend Developer", "Software Engineer", "API Developer"]),
    ("frontend", ["Frontend Engineer", "Frontend Developer", "React Developer", "UI Developer"]),
    ("data analyst", ["Data Analyst", "Business Data Analyst", "Analytics Analyst", "BI Analyst", "Reporting Analyst"]),
    ("business analyst", ["Business Analyst", "Business Systems Analyst", "Product Analyst", "Data Analyst"]),
    ("data engineer", ["Data Engineer", "Analytics Engineer", "ETL Developer", "Data Platform Engineer"]),
    ("data scientist", ["Data Scientist", "Machine Learning Scientist", "Applied Scientist", "Decision Scientist"]),
    ("devops", ["DevOps Engineer", "Site Reliability Engineer", "Platform Engineer", "Cloud Engineer"]),
    ("marketing", ["Marketing Manager", "Digital Marketing Manager", "Growth Marketing Manager", "Marketing Specialist"]),
    ("product manager", ["Product Manager", "Senior Product Manager", "Product Owner", "Technical Product Manager"]),
    ("nurse", ["Registered Nurse", "Staff Nurse", "RN", "Nurse Practitioner"]),
    ("warehouse", ["Warehouse Associate", "Warehouse Worker", "Picker Packer", "Forklift Operator"]),
    ("accountant", ["Accountant", "Staff Accountant", "Financial Accountant", "Accounts Executive"]),
    ("sales", ["Sales Executive", "Account Executive", "Business Development Manager", "Sales Manager"]),
]

_EXCLUDE_HINTS = [
    ("software", ["civil", "mechanical", "electrical", "structural", "chemical", "industrial"]),
    ("data analyst", ["data engineer", "software engineer", "data scientist", "data protection", "data privacy", "data governance", "market data", "policy analyst"]),
    ("business analyst", ["data engineer", "software engineer", "data scientist"]),
    ("data scientist", ["data engineer", "software engineer"]),
]


def _adjacent_role_excludes(role: str) -> list[str]:
    """Roles that share a word with the target but are a different job family.

    Adzuna titles such as "Analyst, Market Data" or "Data Protection Analyst"
    match "data" + "analyst" but are not analytics roles. Excluding them keeps
    the salary band and skill counts about the requested job.
    """
    lower = (role or "").lower()
    if "data analyst" in lower or "business intelligence" in lower or "analytics" in lower:
        return [
            "data engineer", "software engineer", "data scientist",
            "data protection", "data privacy", "data governance",
            "market data", "policy analyst",
        ]
    return []


def _fallback_variants(role: str) -> list[str]:
    lower = (role or "").lower()
    for key, variants in _VARIANT_HINTS:
        if key in lower:
            return variants
    if role:
        return [role, f"Senior {role}", f"{role} Specialist"]
    return []


def _fallback_plan(request, clarification) -> SearchPlan:
    role = request.role or ""
    lower = role.lower()
    variants = _fallback_variants(role)
    relevance_terms = [t for t in lower.replace("/", " ").split() if len(t) > 2]
    if "data" in lower or "analyst" in lower:
        relevance_terms += ["sql", "python", "analytics", "dashboard"]
    if "software" in lower or "engineer" in lower or "developer" in lower:
        relevance_terms += ["python", "java", "api", "cloud"]
    exclude: list[str] = []
    for key, terms in _EXCLUDE_HINTS:
        if key in lower:
            exclude += terms
    country = resolve_country(request.location, request.country) or (request.country or "")
    return SearchPlan(
        title_variants=variants,
        country=country,
        location_query=request.location,
        max_days_old=get_settings().default_max_days_old,
        target_postings=get_settings().max_relevant_target,
        title_only=True,
        relevance_terms=list(dict.fromkeys(relevance_terms))[:8],
        exclude_terms=list(dict.fromkeys(exclude)),
        notes="Deterministic fallback plan.",
    )


def plan_search(state: dict) -> dict:
    request = request_of(state)
    clarification = state.get("clarification") or {}
    errors: list[dict] = []
    plan: SearchPlan
    try:
        plan = structured_call(
            SearchPlan,
            PLAN_SYSTEM,
            plan_user(request.model_dump(), clarification, SUPPORTED_COUNTRIES),
        )
    except LLMOutputError as exc:
        plan = _fallback_plan(request, clarification)
        if not is_no_llm_error(exc):
            errors.append(error("plan_search", exc))
        else:
            plan.notes = (plan.notes + " No LLM key; deterministic plan used.").strip()

    resolved = resolve_country(request.location, request.country)
    if not plan.country or plan.country.lower() not in SUPPORTED_COUNTRIES:
        plan.country = (resolved or request.country or "").lower()
    # The clarified request owns the location. The planner may suggest a query
    # string, but it must not widen "Austin metro" back to "Texas" or move the
    # market after the user has answered.
    if request.location:
        plan.location_query = request.location
    elif not plan.location_query:
        plan.location_query = request.location
    if not plan.title_variants:
        plan.title_variants = _fallback_variants(request.role)
    if not plan.relevance_terms:
        plan.relevance_terms = [t for t in request.role.lower().split() if len(t) > 2]
    plan.title_variants = [title_case_role(v) for v in plan.title_variants if v and v.strip()][:6]
    plan.title_variants = [
        title_case_role(request.role) if v.lower() == (request.role or "").lower() else v
        for v in plan.title_variants
    ]
    plan.exclude_terms = list(
        dict.fromkeys([*(plan.exclude_terms or []), *_adjacent_role_excludes(request.role)])
    )
    plan.max_days_old = max(1, min(365, int(plan.max_days_old or 30)))
    # The evidence target is a product policy, not a model choice. Keep the
    # configured value so sample runs and demos are comparable.
    plan.target_postings = max(5, min(200, get_settings().max_relevant_target))
    plan.country = (plan.country or "").lower()
    result: dict = {"plan": plan.model_dump()}
    if errors:
        result["errors"] = errors
    return result


def _sanitise_args(args: dict, plan: SearchPlan) -> dict:
    allowed = {"query", "country", "location", "page", "results_per_page", "max_days_old", "title_only", "distance_km"}
    clean = {k: v for k, v in (args or {}).items() if k in allowed}
    # The plan owns the market; the model may choose queries, pages and flags,
    # but it must not silently move the search to another country or city.
    clean["country"] = plan.country
    clean["location"] = plan.location_query
    clean.setdefault("max_days_old", plan.max_days_old)
    clean.setdefault("title_only", plan.title_only)
    clean.setdefault("results_per_page", get_settings().results_per_page)
    if plan.distance_km and "distance_km" not in clean:
        clean["distance_km"] = plan.distance_km
    return clean


def _compact_tool_result(result: dict) -> str:
    sample = [
        {"title": p.get("title"), "company": p.get("company"), "location": p.get("location")}
        for p in (result.get("postings") or [])[:8]
    ]
    return json.dumps(
        {
            "query": result.get("query"),
            "count": result.get("count", 0),
            "returned": result.get("returned", 0),
            "cached": result.get("cached", False),
            "error": result.get("error"),
            "sample": sample,
        },
        default=str,
    )


def _invoke_tool(args: dict, plan: SearchPlan) -> tuple[dict, dict]:
    clean = _sanitise_args(args, plan)
    log = {
        "query": clean.get("query", ""),
        "country": clean.get("country", ""),
        "location": clean.get("location", ""),
        "page": clean.get("page", 1),
        "title_only": clean.get("title_only"),
        "results_per_page": clean.get("results_per_page"),
    }
    try:
        result = search_jobs.invoke(clean)
        log.update(
            {
                "count": result.get("count", 0),
                "returned": result.get("returned", 0),
                "cached": result.get("cached", False),
                "title_only_fallback": result.get("title_only_fallback", False),
                "error": result.get("error"),
            }
        )
        return result, log
    except Exception as exc:
        log.update({"count": 0, "returned": 0, "error": str(exc)[:300]})
        return {"error": str(exc), "postings": [], "count": 0, "returned": 0, "cached": False, "query": clean.get("query")}, log


def fetch(state: dict) -> dict:
    settings = get_settings()
    plan = plan_of(state)
    errors: list[dict] = []
    calls: list[dict] = []
    postings: list[dict] = []
    counts: list[int] = []
    cache_hits = 0

    if not plan.country or plan.country not in SUPPORTED_COUNTRIES:
        return {
            "postings": state.get("postings", []),
            "fetch_stats": {
                **state.get("fetch_stats", {}),
                "relevant": sum(1 for p in state.get("postings", []) if p.get("relevant", True)),
                "excluded": sum(1 for p in state.get("postings", []) if not p.get("relevant", True)),
            },
            "errors": [error("fetch", f"No supported country resolved for '{plan.location_query}'")],
        }

    if not settings.has_adzuna():
        existing = state.get("postings", [])
        return {
            "postings": existing,
            "fetch_stats": {
                **state.get("fetch_stats", {}),
                "relevant": sum(1 for p in existing if p.get("relevant", True)),
                "excluded": sum(1 for p in existing if not p.get("relevant", True)),
            },
            "api_calls": 0,
            "cache_hits": 0,
            "errors": [
                error(
                    "fetch",
                    "Adzuna credentials are missing; set ADZUNA_APP_ID and ADZUNA_APP_KEY in .env",
                )
            ],
        }

    budget = settings.max_tool_calls
    messages = [
        SystemMessage(content=FETCH_SYSTEM),
        HumanMessage(content=fetch_user(plan.model_dump(), budget)),
    ]

    while budget > 0:
        try:
            ai = tool_call(messages, [search_jobs])
        except LLMOutputError as exc:
            if not is_no_llm_error(exc):
                errors.append(error("fetch_llm", exc))
            break
        except Exception as exc:
            errors.append(error("fetch_llm", exc))
            break
        messages.append(ai)
        tool_calls = getattr(ai, "tool_calls", None) or []
        if not tool_calls:
            break
        for call in tool_calls:
            if budget <= 0:
                break
            args = dict(call.get("args") or {})
            result, log = _invoke_tool(args, plan)
            budget -= 1
            calls.append(log)
            if result.get("postings"):
                postings.extend(result["postings"])
            if result.get("count"):
                counts.append(int(result["count"]))
            if result.get("cached"):
                cache_hits += 1
            if result.get("error"):
                errors.append(error("search_tool", result["error"]))
            messages.append(
                ToolMessage(
                    content=_compact_tool_result(result),
                    tool_call_id=call.get("id") or f"call_{len(calls)}",
                )
            )

    # Deterministic fallback: the model may be unavailable or may not have called
    # the tool. The graph still needs a real fetch attempt.
    if not postings:
        for variant in plan.title_variants[:4]:
            if budget <= 0:
                break
            result, log = _invoke_tool(
                {
                    "query": variant,
                    "country": plan.country,
                    "location": plan.location_query,
                    "page": 1,
                    "results_per_page": settings.results_per_page,
                    "max_days_old": plan.max_days_old,
                    "title_only": plan.title_only,
                    "distance_km": plan.distance_km,
                },
                plan,
            )
            budget -= 1
            calls.append(log)
            if result.get("postings"):
                postings.extend(result["postings"])
            if result.get("count"):
                counts.append(int(result["count"]))
            if result.get("cached"):
                cache_hits += 1
            if result.get("error"):
                errors.append(error("search_tool", result["error"]))

    existing = state.get("postings", [])
    existing_stats = state.get("fetch_stats", {})
    combined = existing + postings
    deduped, dedupe_stats = dedupe_postings(combined)
    updated, relevance_stats = apply_relevance(deduped, plan.model_dump())

    fetched_total = int(existing_stats.get("fetched", 0)) + len(postings)
    duplicates_total = int(existing_stats.get("duplicates_removed", 0)) + int(dedupe_stats["duplicates_removed"])
    market_count = max([existing_stats.get("market_count") or 0, *counts]) or None
    fetch_stats = {
        "market_count": market_count,
        "fetched": fetched_total,
        "deduped": len(updated),
        "relevant": relevance_stats["relevant"],
        "excluded": relevance_stats["excluded"],
        "excluded_examples": relevance_stats["excluded_examples"],
        "duplicates_removed": duplicates_total,
        "target": plan.target_postings,
    }

    result: dict = {
        "postings": updated,
        "fetch_stats": fetch_stats,
        "api_calls": len(calls),
        "cache_hits": cache_hits,
        "tool_calls": calls,
    }
    if errors:
        result["errors"] = errors
    return result


def evaluate_results(state: dict) -> dict:
    settings = get_settings()
    plan = plan_of(state)
    stats = state.get("fetch_stats", {})
    relevant = int(stats.get("relevant", 0))
    attempts = int(state.get("attempts", 0))
    target = int(plan.target_postings or settings.max_relevant_target)
    if relevant >= target:
        status = "enough"
    elif attempts >= settings.max_search_attempts:
        status = "exhausted"
    else:
        status = "retry"
    return {"fetch_status": status, "fetch_stats": {**stats, "target": target}}


def route_results(state: dict) -> str:
    return "broaden" if state.get("fetch_status") == "retry" else "prepare_batches"


def _broaden_variants(existing: list[str], role: str) -> list[str]:
    variants = list(existing)
    for variant in _fallback_variants(role):
        if variant not in variants:
            variants.append(variant)
    if role and role.lower() not in {v.lower() for v in variants}:
        variants.append(role)
    return variants[:8]


def broaden(state: dict) -> dict:
    plan = plan_of(state)
    attempts = int(state.get("attempts", 0)) + 1
    request = request_of(state)

    plan.title_variants = _broaden_variants(plan.title_variants, request.role)
    if attempts == 1:
        plan.title_only = False
        plan.distance_km = max(plan.distance_km or 0, 50)
    elif attempts == 2:
        plan.max_days_old = max(plan.max_days_old, 90)
        plan.distance_km = max(plan.distance_km or 0, 100)

    log = {
        "attempt": attempts,
        "title_variants": plan.title_variants,
        "title_only": plan.title_only,
        "max_days_old": plan.max_days_old,
        "distance_km": plan.distance_km,
        "reason": "Too few relevant postings; broadening title matching and location radius.",
    }
    return {"plan": plan.model_dump(), "attempts": attempts, "broadening_log": [log]}
