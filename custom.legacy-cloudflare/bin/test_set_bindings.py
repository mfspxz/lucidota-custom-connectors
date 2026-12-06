#!/usr/bin/env python3
"""Verification for the cmd_set_bindings bindings-parameter fix (2026-11-18).

Covers: the 5 invalid-input classes (CLI level — rejected before any network
call), default behavior unchanged (mocked PATCH body == the old hardcoded
ctcc set, byte for byte), explicit bindings pass-through (ai preset + JSON
array), and keyword-only enforcement (a positional 2nd arg raises TypeError,
so existing callers cannot silently change meaning).

NO live calls: cmd_set_bindings is exercised only with cf.req monkeypatched.
Run: python3 test_set_bindings.py
"""
import json, subprocess, sys

sys.path.insert(0, "/home/hatch/workspace/custom-connectors/custom.legacy-cloudflare/bin")
import cf

CF_PY = "/home/hatch/workspace/custom-connectors/custom.legacy-cloudflare/bin/cf.py"

OLD_DEFAULT_BODY = {
    "bindings": [
        {"type": "kv_namespace", "name": "CTCC_KV",
         "namespace_id": "8738ec40b04742fb887ba16d2d7aabb2"},
        {"type": "d1", "name": "HEARTBEAT_DB",
         "id": "ccb25914-29b4-4b2d-96d7-52e899d074e1"},
    ]
}

failures = []

def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        failures.append(name)

# --- 1. CLI-level invalid inputs: rejected before any network call ---
INVALID = {
    "unknown preset": "bogus",
    "non-array JSON": '{"type": "ai", "name": "AI"}',
    "missing type": '[{"name": "X"}]',
    "missing name": '[{"type": "ai"}]',
    "bad JSON": "{bad",
}
for name, arg in INVALID.items():
    p = subprocess.run([sys.executable, CF_PY, "set-bindings", "no-such-script", arg],
                       capture_output=True, text=True, timeout=60)
    check(f"CLI rejects {name}",
          p.returncode != 0 and "bad bindings:" in (p.stderr + p.stdout),
          f"rc={p.returncode} out={p.stdout!r} err={p.stderr!r}")

# --- 2. Mocked PATCH: default unchanged, explicit bindings pass through ---
calls = []
def fake_req(method, path, data=None, headers=None):
    calls.append((method, path, data, headers))
    return {"success": True}

cf.req = fake_req

calls.clear()
cf.cmd_set_bindings("some-script")
m, p, data, _ = calls[0]
check("default: PATCH method", m == "PATCH", m)
check("default: settings path", p.endswith("/workers/scripts/some-script/settings"), p)
check("default: body == old hardcoded ctcc set", json.loads(data) == OLD_DEFAULT_BODY,
      data.decode())

calls.clear()
cf.cmd_set_bindings("lucidota-ai", bindings=cf.parse_bindings("ai"))
check("ai preset: body == [{type: ai, name: AI}]",
      json.loads(calls[0][2]) == {"bindings": [{"type": "ai", "name": "AI"}]},
      calls[0][2].decode())

custom = [{"type": "kv_namespace", "name": "K", "namespace_id": "abc123"}]
calls.clear()
cf.cmd_set_bindings("x", bindings=cf.parse_bindings(json.dumps(custom)))
check("JSON array: passes through verbatim",
      json.loads(calls[0][2]) == {"bindings": custom}, calls[0][2].decode())

# --- 3. Keyword-only enforcement ---
try:
    cf.cmd_set_bindings("x", [{"type": "ai", "name": "AI"}])
    check("positional 2nd arg raises TypeError", False, "no error raised")
except TypeError:
    check("positional 2nd arg raises TypeError", True)

print()
if failures:
    print(f"{len(failures)} FAILURES: {failures}")
    sys.exit(1)
print("ALL CHECKS PASSED")
