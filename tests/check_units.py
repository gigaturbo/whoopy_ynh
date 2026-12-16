"""Static check of the systemd units in conf/, before they are rendered.
Run from the project root:

    python3 -I tests/check_units.py

Pins the rules of both units that no probe from outside their cgroup sees:
the app's own user with no capability and no privilege gain, the photo and
snapshot folders out of sight, addresses allowed only on loopback and the
local networks, LiteLLM's outbound rule left to the panel (`outbound`), the
wake daemon denied everything else, and no secret in an Environment= line,
which `systemctl show` hands to any local account.

Prints one line per check and exits 1 if any fails.
"""

import sys

LITELLM, WAKE = "conf/systemd.service", "conf/wake.service"
LOCAL = {"localhost", "link-local", "multicast", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
         "fc00::/7", "255.255.255.255"}
HIDDEN = {"-/mnt", "-/media", "-/srv", "-/snapshots"}
SECRET_WORDS = ("KEY", "TOKEN", "PASSWORD", "SECRET", "SALT")


def settings(path):
    """{key: [values]} of a unit, each assignment added, an empty one clearing."""
    found = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if "=" not in line or line.startswith(("#", ";")):
                continue
            key, value = (part.strip() for part in line.split("=", 1))
            found[key] = found.get(key, []) + value.split() if value else []
    return found


def checks():
    for path in (LITELLM, WAKE):
        s = settings(path)
        yield f"{path}: runs as the app's user", s.get("User") == ["__APP__"] and s.get("Group") == ["__APP__"]
        yield f"{path}: no capability, no privilege gain", \
            s.get("CapabilityBoundingSet") == [] and s.get("NoNewPrivileges") == ["true"]
        yield f"{path}: the system read-only", s.get("ProtectSystem") == ["strict"]
        yield f"{path}: the photos and snapshots out of sight", HIDDEN <= set(s.get("InaccessiblePaths", []))
        allow = set(s.get("IPAddressAllow", []))
        yield f"{path}: allows only loopback and the local networks", bool(allow) and allow <= LOCAL
        yield f"{path}: no secret in Environment=", not any(
            w in v.split("=", 1)[0] for v in s.get("Environment", []) for w in SECRET_WORDS)
    s = settings(LITELLM)
    yield f"{LITELLM}: the outbound rule is the panel's", s.get("IPAddressDeny") == ["__IP_DENY__"]
    yield f"{LITELLM}: writes only its data folder", s.get("ReadWritePaths") == ["__DATA_DIR__"]
    s = settings(WAKE)
    yield f"{WAKE}: denies every other address", s.get("IPAddressDeny") == ["any"]
    yield f"{WAKE}: no netlink", s.get("RestrictAddressFamilies") == ["AF_INET", "AF_INET6", "AF_UNIX"]
    yield f"{WAKE}: no writable executable memory", s.get("MemoryDenyWriteExecute") == ["true"]
    yield f"{WAKE}: no home folder", s.get("ProtectHome") == ["true"]


def main():
    results = list(checks())
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed = sum(ok for _, ok in results)
    print(f"{passed} of {len(results)}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
