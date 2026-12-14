from functools import lru_cache
from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from . import config


@lru_cache
def get_llm(fast: bool = False, temperature: float = 0):
    model = config.FAST_LLM_MODEL if fast else config.LLM_MODEL
    return init_chat_model(model, temperature=temperature)


@lru_cache
def get_embeddings():
    return init_embeddings(config.EMBEDDING_MODEL)


def text_of(msg) -> str:
    """Lấy text từ AIMessage/Chunk bất kể content là str hay list block."""
    c = getattr(msg, "content", msg)
    if isinstance(c, str):
        return c
    return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in c)
