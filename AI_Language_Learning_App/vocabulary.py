"""
vocabulary.py
-------------
Creates and checks the 10-word vocabulary lists.

Connections:
  * uses ai_engine.py to ask Groq for the words
  * is used by app.py (the "Learn Vocabulary" and "Pronunciation" pages)
"""

from typing import Any, Dict, List

import pandas as pd

from ai_engine import (
    describe_level,
    generate_validated,
    text_value,
    translation_note,
)

WORD_COUNT = 10

WORD_SHAPE = """{
  "words": [
    {
      "word": "the word in the target language",
      "reading": "romaji for Japanese words, otherwise an empty string",
      "meaning": "the meaning",
      "example": "a short example sentence using the word, in the target language",
      "example_translation": "the translation of the example sentence"
    }
  ]
}"""


def build_prompt(language: str, level: str) -> str:
    """The instructions we send to the AI for a vocabulary list."""
    return (
        f"Create exactly {WORD_COUNT} different vocabulary words for a learner studying "
        f"{language} at the {level} level.\n"
        f"Difficulty: {describe_level(level)}\n"
        "Pick useful words from different everyday topics. Do not repeat words.\n"
        f"{translation_note(language)}\n"
        "Reply with JSON in exactly this shape:\n"
        f"{WORD_SHAPE}"
    )


def validate_vocabulary(data: Dict[str, Any]) -> List[Dict[str, str]]:
    """Check the AI answer. Returns clean words or raises ValueError."""
    items = data.get("words")
    if not isinstance(items, list):
        raise ValueError("the answer has no 'words' list")

    cleaned: List[Dict[str, str]] = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        word = text_value(item.get("word"))
        meaning = text_value(item.get("meaning"))
        example = text_value(item.get("example"))
        example_translation = text_value(item.get("example_translation"))
        if not (word and meaning and example and example_translation):
            continue
        if word.lower() in seen:
            continue
        seen.add(word.lower())
        cleaned.append(
            {
                "word": word,
                "reading": text_value(item.get("reading")),
                "meaning": meaning,
                "example": example,
                "example_translation": example_translation,
            }
        )

    if len(cleaned) < WORD_COUNT:
        raise ValueError(f"expected {WORD_COUNT} complete words but got {len(cleaned)}")
    return cleaned[:WORD_COUNT]


def generate_vocabulary(language: str, level: str) -> List[Dict[str, str]]:
    """Ask the AI for 10 words and return them after checking."""
    return generate_validated(build_prompt(language, level), validate_vocabulary)


def vocabulary_to_dataframe(words: List[Dict[str, str]]) -> pd.DataFrame:
    """Turn the word list into a table for display."""
    show_reading = any(w.get("reading") for w in words)
    rows = []
    for w in words:
        row = {"Word": w["word"]}
        if show_reading:
            row["Reading"] = w.get("reading", "")
        row["Meaning"] = w["meaning"]
        row["Example"] = w["example"]
        row["Example translation"] = w["example_translation"]
        rows.append(row)
    table = pd.DataFrame(rows)
    table.index = range(1, len(table) + 1)
    return table
