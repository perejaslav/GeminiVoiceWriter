import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[1] / "services" / "gemini_rest.py"
spec = importlib.util.spec_from_file_location("test_gemini_rest_module", MODULE_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("Unable to load services/gemini_rest.py")
gemini_rest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gemini_rest)


class _Response:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload or {
            "candidates": [{"content": {"parts": [{"text": "Привет"}]}}]
        }
        self.text = text

    def json(self):
        return self._payload


def test_build_request_uses_auth_header_and_no_query_key():
    request = gemini_rest.build_generate_content_request(
        api_key="SECRET",
        model="gemini-2.5-flash",
        prompt="hello",
        mime_type="audio/wav",
        audio_base64="AAA=",
        proxy_url="http://proxy:8080",
        timeout=99,
    )

    assert request["url"].endswith(":generateContent")
    assert "?key=" not in request["url"]
    assert request["headers"]["x-goog-api-key"] == "SECRET"
    assert request["headers"]["Content-Type"] == "application/json"
    assert request["proxies"] == {"http": "http://proxy:8080", "https": "http://proxy:8080"}
    assert request["timeout"] == 99


def test_extract_text_raises_on_empty_candidates():
    with pytest.raises(gemini_rest.GeminiRestError):
        gemini_rest.extract_text_from_response_payload({"candidates": []})


def test_transcribe_inline_audio_posts_expected_request(monkeypatch):
    captured = {}

    def fake_post(url, json=None, timeout=None, proxies=None, headers=None):
        captured.update({
            "url": url,
            "json": json,
            "timeout": timeout,
            "proxies": proxies,
            "headers": headers,
        })
        return _Response()

    monkeypatch.setattr(gemini_rest.requests, "post", fake_post)

    text = gemini_rest.transcribe_inline_audio(
        api_key="SECRET",
        model="gemini-2.5-flash",
        prompt="Say hi",
        audio_bytes=b"abc",
        mime_type="audio/flac",
        proxy_url=None,
        timeout=12,
    )

    assert text == "Привет"
    assert captured["url"].endswith(":generateContent")
    assert captured["headers"]["x-goog-api-key"] == "SECRET"
    assert captured["json"]["contents"][0]["parts"][1]["inline_data"]["mime_type"] == "audio/flac"
