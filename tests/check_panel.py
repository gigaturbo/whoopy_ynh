"""Static check of config_panel.toml. Run from the project root:

    python3 -I tests/check_panel.py

A button sits alone in its section (B-P-3): the webadmin's Save skips any
section holding one, and that section's other fields reach scripts/config
empty, a `bind = "null"` one as the word `None`.

Prints one line per section and exits 1 if any fails.
"""

import sys
import tomllib

with open("config_panel.toml", "rb") as f:
    panels = tomllib.load(f)

failed = total = 0
for panel_id, panel in panels.items():
    if not isinstance(panel, dict):
        continue
    for section_id, section in panel.items():
        if not isinstance(section, dict):
            continue
        options = {k: v for k, v in section.items() if isinstance(v, dict)}
        buttons = [k for k, v in options.items() if v.get("type") == "button"]
        if not buttons:
            continue
        ok = len(options) == 1
        print(f"{'PASS' if ok else 'FAIL'} {panel_id}.{section_id}: the button {buttons[0]} sits alone"
              + ("" if ok else f" (with {', '.join(k for k in options if k != buttons[0])})"))
        failed += not ok
        total += 1
if not total:
    print("FAIL no button found in config_panel.toml")
    failed = 1
print(f"{total - failed} of {total}")
sys.exit(1 if failed else 0)
