#!/usr/bin/env python3
"""Verify the stored custom.deepseek credential: list models, then probe one.

Prints model ids and a minimal completion result. Never prints the credential.
Usage: deepseek-verify.py [model-id]   (default: deepseek-chat)
"""
import json
import sys
import time
import urllib.request
import urllib.error

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (
    add_surrogate_to_request,
    read_json_response,
    DynamicCredentialError,
)

ALLOWED = ["api.deepseek.com"]
CRED = "custom.deepseek"


def authed(url, entry="access_token"):
    req = urllib.request.Request(url)
    add_surrogate_to_request(req, CRED, entry_name=entry, allowed_hosts=ALLOWED)
    return req


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    # entry name may carry the triple-c typo seen on other connectors; try both
    entry = "access_token"
    try:
        req = authed("https://api.deepseek.com/v1/models", entry)
    except DynamicCredentialError:
        entry = "acccess_token"
        try:
            req = authed("https://api.deepseek.com/v1/models", entry)
        except DynamicCredentialError as exc:
            print(f"CREDENTIAL_ERROR: {exc}", file=sys.stderr)
            return 2
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = read_json_response(resp)
            models = [m.get("id") for m in body.get("data", [])]
    except urllib.error.HTTPError as exc:
        print(f"MODELS_HTTP_{exc.code}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"REQUEST_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print("models:", ", ".join(models) if models else "(none listed)")

    model = sys.argv[1] if len(sys.argv) > 1 else (models[0] if models else "deepseek-chat")
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
        "max_tokens": 8,
    }).encode()
    req = urllib.request.Request(
        "https://api.deepseek.com/v1/chat/completions",
        data=payload, headers={"Content-Type": "application/json"}, method="POST")
    add_surrogate_to_request(req, CRED, entry_name=entry, allowed_hosts=ALLOWED)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = read_json_response(resp)
            text = data["choices"][0]["message"]["content"]
            print(f"probe {model}: HTTP {resp.status} in {int((time.time()-t0)*1000)}ms reply={text!r}")
    except urllib.error.HTTPError as exc:
        print(f"PROBE_HTTP_{exc.code} on {model}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"PROBE_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
