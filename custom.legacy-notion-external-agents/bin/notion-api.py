#!/usr/bin/env python3
"""Minimal authenticated caller for the Notion API (incl. External Agents beta).

Usage:
    notion-api.py GET /v1/users
    notion-api.py POST /v1/agents/query --data '{"page_size": 1}'

Auth: bearer surrogate from the custom.notion-external-agents connector,
injected via authd. Never prints or persists raw credentials.
"""
import json
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (
    add_surrogate_to_request,
    read_json_response,
    DynamicCredentialError,
)

CREDENTIAL = "custom.notion-external-agents"
ALLOWED_HOSTS = ["api.notion.com"]
BASE = "https://api.notion.com"
NOTION_VERSION = "2026-03-11"


def main(argv):
    if len(argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    method, path = argv[1].upper(), argv[2]
    data = None
    if "--data" in argv:
        data = argv[argv.index("--data") + 1].encode()
    out_path = None
    if "--output" in argv:
        out_path = argv[argv.index("--output") + 1]

    req = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers={
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        },
    )
    try:
        add_surrogate_to_request(
            req, CREDENTIAL, allowed_hosts=ALLOWED_HOSTS
        )
    except DynamicCredentialError as exc:
        print(f"credential error: {exc}", file=sys.stderr)
        return 3

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = read_json_response(resp)
            text = json.dumps({"status": resp.status, "body": body}, indent=2)
            if out_path:
                with open(out_path, "w") as f:
                    f.write(text)
                print(f"wrote {len(text)} chars to {out_path}")
            else:
                print(text[:4000])
            return 0
    except urllib.error.HTTPError as exc:
        try:
            err_body = exc.read().decode()[:2000]
        except Exception:
            err_body = "<unreadable>"
        print(json.dumps({"status": exc.code, "error": err_body}, indent=2))
        return 4


if __name__ == "__main__":
    sys.exit(main(sys.argv))
