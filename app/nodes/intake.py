from __future__ import annotations

import re

from langgraph.types import interrupt

from app.llm import LLMOutputError, structured_call
from app.location import (
    SUPPORTED_COUNTRIES,
    country_name,
    is_broad_location,
    resolve_country,
)
from app.nodes.common import error, is_no_llm_error, now_iso, request_of
from app.prompts import CLARITY_SYSTEM, clarity_user
from app.schemas import ClarificationRecord, ClarityAssessment, HiringRequest, Question, QuestionAnswer

ROLE_FAMILIES = {
    "engineer": ["Software engineer", "Civil engineer", "Mechanical engineer", "Electrical engineer", "Other"],
    "analyst": ["Data analyst", "Business analyst", "Financial analyst", "Operations analyst", "Other"],
    "developer": ["Frontend developer", "Backend developer", "Full-stack developer", "Mobile developer", "Other"],
    "manager": ["Engineering manager", "Product manager", "Operations manager", "Marketing manager", "Other"],
    "designer": ["Product designer", "UX/UI designer", "Graphic designer", "Other"],
    "consultant": ["Management consultant", "Technical consultant", "Strategy consultant", "Other"],
    "specialist": ["Marketing specialist", "Recruiting specialist", "Operations specialist", "Other"],
}

AMBIGUOUS_ROLES = set(ROLE_FAMILIES)

# A clarification round is expensive for the user, so only these fields justify
# a pause. Anything else is an optional refinement and becomes an assumption.
MATERIAL_CLARITY_FIELDS = {"role", "role_family", "location", "country", "location_scope"}


def _role_analysis(role: str) -> dict:
    text = (role or "").strip().lower()
    tokens = re.findall(r"[a-z]+", text)
    ambiguous = text in AMBIGUOUS_ROLES
    family = ROLE_FAMILIES.get(text, [])
    return {
        "role": role,
        "tokens": tokens,
        "ambiguous": ambiguous,
        "family_options": family,
        "missing": not bool(text),
    }


def _location_analysis(location: str, country: str | None) -> dict:
    return {
        "location": location,
        "resolved_country": country,
        "broad": is_broad_location(location),
        "missing": not bool((location or "").strip()),
        "supported": bool(country),
    }


def _default_assumptions(request: HiringRequest) -> list[str]:
    assumptions: list[str] = []
    if not request.seniority:
        assumptions.append("Seniority was not specified; assumed mid-level.")
    if not request.currency:
        assumptions.append("Currency was inferred from the target country.")
    return assumptions


def intake(state: dict) -> dict:
    request = request_of(state)
    if request.raw_text and (not request.role or not request.location):
        text = request.raw_text.strip()
        parsed: HiringRequest | None = None
        try:
            parsed = structured_call(HiringRequest, "Parse a hiring request into role and location.", text)
        except LLMOutputError:
            parsed = None
        if parsed and parsed.role:
            request = parsed
        else:
            parts = [p.strip() for p in re.split(r",|\bin\b", text, maxsplit=1)]
            request = HiringRequest(
                role=parts[0] if parts else text,
                location=parts[1] if len(parts) > 1 else "",
                raw_text=text,
            )
    return {"request": request.model_dump(), "started_at": state.get("started_at") or now_iso()}


def assess_clarity(state: dict) -> dict:
    request = request_of(state)
    country = resolve_country(request.location, request.country)
    role_hint = _role_analysis(request.role)
    location_hint = _location_analysis(request.location, country)
    questions: list[Question] = []
    assumptions = _default_assumptions(request)

    if role_hint["missing"]:
        questions.append(
            Question(
                field="role",
                question="What role are you hiring for?",
                options=[],
                why="The role determines the title variants and skills we search for.",
            )
        )
    elif role_hint["ambiguous"]:
        questions.append(
            Question(
                field="role",
                question=f"Which kind of {request.role.strip().lower()} is this?",
                options=role_hint["family_options"],
                why="Different disciplines search completely different job families.",
            )
        )

    if location_hint["missing"]:
        questions.append(
            Question(
                field="location",
                question="Which location should I search?",
                options=[],
                why="Adzuna is country-specific and the location changes the market entirely.",
            )
        )
    elif not location_hint["supported"]:
        questions.append(
            Question(
                field="country",
                question="Which country or market should I search?",
                options=[country_name(c) for c in SUPPORTED_COUNTRIES],
                why="Adzuna covers a fixed set of country markets; I need to pick one.",
            )
        )
    elif location_hint["broad"]:
        if "texas" in request.location.lower():
            options = ["Texas statewide", "Austin metro", "Houston metro", "Dallas–Fort Worth metro", "Other"]
        else:
            options = ["Statewide", "Major metro", "Specific city", "Other"]
        questions.append(
            Question(
                field="location_scope",
                question=f"How broad should the {request.location.strip()} search be?",
                options=options,
                why="A state-wide search and a metro search produce different pay and demand numbers.",
            )
        )

    if questions:
        assessment = ClarityAssessment(
            needs_clarification=True,
            questions=questions[:3],
            assumptions=assumptions,
            reason="The request has a material ambiguity that changes the search.",
        )
        return {"clarity": assessment.model_dump()}

    # No deterministic gap: let the model check for semantic ambiguity.
    try:
        assessment = structured_call(
            ClarityAssessment,
            CLARITY_SYSTEM,
            clarity_user(request.model_dump(), location_hint, role_hint),
        )
    except LLMOutputError as exc:
        assessment = ClarityAssessment(
            needs_clarification=False,
            questions=[],
            assumptions=assumptions + (
                ["LLM key not configured; deterministic clarity rules used."]
                if is_no_llm_error(exc) else []
            ),
            reason="No material ambiguity detected; proceeding.",
        )
        result: dict = {"clarity": assessment.model_dump()}
        if not is_no_llm_error(exc):
            result["errors"] = [error("assess_clarity", exc)]
        return result

    material = [
        q for q in assessment.questions
        if (q.field or "").strip().lower() in MATERIAL_CLARITY_FIELDS
    ]
    dropped = [
        q for q in assessment.questions
        if (q.field or "").strip().lower() not in MATERIAL_CLARITY_FIELDS
    ]
    assessment.questions = material[:3]
    if dropped:
        fields = ", ".join(sorted({q.field.replace("_", " ") for q in dropped}))
        assumptions.append(
            f"Skipped optional clarification about {fields}; "
            "it does not change which postings are searched."
        )
    if assessment.needs_clarification and not assessment.questions:
        assessment.needs_clarification = False
        assumptions.append(
            "The model flagged a possible ambiguity but produced no material "
            "question; proceeded with defaults."
        )
    if not assessment.needs_clarification:
        assessment.questions = []
    assessment.assumptions = list(dict.fromkeys(assumptions + assessment.assumptions))
    return {"clarity": assessment.model_dump()}


def _merge_role(role: str, answer: str) -> str:
    answer = (answer or "").strip()
    if not answer:
        return role
    lower_answer = answer.lower()
    if role.lower() in lower_answer:
        return answer
    if lower_answer.endswith(role.lower()):
        return answer
    return f"{answer} {role}".strip()


def _normalise_answers(payload: dict, answers) -> dict[str, str]:
    fields = [q.get("field", "") for q in payload.get("questions", [])]
    if isinstance(answers, dict):
        return {str(k): str(v) for k, v in answers.items()}
    if isinstance(answers, str):
        return {fields[0] if fields else "details": answers}
    if isinstance(answers, list):
        return {fields[i] if i < len(fields) else f"answer_{i}": str(v) for i, v in enumerate(answers)}
    return {}


def clarify(state: dict) -> dict:
    payload = {
        "questions": state.get("clarity", {}).get("questions", []),
        "request": state.get("request", {}),
    }
    answers = interrupt(payload)
    answers = _normalise_answers(payload, answers)

    request = request_of(state)
    assumptions = list(state.get("clarity", {}).get("assumptions", []))
    qa: list[QuestionAnswer] = []

    for question in payload["questions"]:
        field = question.get("field", "")
        answer = answers.get(field, "").strip()
        if not answer:
            answer = (question.get("options") or ["Not specified"])[0]
            assumptions.append(f"No answer for '{question.get('question')}'; used '{answer}'.")
        if answer.strip().lower() in {"other", "not specified"}:
            fallback = next((o for o in (question.get("options") or []) if o.lower() != "other"), "")
            if fallback:
                answer = fallback
            assumptions.append(
                f"Answer for '{question.get('question')}' was open-ended; used '{answer or 'the original request'}'."
            )
        qa.append(QuestionAnswer(field=field, question=question.get("question", ""), answer=answer))

        if field == "role":
            request.role = _merge_role(request.role, answer)
        elif field == "location":
            request.location = re.sub(r"\s*metro$", "", answer, flags=re.I).strip()
        elif field == "location_scope":
            low = answer.lower().strip()
            # Generic scope answers ("Major metro") are not place names. Check
            # them before the "<city> metro" branch, or "Major metro" becomes
            # the city "Major" and the search leaves the market.
            if low in {"major metro", "specific city", "other"}:
                assumptions.append(
                    f"Location scope answer '{answer}' was not a specific place; searched {request.location}."
                )
            elif low == "statewide":
                assumptions.append(f"Searched {request.location} statewide.")
            elif low.endswith("metro"):
                city = re.sub(r"\s*metro$", "", answer, flags=re.I).strip()
                city = re.split(r"[–-]", city)[0].strip()
                if is_broad_location(request.location) and request.location:
                    request.location = f"{city}, {request.location}"
                else:
                    request.location = city
        elif field == "country":
            resolved = resolve_country(answer, answer)
            if resolved:
                request.country = resolved
        elif field in {"seniority", "work_mode", "currency"}:
            setattr(request, field, answer)
        elif field == "details" and answer and not request.location:
            request.location = answer

    if not request.location and request.raw_text:
        request.location = ""
    record = ClarificationRecord(rounds=1, questions=qa, assumptions=list(dict.fromkeys(assumptions)))
    return {"request": request.model_dump(), "clarification": record.model_dump()}
