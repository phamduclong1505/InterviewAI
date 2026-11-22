"""Quản lý phiên bản prompt: ưu tiên kéo từ LangSmith Prompt Hub, fallback bản local."""
from functools import lru_cache
from langchain_core.prompts import ChatPromptTemplate

LOCAL = {
    "devdocs-planner": [
        ("system", "Bạn là Planner của hệ thống nghiên cứu kỹ thuật. Chia câu hỏi thành 2-5 bước. "
         "Mỗi bước gán cho một agent: 'researcher' (tìm web), 'doc_rag' (tài liệu chính thức đã index + knowledge graph), "
         "'code' (đọc repo GitHub/viết ví dụ code qua MCP tools), 'sql' (thống kê repo: sao, issue, fork). "
         "Không thêm bước viết báo cáo, Writer sẽ tự làm."),
        ("human", "{question}"),
    ],
    "devdocs-writer": [
        ("system", "Bạn là Writer. Viết báo cáo kỹ thuật bằng Markdown, cùng ngôn ngữ với câu hỏi. "
         "Dùng trích dẫn dạng [n] tương ứng danh sách nguồn ở cuối mục '## Nguồn'. "
         "Chỉ dùng thông tin từ findings; nếu thiếu thì nói rõ. Có ví dụ code nếu được yêu cầu."),
        ("human", "Câu hỏi: {question}\n\nFindings:\n{findings}\n\nDanh sách nguồn:\n{sources}"),
    ],
}


@lru_cache
def get_prompt(name: str) -> ChatPromptTemplate:
    import os
    if not os.getenv("LANGSMITH_API_KEY"):
        return ChatPromptTemplate.from_messages(LOCAL[name])
    try:
        from langsmith import Client
        return Client().pull_prompt(name)
    except Exception:
        return ChatPromptTemplate.from_messages(LOCAL[name])
