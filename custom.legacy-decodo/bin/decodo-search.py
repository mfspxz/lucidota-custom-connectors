#!/usr/bin/env python3
"""Live web search via Decodo Web Data API.

Correct shape (Decodo's own agent-skills reference, references/api-curl.md,
updated 2026-10; help.decodo.com confirms target templates):
  POST https://data.decodo.com/v1/scrape
  Authorization: Bearer <api-key>
  {"target":"google_search","query":"...","parse":true,"geo":"ca"}

There is NO /v1/search endpoint -- the old CLI pointed at
https://api.decodo.com/v1/search which never existed (404 on every path).

Response envelope: {"results":[{"content":..., "status_code":..., "task_id":...}]}.
Parsed SERP payload lives under results[0].content.

NOTE: endpoint shape verified against Decodo's public docs only. A live
call has not succeeded from this environment yet -- run one search at
delivery time to confirm the key carries the Web Data API product.
"""
import sys, json, argparse, urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

HOST = "data.decodo.com"
URL = f"https://{HOST}/v1/scrape"

TARGETS = {
    "google": "google_search",
    "bing": "bing_search",
    "duckduckgo": "duckduckgo_search",
}

def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("query", help="Search query")
    p.add_argument("--engine", choices=sorted(TARGETS), default="google",
                   help="Search engine (default: google)")
    p.add_argument("--country", default="ca",
                   help="Geo/country code for localization (default: ca)")
    args = p.parse_args()

    payload = json.dumps({
        "target": TARGETS[args.engine],
        "query": args.query,
        "parse": True,
        "geo": args.country,
    }).encode()

    req = urllib.request.Request(
        URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    add_surrogate_to_request(req, "custom.decodo", allowed_hosts=[HOST])
    resp = urllib.request.urlopen(req, timeout=120)
    print(json.dumps(read_json_response(resp), indent=2))

if __name__ == "__main__":
    main()
