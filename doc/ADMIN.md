Whoopy is one authenticated API at https://__DOMAIN__/v1 for your model servers: Ollama{% if not ollama_url %} (none set here){% endif %}, and any OpenAI-style server you add. Waking the AI machine by Wake-on-LAN is optional.

## Where each setting lives

| What | Where | Who |
|---|---|---|
| Waking the AI machine, the ready check address, its MAC, the wait, how long a model stays loaded | https://__DOMAIN__/, Config tab | the group allowed on the status page |
| Other model servers (llama.cpp, vLLM, LM Studio) | https://__DOMAIN__/, Providers tab | the same group, signed in to LiteLLM's admin page |
| MCP servers, and which answer from the internet | https://__DOMAIN__/, MCP Servers tab | the same group, signed in to LiteLLM's admin page |
| The Ollama and llama.cpp addresses and their proxy key, network access, the admin password, the master key | this app's Configuration panel | YunoHost admins |
| Keys, users, models of other servers, spending limits | https://__DOMAIN__/ui/ | LiteLLM's admin login |

## The master key

LiteLLM's master key reaches everything. Use it for set-up commands only, never in a client.

```bash
sudo yunohost app setting whoopy master_key
```

Replace it with the Configuration panel's "Replace the master key" button. Keys made in the admin page keep working.

## Everyday commands

Is the AI machine awake, and how did the last wake go:

```bash
sudo /var/www/whoopy/bin/whoopy status
```

Wake it now, whether or not waking is switched on:

```bash
sudo /var/www/whoopy/bin/whoopy wake
```

Show the wake settings, or change some (see the [configuration](https://github.com/gigaturbo/whoopy_ynh/blob/main/doc/config.md)):

```bash
sudo /var/www/whoopy/bin/whoopy settings
sudo /var/www/whoopy/bin/whoopy settings --on --mac aa:bb:cc:dd:ee:ff
sudo /var/www/whoopy/bin/whoopy settings --check http://192.168.1.20:8080/v1/models
```

List the MCP servers:

```bash
sudo /var/www/whoopy/bin/whoopy mcp list
```

Read the logs of the gateway and of the wake service:

```bash
sudo journalctl -u whoopy -u whoopy-wake --since "1 hour ago"
```

## Other model servers

Any server with an OpenAI-style API (llama.cpp, vLLM, LM Studio, Speaches) is added on the status page's Providers tab, or in https://__DOMAIN__/ui/, Models. See [models](https://github.com/gigaturbo/whoopy_ynh/blob/main/doc/api.md#other-model-servers).

## MCP servers

MCP lets an AI client use tools, such as reading documents or searching the web. Whoopy publishes them at `https://__DOMAIN__/mcp/<name>`, to the local networks only by default. See [MCP servers](https://github.com/gigaturbo/whoopy_ynh/blob/main/doc/mcp.md).
