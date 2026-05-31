import importlib.util
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

BASE_PATH = Path(__file__).resolve().parents[1] / "services" / "base.py"
spec = importlib.util.spec_from_file_location("test_services_base", BASE_PATH)
base_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base_module)

TranscriptionError = base_module.TranscriptionError
TranscriptionProvider = base_module.TranscriptionProvider


class DummyProvider(TranscriptionProvider):
    def transcribe(self, audio_path):
        raise NotImplementedError

    def validate_api_key(self):
        return True

    def get_models(self):
        return []


class _Part:
    def __init__(self, text=None):
        self.text = text


class _Content:
    def __init__(self, parts=None):
        self.parts = parts or []


class _Candidate:
    def __init__(self, parts=None):
        self.content = _Content(parts)


class _Response:
    def __init__(self, text=None, candidates=None):
        self._text = text
        self.candidates = candidates

    @property
    def text(self):
        if self._text is None:
            raise ValueError("response.text unavailable")
        return self._text


@pytest.fixture
def provider():
    return DummyProvider("test-key", "test-model")


def test_get_audio_duration_supports_flac(tmp_path, provider):
    audio_path = tmp_path / "sample.flac"
    audio = np.zeros(16000, dtype=np.float32)
    sf.write(audio_path, audio, 16000, format="FLAC")

    duration = provider._get_audio_duration(str(audio_path))

    assert duration == pytest.approx(1.0, rel=0.05)


def test_extract_gemini_text_uses_response_text_when_available(provider):
    response = _Response(text="  Привет, мир!  ", candidates=[_Candidate([_Part("ignored")])])

    text = provider._extract_gemini_text(response)

    assert text == "Привет, мир!"


def test_extract_gemini_text_falls_back_to_candidates(provider):
    response = _Response(text=None, candidates=[_Candidate([_Part("  Fallback text  ")])])

    text = provider._extract_gemini_text(response)

    assert text == "Fallback text"


def test_extract_gemini_text_raises_on_missing_text(provider):
    response = _Response(text=None, candidates=[])

    with pytest.raises(TranscriptionError):
        provider._extract_gemini_text(response)
