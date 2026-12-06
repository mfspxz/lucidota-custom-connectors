#!/usr/bin/env python3
"""Decide API helper — calls api.trydecide.ai with the vault-stored key via
the connector surrogate (dynamic_credentials). The real key never appears
in this process, in arguments, or in output.

Usage:
  decide_api.py auth-check
  decide_api.py submit-spreadsheet <file> [--prompt-file <path>] [--output-format both]
  decide_api.py get-spreadsheet <conversionId>
  decide_api.py submit-document <file> [--schema <name>] [--return-sources true]
  decide_api.py get-document <extractionId>
  decide_api.py extract-image <file>

Prints one JSON object: {"http_status": int, "payload": ...} to stdout.
Exit code 0 when the API answered (any status); the caller classifies.
"""
import argparse, json, sys, urllib.request, urllib.error, uuid
from pathlib import Path

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request

BASE = "https://api.trydecide.ai"
HOSTS = ["api.trydecide.ai"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def call(method, path, data=None, headers=None, timeout=600):
    req = urllib.request.Request(BASE + path, data=data, method=method)
    for h, v in (headers or {}).items():
        req.add_header(h, v)
    add_surrogate_to_request(req, "custom.decide", allowed_hosts=HOSTS)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as ex:
        return ex.code, ex.read()
    except Exception as ex:
        return None, str(ex).encode()


def multipart(fields, file_field, file_path, content_type):
    boundary = "----decide" + uuid.uuid4().hex
    body = b""
    for name, val in fields.items():
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; "
             f"filename=\"{Path(file_path).name}\"\r\nContent-Type: {content_type}\r\n\r\n").encode()
    body += Path(file_path).read_bytes() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}


def emit(status, raw):
    try:
        payload = json.loads(raw)
    except Exception:
        payload = {"raw": raw.decode(errors="replace")[:2000]}
    print(json.dumps({"http_status": status, "payload": payload}))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth-check")
    s = sub.add_parser("submit-spreadsheet")
    s.add_argument("file"); s.add_argument("--prompt-file"); s.add_argument("--output-format", default="both")
    s = sub.add_parser("get-spreadsheet"); s.add_argument("id")
    s = sub.add_parser("submit-document")
    s.add_argument("file"); s.add_argument("--schema"); s.add_argument("--return-sources", default="true")
    s = sub.add_parser("get-document"); s.add_argument("id")
    s = sub.add_parser("extract-image"); s.add_argument("file")
    a = ap.parse_args()

    if a.cmd == "auth-check":
        status, raw = call("POST", "/v1/spreadsheets", data=b"{}",
                           headers={"Content-Type": "application/json"}, timeout=120)
        return emit(status, raw)
    if a.cmd == "submit-spreadsheet":
        fields = {"output_format": a.output_format}
        if a.prompt_file:
            fields["prompt"] = Path(a.prompt_file).read_text()
        body, headers = multipart(fields, "file", a.file, "application/zip")
        status, raw = call("POST", "/v1/spreadsheets", data=body, headers=headers)
        return emit(status, raw)
    if a.cmd == "get-spreadsheet":
        status, raw = call("GET", f"/v1/spreadsheets/{a.id}", timeout=120)
        return emit(status, raw)
    if a.cmd == "submit-document":
        fields = {"return_sources": a.return_sources}
        if a.schema:
            fields["schema"] = a.schema
        body, headers = multipart(fields, "file", a.file, "application/octet-stream")
        status, raw = call("POST", "/v1/documents/extract", data=body, headers=headers)
        return emit(status, raw)
    if a.cmd == "get-document":
        status, raw = call("GET", f"/v1/documents/extract/{a.id}", timeout=120)
        return emit(status, raw)
    if a.cmd == "extract-image":
        body, headers = multipart({}, "file", a.file, "image/png")
        status, raw = call("POST", "/v1/images/extract", data=body, headers=headers, timeout=300)
        return emit(status, raw)
    return 2


if __name__ == "__main__":
    sys.exit(main())
