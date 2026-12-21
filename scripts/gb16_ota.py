"""
GB-16 binocular optical tube assembly (OTA).

OTA frame (mm): x = right, y = up when pointing at the horizon, z = optical axis toward the sky.
z = 0 is the plane of the two primary-mirror vertices; the two optical axes are at x = +-S/2.

Every mechanical part comes from the FreeCAD model (cad/out): this script imports it part for part and only gives the
parts their materials, edge finish, masses and cutaway flags.  Built here are only the things that are not parts
of the CAD model: the optical surfaces of the mirrors (from the optical prescription), the customer's eyepieces,
printed logos and labels, and the light path.
"""
import json
import math
import os
from math import sin, cos, pi, radians, sqrt, atan2, hypot

import bpy
import bmesh
from mathutils import Vector, Matrix

import gb16_lib as L
from gb16_lib import MM, T, R

SQ = 1 / sqrt(2)
CAD_REV = "M"


def ellipse_pts(a, b, n=64):
    return [(a * cos(2 * pi * k / n), b * sin(2 * pi * k / n)) for k in range(n)]


def basis(xv, yv, zv, origin):
    M = Matrix((Vector(xv), Vector(yv), Vector(zv))).transposed().to_4x4()
    M.translation = Vector(origin) * MM
    return M


def mat_faces(ob, fn):
    for p in ob.data.polygons:
        idx = fn(p.center / MM, p.normal)
        if idx is not None:
            p.material_index = idx


def helix(name, r, z0, z1, turns, wire, **kw):
    n = int(turns * 18)
    pts = [(r * cos(2 * pi * turns * i / n), r * sin(2 * pi * turns * i / n), z0 + (z1 - z0) * i / n) for i in range(n + 1)]
    return L.pipe(name, pts, wire, segs=8, **kw)


def sphere(name, r, segs=24, **kw):
    n = 12
    prof = [(r * cos(-pi / 2 + pi * i / n), r * sin(-pi / 2 + pi * i / n)) for i in range(n + 1)]
    prof[0] = (0.0, -r)
    prof[-1] = (0.0, r)
    return L.lathe(name, prof, segs=segs, **kw)


def torus(name, R_, r, z=0.0, segs=48, **kw):
    return L.lathe(name, L.circle_pts(r, 10, cx=R_, cy=z), segs=segs, **kw)


def offset_poly(pts, offs):
    """Inward offset of a closed polygon; offs[i] is the distance for the edge pts[i] -> pts[i+1]
    (negative = outward).  Adjacent offset edges are intersected, so reflex corners are handled."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        dl = hypot(bx - ax, by - ay)
        dx, dy = (bx - ax) / dl, (by - ay) / dl
        nx, ny = -dy * sgn, dx * sgn
        lines.append((ax + nx * offs[i], ay + ny * offs[i], dx, dy))
    out = []
    for i in range(n):
        px, py, d1x, d1y = lines[i - 1]
        qx, qy, d2x, d2y = lines[i]
        den = d1x * d2y - d1y * d2x
        t = ((qx - px) * d2y - (qy - py) * d2x) / den
        out.append((px + d1x * t, py + d1y * t))
    return out


def in_poly(x, y, poly):
    """Point-in-polygon (even-odd rule)."""
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


# ======================================================================================================
# the CAD model: import, and the look of each part
# ======================================================================================================
LOOK = dict(alu='alu_natural', alu_black='alu_black', steel='steel', stainless='steel', brass='brass', bronze='brass',
            delrin='delrin_white', ptfe='delrin_white', rubber='rubber', cfrp='flat_black', cf_sandwich='cf_gloss',
            alu_perf='alu_black_matte', abs='delrin_black', zinc='zinc', glass='glass_ground', cable='rubber')
# edge finish for the render (mm, segments): casting radii and edge breaks.  The CAD solids have sharp edges.
# Flat plates with many holes (bulkhead, front plate, back plate, carriage plates) get none: rounding every hole rim
# disturbs the shading of the flat face.
BEVEL = (("Housing_Shell", 0.8, 2), ("Front_Bridge", 1.5, 3), ("Fork_Arm", 5.0, 3), ("Fork_BearingCap", 4.0, 3),
         ("Fork_CrossBeam", 2.5, 3), ("Alt_DriveCover", 2.0, 2), ("Pier_LiftControl", 1.5, 2), ("Base_Leg_", 3.0, 3),
         ("Base_LegEndCap", 1.5, 2), ("Fork_HandsetCradle", 1.0, 2), ("Fork_Handset", 2.0, 3), ("Fork_CarbonInlay", 0.6, 2), ("Eyepiece_Body", 0.4, 2),
         ("Eyepiece_EyeCup", 0.5, 2))
# sectioned in the cutaway views: 1 by the main cutter, 2 by the cutter through the eyepiece diagonal
CUT1 = ("Housing_", "Scr_Bulkhead", "Scr_FrontPlate", "Fan_", "JetPlate_", "Scr_Fan", "Baffle_", "Scr_Baffle", "Tube", "Scr_TubeFlange", "M2_Shroud", "Front_Bridge",
        "Scr_FrontBridge", "Lift_Handle", "Scr_Handle", "Bridge_Box", "Optics_BackPlate", "IPD_Rail", "Scr_BackPlate", "Scr_Rail", "IPD_Scale",
        "IPD_Bellows", "Trunnion_Saddle", "Dowel_BackPlate")
CUT2 = ("Carriage_Body", "M6_Cover", "Focuser_", "Scr_M6Cover", "Scr_Focuser", "M6_Push", "M6_Pull", "Nut_M6_Push", "IPD_Shutter", "Scr_Shutter")
STRUCTURE = ("Housing", "Tube", "Front_Bridge", "Baffle", "Handles", "Trunnions")
# parts of the altitude drive that sit on the trunnions: they turn with the tube, but they belong to the mount
DRIVE_ASM = ("Alt_Drive", "Alt_Encoder")


def import_cad(cad_dir):
    """Import the CAD export.  Returns (objects by name, manifest).  Tube-assembly parts are in the telescope frame,
    mount parts in the floor frame; all transforms are baked into the meshes."""
    man = json.load(open(os.path.join(cad_dir, f"manifest_rev{CAD_REV}.json")))
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=os.path.join(cad_dir, f"GB16_rev{CAD_REV}.obj"), global_scale=MM, forward_axis='Y', up_axis='Z')
    objs = {}
    for ob in [o for o in bpy.data.objects if o not in before]:
        ob.select_set(False)
        ob.data.transform(ob.matrix_basis)
        ob.matrix_basis = Matrix.Identity(4)
        objs[ob.name] = ob
    man["by_name"] = {m["name"]: m for m in man["parts"]}
    missing = [n for n in man["by_name"] if n not in objs]
    if missing:
        raise RuntimeError(f"CAD parts missing from the OBJ: {missing[:5]}")
    return objs, man


def uv_cylinder(ob, cx, r):
    """UV map for a part of revolution about the z axis through x = cx: u along the circumference, v along z (metres)."""
    me = ob.data
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        c = poly.center
        th0 = atan2(c.y, c.x - cx)
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            d = atan2(v.y, v.x - cx) - th0
            d = (d + pi) % (2 * pi) - pi
            uv.data[li].uv = ((th0 + d) * r, v.z)


def uv_planar(ob, ax_u, ax_v):
    me = ob.data
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v[ax_u], v[ax_v])


def apply_look(ob, m, P=None):
    """Materials, shading and edge finish of one imported part (m is its manifest entry)."""
    look = m.get("look") or ""
    rule = None
    if "@" in look:
        look, rule = look.split("@")
    mats = [x for x in look.split("|") if x]
    if not mats:
        copper = m["color"][0] > 0.8 and m["color"][2] < 0.35
        mats = ['copper_anod' if copper else LOOK.get(m["mat"], 'alu_black')]
    bm = bmesh.new()                                                           # volume before any edge finish, for the comparison with the CAD model
    bm.from_mesh(ob.data)
    ob["mesh_volume_mm3"] = abs(bm.calc_volume(signed=True)) / MM ** 3
    xs, ys, zs = [v.co.x / MM for v in bm.verts], [v.co.y / MM for v in bm.verts], [v.co.z / MM for v in bm.verts]
    ob["mesh_bbox_mm"] = [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]
    # the CAD export is all triangles: merge the triangles of each flat face again, so that flat faces shade as one
    # face and the edge finish follows the real edges only (the shape does not change)
    bmesh.ops.dissolve_limit(bm, angle_limit=radians(0.3), verts=bm.verts[:], edges=bm.edges[:])
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.materials.clear()
    for x in mats:
        ob.data.materials.append(L.MAT[x])
    XA = 235.0
    if rule == "shell":
        mat_faces(ob, lambda c, n: 1 if (hypot(max(abs(c.x) - XA, 0.0), c.y) < 237.5 and abs(n.z) < 0.5) else 0)
    elif rule == "tube":
        sx = 1.0 if m["bbox"][0] + m["bbox"][3] > 0 else -1.0
        mat_faces(ob, lambda c, n: 1 if (hypot(c.x - sx * XA, c.y) < 220.5 and abs(n.z) < 0.5) else 0)
        uv_cylinder(ob, sx * XA * MM, 224.0 * MM)
    elif rule == "frontbridge":
        mat_faces(ob, lambda c, n: 1 if (hypot(abs(c.x) - XA, c.y) < 225.0 and abs(n.z) < 0.5) else 0)
    elif rule == "bridgebox":
        mat_faces(ob, lambda c, n: 1 if (abs(c.x) < 296.5 and abs(c.y) < 46.5 and abs(n.z) < 0.5) else 0)
    elif rule == "inlay":
        uv_planar(ob, 1, 2)
    bev = next(((b, s) for nm, b, s in BEVEL if ob.name.startswith(nm)), None)
    if bev and bev[0] > 0:
        L.finish(ob, bevel=bev[0], segs=bev[1])
    else:
        ob.data.shade_smooth()
        ob.data.set_sharp_from_angle(angle=radians(30.0))
    ob["cad_part"] = m["part"]
    ob["asm"] = m["asm"]
    if m.get("std"):
        ob["standard_part"] = m["std"]
    if m.get("note"):
        ob["note"] = m["note"]


class OTA:
    def __init__(self, P, top_coll):
        self.P = P
        self.top = top_coll
        self.C = {n: L.collection(n, top_coll) for n in
                  ("OTA.Structure", "OTA.Optics", "OTA.Mechanics", "OTA.Fasteners", "OTA.LightPath")}
        self.ALT = L.empty("GB16_OTA", (0, 0, 0), coll=top_coll, size=250, kind='ARROWS')
        self.ORG = L.empty("OTA_Origin", (0, 0, 0), parent=self.ALT, coll=top_coll, size=80)
        self.XA = P['S'] / 2
        self.R1 = P['R1']
        self.M1R = P['M1_BLANK'] / 2
        self.ZB1 = self.sag1(self.M1R) - P['M1_EDGE_THICK']       # back plane of the primary
        self.ZBF, self.ZBB = -76.0, -88.0                         # bulkhead front / back faces
        self.ZH0, self.ZH1 = self.ZBB, 440.0                      # housing shell extent
        self.RH, self.WALL = 240.0, 3.0
        self.TRI, self.TRO = 220.0, 224.0                         # tube radii
        self.ZT1 = P['TUBE_FRONT_Z']
        self.BR_Y = 50.0                                          # bridge half height (outer)
        self.BR_X = 300.0                                         # bridge half width
        self.BR_Z0 = -208.0                                       # bridge rear (outer face of box)
        self.c_ipd = P['IPD_NOM'] / 2
        # 45 deg eyepiece diagonal: all directions lie in the vertical (y-z) plane, identical on both sides
        self.D5, self.D6 = Vector(P['D5']), Vector(P['D6'])       # beam direction after M5 / after M6
        self.N5, self.N6 = Vector(P['N5']), Vector(P['N6'])       # mirror normals
        self.T5, self.T6 = Vector(P['T5']), Vector(P['T6'])       # in-plane long axes of the two flats
        self.EV = Vector(P['E_V'])                                # "up" in the focal plane
        self.H_FOC = 35.0                                         # focuser mounting face -> eyepiece shoulder
        self.FAN, self.FAN_Y = 80.0, 158.0                        # cooling-fan size and height above/below the axis
        self.HANDLE_Z = (self.ZH0 + self.ZH1) / 2                 # handles sit at mid-length of the housing shell
        self.logo_front_y = 190.0

    # ---- optics maths ----
    def sag1(self, r):
        return r * r / (2 * self.R1)

    def sag2(self, r):
        R2, K2 = self.P['R2'], self.P['K2']
        return r * r / (R2 * (1 + sqrt(1 - (1 + K2) * r * r / (R2 * R2))))

    # ---- registration ----
    def reg(self, ob, coll, mat=None, mass=None, fill=1.0, cut=False, M=None):
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        self.C[coll].objects.link(ob)
        ob.parent = self.ORG
        if M is not None:
            ob.matrix_basis = M
        if mass is not None:
            L.set_mass(ob, mass=mass)
        elif mat:
            L.set_mass(ob, mat, fill=fill)
        if cut:
            ob["cut"] = int(cut)          # 1 = sectioned by CUTAWAY_CUTTER, 2 = by CUTAWAY_CUTTER_DIAGONALS
        return ob

    def both(self, ob):
        """Mirror a right-hand object to the left."""
        return L.mirror_x(ob)

    def diag_pts(self, sx=1):
        """Centres of M4, M5, M6, the focal point and the focuser mounting-face centre (OTA frame, mm)."""
        P = self.P
        C4 = Vector((sx * self.c_ipd, 0.0, P['Z3']))
        C5 = C4 + Vector((0.0, 0.0, -1.0)) * P['L45']
        C6 = C5 + self.D5 * P['L56']
        CF = C6 + self.D6 * P['L6F']
        Q = CF - self.D6 * self.H_FOC
        return C4, C5, C6, CF, Q

    # ==================================================================================
    def build(self, cad):
        objs, man = cad
        self.man = man
        self.handle_z = list(man["handle_z"])
        for sx, tag in ((1, 'L'), (-1, 'R')):
            self.primary(sx, tag)
            self.secondary(sx, tag)
        self.fold_optics()
        self.labels()
        self.dress(objs, man)

    # ---------------------------------------------------------------------------------
    def dress(self, objs, man):
        """Give every imported part of the tube assembly its look, mass and place in the scene."""
        n = 0
        for m in man["parts"]:
            if m["frame"] != "telescope":
                continue
            ob = objs[m["name"]]
            if m["kind"] in ("optic", "context"):        # the optical surfaces are built here from the prescription
                self.cad_ref = getattr(self, "cad_ref", {})
                self.cad_ref[m["name"]] = dict(bbox=m["bbox"], volume=m["volume_mm3"])
                bpy.data.objects.remove(ob, do_unlink=True)
                continue
            apply_look(ob, m)
            cutflag = 1 if ob.name.startswith(CUT1) else (2 if ob.name.startswith(CUT2) else False)
            coll = "OTA.Fasteners" if m["kind"] == "fastener" else ("OTA.Structure" if (m["asm"] in STRUCTURE or ob.name.startswith(("Bridge_Box", "Optics_BackPlate")))
                                                                    else "OTA.Mechanics")
            self.reg(ob, coll, mass=max(m["mass_g"], 0.0) / 1000.0, cut=cutflag)
            n += 1
        objs_shell = objs["Housing_Shell"]
        objs_shell["vent_slots"] = int(man["vent_slots"])
        print(f"[geom] {n} parts of the tube assembly imported from the CAD model (revision {CAD_REV})")

    # ---------------------------------------------------------------------------------
    def primary(self, sx, tag):
        ZB = self.ZB1
        rr = [38.0] + [40.0 + i * (204.5 - 40.0) / 33 for i in range(34)]
        prof = [(39.0, ZB), (38.0, ZB + 1.0)] + [(r, self.sag1(r)) for r in rr] + \
               [(206.0, self.sag1(204.5) - 1.5), (206.0, ZB + 1.5), (204.5, ZB)]
        seg_mat = [0, 0] + [1] * 34 + [0, 0, 0, 0]
        m = L.lathe(f"M1_Primary_{tag}", prof, segs=160, seg_mat=seg_mat, mats=['glass_ground', 'mirror_coat'], sharp=20)
        self.reg(m, "OTA.Optics", 'glass_fs', M=T(sx * self.XA))
        m["optic"] = "M1 paraboloid 406.4 mm f/2.0"
        m["cad_twin"] = f"M1_Mirror_{tag}"

    def secondary(self, sx, tag):
        P = self.P
        z2 = P['z2']
        r_g = P['M2_DIA'] / 2
        ZB2 = z2 - self.sag2(r_g) + P['M2_THICK']
        rr = [4.0 + i * (r_g - 1.2 - 4.0) / 19 for i in range(20)]
        prof = [(0.0, z2)] + [(r, z2 - self.sag2(r)) for r in rr] + [(r_g, z2 - self.sag2(r_g - 1.2) + 1.2), (r_g, ZB2 - 1.0), (r_g - 1.0, ZB2), (0.0, ZB2)]
        seg_mat = [1] * 20 + [0] * 5
        m = L.lathe(f"M2_Secondary_{tag}", prof, segs=128, seg_mat=seg_mat, mats=['glass_ground', 'mirror_coat'], sharp=20)
        self.reg(m, "OTA.Optics", 'glass_fs', M=T(sx * self.XA))
        m["optic"] = "M2 concave prolate ellipsoid, 127 mm clear aperture"
        m["cad_twin"] = f"M2_Mirror_{tag}"

    # ---------------------------------------------------------------------------------
    def fold_optics(self):
        """The four flats of each side, and the labels on the rear faces."""
        P = self.P
        XA, Z3, c = self.XA, P['Z3'], self.c_ipd
        Z0 = self.BR_Z0

        def flat(name, major, minor, thick, M, note, twin):
            m = L.prism(name, ellipse_pts(major / 2, minor / 2, 72), -thick, 0.0, mats=['glass_ground', 'mirror_coat'])
            L.finish(m, bevel=0.4)
            mat_faces(m, lambda cc, n: 1 if n.z > 0.95 else 0)
            self.reg(m, "OTA.Optics", 'glass_fs', M=M)
            m["optic"] = note
            m["cad_twin"] = twin + "_L"
            r = self.both(m)
            r = r if r is not None else bpy.data.objects.get(name[:-1] + "R")
            r["cad_twin"] = twin + "_R"
            return m

        flat("M3_Tertiary_L", P['M3_MAJOR'], P['M3_MINOR'], P['M3_THICK'], basis(Vector((SQ, 0, SQ)), (0, 1, 0), Vector((-SQ, 0, SQ)), (XA, 0, Z3)),
             "M3 flat, 58 x 82 mm, lambda/20", "M3_Mirror")
        flat("M4_Quaternary_L", P['M4_MAJOR'], P['M4_MINOR'], P['M4_THICK'], basis(Vector((-SQ, 0, -SQ)), (0, 1, 0), Vector((SQ, 0, -SQ)), (c, 0, Z3)),
             f"M4 flat, {P['M4_MINOR']:.0f} x {P['M4_MAJOR']:.1f} mm, lambda/20", "M4_Mirror")
        C4, C5, C6, CF, Q = self.diag_pts(1)
        flat("M5_Diagonal_L", P['M5_MAJOR'], P['M5_MINOR'], P['M5_THICK'], basis(self.T5, (-1, 0, 0), self.N5, C5),
             f"M5 flat, {P['M5_MINOR']:.0f} x {P['M5_MAJOR']:.0f} mm, lambda/20, dielectric coating; "
             f"first mirror of the 45 deg diagonal ({P['INC5']:.2f} deg incidence)", "M5_Mirror")
        flat("M6_Diagonal_L", P['M6_MAJOR'], P['M6_MINOR'], P['M6_THICK'], basis(self.T6, (1, 0, 0), self.N6, C6),
             f"M6 flat, {P['M6_MINOR']:.0f} x {P['M6_MAJOR']:.0f} mm, lambda/20, dielectric coating; "
             f"second mirror of the 45 deg diagonal ({P['INC6']:.2f} deg incidence)", "M6_Mirror")
        # labels on the rear faces: optics back plate (8 mm behind the box) and carriage plates (26 mm behind)
        # rev H (DC-001): the user MERGE is the left M3 stage; the right M3 is a factory setting; M5 is locked (no label)
        tx = L.text("Label_Merge_L", "MERGE", 4.2, 0.3, mat='text_dark')
        self.reg(tx, "OTA.Structure", M=basis((-1, 0, 0), (0, 1, 0), (0, 0, -1), (XA, -38.5, Z0 - 8.05)))
        tx = L.text("Label_M3_R", "M3 TILT", 4.2, 0.3, mat='text_dark')
        self.reg(tx, "OTA.Structure", M=basis((-1, 0, 0), (0, 1, 0), (0, 0, -1), (-XA, -38.5, Z0 - 8.05)))
        tx = L.text("Label_IPD", "IPD", 5.0, 0.3, mat='text_dark')
        self.reg(tx, "OTA.Structure", M=basis((-1, 0, 0), (0, 0, -1), (0, -1, 0), (0, -(self.BR_Y + 0.05), -196.0 + 27)))

    # ---------------------------------------------------------------------------------
    def labels(self):
        """Printed logos and labels (not parts)."""
        RH, XA = self.RH, self.XA
        Mt = basis((-1, 0, 0), (0, 0, 1), (0, 1, 0), (0, RH + 0.05, 372))
        tx = L.text("Logo_Top", "GB-16", 46, 0.5, mat='text_dark', spacing=1.08)
        self.reg(tx, "OTA.Structure", cut=True, M=Mt)
        tx2 = L.text("Logo_Top_Sub", f"TWIN GREGORIAN  {self.P['D1']:.0f} / {self.P['EFL']:.0f}  f/{self.P['FNUM']:g}", 11, 0.4,
                     mat='text_copper', spacing=1.12)
        self.reg(tx2, "OTA.Structure", cut=True, M=basis((-1, 0, 0), (0, 0, 1), (0, 1, 0), (0, RH + 0.05, 326)))
        tx = L.text("Logo_Front", "GB-16", 15, 0.4, mat='text_dark', spacing=1.1)
        self.reg(tx, "OTA.Structure", cut=True, M=basis((1, 0, 0), (0, 1, 0), (0, 0, 1), (0, self.logo_front_y, 1153.05)))
        tx["no_mass"] = True
        zc = self.HANDLE_Z
        tx = L.text("Label_Lift_L", "LIFT POINT  80 kg", 5.5, 0.3, mat='text_dark')
        yl = 176.0
        thl = math.asin(yl / RH)
        nl = Vector((cos(thl), sin(thl), 0))
        self.reg(tx, "OTA.Structure", cut=True, M=basis((0, 0, -1), (-sin(thl), cos(thl), 0), nl, (XA + RH * cos(thl) + 0.05, yl, zc)))
        tx["no_mass"] = True
        L.link_copy(tx, "Label_Lift_R", basis((0, 0, 1), (sin(thl), cos(thl), 0), (-cos(thl), sin(thl), 0), (-(XA + RH * cos(thl) + 0.05), yl, zc)))

    # ---------------------------------------------------------------------------------
    def light_path(self):
        """Emissive rays tracing the real optical path (hidden unless the light-path control is on)."""
        P = self.P
        for sx, tag in ((1, 'L'), (-1, 'R')):
            rays = []
            for i, ray in enumerate(P['vis_rays']):
                ring_i, ang_i = i // 8, i % 8
                # meridional fan in the plane of the two optical axes, all four zones: it lies in the default
                # cut plane, so the section reads as a true ray diagram
                if ang_i not in (0, 4):
                    continue
                pts = [(sx * (p[0] + self.XA), p[1], p[2]) for p in ray]
                rays.append(L.pipe("r", pts, 1.6, segs=8, mats=['ray_glow']))
            o = L.join(rays, f"LightPath_{tag}")
            for c in list(o.users_collection):
                c.objects.unlink(o)
            self.C["OTA.LightPath"].objects.link(o)
            o.parent = self.ORG
            o["no_mass"] = True
            o.visible_shadow = False
