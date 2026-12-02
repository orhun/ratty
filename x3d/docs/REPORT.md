# ratty — evaluation and X3D integration

Date: 2026-12-01. Marks: **[V]** verified here, **[I]** inferred, **[?]** unknown.

## What it is
- `hagsmac/ratty` is a **fork of orhun/ratty** with no changes of its own: 0 commits ahead, 0 behind upstream `main` (v0.6.0). **[V]**
  The fork has no PRs, and issues are turned off on it. All activity is upstream.
- A GPU-rendered terminal emulator with inline 3D objects. Written in Rust 2024 on Bevy 0.19 + wgpu, MIT licence. **[V]**
  Pipeline: PTY → fux-vt (parser) → Ratatui buffer → bevy_terminal glyph quads → GPU texture. That texture is shown
  flat, in orthographic or perspective 3D, or on a Möbius strip.
- **Ratty Graphics Protocol (RGP)** (`protocols/graphics.md`): escape codes of the form `ESC _ ratty;g;<verb>;k=v… ESC \`.
  Verbs: `s` support query, `r` register an asset (by path or as a chunked base64 payload; obj/glb/stl),
  `p` place it at a cell anchor with a transform, `u` update, `d` delete, `c` camera slots 0–9. Payload mode works over SSH.
- `ratty-mcp`: an MCP server (observe, type_text, press, set_view, set_shape, …) that talks to the GUI over an authenticated local socket.
- `widget/`: `ratatui-rgp`, a crate for building TUIs with inline 3D (demos: Rubik's cube, Möbius chess, draw).

## Health
- About 18.5k lines of Rust, 136 `#[test]`s, CI with fmt, clippy, tests, and a headless renderer smoke test that keeps PNGs. **[V]** (read, not run)
- Active upstream: release v0.6.0, recent security fix (#163, RGP asset paths limited to trusted folders), press coverage.
- Upstream issues relevant to us: #98 "Teapot terminal" (good first issue), #156 improve the graphics protocol, #137 VR, #114 camera.
- Official macOS arm64 binary v0.6.0: checksum OK, launches, runs a command with `-e`. **[V]**
- Not built from source: only 13 GiB of disk free, and a Bevy build needs several GB. Tests not run. **[?]**
- Gaps: path registration only accepts files under an `assets/` folder (deliberate, for security). glTF must have buffers embedded,
  so use GLB. Placement takes a row and column only, with no "at the cursor" anchor (upstream #100), so clients have to guess rows.

## Proof of concept: `x3dcat` (in `work/ratty-eval/poc/`, not pushed)
"imgcat for X3D", about 90 lines in two files:
- `x3d2glb.py`: headless Blender 5.3 with **your x3d-blender-io add-on** imports the X3D and exports GLB,
  dropping cameras and lights.
- `x3dcat.py`: caches the GLB by content hash, sends it as a chunked RGP payload, places it spinning in reserved rows,
  and deletes it on exit. Plain Python, no extra libraries. `demo.sh` runs it on x3d_mcp's `table_scene.x3d`.

Evidence:
- X3D → GLB works for `table_scene.x3d` (30 KB) and `red_sphere.x3d` (13 KB). **[V]**
- Ratty's log: `registered RGP object 3 from payload:table_scene-….glb` (30728 bytes, no load warnings). **[V]**
- The table actually appears in the window: **[I]**. It wasn't seen, because macOS Screen Recording isn't active for
  the Claude app until it restarts. If it doesn't show, check the `row` anchor guess in `x3dcat.py` first.

## Update 2026-12-02: Teapot terminal demo (idea 3) and a macOS bug
- `teapot/`: an X3D teapot (250 vertices / 404 triangles) becomes Ratty's **terminal surface** through `set_shape`, the
  approach issue #98 asks for. Ratty confirms it: `custom triangle_mesh: 250 vertices, 404 triangles`, perspective. **[V]**
  How it looks on screen: **[I]** (no screen capture). Spec: `teapot/SPEC.md`. One command: `teapot/run_demo.sh`.
- Found a macOS-only ratty-mcp bug: `set_view`/`set_shape` fail with "mismatched control request ID". Root cause is that
  accepted sockets inherit non-blocking mode; the fix is one line. Details and draft issue text in `FIX-macos-nonblocking.md`
  (not posted). Workaround: `teapot/ratty_ctl.py`.
- Next agent: `HANDOFF.md`.

## Screenshots
1. `shots/01-ratty-website.jpg`: ratty-term.org, htop on a warped 3D surface (sent to you).
2. `shots/02-teapot-x3d-in-xite.jpg`: the generated teapot.x3d in X_ITE.
3. `shots/03-ratty-teapot-state.json`, `shots/04-run_demo-output.txt`: Ratty's own state with the teapot surface active.
4. Native Ratty window shots: **skipped**. Screen Recording still not granted after an app restart.

## Integration ideas (ranked by value ÷ effort)
1. **x3dcat** (built; on-screen render [I]). Any X3D in your repos (x3d_mcp examples, loom scenes,
   behaviour tests) shows up as a 3D object in the terminal. It reuses x3d-blender-io and needs **zero changes to ratty**.
   Small next step: a `--watch` flag that re-sends when the file changes, for a live "save in Blender, see it in the terminal" loop.
2. **Lint, then look, with x3d_mcp + ratty-mcp** [I]. An agent validates a scene with x3d_mcp, then runs `x3dcat`
   in Ratty (through ratty-mcp `type_text`) and reads the result back with `observe`. No new code beyond x3dcat, just a recipe in x3d.loom.
3. **Teapot for upstream #98** [I]. A good-first-issue built for us: X3D has a classic Teapot. Make it a GLB with x3d2glb
   and offer it upstream. Only with your yes, since it goes outside.
4. **RGP layout → X3D** [?]. Export Ratty's placed objects and camera slots as an X3D scene (`Inline` + `Transform` +
   `Viewpoint`), so a terminal layout opens in X_ITE or x3d.wgpu. Interesting, but the most work for the least clear value.

Deliberately not suggested: changing ratty to read X3D natively (a big parser inside someone else's engine), or
x3d.wgpu ↔ Bevy rendering bridges (over-engineered for this).

## Next steps
1. Restart the Claude app so Screen Recording takes effect, then run
   `cd work/ratty-eval/poc && ../bin-dl/ratty-aarch64-apple-darwin/ratty -e ./demo.sh` and screenshot it
   (also try 3D mode Ctrl+Alt+Enter, Möbius Ctrl+Alt+M, and `red_sphere.x3d --color ff4444`).
2. If you like x3dcat, decide where it lives: the x3d-blender-io `tools/` folder is the natural home.
3. Optional: idea 2 as a recipe in x3d.loom; idea 3 upstream (needs your yes).

## Not checked
Building from source, `cargo test`, ratty-mcp end to end, the widget examples, Linux/Windows,
and payloads larger than about 30 KB (chunking logic is in place but only tested at this size).
