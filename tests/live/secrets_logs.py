"""Check no YunoHost log holds one of Whoopy's secrets (B-P-4), read-only.
Run from the project root on the server, with passwordless sudo:

    python3 -I tests/live/secrets_logs.py

The defaults in _common.sh, the master key button and the AI server's key
run untraced; with tracing on, YunoHost writes the values to
yunohost-cli.log, whose redaction covers the operation log only. The secrets
go to a mode-600 file for grep, never onto a command line.

Prints one line per check and exits 1 if any fails.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _live import env, report, sudo  # noqa: E402

LOGS = "/var/log/yunohost"
SECRETS = [("LITELLM_MASTER_KEY", "whoopy.env"), ("LITELLM_SALT_KEY", "whoopy.env"),
           ("UI_PASSWORD", "whoopy.env"), ("WHOOPY_MCP_TOKEN", "whoopy.env"),
           ("WHOOPY_OLLAMA_KEY", "whoopy.env")]


def in_no_log(secret):
    """grep and zgrep exit 1 when nothing matched; 0 is a match and 2 an
    error, both a failure."""
    with tempfile.NamedTemporaryFile("w", prefix="secret-") as f:
        f.write(secret + "\n")
        f.flush()
        plain = sudo("grep", "-rlFf", f.name, LOGS).returncode == 1
        rotated = sudo("find", LOGS, "-name", "*.gz").stdout.split()
        return plain and (not rotated or sudo("zgrep", "-lFf", f.name, *rotated).returncode == 1)


def checks():
    for key, file in SECRETS:
        value = env(key, file)
        if key == "WHOOPY_OLLAMA_KEY" and not value:
            continue  # optional: Ollama alone needs none
        yield f"{key} is set", len(value) >= 8
        if value:
            yield f"{key} is in no YunoHost log", in_no_log(value)


report(checks())
