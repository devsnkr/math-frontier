"""Minimal MCP stdio server, standard library only.

The MCP wire protocol is JSON-RPC 2.0 over stdio with a small handshake, so implementing
it directly avoids adding a pip dependency to a skill whose whole point is to run
anywhere. Handles: initialize, notifications/*, tools/list, tools/call.

Define tools with @server.tool(name, description, schema) and return a string or any
JSON-serializable value.
"""

from __future__ import annotations

import json
import sys
import traceback
from typing import Any, Callable

DEFAULT_PROTOCOL = "2024-11-05"


class Server:
    def __init__(self, name: str, version: str = "0.1.0"):
        self.name = name
        self.version = version
        self._tools: dict[str, dict] = {}

    def tool(self, name: str, description: str, schema: dict) -> Callable:
        def deco(fn: Callable) -> Callable:
            self._tools[name] = {"fn": fn, "description": description, "schema": schema}
            return fn
        return deco

    # -- wire helpers -------------------------------------------------------

    @staticmethod
    def _send(payload: dict) -> None:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
        sys.stdout.flush()

    def _result(self, rid: Any, result: Any) -> None:
        self._send({"jsonrpc": "2.0", "id": rid, "result": result})

    def _error(self, rid: Any, code: int, message: str) -> None:
        self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}})

    # -- dispatch -----------------------------------------------------------

    def _handle(self, msg: dict) -> None:
        method = msg.get("method")
        rid = msg.get("id")
        params = msg.get("params") or {}

        if method == "initialize":
            requested = params.get("protocolVersion") or DEFAULT_PROTOCOL
            self._result(rid, {
                "protocolVersion": requested,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": self.name, "version": self.version},
            })
            return

        if method is not None and method.startswith("notifications/"):
            return  # notifications carry no id and expect no reply

        if method == "ping":
            self._result(rid, {})
            return

        if method == "tools/list":
            self._result(rid, {
                "tools": [
                    {"name": n, "description": t["description"], "inputSchema": t["schema"]}
                    for n, t in self._tools.items()
                ]
            })
            return

        if method == "tools/call":
            name = params.get("name")
            args = params.get("arguments") or {}
            tool = self._tools.get(name)
            if tool is None:
                self._error(rid, -32602, f"unknown tool: {name}")
                return
            try:
                out = tool["fn"](**args)
                if not isinstance(out, str):
                    out = json.dumps(out, ensure_ascii=False, indent=2)
                self._result(rid, {"content": [{"type": "text", "text": out}]})
            except Exception:
                # Surface the traceback as tool output rather than a protocol error:
                # the calling agent can read it and adapt, which a JSON-RPC error hides.
                self._result(rid, {
                    "content": [{"type": "text", "text": "TOOL ERROR\n" + traceback.format_exc()}],
                    "isError": True,
                })
            return

        if rid is not None:
            self._error(rid, -32601, f"method not found: {method}")

    def run(self) -> None:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            try:
                self._handle(msg)
            except Exception:
                print(traceback.format_exc(), file=sys.stderr)
