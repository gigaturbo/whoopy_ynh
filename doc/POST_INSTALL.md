Whoopy is installed at https://__DOMAIN__/. First steps:

1. **Sign in to LiteLLM's admin page**: https://__DOMAIN__/ui/, user `admin`, the password given at install.
2. **Make a key**: Virtual Keys, Create New Key. Copy it now: it is shown once.
3. **Call a model** with the key. `ollama/<name>` is any chat model your Ollama server has:

   ```bash
   curl https://__DOMAIN__/v1/chat/completions \
     -H "Authorization: Bearer <key>" -H "Content-Type: application/json" \
     -d '{"model": "ollama/<name>", "messages": [{"role": "user", "content": "Hello"}]}'
   ```

   `curl https://__DOMAIN__/v1/models -H "Authorization: Bearer <key>"` lists the names.

4. **Optional, if the Ollama server sleeps**: on https://__DOMAIN__/, Config tab, enter its MAC address, tick "Wake the Ollama server", Save. Wake-on-LAN must be enabled on its network card.

Everything else (settings, commands, MCP servers, other model servers) is on Whoopy's page in the webadmin, and in the [documentation](https://github.com/gigaturbo/whoopy_ynh/tree/main/doc).
