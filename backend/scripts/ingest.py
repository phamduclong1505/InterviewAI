"""Ingest tài liệu chính thức: chunk -> PGVector, và trích knowledge graph -> Neo4j.

python -m scripts.ingest https://fastapi.tiangolo.com/tutorial/security/ https://docs.nestjs.com/security/authentication
"""
import asyncio
import sys

from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.store import get_vectorstore
from app.rag.graphrag import build_graph
from app.guardrails import heuristic_injection, mask_pii

DEFAULT_URLS = [
    "https://fastapi.tiangolo.com/tutorial/security/first-steps/",
    "https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/",
    "https://docs.nestjs.com/security/authentication",
]


async def main(urls):
    docs = WebBaseLoader(urls).load()
    chunks = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=150).split_documents(docs)
    clean = []
    for c in chunks:
        if heuristic_injection(c.page_content):
            print("Bỏ chunk nghi injection:", c.metadata.get("source"))
            continue
        c.page_content = mask_pii(c.page_content)
        clean.append(c)
    get_vectorstore().add_documents(clean)
    print(f"Vector: {len(clean)} chunks")
    try:
        n = await build_graph(clean[:60])
        print(f"Graph: {n} graph documents")
    except Exception as e:
        print("Bỏ qua GraphRAG:", e)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or DEFAULT_URLS))
