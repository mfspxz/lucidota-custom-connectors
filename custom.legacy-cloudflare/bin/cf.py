#!/usr/bin/env python3
"""Cloudflare API CLI using the vault-backed custom.cloudflare credential.
Subcommands: d1q, put-secret, deploy-worker, set-bindings. Never prints secrets.

deploy-worker <script> <js_path> [bindings]
  bindings: preset name (ctcc, ai) or a JSON array of binding dicts.
  Default (no 3rd arg) = the ctcc-router set (CTCC_KV + HEARTBEAT_DB), so
  existing calls behave exactly as before. Any OTHER worker MUST pass
  explicit bindings — the upload REPLACES the worker's bindings, so the
  default would silently strip e.g. lucidota-ai's AI binding (2026-11-18).

set-bindings <script> [bindings] — same bindings arg; PATCHes the worker's
  settings. Same warning: the default is ctcc-only (2026-11-18)."""
import json, sys, urllib.request, urllib.parse
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

API = "https://api.cloudflare.com/client/v4"
ACCOUNT = "243aabef9144fd3b8dd334cb19319e75"
ALLOWED = ["api.cloudflare.com"]
CRED = "custom.cloudflare"

# Default bindings = ctcc-router's set. deploy-worker uploads REPLACE a
# worker's bindings wholesale, so any non-ctcc worker MUST pass explicit
# bindings (see parse_bindings) or this default strips its own bindings.
DEFAULT_BINDINGS = [
    {"type": "kv_namespace", "name": "CTCC_KV",
     "namespace_id": "8738ec40b04742fb887ba16d2d7aabb2"},
    {"type": "d1", "name": "HEARTBEAT_DB",
     "id": "ccb25914-29b4-4b2d-96d7-52e899d074e1"},
]

BINDING_PRESETS = {
    "ctcc": DEFAULT_BINDINGS,
    "ai": [{"type": "ai", "name": "AI"}],
}

def parse_bindings(arg):
    """Bindings arg: a preset name (ctcc, ai) or a JSON array of binding dicts.
    Each binding needs at least {"type": ..., "name": ...}."""
    if arg in BINDING_PRESETS:
        return BINDING_PRESETS[arg]
    try:
        b = json.loads(arg)
    except json.JSONDecodeError as e:
        raise ValueError(f"bindings must be a preset name {sorted(BINDING_PRESETS)} or a JSON array: {e}")
    if not isinstance(b, list) or not all(
            isinstance(x, dict) and "type" in x and "name" in x for x in b):
        raise ValueError("bindings must be a JSON array of {type, name, ...} objects")
    return b

def req(method, path, data=None, headers=None):
    r = urllib.request.Request(API + path, data=data, method=method)
    for k, v in (headers or {}).items():
        r.add_header(k, v)
    add_surrogate_to_request(r, CRED, allowed_hosts=ALLOWED)
    with urllib.request.urlopen(r, timeout=120) as resp:
        return read_json_response(resp)

def cmd_d1q(db_id, sql):
    body = json.dumps({"sql": sql}).encode()
    out = req("POST", f"/accounts/{ACCOUNT}/d1/database/{db_id}/query",
              data=body, headers={"Content-Type": "application/json"})
    print(json.dumps(out.get("result", out), indent=1)[:2000])
    if not out.get("success"):
        sys.exit(1)

def cmd_put_secret(script, name, value):
    body = json.dumps({"name": name, "text": value, "type": "secret_text"}).encode()
    out = req("PUT", f"/accounts/{ACCOUNT}/workers/scripts/{script}/secrets",
              data=body, headers={"Content-Type": "application/json"})
    print("secret set ok:", out.get("success"))
    if not out.get("success"):
        print(json.dumps(out.get("errors", []))[:500]); sys.exit(1)

def cmd_deploy(script, js_path, bindings_note="bindings set in metadata", *, bindings=None):
    if bindings is None:
        bindings = DEFAULT_BINDINGS
    src = open(js_path, "rb").read()
    # ESM: bundled single module; bindings ride in the metadata so one
    # upload sets code + bindings + keeps existing secrets.
    meta = json.dumps({
        "main_module": "worker.js",
        "compatibility_date": "2026-10-01",
        "bindings": bindings,
    }).encode()
    bound = "----cfboundary42"
    parts = []
    parts.append(f"--{bound}\r\nContent-Disposition: form-data; name=\"metadata\"\r\nContent-Type: application/json\r\n\r\n".encode() + meta + b"\r\n")
    parts.append(f"--{bound}\r\nContent-Disposition: form-data; name=\"worker.js\"; filename=\"worker.js\"\r\nContent-Type: application/javascript+module\r\n\r\n".encode() + src + b"\r\n")
    parts.append(f"--{bound}--\r\n".encode())
    body = b"".join(parts)
    out = req("PUT", f"/accounts/{ACCOUNT}/workers/scripts/{script}",
              data=body, headers={"Content-Type": f"multipart/form-data; boundary={bound}"})
    print("deploy ok:", out.get("success"), "|", bindings_note)
    if not out.get("success"):
        print(json.dumps(out.get("errors", out), indent=1)[:1500]); sys.exit(1)
    print("etag:", out.get("result", {}).get("etag"))

def cmd_set_bindings(script, *, bindings=None):
    if bindings is None:
        bindings = DEFAULT_BINDINGS
    body = json.dumps({"bindings": bindings}).encode()
    out = req("PATCH", f"/accounts/{ACCOUNT}/workers/scripts/{script}/settings",
              data=body, headers={"Content-Type": "application/json"})
    print("bindings ok:", out.get("success"))
    if not out.get("success"):
        print(json.dumps(out.get("errors", out), indent=1)[:800]); sys.exit(1)

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "d1q":
        cmd_d1q(sys.argv[2], sys.argv[3])
    elif c == "put-secret":
        cmd_put_secret(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "deploy-worker":
        # deploy-worker <script> <js_path> [bindings]
        # bindings: preset name (ctcc, ai) or JSON array; omitted = ctcc default
        if len(sys.argv) > 4:
            try:
                b = parse_bindings(sys.argv[4])
            except ValueError as e:
                sys.exit(f"bad bindings: {e}")
            cmd_deploy(sys.argv[2], sys.argv[3], bindings=b)
        else:
            cmd_deploy(sys.argv[2], sys.argv[3])
    elif c == "set-bindings":
        # set-bindings <script> [bindings]
        # bindings: preset name (ctcc, ai) or JSON array; omitted = ctcc default
        if len(sys.argv) > 3:
            try:
                b = parse_bindings(sys.argv[3])
            except ValueError as e:
                sys.exit(f"bad bindings: {e}")
            cmd_set_bindings(sys.argv[2], bindings=b)
        else:
            cmd_set_bindings(sys.argv[2])
    else:
        sys.exit("unknown command")
