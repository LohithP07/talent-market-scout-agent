from __future__ import annotations

from app.analysis.confidence import compensation_confidence, demand_confidence, skills_confidence
from app.analysis.outlook import compute_outlook
from app.nodes.analysis import prepare_batches


def _demand(**overrides):
    base = {
        "relevant": 40,
        "employer_count": 15,
        "stale_share": 0.1,
        "top5_share": 0.3,
        "median_age_days": 8.0,
    }
    return base | overrides


def _comp(**overrides):
    base = {
        "median": 1_000_000,
        "p25": 800_000,
        "p75": 1_200_000,
        "disclosure_rate": 0.6,
    }
    return base | overrides


def test_outlook_no_data():
    result = compute_outlook(_demand(relevant=0), _comp())
    assert result["verdict"] == "Hard to fill"
    assert result["inputs"]["rule"] == "no_data"


def test_outlook_thin_market():
    result = compute_outlook(_demand(relevant=6, employer_count=2), _comp())
    assert result["verdict"] == "Hard to fill"
    assert result["inputs"]["rule"] == "thin_market"


def test_outlook_stale_ads():
    result = compute_outlook(_demand(relevant=20, stale_share=0.5, employer_count=6), _comp())
    assert result["verdict"] == "Hard to fill"
    assert result["inputs"]["rule"] == "stale_ads"


def test_outlook_competitive_many_employers():
    result = compute_outlook(_demand(relevant=60, employer_count=20), _comp())
    assert result["verdict"] == "Competitive"
    assert result["inputs"]["rule"] == "many_employers"


def test_outlook_favourable_low_concentrated_demand():
    result = compute_outlook(_demand(relevant=15, employer_count=3, stale_share=0.0), _comp())
    assert result["verdict"] == "Favourable"


def test_confidence_compensation_capped_by_low_disclosure():
    result, _ = compensation_confidence(50, disclosure_rate=0.05, iqr_ratio=0.2)
    assert result == "Low"


def test_confidence_high_with_strong_evidence():
    result, _ = demand_confidence(40, 0.9)
    assert result == "High"
    result, _ = skills_confidence(40, top_share=0.5, skill_coverage=0.8)
    assert result == "High"


def test_confidence_medium_and_low_boundaries():
    result, _ = demand_confidence(12, 0.9)
    assert result == "Medium"
    result, _ = demand_confidence(3, 0.9)
    assert result == "Low"

def test_large_posting_set_is_batched_and_capped():
    postings = [{"id": str(i), "relevant": True} for i in range(250)]
    result = prepare_batches({"postings": postings, "fetch_stats": {}})
    assert len(result["batches"]) == 9
    assert all(len(batch) <= 30 for batch in result["batches"])
    assert result["fetch_stats"]["truncated"] is False

    postings = [{"id": str(i), "relevant": True} for i in range(350)]
    result = prepare_batches({"postings": postings, "fetch_stats": {}})
    assert sum(len(batch) for batch in result["batches"]) == 300
    assert result["fetch_stats"]["truncated"] is True
