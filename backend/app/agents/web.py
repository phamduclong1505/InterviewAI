"""Web search (mặc định DuckDuckGo - miễn phí, không cần key) + guardrail injection."""
import asyncio
from .. import config
from ..guardrails import detect_injection, mask_pii


def _ddg(query: str, k: int, images: bool) -> dict:
    from ddgs import DDGS
    with DDGS() as d:
        results = [{"url": r["href"], "content": r.get("body", "")} for r in d.text(query, max_results=k)]
        imgs = []
        if images:
            try:
                imgs = [i["image"] for i in d.images(query, max_results=2)]
            except Exception:
                pass
    return {"results": results, "images": imgs}


async def _search(query: str, k: int, images: bool) -> dict:
    if config.SEARCH_PROVIDER == "tavily" and config.TAVILY_API_KEY:
        from langchain_tavily import TavilySearch
        return await TavilySearch(max_results=k, include_images=images).ainvoke({"query": query})
    try:
        return await asyncio.to_thread(_ddg, query, k, images)
    except Exception:
        return {"results": [], "images": []}


async def web_search(query: str, k: int = 5, images: bool = False) -> list[dict]:
    """Trả về list {url, content, blocked?}. Nếu images=True, phần tử cuối là {"images": [...]}."""
    res = await _search(query, k, images)
    out = []
    for r in res.get("results", []):
        content = r.get("content", "")
        if await detect_injection(content, use_llm=False):
            out.append({"url": r["url"], "content": "[Đã chặn: nội dung chứa prompt injection]", "blocked": True})
            continue
        out.append({"url": r["url"], "content": mask_pii(content)})
    if images:
        out.append({"images": res.get("images", [])[:2]})
    return out
