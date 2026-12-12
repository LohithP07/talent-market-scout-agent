# Interview preparation

They will share a screen, give you a role and location on the spot, run the agent, and ask why it
made each decision. Keep these answers short and point at the code.

## Likely questions

**1. Walk me through the graph.**
Ten nodes, four routing points. `intake → assess_clarity`; clear goes to `plan_search`, ambiguous
goes to `clarify` (interrupt) then `plan_search`. `fetch → evaluate_results`; enough goes to
`prepare_batches`, too few goes to `broaden` and back to `fetch`, capped at two. `prepare_batches`
fans out with `Send` to `analyse_batch`, then `merge_analysis → write_brief`.

**2. Why separate `assess_clarity` and `clarify`?**
One decides, one pauses. Questions are generated before the pause and stored in state, so the
resume is idempotent: the node re-runs from the top, but `interrupt()` is the first statement, so no
LLM call is repeated and the questions cannot change.

**3. What happens if I refresh the page during the pause?**
The thread id is in the URL (`?thread=...`); on load the UI calls `graph.get_state(config)` and
rebuilds the pending interrupt from the checkpointer. The run resumes on the same thread.

**4. Why `MemorySaver`?**
Zero infrastructure for a three-day build. Tradeoff: a process restart loses paused runs; production
would use Postgres/SQLite. Say this before they ask.

**5. How do you stop the LLM inventing numbers?**
Python computes all demand, pay, skill and confidence values. The final narrative call is validated
against a whitelist of numbers from the stats; any sentence with an unknown figure is rejected and
the deterministic version is kept. Confidence is computed, never generated.

**6. How do you handle more than 200 postings?**
Token-bounded batches (30 by default), `Send` for parallel map, `operator.add` reducer, merge in
`merge_analysis`, `max_concurrency` to avoid rate limits. If the set exceeds `MAX_POSTINGS`, it is
capped and the brief says so.

**7. How do you dedupe?**
Exact Adzuna id → company/title/location/salary fingerprint → 5-gram description similarity within
the same employer. Counts are split by method in `run_notes`. Cross-publisher duplicates can still
slip through; say so.

**8. How do you normalize pay?**
Local currency, annual period. Structured Adzuna salaries are annual (values under 500 treated as
hourly); description strings are parsed for `LPA`, `lakh`, `k`, hourly/monthly markers. Predicted
salaries are excluded from the median and reported separately; disclosure rate is explicit.

**9. Why not a single ReAct agent?**
The rubric asks for routing decisions in the graph. A single agent hides the pause, the retry cap
and the evidence path. The ten-node graph is testable and explainable; the tool loop is bounded
inside `fetch`.

**10. What is the biggest weakness?**
Postings measure demand, not supply. The outlook is a demand-side heuristic, not a validated
time-to-fill model. Adzuna snippets also undercount skills; I report description coverage and cap
confidence. `MemorySaver` is demo-grade.

**11. How would you scale to 100 CSMs?**
Durable checkpointer, auth/tenant isolation, async API + queue, per-tenant quotas, shared cache,
observability (tokens/calls/latency), a golden-set evaluation harness, and a feedback loop from CSM
edits.

**12. Why Streamlit?**
Fastest way to implement a real pause and show the brief. Tradeoff: rerun model. Production would
be FastAPI + React with the same graph.

**13. What did you cut and why?**
Auth, DB, Docker, multi-agent orchestration, long-term memory, deployment. The brief says a working
core beats many unfinished extras; the rubric weights architecture and HITL at 45%.

**14. How do you test the graph?**
Fake LLM/tool tests for the clear path, ambiguous interrupt/resume, retry cap, zero results, model
tool calls, and the number whitelist, plus unit tests for salary, dedupe, skills, confidence and
outlook. `pytest -q`.

**15. What would you build next?**
An evaluation set with hand-labelled postings (relevance, skills, salary disclosure), a durable
checkpointer, a real skill taxonomy (ESCO/O*NET), time-series demand, and CSM feedback memory.

## Live-run scenarios to rehearse

| Input | Expected behavior |
|---|---|
| `Data Analyst, Bangalore` | No pause; brief |
| `Engineer, Texas` | 2 questions; resume; brief |
| `Registered Nurse, Manchester` | No pause; GBP; skills |
| `Warehouse Associate, Dallas` | No pause; hourly pay parsing |
| `DevOps Engineer, Singapore` | No pause; SGD |
| `Content Writer, Remote` | Country question; no crash |
| `Marine Biologist, Bozeman` | Unsupported country → graceful message, no crash |
| `Data Anlyst, Bangalore` | Still resolves; brief |

## Demo checklist

- [ ] Terminal font readable at 1080p.
- [ ] `python -m scripts.check_setup` passes.
- [ ] Ambiguous run recorded; clear run files in `samples/`.
- [ ] Show `app/graph.py`, the interrupt, `Command(resume=...)`, and the brief's evidence counts.
- [ ] Say the biggest weakness without being asked.
