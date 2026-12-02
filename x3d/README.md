# Ratty × X3D

Small bridges between [X3D](https://www.web3d.org/x3d/) and Ratty. **No changes to Ratty itself:** everything
uses the Ratty Graphics Protocol (escape codes) or Ratty's local control socket (`ratty --mcp`).

| Folder | What it does | Run |
|---|---|---|
| `teapot/` | **Teapot terminal** (orhun/ratty#98): an X3D teapot becomes the terminal *surface*, like the Möbius strip | `./run_demo.sh` |
| `chaos/` | **razzle**: about 60 s of seeded chaos (7 surfaces, camera sweeps, colour drift, flying gobblers and teapots, glyph rain), then everything is restored | `./run_razzle.sh [seed]` |
| `gobbler/` | The PolyXandria **gobbler** head as Ratty's cursor instead of the rat | used by `run_razzle.sh` |
| `poc/` | **x3dcat**: `imgcat` for X3D, so any `.x3d` shows inline as a spinning object | `ratty -e ./demo.sh [file.x3d]` |
| `docs/` | evaluation report, handoff notes, a macOS ratty-mcp bug write-up, screenshots and state logs | |

## Needs
- `ratty` 0.6+ on `PATH` (or `RATTY=/path/to/ratty`). Python 3, standard library only.
- Only to *convert* X3D to GLB/OBJ (x3dcat, gobbler): Blender 4.2+ with the
  [x3d-blender-io](https://github.com/hagopjay/x3d-blender-io) add-on enabled (`BLENDER=/path/to/blender`).
  The converted files are checked in, so the demos run without Blender.

## How the pieces fit
```
teapot:  make_teapot_x3d.py → teapot.x3d → x3d2shape.py → set_shape(custom mesh) → ratty_ctl.py → Ratty surface
gobbler: gobbler.x3d (x3d.poc) → Blender + x3d-blender-io → gobbler.obj → [cursor.model] path
x3dcat:  any.x3d → Blender + x3d-blender-io → .glb → RGP chunked payload (works over SSH)
razzle:  ratty_ctl (surface, camera, background, cursor) + RGP (inline objects) + plain text, seeded RNG
```

## Notes
- `ratty_ctl.py` talks to the control socket directly, one write per request. On macOS, ratty-mcp 0.6.0 fails on
  `set_view`/`set_shape` ("mismatched control request ID"); see `docs/FIX-macos-nonblocking.md`. On Linux ratty-mcp
  should work as is (`send_shape.py` uses it).
- razzle keeps colour changes under about 2 Hz (no hard strobing), and restores the saved camera, surface, background
  and cursor even on Ctrl-C. It prints its seed at the end; `./run_razzle.sh <seed>` replays that run.
- Ratty's custom surface limits: 256 vertices, 512 triangles. The teapot uses 250 / 404.
- Gobbler model: from [hagsmac/x3d.poc](https://github.com/hagsmac/x3d.poc) `assets/gifts/hero/gobbler.x3d`
  (PolyXandria gobbler by HagopJay); only the face meshes (head, wattle, eye lid) are kept.
- `docs/` was written in a local evaluation workspace, so paths there (`work/ratty-eval/…`) refer to that layout.
