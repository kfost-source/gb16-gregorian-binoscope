"""
Compare the Blender model with the FreeCAD model, part for part.

For every solid of the CAD model (cad/out/manifest_rev<rev>.json) the Blender scene must hold an object of the same
name, in the same place, of the same size, volume and mass.  The mirrors are built in Blender from the optical
prescription: they are compared with their CAD counterparts by size and place.  Everything else
in the Blender scene that is not in the CAD model is listed and must be a marking, a label or the light path.

  blender -b model/GB16_Binocular_Telescope.blend --python check_cad_match.py -- <project_dir>
"""
import sys
import os
import json

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
PROJ = argv[0]
MM = 0.001
D = bpy.data.objects
MP = json.load(open(os.path.join(PROJ, "design", "mass_properties.json")))
man = json.load(open(os.path.join(PROJ, "cad", "out", f"manifest_rev{MP.get('cad_revision', 'E')}.json")))
org, mount = D["OTA_Origin"], D.get("GB16_Mount")
lines, fails = [], []
bpy.context.view_layer.update()
D["AZ_Axis"].rotation_euler = (0, 0, 0) if D.get("AZ_Axis") else None
bpy.context.view_layer.update()


def out(s=""):
    print("[check] " + s)
    lines.append(s)


def bbox(o, frame):
    Mi = org.matrix_world.inverted() if frame == "telescope" else None
    vs = [(Mi @ (o.matrix_world @ v.co) if Mi else o.matrix_world @ v.co) / MM for v in o.data.vertices]
    return [min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs), max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)]


out(f"BLENDER MODEL AGAINST THE CAD MODEL (revision {man['rev']}), PART FOR PART")
out("=" * 86)
twins = {o["cad_twin"]: o for o in D if o.type == 'MESH' and "cad_twin" in o.keys()}
n_ok = n_parts = 0
worst_bb, worst_vol, worst_mass, worst_place = (0.0, ""), (0.0, ""), (0.0, ""), (0.0, "")
missing, bad = [], []
kinds = {}
for m in man["parts"]:
    name = m["name"]
    kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
    if m["kind"] in ("optic", "context"):
        if m["kind"] == "context":
            continue
        o = twins.get(name)
        if o is None:
            missing.append(name + " (optical surface)")
            continue
        db = max(abs(a - b) for a, b in zip(bbox(o, "telescope"), m["bbox"]))
        n_parts += 1
        if db > 1.0:
            bad.append(f"{name} against {o.name}: size or place differs by {db:.2f} mm")
        else:
            n_ok += 1
        continue
    n_parts += 1
    o = D.get(name)
    if o is None or o.type != 'MESH':
        missing.append(name)
        continue
    db_placed = max(abs(a - b) for a, b in zip(bbox(o, m["frame"]), m["bbox"]))          # as it stands in the scene, after the edge finish
    db = max(abs(a - b) for a, b in zip(list(o.get("mesh_bbox_mm", [9e9] * 6)), m["bbox"]))  # the imported shape itself
    dv = abs(o.get("mesh_volume_mm3", 0.0) - m["volume_mm3"]) / max(m["volume_mm3"], 1e-9)
    dm = abs(o.get("mass_kg", 0.0) * 1000.0 - m["mass_g"])
    if db_placed > worst_place[0]:
        worst_place = (db_placed, name)
    if db > worst_bb[0]:
        worst_bb = (db, name)
    if dv > worst_vol[0] and m["volume_mm3"] > 20.0:
        worst_vol = (dv, name)
    if dm > worst_mass[0]:
        worst_mass = (dm, name)
    # Shape: the box of the imported mesh within 0.05 mm of the CAD box.  Place: the part as it stands in the scene within 0.5 mm
    # (the edge finish applied for the render rounds the edges of fifteen kinds of part, by 5 mm on the cast fork arms and
    # by 0.4 to 4 mm on the others, which can pull a corner in by a few tenths).  Volume: the mesh may differ from the solid by its surface area times the
    # meshing tolerance (0.04 to 0.06 mm), or by 2 % for a small round part meshed as a many-sided prism.
    dv_ok = abs(o.get("mesh_volume_mm3", 0.0) - m["volume_mm3"]) <= max(0.02 * m["volume_mm3"], 0.06 * m.get("area_mm2", 0.0), 1.0)
    if db > 0.05 or db_placed > 0.5 or not dv_ok or dm > max(0.02, 0.001 * m["mass_g"]):
        bad.append(f"{name}: shape differs {db:.2f} mm, place {db_placed:.2f} mm, volume {dv * 100:.1f} %, mass {dm:.2f} g")
    else:
        n_ok += 1
out(f"CAD model: {len(man['parts'])} solids ({', '.join(f'{v} {k}' for k, v in sorted(kinds.items()))})")
out(f"  {'PASS' if not missing else 'FAIL'}  every CAD solid is in the Blender model: {n_parts - len(missing)} of {n_parts}"
    + ("" if not missing else f"; missing: {', '.join(missing[:12])}"))
out(f"  {'PASS' if not bad else 'FAIL'}  same place, size, volume and mass: {n_ok} of {n_parts}")
for b in bad[:25]:
    out("        " + b)
out(f"        largest difference: shape {worst_bb[0]:.3f} mm ({worst_bb[1]}); place after the edge finish {worst_place[0]:.3f} mm ({worst_place[1]}); "
    f"volume {worst_vol[0] * 100:.2f} % ({worst_vol[1]}); mass {worst_mass[0]:.3f} g")
# what the Blender model has that the CAD model has not
cad_names = {m["name"] for m in man["parts"]}
extra = {}
for o in D:
    if o.type not in ('MESH', 'FONT', 'CURVE') or o.name in cad_names or "cad_twin" in o.keys():
        continue
    p, inside = o, False
    while p is not None:
        if p == org or p == mount:
            inside = True
        p = p.parent
    if not inside or o.name.startswith("CUTAWAY"):
        continue
    key = ("light path" if o.name.startswith("LightPath") else
           "printed logos and labels" if o.name.startswith(("Logo_", "Label_")) else "engraved scale marks" if o.name.startswith("Az_ScaleTicks") else "OTHER")
    extra.setdefault(key, []).append(o.name)
ok_extra = "OTHER" not in extra
out(f"  {'PASS' if ok_extra else 'FAIL'}  in the Blender model only: " + "; ".join(f"{len(v)} {k}" for k, v in sorted(extra.items())))
if not ok_extra:
    out("        " + ", ".join(extra["OTHER"][:20]))
DRIVE_ASM = ("Alt_Drive", "Alt_Encoder")          # on the trunnions: they turn with the tube but count with the mount
m_cad = sum(m["mass_g"] for m in man["parts"] if m["frame"] == "telescope" and m["asm"] not in DRIVE_ASM) / 1000.0
out(f"  {'PASS' if abs(m_cad - MP['ota_mass_kg']) < 0.15 else 'FAIL'}  mass of the tube assembly: CAD {m_cad:.2f} kg, Blender {MP['ota_mass_kg']:.2f} kg "
    f"(the Blender mirrors follow the exact conic surfaces)")
m_cadm = sum(m["mass_g"] for m in man["parts"] if m["frame"] == "floor" or m["asm"] in DRIVE_ASM) / 1000.0
out(f"  {'PASS' if abs(m_cadm - MP.get('mount_mass_kg', 0.0)) < 0.05 else 'FAIL'}  mass of the mount: CAD {m_cadm:.2f} kg, Blender {MP.get('mount_mass_kg', 0.0):.2f} kg")
res = not missing and not bad and ok_extra
out("")
out("RESULT: " + ("THE TWO MODELS MATCH" if res else "THE TWO MODELS DIFFER"))
with open(os.path.join(PROJ, "design", "cad_match.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
