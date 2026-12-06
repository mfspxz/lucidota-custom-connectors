#!/usr/bin/env python3
"""Deploy a Cloudflare Worker script via the API using the vault credential.

Usage:
  deploy-worker.py --account <acct-id> --script <name> --file <path> [--compat <date>]

Uploads an ES module worker with PUT /client/v4/accounts/{id}/workers/scripts/{name}.
Existing secrets and bindings are preserved (script upload only replaces code).
Auth: custom.cloudflare vault credential via authd surrogate (bearer header).
"""
import argparse
import json
import mimetypes
import sys
import urllib.request
import urllib.error

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (
    add_surrogate_to_request,
    read_json_response,
    DynamicCredentialError,
)

API = "https://api.cloudflare.com/client/v4"


def build_multipart(metadata: dict, filename: str, content: bytes):
    boundary = "----hatch-deploy-boundary"
    parts = []
    parts.append(
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="metadata"\r\n'
        "Content-Type: application/json\r\n\r\n"
        + json.dumps(metadata)
        + "\r\n"
    )
    ctype = mimetypes.guess_type(filename)[0] or "application/javascript+module"
    # Cloudflare decides module-vs-classic parsing from the part's content type:
    # plain application/javascript is treated as a classic service-worker script
    # (where `export` is a SyntaxError). Force the module type for .js/.mjs.
    if filename.endswith((".js", ".mjs")):
        ctype = "application/javascript+module"
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{filename}"; filename="{filename}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    )
    body = b"".join(p.encode("utf-8") for p in parts[:1])
    body += parts[1].encode("utf-8") + content + b"\r\n"
    body += f"--{boundary}--\r\n".encode("utf-8")
    return body, boundary


def bindings_from_wrangler(worker_file):
    """Parse [[d1_databases]] / [[kv_namespaces]] / [[r2_buckets]] from the
    wrangler.toml next to the worker file into API binding metadata."""
    import os
    import re

    toml_path = os.path.join(os.path.dirname(os.path.abspath(worker_file)), "wrangler.toml")
    if not os.path.exists(toml_path):
        return []
    text = open(toml_path).read()
    bindings = []

    def section_blocks(name):
        # naive TOML [[section]] splitter good enough for wrangler files
        parts = re.split(r"^\[\[" + name + r"\]\]\s*$", text, flags=re.M)
        return parts[1:]

    for block in section_blocks("d1_databases"):
        chunk = block.split("[[", 1)[0]
        name = re.search(r'^binding\s*=\s*"([^"]+)"', chunk, re.M)
        did = re.search(r'^database_id\s*=\s*"([^"]+)"', chunk, re.M)
        if name and did:
            bindings.append({"type": "d1", "name": name.group(1), "id": did.group(1)})
    for block in section_blocks("kv_namespaces"):
        chunk = block.split("[[", 1)[0]
        name = re.search(r'^binding\s*=\s*"([^"]+)"', chunk, re.M)
        kid = re.search(r'^id\s*=\s*"([^"]+)"', chunk, re.M)
        if name and kid:
            bindings.append({"type": "kv_namespace", "name": name.group(1), "namespace_id": kid.group(1)})
    for block in section_blocks("r2_buckets"):
        chunk = block.split("[[", 1)[0]
        name = re.search(r'^binding\s*=\s*"([^"]+)"', chunk, re.M)
        bucket = re.search(r'^bucket_name\s*=\s*"([^"]+)"', chunk, re.M)
        if name and bucket:
            bindings.append({"type": "r2_bucket", "name": name.group(1), "bucket_name": bucket.group(1)})
    return bindings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--compat", default="2026-10-01")
    args = ap.parse_args()

    with open(args.file, "rb") as f:
        content = f.read()

    metadata = {
        "main_module": args.file.split("/")[-1],
        "compatibility_date": args.compat,
    }
    # Preserve bindings: the PUT script endpoint REPLACES bindings with whatever
    # is in metadata (omitting them wipes D1/KV/R2 bindings). Parse wrangler.toml
    # next to the file so redeploys keep working bindings.
    bindings = bindings_from_wrangler(args.file)
    if bindings:
        metadata["bindings"] = bindings
    body, boundary = build_multipart(metadata, metadata["main_module"], content)

    url = f"{API}/accounts/{args.account}/workers/scripts/{args.script}"
    req = urllib.request.Request(url, data=body, method="PUT")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    try:
        add_surrogate_to_request(
            req,
            "custom.cloudflare",
            entry_name="access_token",
            allowed_hosts=["api.cloudflare.com"],
        )
    except DynamicCredentialError as e:
        print(f"CREDENTIAL_ERROR: {e}", file=sys.stderr)
        return 2

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = read_json_response(resp)
    except urllib.error.HTTPError as e:
        try:
            err_body = e.read().decode("utf-8", errors="replace")[:2000]
        except Exception:
            err_body = "<unreadable>"
        print(f"REQUEST_ERROR: HTTP {e.code}: {err_body}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"REQUEST_ERROR: {e}", file=sys.stderr)
        return 1

    if data.get("success"):
        print(json.dumps({"ok": True, "script": args.script, "size": len(content)}))
        return 0
    print(json.dumps({"ok": False, "errors": data.get("errors")}, indent=2))
    return 1


if __name__ == "__main__":
    sys.exit(main())
