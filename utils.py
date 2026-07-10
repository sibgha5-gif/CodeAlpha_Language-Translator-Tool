"""
utils.py
--------
Small, reusable helpers shared across the app: logging setup, input
validation, translation history management, and text formatting.

Keeping these here (instead of scattered inside app.py) is what makes the
project "modular" -- each file has exactly one job.
"""

import datetime
import logging
from typing import Dict, List

MAX_CHARACTERS = 5000
MAX_HISTORY_ITEMS = 20


def setup_logging() -> logging.Logger:
    """
    Configure one app-wide logger. Streamlit re-runs this script on every
    interaction, so we guard against attaching duplicate handlers.
    """
    logger = logging.getLogger("translator_app")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def validate_input(text: str) -> str:
    """
    Validate text before sending it for translation.

    Returns:
        An error message string if invalid, or "" (empty string) if the
        text is fine to translate.
    """
    if text is None or text.strip() == "":
        return "Please enter some text to translate."
    if len(text) > MAX_CHARACTERS:
        return f"Text is too long ({len(text)} characters). The limit is {MAX_CHARACTERS}."
    return ""


def character_count(text: str) -> int:
    return len(text) if text else 0


def add_to_history(history: List[Dict], source_lang: str, target_lang: str,
                    original: str, translated: str) -> List[Dict]:
    """
    Prepend a new translation entry to the history list, keeping only the
    most recent MAX_HISTORY_ITEMS entries.
    """
    entry = {
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source_lang": source_lang,
        "target_lang": target_lang,
        "original": original,
        "translated": translated,
    }
    updated = [entry] + history
    return updated[:MAX_HISTORY_ITEMS]


def truncate_preview(text: str, length: int = 70) -> str:
    """Shorten long text for compact display in history cards."""
    clean = text.strip().replace("\n", " ")
    return clean if len(clean) <= length else clean[:length].rstrip() + "..."
