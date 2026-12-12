from __future__ import annotations

import pytest

from app.location import (
    country_currency,
    is_broad_location,
    resolve_country,
)


def test_resolve_india_city():
    assert resolve_country("Bangalore") == "in"
    assert resolve_country("Bengaluru, India") == "in"


def test_resolve_us_state_and_city():
    assert resolve_country("Texas") == "us"
    assert resolve_country("Austin, TX") == "us"
    assert resolve_country("New York") == "us"


def test_resolve_uk_and_singapore():
    assert resolve_country("Manchester") == "gb"
    assert resolve_country("London, UK") == "gb"
    assert resolve_country("Singapore") == "sg"


def test_unknown_and_remote_are_unresolved():
    assert resolve_country("Remote") is None
    assert resolve_country("Manila") is None
    assert resolve_country("") is None


def test_currency_and_broadness():
    assert country_currency("in") == "INR"
    assert country_currency("gb") == "GBP"
    assert is_broad_location("Texas") is True
    assert is_broad_location("India") is True
    assert is_broad_location("Austin") is False
