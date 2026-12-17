"""Check the status page's Providers and MCP Servers tabs, in headless
Chromium on the daemon's loopback port. Run from the project root on the
server, with passwordless sudo:

    PLAYWRIGHT_BROWSERS_PATH=/var/cache/ms-playwright \
      uv run -q --no-project --with playwright==1.62.0 python -I tests/live/page.py [--admin]

The page's /v1/, /v2/ and /model/ calls are sent to LiteLLM's port, as nginx
does. Read-only by default: signed out of the admin page, both tabs ask to
sign in and show no form, the Status tab fills in, and no script error.

--admin is disruptive. It signs in to the admin page as the admin user
(POST /login with UI_USERNAME and UI_PASSWORD, never the master key in the
cookie), which makes LiteLLM a dashboard session valid 24 h. Then: the MCP
list marks `whoopy` as from the package; a test server `whooptest`, the
daemon's own MCP address and token, added on the page answers at
/mcp/whooptest with a key and goes when removed; the package's `ollama/*` row
has no Remove, the prefix `ollama` is refused without a request, and a
127.0.0.1 address shows the loopback warning. The test server is deleted at
the end even when a check fails.

Prints one line per check and exits 1 if any fails.
"""

import json
import os
import re
import sys

from playwright.sync_api import Error, sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _live import env, http, report, setting  # noqa: E402

TEST = "whooptest"
MCP = {"Accept": "application/json, text/event-stream"}


def text(page, selector, contains):
    """Whether the element comes to hold the text."""
    try:
        page.locator(selector).filter(has_text=contains).wait_for(timeout=15_000)
        return True
    except Error:
        return False


def servers(litellm, key):
    status, _, body = http(f"{litellm}/v1/mcp/server", key=key)
    return json.loads(body) if status == 200 else []


def tools(litellm, key, name):
    status, _, body = http(f"{litellm}/mcp/{name}", key=key, headers=MCP,
                           body={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    m = re.search(r'"tools"\s*:\s*\[(.*)\]', body, re.S)
    return status == 200 and bool(m and m.group(1).strip())


def signed_out(page, web):
    page.goto(web + "/#providers")
    yield "Providers asks to sign in", text(page, "#prov-add-message", "Sign in to the admin page")
    yield "Providers shows no form signed out", page.locator("#prov-add").is_hidden()
    page.goto(web + "/#mcp-servers")
    yield "MCP Servers asks to sign in", text(page, "#add-message", "Sign in to the admin page")
    yield "MCP Servers shows no form signed out", page.locator("#mcp-add").is_hidden()
    page.goto(web + "/")
    try:
        page.wait_for_function("document.getElementById('state').textContent !== 'Checking…'", timeout=15_000)
        yield "the Status tab fills in", True
    except Error:
        yield "the Status tab fills in", False


def signed_in(page, web, litellm, key):
    form = {"username": env("UI_USERNAME"), "password": env("UI_PASSWORD")}
    r = page.context.request.post(f"{litellm}/login", form=form, max_redirects=0)
    yield "the admin user signs in", r.status in (200, 303) and any(
        c["name"] == "token" for c in page.context.cookies(litellm))

    # From the signed-out tabs this is a hash change: reload so the page reads the new session.
    page.goto(web + "/#mcp-servers")
    page.reload()
    row = page.locator("#mcp-list tr", has_text="/mcp/whoopy")
    if setting("whoopy_mcp") != "off":
        yield "/mcp/whoopy is listed from the package", text(page, "#mcp-list", "from the package") \
            and row.get_by_role("button", name="Remove").count() == 0
    page.fill("#mcp-add input[name=name]", TEST)
    page.fill("#mcp-add input[name=url]", f"http://127.0.0.1:{setting('port_mcp')}/mcp")
    page.fill("#mcp-add input[name=token]", env("WHOOPY_MCP_TOKEN"))
    page.click("#mcp-add button[type=submit]")
    yield f"the page adds /mcp/{TEST}", text(page, "#add-message", f"Added: /mcp/{TEST}")
    yield f"/mcp/{TEST} lists tools with a key", tools(litellm, key, TEST)
    page.locator("#mcp-list tr", has_text=f"/mcp/{TEST}").get_by_role("button", name="Remove").click()
    yield f"the page removes /mcp/{TEST}", text(page, "#mcp-message", f"Removed {TEST}")
    yield f"/mcp/{TEST} is gone from LiteLLM", TEST not in {s.get("server_name") for s in servers(litellm, key)}

    page.goto(web + "/#providers")
    if setting("ollama_url"):
        row = page.locator("#prov-list tr", has_text="ollama/*")
        yield "ollama/* is listed from the package, no Remove", text(page, "#prov-list", "ollama/*") \
            and row.first.get_by_text("from the package").count() == 1 \
            and row.first.get_by_role("button", name="Remove").count() == 0
    page.fill("#prov-add input[name=prefix]", "ollama")
    page.fill("#prov-add input[name=url]", "http://127.0.0.1:9/v1")
    yield "a 127.0.0.1 address shows the loopback warning", page.locator("#prov-loopback").is_visible()
    page.click("#prov-add button[type=submit]")
    yield "the prefix ollama is refused", text(page, "#prov-add-message", "ollama/* is taken")


def main():
    admin = "--admin" in sys.argv[1:]
    web = f"http://127.0.0.1:{setting('port_web')}"
    litellm = f"http://127.0.0.1:{setting('port')}"
    key = env("LITELLM_MASTER_KEY")
    results, problems = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context().new_page()
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        # As nginx does: these paths go to LiteLLM, the rest to the daemon.
        page.route(re.compile(re.escape(web) + r"/(v1|v2|model)/"),
                   lambda route: route.fulfill(response=route.fetch(
                       url=litellm + route.request.url[len(web):])))
        try:
            results += signed_out(page, web)
            if admin:
                results += signed_in(page, web, litellm, key)
        finally:
            for s in servers(litellm, key):
                if s.get("server_name") == TEST:
                    http(f"{litellm}/v1/mcp/server/{s['server_id']}", key=key, method="DELETE")
            browser.close()
    results.append(("no script error on the page", not problems))
    report(results)


if __name__ == "__main__":
    main()
