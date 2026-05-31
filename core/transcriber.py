import os

from google import genai

from utils.logger import get_logger

log = get_logger()


class GeminiTranscriber:
    TRANSCRIPTION_PROMPT = (
        "Please transcribe the following audio file exactly as spoken. "
        "Return ONLY the transcribed text, no additional commentary."
    )

    def __init__(self, api_key, model_name='gemini-1.5-flash'):
        self.api_key = api_key
        self.model_name = model_name
        self.client = genai.Client(api_key=self.api_key)

    @staticmethod
    def _extract_text(response):
        try:
            text = response.text
            if text and text.strip():
                return text.strip()
        except Exception:
            log.debug("response.text not available, falling back to candidates")

        candidates = getattr(response, 'candidates', None) or []
        for candidate in candidates:
            content = getattr(candidate, 'content', None)
            parts = getattr(content, 'parts', None) or []
            for part in parts:
                text = getattr(part, 'text', None)
                if text and text.strip():
                    return text.strip()

        raise Exception("Gemini returned no transcribable text (response was empty or blocked)")

    def transcribe(self, audio_file_path):
        if not os.path.exists(audio_file_path):
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")

        uploaded_file = None
        try:
            uploaded_file = self.client.files.upload(file=audio_file_path)
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[self.TRANSCRIPTION_PROMPT, uploaded_file],
            )
            return self._extract_text(response)
        except Exception as e:
            raise Exception(f"Transcriber Error: {e}")
        finally:
            if uploaded_file and getattr(uploaded_file, 'name', None):
                try:
                    self.client.files.delete(name=uploaded_file.name)
                except Exception as e:
                    log.debug(f"Failed to clean up uploaded file: {e}")
