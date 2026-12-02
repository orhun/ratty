#!/usr/bin/env python3
"""Talk to a running `ratty --mcp` over its local control socket, one write per request.

Workaround for a macOS bug in ratty 0.6.0: ratty-mcp's set_view/set_shape fail with
"mismatched control request ID" (see ../FIX-macos-nonblocking.md). Sending each request
as a single write avoids it. Reads the same discovery file ratty-mcp uses.

    python3 ratty_ctl.py shape teapot.shape.json
    python3 ratty_ctl.py view perspective --yaw 20 --pitch -10
    python3 ratty_ctl.py state
    python3 ratty_ctl.py reset          # back to the automatic surface
"""
import argparse
import json
import os
import socket
from pathlib import Path

DISCOVERY = Path(os.environ.get("RATTY_MCP_ENDPOINT_FILE", Path.home() / ".cache/ratty/mcp.json"))


def call(command, parameters=None):
    d = json.loads(DISCOVERY.read_text())
    host, port = d["address"].rsplit(":", 1)
    req = {"protocol_version": 1, "request_id": 1, "token": d["token"], "command": command,
           "parameters": parameters or {}}
    with socket.create_connection((host, int(port)), timeout=5) as s:
        s.sendall((json.dumps(req) + "\n").encode())  # one write: see module docstring
        reply = json.loads(s.makefile().readline())
    if "error" in reply:
        raise SystemExit(f"ratty: {reply['error']}")
    return reply["result"]


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("shape").add_argument("json")
    v = sub.add_parser("view")
    v.add_argument("mode", choices=["flat", "ortho", "perspective", "mobius"])
    v.add_argument("--yaw", type=float)
    v.add_argument("--pitch", type=float)
    sub.add_parser("state")
    sub.add_parser("reset")
    a = ap.parse_args()

    if a.cmd == "shape":
        r = call("set_shape", json.loads(Path(a.json).read_text()))
        print(f"{r['kind']} {r['geometry']}: {r['vertex_count']} vertices, {r['triangle_count']} triangles")
    elif a.cmd == "view":
        call("set_view", {"mode": a.mode, "yaw_degrees": a.yaw, "pitch_degrees": a.pitch})
        print(f"view: {a.mode}")
    elif a.cmd == "reset":
        call("set_shape", {"kind": "automatic"})
        print("surface: automatic")
    else:
        r = call("get_state")
        sf = r["surface"]
        print(json.dumps({"camera": r["camera"], "surface": sf["kind"],
                          "vertices": len(sf["custom_vertices"]), "triangles": len(sf["custom_triangles"])}, indent=2))


if __name__ == "__main__":
    main()
