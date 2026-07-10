# MCP Server Troubleshooting

Quick-start: `hermes mcp test <name>` returns "Connection closed"?
Read `~/.hermes/logs/mcp-stderr.log` — it captures the subprocess stderr.

## Common failure patterns

### 1. "No such file or directory" / "missing executable"
The `command` in config.yaml is not on Hermes's spawn PATH.

**Check:** `which <command>` in your shell. If it lives in `~/.local/bin/`, `~/.cargo/bin/`, or similar user-local paths, Hermes likely can't see it.

**Fix A:** Use the absolute path in config:
```yaml
command: "/Users/you/.local/bin/uv"   # not "uv"
```

**Fix B (preferred for Python MCPs):** Use the venv Python directly:
```yaml
command: "/path/to/project/.venv/bin/python"
args: ["-m", "package_name"]
```

### 2. "No module named X" after uv run
Hermes resolved the `uv` command to the system Python interpreter,
losing the uv-managed venv context. The spawned Python doesn't have
the MCP package installed.

**Fix:** Install the project into its venv, then use the venv Python:
```bash
cd /path/to/mcp_project
uv pip install -e .
```
Then config:
```yaml
command: "/path/to/mcp_project/.venv/bin/python"
args: ["-m", "package_name"]
cwd: "/path/to/mcp_project"
```

### 3. "Connection closed" with no clear stderr
The server may be crashing before completing the MCP handshake.

**Manual smoke test** — pipe a JSON-RPC initialize request:
```bash
cd /path/to/mcp_project
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}' | uv run python -m package_name
```
A healthy server will respond with `{"jsonrpc":"2.0","id":1,"result":{...}}`.
If it crashes instead, the problem is in the server code, not Hermes.

## Diagnostic checklist

1. `hermes mcp test <name>` — get the top-level error
2. `cat ~/.hermes/logs/mcp-stderr.log | tail -20` — read the subprocess stderr
3. `grep "mcp" ~/.hermes/logs/agent.log | tail -20` — Hermes-side connection attempts
4. `grep "<name>" ~/.hermes/config.yaml -A 5` — verify command/args/cwd
5. Manual `echo '...' | <command> <args>` smoke test (see above)
6. `hermes mcp list` — confirm enabled status
