"""Eval với LangSmith: tạo dataset, chạy graph (tự duyệt kế hoạch), chấm bằng LLM-as-judge.

python -m evals.run_eval
"""
import asyncio
import uuid
from pydantic import BaseModel
from langsmith import Client, aevaluate
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.graph import build_graph
from app.llm import get_llm

DATASET = "devdocs-copilot-eval"
EXAMPLES = [
    ("So sánh cách xử lý auth trong FastAPI và NestJS, kèm ví dụ code",
     "FastAPI dùng dependency OAuth2PasswordBearer/Security; NestJS dùng Guards + Passport/JWT."),
    ("Repo Python nào có nhiều sao nhất trong dữ liệu thống kê?", "langchain-ai/langchain"),
]

graph = build_graph().compile(checkpointer=InMemorySaver())


async def target(inputs: dict) -> dict:
    c = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 60}
    await graph.ainvoke({"question": inputs["question"]}, c)
    if (await graph.aget_state(c)).next:  # đang chờ HITL -> tự duyệt
        await graph.ainvoke(Command(resume={"action": "approve"}), c)
    return {"report": (await graph.aget_state(c)).values.get("report", "")}


class Score(BaseModel):
    score: float
    reason: str


async def correctness(inputs, outputs, reference_outputs) -> dict:
    s = await get_llm().with_structured_output(Score).ainvoke(
        f"Câu hỏi: {inputs['question']}\nĐáp án tham chiếu: {reference_outputs['answer']}\n"
        f"Báo cáo:\n{outputs['report']}\nChấm 0-1 mức độ đúng và đầy đủ.")
    return {"key": "correctness", "score": s.score, "comment": s.reason}


def has_citations(outputs) -> dict:
    import re
    return {"key": "has_citations", "score": int(bool(re.search(r"\[\d+\]", outputs["report"])))}


async def main():
    client = Client()
    if not client.has_dataset(dataset_name=DATASET):
        ds = client.create_dataset(DATASET)
        client.create_examples(dataset_id=ds.id, inputs=[{"question": q} for q, _ in EXAMPLES],
                               outputs=[{"answer": a} for _, a in EXAMPLES])
    await aevaluate(target, data=DATASET, evaluators=[correctness, has_citations],
                    experiment_prefix="devdocs", max_concurrency=2)


if __name__ == "__main__":
    asyncio.run(main())
