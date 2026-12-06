#!/usr/bin/env python3
"""Scrape a single URL via Decodo Web Data API.

Correct shape (Decodo's own agent-skills reference, references/api-curl.md,
updated 2026-10):
  POST https://data.decodo.com/v1/scrape
  Authorization: Bearer <api-key>
  {"target":"universal","url":"https://example.com","markdown":true}

The old CLI pointed at https://api.decodo.com/v1/scrape which never existed.

Response envelope: {"results":[{"content":..., "status_code":..., "task_id":...}]}.
Scraped content lives under results[0].content (Markdown text when
markdown:true, HTML otherwise).

NOTE: endpoint shape verified against Decodo's public docs only. A live
call has not succeeded from this environment yet -- run one scrape at
delivery time to confirm.
"""
import sys, json, argparse, urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

HOST = "data.decodo.com"
URL = f"https://{HOST}/v1/scrape"

def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("url", help="URL to scrape")
    p.add_argument("--format", default="markdown", choices=["markdown", "html"],
                   help="Output format (default: markdown)")
    p.add_argument("--js", action="store_true",
                   help="Enable JavaScript rendering (param name unverified; needs live test)")
    args = p.parse_args()

    payload = {"target": "universal", "url": args.url}
    if args.format == "markdown":
        payload["markdown"] = True
    if args.js:
        payload["js_render"] = True  # param name not in public docs; verify live

    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    add_surrogate_to_request(req, "custom.decodo", allowed_hosts=[HOST])
    resp = urllib.request.urlopen(req, timeout=120)
    print(json.dumps(read_json_response(resp), indent=2))

if __name__ == "__main__":
    main()
