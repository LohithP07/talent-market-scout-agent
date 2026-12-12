from __future__ import annotations

import re

GENERIC_ROLE_TOKENS = {
    "senior", "junior", "lead", "staff", "principal", "mid", "entry",
    "analyst", "engineer", "developer", "manager", "specialist", "consultant",
    "associate", "assistant", "executive", "officer", "intern", "trainee",
    "remote", "hybrid", "contract", "permanent", "full", "part", "time",
}

STOPWORDS = {
    "and", "or", "the", "a", "an", "of", "for", "in", "at", "to", "with",
    "job", "role", "position", "opening", "opportunity", "hiring",
}


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9+#.]+", (text or "").lower())
    return {w for w in words if len(w) > 1 and w not in STOPWORDS}


def is_relevant(posting: dict, plan: dict) -> tuple[bool, str]:
    title = (posting.get("title") or "").lower()
    title_norm = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9+#. ]+", " ", title)).strip()
    if not title_norm:
        return False, "empty title"

    for term in plan.get("exclude_terms", []):
        if term and term.lower() in title:
            return False, f"excluded term: {term}"

    variants = [v for v in plan.get("title_variants", []) if v]
    variant_tokens: set[str] = set()
    for variant in variants:
        vnorm = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9+#. ]+", " ", variant.lower())).strip()
        if vnorm and (vnorm == title_norm or vnorm in title_norm or title_norm in vnorm):
            return True, f"title matches '{variant}'"
        variant_tokens |= _tokens(variant) - GENERIC_ROLE_TOKENS

    distinctive_title = _tokens(title) - GENERIC_ROLE_TOKENS
    overlap = variant_tokens & distinctive_title
    if overlap:
        return True, f"title shares: {', '.join(sorted(overlap))}"

    text = f"{title} {(posting.get('description') or '').lower()}"
    hits = [t for t in plan.get("relevance_terms", []) if t and t.lower() in text]
    if len(hits) >= 2:
        return True, f"description matches: {', '.join(hits[:3])}"

    return False, "title outside the clarified role family"


def apply_relevance(postings: list[dict], plan: dict) -> tuple[list[dict], dict]:
    updated: list[dict] = []
    relevant: list[dict] = []
    excluded: list[dict] = []
    for posting in postings:
        ok, reason = is_relevant(posting, plan)
        item = {**posting, "relevant": ok, "relevance_reason": reason}
        updated.append(item)
        (relevant if ok else excluded).append(item)
    return updated, {
        "relevant": len(relevant),
        "excluded": len(excluded),
        "excluded_examples": [p.get("title", "") for p in excluded[:5]],
    }
