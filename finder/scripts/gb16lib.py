# Shared helpers for the GB-16 upgrade build (runs inside freecadcmd).
import FreeCAD as App, Part, json, os, math, re, sys
import numpy as np
V = App.Vector
WORK = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.dirname(WORK)
ORIG = r"originals\GB16_revM.FCStd"  # set to your copy of cad/out/GB16_revM.FCStd
FC2BL = {"Tube_L001": "Tube_L", "Tube_R001": "Tube_R", "Front_Bridge001": "Front_Bridge"}
for _s in "LR":
    for a, b in (("M1_Mirror", "M1_Primary"), ("M2_Mirror", "M2_Secondary"), ("M3_Mirror", "M3_Tertiary"),
                 ("M4_Mirror", "M4_Quaternary"), ("M5_Mirror", "M5_Diagonal"), ("M6_Mirror", "M6_Diagonal")):
        FC2BL["%s_%s" % (a, _s)] = "%s_%s" % (b, _s)
BL2FC = {v: k for k, v in FC2BL.items()}

_doc = None
def orig():
    global _doc
    if _doc is None:
        _doc = App.openDocument(ORIG)
    return _doc

def oshape(name):
    """World-space shape of an original part, by its Blender (final) name."""
    o = orig().getObject(BL2FC.get(name, name))
    if o is None:
        raise KeyError(name)
    return o.Shape.copy()

_bl = None
def bl():
    global _bl
    if _bl is None:
        _bl = json.load(open(os.path.join(SCR, "bl_dump.json")))
        for v in _bl.values():
            for k2, x in list(v["props"].items()):
                if isinstance(x, list) and x and all(isinstance(c, str) for c in x):
                    v["props"][k2] = "".join(x)
    return _bl

def blinfo(name):
    return bl()[name]

# ---------------------------------------------------------------- module output
class Module:
    def __init__(self, name):
        self.name = name
        self.dir = os.path.join(WORK, "mods", name)
        os.makedirs(self.dir, exist_ok=True)
        self.meta = {"parts": {}, "remove": []}
        if "keep" in os.environ.get("GB_ARGS", "").split() and os.path.exists(os.path.join(self.dir, "meta.json")):
            self.meta = json.load(open(os.path.join(self.dir, "meta.json")))      # partial rebuild: keep the rest
        else:
            for f in os.listdir(self.dir):
                os.remove(os.path.join(self.dir, f))

    def put(self, name, shape, like=None, mat=None, parent=None, coll=None, asm=None, props=None, cut=None, defl=None):
        """Store a world-space shape. `like` = existing Blender object to inherit metadata from."""
        src = bl().get(like or name)
        d = {}
        if src is not None:
            d = {"mat": (src.get("mats") or [None])[0], "parent": src["parent"], "coll": src["coll"][0],
                 "props": {k: v for k, v in src["props"].items() if k not in ("mesh_volume_mm3", "mesh_bbox_mm")},
                 "cut": any(m[0] == "BOOLEAN" for m in src["mods"])}
            d["asm"] = d["props"].get("asm")
        if mat: d["mat"] = mat
        if parent: d["parent"] = parent
        if coll: d["coll"] = coll
        if asm: d["asm"] = asm; d.setdefault("props", {})["asm"] = asm
        if cut is not None: d["cut"] = cut
        d.setdefault("props", {})
        if props: d["props"].update(props)
        d["props"]["cad_part"] = name
        for k in ("mat", "parent", "coll", "asm"):
            if not d.get(k):
                raise ValueError("part %s lacks %s" % (name, k))
        if shape.isNull() or not shape.isValid():
            print("WARNING: invalid shape for", name)
        shape.exportBrep(os.path.join(self.dir, name + ".brep"))
        v, t = tessellate(shape, defl)
        np.savez(os.path.join(self.dir, name + ".npz"), v=v, t=t)
        d["nv"], d["nt"] = int(len(v)), int(len(t))
        d["volume"] = shape.Volume
        bb = shape.BoundBox
        d["bbox"] = [bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax]
        d["defl"] = defl
        self.meta["parts"][name] = d
        return d

    def remove(self, name):
        self.meta["remove"].append(name)

    def save(self):
        json.dump(self.meta, open(os.path.join(self.dir, "meta.json"), "w"), indent=1)
        print("module %s: %d parts, %d removed" % (self.name, len(self.meta["parts"]), len(self.meta["remove"])))

# ---------------------------------------------------------------- tessellation
def tessellate(shape, lin=None, ang=12.0):
    """Welded triangle mesh (verts Nx3 float64 in mm, tris Mx3 int32)."""
    import MeshPart
    bb = shape.BoundBox
    if lin is None:
        lin = min(0.25, max(0.02, bb.DiagonalLength * 0.0006))
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=lin, AngularDeflection=math.radians(ang), Relative=False)
    pts, fcs = m.Topology
    v = np.array([(p.x, p.y, p.z) for p in pts], dtype=np.float64).reshape(-1, 3)
    t = np.array(fcs, dtype=np.int32).reshape(-1, 3)
    return v, t

# ---------------------------------------------------------------- frames
def frame_from_axis(origin, zdir, xhint=None):
    """Placement whose Z is zdir, located at origin."""
    z = V(zdir); z.normalize()
    if xhint is None:
        xhint = V(1, 0, 0) if abs(z.x) < 0.9 else V(0, 1, 0)
    x = V(xhint) - z * V(xhint).dot(z); x.normalize()
    y = z.cross(x)
    m = App.Matrix(x.x, y.x, z.x, origin.x, x.y, y.y, z.y, origin.y, x.z, y.z, z.z, origin.z, 0, 0, 0, 1)
    return App.Placement(m)

def main_axis(shape, pick="max"):
    """(point_on_axis, unit_axis, radius) of the largest (or smallest) cylindrical face."""
    best = None
    for f in shape.Faces:
        s = f.Surface
        if type(s).__name__ == "Cylinder":
            key = s.Radius if pick == "max" else -s.Radius
            if best is None or key > best[0]:
                best = (key, V(s.Center), V(s.Axis), s.Radius)
    if best is None:
        raise ValueError("no cylinder face")
    return best[1], best[2], best[3]

def rev_frame(shape, flip_to=None):
    """Analyse a body of revolution: returns (placement, zmin, zmax, rmax, radii) where placement maps a local
    frame (Z = axis, origin on axis at the low end of the part) to world. radii = sorted coaxial cylinder radii."""
    c, a, r = main_axis(shape)
    if flip_to is not None and a.dot(flip_to) < 0:
        a = a * -1
    pl = frame_from_axis(c, a)
    loc = shape.copy(); loc.transformShape(pl.inverse().toMatrix(), True)
    bb = loc.BoundBox
    radii = sorted({round(f.Surface.Radius, 3) for f in shape.Faces if type(f.Surface).__name__ == "Cylinder"
                    and abs(abs(V(f.Surface.Axis).dot(a)) - 1) < 1e-6
                    and (V(f.Surface.Center) - c).cross(a).Length < 1e-3})
    pl2 = frame_from_axis(c + a * bb.ZMin, a)
    return pl2, 0.0, bb.ZLength, r, radii

def place(shape, pl):
    s = shape.copy()
    s.transformShape(pl.toMatrix(), True)
    return s

# ---------------------------------------------------------------- primitives
def cyl(r, h, z0=0.0):
    return Part.makeCylinder(r, h, V(0, 0, z0), V(0, 0, 1))

def tube(ro, ri, h, z0=0.0):
    return cyl(ro, h, z0).cut(cyl(ri, h + 2, z0 - 1))

def revolve(profile_rz, angle=360.0):
    """Solid of revolution about Z from a closed (r, z) polygon."""
    pts = [V(r, 0, z) for r, z in profile_rz]
    w = Part.makePolygon(pts + [pts[0]])
    return Part.Face(w).revolve(V(0, 0, 0), V(0, 0, 1), angle)

def knurl_prism(r_out, depth, n, h, z0=0.0, flat=0.25):
    """Straight-knurl prism: n V-grooves of given depth around radius r_out, with small flats on the crests."""
    pts = []
    da = 2 * math.pi / n
    for i in range(n):
        a0 = i * da
        # crest flat, then root
        pts.append(V(r_out * math.cos(a0 - da * flat / 2), r_out * math.sin(a0 - da * flat / 2), z0))
        pts.append(V(r_out * math.cos(a0 + da * flat / 2), r_out * math.sin(a0 + da * flat / 2), z0))
        am = a0 + da / 2
        pts.append(V((r_out - depth) * math.cos(am), (r_out - depth) * math.sin(am), z0))
    w = Part.makePolygon(pts + [pts[0]])
    return Part.Face(w).extrude(V(0, 0, h))

def knurled_ring(r_out, h, z0=0.0, pitch=1.2, depth=None, chamfer=None, r_in=0.0):
    """Knurled cylinder (straight knurl) with chamfered ends; optional bore."""
    n = max(12, int(round(2 * math.pi * r_out / pitch)))
    if depth is None:
        depth = min(0.45 * (2 * math.pi * r_out / n), 0.6)
    if chamfer is None:
        chamfer = min(depth * 1.6, h * 0.2)
    pr = knurl_prism(r_out, depth, n, h, z0)
    env = revolve([(0, z0), (r_out - chamfer, z0), (r_out + 0.01, z0 + chamfer + 0.01), (r_out + 0.01, z0 + h - chamfer - 0.01),
                   (r_out - chamfer, z0 + h), (0, z0 + h)])
    s = pr.common(env)
    if r_in > 0:
        s = s.cut(cyl(r_in, h + 2, z0 - 1))
    return s

def fluted_prism(r_out, n, flute_r, h, z0=0.0, flute_offset=None):
    """Cylinder with n round scallops (finger flutes) cut into the rim."""
    s = cyl(r_out, h, z0)
    if flute_offset is None:
        flute_offset = r_out + flute_r * 0.45
    cutters = []
    for i in range(n):
        a = 2 * math.pi * i / n
        cutters.append(Part.makeCylinder(flute_r, h + 2, V(flute_offset * math.cos(a), flute_offset * math.sin(a), z0 - 1), V(0, 0, 1)))
    return s.cut(Part.makeCompound(cutters))

def helix_points(r, pitch_fn, z0, z1, n_per_turn=24, phase=0.0):
    """Points of a helix with variable pitch: pitch_fn(z) -> pitch at height z."""
    pts = []
    z, a = z0, phase
    da = 2 * math.pi / n_per_turn
    while z < z1 - 1e-9:
        pts.append(V(r * math.cos(a), r * math.sin(a), z))
        z += pitch_fn(z) / n_per_turn
        a += da
    pts.append(V(r * math.cos(a), r * math.sin(a), z1))
    return pts

def sweep_circle(points, radius, closed=False, tol=None):
    """Solid round wire of given radius along a smooth curve through `points` (list of Vector)."""
    import cablelib
    bs = Part.BSplineCurve()
    bs.interpolate(points)
    L = bs.length()
    n = max(8, int(L / max(0.25 * radius, 0.15)))
    f = bs.FirstParameter
    C = []
    for k in range(n + 1):
        q = bs.value(bs.parameterAtDistance(L * k / n, f))
        C.append((q.x, q.y, q.z))
    return cablelib.tube_solid(np.array(C), radius, M=10)

def sweep_curve(bs, radius, closed=False):
    e = bs.toShape()
    w = Part.Wire([e])
    p0 = bs.value(bs.FirstParameter)
    t0 = bs.tangent(bs.FirstParameter)[0]
    c = Part.Circle(p0, t0, radius)
    prof = Part.Wire([c.toShape()])
    sh = w.makePipeShell([prof], True, False)   # solid, non-Frenet (corrected)
    if not sh.isValid() or sh.Volume < 0:
        sh = w.makePipeShell([prof], True, True)
    if sh.Volume < 0:
        sh.reverse()
    return sh

def coil_spring(r_mean, wire_r, length, n_active, closed=True, z0=0.0):
    """Helical compression spring with closed (dead) end coils."""
    n_dead = 1.0 if closed else 0.0
    d = 2 * wire_r
    span = length - d                      # centreline height
    dead_h = n_dead * d * 1.02
    act_pitch = (span - 2 * dead_h) / n_active
    def pitch(z):
        zz = z - (z0 + wire_r)
        if zz < dead_h or zz > span - dead_h:
            return d * 1.02
        return act_pitch
    pts = helix_points(r_mean, pitch, z0 + wire_r, z0 + wire_r + span, 20)
    return sweep_circle(pts, wire_r)

def wave_spring(r_out, r_in, thick, height, waves=3, turns=1, z0=0.0, n=96):
    """Single-turn wave washer / multi-turn crest-to-crest wave spring (approximated as stacked wave turns)."""
    solids = []
    amp_total = height - thick * turns
    amp = amp_total / turns / 2.0
    for t in range(turns):
        zc = z0 + thick / 2 + amp + t * (2 * amp + thick)
        ph = math.pi * t   # crest-to-crest: alternate phase
        pts_o_b, pts_o_t, pts_i_b, pts_i_t = [], [], [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            z = zc + amp * math.sin(waves * a + ph)
            ca, sa = math.cos(a), math.sin(a)
            pts_o_b.append(V(r_out * ca, r_out * sa, z - thick / 2)); pts_o_t.append(V(r_out * ca, r_out * sa, z + thick / 2))
            pts_i_b.append(V(r_in * ca, r_in * sa, z - thick / 2)); pts_i_t.append(V(r_in * ca, r_in * sa, z + thick / 2))
        def per(pts):
            b = Part.BSplineCurve(); b.interpolate(pts, PeriodicFlag=True); return b.toShape()
        eob, eot, eib, eit = per(pts_o_b), per(pts_o_t), per(pts_i_b), per(pts_i_t)
        top = Part.makeRuledSurface(eot, eit); bot = Part.makeRuledSurface(eob, eib)
        out = Part.makeRuledSurface(eob, eot); inn = Part.makeRuledSurface(eib, eit)
        sh = Part.Shell(top.Faces + bot.Faces + out.Faces + inn.Faces)
        so = Part.Solid(sh)
        if so.Volume < 0:
            so.reverse()
        solids.append(so)
    return solids[0] if len(solids) == 1 else Part.makeCompound(solids)

def bellows_round(r_in, r_out, length, n_pleats, wall=1.2, z0=0.0, cuff=8.0):
    """Round pleated gaiter: zig-zag wall between r_in and r_out with plain cuffs at both ends (solid of revolution)."""
    prof_o, prof_i = [], []
    body = length - 2 * cuff
    pitch = body / n_pleats
    # outer zig-zag
    prof_o.append((r_in + wall, z0)); prof_o.append((r_in + wall, z0 + cuff))
    for i in range(n_pleats):
        zc = z0 + cuff + (i + 0.5) * pitch
        prof_o.append((r_out, zc))
        prof_o.append((r_in + wall, zc + 0.5 * pitch))
    prof_o.append((r_in + wall, z0 + length))
    prof_i.append((r_in, z0 + length)); prof_i.append((r_in, z0 + length - cuff))
    for i in reversed(range(n_pleats)):
        zc = z0 + cuff + (i + 0.5) * pitch
        prof_i.append((r_out - wall * 1.15, zc))
        prof_i.append((r_in, zc - 0.5 * pitch))
    prof_i.append((r_in, z0))
    # remove consecutive duplicates
    prof = []
    for p in prof_o + prof_i:
        if not prof or (abs(prof[-1][0] - p[0]) > 1e-6 or abs(prof[-1][1] - p[1]) > 1e-6):
            prof.append(p)
    return revolve(prof)

def box(lx, ly, lz, center=True, r=0.0, rz_only=True):
    b = Part.makeBox(lx, ly, lz, V(-lx / 2, -ly / 2, 0) if center else V(0, 0, 0))
    if r > 0:
        if rz_only:
            edges = [e for e in b.Edges if abs(e.tangentAt(e.FirstParameter).z) > 0.99]
        else:
            edges = b.Edges
        b = b.makeFillet(r, edges)
    return b

def fuse(shapes):
    s = shapes[0]
    for t in shapes[1:]:
        s = s.fuse(t)
    try:
        s = s.removeSplitter()
    except Exception:
        pass
    return s
