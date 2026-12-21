"""List mesh objects with their bounding boxes in the OTA frame (mm). Usage: ... --python audit.py -- <substring|material:name>"""
import sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
key = argv[0] if argv else ""
org = bpy.data.objects["OTA_Origin"]
inv = org.matrix_world.inverted()
bpy.context.view_layer.update()
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    if ob.type != 'MESH':
        continue
    if key.startswith("material:"):
        if not any(m and m.name == key.split(":")[1] for m in ob.data.materials):
            continue
    elif key and key not in ob.name:
        continue
    in_ota = False
    p = ob
    while p:
        if p == org:
            in_ota = True
        p = p.parent
    M = (inv @ ob.matrix_world) if in_ota else ob.matrix_world
    pts = [M @ v.co for v in ob.data.vertices]
    if not pts:
        print(f"{ob.name:<34s} EMPTY")
        continue
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))) * 1000
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))) * 1000
    print(f"{ob.name:<34s} {'OTA' if in_ota else 'WLD'} x[{lo.x:8.1f},{hi.x:8.1f}] y[{lo.y:8.1f},{hi.y:8.1f}] z[{lo.z:8.1f},{hi.z:8.1f}] mats={[m.name for m in ob.data.materials if m]}")
