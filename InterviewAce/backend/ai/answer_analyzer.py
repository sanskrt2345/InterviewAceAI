"""Explainable, rule-based answer scoring (basic NLP, not a trained AI model)."""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ai.explainer import explain

FILLERS = ["um", "uh", "umm", "basically", "actually", "you know", "i mean", "kind of", "sort of"]
EXAMPLES = ["for example", "for instance", "such as", "in my project", "in my experience"]
CONNECTORS = ["because", "therefore", "however", "first", "second", "finally", "so that", "whereas", "while"]


def stem(word: str) -> str:
    """Very small stemmer so that 'lists' matches 'list'."""
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word[:-1] if word.endswith("e") and len(word) > 3 else word


def normalize(text: str) -> str:
    words = re.findall(r"[a-z0-9@/]+", text.lower())
    return " " + " ".join(stem(w) for w in words) + " "


def count_phrases(phrases: list[str], text: str) -> int:
    padded = " " + " ".join(re.findall(r"[a-z']+", text.lower())) + " "
    return sum(padded.count(f" {p} ") for p in phrases)


def similarity(a: str, b: str) -> float:
    try:
        matrix = TfidfVectorizer(stop_words="english").fit_transform([a, b])
    except ValueError:  # no usable words
        return 0.0
    return float(cosine_similarity(matrix[0], matrix[1])[0][0])


def overall_score(relevance, communication, quality) -> float:
    overall = 0.5 * relevance + 0.3 * communication + 0.2 * quality
    # A fluent but off-topic answer should not score well.
    return min(overall, 35) if relevance < 20 else overall


def analyze_answer(question: str, keywords: list[str], answer: str) -> dict:
    words = re.findall(r"[A-Za-z0-9']+", answer)
    count = len(words)
    norm = normalize(answer)

    matched, missing = [], []
    for group in keywords:
        options = group.split("|")
        found = any(normalize(o) in norm for o in options)
        (matched if found else missing).append(options[0])

    # Keywords: covering 70% of the expected ideas earns full marks.
    keyword_score = min(100, len(matched) / len(keywords) / 0.7 * 100)
    reference = question + " " + " ".join(keywords).replace("|", " ")
    overlap = min(1.0, similarity(reference, answer) / 0.3)
    relevance = 0.75 * keyword_score + 25 * overlap

    # Length: 40 to 150 words is treated as ideal.
    if count < 40:
        length = count / 40 * 100
    else:
        length = max(50, 100 - max(0, count - 150) * 0.5)

    clarity = 100.0
    sentences = [s for s in re.split(r"[.!?]+(?:\s|$)", answer) if s.strip()]
    average = count / max(1, len(sentences))
    # Speech-to-text often has no punctuation, so only judge sentences if there is some.
    punctuated = bool(re.search(r"[.!?]", answer))
    if punctuated and average > 25:
        clarity -= min(30, (average - 25) * 2)
    filler_count = count_phrases(FILLERS, answer)
    clarity -= min(30, filler_count / max(1, count) * 300)
    unique = len({w.lower() for w in words}) / max(1, count)
    if count >= 20 and unique < 0.5:
        clarity -= (0.5 - unique) * 100
    clarity *= min(1.0, count / 15)  # very short answers cannot show clarity

    has_example = count_phrases(EXAMPLES, answer) > 0
    connectors = count_phrases(CONNECTORS, answer)
    quality = (50 + 25 * has_example + min(25, connectors * 12.5)) * min(1.0, count / 30)

    communication = 0.6 * clarity + 0.4 * length
    overall = overall_score(relevance, communication, quality)

    good, improve = [], []
    if relevance >= 70:
        good.append("Your answer stays on topic and covers key ideas.")
    else:
        improve.append("Address the question more directly.")
    if missing and keyword_score < 100:
        improve.append("Consider mentioning: " + ", ".join(missing[:3]) + ".")
    if count < 40:
        improve.append("Add more detail; aim for 40 to 150 words.")
    elif count > 150:
        improve.append("Be more concise; aim for under 150 words.")
    else:
        good.append("Your answer has a suitable length.")
    if clarity >= 75:
        good.append("Your answer is clear and easy to follow.")
    if filler_count:
        improve.append("Reduce filler words such as 'um' or 'basically'.")
    if punctuated and average > 25:
        improve.append("Use shorter sentences.")
    if has_example:
        good.append("You supported your point with an example.")
    else:
        improve.append("Include a concrete example.")
    if not good:
        good.append("You attempted the question. Build on this with more detail.")

    scores = {
        "relevance": relevance, "clarity": clarity, "communication": communication,
        "keyword_match": keyword_score, "length": length, "quality": quality, "overall": overall,
    }
    return {
        "scores": {k: round(v) for k, v in scores.items()},
        "word_count": count,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "positive_feedback": good,
        "suggestions": improve,
        "explanation": explain(overall_score, [relevance, communication, quality]),
    }
