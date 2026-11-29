"""
quiz.py
-------
Creates the 5-question multiple-choice quiz and calculates the score.

Connections:
  * uses ai_engine.py to ask Groq for the questions
  * is used by app.py (the "Practice Quiz" page)
  * the final score is saved by progress.py (called from app.py)
"""

import random
from typing import Any, Dict, List, Optional

from ai_engine import (
    describe_level,
    generate_validated,
    text_value,
    translation_note,
)

QUESTION_COUNT = 5

QUIZ_SHAPE = """{
  "questions": [
    {
      "question": "the question text",
      "options": ["option 1", "option 2", "option 3", "option 4"],
      "answer": "the correct option, copied exactly from the options list",
      "explanation": "1-2 simple sentences explaining why this answer is correct"
    }
  ]
}"""


def build_prompt(language: str, level: str) -> str:
    """The instructions we send to the AI for a quiz."""
    return (
        f"Create exactly {QUESTION_COUNT} multiple-choice questions for a learner "
        f"studying {language} at the {level} level.\n"
        f"Difficulty: {describe_level(level)}\n"
        "Mix vocabulary, grammar and sentence-meaning questions.\n"
        "Rules: every question has exactly 4 options and exactly ONE correct option. "
        "The wrong options must be believable but clearly wrong. "
        "Do not put letters like A) or B) in front of options. "
        "The 'answer' value must be identical to one of the options.\n"
        f"{translation_note(language)} Write explanations in simple English.\n"
        "Reply with JSON in exactly this shape:\n"
        f"{QUIZ_SHAPE}"
    )


def validate_quiz(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Check the AI answer. Returns clean questions or raises ValueError."""
    items = data.get("questions")
    if not isinstance(items, list):
        raise ValueError("the answer has no 'questions' list")

    cleaned: List[Dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        question = text_value(item.get("question"))
        explanation = text_value(item.get("explanation"))
        answer = text_value(item.get("answer"))
        raw_options = item.get("options")
        if not (question and explanation and answer and isinstance(raw_options, list)):
            continue

        options = [text_value(o) for o in raw_options]
        if len(options) != 4 or any(not o for o in options):
            continue
        if len({o.lower() for o in options}) != 4:  # options must all be different
            continue

        matches = [o for o in options if o.lower() == answer.lower()]
        # Some models answer with a letter such as "B". Accept that too.
        if not matches and len(answer) == 1 and answer.upper() in "ABCD":
            matches = [options[ord(answer.upper()) - ord("A")]]
        if len(matches) != 1:  # exactly one correct answer is required
            continue

        correct = matches[0]
        random.shuffle(options)  # so the right answer is not always in the same place
        cleaned.append(
            {
                "question": question,
                "options": options,
                "answer": correct,
                "explanation": explanation,
            }
        )

    if len(cleaned) < QUESTION_COUNT:
        raise ValueError(
            f"expected {QUESTION_COUNT} valid questions but got {len(cleaned)}"
        )
    return cleaned[:QUESTION_COUNT]


def generate_quiz(language: str, level: str) -> List[Dict[str, Any]]:
    """Ask the AI for 5 questions and return them after checking."""
    return generate_validated(build_prompt(language, level), validate_quiz)


def score_quiz(
    questions: List[Dict[str, Any]], selected_answers: List[Optional[str]]
) -> Dict[str, Any]:
    """
    Compare the learner's choices with the correct answers.

    Returns the score, the percentage and a detailed result for every question.
    """
    if len(selected_answers) != len(questions):
        raise ValueError("The number of answers does not match the number of questions.")

    results = []
    score = 0
    for question, selected in zip(questions, selected_answers):
        is_correct = selected == question["answer"]
        if is_correct:
            score += 1
        results.append(
            {
                "question": question["question"],
                "selected": selected,
                "correct_answer": question["answer"],
                "is_correct": is_correct,
                "explanation": question["explanation"],
            }
        )

    total = len(questions)
    percentage = round(score / total * 100) if total else 0
    return {"score": score, "total": total, "percentage": percentage, "results": results}


def feedback_message(percentage: int) -> str:
    """A short encouraging message for the result screen."""
    if percentage == 100:
        return "Perfect score! Try the next level when you are ready."
    if percentage >= 80:
        return "Great work! You are building strong skills."
    if percentage >= 60:
        return "Good effort. Review the explanations and try another quiz."
    return "Keep going. Read the explanations below and try again."
