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

- `clear_data_analyst_bangalore/` — `Data Analyst, Bangalore`; should go straight through.
- `ambiguous_engineer_texas/` — `Engineer, Texas`; should pause, ask which discipline and which part
  of Texas, then resume on the same thread.
