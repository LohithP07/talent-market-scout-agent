"""Small text normalisers shared by the planner and the brief writer."""
from __future__ import annotations

import re

_ACRONYMS = {
    "bi": "BI", "sql": "SQL", "qa": "QA", "hr": "HR", "ux": "UX", "ui": "UI",
    "ai": "AI", "ml": "ML", "aws": "AWS", "gcp": "GCP", "api": "API",
    "etl": "ETL", "sre": "SRE", "rn": "RN", "crm": "CRM", "erp": "ERP",
}

_CURRENCY_SYMBOLS = {"GBP": "£", "USD": "$", "EUR": "€", "INR": "₹"}


def title_case_role(value: str) -> str:
    """Title-case a role while keeping acronyms such as BI and SQL."""
    words: list[str] = []
    for raw in (value or "").split():
        core = raw.strip("(),")
        key = core.lower().lstrip(".")
        if key in _ACRONYMS:
            words.append(raw.replace(core, _ACRONYMS[key]))
        elif key == "net" and raw.startswith("."):
            words.append(".NET")
        elif "/" in key and all(part in _ACRONYMS for part in key.split("/")):
            words.append(raw.replace(core, "/".join(_ACRONYMS[part] for part in key.split("/"))))
        elif raw.isupper() and len(raw) <= 5:
            words.append(raw)
        else:
            words.append(raw[:1].upper() + raw[1:].lower() if raw else raw)
    return " ".join(words).strip()


def compact_money(text: str, currency: str) -> str:
    """Turn '£50000.0' / '£40750.0 to £85000.0' into '£50k' / '£41k to £85k'."""
    symbol = _CURRENCY_SYMBOLS.get((currency or "").upper())
    if not symbol or not text:
        return text

    pattern = re.compile(re.escape(symbol) + r"\s?(\d[\d,]*(?:\.\d+)?)")

    def replace(match: re.Match) -> str:
        amount = float(match.group(1).replace(",", ""))
        if amount < 1_000:
            return match.group(0)
        thousands = amount / 1_000
        rendered = (
            f"{thousands:.0f}"
            if thousands >= 10 or abs(thousands - round(thousands)) < 0.05
            else f"{thousands:.1f}"
        )
        return f"{symbol}{rendered}k"

    return pattern.sub(replace, text)
