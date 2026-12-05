"""Corrective RAG trên bộ câu hỏi: retrieve -> grade -> (rewrite | web fallback).

Dùng để (1) tìm câu hỏi hợp với JD khi lập kế hoạch, (2) lấy ý chính làm căn cứ chấm điểm.
"""
import asyncio
from typing import Literal, TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from .. import config
from ..llm import get_llm, text_of
from ..agents.web import web_search
from .store import get_store


class CragState(TypedDict, total=False):
    question: str
    query: str
    k: int
    min_docs: int
    allow_web: bool
    docs: list[dict]
    rewrites: int
    used_web: bool


class Grade(BaseModel):
    relevant: bool = Field(description="Tài liệu có liên quan tới truy vấn không")


async def retrieve(s: CragState):
    q = s.get("query") or s["question"]
    store = await get_store()
    found = await store.asimilarity_search(q, k=s.get("k", 4))
    return {"query": q, "docs": [{"content": d.page_content, "source": d.metadata["source"],
                                  "question": d.metadata.get("question", ""), "topic": d.metadata.get("topic", "")}
                                 for d in found]}


async def grade(s: CragState):
    grader = get_llm(fast=True).with_structured_output(Grade)

    async def one(d):
        try:
            g = await grader.ainvoke(f"Truy vấn: {s['question']}\n\nTài liệu:\n{d['content'][:1500]}\n"
                                     "Tài liệu này có liên quan trực tiếp tới truy vấn không?")
            return d if g.relevant else None
        except Exception:
            return d  # chấm lỗi thì giữ lại, không làm hỏng luồng

    kept = [d for d in await asyncio.gather(*(one(d) for d in s.get("docs", []))) if d]
    return {"docs": kept}


def route(s: CragState) -> Literal["done", "rewrite", "web"]:
    if len(s.get("docs", [])) >= s.get("min_docs", 1):
        return "done"
    if s.get("rewrites", 0) < config.CRAG_MAX_REWRITES:
        return "rewrite"
    return "web" if s.get("allow_web") else "done"


async def rewrite(s: CragState):
    msg = await get_llm(fast=True).ainvoke(
        f"Viết lại truy vấn tìm câu hỏi phỏng vấn AI cho ngắn gọn, đúng thuật ngữ: {s['question']}. "
        f"Truy vấn cũ: {s['query']}. Chỉ trả về truy vấn.")
    return {"query": text_of(msg).strip(), "rewrites": s.get("rewrites", 0) + 1}


async def web(s: CragState):
    results = await web_search(s["question"], k=3)
    return {"used_web": True, "docs": s.get("docs", []) + [
        {"content": r["content"], "source": r["url"], "question": "", "topic": "web"} for r in results]}


_g = StateGraph(CragState)
for _name, _fn in [("retrieve", retrieve), ("grade", grade), ("rewrite", rewrite), ("web", web)]:
    _g.add_node(_name, _fn)
_g.add_edge(START, "retrieve")
_g.add_edge("retrieve", "grade")
_g.add_conditional_edges("grade", route, {"done": END, "rewrite": "rewrite", "web": "web"})
_g.add_edge("rewrite", "retrieve")
_g.add_edge("web", END)
crag_graph = _g.compile()


async def crag_search(question: str, k: int = 4, min_docs: int = 1, allow_web: bool = False) -> dict:
    return await crag_graph.ainvoke({"question": question, "k": k, "min_docs": min_docs, "allow_web": allow_web})
