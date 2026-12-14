"""API endpoints. Each one only validates input and calls a service."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

import schemas
from ai import video_analyzer
from ai.question_generator import available_roles
from database import get_db
from services import interview_service as service

router = APIRouter(prefix="/api", tags=["Interview"])
MAX_RESUME_BYTES = 2_000_000


@router.get("/status")
def status():
    return {"status": "ok", "message": "Backend is connected."}


@router.get("/roles")
def roles():
    return {"roles": available_roles()}


@router.post("/interview/start", response_model=schemas.StartResponse, status_code=201)
def start(data: schemas.StartRequest, db: Session = Depends(get_db)):
    s = service.start_interview(db, data)
    return {"session_id": s.id, "candidate_name": s.candidate_name, "job_role": s.job_role,
            "difficulty": s.difficulty, "num_questions": s.num_questions, "created_at": s.created_at}


@router.post("/interview/resume", response_model=schemas.ResumeResponse)
def resume(session_id: str = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Uploads a PDF or DOCX resume for a session that has not asked any question yet."""
    data = file.file.read(MAX_RESUME_BYTES + 1)
    if len(data) > MAX_RESUME_BYTES:
        raise HTTPException(413, "The resume must be 2 MB or smaller.")
    return service.save_resume(db, session_id, file.filename or "", data)


@router.post("/interview/question", response_model=schemas.QuestionResponse)
def question(data: schemas.SessionRequest, db: Session = Depends(get_db)):
    return service.get_question(db, data.session_id)


@router.post("/interview/answer", response_model=schemas.AnswerResponse)
def answer(data: schemas.AnswerRequest, db: Session = Depends(get_db)):
    return service.submit_answer(db, data)


@router.post("/interview/end", response_model=schemas.Report)
def end(data: schemas.SessionRequest, db: Session = Depends(get_db)):
    return service.end_interview(db, data.session_id)


@router.get("/interview/history", response_model=schemas.HistoryResponse)
def history(email: str | None = None, db: Session = Depends(get_db)):
    return service.get_history(db, email)


@router.get("/interview/report/{session_id}", response_model=schemas.Report)
def report(session_id: str, db: Session = Depends(get_db)):
    return service.get_report(db, session_id)


MAX_FRAME_BYTES = 1_000_000


@router.post("/vision/analyze-frame", tags=["Vision"])
def analyze_frame(frame: UploadFile = File(...)):
    """Analyses one webcam frame. Nothing is stored."""
    if frame.content_type not in ("image/jpeg", "image/png"):
        raise HTTPException(415, "Send a JPEG or PNG image.")
    data = frame.file.read(MAX_FRAME_BYTES + 1)
    if len(data) > MAX_FRAME_BYTES:
        raise HTTPException(413, "The frame must be 1 MB or smaller.")
    try:
        return video_analyzer.analyze_frame(data)
    except video_analyzer.InvalidImage as error:
        raise HTTPException(400, str(error))
    except video_analyzer.VisionUnavailable as error:
        raise HTTPException(503, str(error))
