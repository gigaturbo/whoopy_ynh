# BACKLOG

A first install on the server, proven end to end: a token reaches a model on
the sleeping Ollama server through its domain, and nothing is downloaded at
runtime.

## Categories

| Letter | Covers |
|---|---|
| `W` | Waking the Ollama server |
| `P` | The packaging, the lifecycle scripts and the config panel |
| `M` | The MCP server Whoopy publishes, and the other MCP servers it lists |
| `D` | The user documentation |

## Bugs

### B-P-23 · LiteLLM 1.108.24 lets any key take the master key

`open` `high` `filed 2026-12-24`

RISKS R35 on the server. The pin has published flaws, fixed upstream:

- **Any valid key can read the master key and the database address**
  (GHSA-6g5v-v6mm-qqfv, 9.9) or make itself admin and run code
  (GHSA-w3rf-r5cc-8jcg, 8.8). `/v1` faces the internet, so one leaked client
  key is enough. Fixed in 1.108.33, not in 1.108.32.
- **Without a key**: false spend in the records (GHSA-9wxp-g93x-vmcv, fixed in
  1.108.33), and `orjson` 3.13.0, read before the key check, with no fixed
  release. LiteLLM uses `meteorjson` instead from 1.108.30.
- **Likely not reachable here**: GHSA-p8hg-wgxh-3m7x needs an MCP server signed
  in by OAuth, GHSA-92r7-2f3m-h55v a team admin.

**Releases compared 2026-12-24:**

| Release | Published | Verdict |
|---|---|---|
| 1.108.32 | 12-16 | no: lacks the fixes above |
| **1.108.33** | 12-18 | **take it**: every fix, 7 days old on 12-25 |
| 1.108.34 | 12-23 | no: breaks guardrails and some spend logs |
| 1.108.35 | 12-23 | repairs .34, no security fix listed; too recent |
| 1.112.9, 1.113.7, 1.114.2 | 12-18, 12-19 | fixed, but past the Prisma port pin (1.111+) |
| 1.115.0 | 12-22 | same, and too recent |

1.108 is supported until about 2027-02-10. The next LTS line, 1.120, is due
about 2027-01-26 and needs `whoopy_prisma.py` to cover LiteLLM's own engine
start first.

**Checked on 1.108.33, unpacked, never run:** the aarch64 wheel matches its
hash, holds only `litellm/` and its dist-info, no `.pth`, and is attested by
LiteLLM's release workflow. A trial lock (others cut at 2026-12-17) gives 119
packages, `filelock` 4.6.1, no `orjson`, nothing in OSV. The MCP route, the
gateway test and the model listing the hook relies on are unchanged. Two new
database migrations, one-way.

**Do:**

1. Look at LiteLLM's blog and advisories again, then re-lock on 1.108.33.
2. Finish the "at each move of the pin" checks of `whoopy-kb`, the routes first.
3. Back up, upgrade, run tier 3 and the check `wake`: the undo is a restore.
4. Drop the `filelock` lines from the server's accepted advisories.

### B-P-24 · the advisory check misses LiteLLM's own advisories

`open` `medium` `filed 2026-12-24`

The check `advisories` asks OSV only. On 2026-12-24 OSV had none of the six
serious advisories LiteLLM published on GitHub on 12-18 and 12-23, so a lock
on 1.108.32 would have passed with B-P-23's worst flaws open.

**Fix:** the script also reads the GitHub advisories of `BerriAI/litellm` and
compares their version ranges with the pin.

## Features

None open.

## Tests

### T-P-7 · a fresh install without an Ollama address

`todo` `playtest` `filed 2026-12-13`

Install with the Ollama address left empty: no `ollama/` routes, the first
steps shown for that case, the page's "No AI machine is set", a model server
added on the Providers tab and called. Not run here: the package is single
instance and this server runs the live one.

The install itself now runs in CI (`package_check`, `default` suite): it
passed 2026-12-17 at `b9498cb`, the page answering and `/v1/models` 401. Left:
the page's state and a Providers server called, which need that install.

**Do:** `tests/manual.md`.

## Closed

- `B-M-22` fixed 2026-12-22 · `whoopy mcp --token-stdin` and the status page's two token fields refuse a token that is not visible ASCII before sending it (0.9.1~ynh1, released as `whoopy-0.9.1`, upgraded 2026-12-22): live, the `Address:`/`Token:` output and `a b` both refused with exit 1, no `PUT` in Whoopy's journal, only the server list's `GET`; in Chromium the add field refuses a space, a tab and `é` and still takes an empty value; `access`, `portal`, `tabs` passed after the upgrade
- `T-P-3` done `playtest` 2026-12-18 at `b5a76a7` · on 0.9.0~ynh3, nothing to autoremove: backup (140 MB), remove, restore; the master key, the MCP token and settings.json fingerprints identical, the same 7 virtual keys, the 6 MCP servers and 16 models; whoopy and whoopy-wake active, /v1/models 200 through the domain, /mcp/whoopy answering tools/list, the docs tools answering through it
- `T-P-5` done `playtest` 2026-12-18 at `60332b7` · 0.9.0 through the portal as an admin, at a phone and a desktop width: the Wake press from asleep ("Awake after 9 s."), `/v1/models` 401 without a key and 200 with one, the LiteLLM Admin and API tabs, a broadcast `192.168.1.300` refused with the daemon's raw reason, a good Save kept across a reload with no restart, a typed check address (Speaches' `/v1/models`) followed by the state across a reload, then put back. Signed in to `/ui/`, the Providers list loaded the 7 servers the suggestions are built from; the browser could not show the suggestion list itself. A unicast broadcast address is accepted, by design (any IPv4)
- `B-M-20` fixed 2026-12-17 · LiteLLM's semantic tool filter switched off in its database, where the admin page had saved it on with its defaults (`text-embedding-3-small`) since 2026-11-26; it could never act behind B-M-2's refusal. `PATCH /update/mcp_semantic_filter_settings`, no restart: `mcp_tool_search` unchanged, no `semantic` line in the journal after, where there was one ERROR and one warning every 30 s
- `B-M-19` fixed 2026-12-17 · `/mcp/<name>` is proxied to LiteLLM's `/<name>/mcp`, since its MCP sub-app gave `GET /mcp/docs` its Swagger page (0.9.0~ynh3, upgraded 2026-12-17): 24,304 such GETs that day from opencode and Claude Code, each 3067 bytes; after, every server's GET opens an event stream (`access` 21 of 21), `docs` lists its 10 tools with or without `?codemode=false`, 401 without a key
- `F-P-15` done 2026-12-17 · the status page follows pokestyle-ui rule 12 (0.9.0~ynh2, upgraded 2026-12-17): Servers and Add sections under 75em, (?) hints, short labels, the broadcast and the wait folded, a shade on the tab row; on a phone Providers 1389 to 863px and MCP Servers 2180 to 1578px with 3 and 4 servers; 117 mocked checks, `check_page.py` with no layout fault at six sizes, tier 3 `access`, `portal`, `tabs` passed
- `B-P-21` fixed 2026-12-17 · the linter refused `style = "warning"` on `new_master_key`; the button is `danger`, the panel check passes
- `T-M-11` done 2026-12-17 · automated as the check `tabs-admin` (tier 3, disruptive), its signed-out half in `tabs`; last by hand 2026-12-13 at `ff122c0`: signed out asks to sign in, `whoopy` from the package, a test server added with 4 tools, removed and gone
- `T-W-2` done 2026-12-17 · automated as the check `wake` (tier 3, disruptive); last passed 2026-12-14 at `7a197b8`: 503 in 21 s naming the AI machine, then 503 in 0 s, the settings restored
- `T-W-1` done 2026-12-17 · automated as the check `wake`; last passed 2026-12-14 at `7a197b8`: a chat from asleep 200 in 33 s, one resume, asleep again after 214 s
- `T-P-4` done 2026-12-17 · automated as the check `wake`; last passed 2026-12-14 at `7a197b8`: status asleep, the button woke it in 10 s, asleep again after 134 s; the page's Wake through the domain stays in T-P-5
- `B-P-9` closed 2026-12-16 · `tests/wake-playtest.sh` tells awake from asleep at the daemon's check address, any answer below 500, with the key only on the Ollama or llama.cpp address's host; it unloads and reads `/api/ps` only when an Ollama address is set, and leaves llama.cpp's models to froaky's keep-alive, its `/models/unload` being out of the model token's reach
- `F-M-18` done 2026-12-16 · the MCP tools `status` and `models` read llama.cpp's `/v1/models` at the panel's llama.cpp address (0.9.0~ynh1, upgraded 2026-12-16, tier 3 passed): "Awake. llama.cpp has in memory: gemma4-e4b-qat-64k." and its 7 listed models; the check address set to froaky's `/api/llamacpp/v1/models`, then the Ollama address emptied: no `ollama/` routes left, the aliases and `llamacpp/*` answering. Hidden models stay out of both lists, as froaky leaves them out of its own
- `F-P-14` done 2026-12-14 · `llamacpp/*`, a database model on `openai/*` at froaky's `/api/llamacpp/v1` with its model token (after B-P-8, 0.8.0~ynh2): its 7 models listed, chat 200, embeddings 768 dimensions through the wildcard with no extra route, a cold load of `gemma4-12b-qat-128k` in 19 s; RikkaHub moved (4 chats 200 on `llamacpp/gemma4-12b-qat-64k`; llama.cpp ignores `think: false`, `reasoning_effort: "none"` turns thinking off); Hermes left on `ollama/`, likely dropped; `doc/api.md` says which route serves what. The wake from asleep is T-W-1
- `B-P-8` closed 2026-12-14 · the hook lists an `openai/` route whose address has a path beyond `/v1` at `<api_base>/models` with its key, cached 60 s (0.8.0~ynh2, upgraded 2026-12-14, tier 3 passed): `llamacpp/*` lists its 7 models where LiteLLM listed Speaches', `froaky-speaches/*` unchanged
- `F-W-5` done 2026-12-13 · the Ollama address optional at install and in the panel: no Ollama routes when empty, an unset state on the page, the CLI and the MCP tools, a Save with the wake on and nothing to check refused, a wake with nothing to check failing at once; first steps through the Providers tab (0.8.0~ynh1)
- `F-P-13` done 2026-12-13 · `docs-transcribe` points at `openai/deepdml/faster-whisper-large-v3-turbo-ct2` (PATCH `/model/<id>/update`, same id and address); a French sentence spoken by Speaches through Whoopy came back word for word in 4.6 s, Speaches holding turbo
- `T-P-6` done `playtest` 2026-12-18 at `60332b7` · through the portal with LiteLLM's sign-in: a server added under `tp6` at the AI machine's llama.cpp `/v1`, its 7 models in `/v1/models` as `tp6/<id>` within 10 s, removed: gone from the tab and from `/v1/models`
- `F-W-4` done 2026-12-13 · a check address in the wake settings (empty: Ollama's `/api/version`), suggested from `/model/info` on the Config tab; asleep, starting and awake on the page, the CLI and the MCP tools; without a MAC, reachable or not and no Wake (0.7.0~ynh1)
- `F-P-12` done 2026-12-13 · a Providers tab lists, adds and removes `<prefix>/*` servers on `openai/*` with the `/ui/` sign-in; not LAN-only, since `/ui/` already manages models from anywhere (0.7.0~ynh1)
- `F-D-1` done 2026-12-13 · first steps in `doc/POST_INSTALL.md` and a short manual in `doc/ADMIN.md`, both shown by the webadmin; the README and the doc pages rewritten as a manual, Wake-on-LAN said optional
- `T-M-10` done `playtest` 2026-12-18 at `881077c` · 0.9.0 from the off-site backup server, `web` and `docs` open: 401 without a key, 3 and 10 tools with one; `/mcp/whoopy` 403 with the master key, 401 without a key once ticked, 403 again once unticked; 13 other `/mcp` forms 403; `/v1/models` 200
- `F-P-5` done 2026-12-04 · LiteLLM 1.108.24, its LTS line, with fixed dnspython, oauthlib and opentelemetry-api (0.6.0~ynh3, upgraded 2026-12-04): seven migrations, `access`, `mcp-gate`, `portal` and T-M-11 passed, parallel tool calls and embeddings through every route; not 1.111+, which starts Prisma's engine on a random port past `whoopy_prisma.py`; the wake playtest from asleep passed T-P-4, T-W-1 (chat 200 in 26 s, one resume) and T-W-2
- `T-P-1` done 2026-12-04 · automated as the check `access`, run after each install or upgrade: the API's key, the management routes sent to the portal, every MCP server's 401; the migrations at first start are not probed
- `T-M-8` done 2026-12-04 · automated as the check `access`: `/mcp/whoopy` lists its four tools with a key and `whoopy-status` answers; `whoopy-wake` is not called, as it would wake the AI server
- `T-M-7` done 2026-12-04 · automated as the check `access`: every MCP server LiteLLM lists 401s without a key, never sent to the portal; the tool calls of `/mcp/web` belong to cheruby-search-mcp
- `T-P-2` done 2026-12-04 · automated as the check `sandbox`: no download in the journal, LiteLLM's outbound rule refuses pypi.org in a probe unit, and the loopback table
- `B-M-18` closed 2026-12-01 · not Whoopy's: LiteLLM passes the servers' guides, `initialize` on `/mcp/docs` and `/mcp/web` returning each one's `instructions` in full; rikkahub never reads them (no `serverInstructions` in its code). Mitigated by the guides in the rikkahub assistant's system prompt; asked upstream in rikkahub's chat group 2026-12-01, the maintainer confirmed it, filed as rikkahub#2411 (https://github.com/rikkahub/rikkahub/issues/2411). A probe that fails after a LiteLLM restart leaves the first `initialize` without them
- `F-M-1` dropped 2026-11-29 · moved to `cheruby-recipes-mcp_ynh` under the same id, its own app
- `F-M-2` dropped 2026-11-29 · moved to `cheruby-recipes-mcp_ynh` under the same id, its own app
- `T-M-1` dropped 2026-11-29 · moved to `cheruby-recipes-mcp_ynh` under the same id, its own app
- `T-M-2` dropped 2026-11-29 · moved to `cheruby-recipes-mcp_ynh` under the same id, its own app
- `T-M-3` dropped 2026-11-29 · moved to `cheruby-recipes-mcp_ynh` under the same id, its own app
- `T-M-4` dropped 2026-11-29 · moved to `cheruby-recipes-mcp_ynh` under the same id, its own app
- `F-P-11` done 2026-11-29 · the MCP Servers tab shows the servers as a table (cards on a phone) and adds one from its own panel beside it; the Status tab no longer shows them (0.6.0~ynh2, upgraded 2026-11-29): `check_page.py` no fault at six sizes on three tabs against a stub with a package server, two added ones and an orphan open name; the Token row, Add's own message and the signed-out state driven in a browser; screenshots read; through the portal: T-P-5, T-M-11
- `F-W-3` done 2026-11-28 · Whoopy reaches Ollama through the AI server's proxy with its model token (0.6.0~ynh1): the address carries the proxy's prefix, the key is a panel setting, embeddings go through `v1/embeddings`; the four database models on the AI server moved with it and 11434 is closed to this host. Passed: the key in no YunoHost log, `/v1/models` sorted, streamed chat, embeddings, the MCP status and models tools, the wake playtest (T-W-1, T-W-2, T-P-4), and a PhotoPrism caption (`vision run --force -s openai` on one photo, 26 s, the same text as before by its fixed seed). The page's keep_alive does not reach embedders
- `B-P-7` closed 2026-11-28 · the docs and the hook's comment name the Speaches route `froaky-speaches/*`, and `doc/api.md` says why the prefix must not begin an owner name: no file names `speaches/` as the route any more
- `B-M-2` closed 2026-11-27 · the wake hook refuses with 403 a model request whose `tools` name an MCP server of the gateway, by LiteLLM's own `should_use_litellm_mcp_gateway`, whatever the origin (0.5.0~ynh2, upgraded 2026-11-27). Before: `/v1/responses` with a `litellm_proxy/mcp/docs` tool ran `docs-list_folder` and handed the model `docs`' write tools. After, master key on loopback: `/v1/responses`, `/v1/chat/completions` and `/v1/messages`, each with `litellm_proxy/mcp/docs` and `https://<domain>/mcp/docs`, 403 in under 1 s, background responses too, and through the domain from the LAN; the same routes without MCP tools 200. Not tried from outside the LAN: the refusal does not depend on the origin
- `F-M-17` done 2026-11-27 · `whoopy mcp list`, `add` and `update`, as root, the master key from `whoopy.env`, the token from a pipe, never a terminal (0.5.0~ynh1, released as `whoopy-0.5.0`, upgraded 2026-11-27): a `test` server added at `whoopy`'s own port answered at `/mcp/test` with 4 tools to an ungranted key; after `update --granted` that key was refused ("not allowed to access the requested MCP servers: test") and a granted key listed them; after `update --token-stdin` the granted key still did; an empty `update` and one on the package's `whoopy` refused; the server and both keys deleted
- `F-W-2` done 2026-11-27 · `whoopy settings` shows and changes the wake settings through the socket's `POST /settings`, root only by the peer's uid; `whoopy-settings` reads them over MCP (0.5.0~ynh1): as user `whoopy` 403 "Only root may change the settings here.", as root the timeout changed and put back, a 5 s timeout refused with the daemon's reason, the open servers kept; `whoopy-settings` answered through LiteLLM
- `F-M-16` done 2026-11-26 · the status page's Token button gives an MCP server a new token in place (`PUT /v1/mcp/server`, same `server_id`), so the keys granted it keep their grant (0.4.1~ynh5, upgraded 2026-11-26): through the portal the button took `web`'s current token, then a new one from `token --new`, and a granted key still searched through `/mcp/web`; against a stub in a browser at 390 and 1366 wide, the form sends `server_id`, `bearer_token` and the token, none for the package's server; `check_page.py` no fault at six sizes, signed out
- `B-P-6` closed 2026-11-26 · LiteLLM's user reaches on loopback only DNS, PostgreSQL, Prisma's query engine (pinned to `port_engine`), `port_mcp` and the panel's `loopback_ports`, by an nftables table on its uid (0.4.1~ynh4, at `02ab67e`): as user `whoopy` 5432, 8790, 8770 and 8792 open, 389, 6379, 8384, 443 and `::1` refused in 2 ms; `docs`, `web`, `flambyno` and `whoopy` list their tools, `embeddinggemma` on 8771 embeds. 0.4.1~ynh3 without the pin crash-looped LiteLLM for about 10 minutes (Prisma's random port refused). The only refusals left are Prisma trying `::1` before 127.0.0.1
- `F-W-1` done 2026-11-26 · the hook wakes the AI server for any model on its host, not only Ollama's; the `speaches/*` database model on froaky's model routes transcribed through the domain (200, segments and language), the test from asleep is T-W-1
- `F-P-10` done 2026-11-24 · the status page in the pokestyle look: Whoopy's dark palette, square pieces, the mascot header with the state as a chip (awake, waking, asleep, offline), LiteLLM links after Config with the new-page icon, the MCP servers beside the status from 75em; mascot and Fredoka served by nginx from `icons/` (0.4.0~ynh2, upgraded 2026-11-24): `check_page.py` no fault at six sizes on every tab against a stub in the up, waking and down states, offline only the stub's 500s, screenshots read; on the live daemon the same apart from the assets nginx serves; through the portal: T-P-5
- `F-M-15` done 2026-11-24 · the status page opens each MCP server to the internet with a box and switches it between every key and granted keys; the panel chooses who may use `/mcp/whoopy` (all, granted, off); the open list sits in the daemon's file, checked by nginx through `auth_request` with SSOwat's pass replaced in that location (0.4.0~ynh1, released as `whoopy-0.4.0`, upgraded 2026-11-24; `web docs` carried over): T-M-10, T-M-8, T-W-1, T-W-2, T-P-4, T-P-3 passed; the page's boxes checked in a browser (T-M-11)
- `F-M-14` done 2026-11-23 · the panel's `mcp_public` opens chosen MCP servers to the internet at `/mcp/<name>` exactly, a key still required, the rest LAN-only; checked on a throwaway nginx against the live LiteLLM with `web docs` from outside the LAN ranges: `/mcp/web`, `/mcp/docs` 401 without a key and list their tools with one, `/mcp`, `/mcp/whoopy` (even with the master key), `/mcp/web,whoopy`, `/mcp/web%2Cwhoopy`, `/mcp/web/x`, `/mcp/docs%2F..%2Fweb`, `/mcp/sse`, `/web/mcp`, `/v1/mcp/server`, `/ui/mcp/`, `/mcp-rest`, `/public/mcp_hub` 403 (0.3.0~ynh5, not yet installed: T-M-10)
- `B-M-1` closed 2026-11-23 · the status page's MCP section sends the `key` claim of LiteLLM's sign-in cookie, a JWT LiteLLM refuses as a Bearer (0.3.0~ynh2, upgraded 2026-11-23): with a real `/ui/` sign-in it lists, adds and removes servers, where 0.3.0~ynh1 said "session has expired"
- `F-P-9` done 2026-11-22 · the wake settings and `keep_alive` moved from the panel to the status page, kept by the daemon in `/var/lib/whoopy/settings.json` and applied live (0.3.0~ynh1, released as `whoopy-0.3.0`, upgraded 2026-11-22): the upgrade carried the panel's values (on, MAC, 120 s) and dropped them; the panel holds five fields and the master key button; `tests/wake-playtest.sh` passed T-P-4 (page wake in 10 s), T-W-1 (chat 200 in 27 s, one resume, `keep_alive` 3m from the page: the model expired 180 s later) and T-W-2 (503 in 21 s, then 0 s) with settings changed through the page and no restart; `/mcp/whoopy`, `web`, `docs` list 3, 2, 7 tools after it
- `B-P-5` closed 2026-11-23 · a restore or reinstall after a remove gives the left data folder to the new user (0.3.0~ynh3): with its 1,287 files set to a foreign id, an upgrade handed them back and LiteLLM started with no permission error. On 0.3.0~ynh2 a restore failed and rolled back on them
- `F-M-12` done 2026-11-22 · the package names no side app: web search, documents and `embeddinggemma` left the panel, the settings and `config.yaml` (0.2.0~ynh5, upgraded 2026-11-22); re-created in LiteLLM's database, `docs` with its old id: `/mcp/web` 401 without a token and searched with an ordinary key, `/mcp/docs` refused an ordinary key and listed its seven tools to a granted one, `embeddinggemma` 768 dimensions in 0.2 s with the desktop asleep, `/mcp/whoopy` lists its three tools; no token in YunoHost's logs. T-P-3 reopened
- `F-M-13` done 2026-11-22 · the status page lists, adds and removes MCP servers with the admin page's sign-in cookie (0.2.0~ynh5); checked offline in a browser against the live listing, T-M-11 open for the portal run
- `F-M-11` done 2026-11-22 · the gateway docs name every tool `<server>-<tool>`, as LiteLLM lists them (separator `-`); `/mcp/docs` lists its seven tools, write ones included, and links each side app's own `doc/mcp.md`
- `F-P-8` done 2026-11-22 · the master key button is `new_master_key`, like the side apps' `new_token`; also run as `yunohost app action run whoopy main.master_key.new_master_key`
- `F-M-9` done 2026-11-22 · the MCP routes (`/mcp`, `/mcp-rest`, `/v1/mcp`, `/<server>/mcp`, `/toolset/*/mcp`, `/public/mcp_hub`, `/api/v1/inspect/mcp`, and `/ui/mcp/`) answer only the panel's `lan_ranges`, 403 elsewhere; checked on a throwaway nginx against the live LiteLLM (0.2.0~ynh4, not yet installed: T-M-10)
- `B-P-4` closed 2026-11-21 · the token defaults and generated secrets run untraced, and so does the rotate button (0.2.0~ynh3, upgraded 2026-11-21): the new MCP token and the new master key have 0 lines in `yunohost-cli.log`; old master key 401, new 200, `/mcp/whoopy` lists its tools. 93 traced lines purged from `yunohost-cli.log`, `.1` and `.2.gz`. Salt key kept (nothing stored encrypted), search token not rotated
- `F-P-1` done 2026-11-21 · the hook empties LiteLLM's static Ollama list, so a failed `/api/tags` lists nothing instead of `ollama/llama2` (0.2.0~ynh2); checked against the installed LiteLLM with a dead address, not yet on the server. A listing is cached 5 min, so models appear up to 5 min after a wake
- `F-P-7` done 2026-11-21 · Whoopy's status page at `/`, served by the wake daemon: state, last wake, a Wake button (needs `X-Whoopy: 1`), tabs to `/ui/` and `/docs`, where `DOCS_URL` moved Swagger (0.2.0~ynh1, released as `whoopy-0.2.0`, upgraded 2026-11-20); T-P-5 passed
- `F-P-6` done 2026-11-20 · the wake, the panel's Wake button and an MCP server (`wake`, `status`, `models` at `/mcp/whoopy`) in one Rust daemon, `whoopy-wake.service`, the hook its client (0.1.0~ynh1, released as `whoopy-0.1.0`); T-W-1, T-W-2, T-P-3, T-P-4, T-M-8 passed; `tests/wake-playtest.sh` reruns the wake tests
- `F-P-4` done 2026-11-19 · the redrawn icon set from ynh-app-icons 0ca6205: `conf/logo.png`, the six favicons in `conf/icons/` and `doc/logo.svg` replaced, `logo_update/` deleted (~ynh13)
- `F-P-3` done 2026-11-19 · the desktop's embedding models as `ollama-embed/<name>`, LiteLLM's `ollama` provider at Ollama's address (~ynh12, upgraded 2026-11-19): `ollama/<name>` answered 400 to an embedding; through the new route 768 dimensions in 4 s, and cheruby-docs-mcp indexed 333 files in 3 min 47 s with it
- `F-M-8` done 2026-11-10 · the side apps are reached by an address and a password-type token pasted in the panel, never by reading their settings (~ynh9); documents are one `docs` server at `/mcp/docs` whose id stays that of `docs_<user>`, so grants carried over; Rikka Hub reached it with its ordinary key once `_<user>` was dropped from its URL; `/mcp/web` and `embeddinggemma` answer
- `B-P-3` closed 2026-11-10 · a webadmin Save no longer sets the admin password to `None`: each button in a section of its own (~ynh11, upgraded 2026-11-10; login and a password change from the panel both work)
- `B-P-2` closed 2026-11-10 · `whoopy.env` checksum dropped before each render since ~ynh7; the user's docs token rotated, the 2026-11-09 upgrade log and appconfbackup copy deleted; the old token gets 401 at the docs app, the new one passes through `/mcp/docs_<user>` (master key)
- `B-P-1` closed 2026-11-10 · the `/ollama` pass-through is dropped, with its permission URL and its wake path: only the master key could use it, the grant being Enterprise-only (~ynh8, upgraded 2026-11-10; `/ollama` gone from the portal's URL list)
- `F-M-7` done 2026-11-10 · `/mcp/web` served by the cheruby-search-mcp app on this server, its address and token read from its settings (~ynh7); a search through the domain answered and woke nothing
- `F-P-2` done 2026-11-09 · `embeddinggemma`, the cheruby-docs-mcp app's EmbeddingGemma 300M on loopback, offered to every key when the documents are on (~ynh6); 768 dimensions through Whoopy, the Ollama machine stayed asleep
- `F-M-6` done 2026-11-09 · each user of `cheruby-docs-mcp` has a `docs_<user>` MCP server, read from that app's settings and switched on in the panel; only keys granted it by `object_permission.mcp_servers` reach it, which needs no Enterprise licence in 1.106.6; tested through the domain with a granted, an ordinary and no key
- `F-M-3` done 2026-11-07 · models search the web and read pages through `/mcp/web`, served by the `ai-websearch-mcp` package on the desktop; a tool call wakes it, a listing does not
- `T-M-6` done `playtest` 2026-11-07 at ai-websearch-mcp `12c535d` · installed by `paru -Ui` (searxng-git built from the AUR); both services up; from the Pi, real results, a public page read under the block, LAN and loopback refused, 401 without the token
- `T-M-5` done `spec` 2026-11-07 at ai-websearch-mcp `d89aa79` · `python tests/check_server.py` on the desktop: all 8 checks pass
