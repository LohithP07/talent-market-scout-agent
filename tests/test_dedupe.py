from __future__ import annotations

from app.analysis.dedupe import dedupe_postings, normalize_company


def _posting(pid: str, company: str = "Acme Inc", title: str = "Data Analyst",
             location: str = "Bangalore", salary: float = 900_000, description: str = "SQL Python " * 20):
    return {
        "id": pid,
        "title": title,
        "company": company,
        "location": location,
        "salary_min": salary,
        "description": description,
    }


def test_exact_id_dedupe():
    kept, stats = dedupe_postings([_posting("1"), _posting("1")])
    assert len(kept) == 1
    assert stats["removed_exact"] == 1


def test_fingerprint_dedupe():
    kept, stats = dedupe_postings([_posting("1"), _posting("2")])
    assert len(kept) == 1
    assert stats["removed_fingerprint"] == 1


def test_same_role_different_location_not_merged():
    kept, stats = dedupe_postings([_posting("1"), _posting("2", location="Mumbai")])
    assert len(kept) == 2
    assert stats["duplicates_removed"] == 0


def test_near_duplicate_description_removed():
    text = "We need a data analyst with SQL Python and Power BI experience to build dashboards. " * 5
    kept, stats = dedupe_postings(
        [_posting("1", company="Acme", salary=900_000, description=text),
         _posting("2", company="Acme", salary=910_000, description=text)]
    )
    assert len(kept) == 1
    assert stats["removed_similarity"] == 1


def test_company_normalisation():
    assert normalize_company("Acme Technologies Pvt. Ltd.") == "acme technologies"
    assert normalize_company("Acme Inc") == "acme"
