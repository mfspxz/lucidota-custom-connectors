#!/usr/bin/env python3
"""Call the Scram app API for Lucidota's Cute City app.

Usage:
  scram_api.py GET /api/endpoint
  scram_api.py POST /api/<path> '<json body>'

The registered credential is attached as a Bearer header via the
surrogate exchange. Only the app host below is allowed. Status,
content type and the response body (truncated) are printed. No
credential value is ever printed.
"""
import json
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request  # noqa: E402

HOST = "fxa6j11ttx4iqeri2qrmkqgv.dev.scramapps.com"
BASE = "https://" + HOST


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        print(json.dumps({"status": code, "redirect_to": newurl,
                          "note": "redirect refused by design"}))
        raise SystemExit(0)


def main() -> int:
    method = (sys.argv[1] if len(sys.argv) > 1 else "GET").upper()
    path = sys.argv[2] if len(sys.argv) > 2 else "/api/endpoint"
    if not path.startswith("/"):
        path = "/" + path
    body = None
    headers = {}
    if len(sys.argv) > 3:
        body = sys.argv[3].encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(BASE + path, data=body, method=method, headers=headers)
    add_surrogate_to_request(request, "custom.scram", allowed_hosts=[HOST])
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
            data = response.read(20000)
            print(json.dumps({
                "status": response.status,
                "content_type": response.headers.get("Content-Type"),
                "body": data.decode("utf-8", "replace"),
            }))
    except urllib.error.HTTPError as e:
        data = e.read(20000)
        print(json.dumps({
            "status": e.code,
            "content_type": e.headers.get("Content-Type") if e.headers else None,
            "body": data.decode("utf-8", "replace"),
        }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
