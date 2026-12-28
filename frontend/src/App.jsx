import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";

// Deploy riêng: VITE_API_URL là địa chỉ backend. Không đặt thì gọi /api qua proxy của Vite (dev).
const API = (import.meta.env.VITE_API_URL || "/api").replace(/\/+$/, "");
const LIVE_KIND = { grade: "feedback", report: "report" };
// Backend báo mỗi node khi đã chạy XONG, nên việc đang chờ được suy ra từ node vừa xong.
const WAITING = {
  analyze: "Đang lập kế hoạch phỏng vấn", planner: "Đang chuẩn bị câu hỏi đầu tiên",
  grade: "Đang chuẩn bị phần tiếp theo", advance: "Đang chuẩn bị phần tiếp theo",
};

export default function App() {
  const [sid, setSid] = useState(null);
  return sid ? <Interview sid={sid} onReset={() => setSid(null)} /> : <Setup onStart={setSid} />;
}

/* ---------------- Thiết lập phiên ---------------- */
const FEATURES = [
  { title: "Hỏi sát CV và JD", text: "Câu hỏi kỹ thuật, dự án và hành vi", icon: "M7 3h7l4 4v14H6V4a1 1 0 0 1 1-1ZM14 3v4h4M9 12h6M9 16h4" },
  { title: "Chấm điểm từng câu", text: "Thang 1–5, kèm gợi ý trả lời tốt hơn", icon: "M4 12.5l5 5L20 6.5" },
  { title: "Báo cáo cuối buổi", text: "Điểm mạnh, điểm yếu, kế hoạch ôn tập", icon: "M4 20h16M7 16v-4M12 16V6M17 16V9" },
];

function Setup({ onStart }) {
  const [demo, setDemo] = useState({ jds: [], sample_cv: "" });
  const [demoLoading, setDemoLoading] = useState(true);
  const [jdId, setJdId] = useState("");
  const [jd, setJd] = useState("");
  const [cv, setCv] = useState("");
  const [file, setFile] = useState(null);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(`${API}/demo`).then((r) => r.json()).then((d) => {
      setDemo(d);
      if (d.jds[0]) { setJdId(d.jds[0].id); setJd(d.jds[0].text); }
    }).catch(() => setErr("Không kết nối được backend")).finally(() => setDemoLoading(false));
  }, []);

  function pickJd(id) {
    setJdId(id);
    setJd(demo.jds.find((j) => j.id === id)?.text || "");
  }

  async function start(e) {
    e.preventDefault();
    setErr(""); setLoading(true);
    const fd = new FormData();
    fd.append("jd", jd);
    fd.append("cv_text", cv);
    if (file) fd.append("cv_file", file);
    try {
      const r = await fetch(`${API}/sessions`, { method: "POST", body: fd });
      const d = await r.json();
      if (!r.ok) return setErr(d.detail || "Lỗi");
      onStart(d.session_id);
    } catch {
      setErr("Không kết nối được backend");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app setup">
      <header>
        <img src="/logo.svg" alt="" width="52" height="52" />
        <div><h1>InterviewAI</h1><span className="muted">Luyện phỏng vấn vị trí AI</span></div>
      </header>
      <form className="card grid" onSubmit={start}>
        <div className="columns">
          <div className="col">
            <label>Vị trí (JD)
              <select value={jdId} onChange={(e) => pickJd(e.target.value)}>
                {demo.jds.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
                <option value="">Tự nhập JD…</option>
              </select>
            </label>
            <textarea className={demoLoading ? "shimmer" : ""} rows={14} value={jd} onChange={(e) => { setJd(e.target.value); setJdId(""); }} placeholder={demoLoading ? "Đang tải dữ liệu mẫu…" : "Dán mô tả công việc"} />
          </div>
          <div className="col">
            <label>CV
              <span className="row">
                <input type="file" accept=".pdf,.txt,.md" onChange={(e) => setFile(e.target.files[0] || null)} />
                <button type="button" className="ghost" onClick={() => { setCv(demo.sample_cv); setFile(null); }}>Dùng CV mẫu</button>
              </span>
            </label>
            {!file && <textarea rows={14} value={cv} onChange={(e) => setCv(e.target.value)} placeholder="…hoặc dán nội dung CV" />}
          </div>
        </div>

        {err && <p className="error">{err}</p>}
        <button className="start" disabled={loading || !jd.trim() || (!cv.trim() && !file)}>{loading ? <><Spinner /> Đang tạo phiên…</> : "Bắt đầu phỏng vấn"}</button>
      </form>
      <ul className="features">
        {FEATURES.map((x) => (
          <li key={x.title}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d={x.icon} /></svg>
            <div><b>{x.title}</b><span>{x.text}</span></div>
          </li>
        ))}
      </ul>
    </div>
  );
}

/* ---------------- Phỏng vấn ---------------- */
function Interview({ sid, onReset }) {
  const [state, setState] = useState({ messages: [], plan: [], records: [], idx: 0, phase: "setup" });
  const [live, setLive] = useState([]);       // các bubble đang stream: {node, text}
  const [steps, setSteps] = useState([]);     // tiến trình node của lượt hiện tại
  const [busy, setBusy] = useState(true);
  const [text, setText] = useState("");
  const [err, setErr] = useState("");
  const endRef = useRef(null);
  const esRef = useRef(null);

  useEffect(() => { listen(); return () => esRef.current?.close(); }, []);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [state.messages, live]);

  function listen() {
    esRef.current?.close();
    setBusy(true); setSteps([]); setLive([]);
    const es = new EventSource(`${API}/sessions/${sid}/stream`);
    esRef.current = es;
    es.addEventListener("node", (m) => { const d = JSON.parse(m.data); setSteps((s) => [...s, d]); });
    es.addEventListener("token", (m) => {
      const { node, text } = JSON.parse(m.data);
      setLive((l) => (l.length && l[l.length - 1].node === node
        ? [...l.slice(0, -1), { node, text: l[l.length - 1].text + text }]
        : [...l, { node, text }]));
    });
    es.addEventListener("done", (m) => { setState(JSON.parse(m.data)); setLive([]); setBusy(false); es.close(); });
    es.addEventListener("error", (m) => {
      if (m.data) setErr(JSON.parse(m.data).message);
      setBusy(false); es.close();
    });
  }

  async function send(msg) {
    const t = (msg ?? text).trim();
    if (!t || busy) return;
    setErr(""); setBusy(true); setSteps([]);
    setState((s) => ({ ...s, messages: [...s.messages, { role: "user", content: t }] }));
    setText("");
    try {
      const r = await fetch(`${API}/sessions/${sid}/message`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: t }),
      });
      if (!r.ok) { setBusy(false); return setErr((await r.json()).detail); }
      listen();
    } catch {
      setBusy(false); setErr("Không kết nối được backend");
    }
  }

  const { plan, records, idx, phase } = state;
  const avg = records.length ? (records.reduce((a, r) => a + r.score, 0) / records.length).toFixed(1) : "–";
  const lastNode = steps[steps.length - 1]?.node;
  const streaming = live.length > 0 && !steps.some((s) => s.node === live[live.length - 1].node);
  const waiting = WAITING[lastNode] || (phase === "setup" ? "Đang đọc CV và JD của bạn" : "Đang xem câu trả lời của bạn");
  const bubbles = [...state.messages,
    ...live.map((l) => ({ role: "assistant", kind: LIVE_KIND[l.node] || "question", content: l.text }))];
  const lastScore = (q) => [...records].reverse().find((r) => r.topic === q.topic)?.score;

  return (
    <div className="app interview">
      <aside className="card side">
        <h3>Kế hoạch <button className="ghost" onClick={onReset}>Phiên mới</button></h3>
        {plan.length === 0 && busy && (
          <div className="skeleton" role="status" aria-label="Đang lập kế hoạch">
            {[92, 78, 86, 70, 82].map((w, i) => <i key={i} className="shimmer" style={{ width: `${w}%` }} />)}
          </div>
        )}
        <ol className="plan">
          {plan.map((q, i) => {
            const st = phase === "done" || i < idx ? "done" : i === idx ? "current" : "todo";
            const sc = st === "done" ? lastScore(q) : null;
            return (
              <li key={i} className={st} title={q.why}>
                <span className="topic">{q.topic}</span> {q.question}
                {sc != null && <span className={`score s${sc}`}>{sc}/5</span>}
              </li>
            );
          })}
        </ol>
        <div className="stats">
          <div><b>{records.length}</b><span>câu đã chấm</span></div>
          <div><b>{avg}</b><span>điểm TB</span></div>
        </div>
        <h3>Tiến trình</h3>
        <ul className="steps">
          {steps.map((s, i) => <li key={i}><span className="tick">✓</span> {s.label}</li>)}
          {busy && <li><Spinner /> {streaming ? "Đang viết" : waiting}…</li>}
          {!busy && !steps.length && <li className="muted">—</li>}
        </ul>
      </aside>

      <main className="card chat">
        <div className="messages">
          {bubbles.map((m, i) => <Bubble key={i} m={m} streaming={streaming && i === bubbles.length - 1} />)}
          {busy && !streaming && <Waiting label={waiting} hint={phase === "setup" ? "Bước đầu thường mất khoảng 30 giây" : ""} />}
          {err && <p className="error">{err}</p>}
          <div ref={endRef} />
        </div>
        {phase !== "done" ? (
          <form className="composer" onSubmit={(e) => { e.preventDefault(); send(); }}>
            <textarea rows={3} value={text} disabled={busy || phase === "setup"} onChange={(e) => setText(e.target.value)}
              placeholder="Trả lời câu hỏi… (Enter để gửi, Shift+Enter xuống dòng)"
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
            <div className="actions">
              <button disabled={busy || !text.trim()}>Gửi</button>
              <button type="button" className="ghost" disabled={busy} onClick={() => send("bỏ qua")}>Bỏ qua</button>
              <button type="button" className="ghost" disabled={busy} onClick={() => send("kết thúc")}>Kết thúc</button>
            </div>
          </form>
        ) : (
          <div className="composer done-bar">
            <button onClick={onReset}>Phiên mới</button>
          </div>
        )}
      </main>
    </div>
  );
}

function Bubble({ m, streaming }) {
  const who = m.role === "user" ? "user" : `bot ${m.kind || ""}`;
  const bubble = (
    <div className={`bubble ${who}`}>
      {m.kind === "feedback" && m.score != null && <span className={`score s${m.score}`}>{m.score}/5</span>}
      <Markdown>{m.content}</Markdown>
      {streaming && <span className="cursor">▌</span>}
    </div>
  );
  if (m.role === "user") return bubble;
  return (
    <div className="turn">
      <Avatar />
      <div className="turn-body">
        <span className="sender">{m.kind === "feedback" ? "Nhận xét" : m.kind === "report" ? "Báo cáo" : "Người phỏng vấn"}</span>
        {bubble}
      </div>
    </div>
  );
}

function Spinner() {
  return <span className="spinner" aria-hidden="true" />;
}

function Waiting({ label, hint }) {
  const [secs, setSecs] = useState(0);
  useEffect(() => { const t = setInterval(() => setSecs((s) => s + 1), 1000); return () => clearInterval(t); }, []);
  return (
    <div className="turn">
      <Avatar />
      <div className="turn-body">
        <span className="sender" role="status">{label}…</span>
        <div className="bubble bot typing" aria-hidden="true"><i /><i /><i /></div>
        {hint && <span className="hint">{hint} (đã chờ {secs} giây)</span>}
      </div>
    </div>
  );
}

function Avatar() {
  return (
    <svg className="avatar" viewBox="0 0 40 40" aria-hidden="true">
      <rect width="40" height="40" fill="#d5dde6" />
      <path d="M5 42c0-10 6-14 15-14s15 4 15 14Z" fill="#1f3a5f" />
      <path d="M16 27h8l-4 8Z" fill="#fff" />
      <path d="M11 17c0-7 4-10 9-10s9 3 9 10v7H11Z" fill="#33272a" />
      <ellipse cx="20" cy="18.5" rx="6.5" ry="8" fill="#e8b994" />
      <path d="M13 17c1-6 4-7 7-7s6 2 7 7c-4-1-6-3-7-4-2 2-4 3-7 4Z" fill="#33272a" />
    </svg>
  );
}
