"""Streaming transcriber - uploads audio chunks during recording."""
import os
import tempfile
import threading
import wave

from google import genai

from services.defaults import DEFAULT_GEMINI_MODEL
from utils.logger import get_logger

log = get_logger()


TRANSCRIPTION_PROMPT = (
    "Please transcribe the following audio file exactly as spoken. "
    "Apply proper punctuation and capitalization. "
    "Return ONLY the transcribed text, no additional commentary."
)


def _extract_gemini_text(response) -> str:
    try:
        text = response.text
        if text and text.strip():
            return text.strip()
    except Exception:
        log.debug("response.text not available, falling back to candidates")

    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            text = getattr(part, "text", None)
            if text and text.strip():
                return text.strip()
    return ""


class StreamingTranscriber:
    """Transcriber that uploads audio in chunks during recording for faster results."""

    def __init__(self, api_key: str, model: str = DEFAULT_GEMINI_MODEL):
        self.api_key = api_key
        self.model = model
        self._client = genai.Client(api_key=api_key)

        self._is_streaming = False
        self._audio_buffer = []
        self._uploaded_file = None
        self._upload_lock = threading.Lock()

        self.sample_rate = 16000
        self.channels = 1
        self.sample_width = 2

        self._temp_dir = tempfile.gettempdir()
        self._stream_file = os.path.join(self._temp_dir, "gvw_stream.wav")

    def start_streaming(self):
        self._is_streaming = True
        self._audio_buffer = []
        self._uploaded_file = None

    def add_audio_chunk(self, chunk: bytes):
        if self._is_streaming:
            with self._upload_lock:
                self._audio_buffer.append(chunk)

    def _save_buffer_to_wav(self, frames: list) -> str:
        with wave.open(self._stream_file, 'wb') as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.sample_width)
            wf.setframerate(self.sample_rate)
            wf.writeframes(b''.join(frames))
        return self._stream_file

    def finish_and_transcribe(self) -> tuple[str, float]:
        self._is_streaming = False

        with self._upload_lock:
            final_frames = list(self._audio_buffer)
            self._audio_buffer = []

        if not final_frames:
            return "", 0.0

        total_bytes = sum(len(f) for f in final_frames)
        duration = total_bytes / (self.sample_rate * self.channels * self.sample_width)
        audio_path = self._save_buffer_to_wav(final_frames)

        uploaded_file = None
        try:
            uploaded_file = self._client.files.upload(file=audio_path)
            response = self._client.models.generate_content(
                model=self.model,
                contents=[TRANSCRIPTION_PROMPT, uploaded_file],
            )
            text = _extract_gemini_text(response)
            return text, duration
        except Exception as e:
            print(f"StreamingTranscriber error: {e}")
            raise
        finally:
            if uploaded_file and getattr(uploaded_file, "name", None):
                try:
                    self._client.files.delete(name=uploaded_file.name)
                except Exception as e:
                    log.debug(f"Failed to clean up uploaded file: {e}")

    def stop_streaming(self):
        self._is_streaming = False
        self._audio_buffer = []
        self._uploaded_file = None


class PreUploadTranscriber:
    """Transcriber that pre-uploads audio file while still recording."""

    UPLOAD_DELAY = 1.5

    def __init__(self, api_key: str, model: str = DEFAULT_GEMINI_MODEL):
        self.api_key = api_key
        self.model = model
        self._client = genai.Client(api_key=api_key)

        self._is_recording = False
        self._audio_frames = []
        self._frames_lock = threading.Lock()
        self._pre_upload_done = False
        self._pre_uploaded_frames_count = 0

        self.sample_rate = 16000
        self.channels = 1
        self.sample_width = 2

        self._temp_dir = tempfile.gettempdir()

    def start_recording(self):
        self._is_recording = True
        self._audio_frames = []
        self._pre_upload_done = False
        self._pre_uploaded_frames_count = 0

    def add_frame(self, frame: bytes):
        with self._frames_lock:
            self._audio_frames.append(frame)

    def get_frames_copy(self) -> list:
        with self._frames_lock:
            return list(self._audio_frames)

    def transcribe_final(self) -> tuple[str, float]:
        self._is_recording = False

        with self._frames_lock:
            frames = list(self._audio_frames)

        if not frames:
            return "", 0.0

        total_bytes = sum(len(f) for f in frames)
        duration = total_bytes / (self.sample_rate * self.channels * self.sample_width)

        temp_file = os.path.join(self._temp_dir, "gvw_final.wav")
        with wave.open(temp_file, 'wb') as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.sample_width)
            wf.setframerate(self.sample_rate)
            wf.writeframes(b''.join(frames))

        uploaded_file = None
        try:
            uploaded_file = self._client.files.upload(file=temp_file)
            response = self._client.models.generate_content(
                model=self.model,
                contents=[TRANSCRIPTION_PROMPT, uploaded_file],
            )
            text = _extract_gemini_text(response)
            return text, duration
        finally:
            if uploaded_file and getattr(uploaded_file, "name", None):
                try:
                    self._client.files.delete(name=uploaded_file.name)
                except Exception as e:
                    log.debug(f"Failed to clean up uploaded file: {e}")
