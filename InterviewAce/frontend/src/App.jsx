import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import Avatar from "./Avatar.jsx";
import { useVoice } from "./useVoice";

export default function App() {
  const [view, setView] = useState("setup");
  const [session, setSession] = useState(null);
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Runs an API action with shared loading and error handling.
  async function run(action) {
    setBusy(true);
    setError("");
    try { await action(); }
    catch (e) {
      setError(e instanceof TypeError ? "Cannot reach the backend. Start it on port 8000, then try again." : e.message);
    } finally { setBusy(false); }
  }

  const go = (next) => { setError(""); setView(next); };
  const showReport = (data) => { setReport(data); setSession(null); go("report"); };
  const shared = { run, busy };

  return (
    <div className="page">
      <header>
        <strong className="brand">InterviewAce AI</strong>
        <nav>
          <button className="link" onClick={() => go(session ? "interview" : "setup")}>
            {session ? "Current interview" : "New interview"}
          </button>
          <button className="link" onClick={() => go("history")}>History</button>
        </nav>
      </header>
      {error && <p className="error" role="alert">{error}</p>}
      <main>
        {view === "setup" && <Setup {...shared} onStart={(s) => { setSession(s); go("interview"); }} />}
        {/* Stays mounted while visiting History, so a typed answer is not lost. */}
        {session && (
          <div hidden={view !== "interview"}>
            <Interview key={session.session_id} {...shared} session={session} onEnd={showReport} />
          </div>
        )}
        {view === "report" && report && <Report report={report} />}
        {view === "history" && <History {...shared} onOpen={showReport} />}
      </main>
    </div>
  );
}

function Setup({ run, busy, onStart }) {
  const [roles, setRoles] = useState([]);
  const [form, setForm] = useState({ candidate_name: "", email: "", job_role: "", difficulty: "Beginner", num_questions: 5 });
  const [resumeFile, setResumeFile] = useState(null);

  const loadRoles = () => run(async () => {
    const data = await api.roles();
    setRoles(data.roles);
    setForm((f) => ({ ...f, job_role: f.job_role || data.roles[0] }));
  });
  useEffect(() => { loadRoles(); }, []);

  const field = (name) => ({ value: form[name], onChange: (e) => setForm({ ...form, [name]: e.target.value }) });
  const submit = (e) => {
    e.preventDefault();
    run(async () => {
      const started = await api.start({ ...form, num_questions: Number(form.num_questions) });
      if (resumeFile) {
        // A bad resume should not block the interview, so the problem is shown instead.
        try { started.resume = await api.uploadResume(started.session_id, resumeFile); }
        catch (err) { started.resumeError = err instanceof TypeError ? "Cannot reach the backend." : err.message; }
      }
      onStart(started);
    });
  };

  return (
    <section>
      <h1>Practise the interview before it counts.</h1>
      <p>Answer one question at a time and see what to improve.</p>
      <form className="panel" onSubmit={submit}>
        <label>Your name<input required minLength="2" {...field("candidate_name")} /></label>
        <label>Email<input required type="email" {...field("email")} /></label>
        <label>Job role
          <select required {...field("job_role")}>{roles.map((r) => <option key={r}>{r}</option>)}</select>
        </label>
        <label>Difficulty
          <select {...field("difficulty")}>
            <option>Beginner</option><option>Intermediate</option><option>Advanced</option>
          </select>
        </label>
        <label>Number of questions<input type="number" min="1" max="8" required {...field("num_questions")} /></label>
        <label>Resume (optional, PDF or DOCX, up to 2 MB)
          <input type="file" accept=".pdf,.docx" onChange={(e) => setResumeFile(e.target.files[0] || null)} />
          <small>Questions will use your projects and skills. If a Gemini key is set, resume text (without contact details) is sent to Google.</small>
        </label>
        {roles.length
          ? <button disabled={busy}>Start interview</button>
          : <button type="button" disabled={busy} onClick={loadRoles}>Reconnect</button>}
      </form>
    </section>
  );
}

function Interview({ session, run, busy, onEnd }) {
  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState("");
  const [analysis, setAnalysis] = useState(null);
  const id = session.session_id;
  const [source, setSource] = useState(null);
  const camera = useRef(null); // camera counts for the current answer
  const voice = useVoice((words) => setAnswer((a) => `${a} ${words}`.trim().slice(0, 5000)));

  const countFrame = (r) => {
    if (analysis) return;
    const c = (camera.current ||= { frames: 0, face_frames: 0, forward_frames: 0, shoulder_frames: 0, aligned_frames: 0, multiple_face_frames: 0 });
    c.frames += 1;
    if (r.face_count === 1) c.face_frames += 1;
    if (r.face_count > 1) c.multiple_face_frames += 1;
    if (r.head_direction === "forward") c.forward_frames += 1;
    if (r.posture_status === "shoulders_aligned") c.aligned_frames += 1;
    if (r.posture_status === "shoulders_aligned" || r.posture_status === "shoulders_tilted") c.shoulder_frames += 1;
  };

  const loadQuestion = () => run(async () => {
    const data = await api.question(id);
    if (data.completed) return onEnd(await api.end(id));
    setQuestion(data.question);
    setSource(data.source);
    camera.current = null;
    voice.reset();
    setAnswer("");
    setAnalysis(null);
  });
  useEffect(() => { loadQuestion(); }, []);

  const submit = () => run(async () => setAnalysis((await api.answer(id, question.question_id, answer,
    { voice: voice.stats(), vision: camera.current })).analysis));
  const end = () => { voice.stop(); return run(async () => onEnd(await api.end(id))); };

  if (!question) return <button onClick={loadQuestion} disabled={busy}>Load question</button>;
  const last = question.number === session.num_questions;

  return (
    <section>
      <p>Question {question.number} of {session.num_questions}, {question.is_follow_up ? "follow-up" : question.category === "hr" ? "HR" : "technical"}</p>
      {session.resume && (
        <small>Resume used ({session.resume.source === "gemini" ? "read by Gemini" : "basic reader"}): {session.resume.resume.skills.length} skills, {session.resume.resume.projects.length} projects found.</small>
      )}
      {session.resumeError && <p className="error">Resume not used: {session.resumeError}</p>}
      <h2 className="question">{question.text}</h2>
      <small>{source === "gemini" ? "Question generated by Gemini"
            : source === "resume" ? "Question based on your resume" : "Question from the built-in bank"}</small>
      <Avatar text={question.text} />
      <div className="room">
        <div>
          <textarea aria-label="Your answer" rows="8" maxLength="5000" placeholder="Type your answer here"
            value={answer} readOnly={!!analysis} onChange={(e) => setAnswer(e.target.value)} />
          <div className="actions">
            {!analysis && voice.supported && (
              <button className="link" onClick={voice.recording ? voice.stop : voice.start}>
                {voice.recording ? "Stop speaking" : "Answer by voice"}
              </button>
            )}
            {analysis
              ? <button onClick={last ? end : loadQuestion} disabled={busy}>{last ? "See report" : "Next question"}</button>
              : <button onClick={submit} disabled={busy || voice.recording || !answer.trim()}>Submit answer</button>}
            {!(analysis && last) && <button className="link" onClick={end} disabled={busy}>End interview</button>}
          </div>
        </div>
        <Camera onResult={countFrame} />
      </div>
      {voice.error && <p className="error">{voice.error}</p>}
      <small>{voice.supported ? "Voice typing uses your browser’s speech service, which may send audio online." : "Voice typing needs Chrome or Edge."}</small>
      {analysis && <Feedback analysis={analysis} />}
    </section>
  );
}

const CAPTURE_MS = 1500; // one frame every 1.5 seconds

const HEAD = { forward: "Facing forward", left: "Turned to your left", right: "Turned to your right", unknown: "Not available" };
const POSTURE = {
  shoulders_aligned: "Approximately aligned", shoulders_tilted: "Tilted",
  shoulders_not_visible: "Not visible", not_evaluated: "Not checked",
};
const CAMERA_ERRORS = {
  NotAllowedError: "Camera permission was denied. Allow it from the address bar, then try again.",
  NotFoundError: "No camera was found on this device.",
  NotReadableError: "The camera is being used by another app. Close it and try again.",
};

function Camera({ onResult }) {
  const video = useRef(null);
  const report = useRef(onResult);
  report.current = onResult; // always the latest, without restarting the camera
  const alive = useRef(true);
  const [stream, setStream] = useState(null);
  const [message, setMessage] = useState("");
  const [result, setResult] = useState(null);
  const [problem, setProblem] = useState("");
  const [seenFace, setSeenFace] = useState(false);

  useEffect(() => {
    alive.current = true;
    return () => { alive.current = false; };
  }, []);

  useEffect(() => {
    if (video.current) video.current.srcObject = stream;
    if (!stream) return;
    const canvas = document.createElement("canvas"); // never added to the page
    const controller = new AbortController();
    let timer;
    let active = true;

    // The next capture is scheduled only after this one finishes, so requests never pile up.
    async function capture() {
      const el = video.current;
      try {
        // Skip while the tab or the interview screen is hidden.
        if (el?.videoWidth && !document.hidden && el.offsetParent) {
          canvas.width = 640;
          canvas.height = Math.round((640 * el.videoHeight) / el.videoWidth);
          canvas.getContext("2d").drawImage(el, 0, 0, canvas.width, canvas.height);
          const blob = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.8));
          if (blob && active) {
            const data = await api.analyzeFrame(blob, controller.signal);
            if (!active) return;
            setResult(data);
            report.current(data);
            setProblem("");
            if (data.face_detected) setSeenFace(true);
          }
        }
      } catch (e) {
        if (!active) return;
        setResult(null); // never leave an old result on screen
        setProblem(e instanceof TypeError ? "Cannot reach the backend for analysis." : e.message);
      }
      if (active) timer = setTimeout(capture, CAPTURE_MS);
    }
    capture();

    const lost = () => { setStream(null); setMessage("The camera was disconnected."); };
    stream.getVideoTracks()[0].addEventListener("ended", lost);

    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
      stream.getTracks().forEach((t) => t.stop());
      setResult(null);
      setProblem("");
      setSeenFace(false);
    };
  }, [stream]);

  const toggle = async () => {
    setMessage("");
    if (stream) return setStream(null);
    if (!navigator.mediaDevices?.getUserMedia) return setMessage("Open the app on http://localhost:5173 to use the camera.");
    try {
      const media = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
      if (alive.current) setStream(media);
      else media.getTracks().forEach((t) => t.stop());
    } catch (e) {
      setMessage(CAMERA_ERRORS[e.name] || "The camera could not be started.");
    }
  };

  return (
    <aside>
      <video ref={video} autoPlay muted playsInline />
      <button className="link" onClick={toggle}>{stream ? "Turn camera off" : "Turn camera on"}</button>
      <small>{message || "While the camera is on, a frame is sent to the backend every few seconds. Frames are not saved."}</small>
      {stream && (
        <div aria-live="polite">
          {problem && <p className="error">{problem}</p>}
          {!problem && !result && <p>Analysing…</p>}
          {result && (
            <>
              <p>
                <b>Face:</b> {result.face_count === 0 ? (seenFace ? "You moved out of the frame" : "Not detected")
                  : result.face_count === 1 ? "1 face detected" : `${result.face_count} faces detected`}<br />
                <b>Head:</b> {HEAD[result.head_direction]}<br />
                <b>Shoulders:</b> {POSTURE[result.posture_status]}
                {result.shoulder_tilt_degrees !== null && ` (${result.shoulder_tilt_degrees}° tilt)`}
              </p>
              {result.observations.map((note) => <small key={note}>{note}</small>)}
            </>
          )}
        </div>
      )}
    </aside>
  );
}

function Scores({ scores }) {
  return (
    <div className="scores">
      {["overall", "relevance", "clarity", "communication"].map((key) => (
        <label key={key}>{key[0].toUpperCase() + key.slice(1)}: {scores[key]}/100
          <meter min="0" max="100" value={scores[key]} />
        </label>
      ))}
    </div>
  );
}

function CameraSummary({ data }) {
  if (!data) return null;
  const show = (v) => (v === null ? "not measured" : `${v}%`);
  return <p><b>Camera ({data.frames} frames):</b> face visible {show(data.face_visible_percent)}, facing forward {show(data.forward_percent)}, shoulders aligned {show(data.shoulders_aligned_percent)}.</p>;
}

function List({ title, items }) {
  if (!items.length) return null;
  return <><h3>{title}</h3><ul>{items.map((i) => <li key={i}>{i}</li>)}</ul></>;
}

function Feedback({ analysis }) {
  return (
    <div className="panel">
      <Scores scores={analysis.scores} />
      <List title="What went well" items={analysis.positive_feedback} />
      <List title="How to improve" items={analysis.suggestions} />
      {analysis.explanation && (
        <List title={`Why this score (SHAP, starting from ${analysis.explanation.baseline})`}
          items={Object.entries(analysis.explanation.contributions).map(([k, v]) => `${k}: ${v > 0 ? "+" : ""}${v}`)} />
      )}
      {analysis.voice && (
        <p><b>Voice:</b> {analysis.voice.words_per_minute} words per minute, {analysis.voice.long_pauses} long pauses, {analysis.voice.silence_percent}% silence. {analysis.voice.observations.join(" ")}</p>
      )}
      <CameraSummary data={analysis.vision} />
    </div>
  );
}

function Report({ report }) {
  return (
    <section>
      <h1>{report.candidate.name}’s interview report</h1>
      <p>{report.job_role}, {report.difficulty}. {new Date(report.created_at).toLocaleString()}. {report.questions_answered} of {report.questions_planned} questions answered.</p>
      <div className="panel">
        {report.average_scores ? <Scores scores={report.average_scores} /> : <p>No score, because no question was answered.</p>}
        <List title="Strengths" items={report.strengths} />
        <List title="Weaknesses" items={report.weaknesses} />
        <List title="Suggestions" items={report.suggestions} />
        <CameraSummary data={report.camera_summary} />
        <p>{report.confidence_analysis.message}</p>
      </div>
      {report.questions.map((q) => (
        <details key={q.question_id}>
          <summary>{q.number}. {q.text}</summary>
          <p>{q.answer || "Not answered."}</p>
          {q.analysis && <Feedback analysis={q.analysis} />}
        </details>
      ))}
    </section>
  );
}

function History({ run, busy, onOpen }) {
  const [items, setItems] = useState(null);
  useEffect(() => { run(async () => setItems((await api.history()).sessions)); }, []);

  return (
    <section>
      <h1>Past interviews</h1>
      {items?.length === 0 && <p>No interviews yet. Start one to see it here.</p>}
      {items?.map((s) => (
        <div className="row" key={s.session_id}>
          <span><b>{s.candidate_name}</b>, {s.job_role}, {s.difficulty}<br />{new Date(s.created_at).toLocaleString()}</span>
          {s.status === "completed"
            ? <button disabled={busy} onClick={() => run(async () => onOpen(await api.report(s.session_id)))}>
                View report{s.overall_score !== null && ` (${s.overall_score}/100)`}
              </button>
            : <span>Not finished</span>}
        </div>
      ))}
    </section>
  );
}
