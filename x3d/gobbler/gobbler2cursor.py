"""Blender headless: PolyXandria gobbler (X3D) -> a single cursor mesh for Ratty.

    Blender -b --python gobbler2cursor.py -- gobbler.x3d out_dir

Keeps only meshes that have faces (head, wattle, eye lids); drops the data-network
lines, point clouds, sparks and lights. Joins them and writes gobbler.obj (for
Ratty's [cursor.model]) and gobbler.glb (for previewing in X_ITE).
"""
import sys
from pathlib import Path

import bpy

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)

for ob in list(bpy.data.objects):  # empty the startup scene, keep user add-ons
    bpy.data.objects.remove(ob)
bpy.ops.import_scene.x3d(filepath=src)

keep = [ob for ob in bpy.data.objects if ob.type == "MESH" and len(ob.data.polygons) >= 8]  # drops one-quad glow cards
for ob in list(bpy.data.objects):
    if ob not in keep:
        bpy.data.objects.remove(ob)
print("gobbler2cursor: kept", [(ob.name, len(ob.data.polygons)) for ob in keep])

bpy.ops.object.select_all(action="DESELECT")
for ob in keep:
    ob.select_set(True)
bpy.context.view_layer.objects.active = keep[0]
if len(keep) > 1:
    bpy.ops.object.join()
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

bpy.ops.wm.obj_export(filepath=str(out / "gobbler.obj"), export_selected_objects=True,
                      export_materials=False, forward_axis="Y", up_axis="Z")  # importer keeps X3D axes; export them unchanged
bpy.ops.export_scene.gltf(filepath=str(out / "gobbler.glb"), export_format="GLB", use_selection=True, export_yup=False)
print("gobbler2cursor: wrote", out / "gobbler.obj", out / "gobbler.glb")
