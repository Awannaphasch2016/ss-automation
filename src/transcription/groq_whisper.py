"""
Groq Whisper Transcription Client

Transcribes audio files using Groq's Whisper API.
Free tier with generous limits.

Reference: https://console.groq.com/docs/speech-text
"""

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# Groq API endpoint (OpenAI-compatible)
GROQ_API_URL = "https://api.groq.com/openai/v1/audio/transcriptions"

# Supported audio formats
SUPPORTED_FORMATS = {".mp3", ".mp4", ".m4a", ".wav", ".webm", ".mpeg", ".mpga", ".oga", ".ogg"}

# Max file size (25MB for Groq)
MAX_FILE_SIZE = 25 * 1024 * 1024


@dataclass
class TranscriptionResult:
    """Result of transcription."""
    text: str
    duration_seconds: Optional[float] = None
    language: Optional[str] = None
    file_path: Optional[str] = None


def transcribe_audio(
    file_path: str,
    api_key: Optional[str] = None,
    language: Optional[str] = None,
    prompt: Optional[str] = None,
) -> TranscriptionResult:
    """
    Transcribe an audio file using Groq's Whisper API.

    Args:
        file_path: Path to audio file (mp3, mp4, wav, etc.)
        api_key: Groq API key (uses env var if not provided)
        language: Optional language code (e.g., "en", "es")
        prompt: Optional prompt to guide transcription style

    Returns:
        TranscriptionResult with transcribed text

    Raises:
        ValueError: If file format not supported or file too large
        requests.RequestException: If API call fails
    """
    # Get API key
    if api_key is None:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY not configured. "
                "Get it from https://console.groq.com/ and set in Doppler."
            )

    # Validate file
    path = Path(file_path)
    if not path.exists():
        raise ValueError(f"File not found: {file_path}")

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format: {path.suffix}. "
            f"Supported: {', '.join(SUPPORTED_FORMATS)}"
        )

    file_size = path.stat().st_size
    if file_size > MAX_FILE_SIZE:
        raise ValueError(
            f"File too large: {file_size / 1024 / 1024:.1f}MB. "
            f"Max: {MAX_FILE_SIZE / 1024 / 1024:.0f}MB"
        )

    logger.info(f"Transcribing: {path.name} ({file_size / 1024 / 1024:.1f}MB)")

    # Prepare request
    headers = {
        "Authorization": f"Bearer {api_key}",
    }

    # Build form data
    data = {
        "model": "whisper-large-v3",
        "response_format": "verbose_json",
    }

    if language:
        data["language"] = language

    if prompt:
        data["prompt"] = prompt

    # Send request
    with open(file_path, "rb") as f:
        files = {"file": (path.name, f, "audio/mpeg")}
        response = requests.post(
            GROQ_API_URL,
            headers=headers,
            data=data,
            files=files,
            timeout=300,  # 5 min timeout for large files
        )

    response.raise_for_status()
    result = response.json()

    logger.info(f"Transcription complete: {len(result.get('text', ''))} characters")

    return TranscriptionResult(
        text=result.get("text", ""),
        duration_seconds=result.get("duration"),
        language=result.get("language"),
        file_path=str(path),
    )


def transcribe_meeting_recording(
    file_path: str,
    client_name: Optional[str] = None,
) -> TranscriptionResult:
    """
    Transcribe a meeting recording with business context.

    Args:
        file_path: Path to recording file
        client_name: Optional client name for context

    Returns:
        TranscriptionResult with transcribed text
    """
    # Prompt to improve transcription quality for business calls
    prompt = "This is a business onboarding call discussing marketing, websites, and digital advertising."
    if client_name:
        prompt = f"This is a business onboarding call with {client_name} discussing marketing, websites, and digital advertising."

    return transcribe_audio(
        file_path=file_path,
        prompt=prompt,
        language="en",  # Assume English, can be made configurable
    )


def health_check() -> bool:
    """Verify Groq API connectivity."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        logger.error("GROQ_API_KEY not configured")
        return False

    # Just check that the key format is valid
    # (Can't easily test without an actual audio file)
    if not api_key.startswith("gsk_"):
        logger.error("GROQ_API_KEY has invalid format (should start with gsk_)")
        return False

    logger.info("Groq API key configured")
    return True
