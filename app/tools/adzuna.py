from __future__ import annotations

import hashlib
import html
import json
import os
import random
import re
import time
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import requests
from langchain_core.tools import tool

from app.config import get_settings
from app.location import (
    SUPPORTED_COUNTRIES,
    country_currency,
    is_country_level_location,
    is_supported,
)

BASE_URL = "https://api.adzuna.com/v1/api/jobs"


class AdzunaError(RuntimeError):
    pass


class AdzunaConfigError(AdzunaError):
    pass


def _redact(text: str, app_key: str | None) -> str:
    if app_key:
        text = text.replace(app_key, "***")
    return text


def _clean_description(text: str | None, limit: int = 1200) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def _as_bool(value) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    try:
        return bool(int(value))
    except (TypeError, ValueError):
        return str(value).strip().lower() in {"true", "yes", "1"}


def _as_float(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _stable_id(raw: dict) -> str:
    import hashlib

    blob = "|".join(
        str(raw.get(key) or "")
        for key in ("title", "company", "location", "redirect_url")
    )
    return "adhoc-" + hashlib.sha1(blob.encode("utf-8", errors="ignore")).hexdigest()[:16]


def normalize_posting(raw: dict, country: str, query: str) -> dict:
    company = (raw.get("company") or {}).get("display_name") or "Unknown"
    location = (raw.get("location") or {}).get("display_name") or ""
    return {
        "id": str(raw.get("id") or _stable_id(raw)),
        "title": (raw.get("title") or "").strip(),
        "company": company.strip(),
        "location": location.strip(),
        "created": raw.get("created"),
        "salary_min": _as_float(raw.get("salary_min")),
        "salary_max": _as_float(raw.get("salary_max")),
        "salary_is_predicted": _as_bool(raw.get("salary_is_predicted")),
        "currency": country_currency(country),
        "description": _clean_description(raw.get("description")),
        "url": raw.get("redirect_url") or "",
        "source_query": query,
        "skills": [],
        "seniority": None,
        "remote": None,
        "relevant": True,
        "relevance_reason": "",
    }


class AdzunaClient:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.has_adzuna():
            raise AdzunaConfigError(
                "Adzuna credentials missing. Set ADZUNA_APP_ID and ADZUNA_APP_KEY in .env"
            )
        self.app_id = settings.adzuna_app_id
        self.app_key = settings.adzuna_app_key
        self.timeout = settings.request_timeout_seconds
        self.max_retries = settings.adzuna_max_retries
        self.cache_ttl = settings.cache_ttl_hours * 3600
        self.cache_dir = Path(settings.adzuna_cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json", "User-Agent": "talent-market-scout/1.0"})

    def _cache_path(self, params: dict) -> Path:
        key = json.dumps(params, sort_keys=True, default=str)
        return self.cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()[:24]}.json"

    def _read_cache(self, path: Path) -> dict | None:
        try:
            if not path.exists():
                return None
            payload = json.loads(path.read_text(encoding="utf-8"))
            if time.time() - payload.get("cached_at", 0) > self.cache_ttl:
                return None
            return payload.get("data")
        except Exception:
            return None

    def _write_cache(self, path: Path, data: dict) -> None:
        try:
            path.write_text(
                json.dumps({"cached_at": time.time(), "data": data}, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    def search(
        self,
        query: str,
        country: str,
        location: str,
        page: int = 1,
        results_per_page: int = 50,
        max_days_old: int = 30,
        title_only: bool = True,
        distance_km: int | None = None,
    ) -> dict:
        country = (country or "").lower()
        if not is_supported(country):
            raise AdzunaError(
                f"Unsupported country '{country}'. Adzuna covers: {', '.join(SUPPORTED_COUNTRIES)}"
            )
        page = max(1, int(page))
        results_per_page = max(1, min(50, int(results_per_page)))
        max_days_old = max(1, min(365, int(max_days_old)))

        if is_country_level_location(location, country):
            location = ""
        params = {
            "what": query,
            "results_per_page": results_per_page,
            "max_days_old": max_days_old,
            "sort_by": "date",
            "content-type": "application/json",
        }
        if location:
            params["where"] = location
        if title_only:
            params["title_only"] = 1
        if distance_km:
            params["distance"] = int(distance_km)

        cache_path = self._cache_path(params | {"country": country, "page": page})
        cached = self._read_cache(cache_path)
        if cached is not None:
            return {"count": cached.get("count", 0), "results": cached.get("results", []), "cached": True}

        url = f"{BASE_URL}/{country}/search/{page}"
        request_params = {"app_id": self.app_id, "app_key": self.app_key, **params}
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.session.get(url, params=request_params, timeout=self.timeout)
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    wait = float(retry_after) if retry_after and retry_after.isdigit() else (2 ** attempt) + random.random()
                    time.sleep(min(wait, 20))
                    last_error = AdzunaError("rate limited (429)")
                    continue
                if response.status_code >= 400:
                    body = _redact(response.text[:400], self.app_key)
                    raise AdzunaError(f"Adzuna HTTP {response.status_code}: {body}")
                data = response.json()
                self._write_cache(cache_path, data)
                return {"count": data.get("count", 0), "results": data.get("results", []), "cached": False}
            except AdzunaError:
                raise
            except Exception as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep((2 ** attempt) * 0.6 + random.random() * 0.3)
        raise AdzunaError(_redact(f"Adzuna request failed: {last_error}", self.app_key))


@lru_cache(maxsize=1)
def get_client() -> AdzunaClient:
    return AdzunaClient()


@tool
def search_jobs(
    query: str,
    country: str,
    location: str,
    page: int = 1,
    results_per_page: int = 50,
    max_days_old: int = 30,
    title_only: bool = True,
    distance_km: int | None = None,
) -> dict:
    """Search live job postings on Adzuna.

    Use one call per title variant. Returns the total match count and up to
    `results_per_page` postings with title, company, location, salary fields,
    creation date, description snippet and URL. `country` must be an ISO-2 code
    supported by Adzuna (us, gb, in, ca, au, sg, de, fr, nl, it, pl, br, nz, za, at).
    """
    args_note = {
        "query": query,
        "country": country,
        "location": location,
        "page": page,
        "results_per_page": results_per_page,
        "max_days_old": max_days_old,
        "title_only": title_only,
        "distance_km": distance_km,
    }
    try:
        client = get_client()
        data = client.search(
            query=query,
            country=country,
            location=location,
            page=page,
            results_per_page=results_per_page,
            max_days_old=max_days_old,
            title_only=title_only,
            distance_km=distance_km,
        )
        effective_title_only = title_only
        title_only_fallback = False
        # Adzuna's title_only filter can return zero even when the market is
        # large (observed in India). A zero-result title-only query is almost
        # always a false negative, so retry once without the filter.
        if title_only and not data.get("results"):
            widened = client.search(
                query=query,
                country=country,
                location=location,
                page=page,
                results_per_page=results_per_page,
                max_days_old=max_days_old,
                title_only=False,
                distance_km=distance_km,
            )
            if widened.get("results"):
                data = widened
                effective_title_only = False
                title_only_fallback = True
        postings = [normalize_posting(raw, country, query) for raw in data["results"]]
        return {
            **args_note,
            "title_only": effective_title_only,
            "title_only_requested": title_only,
            "title_only_fallback": title_only_fallback,
            "count": data.get("count", 0),
            "returned": len(postings),
            "postings": postings,
            "cached": data.get("cached", False),
            "error": None,
            "error_type": None,
        }
    except AdzunaConfigError as exc:
        return {**args_note, "count": 0, "returned": 0, "postings": [], "cached": False,
                "error": str(exc), "error_type": "config"}
    except AdzunaError as exc:
        return {**args_note, "count": 0, "returned": 0, "postings": [], "cached": False,
                "error": str(exc), "error_type": "api"}
    except Exception as exc:
        return {**args_note, "count": 0, "returned": 0, "postings": [], "cached": False,
                "error": f"unexpected error: {exc}", "error_type": "unexpected"}
