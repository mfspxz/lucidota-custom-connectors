#!/usr/bin/env python3
"""Minimal KV helper via Cloudflare v4 API using the stored credential.

Usage:
  cf-kv.py ns-create --title <title>            -> prints namespace id
  cf-kv.py ns-list
  cf-kv.py get --ns <id> --key <key>
  cf-kv.py put --ns <id> --key <key> --value <v> | --value-file <path>
"""
import json
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (  # noqa: E402
    add_surrogate_to_request,
    ensure_allowed_url,
    read_json_response,
)

API = "https://api.cloudflare.com/client/v4"
HOSTS = ["api.cloudflare.com"]


def api(method, path, body=None):
    url = API + path
    ensure_allowed_url(url, HOSTS)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=HOSTS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return read_json_response(resp)


def resolve_account(acct):
    if acct:
        return acct
    r = api("GET", "/accounts?per_page=50")
    accts = r.get("result") or []
    if not accts:
        sys.exit("ERR: no accounts visible")
    return accts[0]["id"]


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["ns-create", "ns-list", "get", "put"])
    ap.add_argument("--title")
    ap.add_argument("--ns")
    ap.add_argument("--key")
    ap.add_argument("--value")
    ap.add_argument("--value-file")
    ap.add_argument("--account")
    args = ap.parse_args()
    acct = resolve_account(args.account)

    if args.cmd == "ns-create":
        r = api("POST", f"/accounts/{acct}/storage/kv/namespaces",
                {"title": args.title})
    elif args.cmd == "ns-list":
        r = api("GET", f"/accounts/{acct}/storage/kv/namespaces?per_page=100")
    elif args.cmd == "get":
        r = api("GET", f"/accounts/{acct}/storage/kv/namespaces/"
                       f"{args.ns}/values/{args.key}")
        # values endpoint returns raw bytes, not JSON; handled below
        print("(raw value endpoint — not implemented for JSON shell)")
        return
    elif args.cmd == "put":
        # values endpoint wants raw body; do it manually
        url = (f"{API}/accounts/{acct}/storage/kv/namespaces/"
               f"{args.ns}/values/{args.key}")
        ensure_allowed_url(url, HOSTS)
        val = args.value
        if args.value_file:
            with open(args.value_file) as f:
                val = f.read()
        req = urllib.request.Request(
            url, data=val.encode(), method="PUT",
            headers={"Content-Type": "text/plain"})
        add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=HOSTS)
        with urllib.request.urlopen(req, timeout=30) as resp:
            r = read_json_response(resp)
    if not r.get("success"):
        sys.exit("ERR kv: " + json.dumps(r.get("errors")))
    print(json.dumps(r.get("result")))


if __name__ == "__main__":
    main()
