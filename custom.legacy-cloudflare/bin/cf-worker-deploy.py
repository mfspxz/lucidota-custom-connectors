#!/usr/bin/env python3
"""Upload a Worker script via Cloudflare v4 API using the stored credential.

Usage: cf-worker-deploy.py --script <name> --file <path.js> [--account <id>]
       [--kv NAMESPACE_ID:binding ...] [--compat-date YYYY-MM-DD]
"""
import json
import os
import sys
import urllib.request
import uuid

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (  # noqa: E402
    add_surrogate_to_request,
    ensure_allowed_url,
    read_json_response,
)

API = "https://api.cloudflare.com/client/v4"
HOSTS = ["api.cloudflare.com"]


def resolve_account(acct):
    if acct:
        return acct
    url = API + "/accounts?per_page=50"
    ensure_allowed_url(url, HOSTS)
    req = urllib.request.Request(url, method="GET")
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=HOSTS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        r = read_json_response(resp)
    accts = r.get("result") or []
    if not accts:
        sys.exit("ERR: no Cloudflare accounts visible to this token")
    return accts[0]["id"]


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--account")
    ap.add_argument("--kv", nargs="*", default=[],
                    help="KV bindings as NAMESPACE_ID:binding_name")
    ap.add_argument("--d1", nargs="*", default=[],
                    help="D1 bindings as DATABASE_ID:binding_name")
    ap.add_argument("--compat-date", default="2026-10-01")
    args = ap.parse_args()

    acct = resolve_account(args.account)
    with open(args.file) as f:
        code = f.read()

    fname = os.path.basename(args.file)
    metadata = {
        "main_module": fname,
        "compatibility_date": args.compat_date,
    }
    kv_binds = []
    for item in args.kv:
        ns_id, _, name = item.partition(":")
        if not ns_id or not name:
            sys.exit(f"ERR: bad --kv value (want NAMESPACE_ID:binding_name): {item}")
        kv_binds.append({"namespace_id": ns_id, "name": name})
    if kv_binds:
        metadata["bindings"] = [{"type": "kv_namespace", **b} for b in kv_binds]
    d1_binds = []
    for item in args.d1:
        db_id, _, name = item.partition(":")
        if not db_id or not name:
            sys.exit(f"ERR: bad --d1 value (want DATABASE_ID:binding_name): {item}")
        d1_binds.append({"type": "d1", "name": name, "id": db_id})
    if d1_binds:
        metadata.setdefault("bindings", []).extend(d1_binds)

    fname = os.path.basename(args.file)
    boundary = uuid.uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="metadata"\r\n'
        f"Content-Type: application/json\r\n\r\n{json.dumps(metadata)}\r\n",
        f'--{boundary}\r\nContent-Disposition: form-data; name="{fname}"; '
        f'filename="{fname}"\r\n'
        f"Content-Type: application/javascript+module\r\n\r\n{code}\r\n",
        f"--{boundary}--\r\n",
    ]
    body = "".join(parts).encode()
    url = f"{API}/accounts/{acct}/workers/scripts/{args.script}"
    ensure_allowed_url(url, HOSTS)
    req = urllib.request.Request(
        url,
        data=body,
        method="PUT",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=HOSTS)
    with urllib.request.urlopen(req, timeout=120) as resp:
        r = read_json_response(resp)
    if not r.get("success"):
        sys.exit("ERR deploy: " + json.dumps(r.get("errors")))
    print(json.dumps({"success": True, "script": args.script,
                      "url": f"https://{args.script}.cutecity.workers.dev"}))


if __name__ == "__main__":
    main()
