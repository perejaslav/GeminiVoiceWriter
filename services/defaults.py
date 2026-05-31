"""Shared defaults for GeminiVoiceWriter providers and models."""

DEFAULT_PROVIDER = "gemini"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_OPENROUTER_MODEL = "openai/whisper-large-v3"
DEFAULT_OPENAI_MODEL = "whisper-1"

DEFAULT_PROVIDER_MODELS = {
    "gemini": DEFAULT_GEMINI_MODEL,
    "openrouter": DEFAULT_OPENROUTER_MODEL,
    "openai": DEFAULT_OPENAI_MODEL,
}


def resolve_selected_model(model: str | None) -> str:
    return model or DEFAULT_GEMINI_MODEL


GEMINI_MODEL_OPTIONS = [
    ("Gemini 2.5 Flash (Рекомендуется)", "gemini-2.5-flash"),
    ("Gemini 3 Flash Preview", "gemini-3-flash-preview"),
    ("Gemini 3.1 Flash-Lite Preview", "gemini-3.1-flash-lite-preview"),
    ("Gemini 3.1 Pro Preview", "gemini-3.1-pro-preview"),
    ("Gemini 2.0 Flash (Быстрый)", "gemini-2.0-flash"),
    ("Gemini 2.0 Flash-Lite (Экономный)", "gemini-2.0-flash-lite"),
    ("Gemini 2.5 Pro (Профессиональный)", "gemini-2.5-pro"),
]
