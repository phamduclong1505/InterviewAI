"""Web search + guardrail injection cho nội dung lấy về."""
from .. import config
from ..guardrails import detect_injection, mask_pii


async def web_search(query: str, k: int = 5, images: bool = False) -> list[dict]:
    """Trả về list {url, content, blocked?}. Nếu images=True, phần tử cuối là {"images": [...]}."""
    if not config.TAVILY_API_KEY:
        return []
    from langchain_tavily import TavilySearch
    res = await TavilySearch(max_results=k, include_images=images).ainvoke({"query": query})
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
