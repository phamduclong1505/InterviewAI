import { useRef, useState } from "react";
import Markdown from "react-markdown";

const API = "/api";
const AGENTS = ["researcher", "doc_rag", "code", "sql"];

export default function App() {
  const [question, setQuestion] = useState("So sánh cách xử lý auth trong FastAPI và NestJS, kèm ví dụ code");
  const [imageUrl, setImageUrl] = useState("");
  const [threadId, setThreadId] = useState(null);
  const [events, setEvents] = useState([]);
  const [plan, setPlan] = useState(null); // khi đang chờ duyệt
  const [report, setReport] = useState("");
  const [status, setStatus] = useState("idle");
  const [history, setHistory] = useState([]);
  const esRef = useRef(null);

  const log = (e) => setEvents((xs) => [...xs, { t: new Date().toLocaleTimeString(), ...e }]);

  function listen(tid) {
    esRef.current?.close();
    const es = new EventSource(`${API}/runs/${tid}/stream`);
    esRef.current = es;
    es.addEventListener("status", () => setStatus("running"));
    es.addEventListener("node", (m) => {
      const { node, update } = JSON.parse(m.data);
      log({ node, detail: describe(node, update) });
      if (node === "writer") setReport("");
    });
    es.addEventListener("token", (m) => setReport((r) => r + JSON.parse(m.data).text));
    es.addEventListener("interrupt", (m) => {
      setPlan(JSON.parse(m.data).plan);
      setStatus("waiting");
      log({ node: "human_review", detail: "Chờ bạn duyệt kế hoạch" });
    });
    es.addEventListener("done", (m) => {
      const d = JSON.parse(m.data);
      setReport(d.report);
      setStatus("done");
      log({ node: "done", detail: d.cached ? "Trả từ semantic cache" : "Hoàn tất" });
    });
    es.addEventListener("error", (m) => {
      if (m.data) { log({ node: "error", detail: JSON.parse(m.data).message }); setStatus("error"); }
      es.close();
    });
  }

  async function ask(e) {
    e.preventDefault();
    setEvents([]); setReport(""); setPlan(null); setHistory([]);
    const r = await fetch(`${API}/runs`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, image_url: imageUrl || null }),
    });
    const { thread_id } = await r.json();
    setThreadId(thread_id);
    listen(thread_id);
  }

  async function resume(action) {
    await fetch(`${API}/runs/${threadId}/resume`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, plan }),
    });
    setPlan(null);
    listen(threadId);
  }

  async function loadHistory() {
    const r = await fetch(`${API}/threads/${threadId}/history`);
    setHistory(await r.json());
  }

  async function replay(checkpoint_id) {
    setReport(""); setPlan(null);
    log({ node: "time-travel", detail: `Chạy lại từ ${checkpoint_id.slice(0, 8)}…` });
    await fetch(`${API}/threads/${threadId}/replay`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ checkpoint_id }),
    });
    listen(threadId);
  }

  const editStep = (i, key, val) => setPlan((p) => p.map((s, j) => (j === i ? { ...s, [key]: val } : s)));

  return (
    <div className="app">
      <header>
        <h1>DevDocs Copilot</h1>
        <span className={`badge ${status}`}>{status}</span>
        {threadId && <code className="tid">{threadId.slice(0, 8)}</code>}
      </header>

      <form onSubmit={ask} className="ask">
        <textarea value={question} onChange={(e) => setQuestion(e.target.value)} rows={3} />
        <input placeholder="URL ảnh sơ đồ (tùy chọn)" value={imageUrl} onChange={(e) => setImageUrl(e.target.value)} />
        <button disabled={status === "running" || !question.trim()}>Nghiên cứu</button>
      </form>

      <main>
        <section className="left">
          {plan && (
            <div className="card plan">
              <h3>Duyệt kế hoạch</h3>
              {plan.map((s, i) => (
                <div key={i} className="step">
                  <select value={s.agent} onChange={(e) => editStep(i, "agent", e.target.value)}>
                    {AGENTS.map((a) => <option key={a}>{a}</option>)}
                  </select>
                  <input value={s.task} onChange={(e) => editStep(i, "task", e.target.value)} />
                  <button type="button" onClick={() => setPlan(plan.filter((_, j) => j !== i))}>✕</button>
                </div>
              ))}
              <button type="button" className="ghost" onClick={() => setPlan([...plan, { agent: "researcher", task: "" }])}>+ Thêm bước</button>
              <div className="row">
                <button onClick={() => resume("approve")}>Duyệt & chạy</button>
                <button className="danger" onClick={() => resume("reject")}>Từ chối</button>
              </div>
            </div>
          )}

          <div className="card">
            <h3>Tiến trình</h3>
            <ol className="timeline">
              {events.map((e, i) => (
                <li key={i}><span className="t">{e.t}</span> <b>{e.node}</b> <span>{e.detail}</span></li>
              ))}
            </ol>
          </div>

          {threadId && (
            <div className="card">
              <h3>Time-travel <button className="ghost" onClick={loadHistory}>Tải lịch sử</button></h3>
              <ul className="history">
                {history.map((h) => (
                  <li key={h.checkpoint_id}>
                    <span>#{h.step} → {h.next.join(", ") || "END"}</span>
                    {h.next.length > 0 && <button className="ghost" onClick={() => replay(h.checkpoint_id)}>Tua lại</button>}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>

        <section className="card report">
          <h3>Báo cáo</h3>
          {report ? <Markdown>{report}</Markdown> : <p className="muted">Báo cáo sẽ stream ở đây…</p>}
        </section>
      </main>
    </div>
  );
}

function describe(node, u) {
  if (!u || typeof u !== "object") return "";
  if (u.plan && node === "planner") return `${u.plan.length} bước`;
  if (u.findings?.length) return u.findings.map((f) => `${f.task} (${f.sources.length} nguồn)`).join("; ");
  if (u.flags?.length) return "⚠️ " + u.flags.join("; ");
  return "";
}
