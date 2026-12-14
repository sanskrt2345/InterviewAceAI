"""Smoke test of all endpoints.  Run from backend/:  python -m tests.test_api
Needs: pip install httpx.  Adds one test interview to the database."""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def main():
    assert client.get("/").status_code == 200
    assert client.get("/api/status").json()["status"] == "ok"

    body = {"candidate_name": "Asha Patil", "email": "asha@example.com",
            "job_role": "Python Developer", "difficulty": "Beginner", "num_questions": 8}
    start = client.post("/api/interview/start", json=body)
    assert start.status_code == 201, start.text
    sid = {"session_id": start.json()["session_id"]}

    assert client.get(f"/api/interview/report/{sid['session_id']}").status_code == 409

    seen = []
    while True:
        data = client.post("/api/interview/question", json=sid).json()
        if data["completed"]:
            break
        question = data["question"]
        seen.append(question["text"])
        payload = {**sid, "question_id": question["question_id"],
                   "answer": "A list is mutable, but a tuple is immutable. For example, "
                             "I use a tuple for fixed values because they should not change."}
        response = client.post("/api/interview/answer", json=payload)
        assert response.status_code == 200, response.text
        assert client.post("/api/interview/answer", json=payload).status_code == 409
    assert len(seen) == len(set(seen)) == 8

    report = client.post("/api/interview/end", json=sid)
    assert report.status_code == 200, report.text
    assert client.post("/api/interview/end", json=sid).json() == report.json()
    assert client.get(f"/api/interview/report/{sid['session_id']}").json() == report.json()
    assert client.get("/api/interview/history?email=ASHA@example.com").json()["total"] >= 1

    assert client.post("/api/interview/question", json=sid).status_code == 409
    assert client.post("/api/interview/question", json={"session_id": "x"}).status_code == 404
    assert client.post("/api/interview/start", json={**body, "job_role": "Chef"}).status_code == 400
    assert client.post("/api/interview/start", json={**body, "email": "bad"}).status_code == 422
    print("All endpoint checks passed.")


if __name__ == "__main__":
    main()
