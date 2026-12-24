# Manual checks

The tier-4 checks of `tests/checks.toml`: what a script cannot decide, done
by hand on a server with Whoopy installed. Each section is named after its
check. After a pass, record it from the repository root:

```bash
python3 tests/tools/checks.py pass <check> "<result line>"
```

`python3 tests/tools/checks.py status` says which ones a change has made
due. Installing, upgrading or removing the app interrupts every client of
the gateway: pick a quiet time.

Secrets never go on a command line, where `sudo` logs them: compare
fingerprints (`... | sha256sum | cut -c1-12`), never the values.

## page (T-P-5) · the status page through the domain

What it proves: an admin reaches every part of the page through the
YunoHost portal, and each part shows the real state.

1. In a browser, sign in to the portal as a YunoHost admin and open
   `https://<domain>/`.
2. Status tab: the AI machine's real state, and the check address it is
   judged by. With the machine asleep, press Wake: it ends "Awake after N s".
3. The LiteLLM Admin tab opens LiteLLM's page; LiteLLM API opens Swagger.
   `/v1/models` answers 200 with a key and 401 without.
4. Config tab: the wake settings load. Signed in to LiteLLM's admin page,
   the check address field suggests one address per server LiteLLM knows.
5. Save a value the daemon refuses (a broadcast address that is not one):
   the page shows the daemon's reason. Save a good value: it survives a
   reload, with no service restart (`journalctl -u whoopy`).
6. Type a check address of your own (a model server's `/v1/models`): the
   state stays right across a reload. Clear it again.

**Pass:** every step as described, at a desktop width and a phone width.
Whoopy's `tabs` and `tabs-admin` checks cover the same page signed out and
on loopback; this one is the portal and the look.

## install-no-ollama (T-P-7) · a fresh install without an Ollama address

What it proves: a server with no Ollama gets a working gateway, and the
page leads to adding a model server instead.

Needs an arm64 YunoHost with no Whoopy installed (the package is single
instance). The install alone runs in CI (`package-check`).

1. Install with the Ollama address left empty.
2. `config.yaml` holds no model. The first steps shown are the Providers
   ones. The Status tab says "No AI machine is set", with Wake hidden. A
   Save with the wake on is refused.
3. Add a model server on the Providers tab, then call `<prefix>/<model>`
   with a key: it answers.
4. Save that server's check address: the state follows it.
5. Remove the app.

**Pass:** every step as described.

## providers (T-P-6) · a real model server on the Providers tab

What it proves: a model server added on the page reaches LiteLLM, and its
removal leaves nothing behind. The form's refusals and the signed-out state
are the `tabs` and `tabs-admin` checks.

1. Signed in to LiteLLM's admin page (`/ui/`), open the Providers tab.
2. Add a model server at a LAN address, under a new prefix.
3. Within 5 min its models appear in `/v1/models` as `<prefix>/<id>`.
4. Remove it: it is gone from the tab and from `/v1/models`.

**Pass:** as described. Never put the master key in the page's cookie: the
page would pass where a real sign-in fails.

## package-check · the lifecycle in CI

What it proves: install, backup and restore, upgrade, and upgrade from the
last release, in YunoHost's own `package_check`, on a throwaway arm64
container.

1. Run the `package_check` workflow (`gh workflow run package_check`), or
   push a change to a file it covers. It takes about 20 min.
2. Read the result, the linter's errors included.

**Pass:** every test but the linter's passes. Record it with
`python3 tests/tools/checks.py ci package-check`, which reads the run and
refuses when a covered file changed since the commit it tested.

The containers' `10.x` addresses fall in `lan_ranges`, so CI cannot test
the LAN-only routes: that is `mcp-open`.

## backup-restore (T-P-3) · backup, removal and restore

What it proves: the live app's own state survives a restore. The
mechanics run in CI (`package-check`).

1. Note fingerprints of the settings, the master key and the MCP token.
   Before removing, see what `apt-get -s autoremove` would take with it.
2. `yunohost backup create --apps whoopy`, then remove the app, then
   restore it.
3. Compare the fingerprints, the virtual keys, the MCP servers and the
   models with what they were.

**Pass:** both services up, every fingerprint identical, `/v1/models` and
`/mcp/whoopy` answering.

## mcp-open (T-M-10) · the open MCP servers from outside the LAN

What it proves: from outside `lan_ranges`, only the MCP servers opened on
the page answer, each with a key.

From a machine outside the LAN (another site, or a phone on mobile data),
through the domain, with at least one server opened on the page:

1. An open server's `/mcp/<name>`: 401 without a key, its tools listed with
   one.
2. `/mcp/whoopy`: 403 even with the master key until its box is ticked; 401
   without a key once ticked; 403 again once unticked.
3. 403 for `/mcp`, `/mcp/sse`, `/mcp/proxy`, `/mcp/enabled`,
   `/mcp/<a>,<b>`, `/mcp/<a>%2C<b>`, `/mcp/<a>/x`, `/mcp/<a>%2F..%2F<b>`,
   `/<a>/mcp`, `/mcp-rest`, `/v1/mcp/server`, `/ui/mcp/`, `/public/mcp_hub`.
4. `/v1/models`: 200 with a key.

**Pass:** every answer as listed. Send the key from a file or stdin
(`curl -H @-`), not as an argument.

## docs · the docs say what the package does

What it proves: `README.md` and `doc/` still match what changed in the
files this check covers: the install questions, the panel, the routes, the
page, the commands and the tools.

1. `python3 tests/tools/checks.py why docs` lists what changed since the
   last pass.
2. Read each change, then every page that speaks of it.

**Pass:** no page says something the package no longer does, and nothing a
user meets goes unexplained.
