#!/usr/bin/env python3
"""Crawl a whole site via Decodo Web Data API.

Decodo's Web Data API (launched 2026-10-12) names four endpoints:
  /scrape, /search, /map, /crawl  (decodo.com/scraping)
hosted on data.decodo.com (Decodo's agent-skills reference documents
POST https://data.decodo.com/v1/scrape with Bearer auth).

  POST https://data.decodo.com/v1/crawl
  Authorization: Bearer <api-key>
  {"url":"https://example.com","limit":100,"format":"markdown"}

CAVEAT: the /v1/crawl path is inferred from the product's endpoint names --
no public technical reference for its exact payload was found. Crawl jobs
may be async (task id + results polling). Verify with a live call at
delivery time; adjust from the real response.
"""
import sys, json, argparse, urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

HOST = "data.decodo.com"
URL = f"https://{HOST}/v1/crawl"

def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("url", help="Site URL to crawl")
    p.add_argument("--limit", type=int, default=100,
                   help="Max pages (default: 100)")
    p.add_argument("--format", default="markdown", choices=["markdown", "html"],
                   help="Output format (default: markdown)")
    args = p.parse_args()

    payload = json.dumps({
        "url": args.url,
        "limit": args.limit,
        "format": args.format,
    }).encode()

    req = urllib.request.Request(
        URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    add_surrogate_to_request(req, "custom.decodo", allowed_hosts=[HOST])
    resp = urllib.request.urlopen(req, timeout=300)
    print(json.dumps(read_json_response(resp), indent=2))

if __name__ == "__main__":
    main()
