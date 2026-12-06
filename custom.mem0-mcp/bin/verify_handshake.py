#!/usr/bin/env python3
"""One-shot verification probe for the Mem0 hosted MCP server.

This script exists only to finish connector verification when the API key
is held in the environment. It reads MEM0_API_KEY from the environment,
runs an MCP initialize plus a full tools/list against
https://mcp.mem0.ai/mcp/, prints what the server answered, and stores
nothing. The connector's normal client is bin/client.py, which takes the
credential from the registered vault connection instead.

Usage:
    MEM0_API_KEY=<key> python3 bin/verify_handshake.py
"""

import json
import os
import sys
import urllib.error
import urllib.request

ENDPOINT = "https://mcp.mem0.ai/mcp/"
PROTOCOL = "2025-06-18"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("endpoint redirected; verify the endpoint before continuing")


class Probe:
    def __init__(self, key):
        self.key = key
        self.session = None
        self.sequence = 0
        self.opener = urllib.request.build_opener(NoRedirect())

    def send(self, method, params, notification=False):
        self.sequence += 1
        body = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            body["id"] = self.sequence
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.key}",
            "MCP-Protocol-Version": PROTOCOL,
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode(), headers=headers, method="POST")
        with self.opener.open(request, timeout=45) as response:
            if session := response.headers.get("Mcp-Session-Id"):
                self.session = session
            if notification:
                return None
            return self.read_result(response, self.sequence)

    @staticmethod
    def decode(payload, request_id):
        message = json.loads(payload)
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            raise RuntimeError("server returned an invalid JSON-RPC message")
        if message.get("id") != request_id:
            return None
        if "error" in message:
            raise RuntimeError(f"server returned a JSON-RPC error: {json.dumps(message['error'])[:300]}")
        return message.get("result")

    @classmethod
    def read_result(cls, response, request_id):
        if response.headers.get_content_type() == "application/json":
            result = cls.decode(response.read(), request_id)
            if result is None:
                raise RuntimeError("server returned the wrong request ID")
            return result
        data = []
        while True:
            line = response.readline()
            if not line:
                raise RuntimeError("event stream ended before the matching result")
            line = line.rstrip(b"\r\n")
            if line.startswith(b"data:"):
                data.append(line[5:].lstrip(b" "))
            elif not line and data:
                result = cls.decode(b"\n".join(data), request_id)
                data.clear()
                if result is not None:
                    return result


def main():
    key = os.environ.get("MEM0_API_KEY")
    if not key:
        print("error: MEM0_API_KEY is not set in the environment; nothing was sent", file=sys.stderr)
        return 2
    probe = Probe(key)
    try:
        result = probe.send("initialize", {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "muse-mem0-verify", "version": "1"},
        })
        print(f"initialize ok: protocolVersion={result.get('protocolVersion')}")
        server = result.get("serverInfo") or {}
        print(f"serverInfo: {server.get('name', '?')} {server.get('version', '')}".rstrip())
        probe.send("notifications/initialized", {}, notification=True)
        tools, cursor = [], None
        while True:
            page = probe.send("tools/list", {"cursor": cursor} if cursor else {})
            tools.extend(page.get("tools", []))
            cursor = page.get("nextCursor")
            if not cursor:
                break
        print(f"tools/list ok: {len(tools)} tools")
        for tool in tools:
            print(f"  - {tool.get('name')}")
        return 0
    except urllib.error.HTTPError as error:
        print(f"error: HTTP {error.code} from the MCP endpoint", file=sys.stderr)
        return 1
    except (urllib.error.URLError, TimeoutError, OSError, RuntimeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
