"""Quick credential and connectivity check. Never prints secret values."""
from __future__ import annotations

from app.config import get_settings
from app.tools.adzuna import search_jobs


def main() -> int:
    settings = get_settings()
    print(f"LLM provider: {settings.llm_provider}")
    print(f"LLM model:    {settings.llm_model}")
    print(f"LLM key:      {'SET' if settings.has_llm() else 'MISSING'}")
    print(f"Adzuna key:   {'SET' if settings.has_adzuna() else 'MISSING'}")
    if not settings.has_adzuna():
        print("\nAdd ADZUNA_APP_ID and ADZUNA_APP_KEY to .env (free: https://developer.adzuna.com/).")
        return 1
    result = search_jobs.invoke(
        {
            "query": "Data Analyst",
            "country": "in",
            "location": "Bangalore",
            "page": 1,
            "results_per_page": 5,
            "max_days_old": 30,
            "title_only": True,
        }
    )
    print(f"\nAdzuna test: count={result.get('count')} returned={result.get('returned')} "
          f"cached={result.get('cached')} error={result.get('error')}")
    for posting in result.get("postings", [])[:3]:
        print(f"  - {posting['title']} | {posting['company']} | {posting['location']} | "
              f"{posting.get('salary_min')}-{posting.get('salary_max')} predicted={posting.get('salary_is_predicted')}")
    return 0 if not result.get("error") else 1


if __name__ == "__main__":
    raise SystemExit(main())
