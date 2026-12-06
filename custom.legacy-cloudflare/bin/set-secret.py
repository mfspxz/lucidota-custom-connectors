#!/usr/bin/env python3
"""Set a Cloudflare Worker secret via the API using the vault credential.

Usage:
  set-secret.py --account <acct-id> --script <name> --secret-name <NAME>
Reads the secret VALUE from stdin (never from argv — argv is visible in ps).

PUT /client/v4/accounts/{id}/workers/scripts/{name}/secrets
Body: {"name": ..., "text": ..., "type": "secret_text"}
"""
import argparse
import json
import sys
import urllib.request
import urllib.error

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (
    add_surrogate_to_request,
    read_json_response,
    DynamicCredentialError,
)

API = "https://api.cloudflare.com/client/v4"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--secret-name", required=True)
    args = ap.parse_args()

    value = sys.stdin.read().strip()
    if not value:
        print("SECRET_ERROR: empty value on stdin", file=sys.stderr)
        return 2

    url = f"{API}/accounts/{args.account}/workers/scripts/{args.script}/secrets"
    payload = json.dumps(
        {"name": args.secret_name, "text": value, "type": "secret_text"}
    ).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="PUT")
    req.add_header("Content-Type", "application/json")
    try:
        add_surrogate_to_request(
            req,
            "custom.cloudflare",
            entry_name="access_token",
            allowed_hosts=["api.cloudflare.com"],
        )
    except DynamicCredentialError as e:
        print(f"CREDENTIAL_ERROR: {e}", file=sys.stderr)
        return 2

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = read_json_response(resp)
    except urllib.error.HTTPError as e:
        try:
            err_body = e.read().decode("utf-8", errors="replace")[:1000]
        except Exception:
            err_body = "<unreadable>"
        print(f"REQUEST_ERROR: HTTP {e.code}: {err_body}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"REQUEST_ERROR: {e}", file=sys.stderr)
        return 1

    if data.get("success"):
        print(json.dumps({"ok": True, "secret": args.secret_name}))
        return 0
    print(json.dumps({"ok": False, "errors": data.get("errors")}, indent=2))
    return 1


if __name__ == "__main__":
    sys.exit(main())
