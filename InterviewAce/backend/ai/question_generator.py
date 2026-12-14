"""Chooses questions. To use an LLM later, replace next_question() and keep its return shape."""
import random

from ai.gemini_client import generate_question
from ai.question_bank import HR, TECHNICAL


def available_roles() -> list[str]:
    return list(TECHNICAL)


def normalize_role(role: str) -> str | None:
    return next((r for r in TECHNICAL if r.lower() == role.strip().lower()), None)


def next_question(session_id: str, role: str, difficulty: str, asked: list, resume: dict | None = None) -> dict:
    """`asked` is the list of earlier Question rows, in order.

    Pattern: main question, then its follow-up, alternating technical and HR.
    """
    # Same session id -> same shuffle, so the order is stable between requests.
    rng = random.Random(session_id)
    tech = rng.sample(TECHNICAL[role][difficulty], k=len(TECHNICAL[role][difficulty]))
    hr = rng.sample(HR[difficulty], k=len(HR[difficulty]))
    mains = [(entry, category)
             for pair in zip(tech, hr)
             for entry, category in zip(pair, ("technical", "hr"))]

    index, is_follow_up = divmod(len(asked), 2)
    (text, keywords, follow_text, follow_keywords), category = mains[index]
    previous = None
    if is_follow_up and asked[-1].answer_text:
        previous = (asked[-1].text, asked[-1].answer_text)
    base = {"text": follow_text if is_follow_up else text,
            "keywords": follow_keywords if is_follow_up else keywords, "source": "question_bank"}
    # Without Gemini, a resume still shapes the technical questions (HR questions stay as they are).
    if resume and resume.get("projects") and category == "technical":
        base = _resume_question(resume, index // 2, bool(is_follow_up))
    generated = generate_question(role, difficulty, category, [q.text for q in asked], previous, resume)
    return {
        **base,
        **(generated or {}),
        "category": category,
        "is_follow_up": bool(is_follow_up),
        "source": "gemini" if generated else base["source"],
    }


def _resume_question(resume: dict, number: int, follow_up: bool) -> dict:
    """Template question about one of the candidate's own projects."""
    project = resume["projects"][number % len(resume["projects"])]
    title = project.split(":", 1)[0].strip()
    skills = [s.lower() for s in resume.get("skills", [])[:5]]
    if follow_up:
        return {"text": f"What was the hardest technical problem in your project \"{title}\", and how did you solve it?",
                "keywords": ["problem|challenge|issue", "solution|solve|fix", "learn|result|outcome", "tested|testing"],
                "source": "resume"}
    return {"text": f"You mention the project \"{title}\" on your resume. What was your role, "
                    "which technologies did you use and why?",
            "keywords": ["role|responsible|i built|i developed", "technology|tool|framework"] + skills[:3],
            "source": "resume"}
