from __future__ import annotations

import os
from typing import Any, TypeVar

from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel

from app.config import get_settings

SchemaT = TypeVar("SchemaT", bound=BaseModel)

_KEY_ENV = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "google_genai": "GOOGLE_API_KEY",
    "nvidia": "NVIDIA_API_KEY",
}

# NVIDIA NIM is OpenAI-compatible; ChatOpenAI talks to it without another SDK.
_NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"


class LLMOutputError(RuntimeError):
    """Raised when the model cannot produce a valid structured response."""


def _provider() -> str:
    provider = get_settings().llm_provider.lower()
    if provider in {"google", "gemini"}:
        return "google_genai"
    if provider in {"nvidia", "nemotron"}:
        return "nvidia"
    return provider


def _export_provider_key() -> None:
    """LangChain provider classes read the key from the process environment.

    Pydantic Settings reads .env without mutating os.environ, so copy the key
    across before constructing the model.
    """
    settings = get_settings()
    env_name = _KEY_ENV.get(_provider())
    if env_name and settings.llm_key:
        os.environ[env_name] = settings.llm_key


def get_llm(model: str | None = None, temperature: float = 0.0):
    settings = get_settings()
    _export_provider_key()
    name = model or settings.llm_model
    provider = _provider()
    if provider == "nvidia":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=name,
            api_key=settings.llm_key,
            base_url=settings.llm_base_url or _NVIDIA_BASE_URL,
            temperature=temperature,
        )
    kwargs: dict = {}
    # Gemini 3.x flash-lite uses fixed sampling defaults and warns if a
    # temperature is supplied; omit it for Google so demo output stays clean.
    if provider != "google_genai":
        kwargs["temperature"] = temperature
    if settings.llm_base_url and provider == "openai":
        kwargs["base_url"] = settings.llm_base_url
    return init_chat_model(
        f"{provider}:{name}",
        **kwargs,
    )


def _structured_invoke(schema: type[SchemaT], messages: list[BaseMessage], model: str, temperature: float):
    llm = get_llm(model, temperature)
    # OpenAI's json_schema mode is the most reliable; other providers use their
    # native tool/JSON mode. Fall back gracefully if a provider rejects it.
    methods: list[str | None] = [None]
    if _provider() == "openai":
        methods = ["json_schema", None]
    last_error: Exception | None = None
    for method in methods:
        try:
            structured = (
                llm.with_structured_output(schema, method=method)
                if method
                else llm.with_structured_output(schema)
            )
            return structured.invoke(messages)
        except Exception as exc:  # provider/model capability differences
            last_error = exc
    raise last_error or LLMOutputError("structured output failed")


def structured_call(
    schema: type[SchemaT],
    system: str,
    user: str,
    *,
    model: str | None = None,
    temperature: float = 0.0,
    retries: int = 1,
) -> SchemaT:
    """Call the model with a Pydantic schema, retrying once with the validation error.

    Falls back to the configured fallback model. Raises ``LLMOutputError`` if all
    attempts fail; callers are expected to have a deterministic fallback.
    """
    settings = get_settings()
    if not settings.has_llm():
        raise LLMOutputError("No LLM API key configured (set OPENAI_API_KEY or equivalent)")

    models: list[str] = []
    for name in (model or settings.llm_model, settings.llm_fallback_model):
        if name and name not in models:
            models.append(name)

    last_error: Exception | None = None
    for model_name in models:
        prompt = user
        for attempt in range(retries + 1):
            messages: list[BaseMessage] = [
                SystemMessage(content=system),
                HumanMessage(content=prompt),
            ]
            try:
                result = _structured_invoke(schema, messages, model_name, temperature)
                if isinstance(result, schema):
                    return result
                return schema.model_validate(result)
            except Exception as exc:
                last_error = exc
                prompt = (
                    user
                    + "\n\nYour previous response did not validate against the schema. "
                    + f"Validation error: {exc}. Return only valid data for the schema."
                )
    raise LLMOutputError(f"structured output failed after retries: {last_error}")


def tool_call(
    messages: list[BaseMessage],
    tools: list[Any],
    *,
    model: str | None = None,
    temperature: float = 0.0,
) -> AIMessage:
    settings = get_settings()
    if not settings.has_llm():
        raise LLMOutputError("No LLM API key configured")
    llm = get_llm(model, temperature).bind_tools(tools)
    return llm.invoke(messages)
