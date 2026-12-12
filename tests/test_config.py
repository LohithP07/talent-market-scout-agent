from __future__ import annotations

import app.llm as llm_module
from app.config import Settings, get_settings


def test_llm_key_maps_each_provider():
    assert Settings(_env_file=None, llm_provider="openai", openai_api_key="o").llm_key == "o"
    assert Settings(_env_file=None, llm_provider="anthropic", anthropic_api_key="a").llm_key == "a"
    assert Settings(_env_file=None, llm_provider="google", google_api_key="g").llm_key == "g"
    assert Settings(_env_file=None, llm_provider="nvidia", nvidia_api_key="n").llm_key == "n"
    assert Settings(_env_file=None, llm_provider="nemotron", nvidia_api_key="n").llm_key == "n"


def test_nvidia_has_llm_with_key():
    assert Settings(_env_file=None, llm_provider="nvidia", nvidia_api_key="nvapi-test").has_llm()
    assert not Settings(_env_file=None, llm_provider="nvidia", nvidia_api_key=None).has_llm()


def test_provider_aliases(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "nemotron")
    get_settings.cache_clear()
    try:
        assert llm_module._provider() == "nvidia"
    finally:
        get_settings.cache_clear()


def test_get_llm_nvidia_targets_nim(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "nvidia")
    monkeypatch.setenv("LLM_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b")
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-test")
    get_settings.cache_clear()
    try:
        llm = llm_module.get_llm()
        assert llm.model_name == "nvidia/nemotron-3.5-lightning-30b-a3b"
        assert str(llm.openai_api_base) == "https://integrate.api.nvidia.com/v1"
        assert llm.temperature == 0.0
    finally:
        get_settings.cache_clear()
