# Getting the two keys (10 minutes)

You need **one LLM key** and **one Adzuna key**. Neither is committed to the repo; both go in `.env`.

## 1. Adzuna (free, instant)

1. Open <https://developer.adzuna.com/signup>.
2. Register with your email and a password (no card).
3. Open the dashboard / "Apps" section and create an app (any name).
4. Copy the **App ID** and **App Key**.

Adzuna's free tier is evaluation-sized: keep a disk cache and a per-run call budget. The agent
already caches responses in `.cache/adzuna/` and caps calls at `MAX_TOOL_CALLS=6`.

## 2. LLM key

### Option A — Google Gemini (free tier, fastest)

1. Open <https://aistudio.google.com/app/apikey>.
2. Sign in with a Google account and click **Create API key**.
3. Copy the key.

In `.env`:

```dotenv
LLM_PROVIDER=google
LLM_MODEL=gemini-3.5-flash-lite
LLM_FALLBACK_MODEL=gemini-3.1-flash-lite
GOOGLE_API_KEY=your-key-here
```

The lite models are used because they return structured output and tool calls in 1–3 seconds;
larger Gemini models can take 30–60 seconds per call.

### Option B — OpenAI

```dotenv
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
LLM_FALLBACK_MODEL=gpt-4o-mini
OPENAI_API_KEY=sk-...
```

### Option C — Anthropic

```dotenv
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-5-haiku-latest
LLM_FALLBACK_MODEL=claude-3-5-sonnet-latest
ANTHROPIC_API_KEY=sk-ant-...
```

### Option D — NVIDIA Nemotron (OpenAI-compatible NIM)

1. Open <https://build.nvidia.com> and pick a Nemotron model.
2. Click **Get API Key**; the key starts with `nvapi-`.

```dotenv
LLM_PROVIDER=nvidia
LLM_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
LLM_FALLBACK_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
NVIDIA_API_KEY=nvapi-...
```

NVIDIA NIM exposes an OpenAI-compatible API at
`https://integrate.api.nvidia.com/v1`, so no extra package is needed. Confirm the exact
model ID against `GET /v1/models` on your account. The agent needs tool calling, so pick a
Nemotron instruct model that supports function calling (`nemotron-3-super`, `nemotron-3-ultra`).
An API key is read from `NVIDIA_API_KEY`; also set `LLM_PROVIDER=nvidia`.

## 3. Fill `.env`

```dotenv
ADZUNA_APP_ID=...
ADZUNA_APP_KEY=...
LLM_PROVIDER=google
LLM_MODEL=gemini-3.5-flash-lite
LLM_FALLBACK_MODEL=gemini-3.1-flash-lite
GOOGLE_API_KEY=...
```

## 4. Verify

```bash
python -m scripts.check_setup
```

Expected: `LLM key: SET`, `Adzuna key: SET`, and an Adzuna test line with `error=None`.

## 5. Run

```bash
python -m app.cli --role "Data Analyst" --location "London"
python -m app.cli --role "Engineer" --location "Texas"
python -m streamlit run app/ui.py
```

## 6. Generate the two sample runs

```bash
python -m scripts.run_samples
```

This writes `samples/clear_data_analyst_london/` and
`samples/ambiguous_engineer_texas/`.

**Never commit `.env`.** It is already in `.gitignore`; check `git status` before pushing.
