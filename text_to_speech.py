"""
text_to_speech.py
------------------
Converts translated text into spoken audio using gTTS (Google Text-to-Speech).

gTTS, like deep-translator, calls a free public Google endpoint -- no API
key or billing account required. It returns MP3 audio, which we generate
directly into memory (no temp files on disk) and hand to Streamlit's
built-in audio player.
"""

import io
import logging
from typing import Optional

from gtts import gTTS
from gtts.lang import tts_langs

logger = logging.getLogger("translator_app.tts")

# gTTS only supports a subset of Google Translate's languages.
# We fetch this list once and cache it for the life of the app.
_SUPPORTED_TTS_LANGS: Optional[dict] = None


def supported_tts_languages() -> dict:
    """Return {code: language_name} for every language gTTS can speak."""
    global _SUPPORTED_TTS_LANGS
    if _SUPPORTED_TTS_LANGS is None:
        try:
            _SUPPORTED_TTS_LANGS = tts_langs()
        except Exception as exc:
            logger.warning("Falling back to empty TTS language list: %s", exc)
            _SUPPORTED_TTS_LANGS = {}
    return _SUPPORTED_TTS_LANGS


def is_tts_supported(lang_code: str) -> bool:
    """Check whether gTTS can speak the given language code."""
    return lang_code in supported_tts_languages()


def text_to_speech_bytes(text: str, lang_code: str) -> Optional[bytes]:
    """
    Generate MP3 audio bytes for `text` spoken in `lang_code`.

    Returns:
        Raw MP3 bytes on success, or None if the language isn't supported
        by gTTS or generation failed for any reason (e.g. no network).
    """
    if not text or not text.strip():
        return None

    if not is_tts_supported(lang_code):
        logger.warning("gTTS does not support language code: %s", lang_code)
        return None

    try:
        buffer = io.BytesIO()
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.write_to_fp(buffer)
        buffer.seek(0)
        return buffer.read()
    except Exception as exc:
        logger.error("gTTS audio generation failed: %s", exc)
        return None
