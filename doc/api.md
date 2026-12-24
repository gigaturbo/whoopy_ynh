# API and access

The addresses Whoopy answers on, who may reach each, and the model names.

## Who reaches what

| Path | Who | Guarded by |
|---|---|---|
| `/` | the group chosen at install | the YunoHost portal |
| `/ui/` | the same group | the portal, then LiteLLM's admin login |
| `/docs` | the same group | the portal (LiteLLM's Swagger) |
| `/v1`, `/chat/completions`, `/completions`, `/embeddings`, `/models` | anyone on the internet | a LiteLLM token |
| `/mcp` | the [LAN ranges](config.md#lan-ranges) only | a LiteLLM token |
| `/v1/mcp`, `/mcp-rest` | YunoHost admins, from the LAN ranges only | the portal, then a token |
| `/v1/tool`, `/v1/traces`, `/v1/decisions` | YunoHost admins | the portal, then a token |

Every MCP route, LiteLLM's admin page for MCP (`/ui/mcp/`) included, answers
403 outside the LAN ranges, except `/mcp/<name>` for a server opened
[from the internet](mcp.md#from-the-internet).

Tokens are made in LiteLLM's admin page (`/ui/`, Virtual Keys). The admin
login is user `admin` with the password set at install or in the
[config panel](config.md).

## The status page

The chip at the top right says whether the AI machine is awake, starting
(on, its server not ready yet), waking or asleep; without a saved MAC address,
reachable or not. Not set means there is no ready check address and no
Ollama address. Offline means the wake service does not answer. `/` has
four tabs and two links out:

- **Status:** the machine's state, the address it is checked at, whether
  requests wake it, its last wake, and a Wake button. Without a MAC address, a pointer to the Config tab
  instead of the button.
- **Providers:** the model servers LiteLLM knows, with a Remove button for
  the ones not from the package, and a panel to [add one](#other-model-servers). Both
  need you signed in to LiteLLM's admin page.
- **MCP Servers:** a table of the [MCP servers](mcp.md#adding-an-mcp-server),
  one row each, with who may reach it and its Token and Remove buttons; beside
  it on a wide screen, or in its Add section on a narrow one, a panel to add one. Both need you signed in
  to LiteLLM's admin page.
- **Config:** the [wake settings](config.md#the-status-page).
- **LiteLLM Admin** opens LiteLLM's admin page (`/ui/`) in a new tab, and
  **LiteLLM API** its API reference (`/docs`).

## Models

| Name | What |
|---|---|
| `ollama/<name>` | every chat model the Ollama server has, when an Ollama address is set |
| `ollama-embed/<name>` | its embedding models, the ones Ollama marks as such |
| `<prefix>/<id>` | the models of another server, once added (below): chat, embeddings or speech, whatever that server offers |

```bash
curl https://<domain>/v1/models -H "Authorization: Bearer <key>"
```

While the AI machine sleeps, this lists none of its models. A listing is
cached for 5 minutes, so they appear up to 5 minutes after a wake.

## Calls

OpenAI-style chat, completions, embeddings and models under `/v1`, and
Anthropic-style messages at `/v1/messages`.

```bash
curl https://<domain>/v1/chat/completions \
  -H "Authorization: Bearer <key>" \
  -H "Content-Type: application/json" \
  -d '{"model": "ollama/<name>", "messages": [{"role": "user", "content": "Hello"}]}'
```

With waking on, a request for a model on the sleeping AI machine waits while
it wakes, up to the timeout set on the
[status page](config.md#the-status-page); past it, the answer is a 503. With
waking off, the request goes straight to the server.

## Other model servers

Any server with an OpenAI-style API is added on the status page's Providers
tab (a prefix, its address, its key), in LiteLLM's admin page (`/ui/`,
Models), or once with the master key (see
[Administration](ADMIN.md#the-master-key)), from the server itself on
LiteLLM's port (`sudo yunohost app setting whoopy port`):

```bash
curl http://127.0.0.1:<port>/model/new -H "Authorization: Bearer <master key>" \
  -H "Content-Type: application/json" -d '{
    "model_name": "<prefix>/*",
    "litellm_params": {"model": "openai/*",
      "api_base": "http://<host>:<port>/v1",
      "api_key": "<its key, or any text if it asks for none>"}}'
```

Its models are then called as `<prefix>/<id>`.

| Server | Usual `api_base` | Add to `model_info` |
|---|---|---|
| llama.cpp (`llama-server`) | `http://<host>:8080/v1` | |
| vLLM | `http://<host>:8000/v1` | |
| LM Studio | `http://<host>:1234/v1` | |
| [Speaches](https://speaches.ai), speech and transcription | `http://<host>:8000/v1` | `"mode": "audio_transcription"` |

- **The prefix must not be the start of any model id.** For Speaches, whose
  ids start with `speaches-ai/`, use `audio/*`, not `speaches/*`.
- **On the AI machine**, the host of the Config tab's check address (by
  default the Ollama address's), a request to that server wakes it. A server
  on another machine is never woken.
- **On this machine** (`127.0.0.1`), add its port to the panel's
  [loopback ports](config.md#access) first.
- **Behind a proxy**, `api_base` is the proxy's address and prefix, and
  `api_key` its key. Its models are listed from that prefix's own `/models`.
- **A llama.cpp server with several models** (its router mode) serves chat
  and embeddings under one prefix: `<prefix>/<chat model>` on
  `/v1/chat/completions` and `<prefix>/<embedding model>` on `/v1/embeddings`.
  It loads a model on its first call, so that call takes longer.
