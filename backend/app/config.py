import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

LLM_MODEL = os.getenv("LLM_MODEL", "ollama:qwen2.5:3b")
FAST_LLM_MODEL = os.getenv("FAST_LLM_MODEL", "ollama:qwen2.5:3b")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "ollama:nomic-embed-text")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

DEMO_DIR = os.path.join(BASE_DIR, "demo_data")
QUESTION_BANK = os.path.join(DEMO_DIR, "questions.md")

NUM_QUESTIONS = int(os.getenv("NUM_QUESTIONS", "5"))
