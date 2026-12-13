import operator
from typing import Annotated, Literal, TypedDict
from pydantic import BaseModel, Field

Phase = Literal["setup", "interview", "done"]


class PlannedQuestion(BaseModel):
    topic: str = Field(description="Chủ đề, ví dụ 'RAG', 'Transformer', 'Dự án', 'Hành vi'")
    question: str = Field(description="Câu hỏi sẽ hỏi ứng viên")
    why: str = Field(description="Vì sao chọn câu này (liên quan JD/CV thế nào)")


class InterviewPlan(BaseModel):
    questions: list[PlannedQuestion]


class Message(TypedDict, total=False):
    role: Literal["assistant", "user"]
    kind: str          # question | feedback | report | answer
    content: str
    score: int


class Record(TypedDict):
    question: str
    answer: str
    score: int
    feedback: str
    topic: str


class State(TypedDict, total=False):
    # thiết lập phiên
    cv: str
    jd: str
    # lượt hiện tại
    message: str           # tin nhắn người dùng vừa gửi
    intent: str
    flags: list[str]
    # phân tích
    notes: str              # phân tích CV + JD
    candidates: list[dict]  # câu hỏi gợi ý lấy từ bộ câu hỏi bằng RAG
    # phỏng vấn
    phase: Phase
    plan: list[dict]
    idx: int
    current_q: str
    records: list[Record]
    messages: Annotated[list[Message], operator.add]
    report: str
