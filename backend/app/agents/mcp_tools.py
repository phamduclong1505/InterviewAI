"""MCP filesystem server (qua langchain-mcp-adapters): lưu báo cáo và đọc lịch sử luyện tập.

Server chỉ được truy cập thư mục WORKSPACE. Không có Node/npx thì tự chuyển sang ghi file trực tiếp.
"""
import json
import os
import shutil
from .. import config

_tools: dict | None = None


async def get_tools() -> dict:
    global _tools
    if _tools is not None:
        return _tools
    os.makedirs(config.WORKSPACE, exist_ok=True)
    try:
        from langchain_mcp_adapters.client import MultiServerMCPClient
        npx = shutil.which("npx") or "npx"
        client = MultiServerMCPClient({"filesystem": {
            "command": npx, "transport": "stdio",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", config.WORKSPACE]}})
        _tools = {t.name: t for t in await client.get_tools()}
    except Exception as e:  # MCP là tùy chọn
        print("MCP filesystem không khả dụng, dùng ghi file trực tiếp:", e)
        _tools = {}
    return _tools


async def write_file(name: str, content: str) -> str:
    """Ghi file vào WORKSPACE; trả về 'mcp' hoặc 'local' để biết đã ghi bằng cách nào."""
    path = os.path.join(config.WORKSPACE, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tools = await get_tools()
    if "write_file" in tools:
        await tools["write_file"].ainvoke({"path": path, "content": content})
        return "mcp"
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return "local"


async def read_file(name: str) -> str | None:
    path = os.path.join(config.WORKSPACE, name)
    tools = await get_tools()
    tool = tools.get("read_text_file") or tools.get("read_file")
    try:
        if tool:
            out = await tool.ainvoke({"path": path})
            return out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)
        with open(path, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return None


async def append_history(entry: dict):
    """Lịch sử luyện tập: workspace/history.json (đọc rồi ghi lại qua MCP)."""
    raw = await read_file("history.json")
    try:
        history = json.loads(raw) if raw else []
    except ValueError:
        history = []
    history.append(entry)
    await write_file("history.json", json.dumps(history, ensure_ascii=False, indent=2))


async def load_history() -> list[dict]:
    raw = await read_file("history.json")
    try:
        return json.loads(raw) if raw else []
    except ValueError:
        return []
