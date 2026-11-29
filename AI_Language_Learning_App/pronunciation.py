"""
pronunciation.py
----------------
Turns text into spoken audio using gTTS (Google Text-to-Speech).

gTTS needs an internet connection. The audio is created in memory (no files
are saved on your computer) and cached so the same text is not requested twice.

Connections:
  * used by app.py (the "Pronunciation" page)
"""

from functools import lru_cache
from io import BytesIO

# Language name used in the app -> language code used by gTTS
LANGUAGE_CODES = {
    "English": "en",
    "French": "fr",
    "German": "de",
    "Spanish": "es",
    "Japanese": "ja",
}

MAX_TEXT_LENGTH = 1000


class PronunciationError(Exception):
    """Raised with a friendly message when audio cannot be created."""


def is_supported(language: str) -> bool:
    """True if we know how to create audio for this language."""
    return language in LANGUAGE_CODES


@lru_cache(maxsize=256)
def get_audio_bytes(text: str, language: str, slow: bool = False) -> bytes:
    """Return MP3 audio (as bytes) for the given text and language."""
    text = (text or "").strip()
    if not text:
        raise PronunciationError("There is no text to read aloud.")
    if len(text) > MAX_TEXT_LENGTH:
        raise PronunciationError(
            f"The text is too long. Please keep it under {MAX_TEXT_LENGTH} characters."
        )
    if not is_supported(language):
        raise PronunciationError(f"Audio is not available for {language} yet.")

    try:
        from gtts import gTTS
    except ImportError as exc:
        raise PronunciationError(
            "The 'gTTS' library is not installed. Run: pip install -r requirements.txt"
        ) from exc

    try:
        buffer = BytesIO()
        gTTS(text=text, lang=LANGUAGE_CODES[language], slow=slow).write_to_fp(buffer)
        audio = buffer.getvalue()
    except Exception as exc:
        raise PronunciationError(
            "Could not create the audio. gTTS needs an internet connection "
            "to reach Google's text-to-speech service. Check your connection and try again."
        ) from exc

    if not audio:
        raise PronunciationError("The audio came back empty. Please try again.")
    return audio
