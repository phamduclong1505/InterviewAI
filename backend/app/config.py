import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Model qua API (format "provider:model"). Mặc định Google Gemini free tier, cần GOOGLE_API_KEY.
LLM_MODEL = os.getenv("LLM_MODEL", "google_genai:gemini-2.5-flash")
FAST_LLM_MODEL = os.getenv("FAST_LLM_MODEL", "google_genai:gemini-2.5-flash-lite")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "google_genai:gemini-embedding-001")

DEMO_DIR = os.path.join(BASE_DIR, "demo_data")
QUESTION_BANK = os.path.join(DEMO_DIR, "questions.md")

# Vector DB (Chroma, lưu ra đĩa)
CHROMA_DIR = os.getenv("CHROMA_DIR", os.path.join(BASE_DIR, "chroma_db"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "question_bank")

NUM_QUESTIONS = int(os.getenv("NUM_QUESTIONS", "5"))
STATIC_DIR = os.getenv("STATIC_DIR", os.path.join(BASE_DIR, "static"))
