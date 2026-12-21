"""
Mechanical checks on the as-built GB-16 model (distances measured on the real meshes).

  1  positions asked for: fans on the mirror centre lines, handles and label centred on the housing shell,
     vent slots symmetric, front logo inside the upper web, fork-arm feet centred on the cross-beam
  2  static clearances of the new parts against their neighbours
  3  eye-spacing (IPD) travel: nothing collides at 56 mm or at 76 mm
  4  altitude sweep 0..90 deg: handles against the fork, eyepiece end against the mount
  5  head room: a large adult head at the main eyepieces

  blender -b model/GB16_Binocular_Telescope.blend --python check_mechanics.py -- <project_dir>
"""
import sys
import os
import json
import math

import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
PROJ = argv[0]
P = json.load(open(os.path.join(PROJ, "design", "optical_design.json")))
MP = json.load(open(os.path.join(PROJ, "design", "mass_properties.json")))
MM = 0.001
sc = bpy.context.scene
D = bpy.data.objects
org = D["OTA_Origin"]
alt = D["GB16_OTA"]
lines = []
fails = []


def out(s=""):
    print("[check] " + s)
    lines.append(s)


def verdict(ok, text):
    out(("  PASS  " if ok else "  FAIL  ") + text)
    if not ok:
        fails.append(text)


def update():
    bpy.context.view_layer.update()


def objs(*prefixes, exclude=()):
    r = []
    for o in D:
        if o.type != 'MESH' or o.name.startswith("CUTAWAY") or o.name.startswith("Studio") or o.name.startswith("LightPath"):
            continue
        if any(o.name.startswith(p) for p in prefixes) and not any(o.name.startswith(e) for e in exclude):
            r.append(o)
    return r


def world_tris(o, M=None):
    M = o.matrix_world if M is None else M
    vs = [M @ v.co for v in o.data.vertices]
    ps = [tuple(p.vertices) for p in o.data.polygons]
    return vs, ps


def tree(o, M=None):
    vs, ps = world_tris(o, M)
    return BVHTree.FromPolygons(vs, ps, all_triangles=False, epsilon=0.0), vs


_static = {}


def packed(o, static=False):
    """BVH tree, world vertices and bounding sphere of an object (cached for parts that never move)."""
    if static and o.name in _static:
        return _static[o.name]
    vs, ps = world_tris(o)
    t = BVHTree.FromPolygons(vs, ps, all_triangles=False, epsilon=0.0)
    c = Vector((0, 0, 0))
    for v in vs:
        c += v
    c /= len(vs)
    r = max((v - c).length for v in vs)
    res = (t, vs, c, r)
    if static:
        _static[o.name] = res
    return res


def min_dist(a_list, b_list, b_static=False):
    """Smallest vertex-to-surface distance between two groups of objects (mm), with the pair of names."""
    A = [packed(a) for a in a_list]
    B = [packed(b, b_static) for b in b_list]
    pairs = sorted((max((A[i][2] - B[j][2]).length - A[i][3] - B[j][3], 0.0), i, j) for i in range(len(A)) for j in range(len(B)))
    best = (1e9, "", "")
    for gap, i, j in pairs:
        if gap >= best[0]:
            break
        ta, va, ca, ra = A[i]
        tb, vb, cb, rb = B[j]
        for v in va:
            if (v - cb).length - rb >= best[0]:
                continue
            r = tb.find_nearest(v, best[0])
            if r[0] is not None and r[3] < best[0]:
                best = (r[3], a_list[i].name, b_list[j].name)
        for v in vb:
            if (v - ca).length - ra >= best[0]:
                continue
            r = ta.find_nearest(v, best[0])
            if r[0] is not None and r[3] < best[0]:
                best = (r[3], a_list[i].name, b_list[j].name)
    return best[0] / MM, best[1], best[2]


def overlaps(a_list, b_list):
    """Pairs whose surfaces intersect."""
    hits = []
    cache = {b.name: tree(b)[0] for b in b_list}
    for a in a_list:
        ta = tree(a)[0]
        for b in b_list:
            if a.name == b.name:
                continue
            n = len(ta.overlap(cache[b.name]))
            if n:
                hits.append((a.name, b.name, n))
    return hits


def ota_pt(o):
    """Bounding-box centre and extent of an object in the OTA frame (mm)."""
    Mi = org.matrix_world.inverted()
    vs = [Mi @ (o.matrix_world @ v.co) / MM for v in o.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return (lo + hi) / 2, lo, hi


update()
XA = P["S"] / 2
out("GB-16 MECHANICAL CHECKS -- measured on the model meshes")
out("=" * 86)

# ---------------------------------------------------------------------------------------- 1
out("1. Requested positions")
for tag, sx in (("L", 1), ("R", -1)):
    for i in (1, 2):
        c, lo, hi = ota_pt(D[f"Fan_Frame_{i}_{tag}"])
        verdict(abs(c.x - sx * XA) < 0.2, f"Fan_Frame_{i}_{tag}: centre x = {c.x:+.1f} mm (mirror axis {sx * XA:+.1f}), y = {c.y:+.1f}, "
                                          f"frame {hi.x - lo.x:.0f} x {hi.y - lo.y:.0f} mm")
c1 = ota_pt(D["Fan_Frame_1_L"])[0]
c2 = ota_pt(D["Fan_Frame_2_L"])[0]
verdict(abs(c1.y + c2.y) < 0.2, f"fans are symmetric above/below the mirror axis (y = {c1.y:+.1f} / {c2.y:+.1f})")
sh = ota_pt(D["Housing_Shell"])
for tag in ("L", "R"):
    c, lo, hi = ota_pt(D[f"Lift_Handle_{tag}"])
    verdict(abs(c.z - sh[0].z) < 0.5, f"Lift_Handle_{tag}: z = {lo.z:.1f} .. {hi.z:.1f} (centre {c.z:.1f}); housing shell centre {sh[0].z:.1f}; "
                                      f"overall length {hi.z - lo.z:.0f} mm")
    cl = ota_pt(D[f"Label_Lift_{tag}"])[0]
    verdict(abs(cl.z - c.z) < 1.0, f"Label_Lift_{tag}: centre z = {cl.z:.1f} (handle centre {c.z:.1f})")
c, lo, hi = ota_pt(D["Logo_Front"])
fb = ota_pt(D["Front_Bridge"])
r_open = 219.4
x_edge = XA - math.sqrt(max(r_open ** 2 - lo.y ** 2, 0.0))
verdict(abs(c.x) < 0.5 and hi.x < x_edge - 5 and hi.y < fb[2].y - 5,
        f"Logo_Front: centre ({c.x:+.1f}, {c.y:.1f}), spans x +-{hi.x:.1f}, y {lo.y:.1f}..{hi.y:.1f}; tube openings start at "
        f"|x| = {x_edge:.1f} at that height, top edge of the bridge y = {fb[2].y:.1f}")
# vents: count openings on each face by probing the shell from outside
shell = D["Housing_Shell"]
tsh = tree(shell)[0]
Mw = org.matrix_world


def is_open(x, y_sign, z):
    a = Mw @ (Vector((x, y_sign * 300.0, z)) * MM)
    d = (Mw.to_3x3() @ Vector((0, -y_sign, 0))).normalized()
    r = tsh.ray_cast(a, d, 0.08)                   # 80 mm: reaches just past the wall
    return r[0] is None


slots = {}
for ys in (1, -1):
    for xs in (1, -1):
        n = 0
        for xv in (58.0, 131.0, 204.0):
            for k in range(8):
                if is_open(xs * xv, ys, 19.0 + 13.0 * k):
                    n += 1
        slots[(ys, xs)] = n
tot = sum(slots.values())
verdict(len(set(slots.values())) == 1 and tot == 96,
        f"vent slots open: top-left {slots[(1, 1)]}, top-right {slots[(1, -1)]}, bottom-left {slots[(-1, 1)]}, bottom-right {slots[(-1, -1)]} "
        f"= {tot} (was 32)")
# fork: arm foot against the cross-beam (world frame, the mount is not tilted)
beam = D["Fork_CrossBeam"]
bv = [beam.matrix_world @ v.co for v in beam.data.vertices]
by0, by1 = min(v.y for v in bv) / MM, max(v.y for v in bv) / MM
bz0, bz1 = min(v.z for v in bv) / MM, max(v.z for v in bv) / MM
for tag in ("L", "R"):
    arm = D[f"Fork_Arm_{tag}"]
    ta_, av = tree(arm)
    xm = (min(v.x for v in av) + max(v.x for v in av)) / 2
    worst_c, worst_w, txt = 0.0, 0.0, []
    for zq in (bz0 + 12.0, (bz0 + bz1) / 2, bz1 - 3.0):            # three heights across the beam end face
        f_ = ta_.ray_cast(Vector((xm, -3.0, zq * MM)), Vector((0, 1, 0)), 6.0)
        r_ = ta_.ray_cast(Vector((xm, 3.0, zq * MM)), Vector((0, -1, 0)), 6.0)
        ay0, ay1 = f_[0].y / MM, r_[0].y / MM
        worst_c = max(worst_c, abs((ay0 + ay1) / 2 - (by0 + by1) / 2))
        worst_w = max(worst_w, abs((ay1 - ay0) - (by1 - by0)))
        txt.append(f"{ay0:.1f}..{ay1:.1f}")
    verdict(worst_c < 0.5 and worst_w < 1.0,
            f"Fork_Arm_{tag} foot across the beam height: y = {', '.join(txt)}; cross-beam y = {by0:.1f}..{by1:.1f} "
            f"(centre offset {worst_c:.2f} mm, width difference {worst_w:.2f} mm)")
bolts = [o for o in D if o.name.startswith("Scr_ArmToBeam")]
ys = sorted(set(round(sum((o.matrix_world @ v.co).y for v in o.data.vertices) / len(o.data.vertices) / MM, 0) for o in bolts))
verdict(abs(sum(ys) / len(ys) - (by0 + by1) / 2) < 0.5, f"arm-to-beam bolt columns at y = {ys} (mean {sum(ys) / len(ys):.1f}), "
                                                       f"edge distance to the foot {min(ys) - by0:.0f} mm")

# ---------------------------------------------------------------------------------------- 2
out("")
out("2. Static clearances (smallest distance between surfaces, mm)")


def clearance(label, a, b, need, note=""):
    d, na, nb = min_dist(a, b)
    verdict(d >= need, f"{label}: {d:.1f} mm ({na} / {nb}), needed >= {need:.1f}{note}")


fans = objs("Fan_")
clearance("fans to collimation knobs", fans, objs("Cell_Knob", "Cell_LockRing"), 8.0, "  (finger room)")
clearance("fans to fold-optics bridge and back plate", fans, objs("Bridge_", "Optics_BackPlate"), 20.0)
clearance("fans to housing shell", fans, objs("Housing_Shell", "Housing_Trim"), 10.0)
clearance("fans to bulkhead screws", fans, objs("Scr_Bulkhead"), 5.0)
# rev J close-out (dvp/stage3/integration/revJ_close): the P3-STR-33 jet plates are fixed sheet parts on the front of the bulkhead,
# renamed JetPlate_* (they were Fan_JetPlate_* and fell under the fan rules above, which are about the fan units).  Their own rules:
jets = objs("JetPlate_")
clearance("jet plates to the M1 cell parts that move in collimation, and to M1", jets,
          objs("Cell_Yoke", "Cell_RockerBar", "Cell_Triangle", "Cell_Pad_", "Cell_GuidePin", "Cell_HingePin", "Cell_Spring", "Cell_BoltBush", "M1_Mirror"), 4.0,
          "  (basis: the yokes stand 4 mm above the cell base on wave springs, so no cell part comes down by more than 4 mm in collimation)")
clearance("jet plates to the cell base", jets, objs("Cell_Base_", "Cell_BasePad"), 0.5,
          "  (basis: drawn 1 mm cut with a foam seal strip, P3-STR-33; fixed to fixed)")
clearance("handles to trunnions", objs("Lift_Handle_L", "Lift_Handle_R", "Lift_Handle_Grip"), objs("Trunnion_Flange", "Trunnion_Shaft"), 20.0)
clearance("handle doublers to mirror cells", objs("Lift_Handle_Doubler"), objs("Cell_", "M1_"), 3.0)
clearance("eyepiece bodies left/right", objs("Eyepiece_Body_L", "Eyepiece_Grip_L", "Eyepiece_EyeCup_L", "Focuser_Ring_L"),
          objs("Eyepiece_Body_R", "Eyepiece_Grip_R", "Eyepiece_EyeCup_R", "Focuser_Ring_R"), 3.0)
# D-023 (Stage 4, dvp/stage4/optics/README.md): M6 and M4 (glass, cells, M4 bracket) are a FIXED PAIR on one carriage: both are
# carried by Carriage_Body, set once in the factory and locked, and never move relative to each other in use.  Minimum gap =
# 3-sigma position stack of the two seats (bond placement, cell float on the M3 pull screw, M4 bracket dowels / M6 cover
# screws, body machining, piston, factory tilt) 0.76 mm + thermal (-40 K) 0.05 mm + 50 g shock on the RTV pads 0.20 mm
# + 0.30 mm assembly clearance = 1.31 -> 1.4 mm on the B-rep (FreeCAD distToShape).  The Blender meshes overstate the B-rep
# gap of these 6 mm elliptical plates by up to 0.25 mm (rev J: 1.9 mesh vs 1.68 B-rep), so the mesh check uses 1.4 + 0.25 = 1.65 -> 1.7 mm (the report prints one decimal).
# Rev 0..J rule: 3.0 mm, no basis recorded.
clearance("M6 to M4, fixed pair on one carriage (mirrors, cells, bracket)", objs("M6_Diagonal", "M6_Cell"), objs("M4_"), 1.7,
          "  (D-023: 1.4 mm B-rep + 0.25 mm mesh allowance, rounded up)")
clearance("M5 mirrors to IPD racks and pinion", objs("M5_Diagonal", "M5_Cell"), objs("IPD_Rack", "IPD_Pinion"), 2.0)
clearance("carriage bodies (turrets) to the bridge box", objs("Carriage_Body"), objs("Bridge_Box"), 1.0)
# finger room applies to the parts that are turned or gripped (focus ring, eyepieces); the non-rotating focuser
# base is a moving-to-fixed clearance like the rest of the carriage (rule changed in rev H, Stage 2 change log)
clearance("focus rings / eyepieces to back plate, rails and carriage plates (finger room)", objs("Focuser_Ring", "Eyepiece_"),
          objs("Optics_BackPlate", "IPD_Rail", "IPD_CarriagePlate", "IPD_GuideBlock", "Bridge_Box"), 5.0)
clearance("focuser bodies (non-rotating) to back plate, ribs, rails and carriage plates",
          [o for o in objs("Focuser_") if not o.name.startswith("Focuser_Ring")],
          objs("Optics_BackPlate", "IPD_Rail", "IPD_CarriagePlate", "IPD_GuideBlock", "Bridge_Box"), 1.0)
clearance("fold-optics module (plates, knobs, slide) to fans and housing", objs("Optics_BackPlate", "IPD_", "Carriage_", "Merge_", "M3_Merge", "Nut_M3", "M3_PullBolt"),
          fans + objs("Housing_Shell", "Housing_Trim"), 5.0)
# the solid-model checks done in FreeCAD (cad/gb16_run.py): interference and light-path clearance over the eye-spacing travel
import json as _json
_cad = _json.load(open(os.path.join(PROJ, "cad", "out", f"checks_rev{MP.get('cad_revision', 'J')}.json")))
_ni = sum(len(w) for v in _cad["interference"].values() for w in (v.values() if isinstance(v, dict) else [v]))
_nb = sum(len(v) for v in _cad["beam"].values())
verdict(_ni == 0 and _nb == 0, f"CAD model revision {MP.get('cad_revision', 'J')}, whole instrument: {_ni} interferences (no exemption for fasteners) and {_nb} parts in the light path "
                                 f"at 54 / 65 / 76 mm eye spacing (closest part to the 27 mm-field beam: {min(n[2] for v in _cad['beam_near'].values() for n in v):.2f} mm)")
_fa, _jo = _cad["fasteners"], _cad["joints"]
verdict(len(_fa["findings"]) == 0, f"CAD model: {_fa['definitions']} kinds of threaded fastener measured (seat, clearance holes, thread engaged, standard length): "
                                   f"{len(_fa['findings'])} with findings")
verdict(len(_jo["findings"]) == 0 and _jo["components"] == 1 and not _jo["loose"],
        f"CAD model: {_jo['count']} joints registered, {len(_jo['findings'])} with findings; the instrument is {_jo['components']} connected assembly, "
        f"{len(_jo['loose'])} parts not tied in")
_le = _cad.get("leads")
if _le is not None:
    _nl = len(_le["hits_tube"]) + len(_le["hits_mount"])
    verdict(_nl == 0, f"CAD model: {_le['count']} leads measured against every solid part: {_nl} places where a lead passes through a part")
# joint between the bridge box and the bulkhead
_box, _bulk = objs("Bridge_Box"), objs("Housing_Bulkhead")
_gap, _, _ = min_dist(_box, _bulk)
_nscr, _ndow, _nwsh = len(objs("Scr_BridgeJoint")), len(objs("Dowel_BridgeJoint")), len(objs("Wsh_Scr_BridgeJoint"))
verdict(_gap <= 0.05 and _nscr == 16 and _ndow == 2 and _nwsh == 16,
        f"bridge box is joined to the bulkhead: flange seated (gap {_gap:.2f} mm), {_nscr} screws on {_nwsh} washers, {_ndow} dowels")
# each screw and dowel must end inside the 12 mm bulkhead (z = -88 .. -76 in the tube frame): at least 6 mm in, not through
_inv = org.matrix_world.inverted()
_tips = [max((_inv @ s.matrix_world @ v.co).z for v in s.data.vertices) / MM for s in objs("Scr_BridgeJoint", "Dowel_BridgeJoint")]
verdict(all(-82.0 <= z <= -76.0 for z in _tips),
        f"every joint screw and dowel ends inside the bulkhead: {min(_tips) + 88.0:.1f} to {max(_tips) + 88.0:.1f} mm deep in the 12 mm plate")
clearance("bridge flange and joint screws to collimation knobs and lock rings", _box + objs("Scr_BridgeJoint", "Dowel_BridgeJoint", "Wsh_Scr_BridgeJoint"),
          objs("Cell_Knob", "Cell_LockRing"), 8.0, "  (finger room)")
clearance("bridge flange and joint screws to the bulkhead's own perimeter screws", _box + objs("Scr_BridgeJoint"), objs("Scr_Bulkhead"), 5.0)
clearance("bridge flange to fans", _box + objs("Scr_BridgeJoint"), fans, 20.0)

# ---------------------------------------------------------------------------------------- 3
out("")
out("3. Eye-spacing travel")
group = {}
for tag in ("L", "R"):
    group[tag] = [o for o in D if o.type == 'MESH' and (o.name.endswith("_" + tag) or f"_{tag}." in o.name or f"_{tag}_" in o.name)]
    group[tag] = [o for o in group[tag] if o.name.startswith(("IPD_CarriagePlate", "IPD_GuideBlock", "Carriage_", "M4_", "M5_", "M6_", "Merge_", "Focuser_",
                                                               "Eyepiece_", "IPD_Rack", "IPD_Shutter", "IPD_Pointer", "IPD_StopPin", "Scr_GuideBlock", "Scr_Body",
                                                               "Dowel_Body", "Dowel_M4", "Scr_M4", "Scr_M6", "Scr_Rack", "Scr_Focuser", "Scr_Shutter", "Nut_M4", "Nut_M5",
                                                               "Nut_M6"))]
fixed = objs("Bridge_Box", "Optics_BackPlate", "IPD_Rail", "IPD_PinionBlock", "M3_Tertiary", "M3_Stalk", "Housing_Bulkhead")
MOVING = ("Carriage_Body", "M4_", "M5_", "M6_", "Merge_", "Focuser_", "Eyepiece_")
base = {o.name: o.matrix_basis.copy() for tag in group for o in group[tag]}
for ipd in (P["IPD_MIN"], P["IPD_NOM"], P["IPD_MAX"]):
    dx = (ipd - P["IPD_NOM"]) / 2
    for tag, sgn in (("L", 1), ("R", -1)):
        for o in group[tag]:
            o.matrix_basis = Matrix.Translation(Vector((sgn * dx * MM, 0, 0))) @ base[o.name]
    update()
    d_lr, na, nb = min_dist([o for o in group["L"] if not o.name.startswith(("IPD_Rack", "Scr_Rack"))],
                            [o for o in group["R"] if not o.name.startswith(("IPD_Rack", "Scr_Rack"))])
    d_rk, nc, nd = min_dist(objs("IPD_Rack_L"), [o for o in group["R"] if not o.name.startswith(("IPD_Rack", "Scr_Rack"))])
    d_fx, ne, nf = min_dist([o for o in group["L"] + group["R"] if o.name.startswith(MOVING)], fixed)
    # rev H: 1.0 mm between the carriages at the 54 mm hard stop (DC-004; rev G rule 1.9 mm dated from the 55.5 mm stop)
    verdict(d_lr >= 1.0 and d_rk >= 0.9 and d_fx >= 0.9,
            f"IPD {ipd:.0f} mm: left/right carriages {d_lr:.1f} mm apart ({na} / {nb}); left rack to right carriage {d_rk:.1f} mm ({nd}); "
            f"moving optics to fixed parts {d_fx:.1f} mm ({ne} / {nf})")
for tag in group:
    for o in group[tag]:
        o.matrix_basis = base[o.name]
update()

# ---------------------------------------------------------------------------------------- 4
out("")
out("4. Altitude sweep, horizon to zenith")
fork = objs("Fork_Arm", "Fork_BearingCap", "Alt_", "Fork_CarbonInlay")
mount_low = objs("Fork_CrossBeam", "Fork_Handset", "Az_", "Pier_", "Base_")
handles = objs("Lift_Handle_L", "Lift_Handle_R", "Lift_Handle_Grip")
eye_end = objs("Eyepiece_", "Focuser_", "Carriage_", "Bridge_", "Optics_BackPlate", "IPD_", "Merge_", "M3_Merge", "Nut_M3", "M3_PullBolt", "Fan_", "Cell_Knob")
front_end = objs("Front_Bridge", "Tube_FrontRing")
rot0 = alt.rotation_euler[0]
worst = {"handle": (1e9, 0, "", ""), "eye": (1e9, 0, "", ""), "front": (1e9, 0, "", "")}
for a in range(0, 91, 5):
    alt.rotation_euler[0] = math.radians(90.0 - a)
    update()
    for key, A, B in (("handle", handles, fork), ("eye", eye_end, mount_low + fork), ("front", front_end, mount_low)):
        d, na, nb = min_dist(A, B, b_static=True)
        if d < worst[key][0]:
            worst[key] = (d, a, na, nb)
alt.rotation_euler[0] = rot0
update()
verdict(worst["handle"][0] >= 15.0, f"handles to fork: {worst['handle'][0]:.1f} mm at altitude {worst['handle'][1]} deg "
                                    f"({worst['handle'][2]} / {worst['handle'][3]})")
verdict(worst["eye"][0] >= 30.0, f"eyepiece end to mount: {worst['eye'][0]:.1f} mm at altitude {worst['eye'][1]} deg "
                                 f"({worst['eye'][2]} / {worst['eye'][3]})")
verdict(worst["front"][0] >= 30.0, f"front of the tubes to mount: {worst['front'][0]:.1f} mm at altitude {worst['front'][1]} deg "
                                   f"({worst['front'][2]} / {worst['front'][3]})")

# ---------------------------------------------------------------------------------------- 5
out("")
out("5. Head room (95th-percentile adult head: 166 mm wide, 210 mm long, 244 mm high)")


def head_points(eye_mid, gaze, up, n=28):
    """Surface points of the head ellipsoid; the eyes sit 82 mm in front of its centre."""
    gaze = gaze.normalized()
    up = up.normalized()
    right = gaze.cross(up).normalized()
    cen = eye_mid - gaze * 82.0 - up * 5.0
    pts = []
    for i in range(1, n):
        th = math.pi * i / n
        for j in range(2 * n):
            ph = math.pi * j / n
            pts.append(cen + right * (83.0 * math.sin(th) * math.cos(ph)) + gaze * (105.0 * math.sin(th) * math.sin(ph)) + up * (122.0 * math.cos(th)))
    return cen, pts


def head_clear(eye_mid, gaze, up, others, static=False):
    cen, pts = head_points(eye_mid, gaze, up)
    Mw_ = org.matrix_world
    wpts = [Mw_ @ (p * MM) for p in pts]
    wc = Mw_ @ (cen * MM)
    best = (1e9, "")
    for o in others:
        t, vs, c, r_ = packed(o, static)
        if (wc - c).length - r_ - 0.125 >= best[0]:
            continue
        for p in wpts:
            r = t.find_nearest(p, best[0])
            if r[0] is not None and r[3] < best[0]:
                best = (r[3], o.name)
    return best[0] / MM, best[1], cen


D6 = Vector(P["D6"])
EV = Vector(P["E_V"])
ep = Vector(MP["eye_point_mm"])
eye_mid = Vector((0.0, ep.y, ep.z))
ota_parts = [o for o in D if o.type == 'MESH' and o.parent == org and not o.name.startswith(("Eyepiece_", "Focuser_", "LightPath", "CUTAWAY", "Label_"))]
d, nm, cen = head_clear(eye_mid, -D6, EV, ota_parts)
verdict(d >= 25.0, f"at the main eyepieces (eye point y = {ep.y:.0f}, z = {ep.z:.0f}): nearest part of the instrument {d:.1f} mm from the head ({nm})")
worst_m = (1e9, 0, "")
for a in range(0, 91, 10):
    alt.rotation_euler[0] = math.radians(90.0 - a)
    update()
    dm, nmm, _ = head_clear(eye_mid, -D6, EV, objs("Fork_", "Alt_", "Az_", "Pier_"), static=True)
    if dm < worst_m[0]:
        worst_m = (dm, a, nmm)
alt.rotation_euler[0] = rot0
update()
verdict(worst_m[0] >= 50.0, f"head at the main eyepieces to the mount, all altitudes: {worst_m[0]:.0f} mm at {worst_m[1]} deg ({worst_m[2]})")
out("        gaze at the eyepieces = pointing altitude - 45 deg")
for a in (0, 30, 45, 60, 90):
    out(f"        altitude {a:2d} deg: the observer looks {a - 45:+4d} deg from horizontal")

out("")
out(f"RESULT: {'ALL CHECKS PASS' if not fails else str(len(fails)) + ' CHECK(S) FAILED'}")
with open(os.path.join(PROJ, "design", "mechanical_checks.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
