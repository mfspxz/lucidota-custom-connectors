# DOGFOOD-REPORT.md — D3: deepseek skill CLI
**Date:** 2026-10-07 ~07:00 PDT (dogfood lead D3) · **Dir:** `~/workspace/custom-connectors/custom.legacy-deepseek/bin/`

## Exercise (real)
- `deepseek-verify.py --help` — **BUG FOUND**: `--help` was swallowed as a model-id positional → `PROBE_HTTP_400 on --help`. **FIXED (staged)**: early-exit on `-h/--help` printing the docstring; re-run verified `EXIT=0` with usage text.
- `deepseek-verify.py deepseek-chat` — **real op**: `/v1/models` listed `deepseek-flash, deepseek-v4-pro`; probe on `deepseek-chat` → **HTTP 200 in 1482ms, reply='OK'** — credential + inference **PROVEN working**

## Failures found / fixed / staged
1. (FIXED, staged) `--help` ignored — now prints usage.

## Remains
- None. Default model `deepseek-chat` verified live.
