from __future__ import annotations

import re

SUPPORTED_COUNTRIES = [
    "at", "au", "br", "ca", "de", "fr", "gb", "in",
    "it", "nl", "nz", "pl", "sg", "us", "za",
]

COUNTRY_CURRENCY = {
    "at": "EUR", "au": "AUD", "br": "BRL", "ca": "CAD", "de": "EUR",
    "fr": "EUR", "gb": "GBP", "in": "INR", "it": "EUR", "nl": "EUR",
    "nz": "NZD", "pl": "PLN", "sg": "SGD", "us": "USD", "za": "ZAR",
}

COUNTRY_NAME = {
    "at": "Austria", "au": "Australia", "br": "Brazil", "ca": "Canada",
    "de": "Germany", "fr": "France", "gb": "United Kingdom", "in": "India",
    "it": "Italy", "nl": "Netherlands", "nz": "New Zealand", "pl": "Poland",
    "sg": "Singapore", "us": "United States", "za": "South Africa",
}

_COUNTRY_ALIASES = {
    "united states": "us", "united states of america": "us", "usa": "us",
    "us": "us", "america": "us", "u.s.": "us", "u.s.a.": "us",
    "india": "in", "ind": "in", "in": "in",
    "united kingdom": "gb", "uk": "gb", "great britain": "gb",
    "england": "gb", "scotland": "gb", "wales": "gb", "northern ireland": "gb",
    "canada": "ca", "ca": "ca",
    "australia": "au", "au": "au",
    "singapore": "sg", "sg": "sg",
    "germany": "de", "de": "de",
    "france": "fr", "fr": "fr",
    "netherlands": "nl", "nl": "nl",
    "italy": "it", "it": "it",
    "poland": "pl", "pl": "pl",
    "brazil": "br", "br": "br",
    "new zealand": "nz", "nz": "nz",
    "south africa": "za", "za": "za",
    "austria": "at", "at": "at",
}

_US_STATES = {
    "alabama": "al", "alaska": "ak", "arizona": "az", "arkansas": "ar",
    "california": "ca", "colorado": "co", "connecticut": "ct",
    "delaware": "de", "florida": "fl", "georgia": "ga", "hawaii": "hi",
    "idaho": "id", "illinois": "il", "indiana": "in", "iowa": "ia",
    "kansas": "ks", "kentucky": "ky", "louisiana": "la", "maine": "me",
    "maryland": "md", "massachusetts": "ma", "michigan": "mi",
    "minnesota": "mn", "mississippi": "ms", "missouri": "mo",
    "montana": "mt", "nebraska": "ne", "nevada": "nv", "new hampshire": "nh",
    "new jersey": "nj", "new mexico": "nm", "new york": "ny",
    "north carolina": "nc", "north dakota": "nd", "ohio": "oh",
    "oklahoma": "ok", "oregon": "or", "pennsylvania": "pa",
    "rhode island": "ri", "south carolina": "sc", "south dakota": "sd",
    "tennessee": "tn", "texas": "tx", "utah": "ut", "vermont": "vt",
    "virginia": "va", "washington": "wa", "west virginia": "wv",
    "wisconsin": "wi", "wyoming": "wy", "district of columbia": "dc",
}

_US_ABBR = set(_US_STATES.values())

_CITIES: dict[str, str] = {
    # India
    "bangalore": "in", "bengaluru": "in", "mumbai": "in", "delhi": "in",
    "new delhi": "in", "hyderabad": "in", "pune": "in", "chennai": "in",
    "kolkata": "in", "gurgaon": "in", "gurugram": "in", "noida": "in",
    "ahmedabad": "in", "jaipur": "in", "kochi": "in", "coimbatore": "in",
    # UK
    "london": "gb", "manchester": "gb", "birmingham": "gb", "leeds": "gb",
    "glasgow": "gb", "edinburgh": "gb", "bristol": "gb", "liverpool": "gb",
    "sheffield": "gb", "nottingham": "gb", "cardiff": "gb", "belfast": "gb",
    # US
    "new york": "us", "new york city": "us", "nyc": "us",
    "san francisco": "us", "bay area": "us", "austin": "us", "seattle": "us",
    "boston": "us", "chicago": "us", "dallas": "us", "houston": "us",
    "los angeles": "us", "miami": "us", "atlanta": "us", "denver": "us",
    "phoenix": "us", "san diego": "us", "san jose": "us", "washington dc": "us",
    "philadelphia": "us", "portland": "us", "minneapolis": "us",
    # Canada
    "toronto": "ca", "vancouver": "ca", "montreal": "ca", "calgary": "ca",
    "ottawa": "ca",
    # Australia
    "sydney": "au", "melbourne": "au", "brisbane": "au", "perth": "au",
    "adelaide": "au", "canberra": "au",
    # Germany
    "berlin": "de", "munich": "de", "münchen": "de", "frankfurt": "de",
    "hamburg": "de", "cologne": "de", "köln": "de", "stuttgart": "de",
    # France
    "paris": "fr", "lyon": "fr", "marseille": "fr", "toulouse": "fr",
    # Netherlands
    "amsterdam": "nl", "rotterdam": "nl", "utrecht": "nl", "the hague": "nl",
    # Italy / Poland / Brazil / NZ / SG / ZA
    "milan": "it", "rome": "it", "turin": "it",
    "warsaw": "pl", "krakow": "pl", "wroclaw": "pl",
    "sao paulo": "br", "são paulo": "br", "rio de janeiro": "br",
    "auckland": "nz", "wellington": "nz",
    "singapore": "sg",
    "johannesburg": "za", "cape town": "za", "durban": "za",
}

_BROAD = set(_COUNTRY_ALIASES) | set(_US_STATES) | set(_US_ABBR)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip()).lower()


def resolve_country(location: str, hint: str | None = None) -> str | None:
    """Best-effort mapping from a free-text location to an Adzuna country code."""
    text = _clean(location)
    if not text:
        if hint and hint.lower() in SUPPORTED_COUNTRIES:
            return hint.lower()
        return None

    if text in _COUNTRY_ALIASES:
        return _COUNTRY_ALIASES[text]

    # "Austin, TX" / "Austin, Texas"
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if len(parts) >= 2:
        tail = parts[-1]
        if tail in _US_STATES or tail in _US_ABBR:
            return "us"
        if tail in _COUNTRY_ALIASES:
            return _COUNTRY_ALIASES[tail]

    # full token match on a country name
    words = set(re.findall(r"[a-z.]+", text))
    for alias, code in _COUNTRY_ALIASES.items():
        if " " in alias and alias in text:
            return code
        if alias in words:
            return code

    # US state
    for state, abbr in _US_STATES.items():
        if state in text:
            return "us"
    for token in re.findall(r"\b[a-z]{2}\b", text):
        if token in _US_ABBR:
            return "us"

    # city (longest match first to prefer "new york" over "york")
    for city in sorted(_CITIES, key=len, reverse=True):
        if city in text:
            return _CITIES[city]

    if hint and hint.lower() in SUPPORTED_COUNTRIES:
        return hint.lower()
    return None


def country_currency(country: str) -> str:
    return COUNTRY_CURRENCY.get((country or "").lower(), "")


def country_name(country: str) -> str:
    return COUNTRY_NAME.get((country or "").lower(), (country or "").upper())


def is_supported(country: str) -> bool:
    return (country or "").lower() in SUPPORTED_COUNTRIES


def is_broad_location(location: str) -> bool:
    text = _clean(location)
    if not text:
        return False
    if text in _COUNTRY_ALIASES or text in _US_STATES:
        return True
    if text in _CITIES:
        return False
    # a comma-separated city is specific; a bare state name is broad
    return text in _BROAD


# Whole-country names that Adzuna's `where` filter does not resolve. The
# country endpoint already scopes the search, so these must omit `where`.
# Sub-national names (England, Scotland, Texas) are intentionally excluded.
_COUNTRY_WIDE_LOCATIONS = {
    "united kingdom": "gb", "uk": "gb", "great britain": "gb",
    "united states": "us", "united states of america": "us", "usa": "us",
    "u.s.": "us", "u.s.a.": "us", "america": "us",
}


def is_country_level_location(location: str, country: str) -> bool:
    """True when the location names the whole country, not a place inside it."""
    text = _clean(location)
    code = (country or "").strip().lower()
    if not text or not code:
        return False
    if text == COUNTRY_NAME.get(code, "").lower():
        return True
    return _COUNTRY_WIDE_LOCATIONS.get(text) == code


def location_terms(location: str) -> list[str]:
    text = _clean(location)
    text = re.sub(
        r"\b(metro|metro area|statewide|state|city|greater|area|region|remote)\b",
        " ",
        text,
    )
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    terms = [t for t in text.split() if len(t) > 1]
    if any(t in {"bangalore", "bengaluru"} for t in terms):
        terms = list(dict.fromkeys(terms + ["bangalore", "bengaluru"]))
    return list(dict.fromkeys(terms))
