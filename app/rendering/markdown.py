from __future__ import annotations

from app.analysis.skills import visible_skills
from app.formatting import format_band, format_money


def _pct(value: float | None) -> str:
    return f"{(value or 0) * 100:.0f}%"


def render_brief(brief: dict) -> str:
    demand = brief.get("demand", {})
    comp = brief.get("compensation", {})
    rec = brief.get("recommendations", {})
    outlook = brief.get("hiring_outlook", {})
    notes = brief.get("run_notes", {})
    currency = comp.get("currency", "")

    lines: list[str] = []
    lines.append(f"# Talent Market Brief — {brief.get('role', '')} in {brief.get('location', '')}")
    lines.append("")
    lines.append(
        f"*As of {str(brief.get('as_of', ''))[:19].replace('T', ' ')} UTC · "
        f"Source: Adzuna · {brief.get('country', '').upper()}*"
    )
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(brief.get("summary", "") or "No summary available.")
    lines.append("")

    lines.append("## Market snapshot")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---:|")
    if brief.get("market_size_estimate"):
        lines.append(f"| Ads reported for the primary query | {brief['market_size_estimate']:,} |")
    lines.append(f"| Postings fetched | {demand.get('fetched', 0):,} |")
    lines.append(f"| Relevant postings analysed | {demand.get('relevant', 0):,} |")
    lines.append(f"| Duplicates removed | {demand.get('duplicates_removed', 0):,} |")
    lines.append(f"| Distinct employers | {demand.get('employer_count', 0):,} |")
    lines.append(f"| Median posting age | {demand.get('median_age_days') or 0:.1f} days |")
    lines.append(f"| Posted in last 14 days | {_pct(demand.get('recent_14d_share'))} |")
    lines.append(f"| Remote-friendly | {_pct(demand.get('remote_share'))} |")
    lines.append(f"| Location match | {_pct(demand.get('location_match'))} |")
    lines.append("")

    if demand.get("top_employers"):
        lines.append("**Top employers/recruiters:** " + ", ".join(
            f"{item['employer']} ({item['count']})" for item in demand["top_employers"]
        ))
        lines.append("")

    lines.append("## Compensation")
    lines.append("")
    if comp.get("median") is not None:
        lines.append("| Metric | Value |")
        lines.append("|---|---:|")
        lines.append(f"| Median | {format_money(comp['median'], currency)} |")
        lines.append(f"| Middle 50% | {format_band(comp.get('p25'), comp.get('p75'), currency)} |")
        lines.append(f"| Postings with disclosed pay | {comp.get('n_disclosed', 0)} |")
        lines.append(f"| Pay disclosure rate | {_pct(comp.get('disclosure_rate'))} |")
        lines.append(f"| Predicted-salary share | {_pct(comp.get('predicted_share'))} |")
        lines.append("")
        lines.append(
            "Predicted salaries are excluded from the median. "
            + (
                f"{_pct(comp.get('disclosure_rate'))} disclosure means the band is based on a broad sample."
                if comp.get("n_disclosed", 0) >= 25 and comp.get("disclosure_rate", 0) >= 0.5
                else f"{_pct(comp.get('disclosure_rate'))} disclosure means the band is directional."
            )
        )
    else:
        lines.append(
            "Not enough postings disclose salary to estimate a reliable band. "
            f"{comp.get('n_disclosed', 0)} disclosed salaries were found."
        )
    lines.append("")

    skills = visible_skills(brief.get("skills", []), 10, brief.get("role", ""))
    if skills:
        lines.append("## Most requested skills")
        lines.append("")
        lines.append("| Skill | Postings | Share |")
        lines.append("|---|---:|---:|")
        for skill in skills:
            lines.append(f"| {skill['skill']} | {skill['count']} | {skill['share']:.0%} |")
        lines.append("")
        coverage = brief.get("skill_coverage")
        if coverage is not None:
            lines.append(
                f"Shares cover the {coverage:.0%} of analysed postings that yielded skill "
                "evidence. Adzuna truncates descriptions, so missing text is not proof a "
                "skill was absent."
            )
            lines.append("")

    if brief.get("insights"):
        lines.append("## Insights")
        lines.append("")
        for insight in brief["insights"]:
            conf = insight.get("confidence", "Low")
            n = insight.get("evidence_count", 0)
            lines.append(f"- **[{conf} · n={n}]** {insight.get('statement', '')}")
        lines.append("")

    lines.append("## Recommendations")
    lines.append("")
    lines.append(f"- **Suggested title:** {rec.get('title', 'n/a')}")
    if rec.get("salary_band_low") is not None:
        lines.append(
            f"- **Salary band:** {format_band(rec.get('salary_band_low'), rec.get('salary_band_high'), currency)}"
        )
    else:
        lines.append("- **Salary band:** unavailable — too few disclosed salaries")
    if rec.get("top_skills"):
        lines.append("- **Lead with:** " + ", ".join(rec["top_skills"]))
    if rec.get("title_variants"):
        lines.append("- **Title variants to test:** " + ", ".join(rec["title_variants"]))
    if rec.get("rationale"):
        lines.append(f"- {rec['rationale']}")
    lines.append("")

    lines.append("## Hiring outlook")
    lines.append("")
    lines.append(f"**{outlook.get('verdict', 'Competitive')}** — {outlook.get('reason', '')}")
    lines.append("")

    lines.append("## Run notes")
    lines.append("")
    questions = notes.get("questions", [])
    if questions:
        lines.append("**Questions asked and answers:**")
        for qa in questions:
            lines.append(f"- {qa.get('question')} → **{qa.get('answer')}**")
    else:
        lines.append("- No clarifying questions were needed; the request was specific.")
    lines.append(f"- Postings fetched: {notes.get('postings_fetched', 0)}; analysed: {notes.get('postings_analysed', 0)}; "
                 f"duplicates removed: {notes.get('duplicates_removed', 0)}.")
    lines.append(f"- Broadening attempts: {notes.get('retries_used', 0)}; API calls: {notes.get('api_calls', 0)}; "
                 f"cache hits: {notes.get('cache_hits', 0)}.")
    if notes.get("assumptions"):
        lines.append("**Assumptions:**")
        for assumption in notes["assumptions"]:
            lines.append(f"- {assumption}")
    if notes.get("errors"):
        lines.append(f"**Non-fatal errors:** {len(notes['errors'])} (see JSON for details).")
    lines.append("")

    if brief.get("method"):
        lines.append("## Method")
        lines.append("")
        for item in brief["method"]:
            lines.append(f"- {item}")
        lines.append("")

    lines.append("---")
    lines.append(
        "*Generated by Talent Market Scout Agent · Jobs data by Adzuna · "
        "Confidence tags are heuristic, not statistical guarantees.*"
    )
    return "\n".join(lines).strip() + "\n"
