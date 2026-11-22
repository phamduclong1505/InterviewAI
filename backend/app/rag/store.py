from functools import lru_cache
from .. import config
from ..llm import get_embeddings


@lru_cache
def get_vectorstore():
    from langchain_postgres import PGVector
    url = config.DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
    return PGVector(embeddings=get_embeddings(), collection_name=config.VECTOR_COLLECTION,
                    connection=url, use_jsonb=True)


@lru_cache
def get_graph_db():
    from langchain_neo4j import Neo4jGraph
    return Neo4jGraph(url=config.NEO4J_URI, username=config.NEO4J_USERNAME, password=config.NEO4J_PASSWORD)
