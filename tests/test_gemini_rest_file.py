import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "services" / "gemini_rest.py"
spec = importlib.util.spec_from_file_location("test_gemini_rest_file_module", MODULE_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load services/gemini_rest.py")
gemini_rest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gemini_rest)


def test_transcribe_audio_file_reads_file_and_uses_inline_helper(tmp_path, monkeypatch):
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"abc123")
    captured = {}

    def fake_inline(**kwargs):
        captured.update(kwargs)
        return "OK"

    monkeypatch.setattr(gemini_rest, "transcribe_inline_audio", fake_inline)

    text = gemini_rest.transcribe_audio_file(
        api_key="SECRET",
        model="gemini-2.5-flash",
        prompt="Hello",
        audio_path=str(audio_path),
        mime_type="audio/wav",
        proxy_url="http://proxy:8080",
        timeout=44,
    )

    assert text == "OK"
    assert captured["audio_bytes"] == b"abc123"
    assert captured["api_key"] == "SECRET"
    assert captured["timeout"] == 44
