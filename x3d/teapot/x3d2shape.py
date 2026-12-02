#!/usr/bin/env python3
"""Convert one X3D IndexedFaceSet (with TextureCoordinate) into Ratty `set_shape` arguments.

    python3 x3d2shape.py teapot.x3d > teapot.shape.json

Ratty's custom surface convention (read from ratty src/systems.rs, Sphere branch):
X/Y normalized to the terminal (about -0.5..0.5, Y up), Z in depth units where
x = 0.5 matches z = 160, so z_ratty = z_model * scale * 320. UV (0..1, v down)
selects which part of the terminal image covers each triangle.
Limits: 3..256 vertices, 1..512 triangles (src/control.rs).
"""
import json
import re
import sys
import xml.etree.ElementTree as ET

FILL = 0.9  # fraction of the terminal the model's larger X/Y extent may use
Z_PER_X = 320.0


def floats(text):
    return [float(v) for v in re.split(r"[\s,]+", text.strip()) if v]


def main(path):
    ifs = next(ET.parse(path).iter("IndexedFaceSet"), None)
    if ifs is None:
        sys.exit("no IndexedFaceSet found")
    coord, tex = ifs.find("Coordinate"), ifs.find("TextureCoordinate")
    if coord is None or tex is None:
        sys.exit("need inline Coordinate and TextureCoordinate (no USE/DEF, no texCoordIndex)")
    p, t = floats(coord.get("point")), floats(tex.get("point"))
    pts = [p[i:i + 3] for i in range(0, len(p), 3)]
    uvs = [t[i:i + 2] for i in range(0, len(t), 2)]
    if len(pts) != len(uvs):
        sys.exit("expected one texture coordinate per point")

    # Faces split on -1, triangulated as fans; drop triangles that repeat an index.
    tris, face = [], []
    for i in (int(v) for v in floats(ifs.get("coordIndex", "")) + [-1]):
        if i >= 0:
            face.append(i)
            continue
        tris += [[face[0], face[k], face[k + 1]] for k in range(1, len(face) - 1)]
        face = []
    tris = [tr for tr in tris if len(set(tr)) == 3]

    # Centre on the bounding box; fit the larger of X/Y into FILL.
    lo = [min(v[k] for v in pts) for k in range(3)]
    hi = [max(v[k] for v in pts) for k in range(3)]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    s = FILL / max(hi[0] - lo[0], hi[1] - lo[1])
    verts = [[round((x - mid[0]) * s, 5), round((y - mid[1]) * s, 5), round((z - mid[2]) * s * Z_PER_X, 3),
              min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0)] for (x, y, z), (u, v) in zip(pts, uvs)]

    if not (3 <= len(verts) <= 256 and 1 <= len(tris) <= 512):
        sys.exit(f"over Ratty's budget: {len(verts)} vertices (max 256), {len(tris)} triangles (max 512)")
    json.dump({"kind": "custom", "amplitude": 1.0, "twist": 0.0,
               "custom_vertices": verts, "custom_triangles": tris}, sys.stdout)
    print(f"{len(verts)} vertices, {len(tris)} triangles", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1])
