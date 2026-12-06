#!/usr/bin/env python3
"""Brute-force endpoint discovery on Lucidota's Scram app host.

Tries a wordlist of candidate paths with the registered credential
attached (Bearer, via the surrogate exchange). Prints only paths
whose response is NOT a blank 404, plus a final count. No credential
value is ever printed or stored.
"""
import json
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request  # noqa: E402

HOST = "fxa6j11ttx4iqeri2qrmkqgv.dev.scramapps.com"
BASE = "https://" + HOST

WORDS = [
    # the literal from the user's curl and service-flavoured guesses
    "endpoint", "endpoints", "api", "health", "status", "ping", "version",
    "config", "settings", "info", "meta", "openapi.json", "swagger",
    "docs", "graphql", "rpc", "invoke", "function", "functions", "run",
    "echo", "test", "hello",
    # auth / identity
    "auth", "login", "logout", "register", "signup", "sign-up", "session",
    "sessions", "token", "tokens", "key", "keys", "apikey", "api-key",
    "me", "user", "users", "account", "accounts", "profile", "profiles",
    "current-user", "current_user",
    # project structure
    "project", "projects", "app", "apps", "branch", "branches", "page",
    "pages", "data", "records", "record", "table", "tables", "query",
    "search", "index", "directory", "list", "listings", "catalog",
    # Cute City domain primitives
    "person", "people", "organization", "organizations", "org", "orgs",
    "membership", "memberships", "member", "members", "capability",
    "capabilities", "workorder", "workorders", "work-order", "work-orders",
    "place", "places", "event", "events", "schedule", "schedules",
    "reservation", "reservations", "resource", "resources", "assignment",
    "assignments", "artifact", "artifacts", "observation", "observations",
    "conversation", "conversations", "message", "messages", "relationship",
    "relationships", "evidence", "receipt", "receipts",
    # Cute City features from the build log
    "city", "city-index", "cityIndex", "city_index", "register",
    "place-register", "destination", "destinations", "district",
    "districts", "home", "dashboard", "admin", "directory-search",
    "getPlaces", "listPlaces", "searchPlaces", "get-places",
    "list-places", "search-places",
    # directing / AI
    "continue", "prompt", "prompts", "chat", "ai", "agent", "turn",
    "turns", "build", "deploy", "publish", "preview", "support",
]

PREFIXES = ["/api/", "/api/v1/", "/", "/api/aAA_00001/", "/api/usAA_00002/",
            "/aAA_00001/api/", "/app/aAA_00001/api/", "/api/endpoint/"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def probe(opener, path):
    request = urllib.request.Request(BASE + path, method="GET")
    add_surrogate_to_request(request, "custom.scram", allowed_hosts=[HOST])
    try:
        with opener.open(request, timeout=10) as response:
            body = response.read(2000).decode("utf-8", "replace")
            return response.status, body
    except urllib.error.HTTPError as e:
        body = e.read(2000).decode("utf-8", "replace")
        return e.code, body
    except Exception as e:  # noqa: BLE001
        return None, str(e)[:120]


def main() -> int:
    opener = urllib.request.build_opener(NoRedirect())
    paths = []
    seen = set()
    for prefix in PREFIXES:
        for word in WORDS:
            p = prefix + word
            if p not in seen:
                seen.add(p)
                paths.append(p)
    hits = []
    for i, path in enumerate(paths, 1):
        status, body = probe(opener, path)
        if status != 404 or body.strip():
            hits.append({"path": path, "status": status, "body": body[:500]})
            print(json.dumps(hits[-1]), flush=True)
        if i % 100 == 0:
            print(f"... {i}/{len(paths)} tried, {len(hits)} hits", flush=True)
    print(json.dumps({"tried": len(paths), "hits": len(hits)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
