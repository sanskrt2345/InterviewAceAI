"""Resume upload test.  Run from backend/:  python -m tests.test_resume
Needs: pip install httpx.  Without a Gemini key it checks the basic parser path.
Adds one test interview to the database."""
from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

RESUME_LINES = [
    "Asha Patil", "Education", "B.E. Computer Engineering, Pune University, 2026",
    "Skills", "Python, FastAPI, SQL, React", "Projects",
    "InterviewAce AI: mock interview app using FastAPI and React",
    "Sales Dashboard: charts in Python and Pandas", "Experience",
    "Python intern, Acme Pvt Ltd, 3 months", "Certifications", "Python for Everybody, Coursera",
]


def make_docx() -> bytes:
    doc = Document()
    for line in RESUME_LINES:
        doc.add_paragraph(line)
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def start() -> str:
    body = {"candidate_name": "Asha Patil", "email": "asha@example.com",
            "job_role": "Python Developer", "difficulty": "Beginner", "num_questions": 4}
    return client.post("/api/interview/start", json=body).json()["session_id"]


def upload(sid, name, data, kind="application/octet-stream"):
    return client.post("/api/interview/resume", data={"session_id": sid}, files={"file": (name, data, kind)})


def main():
    sid = start()
    response = upload(sid, "resume.docx", make_docx())
    assert response.status_code == 200, response.text
    resume = response.json()["resume"]
    assert "Python" in resume["skills"] and "FastAPI" in resume["skills"], resume
    assert resume["projects"][0].startswith("InterviewAce AI"), resume
    assert resume["certifications"] and resume["education"] and resume["experience"], resume
    assert resume["name"] == "Asha Patil", resume

    assert upload(sid, "resume.docx", make_docx()).status_code == 200  # replacing is allowed
    q1 = client.post("/api/interview/question", json={"session_id": sid}).json()
    assert q1["source"] in ("resume", "gemini"), q1
    if q1["source"] == "resume":
        assert "InterviewAce AI" in q1["question"]["text"], q1
    assert upload(sid, "resume.docx", make_docx()).status_code == 409  # too late after question 1

    sid2 = start()
    assert upload(sid2, "notes.txt", b"hello").status_code == 400
    assert upload(sid2, "fake.pdf", b"not really a pdf").status_code == 400
    assert upload(sid2, "empty.docx", b"PK" + b"0" * 20).status_code == 400
    assert upload(sid2, "big.pdf", b"%PDF" + b"0" * 2_100_000).status_code == 413
    assert upload("missing", "resume.docx", make_docx()).status_code == 404
    # an interview without a resume still uses the question bank
    q = client.post("/api/interview/question", json={"session_id": sid2}).json()
    assert q["source"] == "question_bank", q
    print("All resume checks passed.")


if __name__ == "__main__":
    main()
