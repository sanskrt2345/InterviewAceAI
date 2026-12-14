"""Request and response shapes (validated automatically by FastAPI)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

Difficulty = Literal["Beginner", "Intermediate", "Advanced"]


class Request(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class StartRequest(Request):
    candidate_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    job_role: str = Field(min_length=2, max_length=100)
    difficulty: Difficulty = "Beginner"
    num_questions: int = Field(default=5, ge=1, le=8)


class SessionRequest(Request):
    session_id: str = Field(min_length=1)


class VoiceStats(BaseModel):
    duration_seconds: float = Field(ge=1, le=3600)
    spoken_words: int = Field(ge=1, le=5000)
    long_pauses: int = Field(ge=0, le=1000)
    silence_percent: int = Field(ge=0, le=100)


class VisionStats(BaseModel):
    frames: int = Field(ge=1, le=10000)
    face_frames: int = Field(ge=0)
    forward_frames: int = Field(ge=0)
    shoulder_frames: int = Field(ge=0)
    aligned_frames: int = Field(ge=0)
    multiple_face_frames: int = Field(ge=0)

    @model_validator(mode="after")
    def check_counts(self):
        if (self.face_frames + self.multiple_face_frames > self.frames
                or self.forward_frames > self.face_frames
                or self.aligned_frames > self.shoulder_frames > self.frames
                or self.shoulder_frames > self.frames):
            raise ValueError("Frame counts are inconsistent.")
        return self


class AnswerRequest(SessionRequest):
    question_id: int
    answer: str = Field(min_length=1, max_length=5000)
    voice: VoiceStats | None = None
    vision: VisionStats | None = None


class StartResponse(BaseModel):
    session_id: str
    candidate_name: str
    job_role: str
    difficulty: Difficulty
    num_questions: int
    created_at: str


class QuestionOut(BaseModel):
    question_id: int
    number: int
    text: str
    category: str
    is_follow_up: bool


class QuestionResponse(BaseModel):
    session_id: str
    completed: bool
    total_questions: int
    source: str | None = None
    question: QuestionOut | None


class Scores(BaseModel):
    relevance: int
    clarity: int
    communication: int
    keyword_match: int
    length: int
    quality: int
    overall: int


class Analysis(BaseModel):
    scores: Scores
    word_count: int
    matched_keywords: list[str]
    missing_keywords: list[str]
    positive_feedback: list[str]
    suggestions: list[str]
    explanation: dict | None = None
    voice: dict | None = None
    vision: dict | None = None


class AnswerResponse(BaseModel):
    session_id: str
    question_id: int
    analysis: Analysis


class Candidate(BaseModel):
    name: str
    email: str


class ReportItem(QuestionOut):
    answer: str | None
    analysis: Analysis | None


class Report(BaseModel):
    session_id: str
    candidate: Candidate
    job_role: str
    difficulty: Difficulty
    created_at: str
    ended_at: str
    questions_asked: int
    questions_planned: int
    questions_answered: int
    average_scores: Scores | None
    overall_score: int | None
    strengths: list[str]
    weaknesses: list[str]
    suggestions: list[str]
    confidence_analysis: dict
    camera_summary: dict | None = None
    questions: list[ReportItem]


class HistoryItem(BaseModel):
    session_id: str
    candidate_name: str
    email: str
    job_role: str
    difficulty: str
    status: str
    overall_score: int | None
    created_at: str
    ended_at: str | None


class HistoryResponse(BaseModel):
    total: int
    sessions: list[HistoryItem]


class ResumeData(BaseModel):
    name: str = ""
    education: list[str] = []
    skills: list[str] = []
    projects: list[str] = []
    experience: list[str] = []
    certifications: list[str] = []


class ResumeResponse(BaseModel):
    session_id: str
    filename: str
    source: str
    resume: ResumeData
