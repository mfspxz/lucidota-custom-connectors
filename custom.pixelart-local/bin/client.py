#!/usr/bin/env python3
"""Stdio MCP client for the local pixelart-mcp server (custom.pixelart-local).

No credentials: the server is a local child process drawing PNG canvases
with Pillow. This client manages the child and its JSON-RPC exchange.

Usage:
  client.py list-tools
  client.py call-tool --name <tool> --arguments-file <path-to-json>
  client.py call-tool --name <tool> --arguments-json '<json object>'

Argument convention: every tool on this server wraps its arguments in a
single `params` object, so the JSON you pass is {"params": { ... }} —
e.g. --arguments-json '{"params": {"path": "/abs/canvas.png", "width": 64,
"height": 96, "background": "transparent"}}' for pixel_create_canvas.

Server command (override with PIXELART_MCP_CMD, space-separated):
  <connector>/.venv/bin/python -m pixelart_mcp   (cwd = server dir)
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONNECTOR_DIR = os.path.dirname(HERE)
SERVER_DIR = os.path.join(CONNECTOR_DIR, "server")
DEFAULT_CMD = [os.path.join(CONNECTOR_DIR, ".venv", "bin", "python"), "-m", "pixelart_mcp"]


class McpStdio:
    def __init__(self, cmd, cwd):
        self.proc = subprocess.Popen(
            cmd, cwd=cwd,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, bufsize=1,
        )
        self._id = 0

    def _send(self, obj):
        self.proc.stdin.write(json.dumps(obj) + "\n")
        self.proc.stdin.flush()

    def _read_msg(self):
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"server closed stdout. stderr tail: {err[-2000:]}")
        return json.loads(line)

    def request(self, method, params=None):
        self._id += 1
        rid = self._id
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
        while True:
            msg = self._read_msg()
            if msg.get("id") == rid:
                if "error" in msg:
                    raise RuntimeError(f"JSON-RPC error: {json.dumps(msg['error'])[:1000]}")
                return msg.get("result")

    def notify(self, method, params=None):
        self._send({"jsonrpc": "2.0", "method": method, "params": params or {}})

    def handshake(self):
        result = self.request("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "custom.pixelart-local-client", "version": "1.0.0"},
        })
        self.notify("notifications/initialized")
        return result

    def call_tool(self, name, arguments):
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=10)
        except Exception:
            self.proc.kill()


def summarize(result):
    """Strip image payloads for terminal display; keep text + structure."""
    if not isinstance(result, dict):
        return result
    out = dict(result)
    content = out.get("content")
    if isinstance(content, list):
        trimmed = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "image":
                trimmed.append({"type": "image", "mimeType": item.get("mimeType"),
                                "data": f"<{len(item.get('data', ''))} base64 chars>"})
            else:
                trimmed.append(item)
        out["content"] = trimmed
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list-tools")
    ct = sub.add_parser("call-tool")
    ct.add_argument("--name", required=True)
    ct.add_argument("--arguments-file")
    ct.add_argument("--arguments-json")
    args = ap.parse_args()

    cmd = os.environ.get("PIXELART_MCP_CMD", "").split() or DEFAULT_CMD
    client = McpStdio(cmd, SERVER_DIR)
    try:
        client.handshake()
        if args.cmd == "list-tools":
            tools = []
            cursor = None
            while True:
                params = {"cursor": cursor} if cursor else {}
                page = client.request("tools/list", params)
                tools.extend(page.get("tools", []))
                cursor = page.get("nextCursor")
                if not cursor:
                    break
            print(json.dumps({"tools": tools}, indent=2))
        else:
            if args.arguments_file:
                with open(args.arguments_file) as f:
                    arguments = json.load(f)
            elif args.arguments_json:
                arguments = json.loads(args.arguments_json)
            else:
                arguments = {}
            result = client.call_tool(args.name, arguments)
            print(json.dumps(summarize(result), indent=2))
            if isinstance(result, dict) and result.get("isError"):
                return 1
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
