# Testing MCP Servers Before Hermes Restart

Before restarting Hermes Agent to pick up a new MCP server, verify the server
works standalone. This catches misconfigurations without restart cycles.

## Quick smoke test — initialize + list tools

```bash
echo '{"jsonrpc":"2.0","method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1"}},"id":1}' \
  | uv run python -m mcp_stock
```

Should return JSON with `"result"` containing `serverInfo` and `capabilities`.

## Full test script — connect, list, call every tool

Save as `test_mcp.py` in the server project, adjust `params` to match your
`config.yaml` command + args:

```python
"""Test all MCP tools via stdio client — run from project root."""
import asyncio, json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "mcp_stock"],
        cwd="/path/to/project",
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print(f"{len(tools.tools)} tools: {[t.name for t in tools.tools]}")

            for tool in tools.tools:
                try:
                    result = await session.call_tool(tool.name, {})
                    print(f"\n{tool.name}: isError={result.isError}, content={len(result.content)}")
                    for c in result.content:
                        if hasattr(c, "text"):
                            print(f"  {c.text[:200]}")
                except Exception as e:
                    print(f"\n{tool.name}: FAILED — {e}")

asyncio.run(main())
```

Run: `uv run python test_mcp.py`

## Common failure patterns

| Symptom | Likely cause |
|---|---|
| `Connection closed` on initialize | Server subprocess crashed on start. Check module path, dependencies. |
| `isError=False` but `content` empty list | Tool function body is a stub (`...` or `pass`). |
| `stock_zh_a_hist failed, falling back` | AKShare eastmoney API blocked / timeout. Fallback to sina works for daily data. |
