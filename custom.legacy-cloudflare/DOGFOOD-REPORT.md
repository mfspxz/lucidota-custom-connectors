# DOGFOOD-REPORT.md — D3: cloudflare skill CLIs
**Date:** 2026-10-07 ~07:00 PDT (dogfood lead D3) · **Dir:** `~/workspace/custom-connectors/custom.legacy-cloudflare/bin/`

## Exercise (real)
- `cf-d1.py --help` — proper argparse usage ✓
- `cf-kv.py ns-list` (vault surrogate `custom.cloudflare`) — **real op**: returned 3 namespaces (`ai-router-lanes`, `CTCC_KV`, `CUTECITY_GIT`)
- `cf-mcp.py` — source read: OAuth/DCR/PKCE flow, interactive user-approval step required — dogfood would need browser OAuth, out of scope; recorded as UNTESTED (needs his sign-in)
- `cf-d1.py --db … --sql …` — NOT run: D1 free-tier row-read limit exceeded (error 7500) would fail any row read; environmental

## Failures found / fixed / staged
- None.

## Remains
- `cf-d1.py` safe query after D1 limit resets (midnight UTC).
- `cf-mcp.py` needs an interactive OAuth approval — human-gated.
- `cf-worker-deploy.py` / `set-secret.py` are write ops — not exercised (NO DEPLOYS / secret freeze).
