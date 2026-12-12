# Talent Market Scout Agent

A human-in-the-loop **LangGraph** agent that turns a hiring request into a short, evidence-backed
talent market brief: how many jobs are open, what they pay, which skills employers ask for, and
how hard the role will be to fill.

Built for the Joveo AI Enablement Intern technical assessment.

---

## What it does

Input:

```text
Data Analyst, London
```

Output: a Markdown + JSON brief with:

- market size and relevant posting count, after dedupe;
- median and middle-50% pay, **only from postings that disclose it**;
- most-requested skills, counted once per posting;
- insights tagged **High / Medium / Low**, each with the number of postings behind it;
- a suggested title, salary band and skills to lead the job description with;
- a hiring outlook (**Favourable / Competitive / Hard to fill**) with a one-line reason;
- run notes: questions asked, answers, postings analysed, retries, assumptions and non-fatal errors.

If the request is ambiguous (`Engineer, Texas`), the graph **pauses** after intake and asks 1–3
targeted questions, then **resumes on the same thread** with the answers in state. If the request
is already specific, the pause is skipped.

![Streamlit UI showing a finished brief](docs/ui-screenshot.png)

*Live UI run; the committed files in `samples/` are point-in-time snapshots.*

---

## Architecture

```text
START
  │
  ▼
intake ──► assess_clarity
              │
      clear   │   ambiguous
              ▼
           clarify  ◄── interrupt() / Command(resume=...)
              │
              ▼
          plan_search
              │
              ▼
            fetch  ◄── @tool search_jobs (model chooses calls, bounded)
              │
              ▼
       evaluate_results
          │              │
   enough │              │ too few & attempts < 2
          │              ▼
          │           broaden ──► fetch
          │
          │ too few & attempts = 2
          ▼
     analyse_batches (Send)
          │
          ▼
        merge
          │
          ▼
     write_brief
          │
          ▼
         END
```

**Design thesis: a deterministic spine with LLM joints.**

- The LLM decides **what to ask**, **which searches to run**, and **which skills to extract**.
- Python decides **when to pause**, **when to retry**, **how to compute pay/dedupe**, and **how
  confident to be**.
- Every number in the brief is computed from the postings; the LLM's narrative is validated against
  a whitelist of computed numbers, so it cannot invent a statistic.

### State

`app/state.py` contains a JSON-serializable `TypedDict`. Pydantic models validate every boundary
(tool args, LLM output, final brief). Key fields:

| Field | Purpose |
|---|---|
| `request` | Parsed role, location, seniority, work mode |
| `clarity` | Whether to pause, the 1–3 questions, assumptions |
| `clarification` | Questions asked and answers given |
| `plan` | Title variants, country, location, recency window, relevance terms |
| `attempts` | Broadening attempts (max 2) |
| `postings` | Normalized postings with relevance flags |
| `fetch_stats` | Fetched, deduped, relevant, duplicates removed, market count |
| `batch_results` | Parallel per-batch extraction results (`operator.add`) |
| `stats` | Deterministic aggregates: demand, compensation, skills |
| `analysis` | Insights, recommendation, outlook, method |
| `brief` | Validated `MarketBrief` JSON |
| `errors` | Non-fatal failures (`operator.add`) |

---

## Quickstart

Requirements: Python 3.11+ (tested on 3.15), an LLM API key, and a free
[Adzuna](https://developer.adzuna.com/) key. Step-by-step key setup:
[`docs/setup-keys.md`](docs/setup-keys.md).

```bash
git clone https://github.com/LohithP07/talent-market-scout-agent.git
cd talent-market-scout-agent

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env      # Windows: copy .env.example .env
# edit .env and add your keys
```

Run the CLI:

```bash
python -m app.cli --role "Data Analyst" --location "London"
```

Run the ambiguous scenario:

```bash
python -m app.cli --role "Engineer" --location "Texas"
```

Run the web UI:

```bash
python -m streamlit run app/ui.py
```

Without keys, the agent still runs end-to-end in **deterministic fallback mode** (no LLM calls),
which is useful for testing the graph and the pause. Real briefs need Adzuna and an LLM key.

### Environment

| Variable | Purpose |
|---|---|
| `LLM_PROVIDER` | `openai`, `anthropic`, `google` or `nvidia` |
| `LLM_MODEL` | e.g. `gemini-3.5-flash-lite`, `gpt-4o-mini`, `claude-3-5-haiku-latest`, `nvidia/nemotron-3.5-lightning-30b-a3b` |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GOOGLE_API_KEY` / `NVIDIA_API_KEY` | Provider key |
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | Free Adzuna credentials |
| `MAX_RELEVANT_TARGET` | Relevant-posting target (default 50) |
| `MAX_SEARCH_ATTEMPTS` | Broadening cap (default 2) |
| `MAX_TOOL_CALLS` | Tool-call budget per fetch (default 6) |

---

## Sample runs

Two runs are in [`samples/`](samples/):

| Run | Request | What it demonstrates |
|---|---|---|
| [`clear_data_analyst_london`](samples/clear_data_analyst_london/) | `Data Analyst, London` | Clear request → no pause → brief |
| [`ambiguous_engineer_texas`](samples/ambiguous_engineer_texas/) | `Engineer, Texas` | Ambiguous request → 2 questions → resume → brief |

The London run analysed **69 relevant postings** from 57 employers and found a **£78k median**
disclosed salary (middle 50% £48k–£106k, n=34, 49% disclosure). The Austin run analysed **77 relevant
postings** after clarification and found a **$165k median** (middle 50% $125k–$173k, n=25, 32%
disclosure); it also flags that only 43% of postings name the target location, so demand is an upper
bound. Both briefs carry confidence tags, skill-evidence coverage and run notes.

Regenerate both with:

```bash
python -m scripts.run_samples
```

Each folder contains:

- `request.json` — the exact input;
- `questions.json` — questions asked, answers given, assumptions (empty list for the clear run);
- `brief.json` — the full structured brief;
- `brief.md` — the client-ready brief;
- `postings.json` — the deduped postings used, including IDs and URLs;
- `run_notes.json` — counts, retries, models, timestamps, errors.

The postings are a snapshot: Adzuna data changes daily. `brief.json.as_of` records the retrieval
time, and `postings.json` preserves the evidence behind every number.

---

## How it works

### 1. Intake and clarity

`assess_clarity` first applies deterministic checks (missing role, missing location, unsupported
country, state-wide location scope). If none fire, it asks the model for a structured
`ClarityAssessment`. Questions are generated **before** the pause and stored in state.

`clarify` starts with:

```python
answers = interrupt({"questions": state["clarity"]["questions"], "request": state["request"]})
```

On resume, the node re-executes from the top; because `interrupt()` is the first statement, no
side effects are duplicated and the questions are stable. The CLI/UI call
`graph.invoke(Command(resume=answers), config)` with the **same `thread_id`**. `MemorySaver` keeps
the paused state; the Streamlit UI stores the thread id in the URL and rebuilds the pending
interrupt with `graph.get_state(config)` after a browser refresh.

### 2. Search planning and fetching

`plan_search` produces 3–6 title variants, the Adzuna country, the location query, a recency window
and relevance/exclude terms. `fetch` runs a bounded tool loop: the model chooses `search_jobs`
calls, the graph caps the budget, and a deterministic fallback runs if the model is unavailable.
Postings are normalized, deduped (exact ID → company/title/location fingerprint → description
similarity within the same employer) and filtered for relevance.

### 3. The retry loop

`evaluate_results` counts **relevant** postings, not raw ones. If fewer than 50, `broaden` adds title
variants and widens the distance/recency window, then routes back to `fetch`. After **two**
attempts the graph proceeds with what it has and `run_notes` says so.

### 4. Analysis

Postings are split into token-bounded batches (30 by default) and sent to `analyse_batch` with
LangGraph's `Send` API. The model extracts skills, seniority, salary mentions and demand signals.
`merge_analysis` does all arithmetic in Python:

- **Demand:** relevant count, recency, employer concentration, location match.
- **Compensation:** currency/period normalization; hourly → annual; `salary_is_predicted` values are
  excluded from the median and reported separately; description-parsed salaries supplement
  structured fields; median and p25/p75; disclosure rate.
- **Skills:** alias canonicalization (`Postgres`/`PostgreSQL`, `Power BI`/`powerbi`), counted once per
  posting, technical vs. domain vs. soft; shares are computed over postings that yielded skill
  evidence, and that coverage is reported.

**Confidence is computed, not generated.** Each insight's tag depends on evidence count,
consistency and a data-quality gate:

| Dimension | n | Consistency | Data quality | High | Medium |
|---|---|---|---|---|---|
| Demand | Relevant postings | Location match | Unresolved locations | n≥25, match≥0.75 | n≥10 |
| Compensation | Disclosed salaries | 1 − IQR/median | Disclosure rate | n≥25, disclosure≥50% | n≥8, disclosure≥15% |
| Skills | Postings with skill evidence | Top-skill share | Skill-evidence coverage | n≥25, share≥35%, coverage≥60% | n≥10, share≥20% |

If fewer than 10% of postings disclose pay, compensation is capped at **Low**, regardless of n.

### 5. Brief

`write_brief` assembles a validated `MarketBrief`, renders Markdown, and records run notes from
state (not from the model). If an LLM key is present, a final structured narrative call tightens
the summary and insights; a number whitelist rejects any sentence containing a figure that is not
in the computed stats. If the call fails, the deterministic brief is used.

---

## Design decisions and tradeoffs

| Decision | Why | Tradeoff |
|---|---|---|
| Explicit graph, not a single ReAct agent | Routing is visible, testable and bounded; the pause is a graph control-flow event | More nodes to explain |
| `TypedDict` state, Pydantic at boundaries | Checkpoint-safe, partial updates; validation where it matters | Two representations to keep in sync |
| Questions generated before `interrupt()` | Resume is idempotent; the node re-runs from the top | One extra state field |
| Deterministic math + LLM language | Every number is traceable; no hallucinated medians | Less "creative" analysis |
| `MemorySaver` | Zero infrastructure for a 3-day demo | State is lost on process restart; production needs Postgres/SQLite |
| Streamlit | Fastest way to handle a pause and show the brief | Rerun model; not a production frontend |
| Adzuna | Free key, real postings, documented API | Coverage is country-limited; descriptions are snippets; salaries are often predicted |

---

## Known limitations

- **Demand, not supply.** Postings measure employer demand; the hiring outlook does not observe
  candidate supply or actual time-to-fill. It is a heuristic, not a prediction.
- **Adzuna coverage and snippets.** Only 15 country markets; descriptions are excerpts, so skill
  counts undercount requirements buried in the full job description.
- **Predicted salaries.** Adzuna fills salary fields with predictions; they are excluded from the
  median, but the disclosure rate can be low, especially in India. The brief says so.
- **Dedupe is heuristic.** Exact/fingerprint/similarity matching can miss cross-publisher duplicates
  and can over-merge identical roles at one employer. Counts are reported.
- **Relevance is rule-based.** Title families plus description terms; adjacent roles can slip in or
  be excluded. The brief reports the excluded count.
- **Skill taxonomy is finite.** LLM extraction plus an alias map covers common data/software skills;
  rare synonyms may split counts.
- **`MemorySaver` is demo-grade.** A process restart loses paused runs. Production would use a
  durable checkpointer and auth.
- **Confidence thresholds are hand-set.** They encode caution, not statistical guarantees.
- **Cost/latency.** A run makes 4–12 Adzuna calls and 2–8 LLM calls, typically 20–60 seconds.

---

## Tests

```bash
pytest -q
```

Covers salary parsing/normalization, dedupe, skill canonicalization, role/location rules, confidence
boundaries, outlook rules, HTML escaping in the UI, and graph paths: clear skip, ambiguous
interrupt/resume, retry cap, zero-result handling and LLM-guided paths. **64 tests passing.**

---

## Repo structure

```text
app/
  cli.py              # interactive CLI, handles interrupts
  ui.py               # Streamlit UI, Civic Green theme, handles the pause
  graph.py            # StateGraph wiring and conditional edges
  state.py            # typed, JSON-serializable state
  config.py           # settings and thresholds
  llm.py              # model factory, structured output retries, tool call
  prompts.py          # prompt templates + version
  location.py         # country/currency resolution
  text.py             # role title-casing and money formatting
  tools/adzuna.py     # @tool search_jobs, retries, cache, redaction
  nodes/
    intake.py         # intake, assess_clarity, clarify (interrupt)
    search.py         # plan_search, fetch, evaluate_results, broaden
    analysis.py       # prepare/analyse batches, merge, write_brief
  analysis/
    salary.py         # parsing and normalization
    skills.py         # taxonomy and counting
    dedupe.py         # exact/fingerprint/similarity
    relevance.py      # title-family filtering
    confidence.py     # thresholds
    outlook.py        # rule table
    stats.py          # deterministic aggregates, insights, summary
  rendering/markdown.py
  rendering/ui_blocks.py   # HTML/CSS blocks for the Civic Green UI
samples/
tests/
docs/write-up.md
```

Submission docs: [`docs/write-up.md`](docs/write-up.md),
[`docs/demo-script.md`](docs/demo-script.md), [`docs/interview-questions.md`](docs/interview-questions.md),
[`docs/code-tour.md`](docs/code-tour.md),
[`docs/submission-checklist.md`](docs/submission-checklist.md), [`docs/setup-keys.md`](docs/setup-keys.md).

---

## Data and attribution

Jobs data from the [Adzuna API](https://developer.adzuna.com/). Adzuna's free tier is intended for
evaluation and research; check its current terms before commercial use. The brief footer includes
"Jobs data by Adzuna". No scraping is used.

## License

MIT (code only). Assessment document is not included in this repository.
