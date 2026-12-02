# Handoff: ratty × X3D (for the next agent)

Last updated 2026-12-02. Everything here is local, under `~/Projects/x3d/work/ratty-eval/`. Nothing is committed, pushed
or posted. Standing rules: read-mostly, nothing upstream without the user's yes, never delete.

## State in one paragraph
`hagsmac/ratty` is an unchanged fork of orhun/ratty v0.6.0 (Rust/Bevy GPU terminal with inline 3D). Two X3D bridges
work locally with **no changes to ratty**: `poc/x3dcat.py` (an X3D model as an inline object) and `teapot/` (an X3D
teapot as the *terminal surface itself*, upstream issue #98). Along the way we found a **macOS-only ratty-mcp bug**
(root cause plus a one-line fix in `FIX-macos-nonblocking.md`) and use a single-write socket client to get around it.
Screen Recording isn't working for the Claude app yet (the user suspects it needs a full reboot), so there are no native
Ratty screenshots: verification is Ratty's own `get_state`.

## Layout
| Path | What |
|---|---|
| `ratty/` | read-only clone (do not edit) |
| `bin-dl/ratty-aarch64-apple-darwin/` | official v0.6.0 `ratty` + `ratty-mcp` (sha256 checked) |
| `poc/` | `x3dcat.py`, `x3d2glb.py` (Blender + x3d-blender-io), `demo.sh`, `assets/*.glb` |
| `teapot/` | `make_teapot_x3d.py` → `teapot.x3d` → `x3d2shape.py` → `teapot.shape.json` → `ratty_ctl.py`; `run_demo.sh`; `SPEC.md`; `view.html` (X_ITE) |
| `teapot/send_shape.py` | the same thing through ratty-mcp (stdio MCP); **fails on macOS** because of the bug; kept as a repro (`RATTY_DEBUG=1`) |
| `FIX-macos-nonblocking.md` | bug evidence, root cause, proposed patch, draft issue text (not posted) |
| `REPORT.md` | the evaluation report |
| `shots/` | 01 website, 02 teapot in X_ITE, 03/04 Ratty state readouts |

## How to run
```bash
cd ~/Projects/x3d/work/ratty-eval/teapot && ./run_demo.sh      # opens Ratty, applies the teapot, prints state
python3 ratty_ctl.py view mobius | perspective --yaw 30          # change the camera
python3 ratty_ctl.py reset                                       # back to the normal surface
cd ../poc && ../bin-dl/ratty-aarch64-apple-darwin/ratty -e ./demo.sh   # x3dcat inline table
```
To look at the X3D teapot: `python3 -m http.server 8765 --bind 127.0.0.1` in `teapot/`, then open `/view.html`
(X_ITE from jsDelivr). The session may have left one of these servers running on 8765.

## Verified vs not
- Verified: X3D → GLB conversion; Ratty registers the x3dcat GLB; Ratty accepts the teapot surface (250 vertices / 404 triangles,
  custom triangle_mesh, perspective); the bug's root cause (one write OK, split writes fail).
- Not verified: how either one *looks* in Ratty (no screen capture). The proposed Rust fix (not built: about 18 GB free, Bevy build is heavy).
  The x3dcat placement row guess. Linux/Windows.

## Next steps (in order)
1. **See it.** After the reboot, grant Screen Recording, run `teapot/run_demo.sh`, screenshot. Tune `Z_PER_X`,
   camera yaw/pitch, and the window size (a wide window squashes the pot) until the front text is readable.
   Ask the user to eyeball it if capture still fails.
2. **Ask the user** about going upstream. Each item needs its own yes:
   a. the macOS bug issue (text ready in `FIX-macos-nonblocking.md`), optionally a one-line PR;
   b. a comment on orhun/ratty#98 showing the X3D teapot surface (a screenshot or video makes it land).
3. Optional, small: move `x3dcat` + `teapot/` into a home repo (x3d-blender-io `tools/` or x3d.demo) on a branch, no push.
4. Later, needs a yes and is its own task: a built-in `Teapot` surface kind PR to ratty, generated from this X3D.

## Gotchas
- macOS Screen Recording: the permission dialog reported "not granted" even after the user toggled it. They think it needs a full reboot.
- `ratty-mcp` on macOS: anything bigger than a tiny request fails with "mismatched control request ID". Use `ratty_ctl.py`.
- Ratty's discovery file is `~/.cache/ratty/mcp.json` (token inside: never print it). Override with `RATTY_MCP_ENDPOINT_FILE`.
- Ratty path-registration only reads files under an `assets/` folder; x3dcat sends payloads instead.
- Blender headless (5.3) uses the user's enabled `bl_ext.user_default.x3d_blender_io`; don't use factory settings or it disappears.
- Disk is tight (about 18 GB free): don't `cargo build` ratty without asking.
