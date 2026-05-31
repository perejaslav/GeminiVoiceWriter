"""Shared REST helpers for Gemini generateContent inline-audio requests."""
import base64
from typing import Optional

import requests


class GeminiRestError(Exception):
    pass


DEFAULT_PROMPT = (
    "Transcribe this audio exactly as spoken. "
    "Use Cyrillic for Russian words and Latin script for English technical terms, brand names, acronyms, and anglicisms. "
    "Do not transliterate English terms into Cyrillic. "
    "Normalize keyboard shortcuts in the form 'Ctrl + Shift + V', 'Alt + 1', 'Ctrl + C'. "
    "Add natural punctuation and capitalization. "
    "Return ONLY the final transcribed text."
)


def build_generate_content_request(
    *,
    api_key: str,
    model: str,
    prompt: str,
    mime_type: str,
    audio_base64: str,
    proxy_url: Optional[str] = None,
    timeout: int = 60,
) -> dict:
    proxies = None
    if proxy_url:
        proxies = {"http": proxy_url, "https": proxy_url}

    return {
        "url": f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        "headers": {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
        },
        "json": {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": audio_base64}},
                ]
            }]
        },
        "proxies": proxies,
        "timeout": timeout,
    }


def extract_text_from_response_payload(payload: dict) -> str:
    candidates = payload.get("candidates") or []
    if not candidates:
        raise GeminiRestError("Gemini returned no transcribable text")

    text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
    text = text.strip()
    if not text:
        raise GeminiRestError("Gemini returned no transcribable text")
    return text


def transcribe_audio_file(
    *,
    api_key: str,
    model: str,
    prompt: str,
    audio_path: str,
    mime_type: str,
    proxy_url: Optional[str] = None,
    timeout: int = 60,
) -> str:
    with open(audio_path, "rb") as f:
        audio_bytes = f.read()
    return transcribe_inline_audio(
        api_key=api_key,
        model=model,
        prompt=prompt,
        audio_bytes=audio_bytes,
        mime_type=mime_type,
        proxy_url=proxy_url,
        timeout=timeout,
    )


def transcribe_inline_audio(
    *,
    api_key: str,
    model: str,
    prompt: str,
    audio_bytes: bytes,
    mime_type: str,
    proxy_url: Optional[str] = None,
    timeout: int = 60,
) -> str:
    request = build_generate_content_request(
        api_key=api_key,
        model=model,
        prompt=prompt,
        mime_type=mime_type,
        audio_base64=base64.b64encode(audio_bytes).decode("utf-8"),
        proxy_url=proxy_url,
        timeout=timeout,
    )
    response = requests.post(
        request["url"],
        json=request["json"],
        timeout=request["timeout"],
        proxies=request["proxies"],
        headers=request["headers"],
    )
    if response.status_code != 200:
        raise GeminiRestError(response.text or f"HTTP {response.status_code}")
    return extract_text_from_response_payload(response.json())
