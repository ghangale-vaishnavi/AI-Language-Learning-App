"""
ai_engine.py
------------
The ONLY file in this project that talks to the Groq API.

Other files (vocabulary.py, quiz.py, app.py) call the functions here, so if
something goes wrong with the AI you know exactly where to look.

What this file provides:
  * is_api_key_configured()  - checks that a key exists in the .env file
  * generate_json()          - sends a prompt to Groq and returns a Python dict
  * generate_validated()     - same, but checks the answer and retries once
  * generate_lesson()        - creates a short grammar lesson
  * describe_level() / translation_note() - small helpers used in prompts

If the API fails, we raise AIEngineError with a clear message.
We never invent fake AI content.
"""

import json
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from dotenv import load_dotenv

# The .env file sits next to this file, no matter where you start the app from.
ENV_PATH = Path(__file__).resolve().parent / ".env"

DEFAULT_MODEL = "openai/gpt-oss-20b"
MAX_TOKENS = 4096
PLACEHOLDER_KEYS = {"", "your_groq_api_key_here", "your_key_here"}

SYSTEM_PROMPT = (
    "You are an experienced, friendly language teacher. "
    "You write accurate, natural content for learners. "
    "You always reply with a single valid JSON object and nothing else: "
    "no markdown fences and no commentary."
)

LEVEL_GUIDE = {
    "Beginner": (
        "CEFR A1-A2. Use very common everyday words and short, simple "
        "sentences, mostly in the present tense."
    ),
    "Intermediate": (
        "CEFR B1-B2. Use a wider vocabulary, common idioms, past and future "
        "tenses, and sentences with connectors such as 'because' or 'although'."
    ),
    "Advanced": (
        "CEFR C1-C2. Use sophisticated vocabulary, idiomatic expressions, "
        "abstract topics, and complex sentence structures."
    ),
}


class AIEngineError(Exception):
    """Raised with a friendly message whenever the AI step fails."""


# --------------------------------------------------------------------------
# Settings helpers
# --------------------------------------------------------------------------
def _load_env() -> None:
    """Read the .env file. override=True means edits to .env are picked up."""
    load_dotenv(dotenv_path=ENV_PATH, override=True)


def is_api_key_configured() -> bool:
    """True when GROQ_API_KEY exists in .env and is not a placeholder."""
    _load_env()
    key = os.getenv("GROQ_API_KEY", "").strip()
    return key not in PLACEHOLDER_KEYS


def get_model_name() -> str:
    """The model name from .env, or the default if it is not set."""
    _load_env()
    return os.getenv("GROQ_MODEL", "").strip() or DEFAULT_MODEL


def describe_level(level: str) -> str:
    """A short description of how hard the content should be."""
    return LEVEL_GUIDE.get(level, LEVEL_GUIDE["Beginner"])


def translation_note(language: str) -> str:
    """Tells the AI which language to use for meanings and translations."""
    if language == "English":
        return (
            "The learner is studying English, so write every 'meaning' and "
            "'translation' as a simple, plain-English explanation or "
            "paraphrase instead of translating into another language."
        )
    return f"Write every 'meaning' and 'translation' in English. The target language is {language}."


def text_value(value: Any) -> str:
    """Safely turn a JSON value into a clean string ('' if it is not text)."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    return ""


# --------------------------------------------------------------------------
# Talking to Groq
# --------------------------------------------------------------------------
def _get_client():
    """Create a Groq client, or raise a friendly error if we cannot."""
    if not is_api_key_configured():
        raise AIEngineError(
            "No Groq API key found. Open the .env file in the project folder, "
            "add your key like this: GROQ_API_KEY=your_key_here, save the file, "
            "then restart the app."
        )
    try:
        from groq import Groq
    except ImportError as exc:
        raise AIEngineError(
            "The 'groq' library is not installed. In the terminal run: "
            "pip install -r requirements.txt"
        ) from exc
    return Groq(api_key=os.getenv("GROQ_API_KEY", "").strip(), timeout=60.0, max_retries=1)


def _parse_json(text: str) -> Dict[str, Any]:
    """Turn the AI's text into a dict, even if it added code fences."""
    cleaned = text.strip()
    # Remove ```json ... ``` fences if present.
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
    candidates = [cleaned]
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        candidates.append(cleaned[start : end + 1])
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    raise AIEngineError(
        "The AI replied in a format the app could not read. Please try again."
    )


def generate_json(
    user_prompt: str,
    system_prompt: str = SYSTEM_PROMPT,
    temperature: float = 0.7,
) -> Dict[str, Any]:
    """Send a prompt to Groq and return the reply as a Python dict."""
    client = _get_client()
    model = get_model_name()

    import groq  # safe here: _get_client() already confirmed it is installed

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=MAX_TOKENS,
            response_format={"type": "json_object"},
        )
    except groq.AuthenticationError as exc:
        raise AIEngineError(
            "Groq rejected your API key. Check GROQ_API_KEY in the .env file "
            "(no spaces, no quotes), then restart the app."
        ) from exc
    except groq.RateLimitError as exc:
        raise AIEngineError(
            "You have reached Groq's rate limit. Wait a minute and try again."
        ) from exc
    except groq.NotFoundError as exc:
        raise AIEngineError(
            f"The model '{model}' was not found. Open "
            "https://console.groq.com/docs/models, copy a current model name "
            "and paste it after GROQ_MODEL= in your .env file."
        ) from exc
    except groq.APITimeoutError as exc:
        raise AIEngineError("Groq took too long to answer. Please try again.") from exc
    except groq.APIConnectionError as exc:
        raise AIEngineError(
            "Could not connect to Groq. Check your internet connection and try again."
        ) from exc
    except groq.BadRequestError as exc:
        raise AIEngineError(
            "Groq could not complete this request. The AI may have produced "
            "invalid output, or the model name in .env may be wrong. "
            "Try again; if it keeps happening, check GROQ_MODEL."
        ) from exc
    except groq.APIStatusError as exc:
        raise AIEngineError(
            f"Groq returned an error (status {exc.status_code}). Please try again."
        ) from exc
    except Exception as exc:  # last safety net so the app never crashes
        raise AIEngineError(f"Unexpected problem while contacting Groq: {exc}") from exc

    try:
        content = response.choices[0].message.content
    except (AttributeError, IndexError, TypeError) as exc:
        raise AIEngineError("Groq sent back an empty answer. Please try again.") from exc
    if not content or not content.strip():
        raise AIEngineError("Groq sent back an empty answer. Please try again.")
    return _parse_json(content)


def generate_validated(
    user_prompt: str,
    validator: Callable[[Dict[str, Any]], Any],
    attempts: int = 2,
    temperature: float = 0.7,
) -> Any:
    """
    Ask the AI, then check the answer with `validator`.

    The validator must return the cleaned data, or raise ValueError when the
    answer is incomplete. If the check fails we ask again (up to `attempts`).
    """
    last_problem = "unknown problem"
    for _ in range(max(1, attempts)):
        data = generate_json(user_prompt, temperature=temperature)
        try:
            return validator(data)
        except ValueError as exc:
            last_problem = str(exc)
    raise AIEngineError(
        f"The AI answer was incomplete or in the wrong format ({last_problem}). "
        "Please click the button again."
    )


# --------------------------------------------------------------------------
# Lessons
# --------------------------------------------------------------------------
LESSON_SHAPE = """{
  "title": "short lesson title",
  "introduction": "2-3 sentences saying what the learner will learn",
  "grammar_explanation": "a clear, simple explanation of the grammar point and the sentence structure (4-7 sentences)",
  "key_points": ["short rule or tip", "short rule or tip", "short rule or tip"],
  "examples": [
    {"sentence": "example sentence in the target language", "translation": "translation"}
  ],
  "practice_tip": "one short suggestion for practising"
}"""


def validate_lesson(data: Dict[str, Any]) -> Dict[str, Any]:
    """Check the lesson JSON. Raises ValueError if something is missing."""
    title = text_value(data.get("title"))
    introduction = text_value(data.get("introduction"))
    grammar = text_value(data.get("grammar_explanation"))
    if not (title and introduction and grammar):
        raise ValueError("the lesson is missing its title, introduction or explanation")

    raw_points = data.get("key_points")
    key_points: List[str] = []
    if isinstance(raw_points, list):
        key_points = [p for p in (text_value(x) for x in raw_points) if p]
    if not key_points:
        raise ValueError("the lesson has no key points")

    raw_examples = data.get("examples")
    examples: List[Dict[str, str]] = []
    if isinstance(raw_examples, list):
        for item in raw_examples:
            if not isinstance(item, dict):
                continue
            sentence = text_value(item.get("sentence"))
            translation = text_value(item.get("translation"))
            if sentence and translation:
                examples.append({"sentence": sentence, "translation": translation})
    if len(examples) < 3:
        raise ValueError("the lesson has fewer than 3 complete examples")

    return {
        "title": title,
        "introduction": introduction,
        "grammar_explanation": grammar,
        "key_points": key_points,
        "examples": examples,
        "practice_tip": text_value(data.get("practice_tip")),
    }


def generate_lesson(
    language: str,
    level: str,
    topic: str = "",
    avoid_titles: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Create one short lesson for the chosen language and level."""
    topic = (topic or "").strip()
    topic_line = (
        f"Lesson topic requested by the learner: {topic}"
        if topic
        else "Choose one useful grammar or sentence-structure point that suits this level."
    )
    avoid_line = ""
    if avoid_titles:
        avoid_line = "Do not repeat these earlier lesson titles: " + "; ".join(avoid_titles) + "\n"

    prompt = (
        f"Create ONE short {level} lesson for a learner studying {language}.\n"
        f"Difficulty: {describe_level(level)}\n"
        f"{topic_line}\n"
        f"{avoid_line}"
        "Explain the grammar and sentence structure in simple English that a "
        "newcomer to the language can follow. Give 3 to 5 examples.\n"
        f"{translation_note(language)}\n"
        "Reply with JSON in exactly this shape:\n"
        f"{LESSON_SHAPE}"
    )
    return generate_validated(prompt, validate_lesson)
