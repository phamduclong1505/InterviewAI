"""RAG: bộ câu hỏi phỏng vấn (demo_data/questions.md) lưu trong vector DB Chroma trên đĩa.

Lần đầu (hoặc khi questions.md thay đổi) mới gọi API embedding để nạp lại; các lần khởi động sau dùng lại dữ liệu đã lưu.
"""
import asyncio
import hashlib
import re
from langchain_chroma import Chroma
from langchain_core.documents import Document
from .. import config
from ..llm import get_embeddings

_store: Chroma | None = None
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


def _bank_hash(path: str = config.QUESTION_BANK) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read() + config.EMBEDDING_MODEL.encode()).hexdigest()[:16]


def _open_store() -> Chroma:
    store = Chroma(collection_name=config.CHROMA_COLLECTION, embedding_function=get_embeddings(),
                   persist_directory=config.CHROMA_DIR, collection_metadata={"hnsw:space": "cosine"})
    h = _bank_hash()
    if not store.get(where={"bank_hash": h}, limit=1)["ids"]:
        # Chưa nạp, hoặc questions.md / model embedding đã đổi: nạp lại từ đầu.
        store.reset_collection()
        docs = parse_bank()
        for d in docs:
            d.metadata["bank_hash"] = h
        store.add_documents(docs, ids=[d.metadata["source"] for d in docs])
    return store


async def get_store() -> Chroma:
    global _store
    async with _lock:
        if _store is None:
            _store = await asyncio.to_thread(_open_store)
    return _store


async def search(query: str, k: int = 4) -> list[dict]:
    """Tìm các mục gần nhất trong bộ câu hỏi."""
    store = await get_store()
    found = await asyncio.to_thread(store.similarity_search, query, k=k)
    return [{"content": d.page_content, "source": d.metadata["source"],
             "question": d.metadata.get("question", ""), "topic": d.metadata.get("topic", "")}
            for d in found]
