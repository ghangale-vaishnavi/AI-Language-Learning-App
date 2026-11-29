"""
progress.py
-----------
Saves and loads quiz results in a local JSON file (data/progress.json),
so your progress is still there after you restart the app.

Connections:
  * app.py calls save_quiz_result() after a quiz is submitted
  * app.py reads get_stats() / get_history_dataframe() for the Home and
    My Progress pages
"""

import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_FILE = DATA_DIR / "progress.json"
QUIZ_GOAL = 10  # the learning goal shown as a progress bar

REQUIRED_KEYS = ("date", "language", "level", "score", "total", "percentage")


def _ensure_file() -> None:
    """Create the data folder and an empty progress file if they are missing."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text("[]", encoding="utf-8")


def _write(entries: List[Dict[str, Any]]) -> None:
    """Write safely: save to a temp file first, then swap it in."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temp_file = DATA_FILE.with_suffix(".json.tmp")
    temp_file.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temp_file, DATA_FILE)


def load_progress() -> List[Dict[str, Any]]:
    """Return all saved quiz results (oldest first)."""
    _ensure_file()
    try:
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8") or "[]")
    except (json.JSONDecodeError, OSError):
        # The file is damaged. Keep a copy and start fresh instead of crashing.
        try:
            shutil.copy(DATA_FILE, DATA_DIR / "progress.corrupt.json")
        except OSError:
            pass
        _write([])
        return []

    if not isinstance(raw, list):
        return []
    return [e for e in raw if isinstance(e, dict) and all(k in e for k in REQUIRED_KEYS)]


def save_quiz_result(language: str, level: str, score: int, total: int) -> Dict[str, Any]:
    """Add one finished quiz to the history and return the saved entry."""
    if total <= 0:
        raise ValueError("A quiz must have at least one question.")
    entry = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "language": language,
        "level": level,
        "score": int(score),
        "total": int(total),
        "percentage": round(score / total * 100),
    }
    entries = load_progress()
    entries.append(entry)
    _write(entries)
    return entry


def get_stats() -> Dict[str, Any]:
    """Totals used on the dashboard."""
    entries = load_progress()
    total_quizzes = len(entries)
    if total_quizzes == 0:
        return {
            "total_quizzes": 0,
            "average_score": 0.0,
            "best_score": 0,
            "goal_fraction": 0.0,
            "goal": QUIZ_GOAL,
        }
    percentages = [e["percentage"] for e in entries]
    return {
        "total_quizzes": total_quizzes,
        "average_score": round(sum(percentages) / total_quizzes, 1),
        "best_score": max(percentages),
        "goal_fraction": min(total_quizzes / QUIZ_GOAL, 1.0),
        "goal": QUIZ_GOAL,
    }


def get_history_dataframe() -> pd.DataFrame:
    """The whole quiz history as a table (oldest first)."""
    entries = load_progress()
    columns = ["Quiz #", "Date", "Language", "Level", "Score", "Score (%)"]
    if not entries:
        return pd.DataFrame(columns=columns)
    rows = []
    for number, e in enumerate(entries, start=1):
        rows.append(
            {
                "Quiz #": number,
                "Date": e["date"],
                "Language": e["language"],
                "Level": e["level"],
                "Score": f"{e['score']}/{e['total']}",
                "Score (%)": e["percentage"],
            }
        )
    return pd.DataFrame(rows, columns=columns)


def get_language_averages() -> pd.DataFrame:
    """Average score per language (used for a bar chart)."""
    history = get_history_dataframe()
    if history.empty:
        return pd.DataFrame(columns=["Average score (%)"])
    averages = history.groupby("Language")["Score (%)"].mean().round(1)
    return averages.to_frame("Average score (%)")


def clear_progress() -> None:
    """Delete all saved quiz history."""
    _write([])
