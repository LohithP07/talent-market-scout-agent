from __future__ import annotations

from app.analysis.skills import canonicalize_skills
from app.text import compact_money, title_case_role


def test_title_case_role_keeps_acronyms():
    assert title_case_role("software engineer") == "Software Engineer"
    assert title_case_role("data analyst (bi/sql)") == "Data Analyst (BI/SQL)"
    assert title_case_role("senior .net developer") == "Senior .NET Developer"


def test_compact_money_formats_decimals_and_ranges():
    assert compact_money("A median of £50000.0.", "GBP") == "A median of £50k."
    assert (
        compact_money("IQR £40750.0 to £85000.0.", "GBP")
        == "IQR £41k to £85k."
    )
    assert compact_money("Median $165000.", "USD") == "Median $165k."


def test_compact_money_leaves_other_currencies_alone():
    assert compact_money("Median €65000.", "GBP") == "Median €65000."


def test_net_canonicalises_to_dotnet():
    assert canonicalize_skills(["NET", "net", ".NET"]) == [".NET"]
