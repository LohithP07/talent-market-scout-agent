from __future__ import annotations


def format_money(amount: float | None, currency: str) -> str:
    if amount is None:
        return "n/a"
    currency = (currency or "").upper()
    if currency == "INR":
        if amount >= 100_000:
            return f"₹{amount / 100_000:.1f} LPA"
        return f"₹{amount:,.0f}"
    if currency == "USD":
        if amount >= 1_000:
            return f"${amount / 1_000:.0f}k"
        return f"${amount:,.0f}"
    if currency == "GBP":
        if amount >= 1_000:
            return f"£{amount / 1_000:.0f}k"
        return f"£{amount:,.0f}"
    if currency == "EUR":
        if amount >= 1_000:
            return f"€{amount / 1_000:.0f}k"
        return f"€{amount:,.0f}"
    symbols = {"SGD": "S$", "AUD": "A$", "CAD": "C$", "BRL": "R$", "ZAR": "R", "NZD": "NZ$", "PLN": "zł"}
    prefix = symbols.get(currency, f"{currency} ")
    if amount >= 1_000:
        return f"{prefix}{amount / 1_000:.0f}k"
    return f"{prefix}{amount:,.0f}"


def format_band(low: float | None, high: float | None, currency: str) -> str:
    if low is None or high is None:
        return "n/a"
    return f"{format_money(low, currency)} – {format_money(high, currency)}"
