"use client";

import { useState, useCallback } from "react";

type Sentence = {
  index: number;
  text: string;
  start: number;
  end: number;
  d1_score: number;
};

function HighlightedText({ text, sentences }: { text: string; sentences: Sentence[] }) {
  if (!sentences.length) return <>{text}</>;

  const flagged = new Set(
    sentences.filter((s) => s.d1_score > 0.03).map((s) => s.index)
  );

  const segments: { text: string; flagged: boolean }[] = [];
  let cursor = 0;

  for (const s of sentences) {
    if (s.start > cursor) {
      segments.push({ text: text.slice(cursor, s.start), flagged: false });
    }
    segments.push({ text: s.text, flagged: flagged.has(s.index) });
    cursor = s.end;
  }
  if (cursor < text.length) {
    segments.push({ text: text.slice(cursor), flagged: false });
  }

  return (
    <span>
      {segments.map((seg, i) =>
        seg.flagged ? (
          <span
            key={i}
            style={{
              background: "#fef2f2",
              borderBottom: "2px solid #ef4444",
              padding: "1px 0",
            }}
            title={`AI score: ${((sentences.find((s) => s.text === seg.text)?.d1_score ?? 0) * 100).toFixed(1)}%`}
          >
            {seg.text}
          </span>
        ) : (
          <span key={i}>{seg.text}</span>
        )
      )}
    </span>
  );
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // fallback
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }, [text]);

  return (
    <button
      onClick={handleCopy}
      style={{
        padding: "6px 14px",
        fontSize: "0.85rem",
        borderRadius: 6,
        border: "1px solid #ccc",
        background: copied ? "#dcfce7" : "#fff",
        cursor: "pointer",
        color: copied ? "#16a34a" : "#333",
      }}
    >
      {copied ? "Copied!" : "Copy"}
    </button>
  );
}

export default function Home() {
  const [text, setText] = useState("");
  const [sentences, setSentences] = useState<Sentence[]>([]);
  const [humanized, setHumanized] = useState("");
  const [detecting, setDetecting] = useState(false);
  const [humanizing, setHumanizing] = useState(false);
  const [error, setError] = useState("");

  const flaggedCount = sentences.filter((s) => s.d1_score > 0.03).length;

  const handleDetect = useCallback(async () => {
    if (!text.trim()) return;
    setDetecting(true);
    setError("");
    setHumanized("");
    setSentences([]);

    try {
      const res = await fetch("http://localhost:8000/detect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Detection failed");
      }
      const data = await res.json();
      setSentences(data.sentences);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setDetecting(false);
    }
  }, [text]);

  const flaggedIndices = sentences
    .filter((s) => s.d1_score > 0.03)
    .map((s) => s.index);

  const handleHumanize = useCallback(async () => {
    if (!text.trim()) return;
    setHumanizing(true);
    setError("");

    try {
      const res = await fetch("http://localhost:8000/humanize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, flagged_indices: flaggedIndices }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Humanization failed");
      }
      const data = await res.json();
      setHumanized(data.final_output);
      setSentences(data.sentences);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setHumanizing(false);
    }
  }, [text, flaggedIndices]);

  return (
    <main style={{ maxWidth: 900, margin: "40px auto", padding: "0 20px", fontFamily: "system-ui, sans-serif" }}>
      <h1 style={{ fontSize: "1.6rem", marginBottom: 4 }}>AI Detector &amp; Humanizer</h1>
      <p style={{ color: "#666", marginBottom: 24, fontSize: "0.9rem" }}>
        Paste text below. Detected AI-written parts are highlighted in red. Then humanize them.
      </p>

      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={10}
        placeholder="Paste your text here..."
        style={{ width: "100%", padding: 12, fontSize: "1rem", borderRadius: 8, border: "1px solid #ccc", resize: "vertical", boxSizing: "border-box" }}
      />

      <div style={{ marginTop: 12, display: "flex", gap: 10, flexWrap: "wrap" }}>
        <button
          onClick={handleDetect}
          disabled={detecting || !text.trim()}
          style={{
            padding: "10px 24px",
            fontSize: "1rem",
            borderRadius: 6,
            border: "none",
            background: detecting ? "#999" : "#2563eb",
            color: "#fff",
            cursor: detecting ? "not-allowed" : "pointer",
          }}
        >
          {detecting ? "Detecting..." : "Detect AI"}
        </button>

        <button
          onClick={handleHumanize}
          disabled={humanizing || !text.trim() || flaggedIndices.length === 0}
          style={{
            padding: "10px 24px",
            fontSize: "1rem",
            borderRadius: 6,
            border: "none",
            background: humanizing || flaggedIndices.length === 0 ? "#999" : "#16a34a",
            color: "#fff",
            cursor: humanizing || flaggedIndices.length === 0 ? "not-allowed" : "pointer",
          }}
        >
          {humanizing ? "Humanizing..." : "Humanize"}
        </button>
      </div>

      {error && (
        <div style={{ marginTop: 16, padding: 12, background: "#fef2f2", color: "#b91c1c", borderRadius: 6, border: "1px solid #fca5a5" }}>
          {error}
        </div>
      )}

      {sentences.length > 0 && (
        <div style={{ marginTop: 24 }}>
          <h2 style={{ fontSize: "1.1rem", marginBottom: 4 }}>
            Detection Results
            {flaggedCount > 0 ? (
              <span style={{ color: "#b91c1c", marginLeft: 8, fontWeight: 600, fontSize: "0.9rem" }}>
                {flaggedCount} of {sentences.length} sentences flagged as AI
              </span>
            ) : (
              <span style={{ color: "#16a34a", marginLeft: 8, fontWeight: 600, fontSize: "0.9rem" }}>
                No AI detected
              </span>
            )}
          </h2>
          <p style={{ fontSize: "0.8rem", color: "#888", marginBottom: 8 }}>
            Hover highlighted text to see the AI score.
          </p>
          <div
            style={{
              padding: 12,
              background: "#fafafa",
              border: "1px solid #e5e7eb",
              borderRadius: 6,
              lineHeight: 1.8,
              fontSize: "0.95rem",
              whiteSpace: "pre-wrap",
            }}
          >
            <HighlightedText text={text} sentences={sentences} />
          </div>
        </div>
      )}

      {humanized && (
        <div style={{ marginTop: 24 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
            <h2 style={{ fontSize: "1.1rem", margin: 0 }}>Humanized Output</h2>
            <CopyButton text={humanized} />
          </div>
          <div
            style={{
              padding: 12,
              background: "#f0fdf4",
              border: "1px solid #86efac",
              borderRadius: 6,
              whiteSpace: "pre-wrap",
              lineHeight: 1.8,
              fontSize: "0.95rem",
            }}
          >
            {humanized}
          </div>
        </div>
      )}
    </main>
  );
}
