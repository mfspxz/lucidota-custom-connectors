#!/usr/bin/env python3
"""cf-ai.py — call Cloudflare Workers AI via the secret-gated lucidota-ai proxy.

Usage:
  cf-ai.py "prompt" [--model ID] [--max-tokens N] [--system TEXT]

The proxy key comes from keyman (CF_AI_PROXY_KEY); never printed.
"""
import json
import subprocess
import sys
import urllib.request
import urllib.error

PROXY = "https://lucidota-ai.cutecity.workers.dev/v1/chat"
DEFAULT_MODEL = "@cf/google/gemma-4-26b-a4b-it"


def proxy_key():
    out = subprocess.run(
        ["/home/hatch/workspace/bin/keyman.py", "get", "CF_AI_PROXY_KEY"],
        capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__.strip())
    prompt, model, max_tokens, system = sys.argv[1], DEFAULT_MODEL, 512, None
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == "--model" and i + 1 < len(sys.argv):
            model = sys.argv[i + 1]; i += 2
        elif sys.argv[i] == "--max-tokens" and i + 1 < len(sys.argv):
            max_tokens = int(sys.argv[i + 1]); i += 2
        elif sys.argv[i] == "--system" and i + 1 < len(sys.argv):
            system = sys.argv[i + 1]; i += 2
        else:
            i += 1
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    req = urllib.request.Request(
        PROXY,
        data=json.dumps({"messages": messages, "model": model, "max_tokens": max_tokens}).encode(),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-proxy-key": proxy_key(),
            # workers.dev sits behind Cloudflare bot checks; urllib's default UA gets 1010
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            out = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"proxy HTTP {e.code}: {e.read()[:300]}")
    print(out.get("response", out))


if __name__ == "__main__":
    main()
