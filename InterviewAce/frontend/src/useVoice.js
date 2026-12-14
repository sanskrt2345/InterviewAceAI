import { useEffect, useRef, useState } from "react";

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;

// Speech-to-text (browser) plus simple measurements from the microphone.
export function useVoice(onText) {
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState("");
  const session = useRef(null);
  const totals = useRef({ ms: 0, words: 0, pauses: 0, samples: 0, silent: 0 });

  const stop = () => {
    const s = session.current;
    if (!s) return;
    session.current = null;
    clearInterval(s.timer);
    totals.current.ms += Date.now() - s.started;
    s.recognition.stop(); // the last words arrive just before onend
    s.media.getTracks().forEach((t) => t.stop());
    s.audio.close();
  };

  const start = async () => {
    setError("");
    window.speechSynthesis?.cancel(); // so the mic does not hear the avatar
    let media;
    try { media = await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch { return setError("Microphone not available. Allow access, or type your answer."); }

    const audio = new AudioContext();
    const analyser = audio.createAnalyser();
    audio.createMediaStreamSource(media).connect(analyser);
    const data = new Float32Array(analyser.fftSize);
    let quiet = 0;
    const timer = setInterval(() => { // every 100 ms
      analyser.getFloatTimeDomainData(data);
      const loudness = Math.sqrt(data.reduce((sum, v) => sum + v * v, 0) / data.length);
      totals.current.samples += 1;
      if (loudness < 0.02) {
        totals.current.silent += 1;
        if (++quiet === 20) totals.current.pauses += 1; // 2 seconds of silence
      } else quiet = 0;
    }, 100);

    const recognition = new Recognition();
    recognition.lang = "en-IN";
    recognition.continuous = true;
    recognition.onresult = (event) => {
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const words = event.results[i][0].transcript.trim();
        if (event.results[i].isFinal && words) {
          totals.current.words += words.split(/\s+/).length;
          onText(words);
        }
      }
    };
    recognition.onerror = (e) => {
      if (e.error === "no-speech" || e.error === "aborted") return;
      setError(`Speech recognition stopped (${e.error}). You can type instead.`);
      stop();
    };
    recognition.onend = () => {
      // Chrome ends after a silence, so restart while still recording.
      if (session.current?.recognition === recognition) recognition.start();
      else setRecording(false);
    };
    session.current = { recognition, media, audio, timer, started: Date.now() };
    recognition.start();
    setRecording(true);
  };

  useEffect(() => stop, []);

  const reset = () => { totals.current = { ms: 0, words: 0, pauses: 0, samples: 0, silent: 0 }; };
  const stats = () => {
    const t = totals.current;
    if (!t.words || t.ms < 1000) return null;
    return {
      duration_seconds: Math.round(t.ms / 100) / 10,
      spoken_words: t.words,
      long_pauses: t.pauses,
      silence_percent: Math.round((100 * t.silent) / Math.max(1, t.samples)),
    };
  };
  return { supported: !!Recognition, recording, error, start, stop, reset, stats };
}
