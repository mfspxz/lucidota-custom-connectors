# Cute City MCP

- `custom.cutecity-mcp` is the estate's own remote MCP server, built and deployed 2026-11-23. It runs as the Cloudflare Worker `cutecity-mcp` (source: `~/workspace/cutecity-mcp/`) and serves MCP Streamable HTTP, stateless, at **`https://mcp.cutecity.cc/mcp`**. Since worker v1.2.0 it also serves a full OAuth 2.1 authorization profile (it is its own authorization server) for clients — like Gemini's Connected Apps flow — that require OAuth instead of a static bearer.

- The server is read-only by design. Every tool reads a real estate backend (SupDox, the SkidZ governor, the TransLink repeater); no tool writes, sends, or changes state anywhere.

- Helpers: there is no client helper — any MCP client speaks to it directly. `~/workspace/cutecity-mcp/deploy.py` redeploys the Worker (upload + secret + domain) through the estate Cloudflare path.

## Connect

- Endpoint: `POST https://mcp.cutecity.cc/mcp` with JSON-RPC 2.0 bodies. Supported methods: `initialize`, `ping`, `tools/list`, `tools/call`. Notifications are accepted with HTTP 202. The server issues no session id; `GET`/`DELETE` on /mcp answer 405.

- Protocol versions answered: `2025-06-18`, `2025-03-26`, `2024-11-05`. The server echoes the client's requested version when it supports it.

- Gemini CLI (`~/.gemini/settings.json`):

```json
{
  "mcpServers": {
    "cutecity": {
      "httpUrl": "https://mcp.cutecity.cc/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

- Gemini API / AI Studio: pass the same URL and `Authorization` header as an MCP server tool definition, or let the client run the OAuth flow below.

- Gemini Connected Apps (the gemini.google.com custom-MCP form) takes a Server URL plus **pre-issued** credentials — a static client is provisioned for it at deploy time:
  - Server URL: `https://mcp.cutecity.cc/mcp`
  - Client ID: `gemini-cutecity-57915de2`
  - Client secret: the `client_secret:` line of `~/workspace/keys/MCP_GEMINI_CLIENT` (never copy it into any doc)
  - Gemini's per-connection redirect under `https://oauth-redirect.googleusercontent.com/r/user_bound_custom-mcp-` is accepted by this client's prefix rule (flagged in its KV record; DCR clients get exact matching only). At the consent page, the approval is the master token pasted into the password field.

- OAuth discovery (public metadata, no secrets): `GET https://mcp.cutecity.cc/.well-known/oauth-protected-resource` and `GET https://mcp.cutecity.cc/.well-known/oauth-authorization-server`. Dynamic registration is open at `POST /oauth/register` (RFC 7591); the authorize endpoint requires PKCE S256 and the master-token consent paste; the token endpoint (`POST /oauth/token`) supports `authorization_code` and rotating `refresh_token` grants, with `client_secret_post` / `client_secret_basic` / `none` client auth. Unauthenticated /mcp answers 401 with a `WWW-Authenticate: Bearer resource_metadata="…"` header pointing at the discovery document.

- Before relying on it in a conversation, prove access with a harmless read: an authenticated `initialize` or a `tools/call` to `server_info`.

## Credentials

- Auth is one bearer token: the Worker secret `MCP_AUTH_TOKEN`. The token value lives only in `~/workspace/keys/MCP_TOKEN` (mode 600) and in the Worker secret store. It is set with the estate's `set-secret.py` (value on stdin only). The same value doubles as the OAuth consent credential: pasting it into the /oauth/authorize consent form is the user authentication for this single-user estate.

- OAuth clients, authorization codes, and token hashes live in the KV namespace `cutecity-mcp-oauth` (bound as `OAUTH_KV`). Access and refresh tokens are stored only as SHA-256 hashes; DCR client secrets likewise. The one plaintext client secret is the provisioned Gemini pair in `~/workspace/keys/MCP_GEMINI_CLIENT` (mode 600, `client_id:` / `client_secret:` lines) — `deploy.py` generates it once, reuses it on redeploys, and writes only its hash to KV.

- Never put any token or secret value in this doc, a helper, a command argument, or a log. Read values from the key files at call time.

- A bare `GET https://mcp.cutecity.cc/` returns only `{"service":"cutecity-mcp","ok":true}` — the estate's minimal public health shape. Everything else requires the token; there are no other public routes.

## Tools

- `manuals_search` reads data. Keyword search over the SupDox manuals via SupDox's `/api/search`; returns section hits {slug, addr, title, snippet}. Arguments: `query` (required), `limit` (1–50, default 10).

- `manuals_get` reads data. One manual's full text by `slug` from SupDox's `/<slug>.md` route. Truncates at 120,000 characters with a note naming the full-text URL.

- `governor_health` reads data. The SkidZ governor Worker's `/health`.

- `account_totals` reads data. Folded totals for one account from the governor's `/v1/totals?account=<id>`: rep, cashHandled, tier, faction meters, archived lives, receipt counts. Argument: `account` (required).

- `transit_status` reads data. The TransLink repeater's `/health`: key_configured, refresh_ms, per-feed snapshot age/count.

- `transit_vehicles` reads data. Vehicle positions from the repeater's `/v1/vehicles`, with optional `route` (comma-separated ids) and `bbox` (minLon,minLat,maxLon,maxLat) filters. While the repeater's upstream TransLink key is unset, the repeater answers 503 `key_not_configured` and this tool surfaces that verbatim with `isError` — that is the backend's real state, not an MCP failure.

- `server_info` reads data. Static: service name, version, protocol versions, backend URLs, the tool list, and the read-only rule.

## Recover from errors

- HTTP 401 with error code -32001 means the request reached the server without a usable bearer token (master token or OAuth access token). The response carries a `WWW-Authenticate` header pointing at the OAuth discovery document — an OAuth-capable client should follow it; a static-bearer client should check its header value against `~/workspace/keys/MCP_TOKEN`. Tools are never listed to the unauthenticated, so a 401 on `tools/list` is the auth failing, not the tool set. An OAuth access token lasts 1 hour; an expired one is a 401, and the client's refresh token (30 days, rotating) is the fix, not a re-paste.

- OAuth errors are RFC 6749 JSON (`error` / `error_description`): `invalid_grant` at /oauth/token means the code or refresh token is unknown, expired, already used, or rotated out — restart the authorization flow rather than retrying the same credential. A 400 HTML page at /oauth/authorize with no redirect means the client or redirect failed validation (for the Gemini client: the redirect must sit under its registered prefix); the flow stops there by design.

- A tool result with `isError: true` means the backend answered with an error or was unreachable; the result text carries the backend's own body. Read it before retrying — for `transit_vehicles`, `key_not_configured` is a standing state (the repeater's dashboard secret step), not a transient fault.

- An unknown tool name answers JSON-RPC -32602; an unknown method -32601. Neither is retried automatically by the server; it is stateless and keeps nothing between calls.

## Limits

- Stateless MCP: no sessions, no server-initiated messages, no subscriptions. Clients that require an SSE stream on GET will not get one (405 by design).

- OAuth lifetimes: authorization codes 10 minutes and single-use (burned on first presentation at the token endpoint, pass or fail); access tokens 1 hour; refresh tokens 30 days, rotating (each use issues a fresh pair and kills the presented one). OAuth state lives in KV, which is eventually consistent — a token or code used from a different edge location within seconds of issuance can rarely read as not-yet-existing; clients should treat an immediate `invalid_grant` on a just-issued credential as retryable once after a short wait.

- The workers.dev alias (cutecity-mcp.cutecity.workers.dev) was still returning Cloudflare error 1042 at deploy time; `mcp.cutecity.cc` is the canonical address.

- Rate limits are the Cloudflare free tier's and the backends' own (the governor enforces its configured per-account bounds on its routes). The MCP layer adds none.

- v1 tools are reads of three backends only. The governor Worker exposes more GET routes (store catalog/entitlements, papers/boxes, stains by zone) that are natural v2 additions; they are not wired yet, and this doc does not claim them.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
