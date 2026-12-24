<p align="center"><img src="doc/logo.svg" width="160" alt="Whoopy"></p>

# Whoopy, an AI gateway for YunoHost

One authenticated API for the model servers on your local network: Ollama,
llama.cpp, vLLM, LM Studio or any OpenAI-style one. Whoopy wraps the
[LiteLLM](https://github.com/BerriAI/litellm) proxy, and can wake the machine
they run on by Wake-on-LAN when a request needs it.

## Features

- **An OpenAI-style API** at `/v1` (chat, completions, embeddings, models),
  plus Anthropic-style `/v1/messages`, with keys made in LiteLLM's admin page.
- **Ollama's models by name**, if you give an Ollama address: chat models as
  `ollama/<name>`, embedding models as `ollama-embed/<name>`.
- **Other model servers** with an OpenAI-style API (llama.cpp, vLLM, LM
  Studio, Speaches), added on the status page's Providers tab.
- **Optional Wake-on-LAN**: a request for a sleeping AI machine waits while
  it wakes. Requests arriving together share one wake.
- **A status page** at `/`: is the AI machine asleep, starting or ready, a
  Wake button, the model servers, the wake settings, and links to LiteLLM's
  admin page and API reference.
- **Confined by default**: no internet access, root-owned code, a pinned and
  hash-checked LiteLLM.
- **Optional MCP servers** for AI clients, local network only by default: the
  AI machine's wake and status tools at `/mcp/whoopy`, and any other MCP server you add.

## Install

Needs YunoHost 12.1 or later on arm64, network access during install, upgrade
and restore, and a model server on the local network: Ollama, or any server
with an OpenAI-style API. Wake-on-LAN on its machine's network card is needed
only to wake it.

```bash
sudo yunohost app install https://github.com/gigaturbo/whoopy_ynh
```

Then follow the [first steps](doc/POST_INSTALL.md), also shown at the end of
the install.

## Usage

With a key made in LiteLLM's admin page (`/ui/`):

```bash
curl https://<domain>/v1/chat/completions \
  -H "Authorization: Bearer <key>" \
  -H "Content-Type: application/json" \
  -d '{"model": "ollama/<name>", "messages": [{"role": "user", "content": "Hello"}]}'
```

## Documentation

- [First steps](doc/POST_INSTALL.md): from a fresh install to a first answer
- [Administration](doc/ADMIN.md): where each setting lives, the master key, everyday commands
- [API and models](doc/api.md): the paths, who reaches each, model names, other model servers
- [Configuration](doc/config.md): every setting and its default
- [MCP servers](doc/mcp.md): the tools at `/mcp/whoopy`, adding others
- [Security](doc/security.md): how the app is confined

## Latest release

**0.9.1** (2026-12-22), packaged as `0.9.1~ynh2` (2026-12-24) with a LiteLLM
security fix. See the [changelog](CHANGELOG.md) for what changed.

## License

MIT, see [LICENSE](LICENSE).
