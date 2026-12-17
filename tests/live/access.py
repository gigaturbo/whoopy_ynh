"""Check who reaches the installed gateway (T-P-1, T-M-8, T-M-7), read-only.
Run from the project root on the server, with passwordless sudo:

    python3 -I tests/live/access.py

Through the domain: the LLM API wants a key; the management routes send even
a keyed request to the portal; every MCP server wants a key and is never sent
to the portal; `/mcp/whoopy` lists its four tools and `whoopy-status`
answers. On loopback, the daemon's MCP port wants its token. No probe wakes
the Ollama server: `whoopy-wake` is listed, never called.

Run from the server, so the LAN rule lets it in: what an outside caller meets
is T-M-10.

Prints one line per check and exits 1 if any fails.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _live import env, http, report, setting  # noqa: E402

MCP = {"Accept": "application/json, text/event-stream"}
TOOLS = {"whoopy-models", "whoopy-settings", "whoopy-status", "whoopy-wake"}


def rpc(method, params=None):
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}


def result(body):
    """The JSON-RPC result of an MCP answer, sent as JSON or as one SSE event."""
    for line in body.splitlines():
        if line.startswith("data:"):
            body = line[5:]
            break
    try:
        return json.loads(body).get("result") or {}
    except ValueError:
        return {}


def to_portal(status, headers):
    return status == 302 and "/yunohost/sso" in (headers.get("Location") or "")


def checks():
    key = env("LITELLM_MASTER_KEY")
    yield "the master key is readable", bool(key)
    base = "https://" + setting("domain")

    yield "/v1/models 401 without a key", http(base + "/v1/models")[0] == 401
    status, _, body = http(base + "/v1/models", key=key)
    yield "/v1/models 200 with a key", status == 200 and '"data"' in body
    for path in ("/key/list", "/v1/mcp/server"):
        yield f"{path} sends a keyed request to the portal", to_portal(*http(base + path, key=key)[:2])

    status, _, body = http(base + "/mcp/whoopy", key=key, body=rpc("tools/list"), headers=MCP)
    names = {t.get("name") for t in result(body).get("tools", [])}
    yield "/mcp/whoopy lists its four tools with a key", status == 200 and names == TOOLS
    status, _, body = http(base + "/mcp/whoopy", key=key, headers=MCP,
                           body=rpc("tools/call", {"name": "whoopy-status", "arguments": {}}))
    yield "whoopy-status answers", status == 200 and bool(result(body).get("content")) \
        and not result(body).get("isError")

    status, _, body = http(f"http://127.0.0.1:{setting('port')}/v1/mcp/server", key=key)
    servers = [s["server_name"] for s in json.loads(body)] if status == 200 else []
    yield "LiteLLM lists its MCP servers", "whoopy" in servers
    for name in servers:
        yield f"/mcp/{name} 401 without a key, not sent to the portal", \
            http(f"{base}/mcp/{name}", body=rpc("tools/list"), headers=MCP)[0] == 401
        # B-M-19: a client's listening stream, which got a Swagger page on /mcp/docs.
        status, headers, _ = http(f"{base}/mcp/{name}", key=key, headers={"Accept": "text/event-stream"},
                                  timeout=10, read=False)
        yield f"GET /mcp/{name} opens an event stream", \
            status == 200 and (headers.get("Content-Type") or "").startswith("text/event-stream")

    yield "the daemon's MCP port 401 without its token", \
        http(f"http://127.0.0.1:{setting('port_mcp')}/mcp", body=rpc("tools/list"), headers=MCP)[0] == 401


report(checks())
