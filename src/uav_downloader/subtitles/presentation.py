"""Tk-free presentation helpers for translation settings.

Shared by the HTML desktop backend and any remaining non-GUI callers so the
provider labels, summaries and failure hints never depend on a GUI toolkit.
"""

from __future__ import annotations

from uav_downloader.i18n.locales import T
from uav_downloader.subtitles.settings import (
    ANTHROPIC,
    GEMINI,
    LOCAL,
    OPENAI,
    OPENAI_COMPATIBLE,
    get_translation_settings,
)


_PROVIDER_ORDER = (
    LOCAL,
    OPENAI,
    ANTHROPIC,
    GEMINI,
    OPENAI_COMPATIBLE,
)
_PROVIDER_LABEL_KEYS = {
    LOCAL: "translation_provider_local",
    OPENAI: "translation_provider_openai",
    ANTHROPIC: "translation_provider_anthropic",
    GEMINI: "translation_provider_gemini",
    OPENAI_COMPATIBLE: "translation_provider_compatible",
}

# OpenAI-compatible providers accept a complete Chat Completions endpoint.
# Models stay editable because availability differs by account and installation.
_COMPATIBLE_PRESETS = {
    "DeepSeek": (
        "https://api.deepseek.com/chat/completions",
        "deepseek-v4-flash",
    ),
    "OpenRouter": (
        "https://openrouter.ai/api/v1/chat/completions",
        "openai/gpt-4.1-mini",
    ),
    "Groq": (
        "https://api.groq.com/openai/v1/chat/completions",
        "llama-3.3-70b-versatile",
    ),
    "Ollama": (
        "http://127.0.0.1:11434/v1/chat/completions",
        "your-installed-model",
    ),
    "LiteLLM": (
        "http://127.0.0.1:4000/v1/chat/completions",
        "your-model",
    ),
}


def provider_display_name(provider: str) -> str:
    """Return a localized, stable display name for a provider id."""
    return T(_PROVIDER_LABEL_KEYS.get(provider, "translation_provider_local"))


def translation_provider_summary(*, short: bool = False) -> str:
    """Describe the selected provider without exposing credentials or URLs."""
    settings = get_translation_settings()
    name = provider_display_name(settings.provider)
    if settings.provider == LOCAL:
        return (
            T("translation_provider_summary_local_short")
            if short
            else T("translation_provider_summary_local")
        )
    if short:
        return name
    if settings.api_key_source == "environment":
        state = T("translation_key_state_environment_short")
    elif settings.api_key_source == "protected":
        state = T("translation_key_state_saved_short")
    elif settings.provider == OPENAI_COMPATIBLE:
        state = T("translation_key_state_optional_short")
    else:
        state = T("translation_key_state_missing_short")
    return T("translation_provider_summary_cloud", provider=name, state=state)


def translation_failure_message(error: object) -> str:
    """Add a localized Local fallback hint without exposing profile details."""
    message = str(error or "").strip()
    try:
        uses_api = get_translation_settings().uses_api
    except Exception:
        uses_api = False
    if not uses_api:
        return message
    hint = T("translation_api_failure_local_hint")
    return f"{message} {hint}".strip()
