

# Cerebras

## Purpose
Use Cerebras with the user-connected `custom.cerebras` credential.

## Tooling
Add service-specific CLIs under `~/workspace/custom-connectors/custom.legacy-cerebras/bin/`.

Python CLIs must import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py` and call `add_surrogate_to_request(...)`, `url_with_surrogate_query_param(...)`, or `url_with_surrogate_path_segment(...)` before authenticated requests, matching where the provider reads the key. If they use `urllib`, read JSON responses with `read_json_response(resp)` from the same helper instead of calling `resp.read()` directly. They must send only `hsurr:*` values, and only to the hosts below.

## Auth
The credential is already stored; nothing here collects one. Never ask the user to paste a raw key in chat, set a secret environment variable, pass a secret flag, or write an auth file.

A 401 or 403 is a question about the request before it is a question about the key. Check that the credential was attached at all: a request built without the helpers named under Tooling carries nothing, and that looks exactly like a wrong or under-scoped token. Only once a request that did carry the credential is still rejected, call `credentials.request_api_access` with `reconnect` to replace it. The connector is stored as `custom.cerebras`.

## Operating Rules
1. Use this skill when the user asks for Cerebras or this provider's API.
2. Restrict authenticated requests to: api.cerebras.ai.
3. Do not print, log, or persist raw credentials.
4. If auth is missing or rejected, follow the Auth section rather than asking for a key.
5. Quirk (verified 2026-10-10): the models catalog is small — `qwen-3.8-27b`
   (default) and `gpt-oss-120b`. qwen-3.8-27b is a reasoning model: prefer
   `message.content`, fall back to the reasoning field (the CLI does this).
   First models-list call timed out once transiently; retry once before
   treating it as a failure.
