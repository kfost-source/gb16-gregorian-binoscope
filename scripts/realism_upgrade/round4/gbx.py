"""Helpers for the GB-16 realism upgrade (freecadcmd). Shapes are handled in their container's frame
(GB16_Mount / AZ_Axis / OTA_Origin), exactly as Part::Feature.Shape stores them in the model file."""
import FreeCAD as App, Part, json, os, math
import numpy as np
V = App.Vector
W = os.path.dirname(os.path.abspath(__file__))
EXT = os.path.join(W, os.environ.get("GB_EXT", "ext"))
IDX = json.load(open(os.path.join(EXT, "index.json")))

def shp(name):
    s = Part.Shape(); s.importBrep(os.path.join(EXT, name + ".brep")); return s

def cont_of(name):
    return IDX["parts"][name]["cont"]

def G(cont):
    """global placement matrix of a container"""
    m = App.Matrix(*IDX["containers"][cont]); return m

def to_global(s, cont):
    s = s.copy(); s.transformShape(G(cont), True); return s

def to_local(s, cont):
    s = s.copy(); s.transformShape(G(cont).inverse(), True); return s

def xform(s, src, dst):
    """move a shape from container src's frame into container dst's frame"""
    if src == dst: return s.copy()
    s = s.copy(); s.transformShape(G(dst).inverse().multiply(G(src)), True); return s

def tessellate(shape, lin=None, ang=10.0):
    import MeshPart
    bb = shape.BoundBox
    if lin is None:
        lin = min(0.2, max(0.01, bb.DiagonalLength * 0.0005))
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=lin, AngularDeflection=math.radians(ang), Relative=False)
    pts, fcs = m.Topology
    v = np.array([(p.x, p.y, p.z) for p in pts], dtype=np.float64).reshape(-1, 3)
    t = np.array(fcs, dtype=np.int32).reshape(-1, 3)
    return v, t

class Module:
    def __init__(self, name):
        self.name = name
        self.dir = os.path.join(W, "mods", name)
        os.makedirs(self.dir, exist_ok=True)
        for f in os.listdir(self.dir):
            os.remove(os.path.join(self.dir, f))
        self.meta = {"parts": {}, "remove": []}

    def put(self, name, shape, like=None, mat=None, note=None, mass=None, group=None, cont=None, lin=None, ang=10.0, extra=None):
        """shape in the frame of container `cont` (default: that of `like` or of the existing part)."""
        src = IDX["parts"].get(like or name)
        d = {}
        if src:
            d = {"cont": src["cont"], "group": src["group"], "props": dict(src["props"])}
        d.setdefault("props", {})
        if cont: d["cont"] = cont
        if group: d["group"] = group
        if mat: d["props"]["Material"] = mat
        if note is not None: d["props"]["Note"] = note
        if mass is not None: d["props"]["Mass_kg"] = float(mass)
        if extra: d["props"].update(extra)
        d["new"] = name not in IDX["parts"]
        d["same_mat"] = bool(not d["new"] and mat is None)
        d["like"] = like if (like and like in IDX["parts"]) else (name if name in IDX["parts"] else None)
        for k in ("cont", "group"):
            if not d.get(k): raise ValueError("%s lacks %s" % (name, k))
        if not d["props"].get("Material"): raise ValueError("%s lacks material" % name)
        if shape.isNull() or not shape.isValid():
            print("WARNING: invalid shape for", name)
        shape.exportBrep(os.path.join(self.dir, name + ".brep"))
        v, t = tessellate(shape, lin, ang)
        np.savez(os.path.join(self.dir, name + ".npz"), v=v, t=t)
        d["nv"], d["nt"] = int(len(v)), int(len(t))
        d["volume"] = shape.Volume
        d["nsolids"] = len(shape.Solids)
        self.meta["parts"][name] = d
        print("  put %-34s solids=%d vol=%10.1f tris=%d" % (name, len(shape.Solids), shape.Volume, len(t)))
        return d

    def container(self, name, m):
        self.meta.setdefault("containers", {})[name] = list(m.A)

    def remove(self, name):
        self.meta["remove"].append(name)

    def save(self):
        json.dump(self.meta, open(os.path.join(self.dir, "meta.json"), "w"), indent=1)
        print("module %s: %d parts, %d removed" % (self.name, len(self.meta["parts"]), len(self.meta["remove"])))

# ------------------------------------------------------------ frames and primitives
def frame(origin, zdir, xhint=None):
    z = V(zdir); z.normalize()
    if xhint is None:
        xhint = V(1, 0, 0) if abs(z.x) < 0.9 else V(0, 1, 0)
    x = V(xhint) - z * V(xhint).dot(z); x.normalize()
    y = z.cross(x)
    return App.Matrix(x.x, y.x, z.x, origin.x, x.y, y.y, z.y, origin.y, x.z, y.z, z.z, origin.z, 0, 0, 0, 1)

def place(s, M):
    s = s.copy(); s.transformShape(M, True); return s

def cyl(r, h, z0=0.0):
    return Part.makeCylinder(r, h, V(0, 0, z0), V(0, 0, 1))

def revolve(profile_rz, angle=360.0):
    pts = [V(r, 0, z) for r, z in profile_rz]
    w = Part.makePolygon(pts + [pts[0]])
    return Part.Face(w).revolve(V(0, 0, 0), V(0, 0, 1), angle)

def poly_face(pts2d, z=0.0):
    pts = [V(x, y, z) for x, y in pts2d]
    return Part.Face(Part.makePolygon(pts + [pts[0]]))

def rounded_rect_wire(w, h, r, z=0.0, n=8):
    """closed wire of a w x h rectangle with corner radius r, centred on the origin, in the XY plane"""
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3)
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        pts.append((cx, cy, a0))
    edges = []
    corners = []
    for cx, cy, a0 in pts:
        c = Part.makeCircle(r, V(cx, cy, z), V(0, 0, 1), a0, a0 + 90)
        corners.append(c)
    for i in range(4):
        a = corners[i]; b = corners[(i + 1) % 4]
        edges.append(a)
        edges.append(Part.makeLine(a.Vertexes[-1].Point, b.Vertexes[0].Point))
    return Part.Wire(edges)

def fuse(shapes):
    s = shapes[0]
    if len(shapes) > 1:
        s = s.multiFuse(shapes[1:])
    try:
        s = s.removeSplitter()
    except Exception:
        pass
    return s
