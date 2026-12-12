from __future__ import annotations

from pathlib import Path

import pytest

import app.tools.adzuna as adzuna_module
from app.tools.adzuna import AdzunaClient, AdzunaError, normalize_posting


class FakeResponse:
    def __init__(self, status: int = 200, payload: dict | None = None, headers: dict | None = None, text: str = "error body"):
        self.status_code = status
        self._payload = payload or {}
        self.headers = headers or {}
        self.text = text

    def json(self):
        return self._payload


def _raw_posting(pid: str = "1") -> dict:
    return {
        "id": pid,
        "title": "Data Analyst",
        "company": {"display_name": "Acme Pvt. Ltd."},
        "location": {"display_name": "Bangalore, Karnataka"},
        "created": "2026-12-10T00:00:00Z",
        "salary_min": "900000",
        "salary_max": "1400000",
        "salary_is_predicted": "0",
        "description": "<p>SQL &amp; Python</p>",
        "redirect_url": "https://example.test/1",
    }


def test_normalize_posting_strips_html_and_converts_salary():
    posting = normalize_posting(_raw_posting(), "in", "Data Analyst")
    assert posting["company"] == "Acme Pvt. Ltd."
    assert posting["salary_min"] == 900000.0
    assert posting["salary_is_predicted"] is False
    assert posting["description"] == "SQL & Python"
    assert posting["currency"] == "INR"


def test_normalize_posting_stable_fallback_id():
    raw = {"title": "Data Analyst", "company": {"display_name": "Acme"}, "location": {"display_name": "Bangalore"}}
    first = normalize_posting(raw, "in", "q")["id"]
    second = normalize_posting(raw, "in", "q")["id"]
    assert first == second
    assert first.startswith("adhoc-")


def test_search_uses_cache_on_second_call(monkeypatch, tmp_path: Path):
    client = AdzunaClient()
    client.cache_dir = tmp_path
    calls = {"n": 0}

    def fake_get(*args, **kwargs):
        calls["n"] += 1
        return FakeResponse(200, {"count": 1, "results": [_raw_posting()]})

    monkeypatch.setattr(client.session, "get", fake_get)
    first = client.search("Data Analyst", "in", "Bangalore")
    second = client.search("Data Analyst", "in", "Bangalore")
    assert first["cached"] is False
    assert second["cached"] is True
    assert calls["n"] == 1


def test_search_omits_where_for_a_country_level_location(monkeypatch, tmp_path: Path):
    # Adzuna returns 0 for where="United Kingdom" but the country endpoint
    # already scopes the search, so a whole-country location must omit `where`.
    client = AdzunaClient()
    client.cache_dir = tmp_path
    seen: list[dict] = []

    def fake_get(*args, **kwargs):
        seen.append(dict(kwargs.get("params") or {}))
        return FakeResponse(200, {"count": 1, "results": [_raw_posting()]})

    monkeypatch.setattr(client.session, "get", fake_get)
    client.search("DevOps Engineer", "gb", "United Kingdom")
    client.search("DevOps Engineer", "gb", "London")

    assert "where" not in seen[0]
    assert seen[1]["where"] == "London"


def test_search_retries_429_then_succeeds(monkeypatch, tmp_path: Path):
    client = AdzunaClient()
    client.cache_dir = tmp_path
    monkeypatch.setattr(adzuna_module.time, "sleep", lambda *_: None)
    responses = [
        FakeResponse(429, {}, {"Retry-After": "0"}),
        FakeResponse(200, {"count": 1, "results": [_raw_posting()]}),
    ]

    monkeypatch.setattr(client.session, "get", lambda *a, **k: responses.pop(0))
    result = client.search("Data Analyst", "in", "Bangalore")
    assert result["count"] == 1
    assert result["results"]


def test_search_error_redacts_app_key(monkeypatch, tmp_path: Path):
    client = AdzunaClient()
    client.cache_dir = tmp_path
    client.app_key = "super-secret-key"
    monkeypatch.setattr(
        client.session,
        "get",
        lambda *a, **k: FakeResponse(401, {}, text="upstream said super-secret-key is invalid"),
    )

    with pytest.raises(AdzunaError) as excinfo:
        client.search("Data Analyst", "in", "Bangalore")
    assert "super-secret-key" not in str(excinfo.value)


def test_search_rejects_unsupported_country(tmp_path: Path):
    client = AdzunaClient()
    client.cache_dir = tmp_path
    with pytest.raises(AdzunaError):
        client.search("Data Analyst", "ph", "Manila")
