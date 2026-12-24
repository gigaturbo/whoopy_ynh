# Changelog

## 0.9.1~ynh3 (2026-12-24)

- [x] **FIX** the config panel, the MCP server's description and the service names speak of the AI machine and of llama.cpp's models, no longer of the Ollama server (B-P-25)

## 0.9.1~ynh2 (2026-12-24)

- [x] **FIX** LiteLLM moves to 1.108.33, which closes published flaws: a client key could read the master key or become admin, and requests went through the flawed `orjson` before their key was checked (B-P-23)

## 0.9.1~ynh1 (2026-12-22)

- [x] **FIX** an MCP server token holding a space, a line break or an accented letter is refused before it is sent, by `whoopy mcp` and the status page, so LiteLLM no longer writes it to its log (B-M-22)

## 0.9.0~ynh3 (2026-12-17)

- [x] **FIX** an MCP client's listening stream on `/mcp/docs` stays open instead of getting LiteLLM's Swagger page and reconnecting every second (B-M-19)

## 0.9.0~ynh2 (2026-12-17)

- [x] **FEAT** the status page is shorter on a phone: Servers and Add sections on Providers and MCP Servers, help behind (?) hints, short field labels, the broadcast and the wait folded on Config (F-P-15)

## 0.9.0~ynh1 (2026-12-16)

- [x] **FEAT** the MCP tools list llama.cpp's models and those it has in memory, from a llama.cpp address set in the config panel, instead of Ollama's (F-M-18)

## 0.8.0~ynh2 (2026-12-14)

- [x] **FIX** a model server added behind a proxy's prefix lists its own models: it showed the models at the proxy's root instead

## 0.8.0~ynh1 (2026-12-13)

- [x] **FEAT** the Ollama address is optional: left empty, there are no `ollama/` models, other servers are added on the Providers tab, and the AI machine is the check address alone; the page says when none is set (F-W-5)

## 0.7.0~ynh2 (2026-12-13)

- [x] **FIX** the Providers tab lists one row per server: a `<prefix>/*` server showed one row per model, and Remove on any of them removed the whole server

## 0.7.0~ynh1 (2026-12-13)

- [x] **FEAT** the AI machine is checked at an address of your choice, suggested from the model servers LiteLLM knows, so a machine without Ollama can be woken; the page tells asleep, starting and awake, and without a MAC only whether it answers (F-W-4)
- [x] **FEAT** a Providers tab on the status page lists, adds and removes OpenAI-style model servers (F-P-12)
- [x] **DOC** first steps shown after install, a short admin manual in the webadmin, and the docs rewritten as a manual

## 0.6.1~ynh1 (2026-12-04)

- [x] **DOC** the page, the CLI, the MCP tools and the docs call the woken machine the Ollama server, and a proxy in front of Ollama a proxy; Speaches is added by its own address

## 0.6.0~ynh3 (2026-12-04)

- [x] **PKG** LiteLLM 1.108.24, the LTS line, with the fixed dnspython, oauthlib and opentelemetry-api; parallel tool calls through `ollama_chat/` keep their own index

## 0.6.0~ynh2 (2026-11-29)

- [x] **FEAT** the MCP Servers tab lists the servers as a table and adds one from its own panel; the Status tab no longer shows them

## 0.6.0~ynh1 (2026-11-28)

- [x] **FEAT** Whoopy reaches the AI server through its proxy: the address may carry the proxy's prefix, and a new panel setting holds the proxy's key
- [x] **PKG** embedding models go through Ollama's OpenAI route, which takes the key

## 0.5.0~ynh2 (2026-11-27)

- [x] **FIX** a model request can no longer run an MCP server's tools: MCP is reached at `/mcp/<name>` only, where the LAN rule applies

## 0.5.0~ynh1 (2026-11-27)

- [x] **FEAT** `whoopy mcp list`, `add` and `update` manage LiteLLM's MCP servers from the command line, the token read from stdin
- [x] **FEAT** `whoopy settings` shows and changes the wake settings from the command line, with the page's checks
- [x] **FEAT** `/mcp/whoopy` gains `whoopy-settings`, which shows the wake settings and changes nothing

## 0.4.1~ynh6 (2026-11-26)

- [x] **FEAT** the model list shows Ollama's embedding models under `ollama-embed/` only, and its other models under `ollama/` only

## 0.4.1~ynh5 (2026-11-26)

- [x] **FEAT** the status page changes an MCP server's token in place, so the keys granted it keep their grant

## 0.4.1~ynh4 (2026-11-26)

- [x] **FIX** LiteLLM reaches only the services on this machine it needs; the panel lists the ports of the MCP servers and models added here

## 0.4.1~ynh2 (2026-11-26)

- [x] **FEAT** a request to any model on the AI server wakes it, not only Ollama's: `speaches/*` through froaky transcribes from asleep

## 0.4.1~ynh1 (2026-11-24)

- [x] **FEAT** the page, the CLI and the MCP tools call the sleeping machine the AI server, since it runs more than Ollama

## 0.4.0~ynh2 (2026-11-24)

- [x] **FEAT** the status page takes the shared look of the family's pages: dark, the mascot in the header, the machine's state in a chip at the top right
- [x] **FEAT** on a wide screen the status page shows the MCP servers beside the status; LiteLLM's links open a new tab and say so

## 0.4.0~ynh1 (2026-11-23)

- [x] **FEAT** the status page opens each MCP server to the internet with a box, applied at once; the panel's list goes, and its servers stay open
- [x] **FEAT** the status page switches each MCP server between every key and granted keys
- [x] **FEAT** the panel chooses who may use `/mcp/whoopy`: every key, granted keys or nobody

## 0.3.0~ynh5 (2026-11-23)

- [x] **FEAT** the panel can open chosen MCP servers to the internet, at `/mcp/<name>` with a key; the others stay on the local networks

## 0.3.0~ynh4 (2026-11-23)

- [x] **FEAT** the status page has a tab each for MCP servers and the wake settings (Config); LiteLLM's are named LiteLLM Admin and LiteLLM API

## 0.3.0~ynh3 (2026-11-23)

- [x] **FIX** a restore or reinstall after removing the app no longer fails on the data folder the remove left behind

## 0.3.0~ynh2 (2026-11-23)

- [x] **FIX** the status page's MCP section works after signing in to the admin page, instead of saying the session expired

## 0.3.0~ynh1 (2026-11-22)

- [x] **FEAT** the wake settings and how long a model stays loaded move from the config panel to the status page, and apply without a restart
- [x] **PKG** the config panel keeps only the Ollama address, access and the master key; its Wake section goes, the page has one
- [x] **FIX** the wake daemon's `url` dependency moves to 2.5.9 (RUSTSEC-2026-0592)

## 0.2.0~ynh5 (2026-11-22)

- [x] **PKG** web search and documents leave the package and its panel: they, and any other MCP server or model, are added in LiteLLM's admin page
- [x] **FEAT** the status page lists, adds and removes MCP servers, with the admin page's sign-in
- [x] **DOC** how to add an MCP server, from the status page, the admin page or the API

## 0.2.0~ynh4 (2026-11-22)

- [x] **FEAT** the MCP routes answer the local networks only, set in the panel's LAN ranges; 403 from the internet
- [x] **PKG** the master key button is now `new_master_key`, like every other rotation button
- [x] **DOC** the user manual moves from the README into `doc/`
- [x] **DOC** every gateway tool is named `<server>-<tool>`; the documents server's seven tools are listed

## 0.2.0~ynh3 (2026-11-21)

- [x] **FIX** generated tokens and the master key rotation no longer appear in YunoHost's logs

## 0.2.0~ynh2 (2026-11-21)

- [x] **FIX** a sleeping Ollama machine lists no models, instead of a made-up `ollama/llama2`

## 0.2.0~ynh1 (2026-11-20)

- [x] **FEAT** a status page at `/`: the machine's state, its last wake, a Wake button
- [x] **FEAT** tabs to LiteLLM's admin page (`/ui/`) and the API reference, now at `/docs`

## 0.1.0~ynh1 (2026-11-20)

- [x] **FEAT** the wake moves to its own service, written in Rust, shared by requests, the panel and MCP
- [x] **FEAT** the Ollama machine as MCP tools at `/mcp/whoopy`: wake, status, models
- [x] **PKG** the version is Whoopy's own; upgrading from `1.106.6~ynh14` needs `--force`

Earlier releases were numbered after LiteLLM (`1.106.6~ynh1` to `~ynh14`) and
have no changelog.
