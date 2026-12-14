"""Business logic for an interview."""
import uuid

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ai.answer_analyzer import analyze_answer
from ai.delivery import vision_summary, voice_summary
from ai.question_generator import available_roles, next_question, normalize_role
from ai.resume_parser import ResumeError, parse_resume
from models import InterviewSession, Question, QuestionSource, Resume, utc_now
from services.report_service import build_report, question_dict


def get_session(db: Session, session_id: str, must_be_active=False) -> InterviewSession:
    session = db.get(InterviewSession, session_id)
    if session is None:
        raise HTTPException(404, "Interview session not found.")
    if must_be_active and session.status != "active":
        raise HTTPException(409, "This interview has already ended.")
    return session


def start_interview(db: Session, data) -> InterviewSession:
    role = normalize_role(data.job_role)
    if role is None:
        raise HTTPException(400, f"Unsupported job role. Choose one of: {', '.join(available_roles())}")
    session = InterviewSession(
        id=str(uuid.uuid4()), candidate_name=data.candidate_name, email=data.email,
        job_role=role, difficulty=data.difficulty, num_questions=data.num_questions,
    )
    db.add(session)
    db.commit()
    return session


def save_resume(db: Session, session_id: str, filename: str, data: bytes) -> dict:
    session = get_session(db, session_id, must_be_active=True)
    if session.questions:
        raise HTTPException(409, "Upload the resume before the first question.")
    try:
        parsed, source = parse_resume(filename, data)
    except ResumeError as error:
        raise HTTPException(400, str(error))
    row = db.get(Resume, session_id)
    if row is None:
        db.add(Resume(session_id=session_id, filename=filename[:200], source=source, data=parsed))
    else:  # uploading again replaces the earlier resume
        row.filename, row.source, row.data = filename[:200], source, parsed
    db.commit()
    return {"session_id": session_id, "filename": filename[:200], "source": source, "resume": parsed}


def get_question(db: Session, session_id: str) -> dict:
    session = get_session(db, session_id, must_be_active=True)
    # An unanswered question is returned again (safe to call twice).
    row = next((q for q in session.questions if q.answer_text is None), None)

    if row is None and len(session.questions) < session.num_questions:
        stored = db.get(Resume, session.id)
        data = next_question(session.id, session.job_role, session.difficulty, session.questions,
                             stored.data if stored else None)
        source = data.pop("source")
        row = Question(session_id=session.id, number=len(session.questions) + 1, **data)
        db.add(row)
        try:
            db.flush()
            db.add(QuestionSource(question_id=row.id, source=source))
            db.commit()
        except IntegrityError:  # another request created it first
            db.rollback()
            return get_question(db, session_id)

    origin = db.get(QuestionSource, row.id) if row else None
    return {
        "session_id": session_id,
        "source": origin.source if origin else None,
        "completed": row is None,
        "total_questions": session.num_questions,
        "question": question_dict(row) if row else None,
    }


def submit_answer(db: Session, data) -> dict:
    get_session(db, data.session_id, must_be_active=True)
    row = db.scalar(select(Question).where(
        Question.id == data.question_id, Question.session_id == data.session_id))
    if row is None:
        raise HTTPException(404, "Question not found in this session.")

    analysis = analyze_answer(row.text, row.keywords, data.answer)
    analysis["voice"] = voice_summary(data.voice.model_dump()) if data.voice else None
    analysis["vision"] = vision_summary(data.vision.model_dump()) if data.vision else None
    # Only saves if still unanswered, so a double click cannot overwrite the answer.
    result = db.execute(
        update(Question)
        .where(Question.id == row.id, Question.answer_text.is_(None))
        .values(answer_text=data.answer, analysis=analysis, answered_at=utc_now()))
    if result.rowcount == 0:
        raise HTTPException(409, "This question has already been answered.")
    db.commit()
    return {"session_id": data.session_id, "question_id": row.id, "analysis": analysis}


def end_interview(db: Session, session_id: str) -> dict:
    session = get_session(db, session_id)
    if session.status == "completed":  # calling end twice returns the same report
        return session.report
    session.ended_at = utc_now()
    session.report = build_report(session, session.ended_at)
    session.status = "completed"
    db.commit()
    return session.report


def get_report(db: Session, session_id: str) -> dict:
    session = get_session(db, session_id)
    if session.report is None:
        raise HTTPException(409, "End the interview before requesting its report.")
    return session.report


def get_history(db: Session, email: str | None) -> dict:
    query = select(InterviewSession).order_by(InterviewSession.created_at.desc())
    if email:
        query = query.where(func.lower(InterviewSession.email) == email.strip().lower())
    items = [{
        "session_id": s.id, "candidate_name": s.candidate_name, "email": s.email,
        "job_role": s.job_role, "difficulty": s.difficulty, "status": s.status,
        "overall_score": s.report["overall_score"] if s.report else None,
        "created_at": s.created_at, "ended_at": s.ended_at,
    } for s in db.scalars(query)]
    return {"total": len(items), "sessions": items}
