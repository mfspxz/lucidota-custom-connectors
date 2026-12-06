# cf.py deploy-worker — bindings parameter fix (2026-11-18)

## Problem
`cf.py deploy-worker` hardcoded ctcc-router's bindings (CTCC_KV + HEARTBEAT_DB)
into every upload. A Cloudflare script upload REPLACES the worker's bindings
wholesale, so deploying any other worker through it would silently strip that
worker's own bindings. Found 2026-11-18 by the proxy-embeddings builder: the
lucidota-ai proxy had to deploy via its own deploy.py to keep its AI binding.

## Fix
File: `~/workspace/custom-connectors/custom.legacy-cloudflare/bin/cf.py`

- `DEFAULT_BINDINGS` — the ctcc-router set, now a named constant.
- `BINDING_PRESETS` — `ctcc` (default set), `ai` (`[{"type": "ai", "name": "AI"}]`).
- `parse_bindings(arg)` — accepts a preset name or a JSON array of binding
  dicts; validates each entry has `type` + `name`; rejects anything else with
  a clear error.
- `cmd_deploy(script, js_path, bindings_note=..., *, bindings=None)` —
  `bindings` is keyword-only, so every existing positional call behaves
  exactly as before. `None` → `DEFAULT_BINDINGS`.
- CLI: `deploy-worker <script> <js_path> [bindings]` — 3rd arg optional;
  omitted = ctcc default.

## Parameter shape
```
python3 cf.py deploy-worker <script> <js_path> [bindings]
bindings = "ctcc" | "ai" | '[{"type": "...", "name": "...", ...}, ...]'
# examples:
python3 cf.py deploy-worker ctcc-router worker.js            # ctcc default
python3 cf.py deploy-worker lucidota-ai worker.js ai          # AI binding
python3 cf.py deploy-worker x worker.js '[{"type":"kv_namespace","name":"K","namespace_id":"..."}]'
```

## Verification
- Import + parse checks: presets and JSON array parse correctly; 5 invalid
  inputs rejected (unknown preset, non-array, missing type/name, bad JSON).
- Mocked-upload check: `ai` preset uploads metadata bindings exactly
  `[{"type": "ai", "name": "AI"}]`; default path still uploads
  `["CTCC_KV", "HEARTBEAT_DB"]`.
- Caller audit: no external callers of `cf.py deploy-worker` / `cmd_deploy`
  in custom-connectors or bin; deploy-worker.py is a separate standalone tool
  (wrangler-based bindings), not a caller.
- LIVE deploy: `python3 cf.py deploy-worker lucidota-ai
  ~/workspace/workers-ai-proxy/worker.js ai` → `deploy ok: True`,
  etag `3cb83e84d1f754fe99d1569c4505ad33ef1fbc59f110c20b689a91596ea1f1c3`.
- Post-deploy health (curl, 2026-11-19T02:14Z): root GET 200; POST
  `/v1/chat` 200 (gemma-4-26b replied "ok"); POST `/v1/embeddings` 200
  (2 vectors, 1024 dims, bge-m3). AI binding preserved, no regression.

## Routed, not fixed
- `cmd_set_bindings` in the same file still hardcodes the ctcc set with no
  parameter. Same hazard class if ever pointed at another worker; left
  untouched (out of this task's deploy-worker scope).
