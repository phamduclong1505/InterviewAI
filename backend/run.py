"""Entry point. Trên Windows psycopg async cần SelectorEventLoop."""
import asyncio, sys
import uvicorn

if __name__ == "__main__":
    config = uvicorn.Config("app.main:app", host="0.0.0.0", port=8000, loop="none")
    server = uvicorn.Server(config)
    factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(server.serve(), loop_factory=factory)
