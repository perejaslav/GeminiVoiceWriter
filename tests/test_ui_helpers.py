import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "services" / "defaults.py"
spec = importlib.util.spec_from_file_location("test_defaults_helpers_module", MODULE_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load services/defaults.py")
defaults = importlib.util.module_from_spec(spec)
spec.loader.exec_module(defaults)


def test_resolve_selected_model_falls_back_to_default():
    assert defaults.resolve_selected_model(None) == defaults.DEFAULT_GEMINI_MODEL
    assert defaults.resolve_selected_model("") == defaults.DEFAULT_GEMINI_MODEL
    assert defaults.resolve_selected_model("gemini-3-flash-preview") == "gemini-3-flash-preview"
