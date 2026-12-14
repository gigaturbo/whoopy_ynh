"""Have the AI machine woken before LiteLLM sends it a request.

Loaded by LiteLLM from `litellm_settings.callbacks` ("whoopy_wake.handler"),
from the directory of config.yaml. The waking itself is done by the wake
daemon (whoopy-wake.service): this hook asks it over its socket, and the
daemon answers once the machine does, at once when waking is off, or with
503 when the wake fails. The daemon holds the shared wake, the wake settings (changed
on the status page) and the timers.

From the service environment:

    WHOOPY_OLLAMA_URL       Ollama's address, or a proxy's prefix in front of
                            it, or empty for none; its host is the AI machine
                            unless the page saves a check address
    WHOOPY_OLLAMA_KEY       the proxy's key, sent as Bearer ("none": no key)
    WHOOPY_SOCKET           the daemon's socket (default /run/whoopy/wake.sock)

Two entry points, because LiteLLM has two request paths:
- model calls go through the router, which hands `async_pre_call_check` the
  deployment it picked. Only a deployment whose api_base is on the AI
  machine's host wakes: Ollama, and any database model there, such as
  a Speaches server on the same machine. That host is the check address's,
  read from the daemon's settings, or the Ollama address's.
- a tool call reaches `async_pre_call_hook` as call_type "call_mcp_tool",
  and wakes only for a server in WAKE_MCP_SERVERS.

A tool listing reaches no hook (LiteLLM 1.106.6), so it never wakes: while
the machine sleeps, its servers are missing from the list. And LiteLLM refuses
a tool name it has never listed before any hook runs, so after a restart
while the machine sleeps, a call fails until a listing succeeds.

It refuses with 403 a model request whose `tools` name an MCP server of this
gateway (`litellm_proxy/mcp/<name>`, or an http(s) URL ending in
`/mcp/<name>`), whatever the caller: LiteLLM would list and run that server's
tools itself, behind `/v1`, where nginx's LAN rule and open list never apply.
MCP is reached at `/mcp/<name>` only. The test is LiteLLM's own, the one its
three gateway routes use, so a new URL form stays covered.

It sets the page's keep_alive on requests to the ollama/ and ollama-embed/
routes that carry none, read from the daemon at most every SETTINGS_TTL.
Ollama honours it on chat only: on ollama-embed/, which goes through its
OpenAI embeddings route, it keeps the model its own default time.

It also empties LiteLLM's static Ollama model list: while the machine sleeps,
/api/tags fails and /v1/models would list that instead ("ollama/llama2").
And it sorts the listing of the two wildcards: an Ollama model with the
"embedding" capability is listed under ollama-embed/ only, any other under
ollama/ only. Calls are not filtered. The ollama-embed/ list is built here
from /api/tags: that route goes through Ollama's OpenAI routes, and LiteLLM's
OpenAI listing drops the address's path, so it would ask the proxy's root.
For the same reason it lists any other OpenAI-style server whose address has
a path beyond /v1, such as a proxy's prefix, at `<api_base>/models` itself.
"""

import logging
import os
import time
from urllib.parse import urlsplit

import httpx
import litellm
from fastapi import HTTPException
from litellm.exceptions import ServiceUnavailableError
from litellm.integrations.custom_logger import CustomLogger
from litellm.proxy.auth import model_checks
from litellm.responses.mcp.litellm_proxy_mcp_handler import LiteLLM_Proxy_MCP_Handler

OLLAMA_URL = os.environ.get("WHOOPY_OLLAMA_URL", "").rstrip("/")
_key = os.environ.get("WHOOPY_OLLAMA_KEY", "")
OLLAMA_HEADERS = {"Authorization": f"Bearer {_key}"} if _key not in ("", "none") else {}
OLLAMA_HOST = urlsplit(OLLAMA_URL).hostname
SOCKET = os.environ.get("WHOOPY_SOCKET", "/run/whoopy/wake.sock")
# Past the daemon's longest timeout (MAX_TIMEOUT_S in its settings.rs), so its
# own 503 and reason arrive first.
WAIT_S = 540 + 10
# The model routes config.yaml points at Ollama.
OLLAMA_ROUTES = ("ollama/", "ollama-embed/")
SETTINGS_TTL = 10.0

# The `mcp_servers` names in config.yaml that run on the AI machine; none
# today. A server on this host, whoopy or any other, must never be listed.
WAKE_MCP_SERVERS: set[str] = set()

log = logging.getLogger("whoopy_wake")

# The fallback LiteLLM lists when Ollama's /api/tags fails (LiteLLM 1.106.6,
# OllamaModelInfo.get_models): a model this machine may not have.
litellm.models_by_provider["ollama"] = []

# The api_base of config.yaml's ollama-embed/* route. Matched exactly: other
# openai/ models on the Ollama server's host, such as a Speaches server, keep
# LiteLLM's own listing.
EMBED_BASE = f"{OLLAMA_URL}/v1" if OLLAMA_URL else None
# The embedding models, as ollama/<name>; None when /api/tags last failed.
# Fetched at most every TAGS_TTL, failures included: the listing runs inside
# LiteLLM's one worker, and a fetch from a sleeping machine stalls it.
TAGS_TTL = 60.0
_embedders: frozenset[str] | None = None
_fetched_at = -TAGS_TTL
_get_provider_models = model_checks.get_provider_models
# The ids each OpenAI-style server behind a path lists, by api_base, with the
# time they were fetched. Same TTL and reason as the embedders.
_listed: dict[str, tuple[float, list[str]]] = {}


def _fetch_embedders():
    global _embedders, _fetched_at
    if time.monotonic() - _fetched_at < TAGS_TTL:
        return _embedders
    _fetched_at = time.monotonic()
    try:
        tags = httpx.get(f"{OLLAMA_URL}/api/tags", headers=OLLAMA_HEADERS, timeout=3).json()["models"]
        _embedders = frozenset(
            f"ollama/{m['name']}" for m in tags if "embedding" in (m.get("capabilities") or ())
        )
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        _embedders = None
    return _embedders


def _fetch_ids(base, key):
    fetched_at, ids = _listed.get(base, (-TAGS_TTL, []))
    if time.monotonic() - fetched_at < TAGS_TTL:
        return ids
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    try:
        resp = httpx.get(f"{base}/models", headers=headers, timeout=3)
        resp.raise_for_status()
        ids = [m["id"] for m in resp.json()["data"]]
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        ids = []
    _listed[base] = (time.monotonic(), ids)
    return ids


def _provider_models(provider, litellm_params=None):
    """LiteLLM's wildcard expansion, each Ollama model under one route only.

    Replaces model_checks.get_provider_models (LiteLLM 1.106.6), which
    get_known_models_from_wildcard looks up at each call. LiteLLM's own list
    holds names, without the capabilities: those come from /api/tags here.
    The ollama/<name> names it returns for ollama-embed/* are renamed by
    LiteLLM, which swaps a known provider prefix for the route's.

    An OpenAI-style server whose address has a path beyond /v1 is listed at
    that path: LiteLLM 1.108.24 asks `<host>/v1/models` whatever the path
    (OpenAIGPTConfig._fetch_model_ids), which on a proxy lists another
    server's models. Its ids are returned bare, as LiteLLM's own are."""
    base = (getattr(litellm_params, "api_base", None) or "").rstrip("/")
    if provider == "openai" and base != EMBED_BASE and urlsplit(base).path not in ("", "/v1"):
        return _fetch_ids(base, getattr(litellm_params, "api_key", None))
    if not OLLAMA_URL:
        return _get_provider_models(provider, litellm_params)
    if provider == "openai" and base == EMBED_BASE:
        return sorted(_fetch_embedders() or ())
    models = _get_provider_models(provider, litellm_params)
    if not models or provider != "ollama_chat" or base != OLLAMA_URL:
        return models
    embedders = _fetch_embedders()
    if embedders is None:
        return models
    return [m for m in models if m not in embedders]


model_checks.get_provider_models = _provider_models


class WakeOnLan(CustomLogger):
    def __init__(self):
        super().__init__()
        self._client = httpx.AsyncClient(
            transport=httpx.AsyncHTTPTransport(uds=SOCKET),
            base_url="http://whoopy",
            timeout=WAIT_S,
        )
        self._settings_cache = {}
        self._settings_until = 0.0

    async def _settings(self):
        """The daemon's settings, {} when it does not answer."""
        if time.monotonic() < self._settings_until:
            return self._settings_cache
        try:
            resp = await self._client.get("/settings", timeout=2)
            settings = resp.json()
            self._settings_cache = settings if isinstance(settings, dict) else {}
        except (httpx.HTTPError, ValueError):
            self._settings_cache = {}
        self._settings_until = time.monotonic() + SETTINGS_TTL
        return self._settings_cache

    async def _ai_host(self):
        """The AI machine's host: the check address's, else Ollama's."""
        check = (await self._settings()).get("check_url") or ""
        return urlsplit(check).hostname if check else OLLAMA_HOST

    async def _not_awake(self):
        """None once the machine answers, or when nothing needs waking; else why not."""
        try:
            resp = await self._client.post("/ensure")
        except httpx.TimeoutException:
            return f"The AI machine did not answer within {int(WAIT_S)} s."
        except httpx.TransportError as err:
            # Daemon down or restarting: let the request through. If the
            # machine is awake it answers; if not, the client gets the connection error.
            log.error("whoopy-wake did not answer (%s); request sent unwoken", type(err).__name__)
            return None
        if resp.status_code == 200:
            return None
        try:
            reason = resp.json().get("reason") or "no reason given"
        except ValueError:
            reason = f"HTTP {resp.status_code}"
        return f"The AI machine did not wake: {reason}."

    async def async_pre_call_check(self, deployment, parent_otel_span):
        params = deployment.get("litellm_params") or {}
        host = urlsplit(params.get("api_base") or "").hostname
        if not host or host != await self._ai_host():
            return None
        reason = await self._not_awake()
        if reason is None:
            return None
        # The router turns this into an OpenAI-style 503 for the client.
        raise ServiceUnavailableError(
            message=reason, llm_provider="ollama", model=params.get("model") or ""
        )

    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        if call_type != "call_mcp_tool":
            tools = data.get("tools")
            if isinstance(tools, list) and LiteLLM_Proxy_MCP_Handler.should_use_litellm_mcp_gateway(tools):
                raise HTTPException(
                    status_code=403,
                    detail="MCP tools in a model request are refused here: call /mcp/<name> instead.",
                )
            model = data.get("model")
            if isinstance(model, str) and model.startswith(OLLAMA_ROUTES) and "keep_alive" not in data:
                keep_alive = (await self._settings()).get("keep_alive") or ""
                if keep_alive:
                    data["keep_alive"] = keep_alive
            return data
        # LiteLLM puts the server's alias or config name in mcp_server_name.
        if data.get("mcp_server_name") not in WAKE_MCP_SERVERS:
            return data
        reason = await self._not_awake()
        if reason is None:
            return data
        raise HTTPException(status_code=503, detail=reason)


handler = WakeOnLan()
