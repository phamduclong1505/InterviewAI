import operator
from typing import Annotated, Literal, TypedDict
from pydantic import BaseModel, Field

AgentName = Literal["researcher", "doc_rag", "code", "sql"]


class Step(BaseModel):
    agent: AgentName
    task: str = Field(description="Việc cụ thể agent cần làm")


class Plan(BaseModel):
    steps: list[Step]


class Finding(TypedDict):
    agent: str
    task: str
    content: str
    sources: list[str]


class State(TypedDict, total=False):
    question: str
    image_url: str | None
    plan: list[dict]
    step: int
    findings: Annotated[list[Finding], operator.add]
    flags: Annotated[list[str], operator.add]
    report: str
    cached: bool
