# Configuration

Every setting, where it is changed, and its default. Settings that change
after install live in two places, split by who may change them.

- **The status page** (`/`, its Config tab): how the wake behaves and how long
  a model stays loaded. Anyone in the group allowed to open the page may
  change them, and a change applies to the next request.
- **The config panel** (webadmin: Applications, Whoopy, Configuration): what
  guards Whoopy, YunoHost admins only.

## The status page

| Setting | Default | Effect |
|---|---|---|
| Wake the AI machine | off | wake it when a request arrives and it does not answer; off, requests go straight to it |
| Ready check address | empty | an address that answers once the machine is ready, e.g. `http://<host>:8080/v1/models` for llama.cpp; its host is the machine requests wake. Suggested from the servers LiteLLM knows. Empty: the Ollama address's `/api/version`; with no Ollama address, needed to wake the machine |
| MAC address | empty | its card with Wake-on-LAN enabled; needed to switch the wake on |
| Broadcast address, under "Change the broadcast and the wait" | `255.255.255.255` | where the wake packet goes; the subnet's own broadcast if the server has several networks |
| Seconds to wait, in the same fold | `90` | 10 to 540; empty is the default; past it the request fails with a 503 |
| Keep a model loaded | empty | after a request to an `ollama/` model through Whoopy, e.g. `5m`. Empty: Ollama's own setting. Embedding models always keep Ollama's own setting. A request that sets `keep_alive` itself keeps its own. |

The page's Wake button sends the wake packet and waits for the AI machine, with
these settings. They are kept in `/var/lib/whoopy/settings.json`, which
Whoopy's backup carries, with the MCP servers opened to the internet on the
MCP Servers tab (see [MCP servers](mcp.md)).

The same settings from the command line, applied at once with the
page's checks:

```bash
sudo /var/www/whoopy/bin/whoopy settings
sudo /var/www/whoopy/bin/whoopy settings --on --mac aa:bb:cc:dd:ee:ff --timeout 120 --keep-alive 5m
sudo /var/www/whoopy/bin/whoopy settings --check http://192.168.1.20:8080/v1/models --broadcast 192.168.1.255
sudo /var/www/whoopy/bin/whoopy settings --off --keep-alive ""
```

With no option it shows them; `--check ""` goes back to the Ollama address.
Only root may change them there. `/mcp/whoopy`'s `whoopy-settings` tool shows
them too, and changes nothing.

## The config panel

Set a value from the command line, a key at a time:

```bash
sudo yunohost app config set whoopy main.access.lan_ranges -v "<ranges>"
```

## Install questions

| Question | Effect |
|---|---|
| Domain | where Whoopy answers, at its root |
| Who may open the status page | the group behind the portal for `/`, default `admins` |
| Ollama server address | Ollama's own address, e.g. `http://192.168.1.10:11434`, or a proxy in front of Ollama with the prefix it puts Ollama under, e.g. `http://192.168.1.10:8080/ollama`. Empty if none: other servers are added on the Providers tab |
| Admin password | LiteLLM's admin page, user `admin` |

## Model servers

| Key | Default | Effect |
|---|---|---|
| `main.ollama.ollama_url` | set at install | Where Whoopy reaches Ollama: its own address, or a proxy in front of it and its prefix. No trailing slash. With outbound set to local networks, a private address. Empty: no `ollama/` and `ollama-embed/` models. |
| `main.ollama.llamacpp_url` | empty | llama.cpp's own address, or a proxy in front of it and its prefix (`http://192.168.1.10:8970/api/llamacpp`). No trailing slash. Its `/v1/models` gives the MCP tools' model list and the models in memory; the models are added on the Providers tab. Empty: no list. |
| `main.ai_key.ollama_key` | empty | The proxy's key, sent as a Bearer token on every call to the Ollama and llama.cpp addresses. Never shown; leave empty to keep it, type `none` to remove it. Ollama alone needs none. |

A proxy in front of Ollama must pass on Ollama's own `api/chat`, `api/tags`,
`api/show` and `api/version`, and `v1/embeddings`, and stream answers as they
come. Embedding models are called through `v1/embeddings`, because LiteLLM
sends no key on Ollama's own embedding route.

A proxy in front of llama.cpp must pass on `v1/models`, for the MCP tools.

## Access

| Key | Default | Effect |
|---|---|---|
| `main.access.outbound` | `lan` | `lan`: LiteLLM reaches local networks only. `any`: anywhere, needed for cloud providers. |
| `main.access.loopback_ports` | empty | ports on this machine LiteLLM may reach, separated by spaces: one for each MCP server or model added at `http://127.0.0.1:<port>`. The database, DNS and `/mcp/whoopy` are always allowed; any other local port is refused. |
| `main.access.lan_ranges` | the private networks | who may reach the [MCP routes](mcp.md); anyone else gets a 403 |
| `main.access.whoopy_mcp` | `all` | who may use the package's MCP server, `/mcp/whoopy`: `all` every key, `granted` the keys granted it in LiteLLM's admin page, `off` not published |
| `main.access.ui_password` | kept | a new admin password for LiteLLM's page; empty keeps it |
| `main.access.env_login` | on | allow the shared `admin` login. Turning it off is refused until an admin account of your own exists in LiteLLM's page. |

### LAN ranges

Addresses or networks separated by spaces, written into nginx; anything else
is refused. The default is the private networks: `127.0.0.0/8 ::1 10.0.0.0/8
172.16.0.0/12 192.168.0.0/16 fc00::/7`. A VPN with private addresses is
covered by it.

- **Add your public IPv6 prefix** if home devices use IPv6: their addresses
  are public, so the default misses them. Update it when your provider
  changes the prefix.
- **A home device reaching the server through the router's public IPv4**
  arrives from the router's LAN address, so it counts as local. The key is
  still required.

```bash
sudo yunohost app config set whoopy main.access.lan_ranges -v "127.0.0.0/8 ::1 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 fc00::/7 <your-prefix>/60"
```

## Master key

**Replace the master key** makes a new one. Scripts using the old master key
stop working; tokens made in the admin page keep working. From the command
line:

```bash
sudo yunohost app action run whoopy main.master_key.new_master_key
```
