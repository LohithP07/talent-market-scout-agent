# Talent Market Scout Agent — Write-up

**One-line thesis:** a deterministic spine with LLM joints — the model decides what to ask, what to
search and what to extract; Python decides when to pause, when to retry, how to compute numbers and
how confident to be.

## Architecture

```text
intake → assess_clarity ──(clear)──────────────► plan_search → fetch → evaluate_results
              │                                                   ▲            │
              └──(ambiguous)──► clarify [interrupt] ──────────────┘            │
                                                                    (too few, ≤2) │
                                                          broaden ◄───────────────┘
                                                                              │
                                              analyse_batches [Send] → merge → write_brief → END
```

The state is a JSON-serializable `TypedDict` (`request`, `clarity`, `clarification`, `plan`,
`attempts`, `postings`, `fetch_stats`, `batch_results`, `stats`, `analysis`, `brief`, `errors`),
with Pydantic models validating every boundary. I kept the state flat and serializable so
`MemorySaver` can checkpoint it without pickling application objects.

The graph has ten nodes and four routing points. The two the brief asks for are explicit
conditional edges, not `if` statements hidden inside a mega-node:

1. **`assess_clarity`** returns a structured assessment. `route_clarity` sends clear requests to
   `plan_search` and ambiguous ones to `clarify`.
2. **`evaluate_results`** counts *relevant* postings. `route_results` either goes to
   `prepare_batches` or to `broaden`, capped at two attempts.

Tool use is also graph-bounded: `fetch` runs a bounded ReAct loop where the model chooses
`search_jobs` calls within a six-call budget; if the model is unavailable, a deterministic plan
fallback still fetches real postings. `analyse_batches` fans out with LangGraph's `Send` API and
merges with an `operator.add` reducer.

## Human-in-the-loop

The pause is after intake and before search planning, because the answers must change the search.
Questions are generated in `assess_clarity` and stored in state **before** the pause. `clarify`
starts with `interrupt({...})`; on resume LangGraph re-executes the node from the top, so keeping
the interrupt as the first statement means no LLM call is repeated and the questions cannot change
between the pause and the resume.

The CLI and Streamlit UI both resume with `Command(resume=answers)` on the same `thread_id`
(`MemorySaver`). The UI stores the thread id and a phase flag in `st.session_state`; the graph is
cached with `st.cache_resource`, so a browser refresh returns to the same paused thread. The clear
path skips the pause entirely, and the sample `questions.json` records that decision.

A vague answer gets one re-ask at most; after that the agent proceeds with a documented assumption.
This avoids the failure mode of looping forever on "whatever".

## Failure modes

- **Adzuna descriptions are snippets.** Skill counts undercount requirements buried in the full JD.
  I report description coverage and cap skills confidence when coverage is low.
- **Adzuna salaries are often predicted.** `salary_is_predicted` values are excluded from the median
  and reported separately; the disclosure rate is explicit. In thin-disclosure markets the pay band
  is directional, and the confidence gate forces **Low** below 10% disclosure.
- **Postings measure demand, not supply.** The hiring outlook is a demand-side heuristic, not a
  validated time-to-fill model. It says so in the method footer.
- **Dedupe is heuristic.** Exact ID, company/title/location fingerprint and description similarity
  catch most repeats, but cross-publisher duplicates and same-title roles at one employer can be
  missed or over-merged. The count is reported rather than hidden.
- **The outlook and confidence thresholds are hand-set.** They encode caution, not statistical
  certainty; the rationale string shows the inputs behind every tag.
- **`MemorySaver` is demo-grade.** A process restart loses paused runs. Production needs a durable
  checkpointer, auth and per-tenant quotas.

## What I would build next

1. **An evaluation set.** Hand-label 200 postings for relevance, skills and salary disclosure, then
   measure extraction precision/recall and brief factuality. This is the biggest gap.
2. **A durable checkpointer** (Postgres/SQLite) plus auth, so paused runs survive restarts and
   multiple CSMs can use it.
3. **A real skill taxonomy** (ESCO/O*NET) and embeddings for canonicalization, replacing the alias
   map and reducing long-tail splits.
4. **Time-series demand and pay benchmarking** using Adzuna history, plus a feedback loop where CSM
   edits to the brief become preferences (the LangGraph `Store` stretch goal).
5. **Cost and observability** per run: token/call budgets, traces, and a regression suite for
   prompts.

The core tradeoff I chose: a working, explainable ten-node graph with a real pause, real tool calls
and traceable numbers — rather than more features I could not defend line by line.
