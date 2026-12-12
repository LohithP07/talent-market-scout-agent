from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.nodes.analysis import (
    analyse_batch,
    merge_analysis,
    prepare_batches,
    route_batches,
    write_brief,
)
from app.nodes.intake import assess_clarity, clarify, intake
from app.nodes.search import (
    broaden,
    evaluate_results,
    fetch,
    plan_search,
    route_results,
)
from app.state import AgentState


def route_clarity(state: dict) -> str:
    return "clarify" if (state.get("clarity") or {}).get("needs_clarification") else "plan_search"


def build_graph(checkpointer=None):
    builder = StateGraph(AgentState)
    builder.add_node("intake", intake)
    builder.add_node("assess_clarity", assess_clarity)
    builder.add_node("clarify", clarify)
    builder.add_node("plan_search", plan_search)
    builder.add_node("fetch", fetch)
    builder.add_node("evaluate_results", evaluate_results)
    builder.add_node("broaden", broaden)
    builder.add_node("prepare_batches", prepare_batches)
    builder.add_node("analyse_batch", analyse_batch)
    builder.add_node("merge_analysis", merge_analysis)
    builder.add_node("write_brief", write_brief)

    builder.add_edge(START, "intake")
    builder.add_edge("intake", "assess_clarity")
    builder.add_conditional_edges(
        "assess_clarity",
        route_clarity,
        {"clarify": "clarify", "plan_search": "plan_search"},
    )
    builder.add_edge("clarify", "plan_search")
    builder.add_edge("plan_search", "fetch")
    builder.add_edge("fetch", "evaluate_results")
    builder.add_conditional_edges(
        "evaluate_results",
        route_results,
        {"broaden": "broaden", "prepare_batches": "prepare_batches"},
    )
    builder.add_edge("broaden", "fetch")
    builder.add_conditional_edges(
        "prepare_batches",
        route_batches,
        ["analyse_batch", "merge_analysis"],
    )
    builder.add_edge("analyse_batch", "merge_analysis")
    builder.add_edge("merge_analysis", "write_brief")
    builder.add_edge("write_brief", END)

    return builder.compile(checkpointer=checkpointer if checkpointer is not None else MemorySaver())
