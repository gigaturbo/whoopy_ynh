"""Static check of conf/config.yaml, rendered as YunoHost's j2 does. Run from
the project root:

    python3 -I tests/check_config.py

With an Ollama address the two package routes are there, and with none the
model list is empty (F-W-5); the package's MCP server follows `whoopy_mcp`.
Each render must parse as YAML.

Prints one line per case and exits 1 if any fails.
"""

import sys

import jinja2
import yaml

with open("conf/config.yaml") as f:
    template = jinja2.Environment(keep_trailing_newline=True).from_string(f.read())

base = {"port_mcp": "8790", "env_login": "1"}
cases = [
    ("an Ollama address", {"ollama_url": "http://192.168.1.10:11434", "whoopy_mcp": "all"}, 2, True),
    ("no Ollama address", {"ollama_url": "", "whoopy_mcp": "all"}, 0, True),
    ("no Ollama address, MCP off", {"ollama_url": "", "whoopy_mcp": "off"}, 0, False),
]
failed = 0
for name, values, routes, mcp in cases:
    try:
        config = yaml.safe_load(template.render(**base, **values))
        got = [m["model_name"] for m in config["model_list"]]
        ok = len(got) == routes and ("mcp_servers" in config) == mcp
        detail = f"{len(got)} routes {got}, MCP server {'on' if 'mcp_servers' in config else 'off'}"
    except (yaml.YAMLError, KeyError, TypeError) as e:
        ok, detail = False, f"{type(e).__name__}: {e}"
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
sys.exit(1 if failed else 0)
