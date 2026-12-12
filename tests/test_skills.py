from __future__ import annotations

from app.analysis.skills import (
    canonicalize_skills,
    count_skills,
    extract_skills,
    top_technical,
    visible_skills,
)


def test_alias_merging():
    skills = extract_skills("We use Postgres and PostgreSQL, Power BI and powerbi, plus JavaScript and Java.")
    assert "PostgreSQL" in skills
    assert "Power BI" in skills
    assert "JavaScript" in skills
    assert "Java" in skills


def test_no_false_positive_for_java_in_javascript():
    skills = extract_skills("Strong JavaScript and TypeScript required.")
    assert "Java" not in skills
    assert "JavaScript" in skills


def test_count_once_per_posting():
    postings = [
        {"title": "Data Analyst", "description": "SQL SQL SQL and Python for analytics and reporting dashboards", "skills": ["SQL", "sql"]},
        {"title": "Data Analyst", "description": "Python and Power BI for dashboards and stakeholder reporting", "skills": []},
    ]
    stats, coverage = count_skills(postings)
    by_name = {s["skill"]: s["count"] for s in stats}
    assert by_name["SQL"] == 1
    assert by_name["Python"] == 2
    assert coverage == 1.0


def test_canonicalize_unknown_skill_preserved():
    assert canonicalize_skills(["Stakeholder Management", "Custom Thing"]) == [
        "Stakeholder Management",
        "Custom Thing",
    ]


def test_top_technical_excludes_soft_skills():
    stats = [
        {"skill": "Communication", "count": 10, "share": 0.5, "category": "soft"},
        {"skill": "SQL", "count": 8, "share": 0.4, "category": "technical"},
        {"skill": "Python", "count": 7, "share": 0.35, "category": "technical"},
    ]
    assert top_technical(stats, 2) == ["SQL", "Python"]


def test_visible_skills_drops_off_domain_terms_when_technical_exists():
    stats = [
        {"skill": "Sales", "count": 9, "share": 0.3, "category": "domain"},
        {"skill": "SQL", "count": 6, "share": 0.2, "category": "technical"},
    ]
    assert [s["skill"] for s in visible_skills(stats)] == ["SQL"]


def test_visible_skills_keeps_domain_terms_for_domain_roles():
    stats = [
        {"skill": "Nursing", "count": 9, "share": 0.3, "category": "domain"},
        {"skill": "Patient Care", "count": 6, "share": 0.2, "category": "domain"},
        {"skill": "Excel", "count": 5, "share": 0.17, "category": "technical"},
        {"skill": "Communication", "count": 5, "share": 0.17, "category": "soft"},
    ]
    visible = [s["skill"] for s in visible_skills(stats, role="Registered Nurse")]
    assert visible[0] == "Nursing"
    assert "Patient Care" in visible
    assert "Communication" not in visible
