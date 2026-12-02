"""Blender headless step: X3D -> GLB via the user's x3d-blender-io add-on.

Usage (called by x3dcat.py, or by hand):
    Blender -b --python x3d2glb.py -- in.x3d out.glb
"""
import sys

import bpy

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]

for ob in list(bpy.data.objects):  # drop the startup cube/camera/light; keep user prefs + add-ons
    bpy.data.objects.remove(ob)
try:
    bpy.ops.import_scene.x3d(filepath=src)
except AttributeError:
    sys.exit("x3d2glb: import_scene.x3d not available - enable x3d-blender-io")

# Viewpoints, lights and empties mean nothing to an inline terminal object.
for ob in list(bpy.data.objects):
    if ob.type in {"CAMERA", "LIGHT"}:
        bpy.data.objects.remove(ob)

bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_cameras=False, export_lights=False)
print(f"x3d2glb: wrote {dst}")
