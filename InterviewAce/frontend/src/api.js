// Copy to your React project as src/api.js
const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, body, signal) {
  const upload = body instanceof FormData;
  const res = await fetch(`${BASE}${path}`, {
    signal,
    ...(body && {
      method: "POST",
      // For uploads the browser must set Content-Type itself.
      headers: upload ? undefined : { "Content-Type": "application/json" },
      body: upload ? body : JSON.stringify(body),
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    // FastAPI sends a string for our errors and a list for validation errors.
    const message = Array.isArray(data.detail)
      ? data.detail.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join(", ")
      : data.detail;
    throw new Error(message || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  status: () => request("/api/status"),
  roles: () => request("/api/roles"),
  start: (details) => request("/api/interview/start", details),
  question: (session_id) => request("/api/interview/question", { session_id }),
  answer: (session_id, question_id, answer, extras) =>
    request("/api/interview/answer", { session_id, question_id, answer, ...extras }),
  uploadResume: (session_id, file) => {
    const form = new FormData();
    form.append("session_id", session_id);
    form.append("file", file);
    return request("/api/interview/resume", form);
  },
  end: (session_id) => request("/api/interview/end", { session_id }),
  history: (email) =>
    request("/api/interview/history" + (email ? `?email=${encodeURIComponent(email)}` : "")),
  report: (session_id) => request(`/api/interview/report/${session_id}`),
  analyzeFrame: (blob, signal) => {
    const form = new FormData();
    form.append("frame", blob, "frame.jpg");
    return request("/api/vision/analyze-frame", form, signal);
  },
};
