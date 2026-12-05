import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";

const API = "/api";
const LIVE_KIND = { grade: "feedback", regrade: "feedback", report: "report", explain: "info" };

export default function App() {
  const [sid, setSid] = useState(null);
  return sid ? <Interview sid={sid} onReset={() => setSid(null)} /> : <Setup onStart={setSid} />;
}

/* ---------------- Thiết lập phiên ---------------- */
function Setup({ onStart }) {
  const [demo, setDemo] = useState({ jds: [], sample_cv: "" });
  const [jdId, setJdId] = useState("");
  const [jd, setJd] = useState("");
  const [cv, setCv] = useState("");
  const [file, setFile] = useState(null);
  const [company, setCompany] = useState("");
  const [history, setHistory] = useState([]);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(`${API}/demo`).then((r) => r.json()).then((d) => {
      setDemo(d);
      if (d.jds[0]) { setJdId(d.jds[0].id); setJd(d.jds[0].text); }
    }).catch(() => setErr("Không kết nối được backend"));
    fetch(`${API}/history`).then((r) => r.json()).then(setHistory).catch(() => {});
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
    fd.append("company", company);
    fd.append("cv_text", cv);
    if (file) fd.append("cv_file", file);
    const r = await fetch(`${API}/sessions`, { method: "POST", body: fd });
    const d = await r.json();
    setLoading(false);
    if (!r.ok) return setErr(d.detail || "Lỗi");
    onStart(d.session_id);
  }

  return (
    <div className="app setup">
      <header><h1>🎤 Interview Coach</h1><span className="muted">Luyện phỏng vấn vị trí AI</span></header>
      <form className="card grid" onSubmit={start}>
        <label>Vị trí (JD)
          <select value={jdId} onChange={(e) => pickJd(e.target.value)}>
            {demo.jds.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
            <option value="">Tự nhập JD…</option>
          </select>
        </label>
        <textarea rows={7} value={jd} onChange={(e) => { setJd(e.target.value); setJdId(""); }} placeholder="Dán mô tả công việc" />

        <label>CV
          <span className="row">
            <input type="file" accept=".pdf,.txt,.md" onChange={(e) => setFile(e.target.files[0] || null)} />
            <button type="button" className="ghost" onClick={() => { setCv(demo.sample_cv); setFile(null); }}>Dùng CV mẫu</button>
          </span>
        </label>
        {!file && <textarea rows={7} value={cv} onChange={(e) => setCv(e.target.value)} placeholder="…hoặc dán nội dung CV" />}

        <label>Công ty (tùy chọn, để tìm thông tin trên web)
          <input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="vd: FPT Software" />
        </label>
        {err && <p className="error">{err}</p>}
        <button disabled={loading || !jd.trim() || (!cv.trim() && !file)}>{loading ? "Đang tạo…" : "Bắt đầu phỏng vấn"}</button>
      </form>

      {history.length > 0 && (
        <div className="card">
          <h3>Lịch sử luyện tập</h3>
          <table className="table">
            <thead><tr><th>Ngày</th><th>Vị trí</th><th>Điểm TB</th><th>Số câu</th></tr></thead>
            <tbody>{history.slice().reverse().map((h, i) => (
              <tr key={i}><td>{h.date}</td><td>{h.role}</td><td>{h.avg}/5</td><td>{h.answered}</td></tr>
            ))}</tbody>
          </table>
        </div>
      )}
    </div>
  );
}

/* ---------------- Phỏng vấn ---------------- */
function Interview({ sid, onReset }) {
  const [state, setState] = useState({ messages: [], plan: [], records: [], idx: 0, phase: "setup", flags: [] });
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
    setErr("");
    setState((s) => ({ ...s, messages: [...s.messages, { role: "user", content: t }] }));
    setText("");
    const r = await fetch(`${API}/sessions/${sid}/message`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: t }),
    });
    if (!r.ok) return setErr((await r.json()).detail);
    listen();
  }

  const { plan, records, idx, phase } = state;
  const avg = records.length ? (records.reduce((a, r) => a + r.score, 0) / records.length).toFixed(1) : "–";
  const lastScore = (q) => [...records].reverse().find((r) => r.topic === q.topic)?.score;

  return (
    <div className="app interview">
      <aside className="card side">
        <h3>Kế hoạch <button className="ghost" onClick={onReset}>Phiên mới</button></h3>
        {plan.length === 0 && <p className="muted">Đang phân tích CV và JD…</p>}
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
          {steps.map((s, i) => <li key={i}>{busy && i === steps.length - 1 ? "⏳" : "✓"} {s.label}</li>)}
          {!steps.length && <li className="muted">—</li>}
        </ul>
        {state.flags?.length > 0 && <div className="flags">{state.flags.map((f, i) => <p key={i}>⚠️ {f}</p>)}</div>}
      </aside>

      <main className="card chat">
        <div className="messages">
          {state.messages.map((m, i) => <Bubble key={i} m={m} />)}
          {live.map((l, i) => <Bubble key={`live${i}`} m={{ role: "assistant", kind: LIVE_KIND[l.node] || "question", content: l.text }} streaming />)}
          {busy && !live.length && <div className="typing">●●●</div>}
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
            {state.saved_to && <span className="muted">Đã lưu: <code>{state.saved_to}</code></span>}
            <button onClick={onReset}>Phiên mới</button>
          </div>
        )}
      </main>
    </div>
  );
}

function Bubble({ m, streaming }) {
  const who = m.role === "user" ? "user" : `bot ${m.kind || ""}`;
  return (
    <div className={`bubble ${who}`}>
      {m.kind === "feedback" && m.score != null && <span className={`score s${m.score}`}>{m.score}/5</span>}
      <Markdown>{m.content}</Markdown>
      {streaming && <span className="cursor">▌</span>}
    </div>
  );
}
