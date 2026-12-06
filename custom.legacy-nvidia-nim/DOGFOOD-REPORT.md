# DOGFOOD-REPORT.md — D3: nvidia-nim skill CLI
**Date:** 2026-10-07 ~07:00 PDT (dogfood lead D3) · **Dir:** `~/workspace/custom-connectors/custom.legacy-nvidia-nim/bin/`

## Exercise (real)
- `nvidia-nim models` (vault surrogate `custom.nvidia-nim` → `integrate.api.nvidia.com`) — **real op**: listed 30+ models, exit 0
- Usage text (no subcommand) prints usage — ✓

## Failures found / fixed / staged
- None. Credential healthy, host restriction enforced (`integrate.api.nvidia.com` only).

## Remains
- A `chat` call on the known-good model (`openai/gpt-oss-20b` per Exchange v0.5 proven record) is the next real-inference dogfood; not run tonight (D-lanes used NIM probes extensively elsewhere).
