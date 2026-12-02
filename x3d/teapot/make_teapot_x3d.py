#!/usr/bin/env python3
"""Write teapot.x3d: a low-poly teapot sized for Ratty's custom-surface budget.

One IndexedFaceSet with a TextureCoordinate, so the UVs decide where the terminal
image lands: the body wraps the whole terminal (u = angle, v = height), and the
spout and handle reuse thin strips. Budget: <= 256 vertices, <= 512 triangles.

The body is a lathe of the classic Utah teapot silhouette (approximate, by eye),
plus swept tubes for spout and handle. Units: about 3 tall, Y up.
"""
import math
from pathlib import Path

SEG = 14  # body segments around
# (radius, height) from the knob down to the base centre.
PROFILE = [(0.0, 3.15), (0.22, 3.08), (0.12, 2.9), (0.45, 2.75), (1.3, 2.55), (1.4, 2.4),
           (1.75, 1.95), (2.0, 1.2), (1.95, 0.6), (1.75, 0.25), (1.5, 0.0), (0.0, 0.0)]

pts, uvs, faces = [], [], []


def grid(rows, cols, point_fn, uv_fn):
    """Add a (rows x cols+1) vertex grid and its quads; the extra column is the UV seam."""
    base = len(pts)
    for i in range(rows):
        for j in range(cols + 1):
            pts.append(point_fn(i, j))
            uvs.append(uv_fn(i, j))
    w = cols + 1
    for i in range(rows - 1):
        for j in range(cols):
            a, b = base + i * w + j, base + i * w + j + 1
            c, d = base + (i + 1) * w + j + 1, base + (i + 1) * w + j
            faces.append((a, d, c, b))


# Body: u = angle around, with the seam at the back so the terminal's middle (u=0.5) faces +Z;
# v = 0 at the knob, 1 at the base.
grid(len(PROFILE), SEG,
     lambda i, j: (PROFILE[i][0] * math.sin(2 * math.pi * j / SEG + math.pi), PROFILE[i][1],
                   PROFILE[i][0] * math.cos(2 * math.pi * j / SEG + math.pi)),
     lambda i, j: (j / SEG, i / (len(PROFILE) - 1)))


def tube(path, radii, u0, u1, rings=5, sides=6):
    """Sweep a circle along a polyline in the XY plane (the pot's side profile)."""
    def frame(i):
        x0, y0 = path[max(i - 1, 0)]
        x1, y1 = path[min(i + 1, len(path) - 1)]
        tx, ty = x1 - x0, y1 - y0
        n = math.hypot(tx, ty)
        return -ty / n, tx / n  # in-plane normal

    def point(i, j):
        nx, ny = frame(i)
        a = 2 * math.pi * j / sides
        r = radii[i]
        return (path[i][0] + nx * r * math.cos(a), path[i][1] + ny * r * math.cos(a), r * math.sin(a))

    grid(rings, sides, point, lambda i, j: (u0 + (u1 - u0) * j / sides, 0.35 + 0.4 * i / (rings - 1)))


# Spout on +X, handle on -X; both map to thin strips of the terminal image.
tube([(1.75, 0.95), (2.45, 1.3), (2.8, 1.85), (3.05, 2.25), (3.35, 2.4)],
     [0.48, 0.36, 0.28, 0.24, 0.26], 0.20, 0.30)
tube([(-1.55, 2.15), (-2.35, 2.2), (-2.75, 1.65), (-2.45, 0.95), (-1.85, 0.7)],
     [0.15] * 5, 0.70, 0.80)

tris = sum(len(f) - 2 for f in faces)
assert len(pts) <= 256 and tris <= 512, (len(pts), tris)

f3 = lambda v: " ".join(f"{c:.4f}" for c in v)
x3d = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE X3D PUBLIC "ISO//Web3D//DTD X3D 4.0//EN" "https://www.web3d.org/specifications/x3d-4.0.dtd">
<X3D profile='Interchange' version='4.0'>
  <head>
    <meta name='title' content='teapot.x3d'/>
    <meta name='description' content='Low-poly Utah-style teapot for the Ratty custom terminal surface ({len(pts)} vertices, {tris} triangles). The UVs map the terminal image onto the pot.'/>
    <meta name='generator' content='make_teapot_x3d.py'/>
  </head>
  <Scene>
    <Viewpoint description='Teapot' position='0 1.6 9'/>
    <Shape DEF='Teapot'>
      <Appearance>
        <Material diffuseColor='0.85 0.75 0.45' specularColor='0.4 0.4 0.4' shininess='0.3'/>
      </Appearance>
      <IndexedFaceSet solid='false' creaseAngle='1.2'
        coordIndex='{" ".join(" ".join(map(str, f)) + " -1" for f in faces)}'>
        <Coordinate point='{", ".join(f3(p) for p in pts)}'/>
        <TextureCoordinate point='{", ".join(f3(t) for t in uvs)}'/>
      </IndexedFaceSet>
    </Shape>
  </Scene>
</X3D>
"""
out = Path(__file__).with_name("teapot.x3d")
out.write_text(x3d)
print(f"wrote {out.name}: {len(pts)} vertices, {tris} triangles")
