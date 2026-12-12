from __future__ import annotations

import re
from collections import defaultdict

_LEGAL_SUFFIXES = {
    "inc", "inc.", "incorporated", "ltd", "ltd.", "limited", "llc", "l.l.c.",
    "corp", "corp.", "corporation", "plc", "gmbh", "ag", "sa", "s.a.",
    "pvt", "pvt.", "private", "pte", "pte.", "co", "co.", "company",
}


def normalize_company(name: str) -> str:
    text = (name or "unknown").strip().lower()
    text = re.sub(r"[^a-z0-9& ]+", " ", text)
    words = [w for w in text.split() if w and w not in _LEGAL_SUFFIXES]
    return " ".join(words).strip() or "unknown"


def normalize_title(title: str) -> str:
    text = (title or "").lower()
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"[\[\]{}|/\\,]+", " ", text)
    text = re.sub(r"\b(remote|hybrid|on[- ]?site|contract|full[- ]?time|part[- ]?time)\b", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def title_tokens(title: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9+#.]+", normalize_title(title)) if len(t) > 1}


def _shingles(text: str, size: int = 5) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {" ".join(words[i:i + size]) for i in range(max(0, len(words) - size + 1))}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def dedupe_postings(postings: list[dict]) -> tuple[list[dict], dict]:
    """Remove exact, fingerprint and near-duplicate postings.

    Returns (kept, stats). The stats are intentionally split by method so the
    brief can say what was collapsed and how.
    """
    stats = {"removed_exact": 0, "removed_fingerprint": 0, "removed_similarity": 0}
    seen_ids: set[str] = set()
    exact: list[dict] = []
    for posting in postings:
        pid = str(posting.get("id", ""))
        if pid in seen_ids:
            stats["removed_exact"] += 1
            continue
        seen_ids.add(pid)
        exact.append(posting)

    seen_fp: dict[tuple, dict] = {}
    fingerprinted: list[dict] = []
    for posting in exact:
        fp = (
            normalize_company(posting.get("company", "")),
            normalize_title(posting.get("title", "")),
            (posting.get("location") or "").strip().lower(),
            round(float(posting.get("salary_min") or 0) / 10000),
        )
        if fp in seen_fp:
            stats["removed_fingerprint"] += 1
            # keep the longer description
            existing = seen_fp[fp]
            if len(posting.get("description") or "") > len(existing.get("description") or ""):
                existing.update(posting)
            continue
        seen_fp[fp] = posting
        fingerprinted.append(posting)

    # Near-duplicates only within same title + city group, capped to avoid O(n^2)
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for posting in fingerprinted:
        groups[
            (
                normalize_company(posting.get("company", "")),
                normalize_title(posting.get("title", "")),
                (posting.get("location") or "").lower(),
            )
        ].append(posting)

    kept: list[dict] = []
    for group in groups.values():
        if len(group) == 1 or len(group) > 60:
            kept.extend(group)
            continue
        shingle_cache = [_shingles(p.get("description", "")) for p in group]
        removed: set[int] = set()
        for i in range(len(group)):
            if i in removed:
                continue
            for j in range(i + 1, len(group)):
                if j in removed:
                    continue
                if _jaccard(shingle_cache[i], shingle_cache[j]) >= 0.85:
                    removed.add(j)
        for idx, posting in enumerate(group):
            if idx not in removed:
                kept.append(posting)
            else:
                stats["removed_similarity"] += 1

    stats["duplicates_removed"] = (
        stats["removed_exact"] + stats["removed_fingerprint"] + stats["removed_similarity"]
    )
    return kept, stats
