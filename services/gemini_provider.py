"""Google Gemini transcription provider."""
import os
from datetime import datetime

from google import genai

from .base import TranscriptionProvider, TranscriptionResult, TranscriptionError
from .defaults import DEFAULT_GEMINI_MODEL
from utils.logger import get_logger

log = get_logger()


class GeminiProvider(TranscriptionProvider):
    """Google Gemini transcription provider using the unified google-genai SDK."""

    PROVIDER_NAME = "gemini"

    COST_PER_MINUTE = {
        "gemini-2.5-flash": 0.0015,
        "gemini-2.0-flash": 0.0012,
        "gemini-2.0-flash-lite": 0.0005,
        "gemini-2.5-flash-lite": 0.0005,
        "gemini-2.5-pro": 0.0020,
        "gemini-3-flash-preview": 0.0018,
        "gemini-3.1-flash-lite-preview": 0.0008,
        "gemini-3.1-pro-preview": 0.0035,
        "gemini-3-pro-preview": 0.0030,
        "gemini-1.5-flash": 0.0015,
        "gemini-1.5-pro": 0.0020,
    }

    TRANSCRIPTION_PROMPT = """Please transcribe the following audio file exactly as spoken.
Apply proper punctuation and capitalization.
Return ONLY the transcribed text, no additional commentary or formatting."""

    def __init__(self, api_key: str, model: str = DEFAULT_GEMINI_MODEL):
        super().__init__(api_key, model)
        self._client = genai.Client(api_key=self.api_key)

    def transcribe(self, audio_path: str) -> TranscriptionResult:
        if not os.path.exists(audio_path):
            raise TranscriptionError(f"Audio file not found: {audio_path}", provider=self.PROVIDER_NAME)

        duration = self._get_audio_duration(audio_path)
        uploaded_file = None

        try:
            uploaded_file = self._client.files.upload(file=audio_path)
            response = self._client.models.generate_content(
                model=self.model,
                contents=[self.TRANSCRIPTION_PROMPT, uploaded_file],
            )

            text = self._extract_gemini_text(response)
            cost = self._calculate_cost(duration)

            return TranscriptionResult(
                text=text,
                duration=duration,
                cost=cost,
                model=self.model,
                provider=self.PROVIDER_NAME,
                timestamp=datetime.now(),
                raw_response={"candidates": str(getattr(response, 'candidates', ''))},
            )

        except Exception as e:
            error_msg = str(e)
            error_code = 500

            if hasattr(e, "code"):
                error_code = e.code
            elif "400" in error_msg:
                error_code = 400
            elif "401" in error_msg:
                error_code = 401
            elif "403" in error_msg:
                error_code = 403
            elif "429" in error_msg:
                error_code = 429

            formatted_error = self.format_error(error_code, error_msg)
            raise TranscriptionError(formatted_error, error_code=error_code, provider=self.PROVIDER_NAME)
        finally:
            if uploaded_file and getattr(uploaded_file, "name", None):
                try:
                    self._client.files.delete(name=uploaded_file.name)
                except Exception as e:
                    log.debug(f"Failed to clean up uploaded file: {e}")

    def validate_api_key(self) -> bool:
        if not self.api_key:
            return False
        return len(self.api_key) >= 30 and self.api_key.startswith("AI")

    def get_models(self) -> list[dict]:
        return [
            {
                "id": "gemini-2.5-flash",
                "name": "Gemini 2.5 Flash",
                "description": "Balanced speed and quality for most tasks",
            },
            {
                "id": "gemini-3-flash-preview",
                "name": "Gemini 3 Flash Preview",
                "description": "Newer fast multimodal preview model",
            },
            {
                "id": "gemini-3.1-flash-lite-preview",
                "name": "Gemini 3.1 Flash-Lite Preview",
                "description": "Newest lightweight fast preview model",
            },
            {
                "id": "gemini-3.1-pro-preview",
                "name": "Gemini 3.1 Pro Preview",
                "description": "Highest-quality preview model in the current API list",
            },
            {
                "id": "gemini-2.0-flash",
                "name": "Gemini 2.0 Flash",
                "description": "Fast multimodal model with broad availability",
            },
            {
                "id": "gemini-2.0-flash-lite",
                "name": "Gemini 2.0 Flash-Lite",
                "description": "Cheapest lightweight option for short commands",
            },
            {
                "id": "gemini-2.5-pro",
                "name": "Gemini 2.5 Pro",
                "description": "Best quality for complex transcriptions",
            },
        ]

    def _calculate_cost(self, duration_seconds: float) -> float:
        cost_per_min = self.COST_PER_MINUTE.get(self.model, 0.0015)
        return (duration_seconds / 60.0) * cost_per_min
