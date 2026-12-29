

# Nvidia Nim

## Purpose
Use Nvidia Nim with the user-connected `custom.nvidia-nim` credential.

## Tooling
Add service-specific CLIs under `~/workspace/custom-connectors/custom.legacy-nvidia-nim/bin/`.

Python CLIs must import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py` and call `add_surrogate_to_request(...)`, `url_with_surrogate_query_param(...)`, or `url_with_surrogate_path_segment(...)` before authenticated requests, matching where the provider reads the key. If they use `urllib`, read JSON responses with `read_json_response(resp)` from the same helper instead of calling `resp.read()` directly. They must send only `hsurr:*` values, and only to the hosts below.

## Auth
The credential is already stored; nothing here collects one. Never ask the user to paste a raw key in chat, set a secret environment variable, pass a secret flag, or write an auth file.

A 401 or 403 is a question about the request before it is a question about the key. Check that the credential was attached at all: a request built without the helpers named under Tooling carries nothing, and that looks exactly like a wrong or under-scoped token. Only once a request that did carry the credential is still rejected, call `credentials.request_api_access` with `reconnect` to replace it. The connector is stored as `custom.nvidia-nim`.

## Operating Rules
1. Use this skill when the user asks for Nvidia Nim or this provider's API.
2. Restrict authenticated requests to: integrate.api.nvidia.com.
3. Do not print, log, or persist raw credentials.
4. If auth is missing or rejected, follow the Auth section rather than asking for a key.

## Lane notes (verified 2026-12-01)
- `bin/nvidia-nim chat` defaults to `nvidia/nemotron-3-ultra-550b-a55b`
  (chat-verified). Also chat-verified: moonshotai/kimi-k3.1-pro,
  minimaxai/minimax-m3.1-flash, mistralai/mistral-large-4-1t-a52b,
  z-ai/glm-5.3-flash, nvidia/nemotron-3.5-lightning-30b-a3b.
- google/gemma-3-4b-it and gemma-3-12b-it appear in `/models` but return
  404 "Function ... Not found for account" on chat — not provisioned.
- HTTP 529 ("Service temporarily overloaded") is a transient endpoint
  condition (seen repeatedly on kimi), not a rate limit or auth failure;
  back off and retry. Errors print as `error: HTTP <status>: <body>`.
- Reasoning models spend completion tokens on `reasoning_content`
  first; with a small `--max-tokens`, `content` comes back null and the
  CLI falls back to `reasoning_content` (flagged via `content_source`,
  with `finish_reason: "length"` when truncated). Give reasoning models
  a generous `--max-tokens`.
- Always pass `--purpose` (and `--task-class`); undeclared calls are
  logged as UNCLASSIFIED by design.

## Timeout fix (2026-12-03, operator order)
- The chat path's flat **120s default read timeout** (`api(timeout=120)`, `--timeout default=120`) silently killed every long generation for the connector's whole life — e.g. NIM-30 prompts 01/05/08/09/11 died at ~121s while a 703,623-token Kimi call needed 109s+ of pure generation. A stale constant was governing by default.
- **Now:** chat streams by default (SSE, `stream_options.include_usage`). Timeouts are situation-classed: probe/list calls keep a short total bound via `api()`; chat generation is bounded by `--idle-timeout` (seconds without a chunk, default 180) and `--timeout` as a TOTAL wall-clock cap (default 3600). `--no-stream` restores single-read bounded by `--timeout`. Rationale: NVIDIA's edge proxy enforces an ~60s idle-byte limit on non-streamed responses (documented in NVIDIA's troubleshooting guidance + dev-forum thread #388020); streaming keeps bytes flowing.
- Estate-wide audit (same disease, other connectors — constants set by author habit, none derived): decide_api.py mixes 120/300/600 in one file, github_api.py 120, cerebras.py 90, Cloudflare fleet 30/60/120, blinkinbox 60, decodo-crawl.py 300. Fixing those is separate work; the pattern is the finding.
- Context windows corrected via the NVIDIA NIM Agent catalog table (2026-12-03): GLM-5.3-Flash 1M, Mistral Large 4 1M (page-grep missed both); MiniMax-M3.1-Flash CONTESTED — catalog table says 262K, model page says 512K.

## Lane notes (verified 2026-12-29, dogfood-night laneA)
- `/models` PROVEN, auth attached (33 models). Chat output is a JSON envelope
  {content, content_source, finish_reason, usage} — harnesses must unwrap `.content`;
  `content_source: reasoning_content` + `finish_reason: length` = reasoning sink, no answer.
- thinkingmachines/inkling-2-small DISPROVEN serving 2026-12-29: TTFT>120s, then
  RemoteDisconnected ~271s x3 (was serving Dec 24 battery — regressed).
- poolside/laguna-xs-2.1 best code lane that night: 7/10 integrated, 0 reasoning tokens,
  but slow (73–219s/call). lightning: reasoning-sink risk (9000 tok, 0 answer, x3).
  nano-omni: serving, heavy reasoning, self-test spec-invention.
- CLI fix 2026-12-29: streaming TimeoutError/OSError now clean `error:` + log + exit 1
  (was raw traceback). Receipts: ~/workspace/dogfood-night-2026-12-29/laneA-nim/REPORT.md

## Lane notes (verified 2026-12-29, dogfood-max L1)
- `nvidia/nemotron-3-ultra-550b-a55b` (former DEFAULT_MODEL) returns HTTP 404
  "Function ... Not found for account" on chat though listed in /models.
  DEFAULT_MODEL re-pinned to `nvidia/nemotron-3.5-lightning-30b-a3b`.
- Lightning/nano-omni/GLM are reasoning models: at --max-tokens 512-2000 every
  call truncated (finish_reason=length, content empty, reasoning fallback).
  CLI default --max-tokens raised 512 -> 5000 (cap, not target; observed
  completions 755-4411). At 5000: 14/14 lane jobs finish_reason=stop.
- Also serving 2026-12-29: nemotron-3-nano-omni-30b-a3b-reasoning,
  z-ai/glm-5.3-flash (reasoning, truncated at 2000), poolside/laguna-xs-2.1
  (non-reasoning, finish=stop at 285 completion tokens, ~70s, shallower).
- Receipt: ~/workspace/dogfood-max-2026-12-29/nim/RECEIPT.md
