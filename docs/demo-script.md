# Demo walkthrough script (2–3 minutes)

Record at 1080p with the CLI and the graph file open. Keep it under 3:00.

## 0:00–0:15 — Problem

> "A CSM gets 'Data Analyst, London' and has to answer three questions by hand: how many jobs,
> what should we pay, and which skills should the ad lead with. This agent answers them with real
> Adzuna postings and a traceable evidence trail."

## 0:15–0:45 — Graph

Show `app/graph.py` and the README diagram.

- Eleven nodes, three conditional edges.
- The two required decisions are explicit conditional edges: `route_clarity` and `route_results`.
- State is a JSON-serializable `TypedDict`; Pydantic at every boundary.

## 0:45–1:30 — Ambiguous run (the pause)

Run:

```bash
python -m app.cli --role "Engineer" --location "Texas"
```

- It pauses and asks two questions: which engineering discipline, and how wide in Texas.
- Show the questions, answer "Software engineer" and "Austin metro".
- Point out: same `thread_id`, same process, `MemorySaver`; the run resumes at `plan_search`, it
  does not restart.
- Show `samples/ambiguous_engineer_texas/questions.json` afterwards.

## 1:30–2:10 — The brief and the numbers

Open `samples/.../brief.md` and `brief.json`.

- Market size vs. relevant postings analysed; duplicates removed.
- Median and IQR are computed from **disclosed** salaries only; predicted salaries are excluded and
  the disclosure rate is shown.
- Every insight has a computed confidence tag and `n`.
- Open `postings.json` and match one insight to actual posting IDs.
- Show the hiring outlook rule and its one-line reason.

## 2:10–2:35 — Tradeoffs and failures

- Adzuna descriptions are snippets → skills undercount; I report skill-evidence coverage.
- Postings measure demand, not supply → the outlook is a heuristic, not time-to-fill.
- Dedupe is heuristic; counts are reported.
- `MemorySaver` is demo-grade; production needs a durable checkpointer.

## 2:35–2:45 — Close

> "The design is a deterministic spine with LLM joints: the model asks, searches and extracts;
> Python decides when to pause, when to retry, and how confident to be. That is what makes every
> number auditable."

## Pre-recording checklist

- [ ] `.env` has a working LLM and Adzuna key.
- [ ] `python -m scripts.check_setup` returns `error=None`.
- [ ] Cache is warm for the demo query (optional; avoids rate-limit surprises).
- [ ] Terminal font is readable at 1080p.
- [ ] Close unrelated tabs/notifications.
- [ ] Record the ambiguous run; keep the clear run's files for the repo.
