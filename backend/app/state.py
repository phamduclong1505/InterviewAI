import operator
from typing import Annotated, Literal, TypedDict
from pydantic import BaseModel, Field

Phase = Literal["setup", "interview", "done"]
Intent = Literal["answer", "dispute", "question", "skip", "end"]


class PlannedQuestion(BaseModel):
    topic: str = Field(description="Chủ đề, ví dụ 'RAG', 'Transformer', 'Dự án', 'Hành vi'")
    question: str = Field(description="Câu hỏi sẽ hỏi ứng viên")
    why: str = Field(description="Vì sao chọn câu này (liên quan JD/CV thế nào)")


class InterviewPlan(BaseModel):
    questions: list[PlannedQuestion]


class Classified(BaseModel):
    intent: Intent = Field(description="answer: trả lời câu hỏi; dispute: phản biện điểm vừa chấm; "
                                       "question: hỏi lại/nhờ giải thích; skip: muốn bỏ qua câu; end: muốn kết thúc")


class Message(TypedDict, total=False):
    role: Literal["assistant", "user"]
    kind: str          # question | followup | feedback | info | warning | report | answer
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
    company: str
    # lượt hiện tại
    message: str           # tin nhắn người dùng vừa gửi
    intent: str
    flags: list[str]
    # phân tích (3 agent chạy song song, mỗi agent ghi một khóa riêng)
    cv_notes: str
    jd_notes: str
    company_notes: str
    candidates: list[dict]  # câu hỏi lấy từ bộ câu hỏi bằng CRAG
    # phỏng vấn
    phase: Phase
    plan: list[dict]
    idx: int
    current_q: str
    followups: int
    records: list[Record]
    messages: Annotated[list[Message], operator.add]
    report: str
    saved_to: str
