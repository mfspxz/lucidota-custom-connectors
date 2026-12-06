

# Cloudflare

## Purpose
Use Cloudflare with the user-connected `custom.cloudflare` credential.

## Tooling
Add service-specific CLIs under `~/workspace/custom-connectors/custom.legacy-cloudflare/bin/`.

Python CLIs must import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py` and call `add_surrogate_to_request(...)`, `url_with_surrogate_query_param(...)`, or `url_with_surrogate_path_segment(...)` before authenticated requests, matching where the provider reads the key. If they use `urllib`, read JSON responses with `read_json_response(resp)` from the same helper instead of calling `resp.read()` directly. They must send only `hsurr:*` values, and only to the hosts below.

## Auth
The credential is already stored; nothing here collects one. Never ask the user to paste a raw key in chat, set a secret environment variable, pass a secret flag, or write an auth file.

A 401 or 403 is a question about the request before it is a question about the key. Check that the credential was attached at all: a request built without the helpers named under Tooling carries nothing, and that looks exactly like a wrong or under-scoped token. Only once a request that did carry the credential is still rejected, call `credentials.request_api_access` with `reconnect` to replace it. The connector is stored as `custom.cloudflare`.

## Operating Rules
1. Use this skill when the user asks for Cloudflare or this provider's API.
2. Restrict authenticated requests to: api.cloudflare.com.
3. Do not print, log, or persist raw credentials.
4. If auth is missing or rejected, follow the Auth section rather than asking for a key.

## Worker deploy gotchas (proven 2026-10-09)
- Raw API uploads (`PUT /workers/scripts/{name}`) do NOT auto-publish the
  `*.workers.dev` route. The script answers `404 "error code: 1042"` on its
  public URL until you `POST /accounts/{id}/workers/scripts/{name}/subdomain`
  with `{"enabled": true}`. `cf-lanectl.py subdomain-enable` does this;
  `cf-adapter`'s `provision()` calls it automatically.
- `GET /workers/scripts/{name}` returns the raw uploaded multipart (boundary
  markers and all), not clean source — that is normal, not a failed deploy.
  Verify deploys via the scripts list or a live HTTP fetch, not source GET.

## Workers AI (wired 2026-10-10)
- The account API token cannot call the Workers AI REST endpoint directly
  (401: token lacks scope; API cannot mint tokens). Instead: `lucidota-ai`
  worker at https://lucidota-ai.cutecity.workers.dev carries an `ai` binding.
- `bin/cf-ai.py "prompt" [--model ID] [--max-tokens N] [--system TEXT]`
  calls `POST /v1/chat` through it. Secret-gated via `x-proxy-key` header;
  key in keyman as `CF_AI_PROXY_KEY` (also set as worker secret `PROXY_KEY`).
- Default model `@cf/google/gemma-4-26b-a4b-it` (llama-3.1-8b-instruct was
  deprecated 2026-05-30). Free tier: 10k neurons/day.
- workers.dev URLs sit behind Cloudflare bot checks: callers must send a
  browser-like User-Agent or they get error 1010. cf-ai.py sets one.
