"""Check the status page and the admin pages sit behind the portal, in headless
Chromium. Run from the project root on the server, with passwordless sudo:

    PLAYWRIGHT_BROWSERS_PATH=/var/cache/ms-playwright \
      uv run -q --no-project --with playwright==1.62.0 python -I tests/live/portal.py

An anonymous visit lands on the portal's login. The YunoHost user
`portaltest`, which is not in `whoopy.main` (admins), logs in (its password
is read from a root-only file, never printed) and is refused the page, its
API and LiteLLM's admin page. An admin's view is T-P-5.

Prints one line per check and exits 1 if any fails.
"""

import json
import subprocess
import sys

from playwright.sync_api import Error, sync_playwright

APP = "whoopy"
USER = "portaltest"
PASSWORD_FILE = "/root/.config/portal-test/password"


def sudo(*args):
    return subprocess.run(["sudo", "-n", *args], capture_output=True, text=True).stdout.strip()


def reaches(page, pattern, text=""):
    """Whether the page settles on a URL matching pattern, showing text.
    The portal redirects twice, the second time from its own script."""
    try:
        page.wait_for_url(pattern, timeout=15_000)
        if text:
            page.get_by_text(text).first.wait_for(timeout=15_000)
        return True
    except Error:
        return False


def checks(page, base, sso):
    info = sudo("yunohost", "user", "permission", "info", f"{APP}.main", "--output-as", "json")
    yield f"only admins are allowed {APP}.main", json.loads(info or "{}").get("allowed") == ["admins"]

    page.goto(base + "/")
    yield "an anonymous visit lands on the login", reaches(page, sso + "login**", "Log in")

    page.goto(sso + "login")
    page.fill("#username", USER)
    page.fill("#password", sudo("cat", PASSWORD_FILE))
    with page.expect_response(lambda r: r.url.endswith("/portalapi/login")) as login:
        page.click("button[type=submit]")
    yield f"{USER} logs in", login.value.status == 200 and reaches(page, sso, f"{USER}@")

    for path in ("/", "/whoopy/status", "/ui/"):
        page.goto(base + path)
        yield f"{USER} is refused {path}", reaches(page, sso + "?msg=access_denied")


def main():
    domain = sudo("yunohost", "app", "setting", APP, "domain")
    base = "https://" + domain + sudo("yunohost", "app", "setting", APP, "path").rstrip("/")
    # The portal lives on the main domain, not the app's.
    sso = "https://" + sudo("yunohost", "domain", "main-domain", "--output-as", "plain") + "/yunohost/sso/"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        results = list(checks(browser.new_context().new_page(), base, sso))
        browser.close()
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed = sum(ok for _, ok in results)
    print(f"{passed} of {len(results)}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
