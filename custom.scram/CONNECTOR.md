# Scram

- Use `custom.scram` to call the API of Lucidota's Scram app, not the Scram platform. Scram publishes no platform API, API docs, dev token page, MCP server or CLI that public research could find, as of 2026-11-27.

- The Scram account and dev token belong to Lucidota under lucidota@muse.ai, not to the user personally.

- The app API host is `fxa6j11ttx4iqeri2qrmkqgv.dev.scramapps.com`. The user supplied this call shape on 2026-11-27: `GET /api/endpoint` with the token in an `Authorization: Bearer` header, where `endpoint` is understood to be the name of an endpoint defined in the app.

- Identifiers from Scram's own support auto-acknowledgement email of 2026-11-27 20:56 CST (Gmail, from noreply@scramails.com, subject "New support request — Cute City Diorama [prod]"): Project "Cute City Diorama", Project ID `cmwzr70ym2uvsnu01qfne9f28`, Branch ID `fxa6j11ttx4iqeri2qrmkqgv` (the dev host subdomain is the branch ID), App `aAA_00001`, Editor URL `https://editor.buildwithscram.com/branch/fxa6j11ttx4iqeri2qrmkqgv/fe/app/aAA_00001/page/pAA_00001/settings`, environment prod. That email also shows the editor AI is directed by sending it "Continue", and that the user filed a support request titled "Api key" which Scram had only auto-acknowledged, with no substantive answer at read time.

- The helper in `~/workspace/custom-connectors/custom.scram/bin/scram_api.py` calls that host with the registered credential attached. The helper in `~/workspace/custom-connectors/custom.scram/bin/scram_probe.py` probes `scram.com`, which is only the marketing site.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect.

```json
{
  "provider": "scram",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["fxa6j11ttx4iqeri2qrmkqgv.dev.scramapps.com", "scram.com"]
}
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Call the app API

- Run a call with a method, a path and an optional JSON body.

```text
python3 ~/workspace/custom-connectors/custom.scram/bin/scram_api.py GET /api/endpoint
```

- Verified 2026-11-27: the call above carried the credential (the swap was approved) and returned 404 with an empty body. The same 404 came back for POST on that path, for that path with a trailing slash, for `/`, `/api`, `/api/health`, `/api/docs`, `/api/openapi.json`, `/api/me`, `/api/user`, `/api/projects`, `/api/apps`, `/api/data` and `/api/status`, and for an unauthenticated fetch of `/api/endpoint`.

- That result does not prove the token valid or invalid. It proves no endpoint answered at any of those paths at call time, which fits `endpoint` being a placeholder for an endpoint name defined in the app, or no API endpoint being defined in the app yet. Do not invent endpoint names.

- Extended sweep 2026-11-27 ~21:24 CST (on the user's direct order, main chat): 50 authenticated calls via a one-process sweep (~/workspace/scram-build/api_sweep.py, results api-sweep-2026-11-27.json) — app-page-derived names (places/register/city-index/destinations/directory/districts/login/auth/users/search), ID-scoped paths (aAA_00001, pAA_00001, usAA_00002), runtime conventions (graphql/query/run/continue/state/config/manifest/pages/endpoints/functions/collections/records/tables), root variants (/, /api/, /health, /data.json, /app.json, /manifest.json, /.well-known/openapi), POSTs and OPTIONS — ALL blank 404, and unauthenticated fetches of both the dev host root and the non-dev host root also 404. Verdict: the host serves NOTHING at all — the app is not running/deployed on the dev host, so no API can answer until the app is run in the editor (Run view) and an endpoint is defined in it. Token validity remains UNKNOWN for the same reason.

## Limits

- No successful API operation is verified yet. The first successful call needs a real endpoint path from the app.

- Building apps in the Scram web editor is website work, not a call through this connector. The user directed API only, off the browser, on 2026-11-27.

## Related skills

- The `custom_connector_setup` skill at `/opt/muse/skills/custom-connector-setup/SKILL.md` governs how this connector was built.
