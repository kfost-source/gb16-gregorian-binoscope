"""
Build the complete GB-16 scene and save it.

  blender -b --factory-startup --python gb16_build.py -- <project_dir> [--no-mount] [--preview name]
"""
import sys
import os
import json
import math
import time
import importlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy
from mathutils import Vector, Matrix

import gb16_lib as L
import gb16_ota
import gb16_mount
import gb16_scene

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PROJ = argv[0] if argv else os.path.dirname(HERE)
NO_MOUNT = "--no-mount" in argv
t0 = time.time()

P = json.load(open(os.path.join(PROJ, "design", "optical_design.json")))

sc = L.reset_scene()
L.make_materials()
top = L.collection("GB-16 Binocular Telescope")

# ------------------------------------------------------------------ the CAD model: every mechanical part
cad = gb16_ota.import_cad(os.path.join(PROJ, "cad", "out"))
man = cad[1]

# ------------------------------------------------------------------ OTA
ota = gb16_ota.OTA(P, top)
ota.build(cad)
ota.light_path()
y_cg, z_cg = man["trunnion_y"], man["trunnion_z"]     # the CAD model puts the trunnions on its own centre of gravity
on_tube = [o for o in bpy.data.objects if o.parent == ota.ORG and o.get("asm") in gb16_ota.DRIVE_ASM]      # hub, worm wheel, clutch, encoder ring
mesh_objs = [o for o in bpy.data.objects if o.parent == ota.ORG and o not in on_tube]
m1, c1, rows = L.mass_report(mesh_objs)
print(f"[mass] OTA complete: {m1:.2f} kg, CG = ({c1.x * 1000:.2f}, {c1.y * 1000:.2f}, {c1.z * 1000:.1f}) mm ; trunnion axis at y = {y_cg}, z = {z_cg}"
      f" ; residual imbalance {m1 * 9.81 * math.hypot(c1.y * 1000 - y_cg, c1.z * 1000 - z_cg) / 1000:.3f} N.m")
if ota.handle_z[0] - 22 < ota.ZH0 + 9 or ota.handle_z[1] + 22 > ota.ZH1 - 9:
    print("[warn] a lifting handle overhangs the housing")
h_mid = (ota.handle_z[0] + ota.handle_z[1]) / 2
print(f"[geom] handle feet at z = {ota.handle_z} (centre {h_mid:.1f}), housing shell z = [{ota.ZH0}, {ota.ZH1}] (centre {(ota.ZH0 + ota.ZH1) / 2:.1f})")
print(f"[geom] centre of gravity is {z_cg - h_mid:+.1f} mm from the handle centre; grip spans z = [{h_mid - 125:.0f}, {h_mid + 125:.0f}]")
print(f"[geom] front logo at y = {ota.logo_front_y:.0f} ; fans {ota.FAN:.0f} mm at (x = +-{ota.XA:.0f}, y = +-{ota.FAN_Y:.0f}) ; "
      f"vent slots {bpy.data.objects['Housing_Shell']['vent_slots']}")

# mass budget by sub-assembly (the sub-assemblies of the CAD model; the mirrors are built here)
ASM = {"Housing": "Rear housing", "M1_Cell": "Primary flotation cells", "Tube": "Carbon tubes with flanges and rings", "Trunnions": "Trunnions",
       "M2_Assembly": "Secondary assemblies and spiders", "Bridge": "Fold-optics bridge and back plate", "Front_Bridge": "Front bridge",
       "Handles": "Lifting handles", "Carriage": "Eyepiece carriages", "Baffle": "Baffles", "M3_Stage": "Tertiary stages", "Fans": "Fans",
       "IPD_Slide": "Eye-spacing slide"}
OPT = {"M1": "Primary mirrors", "M2": "Secondary mirrors", "M3": "Flat mirrors", "M4": "Flat mirrors", "M5": "Flat mirrors", "M6": "Flat mirrors",
       "Eyepiece": "Eyepieces"}
groups = {}
for name, m, cen in rows:
    ob = bpy.data.objects[name]
    key = ASM.get(ob.get("asm", ""), None) or OPT.get(name.split("_")[0], "Miscellaneous")
    groups[key] = groups.get(key, 0.0) + m
budget = sorted(groups.items(), key=lambda kv: -kv[1])
for k, v in budget:
    print(f"[mass]   {k:<28s} {v:7.2f} kg")

C4_, C5_, C6_, CF_, Q_ = ota.diag_pts(1)
eye_pt = CF_ + ota.D6 * 75.0             # eye point: eyepiece shoulder + body + eye relief
design_out = dict(ota_mass_kg=m1, ota_cg_mm=[c1.x * 1000, c1.y * 1000, c1.z * 1000], trunnion_z_mm=z_cg, trunnion_y_mm=y_cg,
                  mass_budget=budget, handle_z_mm=ota.handle_z, handle_centre_z_mm=h_mid, handle_rated_kg=80.0,
                  cg_from_handle_centre_mm=z_cg - h_mid, fan_mm=ota.FAN, fan_xy_mm=[ota.XA, ota.FAN_Y],
                  vent_slots=int(bpy.data.objects['Housing_Shell']['vent_slots']), logo_front_y_mm=ota.logo_front_y,
                  focal_point_mm=list(CF_), eye_point_mm=list(eye_pt), eyepiece_axis=list(ota.D6))

# ------------------------------------------------------------------ mount + pose
ALT_DEG = man["alt_deg"]
H_AXIS = man["h_axis"]
if not NO_MOUNT:
    mount = gb16_mount.Mount(P, top, ota, man)
    mount.build(cad)
    design_out.update(mount.report(m1, on_tube))
else:
    mount = None
    for m_ in man["parts"]:
        if m_["frame"] == "floor":
            bpy.data.objects.remove(cad[0][m_["name"]], do_unlink=True)
design_out["cad_revision"] = gb16_ota.CAD_REV
design_out["cad_reference"] = getattr(ota, "cad_ref", {})
ota.ORG.location = Vector((0, -y_cg, -z_cg)) * L.MM
bpy.context.view_layer.update()
if mount:
    ota.ALT.parent = mount.AZ
    ota.ALT.matrix_parent_inverse = Matrix.Identity(4)
    ota.ALT.location = mount.AZ.matrix_world.inverted() @ Vector((0, 0, H_AXIS * L.MM))
else:
    ota.ALT.location = Vector((0, 0, H_AXIS * L.MM))
ota.ALT.rotation_euler = (math.radians(90.0 - ALT_DEG), 0, 0)
ota.ALT["altitude_deg"] = ALT_DEG
bpy.context.view_layer.update()

# ------------------------------------------------------------------ studio, cameras, cutaway
gb16_scene.setup(P, top, ota, mount, design_out)

os.makedirs(os.path.join(PROJ, "model"), exist_ok=True)
with open(os.path.join(PROJ, "design", "mass_properties.json"), "w") as f:
    json.dump(design_out, f, indent=1)
blend = os.path.join(PROJ, "model", "GB16_Binocular_Telescope.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
print(f"[done] saved {blend}  objects={len(bpy.data.objects)}  time={time.time() - t0:.1f}s")
