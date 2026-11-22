import os
from dotenv import load_dotenv

load_dotenv()

LLM_MODEL = os.getenv("LLM_MODEL", "ollama:qwen2.5:7b")
FAST_LLM_MODEL = os.getenv("FAST_LLM_MODEL", "ollama:qwen2.5:3b")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "ollama:nomic-embed-text")
VISION_LLM_MODEL = os.getenv("VISION_LLM_MODEL", "ollama:qwen2.5vl:7b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
SEARCH_PROVIDER = os.getenv("SEARCH_PROVIDER", "duckduckgo")  # duckduckgo (free) | tavily
DATABASE_URL = os.getenv("DATABASE_URL", "")
NEO4J_URI = os.getenv("NEO4J_URI", "")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
GITHUB_TOKEN = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN", "")
MCP_FILESYSTEM_ROOT = os.getenv("MCP_FILESYSTEM_ROOT", "./workspace")
SQL_DB_PATH = os.getenv("SQL_DB_PATH", os.path.join(os.path.dirname(__file__), "..", "repo_stats.db"))
VECTOR_COLLECTION = "devdocs"
CRAG_MAX_REWRITES = 1
