# Submission checklist

## Verified (12 Dec, 18:55)

- [x] Public repo: <https://github.com/LohithP07/talent-market-scout-agent>
- [x] `.env` is not tracked; only `.env.example` is committed.
- [x] No assessment PDF in the repo; `*.pdf` is ignored.
- [x] No real keys in the working tree (`git grep` only finds placeholders).
- [x] `pytest -q` passes in a clean clone: **69 tests**.
- [x] `fix(intake)` location-scope fix and retired Nemotron ID committed; CI green at `00ea47d`.
- [x] `python -m scripts.check_setup` returns `error=None`.
- [x] Both sample folders exist and are committed:
  - `samples/clear_data_analyst_london/`
  - `samples/ambiguous_engineer_texas/`
- [x] Clear run has `rounds: 0` and `questions: []`; ambiguous run has `rounds: 1` and two answers.
- [x] Both `brief.json` files contain `as_of`, `run_notes`, `insights[].confidence` and
  `insights[].evidence_count`.
- [x] README, write-up, code tour, interview notes and demo script match the live runs.
- [x] One-page write-up PDF generated locally at `Talent_Market_Scout_Writeup.pdf` (not committed).

## Remaining

- [ ] Record the 2–3 minute demo using [`docs/demo-script.md`](demo-script.md).
- [ ] Upload the demo to Loom / YouTube unlisted / Drive and copy the link.
- [ ] Open the public repo in an incognito window; check the README image and sample links.
- [ ] Email the repo, write-up and demo link; confirm no secrets and no assessment PDF.

## Submission package

| Item | Location |
|---|---|
| Code | <https://github.com/LohithP07/talent-market-scout-agent> |
| One-page write-up | `Talent_Market_Scout_Writeup.pdf` (or [`docs/write-up.md`](write-up.md)) |
| Clear sample | [`samples/clear_data_analyst_london/`](../samples/clear_data_analyst_london/) |
| Ambiguous sample | [`samples/ambiguous_engineer_texas/`](../samples/ambiguous_engineer_texas/) |
| Demo script | [`docs/demo-script.md`](demo-script.md) |
| Interview notes | [`docs/interview-questions.md`](interview-questions.md) |

## If the repo needs to be made public again

```bash
gh repo edit LohithP07/talent-market-scout-agent --visibility public --accept-visibility-change-consequences
```
