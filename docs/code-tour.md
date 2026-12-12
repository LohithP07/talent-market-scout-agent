# Code tour (for the live interview)

Open these six places. Each has a one-sentence explanation you can say out loud.

## 1. `app/graph.py` — the control flow

```python
builder.add_conditional_edges("assess_clarity", route_clarity, {"clarify": "clarify", "plan_search": "plan_search"})
builder.add_conditional_edges("evaluate_results", route_results, {"broaden": "broaden", "prepare_batches": "prepare_batches"})
```

> "These are the two decisions the brief asks for. They are graph edges, so they are visible,
> testable and resumable — not hidden in a prompt."

Also point at `prepare_batches` → `Send` and `analyse_batch` → `merge_analysis`:
> "Map-reduce for the >200-posting case; `batch_results` uses `operator.add`."

## 2. `app/nodes/intake.py` — the pause

```python
def clarify(state):
    payload = {"questions": state["clarity"]["questions"], "request": state["request"]}
    answers = interrupt(payload)
    ...
```

> "Questions are generated before the pause. `interrupt()` is the first statement, so when LangGraph
> re-runs the node on resume, no side effect is repeated and the questions cannot change."

Show `assess_clarity` deterministic checks above the LLM call:
> "Rules handle missing role/location/country; the model only handles semantic ambiguity, and Python
> discards non-material questions such as seniority or tech stack, so they cannot trigger a pause."

## 3. `app/nodes/search.py` — the tool loop

```python
ai = tool_call(messages, [search_jobs])
for call in ai.tool_calls:
    result, log = _invoke_tool(call["args"], plan)
```

> "The model chooses queries and pages; the plan owns country and location; the budget caps the loop.
> If there is no model, the deterministic fallback still fetches real postings."

Then `evaluate_results` / `broaden`:
> "Counts relevant, not raw, postings. After two broadening attempts it proceeds and the brief says so."

## 4. `app/nodes/analysis.py` — batching and the number guard

```python
return [Send("analyse_batch", {"batch": b, "batch_index": i}) for i, b in enumerate(batches)]
```

> "One batch per 30 postings, merged with `operator.add`."

```python
if _safe_text(narrative.summary, allowed) and 2 <= _sentence_count(narrative.summary) <= 3:
    analysis["summary"] = narrative.summary
```

> "The LLM can tighten the language, but any sentence containing a number not in the computed stats
> is rejected. Confidence tags are computed in Python, never generated."

## 5. `app/analysis/salary.py` — the pay trap

```python
if structured and not structured.get("predicted"):
    salary_records.append(structured)
elif text_ranges:
    salary_records.append(text_ranges[0])
elif structured:
    salary_records.append(structured)   # predicted; reported separately
```

> "Adzuna fills salary fields with predictions. Disclosure means `salary_is_predicted == 0`; predicted
> values are excluded from the median. That is why the brief can say 'only 32% disclose pay'."

## 6. `app/ui.py` — refresh-safe pause

```python
query_thread = st.query_params.get("thread")
snapshot = graph.get_state({"configurable": {"thread_id": query_thread}})
```

> "The thread id is in the URL. After a refresh, the UI rebuilds the pending interrupt from the
> checkpointer instead of losing the run."

## Useful live commands

```bash
python -m scripts.check_setup
python -m app.cli --role "Engineer" --location "Texas"
pytest -q
```

Inspect a paused thread in Python:

```python
from app.graph import build_graph
g = build_graph()
snap = g.get_state({"configurable": {"thread_id": "..."}})
print(snap.next)
print(snap.tasks[0].interrupts[0].value)
```

## If they ask you to change something live

| Request | Where |
|---|---|
| Ask about work mode too | `app/nodes/intake.py`, add a material `Question` in `assess_clarity` |
| Change "enough" to 100 | `.env` `MAX_RELEVANT_TARGET=100` |
| Add a skill alias | `app/analysis/skills.py`, `SKILL_ALIASES` |
| Change retry cap | `.env` `MAX_SEARCH_ATTEMPTS` |
| Add a third pause | `app/nodes/search.py`, `interrupt()` in `plan_search` or a new node |
| Tighten confidence | `app/analysis/confidence.py`, thresholds table |
