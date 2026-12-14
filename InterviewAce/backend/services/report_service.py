"""Builds the final report from the stored answers."""
from ai.delivery import vision_summary
from ai.video_analyzer import analyze_video
from models import InterviewSession

LABELS = {
    "relevance": "Answer relevance", "clarity": "Clarity", "communication": "Communication",
    "keyword_match": "Coverage of key concepts", "length": "Answer length",
    "quality": "Use of examples and reasoning",
}


def question_dict(row) -> dict:
    return {"question_id": row.id, "number": row.number, "text": row.text,
            "category": row.category, "is_follow_up": row.is_follow_up}


def build_report(session: InterviewSession, ended_at: str) -> dict:
    answered = [q for q in session.questions if q.analysis]
    averages = None
    strengths, weaknesses, suggestions = [], [], []

    if answered:
        averages = {
            key: round(sum(q.analysis["scores"][key] for q in answered) / len(answered))
            for key in answered[0].analysis["scores"]
        }
        for key, label in LABELS.items():
            if averages[key] >= 70:
                strengths.append(f"{label} ({averages[key]}/100)")
            elif averages[key] < 50:
                weaknesses.append(f"{label} ({averages[key]}/100)")
        # Unique suggestions, keeping their first-seen order.
        suggestions = list(dict.fromkeys(
            s for q in answered for s in q.analysis["suggestions"]))[:8]
    else:
        suggestions = ["Answer at least one question to receive a score."]

    seen = [q.analysis["vision"] for q in answered if q.analysis.get("vision")]
    keys = ["frames", "face_frames", "forward_frames", "shoulder_frames",
            "aligned_frames", "multiple_face_frames"]
    camera = vision_summary({k: sum(v[k] for v in seen) for k in keys}) if seen else None

    return {
        "session_id": session.id,
        "candidate": {"name": session.candidate_name, "email": session.email},
        "job_role": session.job_role,
        "difficulty": session.difficulty,
        "created_at": session.created_at,
        "ended_at": ended_at,
        "questions_asked": len(session.questions),
        "questions_planned": session.num_questions,
        "questions_answered": len(answered),
        "average_scores": averages,
        "overall_score": averages["overall"] if averages else None,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
        "confidence_analysis": analyze_video(),
        "camera_summary": camera,
        "questions": [
            {**question_dict(q), "answer": q.answer_text, "analysis": q.analysis}
            for q in session.questions
        ],
    }
