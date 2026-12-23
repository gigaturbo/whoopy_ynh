"""Check the installed app's confinement (T-P-2, B-P-6), read-only. Run from
the project root on the server, with passwordless sudo:

    python3 -I tests/live/sandbox.py

Both services run. User `whoopy` reaches on loopback the ports its nftables
table opens, and is refused LDAP, Redis, the YunoHost API and `::1`, which
root reaches: a port nothing listens on would pass for the wrong reason.
LiteLLM's journal since its start holds no download. A transient unit with
LiteLLM's own outbound rule, read from the installed unit, reaches loopback
but not pypi.org (when the panel's `outbound` is not `any`).

Prints one line per check and exits 1 if any fails.
"""

import os
import socket
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _live import APP, report, setting, sudo  # noqa: E402

CONNECT = "import socket,sys; socket.create_connection((sys.argv[1], int(sys.argv[2])), 3)"
# LDAP, Redis, the YunoHost API.
CLOSED_PORTS = [389, 6379, 6787]
SYMBOLIC = {"localhost": "127.0.0.0/8 ::1/128", "link-local": "169.254.0.0/16 fe80::/64",
            "multicast": "224.0.0.0/4 ff00::/8"}


def connects(host, port, as_app):
    prefix = ["sudo", "-n", "setpriv", f"--reuid={APP}", f"--regid={APP}", "--clear-groups"] if as_app else []
    return subprocess.run([*prefix, "python3", "-I", "-c", CONNECT, host, str(port)],
                          capture_output=True).returncode == 0


def main_pid(unit):
    return subprocess.run(["systemctl", "show", "-p", "MainPID", "--value", unit],
                          capture_output=True, text=True).stdout.strip()


def in_unit(rules, host, port):
    """Whether a transient unit as the app's user, with these IPAddress lines,
    connects to host:port. systemd-run's -p takes no symbolic name, so they
    become the prefixes systemd.resource-control(5) gives them."""
    props = []
    for line in rules:
        key, words = line.split("=", 1)
        props += ["-p", key + "=" + " ".join(SYMBOLIC.get(w, w) for w in words.split())]
    return sudo("systemd-run", "--wait", "--collect", "--pipe", "--quiet", "-p", f"User={APP}", *props,
                "python3", "-I", "-c", CONNECT, host, str(port)).returncode == 0


def checks():
    for unit in (APP, f"{APP}-wake"):
        yield f"{unit} is running", main_pid(unit) not in ("", "0")

    opened = [5432, int(setting("port_engine")), int(setting("port_mcp"))]
    opened += [int(p) for p in setting("loopback_ports").split()]
    for p in opened:
        yield f"something listens on loopback port {p}", connects("127.0.0.1", p, as_app=False)
        yield f"the app reaches loopback port {p}", connects("127.0.0.1", p, as_app=True)
    for p in CLOSED_PORTS:
        yield f"the app is refused port {p}, which root reaches", \
            connects("127.0.0.1", p, as_app=False) and not connects("127.0.0.1", p, as_app=True)
    yield "the app is refused ::1, which root reaches", \
        connects("::1", 5432, as_app=False) and not connects("::1", 5432, as_app=True)

    since = subprocess.run(["systemctl", "show", "-p", "ActiveEnterTimestamp", "--value", APP],
                           capture_output=True, text=True).stdout.strip()
    journal = sudo("journalctl", "-u", APP, "--since", since, "--no-pager", "-o", "cat")
    yield "LiteLLM's journal since its start holds no download", \
        journal.returncode == 0 and bool(journal.stdout) and "download" not in journal.stdout.lower()

    if setting("outbound") == "any":
        return
    unit = sudo("cat", f"/etc/systemd/system/{APP}.service").stdout.splitlines()
    rules = [line for line in unit if line.startswith(("IPAddressAllow=", "IPAddressDeny="))]
    yield "the installed unit has its outbound rule", any(r.startswith("IPAddressDeny=") for r in rules)
    pypi = socket.getaddrinfo("pypi.org", 443, socket.AF_INET)[0][4][0]
    yield "this host reaches pypi.org", connects(pypi, 443, as_app=False)
    yield "LiteLLM's outbound rule reaches loopback", in_unit(rules, "127.0.0.1", 5432)
    yield "LiteLLM's outbound rule cannot reach pypi.org", not in_unit(rules, pypi, 443)


report(checks())
