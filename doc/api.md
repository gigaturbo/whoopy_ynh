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
403 outside the LAN ranges.

Tokens are made in LiteLLM's admin page (`/ui/`, Virtual Keys). The admin
login is user `admin` with the password set at install or in the
[config panel](config.md).

## The status page

The chip at the top right says whether the Ollama server is awake, waking,
asleep, or out of reach (offline). `/` has three tabs and two links out:

- **Status:** whether the Ollama server is awake, its last wake, and a Wake
  button.
- **MCP Servers:** a table of the [MCP servers](mcp.md#adding-an-mcp-server),
  one row each, with who may reach it and its Token and Remove buttons; beside
  it, or below on a narrow screen, a panel to add one. Both need you signed in
  to LiteLLM's admin page.
- **Config:** the [wake settings](config.md#the-status-page).
- **LiteLLM Admin** opens LiteLLM's admin page (`/ui/`) in a new tab, and
  **LiteLLM API** its API reference (`/docs`).

## Models

| Name | What |
|---|---|
| `ollama/<name>` | every chat model Ollama has |
| `ollama-embed/<name>` | the same machine's embedding models, the ones Ollama marks as such |
| `audio/<id>` | a [Speaches](https://speaches.ai) server's transcription and speech models, once added as a database model (below) |
| anything else | the models added in LiteLLM's admin page (`/ui/`, Models) |

While the Ollama server sleeps, `/v1/models` lists none of its models. A
listing is cached for 5 minutes, so they appear up to 5 minutes after a wake.

## Calls

OpenAI-style chat, completions, embeddings and models under `/v1`, and
Anthropic-style messages at `/v1/messages`.

```bash
curl https://<domain>/v1/chat/completions \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"model": "ollama/<name>", "messages": [{"role": "user", "content": "Hello"}]}'
```

A request for a sleeping machine waits while it wakes, up to the timeout set
on the [status page](config.md#the-status-page). Past it, the answer is a 503.
Requests arriving together share one wake.

## Speaches

Any OpenAI-style server is added as a database model. For
[Speaches](https://speaches.ai), once, with the master key, from the server
itself on LiteLLM's port (the app's `port` setting), or in LiteLLM's admin
page (Models):

```bash
curl http://127.0.0.1:<port>/model/new -H "Authorization: Bearer <master key>" \
  -H "Content-Type: application/json" -d '{
    "model_name": "audio/*",
    "litellm_params": {"model": "openai/*",
      "api_base": "http://<speaches host>:8000/v1",
      "api_key": "<its key, or any text if it asks for none>"},
    "model_info": {"mode": "audio_transcription"}}'
```

Behind a proxy, `api_base` is the proxy's address and prefix, and `api_key`
its key. A model whose address is on the Ollama server's host wakes it, as
Ollama's do; one on another host is never woken.

The name's prefix must not be the start of `speaches-ai`. Speaches' model ids
start with their owner, `speaches-ai/`, and LiteLLM 1.106.6 adds the route's
prefix to a listed id only when the id does not already start with it. Under
`speaches/*`, Kokoro and Piper were listed without it, under names no route
matched.
