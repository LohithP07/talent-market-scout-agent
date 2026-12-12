from __future__ import annotations

import statistics
from collections import Counter
from datetime import datetime, timezone

from app.analysis.confidence import (
    compensation_confidence,
    demand_confidence,
    evidence_confidence,
    skills_confidence,
    tag,
)
from app.analysis.dedupe import normalize_company
from app.analysis.outlook import compute_outlook
from app.analysis.salary import (
    compute_compensation,
    iqr_ratio,
    normalize_structured_salary,
    parse_salary_mentions,
)
from app.analysis.skills import count_skills, top_technical, visible_skills
from app.formatting import format_band, format_money
from app.location import country_currency, location_terms
from app.schemas import AnalysisStats


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _age_days(value: str | None, now: datetime) -> float | None:
    dt = _parse_dt(value)
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return max(0.0, (now - dt).total_seconds() / 86400.0)


def _location_match(postings: list[dict], plan: dict) -> float:
    terms = location_terms(plan.get("location_query") or "")
    if not terms:
        return 1.0
    if not postings:
        return 0.0
    matched = 0
    for posting in postings:
        text = (posting.get("location") or "").lower()
        if any(term in text for term in terms):
            matched += 1
    return round(matched / len(postings), 4)


def build_stats(
    postings: list[dict],
    plan: dict,
    *,
    market_count: int | None = None,
    fetched: int = 0,
    duplicates_removed: int = 0,
    truncated: bool = False,
) -> dict:
    now = datetime.now(timezone.utc)
    relevant = [p for p in postings if p.get("relevant", True)]
    total = len(relevant)
    currency = country_currency(plan.get("country", ""))

    ages = [age for p in relevant if (age := _age_days(p.get("created"), now)) is not None]
    median_age = round(statistics.median(ages), 2) if ages else None
    stale_share = round(sum(1 for a in ages if a > 30) / len(ages), 4) if ages else 0.0
    recent_share = round(sum(1 for a in ages if a <= 14) / len(ages), 4) if ages else 0.0

    employer_counts: Counter[str] = Counter()
    employer_display: dict[str, str] = {}
    for posting in relevant:
        key = normalize_company(posting.get("company", ""))
        employer_counts[key] += 1
        display = (posting.get("company") or "").strip()
        if not display or display.lower() in {"unknown", "n/a", "na"}:
            display = "Undisclosed employer"
        employer_display.setdefault(key, display)
    top_employers = [
        {"employer": employer_display.get(key, key), "count": count}
        for key, count in employer_counts.most_common(5)
    ]
    top5_share = round(sum(c for _, c in employer_counts.most_common(5)) / total, 4) if total else 0.0
    top1_share = round(employer_counts.most_common(1)[0][1] / total, 4) if total and employer_counts else 0.0

    skills, skill_coverage = count_skills(relevant)

    salary_records: list[dict] = []
    for posting in relevant:
        structured = normalize_structured_salary(
            posting.get("salary_min"),
            posting.get("salary_max"),
            currency or posting.get("currency", ""),
            posting.get("salary_is_predicted"),
        )
        text_ranges = parse_salary_mentions(posting.get("description", ""), currency)
        if structured and not structured.get("predicted"):
            salary_records.append(structured)
        elif text_ranges:
            salary_records.append(text_ranges[0])
        elif structured:
            salary_records.append(structured)

    compensation = compute_compensation(salary_records, total, currency)

    remote = 0
    for posting in relevant:
        blob = f"{posting.get('title', '')} {posting.get('location', '')} {posting.get('description', '')}".lower()
        if "remote" in blob or "work from home" in blob or "wfh" in blob:
            remote += 1

    demand = {
        "market_count": market_count,
        "fetched": fetched,
        "deduped": len(postings),
        "relevant": total,
        "duplicates_removed": duplicates_removed,
        "median_age_days": median_age,
        "stale_share": stale_share,
        "recent_14d_share": recent_share,
        "employer_count": len(employer_counts),
        "top_employers": top_employers,
        "top5_share": top5_share,
        "top1_share": top1_share,
        "remote_share": round(remote / total, 4) if total else 0.0,
        "location_match": _location_match(relevant, plan),
    }

    notes: list[str] = []
    if truncated:
        notes.append("Posting set was capped before analysis; see run notes.")
    if total == 0:
        notes.append("No relevant postings found; the brief is not usable.")
    if skill_coverage < 0.5:
        notes.append(
            f"Only {skill_coverage:.0%} of postings yielded skill evidence; "
            "Adzuna truncates descriptions, so skill shares cover those postings only."
        )
    if demand["location_match"] < 0.8:
        notes.append(
            f"Only {demand['location_match']:.0%} of postings match the target location string; the market scope may be wider."
        )

    stats = AnalysisStats(
        as_of=now.isoformat(),
        role=(plan.get("title_variants") or [""])[0],
        demand=demand,
        compensation=compensation,
        skills=skills,
        skill_coverage=skill_coverage,
        truncated=truncated,
        notes=notes,
        evidence_ids=[str(p.get("id")) for p in relevant[:40]],
        market_count=market_count,
    )
    return stats.model_dump()


def build_insights(stats: dict) -> list[dict]:
    demand = stats["demand"]
    comp = stats["compensation"]
    skills = stats.get("skills", [])
    relevant = int(demand.get("relevant") or 0)
    evidence = stats.get("evidence_ids", [])[:10]
    currency = comp.get("currency", "")
    insights: list[dict] = []

    if relevant == 0:
        return [
            {
                "key": "no_data",
                "statement": "No relevant postings were found, so no market finding can be supported.",
                "confidence": "Low",
                "evidence_count": 0,
                "evidence_ids": [],
                "rationale": "n=0 relevant postings.",
            }
        ]

    location_match = float(demand.get("location_match") or 0)
    conf, why = demand_confidence(relevant, location_match)
    market_part = (
        f"; Adzuna reports **{demand['market_count']:,}** matching ads for the primary query"
        if demand.get("market_count")
        else ""
    )
    insights.append(
        {
            "key": "demand_volume",
            "statement": (
                f"**{relevant}** relevant postings were analysed from **{demand.get('fetched', 0)}** fetched"
                f"{market_part}, after **{demand.get('duplicates_removed', 0)}** duplicates were removed."
            ),
            "confidence": conf,
            "evidence_count": relevant,
            "evidence_ids": evidence,
            "rationale": why,
        }
    )

    if location_match < 0.8:
        insights.append(
            {
                "key": "location_scope",
                "statement": (
                    f"Only **{location_match:.0%}** of analysed postings explicitly name the target "
                    "location; the rest may be nearby, remote or mislabelled. Treat the demand "
                    "count as an upper bound on the local market."
                ),
                "confidence": "Low",
                "evidence_count": relevant,
                "evidence_ids": evidence,
                "rationale": f"Location match {location_match:.2f}; below the 0.80 scope threshold.",
            }
        )

    conf, why = demand_confidence(relevant, location_match)
    insights.append(
        {
            "key": "demand_recency",
            "statement": (
                f"**{demand.get('recent_14d_share', 0):.0%}** of relevant postings were created in the last "
                f"14 days; the median age is **{demand.get('median_age_days') or 0:.1f}** days."
            ),
            "confidence": conf,
            "evidence_count": relevant,
            "evidence_ids": evidence,
            "rationale": why,
        }
    )

    if demand.get("top_employers"):
        names = ", ".join(
            f"{item['employer']} ({item['count']})" for item in demand["top_employers"][:3]
        )
        conf, why = evidence_confidence(relevant, 0.95)
        insights.append(
            {
                "key": "demand_employers",
                "statement": (
                    f"**{demand.get('employer_count', 0)}** distinct employers are hiring; the top employers are "
                    f"{names}. The top 5 account for **{demand.get('top5_share', 0):.0%}** of postings."
                ),
                "confidence": conf,
                "evidence_count": relevant,
                "evidence_ids": evidence,
                "rationale": why,
            }
        )

    ratio = iqr_ratio(comp)
    conf, why = compensation_confidence(
        int(comp.get("n_disclosed") or 0),
        float(comp.get("disclosure_rate") or 0),
        ratio,
    )
    if comp.get("median") is not None:
        statement = (
            f"Median disclosed salary is **{format_money(comp['median'], currency)}** "
            f"(IQR **{format_band(comp.get('p25'), comp.get('p75'), currency)}**) "
            f"from **{comp.get('n_disclosed', 0)}** postings."
        )
    else:
        statement = (
            f"Too few postings disclose pay to estimate a salary band "
            f"(**{comp.get('n_disclosed', 0)}** disclosed salaries)."
        )
    insights.append(
        {
            "key": "compensation_median",
            "statement": statement,
            "confidence": conf,
            "evidence_count": int(comp.get("n_disclosed") or 0),
            "evidence_ids": evidence,
            "rationale": why,
        }
    )

    conf = tag(relevant, consistency=1.0, data_quality=1.0)
    insights.append(
        {
            "key": "compensation_disclosure",
            "statement": (
                f"**{float(comp.get('disclosure_rate') or 0):.0%}** of relevant postings disclose pay; "
                f"**{float(comp.get('predicted_share') or 0):.0%}** carry Adzuna-predicted salaries, "
                "which are excluded from the median."
            ),
            "confidence": conf,
            "evidence_count": relevant,
            "evidence_ids": evidence,
            "rationale": f"Pay-disclosure fact across n={relevant} postings.",
        }
    )

    technical = visible_skills(skills, 3, stats.get("role", ""))
    if technical:
        top = technical[:3]
        parts = ", ".join(f"**{s['skill']}** ({s['share']:.0%})" for s in top)
        conf, why = skills_confidence(
            max(1, round(float(stats.get("skill_coverage") or 0) * relevant)),
            float(top[0]["share"]),
            float(stats.get("skill_coverage") or 0),
        )
        insights.append(
            {
                "key": "skills_top",
                "statement": f"The most requested skills are {parts}.",
                "confidence": conf,
                "evidence_count": max(1, round(float(stats.get("skill_coverage") or 0) * relevant)),
                "evidence_ids": evidence,
                "rationale": why,
            }
        )
    return insights


def build_recommendations(stats: dict, plan: dict) -> dict:
    skills = stats.get("skills", [])
    variants = [v for v in plan.get("title_variants", []) if v]
    role_for_skills = variants[0] if variants else ""
    top = top_technical(skills, 5, role_for_skills)
    base = variants[0] if variants else plan.get("location_query", "")
    title = base
    if top:
        missing = [s for s in top[:2] if s.lower() not in title.lower()]
        if missing:
            title = f"{base} ({'/'.join(missing)})"

    comp = stats.get("compensation", {})
    currency = comp.get("currency", "")
    low = comp.get("p25")
    high = comp.get("p75")
    if low is not None and high is not None:
        rationale = (
            "Title reflects the primary search wording; the band is the middle 50% of disclosed salaries; "
            "the skills are the most frequently requested technical skills."
        )
    else:
        rationale = (
            "Title reflects the primary search wording; a pay band is omitted because too few postings "
            "disclose salary. Skills are the most frequently requested technical skills."
        )
    return {
        "title": title,
        "title_variants": variants,
        "salary_band_low": low,
        "salary_band_high": high,
        "currency": currency,
        "top_skills": top,
        "rationale": rationale,
    }


def build_summary(stats: dict, outlook: dict, recommendation: dict) -> str:
    demand = stats["demand"]
    comp = stats["compensation"]
    skills = visible_skills(stats.get("skills", []), 3, stats.get("role", ""))
    currency = comp.get("currency", "")
    role = recommendation.get("title", "the role")
    verdict = outlook.get("verdict", "Competitive").lower()

    if int(demand.get("relevant") or 0) == 0:
        return (
            f"No relevant postings were found for {role} in the target market. "
            "The market cannot be assessed from this search; try a broader role, location or date window."
        )

    sentence1 = (
        f"Demand for {role} is {verdict}: {demand.get('relevant', 0)} relevant postings from "
        f"{demand.get('employer_count', 0)} employers, with a median age of "
        f"{demand.get('median_age_days') or 0:.1f} days."
    )
    if comp.get("median") is not None:
        disclosure = float(comp.get("disclosure_rate") or 0)
        if int(comp.get("n_disclosed") or 0) >= 25 and disclosure >= 0.5:
            caveat = (
                f"{disclosure:.0%} of ads disclose pay, so the band is based on a broad sample."
            )
        elif disclosure >= 0.2:
            caveat = (
                f"only {disclosure:.0%} of ads disclose pay, so treat the band as directional."
            )
        else:
            caveat = (
                f"only {disclosure:.0%} of ads disclose pay, so treat the band as indicative."
            )
        sentence2 = (
            f"Disclosed pay has a median of {format_money(comp['median'], currency)} "
            f"(IQR {format_band(comp.get('p25'), comp.get('p75'), currency)}) from "
            f"{comp.get('n_disclosed', 0)} postings; {caveat}"
        )
    else:
        sentence2 = (
            f"Only {comp.get('n_disclosed', 0)} postings disclose pay, so a reliable salary band cannot be set."
        )
    if skills:
        names = [s["skill"] for s in skills[:3]]
        if len(names) == 1:
            skill_text = names[0]
        elif len(names) == 2:
            skill_text = f"{names[0]} and {names[1]}"
        else:
            skill_text = f"{names[0]}, {names[1]} and {names[2]}"
        sentence3 = f"The most requested skills are {skill_text}; lead the job description with them."
    else:
        sentence3 = ""
    return " ".join(s for s in (sentence1, sentence2, sentence3) if s)


def build_method(stats: dict, plan: dict) -> list[str]:
    return [
        f"Source: Adzuna API, retrieved {stats.get('as_of', '')[:19]} UTC.",
        f"Window: postings up to {plan.get('max_days_old', 30)} days old; query variants: "
        + ", ".join(plan.get("title_variants", [])),
        "Dedupe: exact id, company+title+location fingerprint, and 5-gram description similarity (Jaccard >= 0.85).",
        "Salary: disclosed structured values plus salary strings parsed from descriptions; predicted salaries excluded; annualised to the local currency.",
        "Confidence: computed from evidence count, consistency and data quality (see app/analysis/confidence.py).",
        "Relevance: title-family matching plus description terms; excluded postings are reported in run notes.",
    ]


def compute_all(stats: dict, plan: dict) -> dict:
    insights = build_insights(stats)
    recommendation = build_recommendations(stats, plan)
    outlook = compute_outlook(stats["demand"], stats["compensation"])
    summary = build_summary(stats, outlook, recommendation)
    return {
        "insights": insights,
        "recommendation": recommendation,
        "outlook": outlook,
        "summary": summary,
        "method": build_method(stats, plan),
    }
