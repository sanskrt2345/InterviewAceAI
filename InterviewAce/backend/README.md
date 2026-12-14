# InterviewAce AI: Backend

## 1. Files

| File | Purpose |
|---|---|
| `main.py` | Creates the app, database tables and CORS settings |
| `database.py` | SQLite connection (`interviewace.db` is created automatically) |
| `models.py` | Tables: `sessions` (candidate, report, dates) and `questions` (question, answer, scores) |
| `schemas.py` | Request and response validation |
| `routes/interview.py` | API endpoints |
| `services/interview_service.py` | Start, question, answer, end, history logic |
| `services/report_service.py` | Averages, strengths, weaknesses, suggestions |
| `ai/question_bank.py` | Questions, keywords and follow-ups |
| `ai/question_generator.py` | Picks the next question (swap in an LLM here) |
| `ai/answer_analyzer.py` | Scoring logic |
| `ai/video_analyzer.py` | Placeholder for future video analysis |
| `tests/test_api.py` | Checks all endpoints |
| `*/__init__.py` | Empty files that mark folders as Python packages |
| `requirements.txt` | Packages to install |

## 2. Setup (Python 3.10 or newer)

Open a terminal in the `backend` folder.

    python -m venv venv

Activate it:

    venv\Scripts\activate           (Windows Command Prompt)
    .\venv\Scripts\Activate.ps1     (Windows PowerShell)
    source venv/bin/activate        (macOS / Linux)

If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

    pip install -r requirements.txt
    uvicorn main:app --reload

The server runs at http://localhost:8000.

Optional test: `pip install httpx`, then `python -m tests.test_api`.

## 3. Testing in Swagger

Open http://localhost:8000/docs. For each endpoint click **Try it out**, edit the JSON, click **Execute**.
Order: start, question, answer, repeat question and answer, end, report, history.

## 4. Sample requests and responses

**GET /** returns `{"message": "Welcome to the InterviewAce AI backend.", "docs": "/docs"}`

**GET /api/status** returns `{"status": "ok", "message": "Backend is connected."}`

**GET /api/roles** (extra, for your dropdown) returns
`{"roles": ["Python Developer","Frontend Developer","Backend Developer","Data Analyst","AI/ML Engineer"]}`

**POST /api/interview/start**

```json
{"candidate_name": "Asha Patil", "email": "asha@example.com",
 "job_role": "Python Developer", "difficulty": "Beginner", "num_questions": 3}
```
```json
{"session_id": "a2d360bb-...", "candidate_name": "Asha Patil", "job_role": "Python Developer",
 "difficulty": "Beginner", "num_questions": 3, "created_at": "2026-12-13T14:37:05+00:00"}
```

**POST /api/interview/question**

```json
{"session_id": "a2d360bb-..."}
```
```json
{"session_id": "a2d360bb-...", "completed": false, "total_questions": 3,
 "question": {"question_id": 1, "number": 1, "category": "technical", "is_follow_up": false,
   "text": "What is the difference between a list and a tuple in Python?"}}
```
When all questions are answered: `"completed": true, "question": null`.
Calling it again before answering returns the same question.

**POST /api/interview/answer**

```json
{"session_id": "a2d360bb-...", "question_id": 1,
 "answer": "A list is mutable, so I can change it, but a tuple is immutable. For example, I use a tuple for coordinates because they should stay fixed."}
```
```json
{"session_id": "a2d360bb-...", "question_id": 1, "analysis": {
  "scores": {"relevance": 100, "clarity": 100, "communication": 87, "keyword_match": 100,
             "length": 68, "quality": 79, "overall": 92},
  "word_count": 27,
  "matched_keywords": ["mutable", "immutable", "list", "tuple"],
  "missing_keywords": ["performance"],
  "positive_feedback": ["Your answer stays on topic and covers key ideas.",
    "Your answer is clear and easy to follow.", "You supported your point with an example."],
  "suggestions": ["Add more detail; aim for 40 to 150 words."]}}
```

**POST /api/interview/end** takes `{"session_id": "a2d360bb-..."}` and returns the report:

```json
{"session_id": "a2d360bb-...", "candidate": {"name": "Asha Patil", "email": "asha@example.com"},
 "job_role": "Python Developer", "difficulty": "Beginner",
 "created_at": "...", "ended_at": "...",
 "questions_asked": 1, "questions_planned": 3, "questions_answered": 1,
 "average_scores": {"relevance": 100, "...": "..."}, "overall_score": 92,
 "strengths": ["Answer relevance (100/100)", "..."], "weaknesses": [],
 "suggestions": ["Add more detail; aim for 40 to 150 words."],
 "confidence_analysis": {"status": "not_implemented", "confidence_score": null, "message": "..."},
 "questions": [{"question_id": 1, "number": 1, "text": "...", "category": "technical",
                "is_follow_up": false, "answer": "...", "analysis": {"...": "..."}}]}
```

**GET /api/interview/report/{session_id}** returns the same report.

**GET /api/interview/history** (optional `?email=asha@example.com`)

```json
{"total": 1, "sessions": [{"session_id": "a2d360bb-...", "candidate_name": "Asha Patil",
  "email": "asha@example.com", "job_role": "Python Developer", "difficulty": "Beginner",
  "status": "completed", "overall_score": 92, "created_at": "...", "ended_at": "..."}]}
```

Errors look like `{"detail": "..."}`: 400 unsupported role, 404 not found,
409 wrong state (e.g. answered twice), 422 invalid input.

## 5. Connecting React

1. Copy `react/api.js` to `src/api.js`.
2. Run the backend (port 8000) and `npm run dev` (port 5173) in two terminals.
3. Use it:

```jsx
import { useState } from "react";
import { api } from "./api";

export default function Interview() {
  const [sid, setSid] = useState(null);
  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const run = (fn) => async () => {
    try { setError(""); await fn(); } catch (e) { setError(e.message); }
  };
  const next = async (id) => {
    const data = await api.question(id);
    setAnswer("");
    if (data.completed) { setQuestion(null); setResult(await api.end(id)); }
    else { setQuestion(data.question); setResult(null); }
  };
  const start = run(async () => {
    const s = await api.start({ candidate_name: "Asha Patil", email: "asha@example.com",
      job_role: "Python Developer", difficulty: "Beginner", num_questions: 5 });
    setSid(s.session_id);
    await next(s.session_id);
  });
  const submit = run(async () => {
    setResult((await api.answer(sid, question.question_id, answer)).analysis);
    setQuestion(null);
  });

  return (
    <div>
      <button onClick={start}>Start</button>
      {error && <p>{error}</p>}
      {question && (<>
        <h3>{question.text}</h3>
        <textarea value={answer} onChange={(e) => setAnswer(e.target.value)} />
        <button onClick={submit} disabled={!answer.trim()}>Submit</button>
      </>)}
      {!question && sid && <button onClick={run(() => next(sid))}>Next</button>}
      {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
    </div>
  );
}
```

Webcam (preview only, nothing is sent to the backend):

```js
const stream = await navigator.mediaDevices.getUserMedia({ video: true });
videoRef.current.srcObject = stream;   // <video ref={videoRef} autoPlay muted playsInline />
// when finished: stream.getTracks().forEach((t) => t.stop());
```

## 6. How scoring works (for your project report)

This is rule-based NLP. No model is trained.

| Score | Rule |
|---|---|
| keyword_match | Share of expected concepts found (70% coverage = 100), with simple stemming |
| relevance | 75% keyword match + 25% TF-IDF cosine similarity with the question and keywords |
| length | Ideal is 40 to 150 words |
| clarity | Penalises long sentences, filler words, repetition and very short answers |
| communication | 60% clarity + 40% length |
| quality | Rewards examples and linking words such as "because" |
| overall | 50% relevance + 30% communication + 20% quality; capped at 35 if relevance is below 20 |

## 7. Limitations

- It cannot tell whether an answer is factually correct. A wrong answer with the right keywords can score well.
- Correct answers in unexpected wording can score low, especially for HR questions.
- Communication is judged from text only, not voice or tone.
- There is no login, so anyone who can reach the server can read all history. Keep it local.
