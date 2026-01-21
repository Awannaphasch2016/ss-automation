"""
Transcription Integration

Transcribes audio/video files using Groq's Whisper API.
"""

from src.transcription.groq_whisper import transcribe_audio, TranscriptionResult

__all__ = [
    "transcribe_audio",
    "TranscriptionResult",
]
