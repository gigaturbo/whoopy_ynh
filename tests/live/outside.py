"""Check what a caller outside the LAN ranges reaches (T-M-10): only the MCP
servers opened on the status page, each with a key. Run from the project root
on the server, with passwordless sudo:

    python3 -I tests/live/outside.py [--tick]

The calls leave from another machine, outside `lan_ranges` and reached by
ssh, through a tunnel to the domain's port 443. TLS runs from here to nginx,
so no key is ever on that machine; it needs nothing but a shell account. Its
ssh alias comes from ~/.config/whoopy/outside.env:

    OUTSIDE_SSH=<ssh alias>

Read-only by default. A server that does not exist shows the tunnel really
comes from outside: from here the same call reaches LiteLLM, which answers
404. Every closed server is refused even with the master key, every open one wants
a key and lists its tools with one, the other ways to write an MCP address
are refused, and the LLM API answers a key.

--tick is disruptive: it opens /mcp/whoopy to the internet for a few seconds,
a key still required, and closes it at the end even when a check fails. It
does nothing when that server is open already. Only a kill -9 or a power cut
could leave it open: untick it on the page's MCP Servers tab.

Prints one line per check and exits 1 if any fails.
"""

import contextlib
import http.client
import json
import os
import re
import signal
import socket
import ssl
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _live import env, http as call, report, setting  # noqa: E402

INPUTS = os.path.expanduser("~/.config/whoopy/outside.env")
ABSENT = "whoopy-check-no-such-server"
LIST = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})


def stop(why):
    print(f"FAIL outside: {why}")
    sys.exit(1)


class Outside:
    """HTTPS to the domain through the tunnel's local port. The path is sent
    as written: the encoded ones must reach nginx as they are."""

    def __init__(self, domain, port):
        self.domain, self.port, self.tls = domain, port, ssl.create_default_context()

    def __call__(self, path, key=None, post=True):
        """(status, body text) of a tools/list call, or of a plain GET."""
        headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        conn = http.client.HTTPSConnection(self.domain)
        raw = socket.create_connection(("127.0.0.1", self.port), timeout=30)
        with contextlib.closing(conn):
            conn.sock = self.tls.wrap_socket(raw, server_hostname=self.domain)
            conn.request("POST" if post else "GET", path, body=LIST if post else None, headers=headers)
            r = conn.getresponse()
            return r.status, r.read().decode(errors="replace")


@contextlib.contextmanager
def tunnel(domain):
    try:
        with open(INPUTS, encoding="utf-8") as f:
            alias = re.search(r"^OUTSIDE_SSH=([\w.@-]+)$", f.read(), re.M)
    except FileNotFoundError:
        alias = None
    if not alias or alias[1].startswith("-"):
        stop(f"no OUTSIDE_SSH in {INPUTS}")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    ssh = subprocess.Popen(["ssh", "-N", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
                            "-o", "ExitOnForwardFailure=yes", "-L", f"127.0.0.1:{port}:{domain}:443", alias[1]],
                           stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    try:
        for _ in range(100):
            if ssh.poll() is not None:
                stop(f"no tunnel through the outside machine: {ssh.stderr.read().strip()}")
            with contextlib.suppress(OSError), socket.create_connection(("127.0.0.1", port), timeout=1):
                break
            time.sleep(0.2)
        else:
            stop("no tunnel through the outside machine after 20 s")
        yield Outside(domain, port)
    finally:
        ssh.terminate()
        ssh.wait()


def lists_tools(answer):
    status, body = answer
    return status == 200 and re.search(r'"tools"\s*:\s*\[\s*\{', body) is not None


def opened(web):
    return json.loads(call(f"{web}/whoopy/settings")[2])["mcp_public"]


def read_only(outside, domain, key, web):
    public = opened(web)
    status, _, body = call(f"http://127.0.0.1:{setting('port')}/v1/mcp/server", key=key)
    servers = [s["server_name"] for s in json.loads(body)] if status == 200 else []
    yield "LiteLLM lists its MCP servers", "whoopy" in servers

    yield "from here, a server that does not exist is LiteLLM's to refuse", \
        call(f"https://{domain}/mcp/{ABSENT}", body=json.loads(LIST))[0] in (401, 404)
    yield "from outside, it gets 403", outside(f"/mcp/{ABSENT}")[0] == 403
    for name in sorted(servers):
        if name in public:
            yield f"/mcp/{name}, open: 401 without a key", outside(f"/mcp/{name}")[0] == 401
            yield f"/mcp/{name}, open: lists its tools with one", lists_tools(outside(f"/mcp/{name}", key))
        else:
            yield f"/mcp/{name}, closed: 403 even with the master key", outside(f"/mcp/{name}", key)[0] == 403

    # An open server first, if any: its name must not carry another one in.
    a, b = ([n for n in public if n != "whoopy"] + ["docs"])[0], "whoopy"
    for path in ("/mcp", "/mcp/sse", "/mcp/proxy", "/mcp/enabled", f"/mcp/{a},{b}", f"/mcp/{a}%2C{b}",
                 f"/mcp/{a}/x", f"/mcp/{a}%2F..%2F{b}", f"/{a}/mcp", "/mcp-rest", "/v1/mcp/server",
                 "/ui/mcp/", "/public/mcp_hub"):
        yield f"{path} 403 with the master key", outside(path, key)[0] == 403

    yield "/v1/models 401 without a key", outside("/v1/models", post=False)[0] == 401
    status, body = outside("/v1/models", key, post=False)
    yield "/v1/models 200 with a key", status == 200 and '"data"' in body


def tick(outside, key, web):
    if "whoopy" in opened(web):
        stop("/mcp/whoopy is open already: untick it first, or leave it and skip this check")

    def switch(public):
        return call(f"{web}/whoopy/mcp-public", headers={"X-Whoopy": "1"},
                    body={"name": "whoopy", "public": public})[0] == 200

    yield "/mcp/whoopy, closed: 403 with the master key", outside("/mcp/whoopy", key)[0] == 403
    try:
        yield "it is opened", switch(True)
        yield "/mcp/whoopy, open: 401 without a key", outside("/mcp/whoopy")[0] == 401
        yield "/mcp/whoopy, open: lists its tools with one", lists_tools(outside("/mcp/whoopy", key))
    finally:
        switch(False)
    yield "it is closed again", "whoopy" not in opened(web)
    yield "/mcp/whoopy, closed again: 403 with the master key", outside("/mcp/whoopy", key)[0] == 403


def main():
    # Turned into an exit, so that the cleanups run.
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda *_: sys.exit(1))
    key, domain = env("LITELLM_MASTER_KEY"), setting("domain")
    if not key or not domain:
        stop("the master key or the domain cannot be read")
    web = f"http://127.0.0.1:{setting('port_web')}"
    with tunnel(domain) as outside:
        report(tick(outside, key, web) if "--tick" in sys.argv[1:] else read_only(outside, domain, key, web))


main()
