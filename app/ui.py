from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime

import streamlit as st
from langgraph.types import Command

# Streamlit Cloud keeps secrets in st.secrets; local runs use .env.
try:
    for _key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY", "NVIDIA_API_KEY", "ADZUNA_APP_ID", "ADZUNA_APP_KEY"):
        if _key in st.secrets and not os.getenv(_key):
            os.environ[_key] = str(st.secrets[_key])
except Exception:
    pass

# ``streamlit run app/ui.py`` puts ``app/`` on sys.path rather than the repo
# root, so the ``app`` package is not importable. Add the repo root explicitly
# for both ``streamlit run`` and ``python -m streamlit run``.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from app.config import get_settings  # noqa: E402
from app.formatting import format_band  # noqa: E402
from app.graph import build_graph  # noqa: E402
from app.rendering.markdown import render_brief  # noqa: E402
from app.rendering.ui_blocks import (  # noqa: E402
    CSS,
    appbar_html,
    brief_body_html,
    brief_head_html,
    clarify_context_html,
    clarify_head_html,
    error_panel_html,
    evidence_intro_html,
    intake_card_head_html,
    intake_hero_html,
    latest_brief_html,
    pagebar_html,
    question_head_html,
    run_notes_html,
    sidebar_html,
    why_pause_html,
)
from app.schemas import HiringRequest  # noqa: E402
from app.state import make_initial_state  # noqa: E402

st.set_page_config(
    page_title="Talent Market Scout",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

get_settings.cache_clear()
settings = get_settings()


@st.cache_resource
def graph_resource():
    return build_graph()


graph = graph_resource()


def _new_thread() -> str:
    return f"ui-{uuid.uuid4().hex[:12]}"


def _html(markup: str) -> None:
    """Render a markup block with no leading indentation.

    Markdown treats indented lines after a blank line as code blocks, so the
    generated HTML must arrive as one flush-left string.
    """
    compact = " ".join(line.strip() for line in markup.splitlines())
    st.markdown(compact, unsafe_allow_html=True)


def _today() -> str:
    return datetime.now().strftime("%d %b %Y")


def _today_short() -> str:
    return datetime.now().strftime("%d %b")


def _init_state() -> None:
    # A browser refresh creates a new Streamlit session. Recover the paused
    # thread from the URL and the checkpointer rather than losing the run.
    query_thread = st.query_params.get("thread")
    if query_thread and "thread_id" not in st.session_state:
        st.session_state.thread_id = str(query_thread)
        try:
            snapshot = graph.get_state({"configurable": {"thread_id": str(query_thread)}})
            pending = None
            for task in getattr(snapshot, "tasks", []) or []:
                for intr in getattr(task, "interrupts", []) or []:
                    pending = getattr(intr, "value", None)
                    break
                if pending:
                    break
            if pending:
                st.session_state.pending = pending
                st.session_state.phase = "awaiting_answers"
            elif getattr(snapshot, "values", {}).get("brief"):
                st.session_state.result = snapshot.values
                st.session_state.phase = "done"
        except Exception:
            pass
    st.session_state.setdefault("thread_id", _new_thread())
    st.session_state.setdefault("phase", "idle")
    st.session_state.setdefault("pending", None)
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("role_input", "Data Analyst")
    st.session_state.setdefault("location_input", "London")
    st.session_state.setdefault("seniority_input", "")
    st.session_state.setdefault("remote_input", False)
    st.query_params["thread"] = st.session_state.thread_id


def _config() -> dict:
    return {
        "configurable": {"thread_id": st.session_state.thread_id},
        "recursion_limit": 80,
    }


def _handle_result(result: dict) -> None:
    interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
    if interrupts:
        st.session_state.pending = (
            interrupts[0].value if hasattr(interrupts[0], "value") else interrupts[0]
        )
        st.session_state.phase = "awaiting_answers"
    else:
        st.session_state.result = result
        st.session_state.pending = None
        st.session_state.phase = "done"


def _start_run(role: str, location: str, seniority: str, remote: bool) -> None:
    request = HiringRequest(
        role=role.strip(),
        location=location.strip(),
        seniority=seniority or None,
        work_mode="remote" if remote else None,
    )
    st.session_state.thread_id = _new_thread()
    st.query_params["thread"] = st.session_state.thread_id
    st.session_state.result = None
    st.session_state.pending = None
    with st.spinner("Searching the market and building the brief…"):
        try:
            result = graph.invoke(make_initial_state(request.model_dump()), _config())
            _handle_result(result)
        except Exception as exc:
            st.session_state.result = {"errors": [{"stage": "ui", "error": str(exc)}]}
            st.session_state.phase = "error"


def _reset() -> None:
    st.session_state.thread_id = _new_thread()
    st.query_params["thread"] = st.session_state.thread_id
    st.session_state.phase = "idle"
    st.session_state.pending = None
    st.session_state.result = None


_EXAMPLES = {
    "Data Analyst · London": ("Data Analyst", "London"),
    "Engineer · Texas": ("Engineer", "Texas"),
    "Registered Nurse · Manchester": ("Registered Nurse", "Manchester"),
}


def _apply_example() -> None:
    choice = st.session_state.get("example_pills")
    if choice in _EXAMPLES:
        st.session_state.role_input, st.session_state.location_input = _EXAMPLES[choice]


def _short_date(value: str | None) -> str:
    text = (value or "").replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text).strftime("%d %b")
    except ValueError:
        return "today"


def _topbar(parts: list[str], *, status: str = "") -> None:
    _html(pagebar_html(parts, status))


def _postings_table(postings: list[dict], currency: str) -> None:
    rows = [posting for posting in postings if posting.get("relevant", True)]
    rows.sort(key=lambda posting: posting.get("created") or "", reverse=True)
    table = []
    for posting in rows:
        pay = "—"
        if posting.get("salary_min") and not posting.get("salary_is_predicted"):
            low = posting.get("salary_min")
            high = posting.get("salary_max") or low
            pay = format_band(low, high, posting.get("currency") or currency)
        table.append(
            {
                "Title": posting.get("title", ""),
                "Company": posting.get("company", ""),
                "Location": posting.get("location", ""),
                "Pay": pay,
                "Ad": posting.get("url", ""),
            }
        )
    if not table:
        st.info("No relevant postings were kept for this run.")
        return
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        height=430,
        column_config={
            "Ad": st.column_config.LinkColumn("Ad", display_text="open", width=56),
            "Title": st.column_config.TextColumn("Title", width=250),
            "Company": st.column_config.TextColumn("Company", width=140),
            "Location": st.column_config.TextColumn("Location", width=130),
            "Pay": st.column_config.TextColumn("Pay", width=90),
        },
    )


_init_state()

_html(CSS)
_html(appbar_html())

if st.button("New search", key="new_search", width="content"):
    _reset()
    st.rerun()

with st.sidebar:
    _html(
        sidebar_html(
            llm_ok=settings.has_llm(),
            adzuna_ok=settings.has_adzuna(),
        )
    )

phase = st.session_state.phase
result = st.session_state.result or {}
brief = result.get("brief") or {}

if phase == "idle":
    _topbar(["Workspace", "Search"])
    left, right = st.columns([1.02, 0.98], gap="large")
    with left:
        _html(intake_hero_html())
    with right:
        with st.container(border=True, key="intake_card"):
            _html(intake_card_head_html())
            st.text_input("Role", key="role_input", placeholder="e.g. Data Analyst")
            location_col, seniority_col = st.columns([1.15, 0.85])
            with location_col:
                st.text_input("Location", key="location_input", placeholder="e.g. London")
            with seniority_col:
                st.selectbox(
                    "Seniority",
                    ["", "entry", "mid", "senior", "lead"],
                    key="seniority_input",
                    format_func=lambda value: value.title() if value else "Any",
                )
            st.toggle("Include remote-first roles", key="remote_input")
            run_clicked = st.button(
                "Build market brief →",
                type="primary",
                key="run_agent",
                width="stretch",
            )
        _html("<div class='tms-mini-label tms-examples-label'>Examples</div>")
        st.pills(
            "Examples",
            list(_EXAMPLES),
            key="example_pills",
            on_change=_apply_example,
            label_visibility="collapsed",
            wrap=True,
        )
    _html(latest_brief_html())

    if run_clicked:
        if not st.session_state.role_input.strip() or not st.session_state.location_input.strip():
            st.error("Enter a role and a location first.")
        else:
            _start_run(
                st.session_state.role_input,
                st.session_state.location_input,
                st.session_state.seniority_input,
                st.session_state.remote_input,
            )
            st.rerun()

elif phase == "awaiting_answers" and st.session_state.pending:
    payload = st.session_state.pending
    request = payload.get("request") or {}
    role = request.get("role", "")
    location = request.get("location", "")
    questions = payload.get("questions") or []
    thread = st.session_state.thread_id.replace("ui-", "")

    subject = " · ".join(part for part in (role, location) if part)
    _topbar(
        ["Search", subject] if subject else ["Workspace", "Search"],
        status=f"Draft saved · {_today_short()}",
    )
    _html(clarify_head_html())
    _html(clarify_context_html(role, location, len(questions), thread))

    main_col, side_col = st.columns([1.55, 1.0], gap="large")
    with main_col:
        answers: dict[str, str] = {}
        for index, question in enumerate(questions, start=1):
            options = question.get("options") or []
            field = question.get("field") or f"q{index}"
            label_map = {
                "role": "Discipline",
                "location": "Market",
                "seniority": "Seniority",
                "work_mode": "Work mode",
                "skills": "Skills",
            }
            label = label_map.get(field, (field or "detail").replace("_", " ").title())
            with st.container(border=True, key=f"qcard_{index}"):
                _html(
                    question_head_html(
                        index,
                        label,
                        question.get("question", ""),
                        question.get("why", ""),
                    )
                )
                if options:
                    choices = options + (["Other"] if "Other" not in options else [])
                    choice = st.radio(
                        "Choose one",
                        choices,
                        key=f"choice_{index}",
                        label_visibility="collapsed",
                        width="stretch",
                    )
                    other = ""
                    if choice == "Other":
                        other = st.text_input("Your answer", key=f"other_{index}")
                    answers[field] = other.strip() if choice == "Other" else choice
                else:
                    answers[field] = st.text_input("Your answer", key=f"text_{index}")

        resume_col, start_col, note_col = st.columns([1.2, 0.9, 2.0], vertical_alignment="center")
        with resume_col:
            resume_clicked = st.button(
                "Resume run →",
                type="primary",
                key="resume_run",
                width="stretch",
            )
        with start_col:
            if st.button("Start over", key="start_over", width="stretch"):
                _reset()
                st.rerun()
        with note_col:
            st.markdown(
                "<div class='tms-action-note'>Answers resume the same thread.</div>",
                unsafe_allow_html=True,
            )

        if resume_clicked:
            with st.spinner("Resuming from the pause…"):
                try:
                    result = graph.invoke(Command(resume=answers), _config())
                    _handle_result(result)
                    st.rerun()
                except Exception as exc:
                    st.error(f"Resume failed: {exc}")

    with side_col:
        _html(
            why_pause_html(
                len(questions),
                thread,
                f"{role} · {location}".strip(" ·"),
            )
        )

elif phase == "done" and brief:
    thread = st.session_state.thread_id.replace("ui-", "")
    brief_subject = " · ".join(
        part for part in (brief.get("role", ""), brief.get("location", "")) if part
    )
    _topbar(
        ["Workspace", "Briefs", brief_subject] if brief_subject else ["Workspace", "Briefs"],
        status=f"Completed brief · {_short_date(brief.get('as_of'))}",
    )

    title_col, md_col, json_col = st.columns([3.4, 0.62, 0.62], vertical_alignment="bottom")
    with title_col:
        _html(brief_head_html(brief, thread))
    markdown_text = result.get("brief_markdown") or render_brief(brief)
    with md_col:
        st.download_button(
            "MD",
            data=markdown_text,
            file_name="brief.md",
            mime="text/markdown",
            key="download_md",
            width="stretch",
            help="Download the brief as Markdown",
        )
    with json_col:
        st.download_button(
            "JSON",
            data=json.dumps(brief, indent=2, ensure_ascii=False),
            file_name="brief.json",
            mime="application/json",
            key="download_json",
            width="stretch",
        )

    brief_tab, evidence_tab, notes_tab = st.tabs(["Brief", "Evidence", "Run notes"])
    with brief_tab:
        _html(brief_body_html(brief))
    with evidence_tab:
        _html(evidence_intro_html(brief))
        _postings_table(result.get("postings") or [], brief.get("currency", ""))
    with notes_tab:
        _html(run_notes_html(brief))
        with st.expander("Raw run notes (JSON)"):
            st.json(brief.get("run_notes", {}))

elif phase == "error":
    _topbar(["Workspace", "Run"], status=f"Run stopped · {_today()}")
    errors = (st.session_state.result or {}).get("errors") or []
    detail = errors[0].get("error", "Unknown error") if errors else "Unknown error"
    _html(
        error_panel_html(
            "The run stopped before it could write a brief.",
            detail,
        )
    )
    if st.button("Start a new search", type="primary"):
        _reset()
        st.rerun()

else:
    _topbar(["Workspace", "Brief"])
    _html(
        error_panel_html(
            "No brief on this thread yet.",
            "Start a new search from the form, or open one of the sample briefs in the sidebar.",
        )
    )
    if st.button("Back to search", type="primary"):
        _reset()
        st.rerun()
