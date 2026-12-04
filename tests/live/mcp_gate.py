"""Check a model request may not name an MCP server (B-M-2), read-only. Run
from the project root on the server, with passwordless sudo:

    python3 -I tests/live/mcp_gate.py

On loopback with the master key, each of the three routes LiteLLM runs MCP
tools from gets a `tools` entry naming `whoopy`, as `litellm_proxy/mcp/whoopy`
and as the domain's URL, and must answer the hook's 403. The model does not
exist, so a broken gate fails with LiteLLM's own error and never wakes the AI
server. The same request without the tool must not get that 403, or the
refusal would come from somewhere else.

Prints one line per check and exits 1 if any fails.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _live import env, http, report, setting  # noqa: E402

MODEL = "whoopy-check-no-such-model"
REFUSAL = "MCP tools in a model request are refused here"
ROUTES = {
    "/v1/chat/completions": {"model": MODEL, "max_tokens": 5, "messages": [{"role": "user", "content": "hi"}]},
    "/v1/responses": {"model": MODEL, "input": "hi"},
    "/v1/messages": {"model": MODEL, "max_tokens": 5, "messages": [{"role": "user", "content": "hi"}]},
}


def checks():
    key = env("LITELLM_MASTER_KEY")
    yield "the master key is readable", bool(key)
    base = f"http://127.0.0.1:{setting('port')}"
    urls = ["litellm_proxy/mcp/whoopy", f"https://{setting('domain')}/mcp/whoopy"]
    for path, body in ROUTES.items():
        status, _, text = http(base + path, key=key, body=body)
        yield f"{path} without an MCP tool is not refused by the hook", status != 403 and REFUSAL not in text
        for url in urls:
            tool = {"type": "mcp", "server_label": "whoopy", "server_url": url, "require_approval": "never"}
            status, _, text = http(base + path, key=key, body={**body, "tools": [tool]}, timeout=10)
            yield f"{path} with {url} gets the hook's 403", status == 403 and REFUSAL in text


report(checks())
