

# Decodo

## Purpose
Use Decodo with the user-connected `custom.decodo` credential.

## Tooling
`bin/` holds the service CLIs: `decodo-search.py`, `decodo-scrape.py`, `decodo-map.py`, `decodo-crawl.py`.

Python CLIs must import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py` and call `add_surrogate_to_request(...)`, `url_with_surrogate_query_param(...)`, or `url_with_surrogate_path_segment(...)` before authenticated requests, matching where the provider reads the key. If they use `urllib`, read JSON responses with `read_json_response(resp)` from the same helper instead of calling `resp.read()` directly. They must send only `hsurr:*` values, and only to the hosts below.

## Auth
The credential is already stored; nothing here collects one. Never ask the user to paste a raw key in chat, set a secret environment variable, pass a secret flag, or write an auth file.

A 401 or 403 is a question about the request before it is a question about the key. Check that the credential was attached at all: a request built without the helpers named under Tooling carries nothing, and that looks exactly like a wrong or under-scoped token. Only once a request that did carry the credential is still rejected, call `credentials.request_api_access` with `reconnect` to replace it. The connector is stored as `custom.decodo`.

## Operating Rules
1. Use this skill when the user asks for Decodo or this provider's API.
2. Restrict authenticated requests to: data.decodo.com.
   (The old restriction to api.decodo.com was wrong -- that host carries no
   Web Data API endpoints; every call 404'd there.)
3. Do not print, log, or persist raw credentials.
4. If auth is missing or rejected, follow the Auth section rather than asking for a key.

## Web Data API (launched 2026-10-12)
Single API key, Bearer auth, base host `https://data.decodo.com`:
- `POST /v1/scrape` with `{"target":"universal","url":"...","markdown":true}` -- page scrape
- `POST /v1/scrape` with `{"target":"google_search","query":"...","parse":true,"geo":"ca"}` -- web search (also bing_search, duckduckgo_search, ...)
- `POST /v1/map` / `POST /v1/crawl` -- site mapping / full crawls (paths per product endpoint names; verify live)

Response envelope: `{"results":[{"content":..., "status_code":..., "task_id":...}]}` --
payload under `results[0].content`.

Ref: Decodo's own agent-skills repo (references/api-curl.md) and
help.decodo.com/docs/web-scraping-api-targets. Official CLI:
`https://github.com/Decodo/cli` (`@decodo/cli` on npm); MCP server at
`https://mcp.decodo.com/mcp` -- prefer those when available.
