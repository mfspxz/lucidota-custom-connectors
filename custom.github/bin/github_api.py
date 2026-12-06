#!/usr/bin/env python3
"""GitHub API helper — calls api.github.com with the vault-stored token via
the connector surrogate (dynamic_credentials). The real token never appears
in this process, in arguments, or in output.

Usage:
  github_api.py auth-check                 GET /user — proves the token works
  github_api.py get <path>                 GET an api.github.com path, e.g. /user/repos
  github_api.py api <METHOD> <path> [--json '<body>']

Prints one JSON object: {"http_status": int, "payload": ...} to stdout.
Exit code 0 when the API answered (any status); the caller classifies.
"""
import argparse, json, sys, urllib.request, urllib.error

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request

BASE = "https://api.github.com"
HOSTS = ["api.github.com"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def call(method, path, data=None, timeout=120):
    if not path.startswith("/"):
        path = "/" + path
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "lucidota-vault-connector")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    add_surrogate_to_request(req, "custom.github", allowed_hosts=HOSTS)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as ex:
        return ex.code, ex.read()
    except Exception as ex:
        return None, str(ex).encode()


def emit(status, raw):
    try:
        payload = json.loads(raw)
    except Exception:
        payload = raw.decode("utf-8", "replace")[:2000]
    print(json.dumps({"http_status": status, "payload": payload}, indent=1))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth-check")
    g = sub.add_parser("get")
    g.add_argument("path")
    a = sub.add_parser("api")
    a.add_argument("method")
    a.add_argument("path")
    a.add_argument("--json", default=None)
    args = ap.parse_args()

    if args.cmd == "auth-check":
        status, raw = call("GET", "/user")
        try:
            payload = json.loads(raw)
        except Exception:
            payload = {}
        if status == 200:
            summary = {
                "http_status": 200,
                "login": payload.get("login"),
                "id": payload.get("id"),
                "type": payload.get("type"),
            }
            print(json.dumps(summary, indent=1))
            return 0
        return emit(status, raw)
    if args.cmd == "get":
        status, raw = call("GET", args.path)
        return emit(status, raw)
    if args.cmd == "api":
        data = args.json.encode() if args.json is not None else None
        status, raw = call(args.method.upper(), args.path, data=data)
        return emit(status, raw)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
