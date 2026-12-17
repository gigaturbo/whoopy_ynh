"""What the checks on the installed app share. Run on the server with
passwordless sudo. Secrets are read from the root-only env files into memory,
never onto a command line: sudo logs its arguments.
"""

import json
import subprocess
import sys
import urllib.error
import urllib.request

APP = "whoopy"
INSTALL = f"/var/www/{APP}"


def sudo(*args):
    return subprocess.run(["sudo", "-n", *args], capture_output=True, text=True)


def setting(key):
    return sudo("yunohost", "app", "setting", APP, key).stdout.strip()


def env(key, file="whoopy.env"):
    """A value of whoopy.env or wake.env, quotes stripped."""
    return sudo("sed", "-n", f"s/^{key}=//p", f"{INSTALL}/{file}").stdout.strip().strip("'\"")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def http(url, key=None, body=None, headers=None, timeout=30, method=None, read=True):
    """(status, response headers, body text) of one request, redirects not
    followed. A JSON body is sent as POST unless method says otherwise; key
    goes in as a Bearer token. read=False closes after the headers and
    returns an empty body, for a stream that stays open."""
    h = dict(headers or {})
    if key is not None:
        h["Authorization"] = f"Bearer {key}"
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with _opener.open(req, timeout=timeout) as r:
            return r.status, r.headers, r.read().decode(errors="replace") if read else ""
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode(errors="replace")


def report(results):
    """Print one line per check, then the count; exit 1 if any failed."""
    results = list(results)
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed = sum(ok for _, ok in results)
    print(f"{passed} of {len(results)}")
    sys.exit(0 if passed == len(results) else 1)
