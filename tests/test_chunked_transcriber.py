import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "core" / "chunked_transcriber.py"
spec = importlib.util.spec_from_file_location("test_chunked_transcriber_module", MODULE_PATH)
chunked_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chunked_module)

ChunkedTranscriber = chunked_module.ChunkedTranscriber


class _Response:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload or {
            "candidates": [
                {"content": {"parts": [{"text": "ok"}]}}
            ]
        }
        self.text = text

    def json(self):
        return self._payload


def test_chunked_transcriber_uses_auth_header_not_query_param(monkeypatch):
    captured = {}

    def fake_post(url, json=None, timeout=None, proxies=None, headers=None):
        captured["url"] = url
        captured["headers"] = headers
        return _Response()

    monkeypatch.setattr(chunked_module.requests, "post", fake_post)

    transcriber = ChunkedTranscriber(api_key="SECRET123", model="gemini-2.5-flash")
    chunk = b"\x00\x00" * 16000

    idx, text = transcriber._transcribe_chunk(0, chunk)

    assert idx == 0
    assert text == "ok"
    assert "?key=" not in captured["url"]
    assert captured["headers"]["x-goog-api-key"] == "SECRET123"
