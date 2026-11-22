"""FastAPI server: hàng đợi tác vụ bất đồng bộ, SSE streaming, HITL resume, time-travel."""
import asyncio
import uuid
from contextlib import asynccontextmanager, AsyncExitStack
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from langgraph.types import Command
from . import config
from .graph import build_graph, to_json
from .llm import text_of

STREAM_NODES = {"writer"}  # node stream token lên UI


class RunManager:
    """Hàng đợi tác vụ: mỗi run chạy trong background task, đẩy event vào Queue để SSE đọc."""

    def __init__(self, graph, max_concurrency: int = 4):
        self.graph = graph
        self.queues: dict[str, asyncio.Queue] = {}
        self.tasks: dict[str, asyncio.Task] = {}
        self.sem = asyncio.Semaphore(max_concurrency)

    def submit(self, thread_id: str, payload, config: dict):
        if (t := self.tasks.get(thread_id)) and not t.done():
            raise HTTPException(409, "Thread đang chạy")
        self.queues[thread_id] = asyncio.Queue()
        self.tasks[thread_id] = asyncio.create_task(self._run(thread_id, payload, config))

    async def _run(self, thread_id, payload, cfg):
        q = self.queues[thread_id]
        put = q.put_nowait
        async with self.sem:
            put({"event": "status", "data": {"status": "running"}})
            try:
                async for mode, chunk in self.graph.astream(payload, cfg, stream_mode=["updates", "messages"]):
                    if mode == "messages":
                        msg, meta = chunk
                        if meta.get("langgraph_node") in STREAM_NODES and (t := text_of(msg)):
                            put({"event": "token", "data": {"text": t}})
                    else:
                        for node, upd in chunk.items():
                            if node == "__interrupt__":
                                put({"event": "interrupt", "data": upd[0].value})
                            else:
                                put({"event": "node", "data": {"node": node, "update": _summ(upd)}})
                state = await self.graph.aget_state(cfg)
                if not state.next:
                    put({"event": "done", "data": {"report": state.values.get("report", ""),
                                                   "cached": state.values.get("cached", False),
                                                   "flags": state.values.get("flags", [])}})
            except Exception as e:
                put({"event": "error", "data": {"message": str(e)}})
            finally:
                put(None)

    async def stream(self, thread_id: str):
        q = self.queues.get(thread_id)
        if not q:
            raise HTTPException(404, "Không có run nào cho thread này")
        while (item := await q.get()) is not None:
            yield {"event": item["event"], "data": to_json(item["data"])}


def _summ(upd):
    if not isinstance(upd, dict):
        return str(upd)[:300]
    out = {}
    for k, v in upd.items():
        if k == "findings":
            out[k] = [{"agent": f["agent"], "task": f["task"], "preview": f["content"][:300],
                       "sources": f["sources"]} for f in v]
        elif k == "report":
            out[k] = (v or "")[:200]
        else:
            out[k] = v
    return out


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncExitStack() as stack:
        if config.DATABASE_URL:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
            saver = await stack.enter_async_context(AsyncPostgresSaver.from_conn_string(config.DATABASE_URL))
            await saver.setup()
        else:
            from langgraph.checkpoint.memory import InMemorySaver
            saver = InMemorySaver()
        app.state.graph = build_graph().compile(checkpointer=saver)
        app.state.runs = RunManager(app.state.graph)
        yield


app = FastAPI(title="DevDocs Copilot", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def cfg(thread_id: str, checkpoint_id: str | None = None):
    c = {"configurable": {"thread_id": thread_id}, "recursion_limit": 60,
         "run_name": "devdocs-copilot", "metadata": {"thread_id": thread_id}}
    if checkpoint_id:
        c["configurable"]["checkpoint_id"] = checkpoint_id
    return c


class AskIn(BaseModel):
    question: str
    image_url: str | None = None


class ResumeIn(BaseModel):
    action: str = "approve"  # approve | reject
    plan: list[dict] | None = None


class ReplayIn(BaseModel):
    checkpoint_id: str
    update: dict | None = None  # sửa state trước khi chạy lại (fork)


@app.post("/runs")
async def create_run(body: AskIn):
    thread_id = str(uuid.uuid4())
    app.state.runs.submit(thread_id, {"question": body.question, "image_url": body.image_url}, cfg(thread_id))
    return {"thread_id": thread_id}


@app.get("/runs/{thread_id}/stream")
async def stream_run(thread_id: str):
    return EventSourceResponse(app.state.runs.stream(thread_id))


@app.post("/runs/{thread_id}/resume")
async def resume(thread_id: str, body: ResumeIn):
    app.state.runs.submit(thread_id, Command(resume=body.model_dump()), cfg(thread_id))
    return {"ok": True}


@app.get("/threads/{thread_id}/state")
async def get_state(thread_id: str):
    s = await app.state.graph.aget_state(cfg(thread_id))
    return {"values": s.values, "next": list(s.next)}


@app.get("/threads/{thread_id}/history")
async def history(thread_id: str):
    out = []
    async for s in app.state.graph.aget_state_history(cfg(thread_id)):
        out.append({"checkpoint_id": s.config["configurable"]["checkpoint_id"],
                    "next": list(s.next), "step": s.metadata.get("step"),
                    "created_at": s.created_at,
                    "has_report": bool(s.values.get("report"))})
    return out


@app.post("/threads/{thread_id}/replay")
async def replay(thread_id: str, body: ReplayIn):
    """Time-travel: chạy lại từ một checkpoint cũ (có thể sửa state để fork)."""
    c = cfg(thread_id, body.checkpoint_id)
    if body.update:
        c = await app.state.graph.aupdate_state(c, body.update)
        c["recursion_limit"] = 60
    app.state.runs.submit(thread_id, None, c)
    return {"ok": True}


@app.get("/health")
async def health():
    return {"ok": True}
