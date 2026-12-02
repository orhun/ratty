# Spec: Teapot terminal from X3D (ratty upstream issue #98)

## Goal
Wrap Ratty's live terminal onto a teapot, the way it already wraps onto a Möbius strip, with an **X3D file as the
source of truth** for the shape. No changes to ratty. Small, readable tooling the X3D repos can own.

Issue #98 ("Teapot terminal", good first issue) asks to "step up our game" from the Möbius strip; nobody has
commented with an approach yet (checked 2026-12-02).

## Pipeline
```
make_teapot_x3d.py → teapot.x3d (IndexedFaceSet + TextureCoordinate)
                       │  also viewable in X_ITE / x3d.wgpu / Blender (x3d-blender-io)
x3d2shape.py       → teapot.shape.json (Ratty set_shape args: kind=custom, custom_vertices, custom_triangles)
ratty_ctl.py       → Ratty control socket (same discovery file and token as ratty-mcp) → live surface
```

## Ratty's custom surface contract (read from ratty 0.6.0 source)
- `set_shape { kind: "custom", custom_vertices: [[x,y,z,u,v]…], custom_triangles: [[a,b,c]…], amplitude, twist }`
- Limits: 3–256 vertices, 1–512 triangles, finite positions in ±10000, UV in 0..1, triangle indices distinct (`src/control.rs`).
- Units: X/Y normalized to the terminal (about ±0.5, Y up). Z in depth units, multiplied by `amplitude`. The built-in sphere
  uses z = x × 320, so `x3d2shape.py` uses `Z_PER_X = 320` (`src/systems.rs`, `TerminalSurfaceKind::Sphere`).
- UV (v down, 0 = top row) picks which part of the terminal image each triangle shows. Ratty also uses UV to map
  cell positions back onto the surface (barycentric lookup), so overlapping UV regions are allowed; the first hit wins.
- Normals are all flat +Z (no lighting on the surface), so the shape reads through the text, not shading.

## The teapot (teapot.x3d)
- Body: a lathe of an approximate Utah-teapot silhouette, 12 profile points × 14 segments (+ seam column). UV wraps the
  whole terminal around the pot: u = angle (seam at the back, terminal middle facing +Z), v = knob → base.
- Spout and handle: swept tubes, 5 rings × 6 sides each, mapped to thin strips u 0.20–0.30 and 0.70–0.80.
- Totals: 250 vertices, 404 triangles (budget 256/512). X3D 4.0, Interchange profile, well-formed (xmllint).

## x3d2shape.py scope (deliberately small)
Handles: the first IndexedFaceSet, inline `Coordinate` + `TextureCoordinate`, one UV per point (no `texCoordIndex`),
polygon faces split on -1 and fanned into triangles. Centres on the bounding box, fits the larger X/Y extent to 90%.
Not handled (on purpose): Transforms, multiple shapes, DEF/USE, primitives (Box/Sphere/Teapot-like nodes), texCoordIndex,
X3D JSON/VRML encodings. Uses stdlib `xml.etree`; switch to `defusedxml` if it will read untrusted files.

## Acceptance checks
- [x] `teapot.x3d` renders in X_ITE (`shots/02-teapot-x3d-in-xite.jpg`).
- [x] Ratty accepts the shape: `custom triangle_mesh: 250 vertices, 404 triangles`, and `get_state` reports
      `surface: custom` with 250/404 and perspective camera (`shots/04-run_demo-output.txt`).
- [ ] Seen on screen: text readable on the pot front, spout and handle visible. Needs a person or a screenshot;
      Screen Recording wasn't available to this session.
- [ ] Tuning by eye: Z_PER_X, window aspect (X is normalized to width, so a wide window squashes the pot), camera yaw/pitch/fov.

## Out of scope / later
- Upstream PR adding a built-in `Teapot` surface kind to ratty (Rust, `TerminalSurfaceKind`) generated from this X3D.
  That's the "real" answer to #98, but it changes someone else's code: needs the user's yes, and is a separate task.
- Bezier-accurate Utah teapot (the 32 Newell patches), which would need a higher vertex budget than 256 anyway.
