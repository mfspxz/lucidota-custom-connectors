#!/usr/bin/env python3
"""Cloudflare R2 CLI using the vault-backed custom.cloudflare credential.
Subcommands: buckets, tokens. Read-only v1 — no token creation yet.
Never prints secrets."""
import json, sys, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

API = "https://api.cloudflare.com/client/v4"
ACCOUNT = "243aabef9144fd3b8dd334cb19319e75"
ALLOWED = ["api.cloudflare.com"]
CRED = "custom.cloudflare"

def req(method, path, data=None):
    headers = {"Content-Type": "application/json"} if data else {}
    r = urllib.request.Request(API + path, data=data, method=method)
    for k, v in headers.items():
        r.add_header(k, v)
    add_surrogate_to_request(r, CRED, allowed_hosts=ALLOWED)
    with urllib.request.urlopen(r, timeout=120) as resp:
        return read_json_response(resp)

def cmd_buckets():
    out = req("GET", f"/accounts/{ACCOUNT}/r2/buckets")
    if not out.get("success"):
        print(json.dumps(out.get("errors", out), indent=1)[:800]); sys.exit(1)
    buckets = out.get("result", {}).get("buckets", [])
    if not buckets:
        print("NO-BUCKETS")
    for b in buckets:
        print(f"{b.get('name')}  created={b.get('creation_date')}")

def cmd_tokens():
    out = req("GET", f"/accounts/{ACCOUNT}/r2/api-tokens")
    if not out.get("success"):
        print(json.dumps(out.get("errors", out), indent=1)[:800]); sys.exit(1)
    tokens = out.get("result", [])
    if not tokens:
        print("NO-TOKENS")
    for t in tokens:
        print(f"{t.get('id')}  name={t.get('name')}  status={t.get('status')}  last_used={t.get('last_used')}")

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "buckets":
        cmd_buckets()
    elif c == "tokens":
        cmd_tokens()
    else:
        sys.exit("usage: cf-r2.py buckets|tokens")
