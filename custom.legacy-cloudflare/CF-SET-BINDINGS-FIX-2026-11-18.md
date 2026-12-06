# cf.py set-bindings — bindings parameter fix (2026-11-18)

## Problem
`cmd_set_bindings` in `cf.py` hardcoded ctcc-router's bindings (CTCC_KV +
HEARTBEAT_DB) with no parameter. A settings PATCH replaces a worker's
bindings, so pointing it at any other worker would silently clobber that
worker's own bindings — the same hazard class as the `deploy-worker` bug
fixed earlier today (see CF-BINDINGS-FIX-2026-11-18.md). Routed, not fixed,
by that task; fixed here.

## Fix
File: `~/workspace/custom-connectors/custom.legacy-cloudflare/bin/cf.py`

- `cmd_set_bindings(script, *, bindings=None)` — `bindings` is keyword-only,
  so every existing positional call behaves exactly as before. `None` →
  `DEFAULT_BINDINGS` (the ctcc set, the named constant from the deploy fix).
- The hardcoded binding list is gone; the function now PATCHes
  `{"bindings": bindings}` built from the parameter.
- CLI: `set-bindings <script> [bindings]` — 3rd arg optional, parsed by the
  shared `parse_bindings` (preset name or JSON array, same validation);
  omitted = ctcc default.
- Module docstring documents the `set-bindings` form and repeats the
  ctcc-only default warning.

## Parameter shape
```
python3 cf.py set-bindings <script> [bindings]
bindings = "ctcc" | "ai" | '[{"type": "...", "name": "...", ...}, ...]'
# examples:
python3 cf.py set-bindings ctcc-router            # ctcc default
python3 cf.py set-bindings lucidota-ai ai         # AI binding
python3 cf.py set-bindings x '[{"type":"kv_namespace","name":"K","namespace_id":"..."}]'
```

## Verification (test_set_bindings.py, 11 checks, ALL PASS)
- CLI rejects all 5 invalid-input classes before any network call (parse
  fails first): unknown preset, non-array JSON, missing type, missing name,
  bad JSON — each exits nonzero with `bad bindings: ...`.
- Mocked PATCH (`cf.req` monkeypatched, NO live calls): default body is
  byte-equal to the old hardcoded ctcc set; `ai` preset sends exactly
  `[{"type": "ai", "name": "AI"}]`; a JSON-array binding passes through
  verbatim. Method PATCH, path `/workers/scripts/<script>/settings`.
- Keyword-only enforcement: a positional 2nd arg raises TypeError, so no
  existing caller can silently change meaning.
- Caller audit: no external callers of `set-bindings` / `cmd_set_bindings`
  in custom-connectors or bin (only the prior report's mention).
- `cf.py` compiles clean (`py_compile`).

## Deliberately NOT done
No live set-bindings call was made to any production worker for testing —
a settings PATCH mutates the worker, so verification is code-level +
mocked upload only (unlike the deploy-worker fix, whose live deploy was
the verification). A live `set-bindings` run against a real worker remains
unproven until someone runs it for real.
