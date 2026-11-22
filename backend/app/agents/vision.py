"""Multimodal: đọc sơ đồ kiến trúc / screenshot bằng vision LLM."""
from langchain_core.messages import HumanMessage
from ..llm import get_llm, text_of


def _image_block(url: str) -> dict:
    if url.startswith("data:"):
        header, b64 = url.split(",", 1)
        return {"type": "image", "base64": b64, "mime_type": header[5:].split(";")[0]}
    return {"type": "image", "url": url}


async def describe_image(url: str, question: str) -> str:
    msg = HumanMessage(content=[
        {"type": "text", "text": "Mô tả sơ đồ/ảnh kỹ thuật này (thành phần, luồng dữ liệu, API) "
                                 f"liên quan tới câu hỏi: {question}"},
        _image_block(url),
    ])
    return text_of(await get_llm(vision=True).ainvoke([msg]))
