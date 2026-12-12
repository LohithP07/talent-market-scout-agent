from __future__ import annotations

from app.analysis.salary import (
    compute_compensation,
    iqr_ratio,
    normalize_structured_salary,
    parse_salary_mentions,
    percentile,
)


def test_parse_lpa_range():
    obs = parse_salary_mentions("Compensation: ₹6-9 LPA depending on experience.", "INR")
    assert obs
    assert obs[0]["low"] == 600_000
    assert obs[0]["high"] == 900_000


def test_parse_hourly_usd():
    obs = parse_salary_mentions("Pay is $40/hr for this contract.", "USD")
    assert obs
    assert obs[0]["low"] == 83_200
    assert obs[0]["high"] == 83_200


def test_parse_gbp_range_with_repeated_symbol():
    obs = parse_salary_mentions("Salary: £45,000 - £60,000 per annum.", "GBP")
    assert obs
    assert obs[0]["low"] == 45_000
    assert obs[0]["high"] == 60_000


def test_ignores_wrong_currency_and_unanchored_numbers():
    assert parse_salary_mentions("Salary: $90,000 per year", "INR") == []
    assert parse_salary_mentions("We have 5000 employees and 24/7 support.", "USD") == []


def test_does_not_treat_rs_inside_words_as_rupees():
    text = "7 years of experience, 84,000 stores, 30 countries and 700 clients."
    assert parse_salary_mentions(text, "INR") == []


def test_standalone_lpa_range_and_single():
    range_obs = parse_salary_mentions("CTC: 6-9 LPA depending on experience.", "INR")
    assert range_obs
    assert range_obs[0]["low"] == 600_000
    assert range_obs[0]["high"] == 900_000
    single = parse_salary_mentions("Compensation up to 12 LPA.", "INR")
    assert single
    assert single[0]["low"] == 1_200_000


def test_currency_anchored_lpa_range_not_duplicated():
    obs = parse_salary_mentions("Compensation: ₹6-9 LPA.", "INR")
    assert len(obs) == 1


def test_structured_hourly_is_annualised():
    obs = normalize_structured_salary(40, 50, "USD", False)
    assert obs is not None
    assert obs["low"] == 83_200
    assert obs["high"] == 104_000


def test_compute_compensation_median_and_disclosure():
    records = [
        {"low": 800_000, "high": 1_000_000, "predicted": False},
        {"low": 900_000, "high": 1_100_000, "predicted": False},
        {"low": 1_200_000, "high": 1_400_000, "predicted": False},
        {"low": 1_000_000, "high": 1_200_000, "predicted": True},
    ]
    comp = compute_compensation(records, total_relevant=10, currency="INR")
    assert comp["n_disclosed"] == 3
    assert comp["median"] == 1_000_000
    assert comp["p25"] == 950_000
    assert comp["p75"] == 1_150_000
    assert comp["disclosure_rate"] == 0.3
    assert comp["predicted_share"] == 0.1
    assert iqr_ratio(comp) == 0.2


def test_percentile_single_value():
    assert percentile([42], 0.5) == 42
    assert percentile([], 0.5) is None
