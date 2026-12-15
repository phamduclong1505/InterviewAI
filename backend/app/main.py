"""FastAPI server: mỗi tin nhắn là một lần chạy graph trên thread của phiên; tiến trình và token qua SSE."""
import asyncio
import io
import json
import os
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from langgraph.checkpoint.memory import InMemorySaver
from . import config
from .graph import STREAM_TAG, build_graph, to_json
from .llm import text_of

PROGRESS = {  # nhãn tiến trình hiển thị trên UI
    "intake": "Nhận tin nhắn", "analyze": "Phân tích CV + JD, tìm câu hỏi (RAG)",
    "planner": "Lập kế hoạch phỏng vấn", "ask": "Đặt câu hỏi", "classify": "Hiểu tin nhắn",
    "grade": "Chấm điểm", "advance": "Chuyển câu", "report": "Viết báo cáo",
}


def public(values: dict) -> dict:
    """Phần state gửi cho UI."""
    return {"phase": values.get("phase"), "plan": values.get("plan", []), "idx": values.get("idx", 0),
            "records": [{k: r[k] for k in ("topic", "question", "score")} for r in values.get("records", [])],
            "messages": values.get("messages", []),
            "report": values.get("report", "")}


class RunManager:
    """Mỗi lần chạy là một background task, đẩy event vào Queue để SSE đọc."""

    def __init__(self, graph):
        self.graph = graph
        self.queues: dict[str, asyncio.Queue] = {}
        self.tasks: dict[str, asyncio.Task] = {}

    def busy(self, sid: str) -> bool:
        return bool((t := self.tasks.get(sid)) and not t.done())

    def submit(self, sid: str, payload: dict):
        if self.busy(sid):
            raise HTTPException(409, "Phiên đang xử lý, đợi một chút")
        self.queues[sid] = asyncio.Queue()
        self.tasks[sid] = asyncio.create_task(self._run(sid, payload))

    async def _run(self, sid: str, payload: dict):
        put = self.queues[sid].put_nowait
        cfg = {"configurable": {"thread_id": sid}, "recursion_limit": 50,
               "run_name": "interviewai", "metadata": {"session_id": sid}}
        try:
            async for mode, chunk in self.graph.astream(payload, cfg, stream_mode=["updates", "messages"]):
                if mode == "messages":
                    msg, meta = chunk
                    if STREAM_TAG in (meta.get("tags") or []) and (t := text_of(msg)):
                        put({"event": "token", "data": {"node": meta.get("langgraph_node"), "text": t}})
                else:
                    for node in chunk:
                        if node in PROGRESS:
                            put({"event": "node", "data": {"node": node, "label": PROGRESS[node]}})
            state = await self.graph.aget_state(cfg)
            put({"event": "done", "data": public(state.values)})
        except Exception as e:
            put({"event": "error", "data": {"message": str(e)}})
        finally:
            put(None)

    async def stream(self, sid: str):
        q = self.queues.get(sid)
        if not q:
            raise HTTPException(404, "Không có lượt chạy nào cho phiên này")
        while (item := await q.get()) is not None:
            yield {"event": item["event"], "data": to_json(item["data"])}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.graph = build_graph().compile(checkpointer=InMemorySaver())
    app.state.runs = RunManager(app.state.graph)
    yield


app = FastAPI(title="InterviewAI", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _cfg(sid: str) -> dict:
    return {"configurable": {"thread_id": sid}}


def _read_upload(name: str, data: bytes) -> str:
    if name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
    return data.decode("utf-8", errors="ignore")


@app.get("/demo")
async def demo():
    with open(f"{config.DEMO_DIR}/demo.json", encoding="utf-8") as f:
        return json.load(f)


@app.post("/sessions")
async def create_session(jd: str = Form(...), cv_text: str = Form(""),
                         cv_file: UploadFile | None = File(None)):
    cv = cv_text
    if cv_file is not None and cv_file.filename:
        data = await cv_file.read()
        if len(data) > 5 * 1024 * 1024:
            raise HTTPException(413, "CV tối đa 5 MB")
        cv = _read_upload(cv_file.filename, data)
    if not cv.strip() or not jd.strip():
        raise HTTPException(400, "Cần CV và JD")
    sid = str(uuid.uuid4())
    app.state.runs.submit(sid, {"cv": cv[:20000], "jd": jd[:8000], "phase": "setup"})
    return {"session_id": sid}


class MessageIn(BaseModel):
    text: str


@app.post("/sessions/{sid}/message")
async def send_message(sid: str, body: MessageIn):
    if not body.text.strip():
        raise HTTPException(400, "Tin nhắn trống")
    if not (await app.state.graph.aget_state(_cfg(sid))).values:
        raise HTTPException(404, "Không tìm thấy phiên")
    app.state.runs.submit(sid, {"message": body.text[:5000]})
    return {"ok": True}


@app.get("/sessions/{sid}/stream")
async def stream(sid: str):
    return EventSourceResponse(app.state.runs.stream(sid))



class _StripApiPrefix:
    """Bản deploy: frontend gọi /api/..., giống proxy của Vite khi dev."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].startswith("/api/"):
            scope = dict(scope, path=scope["path"][4:])
        await self.app(scope, receive, send)


app.add_middleware(_StripApiPrefix)

if os.path.isdir(config.STATIC_DIR):  # có frontend đã build -> phục vụ luôn
    app.mount("/", StaticFiles(directory=config.STATIC_DIR, html=True), name="static")
