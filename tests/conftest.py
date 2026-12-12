from __future__ import annotations

import os

os.environ.setdefault("ADZUNA_APP_ID", "test-app-id")
os.environ.setdefault("ADZUNA_APP_KEY", "test-app-key")
os.environ.setdefault("OPENAI_API_KEY", "")

from app.config import get_settings  # noqa: E402

get_settings.cache_clear()
