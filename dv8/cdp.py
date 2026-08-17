"""Minimal Chrome DevTools Protocol helper.

Start Chrome yourself:

    chrome --remote-debugging-port=9222 --user-data-dir=%TEMP%\\dv8-chrome

This module only talks to localhost. It never opens a third-party URL.
"""

from __future__ import annotations

import json
import time
import urllib.request
from typing import Any

import websocket


DEFAULT_CDP = "http://127.0.0.1:9222"


def list_targets(cdp_http: str = DEFAULT_CDP) -> list[dict[str, Any]]:
    raw = urllib.request.urlopen(f"{cdp_http.rstrip('/')}/json", timeout=5).read()
    return json.loads(raw)


def connect(cdp_http: str = DEFAULT_CDP) -> websocket.WebSocket:
    pages = [t for t in list_targets(cdp_http) if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
    if not pages:
        raise RuntimeError(
            f"No Chrome page target at {cdp_http}. "
            "Launch Chrome with --remote-debugging-port=9222."
        )
    ws = websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=20, suppress_origin=True)
    return ws


def call(ws: websocket.WebSocket, method: str, params: dict[str, Any] | None = None, *, msg_id: int = 1) -> dict[str, Any]:
    ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
    deadline = time.time() + 20
    while time.time() < deadline:
        msg = json.loads(ws.recv())
        if msg.get("id") == msg_id:
            return msg
    raise TimeoutError(f"CDP timeout waiting for {method}")


def evaluate(ws: websocket.WebSocket, expression: str, *, msg_id: int = 100) -> Any:
    resp = call(
        ws,
        "Runtime.evaluate",
        {"expression": expression, "returnByValue": True, "awaitPromise": True},
        msg_id=msg_id,
    )
    result = resp.get("result", {}).get("result", {})
    if result.get("subtype") == "error":
        raise RuntimeError(result.get("description") or result)
    return result.get("value")
