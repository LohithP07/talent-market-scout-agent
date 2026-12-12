"""Civic Green presentation blocks for the Streamlit UI.

The layout is plain HTML/CSS so the brief can be as dense as a report without
fighting Streamlit's widget styles. Every value that comes from a run is
escaped before it is placed in markup.
"""

from __future__ import annotations

import html
import re

from app.analysis.skills import visible_skills
from app.formatting import format_band, format_money

REPO = "https://github.com/LohithP07/talent-market-scout-agent"
SAMPLES_URL = f"{REPO}/tree/main/samples"
SAMPLE_LONDON_URL = f"{SAMPLES_URL}/clear_data_analyst_london"
SAMPLE_TEXAS_URL = f"{SAMPLES_URL}/ambiguous_engineer_texas"
METHOD_URL = f"{REPO}#method"

_MARK = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
    '<circle cx="12" cy="12" r="8.8" stroke="#FFFFFF" stroke-width="1.7"/>'
    '<path d="M15.5 8.5l-2.1 5-5.1 2.1 2.1-5.1 5.1-2z" fill="#FFFFFF"/>'
    "</svg>"
)

_SEARCH_ICON = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.9" stroke-linecap="round" aria-hidden="true">'
    '<circle cx="11" cy="11" r="6.4"/><path d="M15.8 15.8L20 20"/></svg>'
)
_GRID_ICON = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.7" aria-hidden="true">'
    '<rect x="3.5" y="3.5" width="7" height="7" rx="1.6"/>'
    '<rect x="13.5" y="3.5" width="7" height="7" rx="1.6"/>'
    '<rect x="3.5" y="13.5" width="7" height="7" rx="1.6"/>'
    '<rect x="13.5" y="13.5" width="7" height="7" rx="1.6"/></svg>'
)
_DOC_ICON = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M6 3.5h8l4 4v13H6z"/><path d="M14 3.5v4h4"/><path d="M9 12.5h6M9 16.5h5"/></svg>'
)


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def rich(text: object) -> str:
    """Escape text, then turn **bold** runs into <strong>."""
    escaped = esc(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)


def pct(value: float | None) -> str:
    return f"{(value or 0) * 100:.0f}%"


def initials(role: str) -> str:
    words = [word for word in (role or "").split() if word]
    return "".join(word[0] for word in words[:2]).upper() or "TM"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------


def appbar_html() -> str:
    return f"""
<div class="tms-appbar">
  <span class="tms-mark">{_MARK}</span>
  <span class="tms-appbar-name">Talent Market Scout</span>
  <span class="tms-pill"><i></i>Live Adzuna data</span>
</div>
"""


def sidebar_html(*, llm_ok: bool, adzuna_ok: bool) -> str:
    llm_class = "ok" if llm_ok else "warn"
    adzuna_class = "ok" if adzuna_ok else "warn"
    llm_text = "LLM connected" if llm_ok else "LLM fallback mode"
    adzuna_text = "Adzuna connected" if adzuna_ok else "Adzuna key missing"
    return f"""
<div class="tms-sidebar">
  <div class="tms-nav-label">Workspace</div>
  <div class="tms-nav">
    <span class="tms-nav-item active">{_SEARCH_ICON}Search</span>
    <a class="tms-nav-item" href="{SAMPLES_URL}" target="_blank" rel="noreferrer">{_GRID_ICON}Samples</a>
    <a class="tms-nav-item" href="{METHOD_URL}" target="_blank" rel="noreferrer">{_DOC_ICON}Method</a>
  </div>
  <div class="tms-nav-label tms-nav-label-gap">Recent</div>
  <a class="tms-sample" href="{SAMPLE_LONDON_URL}" target="_blank" rel="noreferrer">
    <span class="tms-avatar">D</span>
    <span class="tms-sample-copy"><b>Data Analyst · London</b><em>Brief · 12 Dec</em></span>
  </a>
  <a class="tms-sample" href="{SAMPLE_TEXAS_URL}" target="_blank" rel="noreferrer">
    <span class="tms-avatar amber">E</span>
    <span class="tms-sample-copy"><b>Engineer · Texas</b><em>Paused · 12 Dec</em></span>
  </a>
  <div class="tms-runtime">
    <div class="tms-runtime-head"><span>Runtime</span><span class="tms-live"><i></i>Live</span></div>
    <div class="tms-runtime-row"><span class="tms-dot {llm_class}"></span>{llm_text}</div>
    <div class="tms-runtime-row"><span class="tms-dot {adzuna_class}"></span>{adzuna_text}</div>
  </div>
</div>
"""


# ---------------------------------------------------------------------------
# Page header
# ---------------------------------------------------------------------------


def pagebar_html(parts: list[str], status: str = "") -> str:
    spans = []
    for index, part in enumerate(parts):
        if index < len(parts) - 1:
            spans.append(f"<span>{esc(part)}</span><span class='tms-sep'>/</span>")
        else:
            spans.append(f"<b>{esc(part)}</b>")
    status_markup = f"<div class='tms-status'>{esc(status)}</div>" if status else ""
    return f"<div class='tms-pagebar'><div class='tms-crumbs'>{''.join(spans)}</div>{status_markup}</div>"


# ---------------------------------------------------------------------------
# Intake
# ---------------------------------------------------------------------------


def intake_hero_html() -> str:
    return """
<div class="tms-hero">
  <div class="tms-eyebrow"><i></i>Talent market brief</div>
  <div class="tms-h1">Know the market<br>before you write the ad.</div>
  <p class="tms-lede">Search live postings, see what employers pay, and leave with a brief your client can act on.</p>
  <div class="tms-proofs">
    <div class="tms-proof"><span class="tms-proof-mark">✓</span><span><b>Real postings</b><em>Live Adzuna index</em></span></div>
    <div class="tms-proof"><span class="tms-proof-mark">£</span><span><b>Disclosed pay only</b><em>No modelled salaries</em></span></div>
    <div class="tms-proof"><span class="tms-proof-mark">n=</span><span><b>Evidence counts</b><em>Every claim has n=</em></span></div>
  </div>
</div>
"""


def intake_card_head_html() -> str:
    return """
<div class="tms-card-head">
  <div class="tms-card-top"><span>New brief</span><span class="tms-step">Step 1 of 3</span></div>
  <div class="tms-card-title">New market brief</div>
  <p class="tms-card-sub">One role and one location is enough to start.</p>
</div>
"""


def latest_brief_html() -> str:
    return f"""
<div class="tms-latest">
  <div class="tms-latest-id">
    <span class="tms-mini-label">Sample brief</span>
    <b>Data Analyst · London</b>
    <em>12 Dec 2026 · 09:41</em>
  </div>
  <p class="tms-latest-copy">Demand is competitive: 69 relevant postings from 57 employers. Disclosed pay has a median of £78k from 34 postings; skills skew to SQL, Power BI and Excel.</p>
  <div class="tms-latest-stats">
    <div><span>Postings</span><b>69</b></div>
    <div><span>Median pay</span><b>£78k</b></div>
    <div><span>Outlook</span><b>Competitive</b></div>
  </div>
  <a class="tms-latest-open" href="{SAMPLE_LONDON_URL}" target="_blank" rel="noreferrer">Open sample →</a>
</div>
"""


# ---------------------------------------------------------------------------
# Clarify
# ---------------------------------------------------------------------------


def clarify_head_html() -> str:
    return """
<div class="tms-hero tms-hero-tight">
  <div class="tms-eyebrow"><i></i>Clarify</div>
  <div class="tms-h1">A little more detail<br>will sharpen the search.</div>
  <p class="tms-lede">Two quick answers keep the run focused on the right market.</p>
</div>
"""


def clarify_context_html(role: str, location: str, count: int, thread: str) -> str:
    label = f"{role} · {location}".strip(" ·")
    return f"""
<div class="tms-context">
  <span class="tms-avatar">{initials(role)}</span>
  <span class="tms-context-copy"><b>{esc(label)}</b><em>{count} question{'s' if count != 1 else ''} · draft saved</em></span>
  <span class="tms-badge amber">Paused</span>
  <span class="tms-context-thread">Thread {esc(thread)}</span>
  <span class="tms-step">Step 2 of 3</span>
</div>
"""


def question_head_html(index: int, label: str, question: str, why: str) -> str:
    why_html = f"<div class='tms-q-help'>{esc(why)}</div>" if why else ""
    return f"""
<div class="tms-q-head">
  <div class="tms-q-num"><span>{index}</span>{esc(label)}</div>
  <div class="tms-q-title">{esc(question)}</div>
  {why_html}
</div>
"""


def why_pause_html(count: int, thread: str, request_label: str) -> str:
    return f"""
<div class="tms-why">
  <div class="tms-why-head"><i></i>Why we pause</div>
  <div class="tms-why-title">Two details change the search.</div>
  <ol class="tms-why-list">
    <li>Answers change the title variants we search and how wide the market scope becomes. The original request is kept.</li>
    <li>Your answers and the fetched postings stay on the same thread. The run resumes from this pause; it does not start again.</li>
  </ol>
  <div class="tms-thread">
    <div class="tms-thread-label"><span class="tms-pause-mark"><i></i><i></i></span>On this thread</div>
    <div class="tms-thread-title">{esc(request_label)}</div>
    <div class="tms-thread-meta">Thread {esc(thread)} · paused</div>
  </div>
  <div class="tms-why-note">{count} question{'s' if count != 1 else ''} this run · answers are stored with the brief.</div>
</div>
"""


# ---------------------------------------------------------------------------
# Brief
# ---------------------------------------------------------------------------


def brief_head_html(brief: dict, thread: str) -> str:
    role = brief.get("role", "")
    location = brief.get("location", "")
    country = (brief.get("country") or "").upper()
    return f"""
<div class="tms-brief-head">
  <div class="tms-eyebrow"><i></i>Market brief</div>
  <div class="tms-brief-title">{esc(role)} · {esc(location)}</div>
  <div class="tms-brief-sub">Adzuna · {esc(country)} · Thread {esc(thread)}</div>
</div>
"""


def _select_insights(insights: list[dict], limit: int = 4) -> list[dict]:
    wanted = ["demand_volume", "compensation_median", "compensation_disclosure", "skills_top"]
    chosen: list[dict] = []
    for key in wanted:
        for insight in insights:
            if insight.get("key") == key and insight not in chosen:
                chosen.append(insight)
                break
    for insight in insights:
        if len(chosen) >= limit:
            break
        if insight not in chosen:
            chosen.append(insight)
    return chosen[:limit]


def _insight_card(insight: dict) -> str:
    confidence = insight.get("confidence", "Low")
    css = {"High": "high", "Medium": "medium", "Low": "low"}.get(confidence, "low")
    count = insight.get("evidence_count", 0)
    return f"""
<div class="tms-insight">
  <div class="tms-insight-top">
    <p>{rich(insight.get('statement', ''))}</p>
    <span class="tms-chip {css}">{esc(confidence)}</span>
  </div>
  <div class="tms-insight-meta">n={int(count)} postings</div>
</div>
"""


def _skill_row(skill: dict, max_share: float) -> str:
    share = float(skill.get("share") or 0)
    width = max(6.0, (share / max_share) * 100) if max_share else 6.0
    return f"""
<div class="tms-skill">
  <div class="tms-skill-row"><span>{esc(skill.get('skill', ''))}</span><b>{pct(share)}</b></div>
  <div class="tms-bar"><i style="width:{width:.1f}%"></i></div>
</div>
"""


def brief_body_html(brief: dict) -> str:
    demand = brief.get("demand") or {}
    comp = brief.get("compensation") or {}
    rec = brief.get("recommendations") or {}
    outlook = brief.get("hiring_outlook") or {}
    notes = brief.get("run_notes") or {}
    currency = comp.get("currency") or brief.get("currency") or ""
    relevant = int(demand.get("relevant") or 0)
    skills = visible_skills(brief.get("skills") or [], 6, brief.get("role", ""))
    max_share = max((float(skill.get("share") or 0) for skill in skills), default=0.0)
    evidence_postings = round((brief.get("skill_coverage") or 0) * relevant)

    median = comp.get("median")
    median_label = format_money(median, currency) if median is not None else "—"
    band_label = (
        format_band(comp.get("p25"), comp.get("p75"), currency)
        if median is not None
        else "no disclosed band"
    )
    disclosure = pct(comp.get("disclosure_rate"))
    coverage = pct(brief.get("skill_coverage"))

    insight_cards = "".join(_insight_card(insight) for insight in _select_insights(brief.get("insights") or []))
    skill_rows = "".join(_skill_row(skill, max_share) for skill in skills) or (
        "<div class='tms-note'>No skill evidence was extracted from this sample.</div>"
    )

    verdict = outlook.get("verdict", "Competitive")
    verdict_css = {"Favourable": "high", "Competitive": "medium", "Hard to fill": "low"}.get(verdict, "medium")
    questions = notes.get("questions") or []
    question_text = (
        f"{len(questions)} clarifying question{'s' if len(questions) != 1 else ''} answered"
        if questions
        else "No clarifying questions needed"
    )
    duration = notes.get("duration_seconds")
    duration_text = f"{float(duration):.0f}s run" if duration else ""

    return f"""
<div class="tms-brief">
  <div class="tms-summary">
    <div class="tms-mini-label">Summary</div>
    <p>{rich(brief.get('summary', ''))}</p>
  </div>

  <div class="tms-kpis">
    <div class="tms-kpi"><span>Relevant postings</span><b>{relevant}</b><em>from {int(demand.get('employer_count') or 0)} employers</em></div>
    <div class="tms-kpi"><span>Median pay</span><b>{median_label}</b><em>IQR {band_label}</em></div>
    <div class="tms-kpi"><span>Pay disclosure</span><b>{disclosure}</b><em>{int(comp.get('n_disclosed') or 0)} of {relevant} postings</em></div>
    <div class="tms-kpi"><span>Skill evidence</span><b>{coverage}</b><em>{evidence_postings} of {relevant} postings</em></div>
  </div>

  <div class="tms-two">
    <section class="tms-panel">
      <div class="tms-panel-head"><h3>Market signals</h3><span>{len(_select_insights(brief.get('insights') or []))} insights · evidence counted</span></div>
      {insight_cards}
    </section>
    <section class="tms-panel">
      <div class="tms-panel-head"><h3>Skills employers ask for</h3><span>{evidence_postings} postings with evidence</span></div>
      {skill_rows}
      <div class="tms-note">Shares cover the {coverage} of postings that yielded skill evidence; Adzuna truncates descriptions.</div>
    </section>
  </div>

  <div class="tms-two">
    <section class="tms-position">
      <div class="tms-mini-label">Recommended positioning</div>
      <div class="tms-position-grid">
        <div><span>Suggested title</span><b>{esc(rec.get('title', '—'))}</b></div>
        <div><span>Suggested band</span><b>{format_band(rec.get('salary_band_low'), rec.get('salary_band_high'), currency)}</b></div>
        <div><span>Lead with</span><b>{esc(' · '.join(rec.get('top_skills') or []) or '—')}</b></div>
      </div>
    </section>
    <section class="tms-outlook">
      <div class="tms-outlook-head"><div class="tms-mini-label">Hiring outlook</div><span class="tms-chip {verdict_css}">{esc(verdict)}</span></div>
      <p>{rich(outlook.get('reason', ''))}</p>
    </section>
  </div>

  <div class="tms-runstrip">
    <span>{question_text} · {int(notes.get('postings_fetched') or 0)} fetched · {int(notes.get('duplicates_removed') or 0)} duplicates removed · {len(notes.get('assumptions') or [])} assumptions</span>
    <span>{esc(duration_text)}</span>
  </div>
</div>
"""


def evidence_intro_html(brief: dict) -> str:
    demand = brief.get("demand") or {}
    notes = brief.get("run_notes") or {}
    return f"""
<div class="tms-evidence">
  <div class="tms-eyebrow"><i></i>Evidence</div>
  <div class="tms-h2">Every figure traces to a posting.</div>
  <p class="tms-lede">The brief analysed {int(demand.get('relevant') or 0)} relevant postings and removed
  {int(demand.get('duplicates_removed') or 0)} duplicates. Rows are the postings behind the counts;
  predicted salaries are shown only as reported by Adzuna.</p>
  <div class="tms-runstrip"><span>Source: {esc(notes.get('data_source') or 'Adzuna')} · Model: {esc(notes.get('model') or 'deterministic fallback')}</span></div>
</div>
"""


def run_notes_html(brief: dict) -> str:
    notes = brief.get("run_notes") or {}
    questions = notes.get("questions") or []
    assumptions = notes.get("assumptions") or []
    errors = notes.get("errors") or []
    answers = "".join(
        f"<li><span>{esc(item.get('question'))}</span><b>{esc(item.get('answer'))}</b></li>"
        for item in questions
    )
    assumption_items = "".join(f"<li>{esc(item)}</li>" for item in assumptions) or "<li>None recorded.</li>"
    error_block = (
        "<div class='tms-errors'><b>Non-fatal errors</b><ul>"
        + "".join(f"<li>{esc(item.get('stage'))}: {esc(item.get('error'))[:220]}</li>" for item in errors)
        + "</ul></div>"
        if errors
        else "<p class='tms-note'>No non-fatal errors in this run.</p>"
    )
    answer_label = f"{len(questions)} answers" if questions else "none needed"
    return f"""
<div class="tms-notes">
  <section class="tms-panel">
    <div class="tms-panel-head"><h3>Questions asked</h3><span>{answer_label}</span></div>
    <ul class="tms-qa">{answers or "<li><span>No clarifying questions were needed; the request was specific.</span></li>"}</ul>
  </section>
  <section class="tms-panel">
    <div class="tms-panel-head"><h3>Run facts</h3><span>auditable</span></div>
    <div class="tms-facts">
      <div><span>Postings fetched</span><b>{int(notes.get('postings_fetched') or 0)}</b></div>
      <div><span>Postings analysed</span><b>{int(notes.get('postings_analysed') or 0)}</b></div>
      <div><span>Duplicates removed</span><b>{int(notes.get('duplicates_removed') or 0)}</b></div>
      <div><span>Retries used</span><b>{int(notes.get('retries_used') or 0)}</b></div>
      <div><span>API calls</span><b>{int(notes.get('api_calls') or 0)}</b></div>
      <div><span>Cache hits</span><b>{int(notes.get('cache_hits') or 0)}</b></div>
    </div>
  </section>
  <section class="tms-panel">
    <div class="tms-panel-head"><h3>Assumptions</h3><span>{len(assumptions)} recorded</span></div>
    <ul class="tms-assumptions">{assumption_items}</ul>
    {error_block}
  </section>
</div>
"""


def error_panel_html(title: str, detail: str) -> str:
    return f"""
<div class="tms-error-panel">
  <div class="tms-eyebrow"><i></i>Run stopped</div>
  <div class="tms-h2">{esc(title)}</div>
  <p class="tms-lede">{esc(detail)}</p>
</div>
"""


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

CSS = """
<style>
:root{
  --ink:#14231D; --muted:#61706A; --soft:#7C8A82;
  --forest:#1F6B4F; --forest-deep:#18543E; --amber:#D8A24A; --amber-ink:#8A6420;
  --bg:#F4F7F5; --surface:#FFFFFF; --border:#DDE5E1; --tint:#E8F0EC; --line:#ECF1EE;
}
[data-testid="stAppViewContainer"]{background:var(--bg);}
[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"]{display:none;}
/* The sidebar is a fixed part of the layout: no collapse or expand controls. */
[data-testid="stSidebarCollapseButton"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarHeader"]{display:none!important;}
footer{display:none;}
[data-testid="stMainBlockContainer"]{padding:53px 2.5rem 3rem;max-width:1300px;}
[data-testid="stSidebar"]{background:#FFFFFF;border-right:1px solid var(--border);width:246px!important;min-width:246px!important;}
[data-testid="stSidebarUserContent"]{padding:72px 1.15rem 1.1rem;}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]{width:100%;}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:.58rem;}

/* ---------- app bar ---------- */
.tms-appbar{position:fixed;top:0;left:0;right:0;height:54px;display:flex;align-items:center;gap:9px;padding:0 20px 0 38px;background:#fff;border-bottom:1px solid var(--border);z-index:1000001;}
.tms-appbar-name{font-size:14px;font-weight:800;letter-spacing:-.25px;color:var(--ink);white-space:nowrap;}
.tms-appbar .tms-pill{margin-left:5px;}

/* ---------- sidebar ---------- */
.tms-sidebar{display:flex;flex-direction:column;width:100%;min-height:calc(100vh - 6.4rem);}
.tms-mark{width:24px;height:24px;border-radius:7px;background:var(--forest);display:flex;align-items:center;justify-content:center;flex:none;}
.tms-nav-label{font-size:9.5px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--soft);padding:0 0 7px 2px;}
.tms-nav-label-gap{margin-top:22px;}
.tms-nav{display:flex;flex-direction:column;gap:1px;}
.tms-nav-item{display:flex;align-items:center;gap:9px;padding:7px 9px;border-radius:8px;font-size:12.5px;font-weight:600;color:var(--ink)!important;text-decoration:none!important;}
.tms-nav-item:hover{background:#F2F6F4;color:var(--ink)!important;}
.tms-nav-item.active{background:var(--tint);color:var(--forest-deep)!important;font-weight:800;}
.tms-nav-item svg{flex:none;opacity:.85;}
.tms-sample{display:flex;align-items:center;gap:9px;padding:6px 4px;text-decoration:none!important;color:var(--ink)!important;border-radius:8px;}
.tms-sample:hover{background:#F2F6F4;}
.tms-avatar{width:26px;height:26px;border-radius:7px;background:var(--tint);color:var(--forest-deep);display:flex;align-items:center;justify-content:center;font-size:9.5px;font-weight:800;flex:none;letter-spacing:.02em;}
.tms-avatar.amber{background:#FBF1DF;color:var(--amber-ink);}
.tms-sample-copy{display:flex;flex-direction:column;line-height:1.3;}
.tms-sample-copy b{font-size:12px;font-weight:700;}
.tms-sample-copy em{font-style:normal;font-size:10.5px;color:var(--soft);}
.tms-runtime{margin-top:auto;padding:12px 12px 10px;border:1px solid var(--border);border-radius:11px;background:#FBFDFC;}
.tms-runtime-head{display:flex;align-items:center;justify-content:space-between;font-size:10px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--soft);}
.tms-live{display:flex;align-items:center;gap:4px;color:var(--forest);font-size:9.5px;letter-spacing:.04em;}
.tms-live i{width:5px;height:5px;border-radius:50%;background:var(--forest);display:block;}
.tms-runtime-row{display:flex;align-items:center;gap:6px;margin-top:7px;font-size:11.5px;color:#4D6056;}
.tms-dot{width:5px;height:5px;border-radius:50%;background:var(--forest);flex:none;}
.tms-dot.warn{background:var(--amber);}

/* ---------- shared ---------- */
.tms-crumbs{display:flex;align-items:center;gap:7px;font-size:11.5px;color:var(--soft);}
.tms-crumbs b{color:var(--ink);font-weight:700;}
.tms-sep{color:#C4D0CA;}
.tms-pagebar{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:18px;}
/* Streamlit measures a lone HTML line at ~2px; pin the row so the gap below holds. */
[data-testid="stElementContainer"]:has(.tms-pagebar),
[data-testid="stElementContainer"]:has(.tms-pagebar) [data-testid="stMarkdown"]{height:18px!important;}
.tms-status{font-size:10.5px;color:var(--soft);font-weight:600;text-align:right;white-space:nowrap;}
.tms-pill{display:inline-flex;align-items:center;gap:5px;padding:3px 9px;border-radius:999px;background:var(--tint);color:var(--forest-deep);font-size:10.5px;font-weight:700;}
.tms-pill i{width:5px;height:5px;border-radius:50%;background:var(--forest);display:block;}
.tms-eyebrow{display:flex;align-items:center;gap:8px;font-size:10px;font-weight:800;letter-spacing:.16em;text-transform:uppercase;color:var(--forest);}
.tms-eyebrow i{width:18px;height:2px;background:var(--forest);display:block;flex:none;}
.tms-h1{font-size:clamp(28px,2.9vw,42px);line-height:1.08;letter-spacing:-.035em;font-weight:800;color:var(--ink);margin-top:13px;}
.tms-h2{font-size:26px;line-height:1.15;letter-spacing:-.9px;font-weight:800;color:var(--ink);margin-top:10px;}
.tms-lede{margin-top:14px;max-width:470px;font-size:13.5px;line-height:1.65;color:#4D6056;}
.tms-mini-label{font-size:9.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--soft);}
.tms-badge{display:inline-flex;align-items:center;padding:3px 9px;border-radius:999px;font-size:10px;font-weight:800;letter-spacing:.02em;}
.tms-badge.amber{background:#FBF1DF;color:var(--amber-ink);}
.tms-badge.forest{background:var(--tint);color:var(--forest-deep);}
.tms-step{font-size:10.5px;font-weight:700;color:var(--soft);}
.tms-chip{display:inline-flex;align-items:center;padding:2px 7px;border-radius:999px;font-size:9.5px;font-weight:800;letter-spacing:.02em;white-space:nowrap;}
.tms-chip.high{background:var(--tint);color:var(--forest-deep);}
.tms-chip.medium{background:#FBF1DF;color:var(--amber-ink);}
.tms-chip.low{background:#EEF1F0;color:#5C6A64;}
.tms-note{font-size:10.5px;line-height:1.5;color:var(--soft);margin-top:10px;}

/* ---------- intake ---------- */
.tms-hero{padding-top:8px;}
.tms-hero-tight{padding-top:4px;}
.tms-h1 + .tms-lede{margin-top:15px;}
.tms-proofs{display:flex;flex-wrap:wrap;gap:14px 22px;margin-top:32px;padding-top:18px;border-top:1px solid var(--border);}
.tms-proof{display:flex;align-items:flex-start;gap:8px;}
.tms-proof-mark{width:22px;height:22px;border-radius:50%;background:var(--tint);color:var(--forest-deep);display:flex;align-items:center;justify-content:center;font-size:9.5px;font-weight:800;flex:none;}
.tms-proof b{display:block;font-size:11.5px;font-weight:800;color:var(--ink);line-height:1.3;}
.tms-proof em{display:block;font-style:normal;font-size:10.5px;color:var(--soft);margin-top:1px;}
.tms-card-head{padding-bottom:2px;}
.tms-card-top{display:flex;align-items:center;justify-content:space-between;font-size:9.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--soft);}
.tms-card-title{margin-top:11px;font-size:20px;font-weight:800;letter-spacing:-.5px;color:var(--ink);}
.tms-card-sub{margin-top:3px;font-size:12px;color:var(--muted);}
.tms-latest{display:flex;align-items:center;flex-wrap:wrap;gap:14px 26px;margin-top:24px;padding:15px 20px;background:var(--surface);border:1px solid var(--border);border-radius:12px;}
.tms-latest-id{flex:none;width:186px;}
.tms-latest-id b{display:block;margin-top:4px;font-size:13.5px;font-weight:800;letter-spacing:-.2px;}
.tms-latest-id em{display:block;font-style:normal;margin-top:1px;font-size:10.5px;color:var(--soft);}
.tms-latest-copy{flex:1 1 300px;min-width:0;max-width:520px;padding-left:22px;border-left:1px solid var(--line);font-size:11.5px;line-height:1.55;color:#4D6056;}
.tms-latest-stats{display:flex;gap:24px;margin-left:auto;padding-left:22px;border-left:1px solid var(--line);}
.tms-latest-stats span{display:block;font-size:9px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--soft);}
.tms-latest-stats b{display:block;margin-top:3px;font-size:15px;font-weight:800;letter-spacing:-.2px;}
.tms-latest-open{flex:none;font-size:11px;font-weight:800;color:var(--forest)!important;text-decoration:none!important;white-space:nowrap;}
.tms-examples-label{margin:10px 0 6px 2px;}

/* ---------- clarify ---------- */
.tms-context{display:flex;align-items:center;gap:10px;margin-top:18px;padding:10px 14px;background:var(--surface);border:1px solid var(--border);border-radius:11px;}
.tms-context-copy{display:flex;flex-direction:column;line-height:1.3;}
.tms-context-copy b{font-size:13px;font-weight:800;}
.tms-context-copy em{font-style:normal;font-size:10.5px;color:var(--soft);}
.tms-context-thread{margin-left:auto;font-size:10px;color:var(--soft);font-weight:600;}
.tms-q-head{padding:0 0 2px;}
.tms-q-num{display:flex;align-items:center;gap:7px;font-size:9.5px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--forest);}
.tms-q-num span{width:16px;height:16px;border-radius:50%;background:var(--tint);display:flex;align-items:center;justify-content:center;font-size:9px;}
.tms-q-title{margin-top:8px;font-size:16px;font-weight:800;letter-spacing:-.3px;color:var(--ink);line-height:1.3;}
.tms-q-help{margin-top:3px;font-size:11px;color:var(--soft);}
.tms-why{padding:18px 18px 16px;background:var(--surface);border:1px solid var(--border);border-radius:12px;}
.tms-why-head{display:flex;align-items:center;gap:6px;font-size:9.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--amber-ink);}
.tms-why-head i{width:6px;height:6px;background:var(--amber);transform:rotate(45deg);display:block;}
.tms-why-title{margin-top:7px;font-size:17px;font-weight:800;letter-spacing:-.4px;line-height:1.25;}
.tms-why-list{margin:10px 0 0 16px;padding:0;font-size:11.5px;line-height:1.55;color:#4D6056;}
.tms-why-list li{margin-bottom:8px;}
.tms-thread{margin-top:4px;padding:10px 12px;background:#F7FAF8;border:1px solid var(--line);border-radius:9px;}
.tms-thread-label{display:flex;align-items:center;gap:6px;font-size:9.5px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--soft);}
.tms-pause-mark{display:inline-flex;gap:2px;}
.tms-pause-mark i{width:2px;height:8px;background:var(--amber);display:block;border-radius:1px;}
.tms-thread-title{margin-top:5px;font-size:12.5px;font-weight:800;}
.tms-thread-meta{font-size:10px;color:var(--soft);}
.tms-why-note{margin-top:12px;padding-top:10px;border-top:1px solid var(--line);font-size:10.5px;line-height:1.5;color:var(--soft);}
.tms-action-note{font-size:10.5px;color:var(--soft);}

/* ---------- brief ---------- */
.tms-brief-head{padding-top:6px;}
.tms-brief-title{margin-top:10px;font-size:31px;font-weight:800;letter-spacing:-1.1px;line-height:1.1;color:var(--ink);}
.tms-brief-sub{margin-top:4px;font-size:11px;color:var(--soft);font-weight:600;}
.tms-brief{display:flex;flex-direction:column;gap:14px;margin-top:4px;}
.tms-summary{padding:14px 18px;background:var(--surface);border:1px solid var(--border);border-radius:11px;}
.tms-summary p{margin-top:5px;font-size:12.5px;line-height:1.62;color:#3F5049;}
.tms-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;}
.tms-kpi{padding:13px 15px;background:var(--surface);border:1px solid var(--border);border-radius:11px;}
.tms-kpi span{display:block;font-size:9px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--soft);}
.tms-kpi b{display:block;margin-top:5px;font-size:24px;font-weight:800;letter-spacing:-.9px;line-height:1.05;}
.tms-kpi em{display:block;margin-top:2px;font-style:normal;font-size:10px;color:var(--soft);}
.tms-two{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:14px;align-items:start;}
.tms-panel{padding:15px 17px;background:var(--surface);border:1px solid var(--border);border-radius:11px;}
.tms-panel-head{display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin-bottom:4px;}
.tms-panel-head h3{margin:0;font-size:13.5px;font-weight:800;letter-spacing:-.2px;}
.tms-panel-head span{font-size:9.5px;color:var(--soft);white-space:nowrap;}
.tms-insight{padding:9px 0;border-top:1px solid var(--line);}
.tms-panel-head + .tms-insight{border-top:0;}
.tms-insight-top{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;}
.tms-insight-top p{margin:0;font-size:11.5px;line-height:1.5;color:#3F5049;}
.tms-insight-meta{margin-top:3px;font-size:9.5px;color:var(--soft);font-weight:600;}
.tms-skill{margin-top:9px;}
.tms-skill-row{display:flex;align-items:baseline;justify-content:space-between;font-size:11px;font-weight:700;color:#3F5049;}
.tms-skill-row b{font-size:10px;color:var(--soft);}
.tms-bar{height:4px;margin-top:4px;background:#EEF3F0;border-radius:99px;overflow:hidden;}
.tms-bar i{display:block;height:100%;background:var(--forest);border-radius:99px;}
.tms-position{padding:15px 17px;background:var(--surface);border:1px solid var(--border);border-radius:11px;}
.tms-position-grid{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) minmax(0,1.4fr);gap:14px;margin-top:8px;}
.tms-position-grid span,.tms-facts span{display:block;font-size:9px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:var(--soft);}
.tms-position-grid b{display:block;margin-top:3px;font-size:12px;font-weight:800;line-height:1.35;}
.tms-outlook{padding:15px 17px;background:var(--surface);border:1px solid var(--border);border-radius:11px;}
.tms-outlook-head{display:flex;align-items:center;justify-content:space-between;gap:10px;}
.tms-outlook p{margin:7px 0 0;font-size:11.5px;line-height:1.55;color:#4D6056;}
.tms-runstrip{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:0 2px;font-size:10px;color:var(--soft);}
.tms-runstrip span:last-child{white-space:nowrap;font-weight:600;}
.tms-notes{display:flex;flex-direction:column;gap:12px;margin-top:6px;}
.tms-qa,.tms-assumptions{margin:6px 0 0 15px;padding:0;font-size:11.5px;line-height:1.55;color:#4D6056;}
.tms-qa li{margin-bottom:6px;}
.tms-qa span{display:block;}
.tms-qa b{color:var(--ink);}
.tms-facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px 18px;margin-top:10px;}
.tms-facts b{display:block;margin-top:2px;font-size:16px;font-weight:800;letter-spacing:-.4px;}
.tms-errors{margin-top:12px;padding:10px 12px;background:#FDF3EE;border:1px solid #F3D9CB;border-radius:8px;font-size:10.5px;color:#7A3B25;}
.tms-errors ul{margin:5px 0 0 14px;padding:0;}
.tms-evidence{padding-top:4px;padding-bottom:12px;}
.tms-evidence .tms-runstrip{margin-top:14px;justify-content:flex-start;}

/* ---------- streamlit widgets ---------- */
.stButton>button,[data-testid="stFormSubmitButton"] button,[data-testid="stDownloadButton"] button{
  border-radius:9px;border:1px solid var(--border);background:#fff;color:var(--ink);
  font-size:12px;font-weight:700;padding:.42rem .8rem;box-shadow:none;min-height:0;
}
.stButton>button:hover,[data-testid="stFormSubmitButton"] button:hover,[data-testid="stDownloadButton"] button:hover{
  border-color:#B9CBC2;background:#F8FAF9;color:var(--ink);
}
button[kind="primary"],button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{
  background:var(--forest)!important;border-color:var(--forest)!important;color:#fff!important;
}
button[kind="primary"]:hover,button[kind="primaryFormSubmit"]:hover,
[data-testid="stBaseButton-primary"]:hover,[data-testid="stBaseButton-primaryFormSubmit"]:hover{
  background:var(--forest-deep)!important;border-color:var(--forest-deep)!important;
}
[data-testid="stTextInput"] div[data-baseweb="input"],
[data-testid="stSelectbox"] div[data-baseweb="select"]>div{
  background:#fff;border:1px solid var(--border);border-radius:8px;box-shadow:none;
}
[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within,
[data-testid="stSelectbox"] div[data-baseweb="select"]>div:focus-within{
  border-color:var(--forest);box-shadow:0 0 0 1px var(--forest);
}
[data-testid="stTextInput"] input{padding:.42rem .6rem;font-size:12.5px;}
[data-testid="stWidgetLabel"] p{font-size:9.5px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--soft);margin-bottom:2px;}
.st-key-remote_input [data-testid="stWidgetLabel"] p{text-transform:none;letter-spacing:0;font-size:11.5px;font-weight:700;color:var(--ink);}
[data-testid="stForm"]{border:0;padding:0;}
.st-key-intake_card,[class*="st-key-qcard_"]{
  background:var(--surface)!important;border:1px solid var(--border)!important;border-radius:11px!important;
  box-shadow:0 1px 2px rgba(20,35,29,.03),0 14px 30px -26px rgba(20,35,29,.22);
}
[data-testid="stRadioGroup"]{gap:6px;width:100%;}
[class*="st-key-qcard_"] [data-testid="stRadio"]{margin-top:7px;}
[data-testid="stRadioGroup"]>div{width:100%;}
[data-testid="stRadioOption"]{display:flex;align-items:center;width:100%;border:1px solid var(--border);border-radius:8px;background:#fff;padding:6px 9px;min-height:36px;}
[data-testid="stRadioGroup"]>div[data-selected="true"] [data-testid="stRadioOption"]{border-color:var(--forest);background:var(--tint);}
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:22px;border-bottom:1px solid var(--border);}
[data-testid="stTabs"] [data-baseweb="tab"]{padding:6px 0;font-size:12px;font-weight:700;color:var(--soft);}
[data-testid="stTabs"] [aria-selected="true"]{color:var(--ink);}
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{background:var(--forest);height:2px;}
[data-testid="stAlert"]{border-radius:9px;font-size:12px;}
[data-testid="stDataFrame"]{border:1px solid var(--border);border-radius:10px;overflow:hidden;}

.st-key-new_search{position:fixed;top:9px;right:20px;z-index:1000002;display:flex;width:auto;}
.st-key-new_search button{background:#fff;border:1px solid var(--border);font-size:11px;padding:.32rem .7rem;color:var(--muted);box-shadow:none;}
[data-testid="stButtonGroup"]{gap:6px;}
[data-testid="stButtonGroup"] button{font-size:10.5px;font-weight:700;padding:.22rem .55rem;border-radius:999px;border:1px solid var(--border);background:#fff;color:#3F5049;min-height:0;}
[data-testid="stButtonGroup"] button:hover{border-color:#B9CBC2;background:#F8FAF9;color:#3F5049;}
[data-testid="stButtonGroup"] button[aria-checked="true"]{background:var(--tint);border-color:var(--forest);color:var(--forest-deep);}
.st-key-ex_london button,.st-key-ex_texas button,.st-key-ex_nurse button{
  font-size:10.5px;padding:.24rem .5rem;border-radius:999px;background:#fff;font-weight:700;color:#3F5049;
}
.st-key-run_agent button{font-size:12.5px;padding:.55rem .9rem;}
.st-key-start_over button{font-size:11.5px;}

@media (max-width:1300px){
  [data-testid="stMainBlockContainer"]{padding:53px 1.7rem 2.6rem;}
}
@media (max-width:1150px){
  .tms-latest-copy{display:none;}
  .tms-latest-stats{margin-left:0;}
  [data-testid="stHorizontalBlock"]:has(.tms-why){flex-direction:column;}
  [data-testid="stHorizontalBlock"]:has(.tms-why)>[data-testid="stColumn"]{width:100%!important;flex:1 1 100%!important;}
}
@media (max-width:1100px){
  .tms-kpis{grid-template-columns:repeat(2,minmax(0,1fr));}
  .tms-two{grid-template-columns:minmax(0,1fr);}
  .tms-position-grid{grid-template-columns:minmax(0,1fr) minmax(0,1fr);}
  .tms-latest{flex-wrap:wrap;}
}
[data-testid="stDownloadButton"] button{font-size:10.5px;padding:.3rem .5rem;}

/* ---------- readability scale ----------
   Sizes below are the deliberate floor for every page: meta text 11-12.5px,
   body 13.5-15px, inputs 14.5px. !important beats Streamlit's markdown and
   widget paragraph rules, which outrank single-class selectors. */
.tms-appbar-name{font-size:16px!important;}
.tms-pill{font-size:12px!important;}
.tms-status{font-size:12px!important;}
.tms-nav-label{font-size:11.5px!important;}
.tms-nav-item{font-size:14px!important;}
.tms-sample-copy b{font-size:13.5px!important;}
.tms-sample-copy em{font-size:12px!important;}
.tms-avatar{font-size:10.5px!important;}
.tms-runtime-head{font-size:11.5px!important;}
.tms-live{font-size:11px!important;}
.tms-runtime-row{font-size:12.5px!important;}
.tms-crumbs{font-size:13px!important;}
.tms-eyebrow{font-size:11.5px!important;}
.tms-lede{font-size:17px!important;}
.tms-mini-label{font-size:11.5px!important;}
.tms-badge{font-size:12px!important;}
.tms-step{font-size:12.5px!important;}
.tms-chip{font-size:11.5px!important;}
.tms-note{font-size:12.5px!important;}
.tms-proof-mark{font-size:10.5px!important;width:24px;height:24px;}
.tms-proof b{font-size:13px!important;}
.tms-proof em{font-size:12px!important;}
.tms-card-top{font-size:11.5px!important;}
.tms-card-title{font-size:22px!important;}
.tms-latest-id b{font-size:15.5px!important;}
.tms-latest-id em{font-size:12px!important;}
.tms-latest-stats span{font-size:11px!important;}
.tms-latest-stats b{font-size:17.5px!important;}
.tms-latest-open{font-size:12.5px!important;}
.tms-context-copy b{font-size:15px!important;}
.tms-context-copy em{font-size:12px!important;}
.tms-context-thread{font-size:12px!important;}
.tms-q-num{font-size:11.5px!important;}
.tms-q-num span{font-size:10.5px!important;width:18px;height:18px;}
.tms-q-title{font-size:18.5px!important;}
.tms-q-help{font-size:13px!important;}
.tms-why-head{font-size:11.5px!important;}
.tms-why-title{font-size:20px!important;}
.tms-why-list{font-size:13.5px!important;}
.tms-thread-label{font-size:11.5px!important;}
.tms-thread-title{font-size:14.5px!important;}
.tms-thread-meta{font-size:12px!important;}
.tms-why-note{font-size:12.5px!important;}
.tms-action-note{font-size:12.5px!important;}
.tms-brief-title{font-size:35px!important;}
.tms-brief-sub{font-size:13px!important;}
.tms-summary p{font-size:15px!important;}
.tms-kpi span{font-size:11px!important;}
.tms-kpi b{font-size:28px!important;}
.tms-kpi em{font-size:12px!important;}
.tms-panel-head h3{font-size:16px!important;}
.tms-panel-head span{font-size:11.5px!important;}
.tms-insight-top p{font-size:13.5px!important;}
.tms-insight-meta{font-size:11.5px!important;}
.tms-skill-row{font-size:13px!important;}
.tms-skill-row b{font-size:12px!important;}
.tms-position-grid span,.tms-facts span{font-size:11px!important;}
.tms-position-grid b{font-size:14px!important;}
.tms-outlook p{font-size:13.5px!important;}
.tms-runstrip{font-size:12px!important;}
.tms-qa,.tms-assumptions{font-size:13.5px!important;}
.tms-facts b{font-size:18.5px!important;}
.tms-errors{font-size:12.5px!important;}
[data-testid="stTextInput"] input{font-size:14.5px!important;}
[data-testid="stWidgetLabel"] p{font-size:11.5px!important;}
.st-key-remote_input [data-testid="stWidgetLabel"] p{font-size:13px!important;}
[data-testid="stTabs"] [data-baseweb="tab"]{font-size:14px!important;}
[data-testid="stAlert"]{font-size:14px!important;}
[data-testid="stButtonGroup"] button{font-size:13px!important;}
.st-key-run_agent button{font-size:14.5px!important;}
.st-key-start_over button{font-size:13px!important;}
.st-key-new_search button{font-size:12.5px!important;}
.stButton>button,[data-testid="stFormSubmitButton"] button,[data-testid="stDownloadButton"] button{font-size:13.5px!important;}
</style>
"""
