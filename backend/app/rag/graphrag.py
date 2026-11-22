"""GraphRAG: knowledge graph khái niệm <-> API <-> thư viện trong Neo4j."""
import asyncio
from pydantic import BaseModel
from ..llm import get_llm
from .store import get_graph_db

ALLOWED_NODES = ["Library", "Concept", "API", "Framework", "Protocol"]
ALLOWED_RELS = ["IMPLEMENTS", "PROVIDES", "DEPENDS_ON", "RELATED_TO", "PART_OF", "ALTERNATIVE_TO"]


class Entities(BaseModel):
    names: list[str]


async def build_graph(docs):
    from langchain_experimental.graph_transformers import LLMGraphTransformer
    tr = LLMGraphTransformer(llm=get_llm(), allowed_nodes=ALLOWED_NODES, allowed_relationships=ALLOWED_RELS)
    gdocs = await tr.aconvert_to_graph_documents(docs)
    get_graph_db().add_graph_documents(gdocs, include_source=True, baseEntityLabel=True)
    return len(gdocs)


async def graph_context(question: str, limit: int = 30) -> str:
    ents = await get_llm(fast=True).with_structured_output(Entities).ainvoke(
        f"Liệt kê tên thư viện/khái niệm/API kỹ thuật trong câu: {question}")
    if not ents.names:
        return ""
    cypher = """
    UNWIND $names AS n
    MATCH (e:__Entity__) WHERE toLower(e.id) CONTAINS toLower(n)
    MATCH (e)-[r]-(m:__Entity__)
    RETURN e.id AS src, type(r) AS rel, m.id AS dst LIMIT $limit
    """
    rows = await asyncio.to_thread(get_graph_db().query, cypher, {"names": ents.names, "limit": limit})
    return "\n".join(f"({r['src']})-[{r['rel']}]->({r['dst']})" for r in rows)
