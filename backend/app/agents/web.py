"""Web search bằng DuckDuckGo (miễn phí, không cần key) + lọc injection, ẩn PII."""
import asyncio
from ..guardrails import heuristic_injection, mask_pii


def _ddg(query: str, k: int) -> list[dict]:
    from ddgs import DDGS
    with DDGS() as d:
        return [{"url": r["href"], "content": r.get("body", "")} for r in d.text(query, max_results=k)]


async def web_search(query: str, k: int = 5) -> list[dict]:
    """Trả về list {url, content}; kết quả chứa prompt injection bị loại."""
    try:
        results = await asyncio.to_thread(_ddg, query, k)
    except Exception:
        return []
    return [{"url": r["url"], "content": mask_pii(r["content"])}
            for r in results if not heuristic_injection(r["content"])]
