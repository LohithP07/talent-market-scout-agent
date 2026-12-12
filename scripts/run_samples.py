"""Generate the two assessment sample runs into samples/.

Usage:
    python -m scripts.run_samples

Requires ADZUNA_APP_ID / ADZUNA_APP_KEY and an LLM key in .env.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from langgraph.types import Command

from app.cli import _save_run
from app.graph import build_graph
from app.state import make_initial_state


def run_case(name: str, request: dict, answers: dict | None, out_root: Path) -> dict:
    graph = build_graph()
    config = {"configurable": {"thread_id": f"sample-{name}"}, "recursion_limit": 80}
    result = graph.invoke(make_initial_state(request), config)
    if answers:
        interrupts = result.get("__interrupt__")
        if interrupts:
            result = graph.invoke(Command(resume=answers), config)
        else:
            print(f"[warn] {name}: expected a clarifying pause but none occurred", file=sys.stderr)
    paths = _save_run(result, out_root / name)
    print(json.dumps({"case": name, **paths}, indent=2))
    return result


def main() -> int:
    out_root = Path("samples")
    run_case(
        "clear_data_analyst_bangalore",
        {"role": "Data Analyst", "location": "Bangalore"},
        None,
        out_root,
    )
    run_case(
        "ambiguous_engineer_texas",
        {"role": "Engineer", "location": "Texas"},
        {"role": "Software engineer", "location_scope": "Austin metro"},
        out_root,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
