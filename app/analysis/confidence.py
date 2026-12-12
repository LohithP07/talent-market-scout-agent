from __future__ import annotations

from typing import Literal

Confidence = Literal["High", "Medium", "Low"]


def tag(
    n: int,
    consistency: float,
    data_quality: float = 1.0,
    *,
    high_n: int = 25,
    medium_n: int = 10,
    high_consistency: float = 0.65,
    medium_consistency: float = 0.4,
    high_quality: float = 0.6,
    medium_quality: float = 0.25,
) -> Confidence:
    if n >= high_n and consistency >= high_consistency and data_quality >= high_quality:
        return "High"
    if n >= medium_n and consistency >= medium_consistency and data_quality >= medium_quality:
        return "Medium"
    return "Low"


def rationale(
    dimension: str,
    n: int,
    consistency: float,
    data_quality: float,
    result: Confidence,
) -> str:
    return (
        f"{dimension}: n={n}; consistency={consistency:.2f}; "
        f"data quality={data_quality:.2f} -> {result}."
    )


def demand_confidence(relevant: int, location_match: float) -> tuple[Confidence, str]:
    # Location matching is the main quality risk for demand counts.
    result = tag(relevant, consistency=1.0, data_quality=location_match, high_quality=0.75, medium_quality=0.5)
    return result, rationale("Demand", relevant, 1.0, location_match, result)


def compensation_confidence(n_disclosed: int, disclosure_rate: float, iqr_ratio: float | None) -> tuple[Confidence, str]:
    # Wide dispersion lowers confidence that a single band is meaningful.
    consistency = 1.0 if iqr_ratio is None else max(0.0, min(1.0, 1.0 - min(iqr_ratio, 1.0)))
    result = tag(
        n_disclosed,
        consistency=consistency,
        data_quality=disclosure_rate,
        high_n=25,
        medium_n=8,
        high_consistency=0.4,
        medium_consistency=0.2,
        high_quality=0.5,
        medium_quality=0.15,
    )
    if disclosure_rate < 0.1 and result != "Low":
        result = "Low"
    return result, rationale("Compensation", n_disclosed, consistency, disclosure_rate, result)


def skills_confidence(n: int, top_share: float, description_coverage: float) -> tuple[Confidence, str]:
    result = tag(
        n,
        consistency=top_share,
        data_quality=description_coverage,
        high_n=25,
        medium_n=10,
        high_consistency=0.35,
        medium_consistency=0.2,
        high_quality=0.6,
        medium_quality=0.3,
    )
    return result, rationale("Skills", n, top_share, description_coverage, result)


def evidence_confidence(n: int, coverage: float) -> tuple[Confidence, str]:
    result = tag(n, consistency=1.0, data_quality=coverage, high_quality=0.85, medium_quality=0.6)
    return result, rationale("Employers", n, 1.0, coverage, result)
