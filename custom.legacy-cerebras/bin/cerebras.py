#!/usr/bin/env python3
"""cerebras.py — Cerebras inference via the user-connected custom.cerebras credential.

Usage:
  cerebras.py models                      # list available models
  cerebras.py "prompt" [--model ID] [--max-tokens N] [--system TEXT]

Auth goes through the authd surrogate exchange; the raw key is never
visible here. Only ever talks to api.cerebras.ai.
"""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (
    add_surrogate_to_request,
    read_json_response,
)

API_BASE = "https://api.cerebras.ai/v1"
CRED = "custom.cerebras"
ALLOWED = ("api.cerebras.ai",)
DEFAULT_MODEL = "qwen-3.8-27b"


def _request(method, path, payload=None):
    url = API_BASE + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data:
        req.add_header("Content-Type", "application/json")
    req.add_header(
        "User-Agent",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    )
    add_surrogate_to_request(req, CRED, allowed_hosts=ALLOWED)
    t0, c0 = time.perf_counter(), time.process_time()
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            out = read_json_response(resp)
    except Exception:
        _emit_exchange(method, path, payload, None, "failed", t0, c0)
        raise
    _emit_exchange(method, path, payload, out, "verified", t0, c0)
    return out


_INSTRUMENT = None


def _emit_exchange(method, path, payload, out, outcome, t0, c0):
    """One P1-schema cost event per API call (Abolish Lane B).

    Emitter is the canonical abolish-bureaucracy/instrumentation/
    instrument.py; guarded — a telemetry failure is a stderr note and
    never breaks the API call. Tokens come from the response's own
    `usage` block when the provider returns one; otherwise null
    (never estimated).
    """
    global _INSTRUMENT
    try:
        if _INSTRUMENT is None:
            sys.path.insert(0, os.path.expanduser(
                "~/workspace/abolish-bureaucracy/instrumentation"))
            from instrument import Instrument
            _INSTRUMENT = Instrument(
                task_id=os.environ.get("ABOLISH_TASK_ID", "exchange-cerebras"),
                entry_point="custom-connectors/custom.legacy-cerebras/bin/cerebras.py",
                tier="L5")
        usage = (out or {}).get("usage") or {}
        extra = {"provider": "cerebras", "method": method, "path": path}
        if payload and payload.get("model"):
            extra["model"] = payload["model"]
        if isinstance((out or {}).get("data"), list):
            extra["models_returned"] = len(out["data"])
        _INSTRUMENT.emit(
            "api_call", kind="event", outcome=outcome, api_calls=1,
            tokens_in=usage.get("prompt_tokens"),
            tokens_out=usage.get("completion_tokens"),
            wall_s=round(time.perf_counter() - t0, 6),
            cpu_s=round(time.process_time() - c0, 6), **extra)
    except Exception as ex:
        print(f"exchange telemetry emit failed: {ex}", file=sys.stderr)


def cmd_models():
    out = _request("GET", "/models")
    for m in sorted(out.get("data", []), key=lambda x: x.get("id", "")):
        print(m["id"])


def cmd_chat(args):
    if not args:
        sys.exit('usage: cerebras.py "prompt" [--model ID] [--max-tokens N] [--system TEXT]')
    prompt = args[0]
    model, max_tokens, system = DEFAULT_MODEL, 512, None
    i = 1
    while i < len(args):
        if args[i] == "--model" and i + 1 < len(args):
            model = args[i + 1]; i += 2
        elif args[i] == "--max-tokens" and i + 1 < len(args):
            max_tokens = int(args[i + 1]); i += 2
        elif args[i] == "--system" and i + 1 < len(args):
            system = args[i + 1]; i += 2
        else:
            i += 1
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    out = _request("POST", "/chat/completions", {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
    })
    try:
        msg = out["choices"][0]["message"]
        text = msg.get("content") or msg.get("reasoning") or ""
        print(text)
    except (KeyError, IndexError):
        print(json.dumps(out)[:2000])
        sys.exit(1)


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__.strip())
    if sys.argv[1] == "models":
        cmd_models()
    else:
        cmd_chat(sys.argv[1:])


if __name__ == "__main__":
    main()
