"""Entry point: python run.py -> http://localhost:8000 (PORT do nền tảng deploy cấp)"""
import os
import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
