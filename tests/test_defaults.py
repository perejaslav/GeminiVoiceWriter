import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services import defaults
from services.factory import DEFAULT_PROVIDER_MODELS
from services.gemini_provider import GeminiProvider
from utils.config_manager import ConfigManager


def test_default_gemini_model_is_consistent_between_config_and_factory():
    assert defaults.DEFAULT_GEMINI_MODEL == ConfigManager.DEFAULT_SETTINGS["model"]
    assert defaults.DEFAULT_PROVIDER_MODELS["gemini"] == defaults.DEFAULT_GEMINI_MODEL
    assert DEFAULT_PROVIDER_MODELS["gemini"] == defaults.DEFAULT_GEMINI_MODEL


def test_default_model_present_in_available_models():
    ids = {item["id"] for item in GeminiProvider.get_models(GeminiProvider.__new__(GeminiProvider))}
    assert defaults.DEFAULT_GEMINI_MODEL in ids
