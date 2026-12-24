# MCP servers

MCP lets an AI client use tools: wake the AI machine, read documents,
search the web. Whoopy publishes each MCP server at `https://<domain>/mcp/<name>`.
All of this is optional: the model API works without it.

A client adds a server over Streamable HTTP, at `https://<domain>/mcp/<name>`,
with a Whoopy key as Bearer. A call without a key gets a 401.

## Who may call a server

A call needs both:

| Check | Default | Changed on |
|---|---|---|
| **Where from** | the [LAN ranges](config.md#lan-ranges) only; anyone else gets a 403 | the status page, MCP Servers tab, "From the internet" |
| **Which key** | every key | the same tab, "Every key"; untick it to allow only the keys granted the server (LiteLLM's admin page, Virtual Keys, a key's MCP servers) |

A model request under `/v1` cannot use the MCP servers: one whose `tools`
name a server of this gateway is refused with 403. The client calls
`/mcp/<name>` itself.

## From the internet

Away from home, either connect through the VPN, or
tick the server's "From the internet" box. Then:

- **Use exactly `/mcp/<name>`.** Other forms of the address
  (`/<name>/mcp`, `/mcp/web,docs`, `/mcp/<name>/...`) answer 403 from
  outside, and so do the bare `/mcp` and the routes that add or change a
  server.
- **Make a key per outside client**, granted only the servers it needs.
  Never use the master key away from home: it reaches every server.
- **A server's write tools are open too.** A key granted `docs` from outside
  can write files.
- **Keep server names apart from MCP access groups.** LiteLLM reads a name
  with no server as an access group's, and would open that group's servers.
- **If the wake service is down**, outside calls fail (500); the LAN ranges
  still get in.

## Tool names

Each tool is named `<server>-<tool>`: LiteLLM puts the
server's name and a `-` in front of the name the app gives it. The tables
below use that full name. Each app's own documentation uses the bare name
(`read_file` there is `docs-read_file` here).

## The AI machine (`/mcp/whoopy`)

Published by the package. Who may use it (every key, granted keys, or
nobody) is the config panel's
[package MCP server](config.md#access) setting; it cannot be removed from
the status page. From the internet: its box on the status page, as any other.

The model list comes from the config panel's llama.cpp server address
(its `/v1/models`); without one, `whoopy-models` says none is set and
`whoopy-status` leaves the models out. A model
the server leaves out of its list is left out of both.

| Tool | Does |
|---|---|
| `whoopy-wake` | wakes the machine and waits for its ready check address to answer |
| `whoopy-status` | awake, waking, starting, asleep or not set, the models llama.cpp has in memory, last wake |
| `whoopy-models` | the models llama.cpp lists |
| `whoopy-settings` | the wake settings and the servers open from the internet |

Only `whoopy-wake` wakes the machine. None changes a setting: that is the
status page's and the command line's.

## Adding an MCP server

Any other MCP server, such as an app on this machine that publishes its own
on loopback, is added on Whoopy's status page (its MCP Servers tab), or in LiteLLM's
admin page (`/ui/`, MCP Servers) for the finer settings, never in the
package. The status page acts with your admin page session: sign in to `/ui/`
first. Both work from the LAN ranges only.

- **Name:** lower-case letters, digits and `_`, up to 32. Avoid `sse`, `proxy`
  and `enabled`: those cannot be opened to the internet.
- **Address:** its Streamable HTTP URL, e.g. `http://127.0.0.1:<port>/mcp`.
  A port on this machine must first be added to the config panel's
  loopback ports, or LiteLLM cannot reach it. The same goes for a model
  served on this machine.
- **Authentication:** Bearer token, the one that app gives. LiteLLM stores it
  encrypted in its database.
- **Who:** every key, or only the keys it is granted to (per key in the
  admin page, the key's MCP servers). Changed later with its "Every key" box.
- **A new token** (the app rotated it) goes in with the server's Token
  button. The server stays the same, so the keys granted it keep their grant;
  removing and re-adding it would lose them.

It is then served at `/mcp/<name>`, its tools named `<server>-<tool>`. A
server that runs on the AI machine does not wake it: only `/mcp/whoopy`
does.

### From the command line

On the server, as root. The command reads LiteLLM's master key from
Whoopy's root-only env file; a token is read from stdin, never from the
command line, which every local user can see.

```bash
sudo /var/www/whoopy/bin/whoopy mcp list
read -rs t && printf '%s' "$t" | sudo /var/www/whoopy/bin/whoopy mcp add docs http://127.0.0.1:8770/mcp --token-stdin
sudo /var/www/whoopy/bin/whoopy mcp update docs --granted
read -rs t && printf '%s' "$t" | sudo /var/www/whoopy/bin/whoopy mcp update docs --token-stdin
unset t
```

`read -rs` takes the token without showing it or writing it to a file; the
command refuses a token typed straight at it. It also refuses a token
holding a space, a line break or an accented letter, before sending
anything: pipe the token alone, not the whole output of the tool that
printed it. The status page's token fields refuse the same.

`add` uses the status page's settings: Streamable HTTP, a Bearer token if
one is given, every key unless `--granted`. `update` changes only what it is
given (`--url`, `--every-key` or `--granted`, `--token-stdin`), so the keys
granted the server keep their grant. A loopback address gets a reminder of
the loopback ports. The package's own server cannot be changed there.

### With the API

LiteLLM's own `/v1/mcp/server` route does the same with the
[master key](ADMIN.md#the-master-key). Call it from the server itself, on
LiteLLM's port (`sudo yunohost app setting whoopy port`): through the domain,
the YunoHost portal asks for an admin's login first. See LiteLLM's API
reference at `/docs`.

```bash
curl http://127.0.0.1:<port>/v1/mcp/server -H "Authorization: Bearer <master key>"
```

Database servers travel in Whoopy's backup with the rest of the database.

## All of them (`/mcp`)

LiteLLM's own endpoint gathers every server a key may use, each tool
prefixed with its server's name.
