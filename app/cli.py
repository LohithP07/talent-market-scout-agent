from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from datetime import datetime
from pathlib import Path

from langgraph.types import Command
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from app.config import get_settings
from app.graph import build_graph
from app.schemas import HiringRequest
from app.state import make_initial_state

console = Console()


def _slug(text: str, limit: int = 40) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", (text or "run").lower()).strip("-")
    return (value or "run")[:limit]


def _parse_answers(raw: str | None) -> dict | None:
    if not raw:
        return None
    path = Path(raw)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8-sig"))
    return json.loads(raw)


def _ask_questions(payload: dict) -> dict:
    questions = payload.get("questions", [])
    console.print()
    console.print(Panel("[bold]The agent needs a little more information[/bold]", border_style="cyan"))
    answers: dict[str, str] = {}
    for question in questions:
        console.print(f"\n[bold cyan]?[/bold cyan] {question.get('question')}")
        options = question.get("options") or []
        for index, option in enumerate(options, start=1):
            console.print(f"   [dim]{index}.[/dim] {option}")
        if question.get("why"):
            console.print(f"   [dim]{question['why']}[/dim]")
        prompt = "   Answer"
        if options:
            prompt += " (number or text, Enter for 1)"
        prompt += ": "
        value = input(prompt).strip()
        if not value:
            value = options[0] if options else "Not specified"
        elif value.isdigit() and options and 1 <= int(value) <= len(options):
            value = options[int(value) - 1]
        answers[question.get("field", "details")] = value
    return answers


def _save_run(result: dict, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    request = result.get("request", {})
    clarification = result.get("clarification") or {}
    brief = result.get("brief") or {}
    posts = result.get("postings", [])

    (out_dir / "request.json").write_text(json.dumps(request, indent=2, ensure_ascii=False), encoding="utf-8")
    questions = {
        "rounds": clarification.get("rounds", 0),
        "questions": clarification.get("questions", []) or brief.get("run_notes", {}).get("questions", []),
        "assumptions": clarification.get("assumptions", []) or brief.get("run_notes", {}).get("assumptions", []),
    }
    (out_dir / "questions.json").write_text(json.dumps(questions, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "brief.json").write_text(json.dumps(brief, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "brief.md").write_text(result.get("brief_markdown", ""), encoding="utf-8")
    (out_dir / "postings.json").write_text(json.dumps(posts, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "run_notes.json").write_text(
        json.dumps(brief.get("run_notes", {}), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {
        "dir": str(out_dir),
        "brief_json": str(out_dir / "brief.json"),
        "brief_md": str(out_dir / "brief.md"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Talent Market Scout Agent")
    parser.add_argument("--request", help="Free-text hiring request, e.g. 'Data Analyst, Bangalore'")
    parser.add_argument("--role", default="")
    parser.add_argument("--location", default="")
    parser.add_argument("--seniority", default=None)
    parser.add_argument("--remote", action="store_true", help="Mark the role as remote")
    parser.add_argument("--currency", default=None)
    parser.add_argument("--thread", default=None, help="Thread id (default: random)")
    parser.add_argument("--out", default=None, help="Output directory (default: runs/<timestamp>_<slug>)")
    parser.add_argument("--answers", default=None, help="JSON answers for the first clarifying pause (non-interactive)")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    settings = get_settings()
    if not settings.has_llm():
        console.print("[yellow]No LLM key found: running in deterministic fallback mode.[/yellow]")
    if not settings.has_adzuna():
        console.print("[yellow]No Adzuna key found: fetching will fail gracefully.[/yellow]")

    raw_text = args.request
    role = args.role
    location = args.location
    if raw_text and not role and not location:
        role = raw_text
        location = ""
    request = HiringRequest(
        role=role,
        location=location,
        seniority=args.seniority,
        work_mode="remote" if args.remote else None,
        currency=args.currency,
        raw_text=raw_text if (raw_text and not args.role and not args.location) else None,
    )

    thread_id = args.thread or f"run-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 80}
    graph = build_graph()

    try:
        result = graph.invoke(make_initial_state(request.model_dump()), config)
        preset_answers = _parse_answers(args.answers)
        while True:
            interrupts = result.get("__interrupt__") if isinstance(result, dict) else None
            if not interrupts:
                break
            payload = interrupts[0].value if hasattr(interrupts[0], "value") else interrupts[0]
            answers = preset_answers if preset_answers is not None else _ask_questions(payload)
            preset_answers = None
            result = graph.invoke(Command(resume=answers), config)
    except Exception as exc:
        console.print(f"[bold red]Run failed:[/bold red] {exc}")
        if args.verbose:
            traceback.print_exc()
        return 1

    brief = result.get("brief") or {}
    if not brief:
        console.print("[red]No brief was produced.[/red]")
        for err in result.get("errors", []):
            console.print(f"  - {err}")
        return 1

    out_dir = Path(args.out) if args.out else Path("runs") / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}_{_slug(request.role or 'run')}"
    paths = _save_run(result, out_dir)

    console.print()
    console.print(Markdown(result.get("brief_markdown", "")))
    console.print()
    console.print(
        Panel(
            f"[green]Saved:[/green] {paths['brief_md']}\n"
            f"[green]JSON:[/green] {paths['brief_json']}\n"
            f"[dim]Thread: {thread_id}[/dim]",
            title="Run complete",
            border_style="green",
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
