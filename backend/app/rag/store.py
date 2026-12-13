"""RAG: bộ câu hỏi phỏng vấn (demo_data/questions.md) nạp vào vector store in-memory khi cần lần đầu."""
import asyncio
import re
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from .. import config
from ..llm import get_embeddings

_store: InMemoryVectorStore | None = None
_lock = asyncio.Lock()


def parse_bank(path: str = config.QUESTION_BANK) -> list[Document]:
    """Mỗi mục '## [chủ đề] câu hỏi' + các ý chính là một Document."""
    text = open(path, encoding="utf-8").read()
    docs = []
    for i, block in enumerate(re.split(r"^## ", text, flags=re.M)[1:]):
        head, _, body = block.partition("\n")
        m = re.match(r"\[(.+?)\]\s*(.+)", head.strip())
        topic, question = (m.group(1), m.group(2)) if m else ("Khác", head.strip())
        docs.append(Document(page_content=f"Câu hỏi: {question}\nÝ chính:\n{body.strip()}",
                             metadata={"source": f"question_bank#{i + 1}", "topic": topic, "question": question}))
    return docs


async def get_store() -> InMemoryVectorStore:
    global _store
    async with _lock:
        if _store is None:
            store = InMemoryVectorStore(get_embeddings())
            await store.aadd_documents(parse_bank())
            _store = store
    return _store


async def search(query: str, k: int = 4) -> list[dict]:
    """Tìm các mục gần nhất trong bộ câu hỏi."""
    store = await get_store()
    found = await store.asimilarity_search(query, k=k)
    return [{"content": d.page_content, "source": d.metadata["source"],
             "question": d.metadata.get("question", ""), "topic": d.metadata.get("topic", "")}
            for d in found]
