from __future__ import annotations

from datetime import datetime, timedelta, timezone


def make_postings(
    n: int = 40,
    *,
    title: str = "Data Analyst",
    location: str = "Bangalore, Karnataka",
    currency: str = "INR",
    base_salary: float = 900_000,
    salary_step: float = 7_500,
    description: str = "SQL Python Power BI Excel and stakeholder reporting.",
) -> list[dict]:
    now = datetime.now(timezone.utc)
    postings = []
    for i in range(n):
        postings.append(
            {
                "id": f"job-{i}",
                "title": title,
                "company": f"Company {i}",
                "location": location,
                "created": (now - timedelta(days=3 + (i % 12))).isoformat(),
                "salary_min": base_salary + i * salary_step,
                "salary_max": base_salary + 400_000 + i * salary_step,
                "salary_is_predicted": False,
                "currency": currency,
                "description": description,
                "url": f"https://example.test/job-{i}",
                "source_query": title,
                "skills": [],
                "seniority": None,
                "remote": None,
                "relevant": True,
                "relevance_reason": "",
            }
        )
    return postings
