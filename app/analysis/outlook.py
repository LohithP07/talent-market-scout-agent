from __future__ import annotations

from app.analysis.salary import iqr_ratio


def compute_outlook(demand: dict, compensation: dict) -> dict:
    """Rule-based hiring outlook.

    Postings measure demand, not candidate supply, so this is deliberately a
    demand-side heuristic. The rule that fires is recorded in `inputs` for audit.
    """
    relevant = int(demand.get("relevant") or 0)
    employers = int(demand.get("employer_count") or 0)
    stale = float(demand.get("stale_share") or 0)
    top5 = float(demand.get("top5_share") or 0)
    disclosure = float(compensation.get("disclosure_rate") or 0)
    ratio = iqr_ratio(compensation)

    inputs = {
        "relevant": relevant,
        "employers": employers,
        "stale_share": stale,
        "top5_share": top5,
        "pay_disclosure_rate": disclosure,
        "iqr_ratio": ratio,
    }

    if relevant == 0:
        return {
            "verdict": "Hard to fill",
            "reason": "No relevant postings were found; the market could not be assessed.",
            "inputs": inputs | {"rule": "no_data"},
        }

    if relevant < 10:
        return {
            "verdict": "Hard to fill",
            "reason": (
                f"Thin market: only {relevant} relevant postings were found after "
                f"{'two broadening attempts' if relevant else 'searching'}; scarcity and low demand "
                "cannot be separated from postings alone."
            ),
            "inputs": inputs | {"rule": "thin_market"},
        }

    if stale >= 0.4 and employers >= 5:
        return {
            "verdict": "Hard to fill",
            "reason": (
                f"{stale:.0%} of ads are older than 30 days across {employers} employers, "
                "suggesting roles are staying open."
            ),
            "inputs": inputs | {"rule": "stale_ads"},
        }

    if relevant >= 30 and employers >= 10:
        return {
            "verdict": "Competitive",
            "reason": (
                f"{relevant} relevant ads from {employers} employers, with a median age of "
                f"{demand.get('median_age_days') or 0:.1f} days; many employers are chasing the same profile."
            ),
            "inputs": inputs | {"rule": "many_employers"},
        }

    if ratio is not None and ratio >= 0.6 and disclosure >= 0.3:
        return {
            "verdict": "Competitive",
            "reason": (
                f"Wide pay dispersion (IQR/median = {ratio:.2f}) across {relevant} ads suggests "
                "employers are bidding for the same talent."
            ),
            "inputs": inputs | {"rule": "pay_dispersion"},
        }

    if employers <= 5 and relevant < 30:
        return {
            "verdict": "Favourable",
            "reason": (
                f"Only {employers} employers and {relevant} relevant ads; demand is not concentrated, "
                "so standard pay is likely competitive."
            ),
            "inputs": inputs | {"rule": "low_concentrated_demand"},
        }

    return {
        "verdict": "Competitive",
        "reason": (
            f"{relevant} relevant ads from {employers} employers; demand is broad enough that "
            "title and pay positioning will matter."
        ),
        "inputs": inputs | {"rule": "default_competitive"},
    }
