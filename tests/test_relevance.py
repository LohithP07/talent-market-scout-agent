from __future__ import annotations

from app.analysis.relevance import is_relevant


def _posting(title: str, description: str = "") -> dict:
    return {"title": title, "description": description, "id": "x"}


DATA_PLAN = {
    "title_variants": ["Data Analyst", "Business Data Analyst", "Analytics Analyst", "BI Analyst"],
    "exclude_terms": [],
    "relevance_terms": ["sql", "python", "analytics", "dashboard"],
}


def test_exact_title_is_relevant():
    ok, reason = is_relevant(_posting("Data Analyst"), DATA_PLAN)
    assert ok is True
    assert "matches" in reason


def test_data_engineer_is_not_a_data_analyst():
    ok, reason = is_relevant(_posting("AWS Data Engineer"), DATA_PLAN)
    assert ok is False
    assert "role family mismatch" in reason


def test_lead_data_analyst_is_relevant():
    ok, _ = is_relevant(_posting("Lead Data Analyst"), DATA_PLAN)
    assert ok is True


def test_business_analyst_without_analytics_description_is_not_relevant():
    ok, _ = is_relevant(_posting("Business Analyst"), DATA_PLAN)
    assert ok is False


def test_business_analyst_with_analytics_description_is_relevant():
    ok, _ = is_relevant(
        _posting("Business Analyst", "SQL Python dashboards and analytics reporting."),
        DATA_PLAN,
    )
    assert ok is True


def test_exclude_terms_block_civil_engineer():
    plan = {
        "title_variants": ["Software Engineer", "Software Developer"],
        "exclude_terms": ["civil", "mechanical"],
        "relevance_terms": ["python", "aws", "api"],
    }
    assert is_relevant(_posting("Civil Engineer"), plan)[0] is False
    assert is_relevant(_posting("Backend Engineer", "Python AWS APIs"), plan)[0] is True
