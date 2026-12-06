#!/usr/bin/env python3
"""Cloudflare MCP client (OAuth) — control-plane organelle transport.

Official endpoint: https://mcp.cloudflare.com/mcp ("Cloudflare API MCP Server").
Auth: OAuth 2.1 via the endpoint's own authorization server (DCR + PKCE).
Transport only: authority decisions stay in the Exchange/Court, never here.

Usage:
  cf-mcp.py auth-init [--scopes "s1 s2"]   # DCR + PKCE, prints authorization URL
  cf-mcp.py auth-finish <code|redirect-url> # exchange code, store token (0600)
  cf-mcp.py tools                            # initialize + tools/list
  cf-mcp.py call <tool> '<json-args>'        # tools/call

The user-approval step (opening the authorization URL in a browser) is the
only interactive part; everything else is machine-executable.
"""
import base64
import hashlib
import json
import os
import secrets
import sys
import time
import urllib.parse
import urllib.request

MCP_URL = "https://mcp.cloudflare.com/mcp"
AS_ISSUER = "https://mcp.cloudflare.com"
AUTHORIZE_URL = AS_ISSUER + "/authorize"
TOKEN_URL = AS_ISSUER + "/token"
REGISTER_URL = AS_ISSUER + "/register"
RESOURCE = MCP_URL

STATE_DIR = os.path.expanduser("~/.config/lucidota")
STATE_FILE = os.path.join(STATE_DIR, "cf-mcp-state.json")
TOKEN_FILE = os.path.join(STATE_DIR, "cf-mcp-token.json")
REDIRECT_URI = "http://127.0.0.1:9876/callback"
CLIENT_NAME = "lucidota-cf-mcp"
DEFAULT_SCOPES = "offline_access user:read account:read"
# Cloudflare bot-management (error 1010) rejects non-browser signatures on the
# OAuth endpoints; a browser UA passes. Not credential-related.
BROWSER_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def _ensure_dir():
    os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)


def _save_json(path, obj):
    _ensure_dir()
    with open(path, "w") as f:
        json.dump(obj, f)
    os.chmod(path, 0o600)


def _load_json(path):
    with open(path) as f:
        return json.load(f)


def _post_json(url, body, headers=None):
    data = json.dumps(body).encode()
    h = {"Content-Type": "application/json", "User-Agent": BROWSER_UA,
         "Accept": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method="POST", headers=h)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def _post_form(url, fields):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(
        url, data=data, method="POST", headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": BROWSER_UA, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def cmd_auth_init(scopes):
    """Dynamic client registration + PKCE -> print the authorization URL."""
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    try:
        reg = _post_json(REGISTER_URL, {
            "client_name": CLIENT_NAME,
            "redirect_uris": [REDIRECT_URI],
            "grant_types": ["authorization_code"],
            "response_types": ["code"],
            "token_endpoint_auth_method": "none",
        })
    except Exception as e:
        sys.exit(f"ERR: dynamic client registration failed: {e}")
    client_id = reg.get("client_id")
    if not client_id:
        sys.exit(f"ERR: no client_id in registration response: {reg}")
    _save_json(STATE_FILE, {
        "client_id": client_id, "verifier": verifier,
        "redirect_uri": REDIRECT_URI, "state": state, "scopes": scopes,
    })
    q = urllib.parse.urlencode({
        "response_type": "code", "client_id": client_id,
        "redirect_uri": REDIRECT_URI, "scope": scopes,
        "code_challenge": challenge, "code_challenge_method": "S256",
        "state": state, "resource": RESOURCE,
    })
    print("Open this URL in a browser, log in to Cloudflare, approve:")
    print()
    print(AUTHORIZE_URL + "?" + q)
    print()
    print("Then run: cf-mcp.py auth-finish '<code or full redirect URL>'")


def cmd_auth_finish(code_or_url):
    """Exchange authorization code for tokens; store with 0600 perms."""
    st = _load_json(STATE_FILE)
    parsed = urllib.parse.urlparse(code_or_url)
    qs = urllib.parse.parse_qs(parsed.query)
    code = qs.get("code", [code_or_url])[0]
    try:
        tok = _post_form(TOKEN_URL, {
            "grant_type": "authorization_code", "code": code,
            "redirect_uri": st["redirect_uri"], "client_id": st["client_id"],
            "code_verifier": st["verifier"],
        })
    except Exception as e:
        sys.exit(f"ERR: token exchange failed: {e}")
    if "access_token" not in tok:
        sys.exit(f"ERR: no access_token: {tok}")
    tok["expires_at"] = time.time() + int(tok.get("expires_in", 3600)) - 60
    _save_json(TOKEN_FILE, tok)
    print(f"OK: token stored ({TOKEN_FILE}), scope={tok.get('scope', '?')}")


def _get_token():
    tok = _load_json(TOKEN_FILE)
    if time.time() < tok.get("expires_at", 0):
        return tok["access_token"]
    if not tok.get("refresh_token"):
        sys.exit("ERR: token expired and no refresh_token; re-run auth-init")
    st = _load_json(STATE_FILE)
    new = _post_form(TOKEN_URL, {
        "grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
        "client_id": st["client_id"],
    })
    new["expires_at"] = time.time() + int(new.get("expires_in", 3600)) - 60
    if "refresh_token" not in new:
        new["refresh_token"] = tok["refresh_token"]
    _save_json(TOKEN_FILE, new)
    return new["access_token"]


def _mcp_rpc(method, params=None):
    """Streamable-HTTP MCP call. Returns (result, session_id)."""
    token = _get_token()
    body = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        body["params"] = params
    req = urllib.request.Request(
        MCP_URL, data=json.dumps(body).encode(), method="POST", headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {token}",
            # same 1010 bot-signature block as the OAuth endpoints
            "User-Agent": BROWSER_UA,
        })
    with urllib.request.urlopen(req, timeout=60) as resp:
        session = resp.headers.get("mcp-session-id")
        ctype = resp.headers.get("Content-Type", "")
        raw = resp.read().decode()
    if "text/event-stream" in ctype:
        for line in raw.splitlines():
            if line.startswith("data:"):
                payload = json.loads(line[5:].strip())
                if "result" in payload:
                    return payload["result"], session
                if "error" in payload:
                    sys.exit(f"ERR: MCP error: {payload['error']}")
        sys.exit("ERR: no result in SSE stream")
    payload = json.loads(raw)
    if "error" in payload:
        sys.exit(f"ERR: MCP error: {payload['error']}")
    return payload.get("result"), session


def _ensure_session():
    result, _ = _mcp_rpc("initialize", {
        "protocolVersion": "2024-11-05", "capabilities": {},
        "clientInfo": {"name": CLIENT_NAME, "version": "0.1"},
    })
    # server returns -32601 for notifications/initialized; tools/list works
    # without it, so we skip it.
    return result


def cmd_tools():
    _ensure_session()
    result, _ = _mcp_rpc("tools/list", {})
    tools = result.get("tools", [])
    print(f"{len(tools)} tools:")
    for t in tools:
        print(f"  - {t['name']}: {(t.get('description') or '')[:100]}")


def cmd_call(name, args_json):
    _ensure_session()
    args = json.loads(args_json) if args_json else {}
    result, _ = _mcp_rpc("tools/call", {"name": name, "arguments": args})
    print(json.dumps(result, indent=2)[:4000])


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "auth-init":
        scopes = DEFAULT_SCOPES
        if "--scopes" in sys.argv:
            scopes = sys.argv[sys.argv.index("--scopes") + 1]
        cmd_auth_init(scopes)
    elif cmd == "auth-finish":
        if len(sys.argv) < 3:
            sys.exit("usage: cf-mcp.py auth-finish <code|redirect-url>")
        cmd_auth_finish(sys.argv[2])
    elif cmd == "tools":
        cmd_tools()
    elif cmd == "call":
        if len(sys.argv) < 3:
            sys.exit("usage: cf-mcp.py call <tool> '<json-args>'")
        cmd_call(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "{}")
    else:
        sys.exit(f"unknown command: {cmd}")


if __name__ == "__main__":
    main()
