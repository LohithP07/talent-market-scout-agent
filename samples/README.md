# Sample runs

Each folder is a complete, auditable run:

| File | What it is |
|---|---|
| `request.json` | The exact request passed to the agent |
| `questions.json` | Questions asked, answers given and assumptions. `rounds: 0` and `questions: []` means the clear-request path skipped the pause |
| `brief.json` | The full structured `MarketBrief` |
| `brief.md` | The client-ready Markdown brief |
| `postings.json` | The deduped postings used, with IDs, companies and URLs |
| `run_notes.json` | Fetched/analysed counts, retries, model, timestamps and non-fatal errors |

## Why the numbers can drift

Adzuna is a live API. The postings in these folders are a snapshot taken at the `as_of` time in
`brief.json`; re-running the agent later will produce different counts and salaries. The snapshot
and posting IDs are included so every number in the brief can be checked against the postings that
produced it.

## Runs

- `clear_data_analyst_london/` — `Data Analyst, London`; no pause. 69 relevant postings from 57
  employers; median disclosed pay £78k (middle 50% £48k–£106k, n=34, 49% disclosure).
- `ambiguous_engineer_texas/` — `Engineer, Texas`; pauses to ask which discipline and which part of
  Texas, then resumes on the same thread. 77 relevant postings; median disclosed pay $165k (n=25,
  32% disclosure). Only 43% of postings name Austin, so the brief labels demand an upper bound.
