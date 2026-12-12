from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class AgentState(TypedDict, total=False):
    """JSON-serializable graph state.

    Nested contracts are Pydantic models at the boundaries; the state stores
    their ``model_dump()`` form so checkpoints stay portable and resumable.
    """

    # input
    request: dict
    started_at: str

    # human-in-the-loop
    clarity: dict
    clarification: dict

    # search
    plan: dict
    attempts: int
    postings: list[dict]
    fetch_stats: dict
    fetch_status: str
    broadening_log: Annotated[list[dict], operator.add]

    # analysis
    batches: list[list[dict]]
    batch_results: Annotated[list[dict], operator.add]
    stats: dict
    analysis: dict

    # output
    brief: dict
    brief_markdown: str
    run_notes: dict

    # telemetry / non-fatal failures
    errors: Annotated[list[dict], operator.add]
    api_calls: Annotated[int, operator.add]
    cache_hits: Annotated[int, operator.add]
    tool_calls: Annotated[list[dict], operator.add]


def make_initial_state(request: dict) -> AgentState:
    from datetime import datetime, timezone

    return {
        "request": request,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "attempts": 0,
        "postings": [],
        "batch_results": [],
        "errors": [],
        "broadening_log": [],
        "api_calls": 0,
        "cache_hits": 0,
        "tool_calls": [],
    }
