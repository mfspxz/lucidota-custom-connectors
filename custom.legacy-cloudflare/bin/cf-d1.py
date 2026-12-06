#!/usr/bin/env python3
"""Run D1 SQL via Cloudflare v4 API using the stored custom.cloudflare credential.

Usage: cf-d1.py --db <name-or-uuid> --sql "SELECT 1" [--params '["a"]'] [--account <id>]
"""
import json
import re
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
        url, data=data, method=method, headers={"Content-Type": "application/json"}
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
        sys.exit("ERR: no Cloudflare accounts visible to this token")
    return accts[0]["id"]


def resolve_db(acct, db):
    if re.fullmatch(r"[0-9a-f]{32}", db or ""):
        return db
    r = api("GET", f"/accounts/{acct}/d1/database?per_page=100")
    for d in r.get("result") or []:
        if d.get("name") == db:
            return d["uuid"]
    sys.exit(f"ERR: D1 database not found: {db}")


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--sql")
    ap.add_argument("--params", default="[]")
    ap.add_argument("--account")
    ap.add_argument("--batch", action="store_true",
                    help="read JSON array of {sql,params} from stdin, POST to /batch")
    args = ap.parse_args()

    acct = resolve_account(args.account)
    db = resolve_db(acct, args.db)
    if args.batch:
        try:
            stmts = json.load(sys.stdin)
        except json.JSONDecodeError:
            sys.exit("ERR: --batch expects a JSON array on stdin")
        r = api("POST", f"/accounts/{acct}/d1/database/{db}/query",
                {"batch": stmts})
        if not r.get("success"):
            sys.exit("ERR d1 batch: " + json.dumps(r.get("errors")))
        print(json.dumps({"success": True, "statements": len(stmts)}))
        return
    if not args.sql:
        sys.exit("ERR: --sql is required unless --batch is used")
    try:
        params = json.loads(args.params)
    except json.JSONDecodeError:
        sys.exit("ERR: --params must be valid JSON array")
    r = api(
        "POST",
        f"/accounts/{acct}/d1/database/{db}/query",
        {"sql": args.sql, "params": params},
    )
    if not r.get("success"):
        sys.exit("ERR d1: " + json.dumps(r.get("errors")))
    print(json.dumps(r.get("result")))


if __name__ == "__main__":
    main()
