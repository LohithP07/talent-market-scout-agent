from __future__ import annotations

import json
import os
import uuid
from datetime import datetime

import streamlit as st
from langgraph.types import Command

# Streamlit Cloud keeps secrets in st.secrets; local runs use .env.
try:
    for _key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY", "ADZUNA_APP_ID", "ADZUNA_APP_KEY"):
        if _key in st.secrets and not os.getenv(_key):
            os.environ[_key] = str(st.secrets[_key])
except Exception:
    pass

from app.config import get_settings  # noqa: E402
from app.graph import build_graph  # noqa: E402
from app.schemas import HiringRequest  # noqa: E402
from app.state import make_initial_state  # noqa: E402

st.set_page_config(page_title="Talent Market Scout", page_icon="🔎", layout="wide")

get_settings.cache_clear()
settings = get_settings()


@st.cache_resource
def graph_resource():
    return build_graph()


graph = graph_resource()


def _new_thread() -> str:
    return f"ui-{uuid.uuid4().hex[:12]}"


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
    st.session_state.setdefault("location_input", "Bangalore")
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


def _example(role: str, location: str) -> None:
    st.session_state.role_input = role
    st.session_state.location_input = location


_init_state()

st.title("🔎 Talent Market Scout")
st.caption(
    "Turns a hiring request into an evidence-backed market brief: demand, pay, skills and hiring outlook."
)

with st.sidebar:
    st.header("Hiring request")
    st.text_input("Role", key="role_input")
    st.text_input("Location", key="location_input")
    seniority = st.selectbox("Seniority (optional)", ["", "entry", "mid", "senior", "lead"])
    remote = st.checkbox("Remote role", value=False)
    run_clicked = st.button("Run agent", type="primary", use_container_width=True)

    st.divider()
    st.caption("Examples")
    st.button("Data Analyst · Bangalore", on_click=_example, args=("Data Analyst", "Bangalore"), use_container_width=True)
    st.button("Engineer · Texas", on_click=_example, args=("Engineer", "Texas"), use_container_width=True)
    st.button("Registered Nurse · Manchester", on_click=_example, args=("Registered Nurse", "Manchester"), use_container_width=True)

    st.divider()
    st.caption("Runtime")
    st.write(f"LLM: {'configured' if settings.has_llm() else 'fallback mode'}")
    st.write(f"Adzuna: {'configured' if settings.has_adzuna() else 'missing key'}")
    if not settings.has_adzuna():
        st.warning("Add ADZUNA_APP_ID and ADZUNA_APP_KEY to .env to fetch real postings.")
    elif not settings.has_llm():
        st.info("No LLM key: the deterministic fallback will build the brief.")
    if st.button("New run", use_container_width=True):
        st.session_state.thread_id = _new_thread()
        st.query_params["thread"] = st.session_state.thread_id
        st.session_state.phase = "idle"
        st.session_state.pending = None
        st.session_state.result = None
        st.rerun()

if run_clicked:
    if not st.session_state.role_input.strip():
        st.error("Enter a role first.")
    else:
        _start_run(
            st.session_state.role_input,
            st.session_state.location_input,
            seniority,
            remote,
        )

if st.session_state.phase == "awaiting_answers" and st.session_state.pending:
    payload = st.session_state.pending
    st.subheader("The agent needs a little more information")
    st.caption("These answers shape the search, so the run pauses here and resumes on the same thread.")
    answers: dict[str, str] = {}
    with st.form("clarify_form"):
        for index, question in enumerate(payload.get("questions", [])):
            options = question.get("options") or []
            field = question.get("field") or f"q{index}"
            st.markdown(f"**{question.get('question')}**")
            if question.get("why"):
                st.caption(question["why"])
            if options:
                choices = options + (["Other"] if "Other" not in options else [])
                choice = st.radio(
                    "Choose one",
                    choices,
                    key=f"choice_{index}",
                    label_visibility="collapsed",
                )
                other = ""
                if choice == "Other":
                    other = st.text_input("Your answer", key=f"other_{index}")
                answers[field] = other.strip() if choice == "Other" else choice
            else:
                answers[field] = st.text_input("Your answer", key=f"text_{index}")
        submitted = st.form_submit_button("Resume run", type="primary")
    if submitted:
        with st.spinner("Resuming from the pause…"):
            try:
                result = graph.invoke(Command(resume=answers), _config())
                _handle_result(result)
                st.rerun()
            except Exception as exc:
                st.error(f"Resume failed: {exc}")

elif st.session_state.phase == "done" and st.session_state.result:
    result = st.session_state.result
    brief = result.get("brief") or {}
    if brief:
        st.markdown(result.get("brief_markdown", ""))
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                "Download brief.json",
                data=json.dumps(brief, indent=2, ensure_ascii=False),
                file_name="brief.json",
                mime="application/json",
                use_container_width=True,
            )
        with col2:
            st.download_button(
                "Download brief.md",
                data=result.get("brief_markdown", ""),
                file_name="brief.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with st.expander("Run notes and evidence"):
            st.json(brief.get("run_notes", {}))
    else:
        st.error("The run did not produce a brief.")
        st.json(result.get("errors", []))

elif st.session_state.phase == "error":
    st.error("The run failed.")
    st.json(st.session_state.result.get("errors", []) if st.session_state.result else [])

else:
    st.markdown(
        """
### What it does

1. **Intake** the role and location.
2. **Pause** if the request is ambiguous and ask 1–3 targeted questions.
3. **Plan and fetch** real postings from Adzuna, with dedupe and a bounded retry loop.
4. **Analyse** demand, disclosed pay and skills, with confidence tags and evidence counts.
5. **Write** a short brief as Markdown and JSON.

Try the two assessment scenarios: **Data Analyst, Bangalore** should go straight through;
**Engineer, Texas** should pause and ask which discipline and which part of Texas.
        """
    )
    st.info("Use the sidebar to run the agent. The default example is Data Analyst · Bangalore.")
