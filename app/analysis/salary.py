from __future__ import annotations

import re
from math import ceil, floor

CURRENCY_SYMBOLS = {
    "₹": "INR", "rs": "INR", "rs.": "INR", "inr": "INR",
    "$": "USD", "usd": "USD",
    "£": "GBP", "gbp": "GBP",
    "€": "EUR", "eur": "EUR",
    "s$": "SGD", "sgd": "SGD",
    "a$": "AUD", "aud": "AUD",
    "c$": "CAD", "cad": "CAD",
    "r$": "BRL", "brl": "BRL",
    "zar": "ZAR",
}

_ANCHOR = re.compile(
    r"(₹|\$|£|€|s\$|a\$|c\$|r\$|"
    r"(?<![a-z])rs\.?(?![a-z])|"
    r"\binr\b|\busd\b|\bgbp\b|\beur\b|\bsgd\b|\baud\b|\bcad\b|\bbrl\b|\bzar\b)\s*",
    re.IGNORECASE,
)
_LPA_RANGE = re.compile(
    r"(?<!\d)(\d[\d,]*(?:\.\d+)?)\s*(?:-|–|—|to)\s*(\d[\d,]*(?:\.\d+)?)\s*"
    r"(lpa|lakhs?\s+per\s+annum|lacs?\s+per\s+annum)",
    re.IGNORECASE,
)
_LPA_SINGLE = re.compile(
    r"(?<!\d)(\d[\d,]*(?:\.\d+)?)\s*(lpa|lakhs?\s+per\s+annum|lacs?\s+per\s+annum)",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(k|K|lakh|lakhs|lac|lacs|crore|cr|m|million)?")
_PERIOD = re.compile(
    r"(per\s+hour|hourly|/\s*hr|an\s+hour|per\s+annum|per\s+year|annually|/\s*year|"
    r"p\.a\.|lpa|lakhs?\s+per\s+annum|per\s+month|monthly|/\s*month|"
    r"per\s+week|weekly|per\s+day|daily|\bctc\b)",
    re.IGNORECASE,
)


def _to_float(text: str) -> float | None:
    try:
        return float(text.replace(",", ""))
    except (TypeError, ValueError):
        return None


def _multiplier(token: str | None) -> float:
    if not token:
        return 1.0
    token = token.lower()
    if token == "k":
        return 1_000.0
    if token in {"lakh", "lakhs", "lac", "lacs"}:
        return 100_000.0
    if token in {"crore", "cr"}:
        return 10_000_000.0
    if token in {"m", "million"}:
        return 1_000_000.0
    return 1.0


def _annualize(amount: float, period: str | None) -> float:
    p = (period or "").lower()
    if "hour" in p or "/hr" in p or "hr" in p:
        return amount * 2080.0
    if "day" in p or "daily" in p:
        return amount * 260.0
    if "week" in p:
        return amount * 52.0
    if "month" in p:
        return amount * 12.0
    return amount


def _period_from_context(context: str) -> str | None:
    match = _PERIOD.search(context)
    if not match:
        return None
    token = match.group(1).lower()
    if "hour" in token or "/hr" in token:
        return "hour"
    if "day" in token or "daily" in token:
        return "day"
    if "week" in token:
        return "week"
    if "month" in token:
        return "month"
    return "year"


def parse_salary_mentions(text: str, target_currency: str) -> list[dict]:
    """Extract salary ranges written in free text, annualised to the target currency.

    This is deliberately conservative: a currency anchor (₹, $, £, INR, ...) or an
    explicit LPA/CTC marker is required. Numbers without either are ignored rather
    than guessed.
    """
    if not text:
        return []
    results: list[dict] = []
    seen: set[str] = set()
    for match in _ANCHOR.finditer(text):
        currency = CURRENCY_SYMBOLS.get(match.group(1).lower())
        if not currency:
            continue
        if target_currency and currency != target_currency:
            continue
        tail = text[match.end(): match.end() + 80]
        numbers = list(_NUMBER.finditer(tail))
        if not numbers:
            continue
        first = numbers[0]
        low = _to_float(first.group(1))
        if low is None:
            continue
        context = text[max(0, match.start() - 20): match.end() + 100]
        context_scale = 1.0
        if re.search(r"lpa|lakh|lakhs|lac|lacs", context, re.IGNORECASE):
            context_scale = 100_000.0
        elif re.search(r"crore|\bcr\b", context, re.IGNORECASE):
            context_scale = 10_000_000.0
        low *= _multiplier(first.group(2)) if first.group(2) else context_scale

        high = low
        # range like "6-9" / "6 to 9" / "6 – 9", optionally repeating the currency
        between = tail[first.end(): numbers[1].start()] if len(numbers) > 1 else ""
        if len(numbers) > 1 and re.fullmatch(
            r"\s*(?:-|–|—|to)\s*(?:₹|rs\.?|inr|\$|usd|£|gbp|€|eur|s\$|sgd|a\$|aud|c\$|cad|r\$|brl|zar)?\s*",
            between or "",
            re.IGNORECASE,
        ):
            high_val = _to_float(numbers[1].group(1))
            if high_val is not None:
                high = high_val * (_multiplier(numbers[1].group(2)) if numbers[1].group(2) else context_scale)

        period = _period_from_context(context)
        if period is None:
            mult = (first.group(2) or "").lower()
            if mult in {"lakh", "lakhs", "lac", "lacs", "crore", "cr", "k", "m", "million"}:
                period = "year"
            elif 100_000 <= low <= 10_000_000:
                period = "year"
            elif low < 300:
                period = "hour"
            elif low < 10_000:
                period = "month"
            else:
                period = "year"

        low_annual = _annualize(low, period)
        high_annual = _annualize(high, period)
        if low_annual < 1_000 or low_annual > 100_000_000:
            continue
        raw = text[match.start(): match.end() + 60].strip()
        key = f"{round(low_annual)}-{round(high_annual)}-{currency}"
        if key in seen:
            continue
        seen.add(key)
        results.append(
            {
                "low": round(min(low_annual, high_annual), 2),
                "high": round(max(low_annual, high_annual), 2),
                "currency": currency,
                "period": "year",
                "raw": raw[:80],
                "source": "description",
                "predicted": False,
            }
        )

    # Indian ads often write "6-9 LPA" or "CTC 12 LPA" without a currency
    # symbol. Parse those explicitly, and skip the high number of a range when
    # the single-value pattern also matches it.
    if target_currency.upper() == "INR":
        range_spans: list[tuple[int, int]] = []
        for match in _LPA_RANGE.finditer(text):
            low = _to_float(match.group(1))
            high = _to_float(match.group(2))
            if low is None or high is None:
                continue
            low_annual, high_annual = low * 100_000, high * 100_000
            key = f"{round(low_annual)}-{round(high_annual)}-INR"
            if key in seen:
                range_spans.append((match.start(), match.end()))
                continue
            seen.add(key)
            range_spans.append((match.start(), match.end()))
            results.append(
                {
                    "low": round(min(low_annual, high_annual), 2),
                    "high": round(max(low_annual, high_annual), 2),
                    "currency": "INR",
                    "period": "year",
                    "raw": match.group(0)[:80],
                    "source": "description",
                    "predicted": False,
                }
            )
        for match in _LPA_SINGLE.finditer(text):
            if any(start <= match.start() < end for start, end in range_spans):
                continue
            amount = _to_float(match.group(1))
            if amount is None:
                continue
            annual = amount * 100_000
            key = f"{round(annual)}-{round(annual)}-INR"
            if key in seen:
                continue
            seen.add(key)
            results.append(
                {
                    "low": round(annual, 2),
                    "high": round(annual, 2),
                    "currency": "INR",
                    "period": "year",
                    "raw": match.group(0)[:80],
                    "source": "description",
                    "predicted": False,
                }
            )
    return results


def normalize_structured_salary(
    salary_min: float | None,
    salary_max: float | None,
    currency: str,
    predicted: bool | None,
) -> dict | None:
    if salary_min is None and salary_max is None:
        return None
    low = float(salary_min if salary_min is not None else salary_max)
    high = float(salary_max if salary_max is not None else salary_min)
    # Adzuna's structured fields are normally annualised. Very small values are
    # usually hourly rates; convert them rather than mixing periods.
    if high < 500:
        low *= 2080
        high *= 2080
    return {
        "low": round(min(low, high), 2),
        "high": round(max(low, high), 2),
        "currency": currency,
        "period": "year",
        "raw": f"{salary_min}-{salary_max}",
        "source": "structured",
        "predicted": bool(predicted),
    }


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    k = (len(ordered) - 1) * p
    lo, hi = floor(k), ceil(k)
    if lo == hi:
        return ordered[int(k)]
    return ordered[lo] * (hi - k) + ordered[hi] * (k - lo)


def compute_compensation(records: list[dict], total_relevant: int, currency: str) -> dict:
    disclosed = [r for r in records if not r.get("predicted") and r.get("low") is not None]
    predicted = [r for r in records if r.get("predicted")]
    midpoints = [((r["low"] + r["high"]) / 2.0) for r in disclosed]

    assumptions = [
        "Structured Adzuna salaries are treated as annual values; values below 500 are treated as hourly and annualised at 2,080 hours/year.",
        "Salaries parsed from descriptions are annualised (hourly x 2,080, monthly x 12, weekly x 52).",
        "Predicted salaries are excluded from the median and reported separately.",
    ]
    if not midpoints:
        assumptions.append("No disclosed salaries were found; compensation is reported as unavailable.")

    return {
        "currency": currency,
        "period": "year",
        "n_disclosed": len(midpoints),
        "median": round(percentile(midpoints, 0.5), 2) if midpoints else None,
        "p25": round(percentile(midpoints, 0.25), 2) if midpoints else None,
        "p75": round(percentile(midpoints, 0.75), 2) if midpoints else None,
        "disclosure_rate": round(len(midpoints) / total_relevant, 4) if total_relevant else 0.0,
        "predicted_share": round(len(predicted) / total_relevant, 4) if total_relevant else 0.0,
        "n_predicted": len(predicted),
        "assumptions": assumptions,
    }


def iqr_ratio(compensation: dict) -> float | None:
    median = compensation.get("median")
    p25 = compensation.get("p25")
    p75 = compensation.get("p75")
    if not median or p25 is None or p75 is None or median <= 0:
        return None
    return round((p75 - p25) / median, 4)
