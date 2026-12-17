Whoopy is installed at https://__DOMAIN__/. First steps:

1. **Sign in to LiteLLM's admin page**: https://__DOMAIN__/ui/, user `admin`, the password given at install.
2. **Make a key**: Virtual Keys, Create New Key. Copy it now: it is shown once.
{%- if ollama_url %}
3. **Call a model** with the key. `ollama/<name>` is any chat model your Ollama server has:
{%- else %}
3. **Add your model server** on https://__DOMAIN__/, Providers tab: a prefix such as `llama`, its OpenAI-style address (llama.cpp, vLLM, LM Studio), and its key if it asks for one. Then **call a model** with your key, as `<prefix>/<model>`:
{%- endif %}

   ```bash
   curl https://__DOMAIN__/v1/chat/completions \
     -H "Authorization: Bearer <key>" -H "Content-Type: application/json" \
     -d '{"model": "{% if ollama_url %}ollama{% else %}<prefix>{% endif %}/<name>", "messages": [{"role": "user", "content": "Hello"}]}'
   ```

   `curl https://__DOMAIN__/v1/models -H "Authorization: Bearer <key>"` lists the names.

4. **Optional, if the AI machine sleeps**: on https://__DOMAIN__/, Config tab, {% if not ollama_url %}enter the ready check address, an address that answers once it is ready (the Providers tab's servers are suggested), {% endif %}enter its MAC address, tick "Wake the AI machine when a request needs it", Save. Wake-on-LAN must be enabled on its network card.

Everything else (settings, commands, MCP servers, other model servers) is on Whoopy's page in the webadmin, and in the [documentation](https://github.com/gigaturbo/whoopy_ynh/tree/main/doc).
