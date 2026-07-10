"""
translator.py
--------------
Core translation engine for the app.

Uses `deep-translator`'s GoogleTranslator, which calls Google Translate's
public web endpoint directly (the same one translate.google.com uses in
your browser). No API key, no billing account, no request limits tied to
a credit card -- just a free HTTP call.

Language detection for the "Auto Detect" option is handled separately by
`langdetect`, which runs 100% offline (no network call at all), so
detection never fails even if the translation request does.
"""

import logging
from typing import Dict, List, Optional, Tuple

from deep_translator import GoogleTranslator
from deep_translator.exceptions import LanguageNotSupportedException, NotValidPayload
from langdetect import detect, LangDetectException

logger = logging.getLogger("translator_app.translator")


class TranslationError(Exception):
    """Raised whenever a translation request cannot be completed."""
    pass


class TranslationService:
    """
    Thin, safe wrapper around GoogleTranslator that:
      1. Exposes a clean {display_name: language_code} map for UI dropdowns.
      2. Adds a virtual "Auto Detect" source option.
      3. Wraps every network call in exception handling with friendly errors.
      4. Provides offline language detection via langdetect.
    """

    def __init__(self) -> None:
        # deep-translator returns {"english": "en", "french": "fr", ...}
        raw_languages = GoogleTranslator().get_supported_languages(as_dict=True)

        # Store as {"English": "en", "French": "fr", ...} -- nicer for a UI
        self.language_map: Dict[str, str] = {
            name.title(): code for name, code in raw_languages.items()
        }
        self.reverse_map: Dict[str, str] = {code: name for name, code in self.language_map.items()}

    # ------------------------------------------------------------------ #
    # Dropdown helpers
    # ------------------------------------------------------------------ #
    def get_source_language_names(self) -> List[str]:
        """Source dropdown includes the virtual 'Auto Detect' option first."""
        return ["Auto Detect"] + sorted(self.language_map.keys())

    def get_target_language_names(self) -> List[str]:
        """Target dropdown never offers auto-detect -- you must pick a real language."""
        return sorted(self.language_map.keys())

    def code_for(self, display_name: str) -> str:
        if display_name == "Auto Detect":
            return "auto"
        return self.language_map.get(display_name, "en")

    def name_for(self, code: str) -> str:
        return self.reverse_map.get(code, code)

    # ------------------------------------------------------------------ #
    # Detection
    # ------------------------------------------------------------------ #
    def detect_language(self, text: str) -> Optional[str]:
        """
        Offline best-effort detection using langdetect.
        Returns a language code (e.g. 'fr') or None if detection isn't confident.
        """
        try:
            return detect(text)
        except LangDetectException:
            return None

    # ------------------------------------------------------------------ #
    # Translation
    # ------------------------------------------------------------------ #
    def translate(self, text: str, source_name: str, target_name: str) -> Tuple[str, Optional[str]]:
        """
        Translate `text` from `source_name` to `target_name` (both display names,
        e.g. "English", "Auto Detect").

        Returns:
            (translated_text, detected_source_code_or_None)

        Raises:
            TranslationError on any failure (empty input, network issue,
            unsupported language, etc.)
        """
        if not text or not text.strip():
            raise TranslationError("Input text is empty. Please enter some text to translate.")

        source_code = self.code_for(source_name)
        target_code = self.code_for(target_name)
        detected_code = None

        if source_code == "auto":
            detected_code = self.detect_language(text)

        try:
            engine = GoogleTranslator(source=source_code, target=target_code)
            result = engine.translate(text)

            if not result or not result.strip():
                raise TranslationError("Translation returned an empty result. Please try again.")

            logger.info("Translated %d chars: %s -> %s", len(text), source_code, target_code)
            return result, detected_code

        except (LanguageNotSupportedException, NotValidPayload) as exc:
            logger.error("Language/payload error: %s", exc)
            raise TranslationError(f"That language pair isn't supported: {exc}")

        except TranslationError:
            raise

        except Exception as exc:
            logger.error("Translation request failed: %s", exc)
            raise TranslationError(
                "Couldn't reach the translation service. Check your internet connection and try again."
            )
