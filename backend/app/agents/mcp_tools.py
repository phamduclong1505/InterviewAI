"""MCP tools (GitHub, filesystem) qua langchain-mcp-adapters."""
import os
import shutil
from .. import config

_tools = None


async def get_mcp_tools():
    global _tools
    if _tools is not None:
        return _tools
    from langchain_mcp_adapters.client import MultiServerMCPClient
    npx = shutil.which("npx") or "npx"
    os.makedirs(config.MCP_FILESYSTEM_ROOT, exist_ok=True)
    servers = {
        "filesystem": {"command": npx, "transport": "stdio",
                       "args": ["-y", "@modelcontextprotocol/server-filesystem",
                                os.path.abspath(config.MCP_FILESYSTEM_ROOT)]},
    }
    if config.GITHUB_TOKEN:
        servers["github"] = {"command": npx, "transport": "stdio",
                             "args": ["-y", "@modelcontextprotocol/server-github"],
                             "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": config.GITHUB_TOKEN}}
    try:
        _tools = await MultiServerMCPClient(servers).get_tools()
    except Exception as e:  # MCP là tùy chọn
        print("MCP unavailable:", e)
        _tools = []
    return _tools
