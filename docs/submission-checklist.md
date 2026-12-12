# Submission checklist

## Before pushing

- [ ] `.env` is **not** staged (`git status`).
- [ ] No PDF of the assessment in the repo (`*.pdf` is ignored).
- [ ] No API keys in the working tree: `git grep -n "sk-\|AIza\|app_key"` should only show placeholders.
- [ ] `pytest -q` passes.
- [ ] `python -m scripts.check_setup` returns `error=None`.
- [ ] `python -m scripts.run_samples` has produced both sample folders.
- [ ] `samples/*/questions.json` shows `rounds: 1` for the ambiguous run and `questions: []` for the clear run.
- [ ] `samples/*/brief.json` has `as_of`, `run_notes`, `insights[].confidence`, `insights[].evidence_count`.
- [ ] Clean clone test:

```bash
git clone https://github.com/<you>/talent-market-scout-agent.git /tmp/tms
cd /tmp/tms
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # Windows
# source .venv/bin/activate && pip install -r requirements.txt  # macOS/Linux
copy .env.example .env
# add keys, then:
python -m app.cli --role "Data Analyst" --location "Bangalore"
```

## Make the repo public

```bash
gh repo edit LohithP07/talent-market-scout-agent --visibility public --accept-visibility-change-consequences
```

Or: GitHub → repo → Settings → General → Danger Zone → Change visibility → Public.

## Submission package

- [ ] Public repo link.
- [ ] One-page write-up: `docs/write-up.md` (convert to PDF or paste into a Google Doc).
- [ ] 2–3 minute demo: Loom/YouTube unlisted/Drive link.
- [ ] Optional: deployed Streamlit link + short raw demo.
- [ ] Email: repo, write-up, demo; confirm no secrets and no assessment PDF.

## Last 30 minutes

- [ ] Re-run the clear sample after any code change (numbers drift; regenerate).
- [ ] Record the demo in one take; stop at 3:00.
- [ ] Check the repo in an incognito window (public, README renders, sample links work).
- [ ] Submit 1–2 hours before the 1:30 AM deadline.
