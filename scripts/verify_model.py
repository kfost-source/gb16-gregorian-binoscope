"""
Verify the 3D model against the optical design: cast the real ray paths through the actual model geometry.

For every sampled ray the analytic hit points on M1..M6 and the focal plane are computed from the prescription;
each leg is then ray-cast against the Blender scene.  A leg passes when the first thing the ray meets is the
expected mirror, at the expected point.  Anything else is an obstruction and is reported by object name.

  blender -b model/GB16_Binocular_Telescope.blend --python verify_model.py -- <project_dir>
"""
import sys
import os
import json
import math
from collections import Counter

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
PROJ = argv[0]
P = json.load(open(os.path.join(PROJ, "design", "optical_design.json")))
sc = bpy.context.scene

# hide helpers that are not physical parts
for name in ("CUTAWAY_CUTTER", "CUTAWAY_CUTTER_DIAGONALS", "Studio_Floor"):
    ob = bpy.data.objects.get(name)
    if ob:
        ob.hide_viewport = True
        ob.hide_set(True)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
dg.update()
org = bpy.data.objects["OTA_Origin"]
Mw = org.matrix_world.copy()
MM = 0.001

D1, R1, K1 = P["D1"], P["R1"], P["K1"]
z2, R2, K2 = P["z2"], P["R2"], P["K2"]
XA, Z3, EFL = P["S"] / 2, P["Z3"], P["EFL"]
L45, L56, L6F = P["L45"], P["L56"], P["L6F"]
D5, D6, N5, N6 = (np.array(P[k]) for k in ("D5", "D6", "N5", "N6"))
c_ipd = P["IPD_NOM"] / 2
theta_max = (P["FIELD_DIA"] / 2) / EFL
SQ = 1 / math.sqrt(2)


def conic(o, d, v, R, K, s):
    oz = o[2] - v
    a = d[0] ** 2 + d[1] ** 2 + (1 + K) * d[2] ** 2
    b = 2 * (o[0] * d[0] + o[1] * d[1]) - 2 * R * s * d[2] + 2 * (1 + K) * oz * d[2]
    c = o[0] ** 2 + o[1] ** 2 - 2 * R * s * oz + (1 + K) * oz ** 2
    if abs(a) < 1e-14:
        ts = [-c / b]
    else:
        sq = math.sqrt(max(b * b - 4 * a * c, 0.0))
        ts = [(-b - sq) / (2 * a), (-b + sq) / (2 * a)]
    best = None
    for t in ts:
        if t > 1e-9:
            zeta = abs(oz + t * d[2])
            if best is None or zeta < best[0]:
                best = (zeta, t)
    t = best[1]
    p = o + t * d
    n = np.array([2 * p[0], 2 * p[1], -2 * R * s + 2 * (1 + K) * (p[2] - v)])
    return p, n / np.linalg.norm(n)


def refl(d, n):
    return d - 2 * np.dot(d, n) * n


def plane(o, d, p0, n):
    t = np.dot(p0 - o, n) / np.dot(d, n)
    return o + t * d


def trace(x, y, thx, thy, sx):
    """Analytic path of one ray (OTA frame, mm) for the telescope at x = sx*XA. (x, y) relative to that axis."""
    d = np.array([-math.tan(thx), -math.tan(thy), -1.0])
    d /= np.linalg.norm(d)
    o = np.array([x, y, 0.0]) - d * (1300.0 / -d[2])
    p1, n1 = conic(o, d, 0.0, R1, K1, +1)
    d1 = refl(d, n1)
    p2, n2 = conic(p1, d1, z2, R2, K2, -1)
    d2 = refl(d1, n2)
    nf = np.array([-sx * SQ, 0.0, SQ])
    p3 = plane(p2, d2, np.array([0.0, 0.0, Z3]), nf)
    d3 = refl(d2, nf)
    c4 = np.array([sx * (c_ipd - XA), 0.0, Z3])
    p4 = plane(p3, d3, c4, nf)
    d4 = refl(d3, nf)
    c5 = c4 + np.array([0.0, 0.0, -L45])
    p5 = plane(p4, d4, c5, N5)
    d5 = refl(d4, N5)
    c6 = c5 + L56 * D5
    p6 = plane(p5, d5, c6, N6)
    d6 = refl(d5, N6)
    cf = c6 + L6F * D6
    pf = plane(p6, d6, cf, D6)
    off = np.array([sx * XA, 0.0, 0.0])
    return [q + off for q in (o, p1, p2, p3, p4, p5, p6, pf)]


def cast(a, b):
    """Ray-cast from a to b (OTA mm). Returns (object name or None, hit point in OTA mm, distance mm)."""
    aw = Mw @ Vector(a * MM)
    bw = Mw @ Vector(b * MM)
    d = (bw - aw)
    dist = d.length
    d.normalize()
    hit, loc, nrm, idx, ob, mat = sc.ray_cast(dg, aw + d * 2e-5, d, distance=dist + 0.002)
    if not hit:
        return None, None, None
    return ob.name, np.array(Mw.inverted() @ loc) / MM, (loc - aw).length / MM


def sunflower(n, r_in, r_out):
    i = np.arange(n)
    r = np.sqrt(r_in ** 2 + (i + 0.5) / n * (r_out ** 2 - r_in ** 2))
    a = i * math.pi * (3.0 - math.sqrt(5.0))
    return np.column_stack([r * np.cos(a), r * np.sin(a)])


N = 1200
pts = sunflower(N, P["M2_HOLDER_R"] + 0.6, D1 / 2 - 0.3)
fields = [("on-axis", 0.0, 0.0), ("field +x", theta_max, 0.0), ("field -x", -theta_max, 0.0),
          ("field +y", 0.0, theta_max), ("field -y", 0.0, -theta_max)]
lines = []


def out(s=""):
    print(s)
    lines.append(s)


NLEG = 7
out("GB-16 MODEL VERIFICATION -- optical rays cast through the as-modelled geometry")
out("=" * 86)
out(f"{N} rays per bundle over the clear annulus; legs: sky->M1, M1->M2, M2->M3, M3->M4, M4->M5, M5->M6, M6->focal plane")
out("")
summary = {}
unexpected = 0
for sx, tag in ((1, "L"), (-1, "R")):
    names = [f"M1_Primary_{tag}", f"M2_Secondary_{tag}", f"M3_Tertiary_{tag}", f"M4_Quaternary_{tag}",
             f"M5_Diagonal_{tag}", f"M6_Diagonal_{tag}"]
    for fname, thx, thy in fields:
        ok = 0
        spider = 0
        blocked = Counter()
        maxdev = 0.0
        for (x, y) in pts:
            path = trace(x, y, thx, thy, sx)
            good = True
            for leg in range(NLEG):
                a, b = path[leg], path[leg + 1]
                nm, loc, dist = cast(a, b)
                if leg < NLEG - 1:
                    if nm == names[leg]:
                        dev = float(np.linalg.norm(loc - b))
                        maxdev = max(maxdev, dev)
                        if dev > 0.5:
                            blocked[f"{nm} (hit {dev:.2f} mm off)"] += 1
                            unexpected += 1
                            good = False
                            break
                    else:
                        if nm and nm.startswith("Spider_Vane"):
                            spider += 1
                        elif leg == 0 and nm and nm.startswith("M2_") and fname != "on-axis":
                            blocked["expected: secondary shadow shifts with field angle (area is regained on the opposite side)"] += 1
                        else:
                            blocked[f"UNEXPECTED leg {leg + 1}: {nm}"] += 1
                            unexpected += 1
                        good = False
                        break
                else:
                    L_ = float(np.linalg.norm(b - a))
                    if nm is not None and dist < L_ - 0.3:
                        if nm.startswith("Eyepiece") and fname != "on-axis":
                            blocked["expected: eyepiece field stop (these rays define the edge of the 27 mm field)"] += 1
                        else:
                            blocked[f"UNEXPECTED leg {NLEG}: {nm}"] += 1
                            unexpected += 1
                        good = False
            if good:
                ok += 1
        frac = ok / N
        summary[(tag, fname)] = frac
        out(f"Telescope {tag}  {fname:<9s}: {ok:4d}/{N} rays reach the focal plane ({frac * 100:5.1f} %), "
            f"{spider} on spider vanes ({spider / N * 100:.2f} %), max mirror-hit deviation {maxdev:.3f} mm")
        for k, v in blocked.most_common(6):
            out(f"        blocked: {v:4d}  {k}")
out("")
ax = min(v for (t, f), v in summary.items() if f == "on-axis")
ed = min(v for (t, f), v in summary.items() if f != "on-axis")
out(f"Worst on-axis throughput of the clear annulus : {ax * 100:.1f} %  (losses are the 1.2 mm spider vanes)")
out(f"Worst field-edge throughput (13.5 mm off axis) : {ed * 100:.1f} %")
out(f"Unexpected obstructions or mis-hits            : {unexpected}   -> {'PASS' if unexpected == 0 else 'FAIL'}")
with open(os.path.join(PROJ, "design", "model_verification.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
