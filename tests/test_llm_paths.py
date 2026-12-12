from __future__ import annotations

from langchain_core.messages import AIMessage

from app.analysis.stats import build_stats, compute_all
from app.graph import build_graph
from app.llm import LLMOutputError
from app.nodes.analysis import _polish_analysis
from app.schemas import BriefNarrative
from app.state import make_initial_state
from tests.fixtures import make_postings
from tests.test_graph import FakeTool, _config, _patch_no_llm


def test_fetch_uses_model_tool_calls(monkeypatch):
    _patch_no_llm(monkeypatch)
    fake = FakeTool(make_postings(40))
    monkeypatch.setattr("app.nodes.search.search_jobs", fake)

    responses = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "search_jobs",
                    "args": {
                        "query": "Data Analyst",
                        "country": "in",
                        "location": "Bangalore",
                        "page": 1,
                    },
                    "id": "call-1",
                }
            ],
        ),
        AIMessage(content="enough"),
    ]

    def fake_tool_call(*args, **kwargs):
        return responses.pop(0)

    monkeypatch.setattr("app.nodes.search.tool_call", fake_tool_call)

    graph = build_graph()
    result = graph.invoke(
        make_initial_state({"role": "Data Analyst", "location": "Bangalore"}),
        _config("tool-call-1"),
    )

    assert fake.calls[0]["query"] == "Data Analyst"
    assert result["brief"]["run_notes"]["api_calls"] == 1
    assert result["brief"]["demand"]["relevant"] == 40


class _FakeSettings:
    def has_llm(self):
        return True


def _stats_and_analysis():
    plan = {
        "country": "in",
        "location_query": "Bangalore",
        "title_variants": ["Data Analyst"],
        "max_days_old": 30,
    }
    stats = build_stats(make_postings(40), plan, market_count=100, fetched=40)
    return stats, compute_all(stats, plan)


def test_brief_narrative_accepts_only_computed_numbers(monkeypatch):
    stats, analysis = _stats_and_analysis()
    deterministic_summary = analysis["summary"]

    good = BriefNarrative(
        summary="Demand is competitive with 40 relevant postings. Pay disclosure is limited but the sample is usable.",
        insight_statements={"demand_volume": "40 relevant postings were analysed from 40 fetched."},
        recommendation_rationale="Use the computed band and lead with the top skills.",
        outlook_reason="40 relevant postings from 40 employers.",
    )
    monkeypatch.setattr("app.nodes.analysis.get_settings", lambda: _FakeSettings())
    monkeypatch.setattr("app.nodes.analysis.structured_call", lambda *a, **k: good)

    polished, errors = _polish_analysis({}, stats, analysis)
    assert errors == []
    assert polished["summary"] == good.summary
    assert polished["insights"][0]["statement"] == "40 relevant postings were analysed from 40 fetched."

    bad = BriefNarrative(
        summary="Demand is exploding with 999 postings. Pay is rising fast across the market.",
        insight_statements={"demand_volume": "999 postings were analysed."},
        recommendation_rationale="Use the band.",
        outlook_reason="999 postings prove the market is tight.",
    )
    monkeypatch.setattr("app.nodes.analysis.structured_call", lambda *a, **k: bad)
    stats2, analysis2 = _stats_and_analysis()
    polished2, errors2 = _polish_analysis({}, stats2, analysis2)
    assert errors2 == []
    assert polished2["summary"] == deterministic_summary
    assert "999" not in polished2["insights"][0]["statement"]
