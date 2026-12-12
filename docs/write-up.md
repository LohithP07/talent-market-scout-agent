# Talent Market Scout Agent — Write-up

**Thesis:** a deterministic spine with LLM joints. The model decides what to ask, what to search and
what to extract; Python decides when to pause, when to retry, how to compute numbers and how
confident to be.

## Architecture

```text
intake → assess_clarity ──(clear)──────────────► plan_search → fetch → evaluate_results
              │                                                   ▲            │
              └──(ambiguous)──► clarify [interrupt] ──────────────┘   (too few, ≤2) │
                                                          broaden ◄───────────────┘
                                              analyse_batches [Send] → merge → write_brief → END
```

The graph has eleven nodes and three conditional edges. The two required decisions are explicit conditional
edges, not `if` statements inside a mega-node: `assess_clarity → clarify | plan_search`, and
`evaluate_results → prepare_batches | broaden`. Tool use is bounded too: `fetch` runs a model-driven
`search_jobs` loop within a six-call budget, with a deterministic fallback. `analyse_batches` fans
out with `Send` and merges with an `operator.add` reducer.

State is a JSON-serializable `TypedDict` (`request`, `clarity`, `clarification`, `plan`, `attempts`,
`postings`, `fetch_stats`, `batch_results`, `stats`, `analysis`, `brief`, `errors`). Pydantic
validates every boundary — tool args, structured LLM output, the final `MarketBrief` — so checkpoints
stay portable and output is never parsed from free text.

## Human-in-the-loop

The pause is after intake and before search planning, because the answers must change the search.
Questions are generated in `assess_clarity` and stored before the pause. `clarify` begins with
`interrupt({...})`; on resume LangGraph re-executes the node from the top, so making the interrupt the
first statement means no LLM call is repeated and the questions cannot change. The CLI and UI resume
with `Command(resume=answers)` on the same `thread_id`. The UI also puts the thread id in the URL and
rebuilds the pending interrupt with `graph.get_state(config)` after a refresh. A missing or
open-ended answer becomes a recorded assumption rather than blocking the run.

## What it produced

Two live runs are in `samples/`. **Data Analyst, London:** 69 relevant postings from 57 employers,
median disclosed pay **£78k** (middle 50% £48k–£106k, n=34, 49% disclosure), with SQL, Power BI and
Excel leading the skills. **Engineer, Texas:** the agent paused, asked which discipline and which part
of Texas, then analysed 77 postings with a **$165k** median (n=25, 32% disclosure); because only 43%
of postings named Austin, it labels demand an upper bound rather than a local count.

## Failure modes

- **Adzuna snippets undercount skills.** I report skill-evidence coverage and cap skills confidence
  when coverage is low.
- **Salaries are often predicted.** `salary_is_predicted` values are excluded from the median and
  reported separately; disclosure below 10% forces **Low** confidence.
- **Live snapshots drift.** Adzuna inventory changes daily, so a median built from 25–35 disclosed
  salaries moves when a few ads enter or leave. Every brief is stamped `as_of` and ships its posting
  IDs, and confidence falls when disclosure or skill coverage is thin.
- **Postings measure demand, not supply.** The outlook is a demand-side heuristic, not a validated
  time-to-fill model.
- **Dedupe is heuristic.** Cross-publisher duplicates can remain and same-title roles at one employer
  can over-merge; the count is reported.
- **`MemorySaver` is demo-grade.** A process restart loses paused runs; production needs a durable
  checkpointer.

## What I would build next

1. **An evaluation set** — hand-label postings for relevance, skills and disclosure; measure
   extraction quality and brief factuality.
2. **A durable checkpointer** plus auth and per-tenant quotas.
3. **A real skill taxonomy** (ESCO/O*NET) instead of the alias map.
4. **Time-series demand/pay benchmarking** and a CSM feedback loop where edits become preferences.

I deliberately chose a working, explainable eleven-node graph with a real pause, real tool calls and
traceable numbers over features I could not defend line by line.
