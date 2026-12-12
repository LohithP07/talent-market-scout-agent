from __future__ import annotations

from langgraph.types import Command

from app.graph import build_graph
from app.llm import LLMOutputError
from app.state import make_initial_state
from tests.fixtures import make_postings


class FakeTool:
    def __init__(self, postings: list[dict]):
        self.postings = postings
        self.calls: list[dict] = []

    def invoke(self, args: dict) -> dict:
        self.calls.append(args)
        return {
            "query": args.get("query"),
            "count": max(100, len(self.postings)),
            "returned": len(self.postings),
            "postings": self.postings,
            "cached": False,
            "error": None,
        }


def _no_llm(*args, **kwargs):
    raise LLMOutputError("no key in tests")


def _patch_no_llm(monkeypatch) -> None:
    monkeypatch.setattr("app.nodes.intake.structured_call", _no_llm)
    monkeypatch.setattr("app.nodes.search.structured_call", _no_llm)
    monkeypatch.setattr("app.nodes.search.tool_call", _no_llm)
    monkeypatch.setattr("app.nodes.analysis.structured_call", _no_llm)


def _config(thread: str) -> dict:
    return {"configurable": {"thread_id": thread}, "recursion_limit": 80}


def test_clear_request_skips_pause(monkeypatch):
    _patch_no_llm(monkeypatch)
    fake = FakeTool(make_postings(40))
    monkeypatch.setattr("app.nodes.search.search_jobs", fake)

    graph = build_graph()
    result = graph.invoke(
        make_initial_state({"role": "Data Analyst", "location": "Bangalore"}),
        _config("clear-1"),
    )

    assert "__interrupt__" not in result
    assert result["brief"]["demand"]["relevant"] == 40
    assert result["brief"]["run_notes"]["retries_used"] == 0
    assert result["brief"]["run_notes"]["questions"] == []
    assert result["brief"]["compensation"]["n_disclosed"] == 40


def test_ambiguous_request_pauses_and_resumes(monkeypatch):
    _patch_no_llm(monkeypatch)
    fake = FakeTool(
        make_postings(
            40,
            title="Software Engineer",
            location="Austin, Texas",
            currency="USD",
            base_salary=110_000,
            salary_step=1_000,
            description="Python AWS Docker APIs and distributed systems.",
        )
    )
    monkeypatch.setattr("app.nodes.search.search_jobs", fake)

    graph = build_graph()
    first = graph.invoke(
        make_initial_state({"role": "Engineer", "location": "Texas"}),
        _config("ambiguous-1"),
    )

    assert "__interrupt__" in first
    payload = first["__interrupt__"][0].value
    fields = {q["field"] for q in payload["questions"]}
    assert fields == {"role", "location_scope"}

    resumed = graph.invoke(
        Command(resume={"role": "Software engineer", "location_scope": "Austin metro"}),
        _config("ambiguous-1"),
    )
    assert resumed["brief"]["location"] == "Austin, Texas"
    assert len(resumed["brief"]["run_notes"]["questions"]) == 2
    assert resumed["brief"]["demand"]["relevant"] == 40


def test_retry_cap_is_two_then_continues(monkeypatch):
    _patch_no_llm(monkeypatch)
    fake = FakeTool(make_postings(5))
    monkeypatch.setattr("app.nodes.search.search_jobs", fake)

    graph = build_graph()
    result = graph.invoke(
        make_initial_state({"role": "Data Analyst", "location": "Bangalore"}),
        _config("retry-1"),
    )

    assert result["brief"]["run_notes"]["retries_used"] == 2
    assert result["brief"]["demand"]["relevant"] == 5
    assert "Thin market" in result["brief"]["hiring_outlook"]["reason"]


def test_zero_results_does_not_crash(monkeypatch):
    _patch_no_llm(monkeypatch)
    monkeypatch.setattr("app.nodes.search.search_jobs", FakeTool([]))

    graph = build_graph()
    result = graph.invoke(
        make_initial_state({"role": "Data Analyst", "location": "Bangalore"}),
        _config("zero-1"),
    )

    assert result["brief"]["demand"]["relevant"] == 0
    assert "No relevant postings" in result["brief"]["summary"]
    assert result["brief"]["insights"][0]["key"] == "no_data"
