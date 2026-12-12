# Demo walkthrough script (2–3 minutes)

Record at 1080p. Have three windows ready: the Streamlit app, `app/graph.py`, and the two sample
briefs. Keep it under 3:00.

## 0:00–0:20 — Problem

> "A CSM gets 'Data Analyst, London' and has to answer three questions by hand: how many jobs, what
> should we pay, and which skills should the ad lead with. This agent answers them from real Adzuna
> postings, with a traceable evidence trail."

## 0:20–0:50 — Graph

Show `app/graph.py` and the README diagram.

- Eleven nodes, three conditional edges.
- The two required decisions are explicit edges: `route_clarity` and `route_results`.
- State is a JSON-serializable `TypedDict`; Pydantic validates every boundary.
- Design thesis: the model asks, searches and extracts; Python pauses, retries, computes and sets
  confidence.

## 0:50–1:50 — Ambiguous run (the pause)

In Streamlit, enter `Engineer` and `Texas`, then **Build market brief**.

- It pauses and asks two questions: which engineering discipline, and how wide in Texas.
- Point out: questions were generated **before** `interrupt()`, and the run resumes on the same
  `thread_id`; it does not restart.
- Choose **Software engineer** and **Austin metro**, then **Resume run**.
- While it runs, narrate the route: `plan_search` → bounded `search_jobs` loop → `evaluate_results`
  → `Send` batches → `merge_analysis` → `write_brief`.
- When the brief appears, read the KPI tiles on screen: the relevant count, the median disclosed
  salary and the disclosure rate. Point at the caveat that only a minority of postings name Austin,
  so demand is an upper bound. Live counts drift between runs; the committed Texas sample is the
  reference snapshot.

## 1:50–2:25 — Clear sample and evidence

Open `samples/clear_data_analyst_london/brief.md`.

- 69 relevant postings from 57 employers; £78k median, middle 50% £48k–£106k, n=34, 49% disclosure.
- SQL, Power BI and Excel lead the skills; skill-evidence coverage is 33%, so the brief says so.
- Open `brief.json` and one insight, then match its evidence count to postings in `postings.json`.
- Confidence tags are computed in Python, never generated; the narrative is checked against a
  whitelist of computed numbers.

## 2:25–2:45 — Tradeoffs and close

- Adzuna descriptions are snippets → skills undercount; I report coverage.
- Postings measure demand, not supply → the outlook is a heuristic, not time-to-fill.
- Dedupe is heuristic; counts are reported.
- `MemorySaver` is demo-grade; production needs a durable checkpointer.

> "The point is the split: the model does language, Python owns the numbers. That is what makes every
> figure auditable."

## Pre-recording checklist

- [ ] `.env` has a working LLM and Adzuna key.
- [ ] `python -m scripts.check_setup` returns `error=None`.
- [ ] Cache is warm for the demo query (optional; avoids rate-limit surprises).
- [ ] Streamlit is already open on the default `Data Analyst · London` example.
- [ ] `samples/clear_data_analyst_london/brief.md` is open in a second window.
- [ ] Terminal/browser font is readable at 1080p.
- [ ] Close unrelated tabs and notifications.
- [ ] Record the ambiguous live run; the clear run is the committed sample.
- [ ] Stop at 3:00.
