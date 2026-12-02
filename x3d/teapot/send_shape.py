#!/usr/bin/env python3
"""Minimal MCP stdio client: send a shape (and a view) to a running Ratty via ratty-mcp.

    python3 send_shape.py teapot.shape.json [--view perspective --yaw 25 --pitch -12]

Needs Ratty started with `--mcp`. Prints Ratty's own reply and its terminal_state
afterwards, which is the evidence the surface changed (no screen capture needed).
"""
import argparse
import json
import os
import subprocess

RATTY_MCP = os.environ.get("RATTY_MCP", "ratty-mcp")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shape", nargs="?", help="JSON from x3d2shape.py (omit to only set the view)")
    ap.add_argument("--view", default="perspective", choices=["flat", "ortho", "perspective", "mobius"])
    ap.add_argument("--yaw", type=float, default=25.0)
    ap.add_argument("--pitch", type=float, default=-12.0)
    a = ap.parse_args()

    proc = subprocess.Popen([RATTY_MCP], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=None if os.environ.get("RATTY_DEBUG") else subprocess.DEVNULL, text=True)
    next_id = iter(range(1, 100))

    def rpc(method, params=None, notify=False):
        msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notify:
            msg["id"] = next(next_id)
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        if notify:
            return None
        while True:  # skip any server notifications
            reply = json.loads(proc.stdout.readline())
            if reply.get("id") == msg["id"]:
                return reply

    def tool(name, args):
        reply = rpc("tools/call", {"name": name, "arguments": args})
        if "error" in reply:
            return f"ERROR {reply['error']}"
        res = reply["result"]
        text = "\n".join(c.get("text", "") for c in res.get("content", []))
        return ("ERROR " if res.get("isError") else "") + text

    rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                       "clientInfo": {"name": "x3d-teapot", "version": "0.1"}})
    rpc("notifications/initialized", notify=True)

    print("set_view:", tool("set_view", {"mode": a.view, "yaw_degrees": a.yaw, "pitch_degrees": a.pitch}))
    if a.shape:
        with open(a.shape) as fh:
            print("set_shape:", tool("set_shape", json.load(fh)))
    print("terminal_state:", tool("terminal_state", {}))
    proc.stdin.close()
    proc.wait(timeout=5)


if __name__ == "__main__":
    main()
