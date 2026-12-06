#!/usr/bin/env python3
"""lanectl-facing Cloudflare helpers. Read-only except script-delete.
Subcommands: verify, account, script-get, script-delete. Never prints secrets."""
import json, sys, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

API = "https://api.cloudflare.com/client/v4"
HOSTS = ["api.cloudflare.com"]
CRED = "custom.cloudflare"

def req(method, path, data=None, headers=None):
    r = urllib.request.Request(API + path, data=data, method=method)
    for k, v in (headers or {}).items():
        r.add_header(k, v)
    add_surrogate_to_request(r, CRED, allowed_hosts=HOSTS)
    with urllib.request.urlopen(r, timeout=60) as resp:
        return read_json_response(resp)

def main():
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    sub.add_parser("account")
    g = sub.add_parser("script-get"); g.add_argument("--account", required=True); g.add_argument("--script", required=True)
    d = sub.add_parser("script-delete"); d.add_argument("--account", required=True); d.add_argument("--script", required=True)
    s = sub.add_parser("workers-subdomain"); s.add_argument("--account", required=True)
    e = sub.add_parser("subdomain-enable"); e.add_argument("--account", required=True); e.add_argument("--script", required=True)
    a = ap.parse_args()

    if a.cmd == "verify":
        out = req("GET", "/user/tokens/verify")
        print(json.dumps({"success": out.get("success"), "status": out.get("result", {}).get("status")}))
        sys.exit(0 if out.get("success") else 1)
    if a.cmd == "account":
        out = req("GET", "/accounts?per_page=20")
        accts = [{"id": x["id"], "name": x.get("name")} for x in (out.get("result") or [])]
        print(json.dumps({"success": out.get("success"), "accounts": accts}))
        sys.exit(0 if out.get("success") else 1)
    if a.cmd == "script-get":
        out = req("GET", f"/accounts/{a.account}/workers/scripts/{a.script}")
        ok = out.get("success")
        print(json.dumps({"success": ok, "id": (out.get("result") or {}).get("id")}))
        sys.exit(0 if ok else 1)
    if a.cmd == "script-delete":
        out = req("DELETE", f"/accounts/{a.account}/workers/scripts/{a.script}")
        print(json.dumps({"success": out.get("success")}))
        sys.exit(0 if out.get("success") else 1)
    if a.cmd == "workers-subdomain":
        out = req("GET", f"/accounts/{a.account}/workers/subdomain")
        print(json.dumps({"success": out.get("success"), "subdomain": (out.get("result") or {}).get("subdomain")}))
        sys.exit(0 if out.get("success") else 1)
    if a.cmd == "subdomain-enable":
        # Raw API uploads do NOT auto-publish the workers.dev route; without
        # this the script answers 404 "error code: 1042" on its public URL.
        out = req("POST", f"/accounts/{a.account}/workers/scripts/{a.script}/subdomain", {"enabled": True})
        print(json.dumps({"success": out.get("success")}))
        sys.exit(0 if out.get("success") else 1)

main()
