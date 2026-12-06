#!/usr/bin/env python3
"""Harmless read probe for the Scram connector.

GETs https://scram.com/ with the registered credential attached as a
Bearer header via the surrogate exchange. Prints status and a short
body prefix only. No credential value is ever printed.
"""
import json
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response  # noqa: E402


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        print(json.dumps({
            "status": code,
            "redirect_to": newurl,
            "note": "redirect refused by design",
        }))
        raise SystemExit(0)


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else "/"
    if not path.startswith("/"):
        path = "/" + path
    request = urllib.request.Request("https://scram.com" + path)
    add_surrogate_to_request(request, "custom.scram", allowed_hosts=["scram.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            body = response.read(500)
            print(json.dumps({
                "status": response.status,
                "content_type": response.headers.get("Content-Type"),
                "body_prefix": body.decode("utf-8", "replace")[:200],
            }))
    except urllib.error.HTTPError as e:
        body = e.read(500)
        print(json.dumps({
            "status": e.code,
            "content_type": e.headers.get("Content-Type") if e.headers else None,
            "body_prefix": body.decode("utf-8", "replace")[:200],
        }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
