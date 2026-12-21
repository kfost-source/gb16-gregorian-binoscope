"""
gb16_lib.py -- small helpers for building the GB-16 in FreeCAD (Part workbench, no GUI needed).

Two frames are used, both in millimetres:
  telescope frame   x across the instrument, y up (when pointing at the horizon), z along the optical axes toward
                    the sky.  The two optical axes are at x = +235 and x = -235; "L" parts are on the +x side and
                    "R" parts are their mirror images.
  floor frame       Z up, floor at Z = 0, altitude axis along X; used by the mount.
"""
import math
import re

import FreeCAD as App
import Part
from FreeCAD import Vector as V

# g/cm3.  alu_perf: perforated sheet, 40 % solid.  cf_sandwich: 2 x 0.7 mm carbon skins on 2.6 mm foam.
DENSITY = dict(alu=2.70, steel=7.85, stainless=7.9, brass=8.5, bronze=8.8, glass=2.20, delrin=1.41, rubber=1.2,
               ptfe=2.2, cfrp=1.55, cf_sandwich=0.64, alu_perf=1.08, abs=1.05, zinc=7.0, none=0.0,
               cable=2.0,          # rev K (Stage 4 P4-INT-70): leads as copper-cored cable, 2.0 g/cm3 [EST; maker g/m when known]
               label=1.4,          # rev L (P5-SAF-18): polyester label film with acrylic adhesive [EST]
               ferrite=4.8)          # rev K (Stage 4 P4-INT-70): leads as copper-cored cable, 2.0 g/cm3 [EST; maker g/m when known]
COLOR = dict(alu=(0.70, 0.72, 0.75), alu_black=(0.13, 0.13, 0.14), steel=(0.55, 0.57, 0.60), stainless=(0.78, 0.79, 0.80),
             brass=(0.80, 0.66, 0.30), bronze=(0.62, 0.45, 0.25), glass=(0.65, 0.82, 0.90), delrin=(0.93, 0.93, 0.90),
             rubber=(0.08, 0.08, 0.08), copper=(0.82, 0.47, 0.30), beam=(1.0, 0.85, 0.2), context=(0.86, 0.86, 0.84),
             ptfe=(0.95, 0.95, 0.95), cfrp=(0.10, 0.10, 0.11), cf_sandwich=(0.10, 0.10, 0.11), alu_perf=(0.2, 0.2, 0.2),
             abs=(0.12, 0.12, 0.12), zinc=(0.62, 0.64, 0.66), white=(0.93, 0.93, 0.92), graphite=(0.25, 0.26, 0.28),
             cable=(0.08, 0.08, 0.08), label=(0.05, 0.05, 0.05), ferrite=(0.18, 0.18, 0.19))
COPPER = (0.82, 0.47, 0.30)


def density(mat):
    return DENSITY.get(mat.replace("_black", ""), 0.0)


def vec(t):
    return t if isinstance(t, V) else V(float(t[0]), float(t[1]), float(t[2]))


def unit(t):
    v = vec(t)
    n = v.Length
    return V(v.x / n, v.y / n, v.z / n)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(p0, p1, r):
    p0, p1 = vec(p0), vec(p1)
    ax = p1 - p0
    return Part.makeCylinder(r, ax.Length, p0, ax)


def tube(p0, p1, r_out, r_in):
    return cyl(p0, p1, r_out).cut(cyl(vec(p0) - unit(vec(p1) - vec(p0)) * 0.01, vec(p1) + unit(vec(p1) - vec(p0)) * 0.01, r_in))


def cone(p0, p1, r0, r1):
    p0, p1 = vec(p0), vec(p1)
    ax = p1 - p0
    if abs(r0 - r1) < 1e-6:
        return Part.makeCylinder(r0, ax.Length, p0, ax)
    return Part.makeCone(r0, r1, ax.Length, p0, ax)


def sphere(c, r):
    return Part.makeSphere(r, vec(c))


def conic_sag(r, R, K):
    """Sag of a conic of revolution, vertex radius R, conic constant K (K = 0 sphere, -1 paraboloid, -1 < K < 0 prolate ellipsoid)."""
    c = 1.0 / R
    return c * r * r / (1.0 + math.sqrt(1.0 - (1.0 + K) * c * c * r * r))


def conic_cutter(vertex, axis, R, K, r_max, depth=200.0, n=200):
    """rev K (Stage 4 P4-INT-20): the solid on the concave side of the conic surface of revolution through 'vertex' whose axis points
    along 'axis' toward the centre of curvature, for r <= r_max, up to 'depth' from the vertex: cut it from a blank to make a true
    paraboloid / ellipsoid mirror face (the sag curve is a 200-point B-spline interpolation, error << 1 nm)."""
    o, a = vec(vertex), unit(axis)
    pts = [V(r_max * i / (n - 1), 0, conic_sag(r_max * i / (n - 1), R, K)) for i in range(n)]
    bs = Part.BSplineCurve()
    bs.interpolate(pts)
    top = V(0, 0, depth)
    w = Part.Wire([bs.toShape(), Part.makeLine(pts[-1], V(r_max, 0, depth)), Part.makeLine(V(r_max, 0, depth), top), Part.makeLine(top, pts[0])])
    s = Part.Face(w).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    return place(Part.Solid(Part.Shell(s.Faces)) if s.ShapeType != "Solid" else s, frame(o, a))


def torus(c, axis, R, r):
    return Part.makeTorus(R, r, vec(c), unit(axis))


def hexprism(p0, p1, across_flats):
    """Hexagonal prism from p0 to p1; across_flats is the wrench size."""
    p0, p1 = vec(p0), vec(p1)
    n = unit(p1 - p0)
    a = n.cross(V(1, 0, 0)) if abs(n.x) < 0.9 else n.cross(V(0, 1, 0))
    a = unit(a)
    b = n.cross(a)
    rc = across_flats / 2 / math.cos(math.radians(30))
    pts = [p0 + a * (rc * math.cos(math.radians(60 * k))) + b * (rc * math.sin(math.radians(60 * k))) for k in range(6)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(p1 - p0)


# ------------------------------------------------------------------------------------------------------------
# profiles with true arcs at rounded corners
# ------------------------------------------------------------------------------------------------------------
def wire2d(pts, r=0.0, to3d=None):
    """Closed wire through 2D points.  r: corner radius, one value or one per point (0 = sharp corner).
    Rounded corners are true arcs.  A radius is cut down to half of the shorter adjacent side."""
    to3d = to3d or (lambda u, v: V(u, v, 0.0))
    n = len(pts)
    rr = list(r) if isinstance(r, (list, tuple)) else [float(r)] * n
    cor = []
    for i in range(n):
        px, py = pts[i]
        ax, ay = pts[i - 1]
        bx, by = pts[(i + 1) % n]
        la, lb = math.hypot(ax - px, ay - py), math.hypot(bx - px, by - py)
        if rr[i] <= 1e-9 or la < 1e-9 or lb < 1e-9:
            cor.append(((px, py), None, (px, py)))
            continue
        u1, u2 = ((ax - px) / la, (ay - py) / la), ((bx - px) / lb, (by - py) / lb)
        ang = math.acos(max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1])))
        if ang > math.pi - 1e-4 or ang < 1e-4:
            cor.append(((px, py), None, (px, py)))
            continue
        d = min(rr[i] / math.tan(ang / 2), la / 2, lb / 2)
        re = d * math.tan(ang / 2)
        bl = math.hypot(u1[0] + u2[0], u1[1] + u2[1])
        bis = ((u1[0] + u2[0]) / bl, (u1[1] + u2[1]) / bl)
        cd = re / math.sin(ang / 2)
        mid = (px + bis[0] * (cd - re), py + bis[1] * (cd - re))
        cor.append(((px + u1[0] * d, py + u1[1] * d), mid, (px + u2[0] * d, py + u2[1] * d)))
    edges = []
    for i in range(n):
        t1, mid, t2 = cor[i]
        if mid is not None:
            edges.append(Part.Arc(to3d(*t1), to3d(*mid), to3d(*t2)).toShape())
        nx = cor[(i + 1) % n][0]
        if math.hypot(nx[0] - t2[0], nx[1] - t2[1]) > 1e-6:
            edges.append(Part.makeLine(to3d(*t2), to3d(*nx)))
    return Part.Wire(edges)


def _prism(pts, r, to3d, ext, holes=()):
    f = Part.Face(wire2d(pts, r, to3d))
    for h in holes:
        f = f.cut(Part.Face(wire2d(h[0], h[1] if len(h) > 1 else 0.0, to3d)))
    return f.extrude(vec(ext))


def prism_yz(pts, x0, x1, r=0.0, holes=()):
    """Polygon given as (y, z) points, extruded from x0 to x1."""
    return _prism(pts, r, lambda y, z: V(x0, y, z), (x1 - x0, 0, 0), holes)


def prism_xz(pts, y0, y1, r=0.0, holes=()):
    return _prism(pts, r, lambda x, z: V(x, y0, z), (0, y1 - y0, 0), holes)


def prism_xy(pts, z0, z1, r=0.0, holes=()):
    return _prism(pts, r, lambda x, y: V(x, y, z0), (0, 0, z1 - z0), holes)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def obround(half_span, r, z0, z1):
    """Stadium: two half circles of radius r centred at x = +-half_span, joined by straight sides; from z0 to z1."""
    return prism_xy(rect(-half_span - r, -r, half_span + r, r), z0, z1, r=r)


def lathe(profile, r=0.0, M=None):
    """Solid of revolution about the local z axis.  profile: closed polygon of (radius, z) points; r as in wire2d.
    M: placement matrix of the local frame (default: z axis through the origin)."""
    s = Part.Face(wire2d(profile, r, lambda a, b: V(a, 0.0, b))).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    return place(s, M) if M is not None else s


def frame(origin, z, x=None):
    """Placement matrix: local z along 'z', local x along 'x' (made perpendicular), origin at 'origin'."""
    o, zz = vec(origin), unit(z)
    if x is None:
        x = V(1, 0, 0) if abs(zz.x) < 0.9 else V(0, 1, 0)
    xx = vec(x)
    xx = unit(xx - zz * xx.dot(zz))
    yy = zz.cross(xx)
    m = App.Matrix()
    m.A11, m.A21, m.A31 = xx.x, xx.y, xx.z
    m.A12, m.A22, m.A32 = yy.x, yy.y, yy.z
    m.A13, m.A23, m.A33 = zz.x, zz.y, zz.z
    m.A14, m.A24, m.A34 = o.x, o.y, o.z
    return m


def rot_z(deg, origin=(0, 0, 0)):
    m = App.Matrix()
    m.rotateZ(math.radians(deg))
    o = vec(origin)
    t0, t1 = App.Matrix(), App.Matrix()
    t0.move(o * -1.0)
    t1.move(o)
    return t1.multiply(m.multiply(t0))


def rot_x(deg):
    m = App.Matrix()
    m.rotateX(math.radians(deg))
    return m


def shift(d):
    m = App.Matrix()
    m.move(vec(d))
    return m


def pipe(points, radius, corner_r=0.0, wall=None):
    """Round bar (or tube, if wall is given) along a polyline with rounded corners."""
    P = [vec(p) for p in points]
    edges = []
    cur = P[0]
    for i in range(1, len(P) - 1):
        a, p, b = P[i - 1], P[i], P[i + 1]
        u1, u2 = unit(a - p), unit(b - p)
        ang = math.acos(max(-1.0, min(1.0, u1.dot(u2))))
        if corner_r <= 1e-9 or ang > math.pi - 1e-4:
            edges.append(Part.makeLine(cur, p))
            cur = p
            continue
        d = min(corner_r / math.tan(ang / 2), (a - p).Length / 2, (b - p).Length / 2)
        re = d * math.tan(ang / 2)
        bis = unit(u1 + u2)
        cd = re / math.sin(ang / 2)
        t1, t2, mid = p + u1 * d, p + u2 * d, p + bis * (cd - re)
        if (t1 - cur).Length > 1e-6:
            edges.append(Part.makeLine(cur, t1))
        edges.append(Part.Arc(t1, mid, t2).toShape())
        cur = t2
    edges.append(Part.makeLine(cur, P[-1]))
    path = Part.Wire(edges)
    d0 = unit(P[1] - P[0])

    def sweep(rad):
        c = Part.Wire(Part.makeCircle(rad, P[0], d0))
        return path.makePipeShell([c], True, True)
    s = sweep(radius)
    return s.cut(sweep(radius - wall)) if wall else s


def mframe(C, T, N):
    """Placement matrix of a mirror-type local frame: local x = T (long axis), local z = N (surface normal),
    local y = N x T.  Origin at C (the centre of the reflecting surface)."""
    C, T, N = vec(C), unit(T), unit(N)
    Y = N.cross(T)
    m = App.Matrix()
    m.A11, m.A21, m.A31 = T.x, T.y, T.z
    m.A12, m.A22, m.A32 = Y.x, Y.y, Y.z
    m.A13, m.A23, m.A33 = N.x, N.y, N.z
    m.A14, m.A24, m.A34 = C.x, C.y, C.z
    return m


def place(shape, m):
    s = shape.copy()
    s.transformShape(m)
    return s


def lpt(m, u, v, w):
    """Point given in a local frame -> telescope frame."""
    return m.multVec(V(u, v, w))


def ldir(m, u, v, w):
    return V(m.A11 * u + m.A12 * v + m.A13 * w, m.A21 * u + m.A22 * v + m.A23 * w, m.A31 * u + m.A32 * v + m.A33 * w)


def ellipse_plate(a, b, w0, w1):
    """Elliptical plate in local coordinates: semi-axes a (local x) >= b (local y), from w0 to w1 along local z."""
    if b > a:
        raise ValueError("major axis must be along local x")
    e = Part.Ellipse(V(0, 0, w0), a, b) if abs(a - b) > 1e-9 else Part.Circle(V(0, 0, w0), V(0, 0, 1), a)
    return Part.Face(Part.Wire(e.toShape())).extrude(V(0, 0, w1 - w0))


def lbox(u0, u1, v0, v1, w0, w1):
    return box(u0, u1, v0, v1, w0, w1)


def fuse(shapes):
    s = shapes[0]
    for t in shapes[1:]:
        s = s.fuse(t)
    try:
        s = s.removeSplitter()
    except Exception:
        pass
    return s


def cut(shape, tools):
    for t in tools:
        shape = shape.cut(t)
    return shape


def compound(shapes):
    return Part.makeCompound(list(shapes))


def mirror_x(shape):
    return shape.mirror(V(0, 0, 0), V(1, 0, 0))


def moved(shape, d):
    s = shape.copy()
    s.translate(vec(d))
    return s


def volume(shape):
    return shape.Volume


def com(shape):
    sols = shape.Solids
    if not sols:
        return V(0, 0, 0)
    tot = sum(s.Volume for s in sols)
    c = V(0, 0, 0)
    for s in sols:
        c = c + s.CenterOfMass * (s.Volume / tot)
    return c


def line_in(shape, p0, p1):
    """Parameters (mm from p0) at which the straight line p0 -> p1 is inside the solid: list of (start, end)."""
    p0, p1 = vec(p0), vec(p1)
    n = unit(p1 - p0)
    try:
        c = Part.makeLine(p0, p1).common(shape)
    except Exception:
        return []
    out = []
    for e in c.Edges:
        t = sorted((v.Point - p0).dot(n) for v in e.Vertexes)
        if len(t) == 2 and t[1] - t[0] > 1e-6:
            out.append((t[0], t[1]))
    out.sort()
    merged = []
    for a, b in out:
        if merged and a - merged[-1][1] < 1e-4:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged


# ------------------------------------------------------------------------------------------------------------
class Part_:
    def __init__(self, name, shape, group, mat="alu", kind="part", std="", color=None, note="", asm="", look="", mass_g=None,
                 unit=""):
        self.name, self.shape, self.group, self.mat, self.kind = name, shape, group, mat, kind
        self.std, self.note, self.asm, self.look, self.unit = std, note, asm, look, unit
        self.color = color or COLOR.get(mat, (0.7, 0.7, 0.7))
        self.mass_override = mass_g
        self.meta = None                    # set for threaded fasteners (see gb16_fasteners)
        self.fit = []                       # names of the parts this one sits in (a hole of its own shape is cut there)

    def mass_g(self):
        if self.mass_override is not None:
            return float(self.mass_override)
        return self.shape.Volume * density(self.mat) / 1000.0 + self.finish_g()

    def finish_g(self):
        """rev K (Stage 4 P4-INT-72): powder coat (70 um, 1.5 g/cm3) on half the face area of painted parts and flocking (120 g/m2) on half
        the face area of flocked parts [EST; replace with the finisher's coating weights, HUMAN].  Only for parts whose mass comes from
        their volume (an assigned mass already includes its finish)."""
        if not re.search("paint_white|paint_graphite|flat_black|flocking", self.look or ""):
            return 0.0
        if getattr(self, "_area_for", None) is not self.shape:
            self._area_for, self._area = self.shape, self.shape.Area
        a = self._area
        return ((0.5 * a * 0.070 * 1.5 / 1000.0 if re.search("paint_white|paint_graphite|flat_black", self.look) else 0.0)
                + (0.5 * a * 120e-6 if "flocking" in self.look else 0.0))


# which frames can hold a hole for a part of another group: (group of the part that needs the hole, group of the host)
_MIRROR_BOTH = {("fixedL", "fixed"), ("fixed", "fixedL")}
_SAME = {("car", "carL"), ("carL", "car"), ("car", "carR"), ("carR", "car"), ("foc", "car")}


class Assembly:
    """A flat list of named parts.  group tells how a part moves and in which frame it is defined:
       telescope frame   'fixed'   bolted to the tube assembly, one of a kind
                         'fixedL'  fixed, built for the L side, mirrored for R
                         'car'     eye-spacing carriage (built for the L side at the nominal eye spacing, mirrored for R)
                         'foc'     focuser drawtube and eyepiece: carriage motion plus focus travel
                         'carL', 'carR'  parts of one carriage only
       floor frame       'az'      turns with the fork about the azimuth axis
                         'base'    stands on the floor
       kind: 'part' | 'fastener' | 'bought' | 'optic' | 'soft' | 'context'
       Every part must be tied to another by a joint (screwed, welded, bonded, pressed, ...): see joint()."""

    def __init__(self):
        self.parts = []
        self.joints = []
        self.asm = ""
        self._by_name = {}

    def add(self, name, shape, group, mat="alu", kind="part", std="", color=None, note="", look="", mass_g=None, unit="", fit=None,
            asm=None, fit_tool=None):
        if not shape.isValid():
            try:
                shape.fix(0.01, 0.01, 0.01)
            except Exception:
                pass
        if name in self._by_name:
            raise ValueError("duplicate part name " + name)
        p = Part_(name, shape, group, mat, kind, std, color, note, asm if asm is not None else self.asm, look, mass_g, unit)
        self.parts.append(p)
        self._by_name[name] = p
        for h in (fit or []):
            self.fit(name, h, "pressed", tool=fit_tool)
        return p

    def get(self, name):
        return self._by_name[name]

    def has(self, name):
        return name in self._by_name

    def cut(self, host, tool, src_group=None):
        """Cut 'tool' out of the part called 'host'.  src_group: group of the part the hole is for; a hole for a
        left-hand part in a one-of-a-kind host is cut on both sides."""
        h = self.get(host) if isinstance(host, str) else host
        sg = src_group or h.group
        if (sg, h.group) == ("carR", "car"):                 # the right-hand carriage is the mirror image of the one defined
            h.shape = h.shape.cut(mirror_x(tool))
            return h
        h.shape = h.shape.cut(tool)
        if (sg, h.group) in _MIRROR_BOTH:
            h.shape = h.shape.cut(mirror_x(tool))
        elif sg != h.group and (sg, h.group) not in _SAME:
            raise ValueError(f"a hole for a '{sg}' part cannot be cut in the '{h.group}' part {h.name}")
        if h.shape.ShapeType == "Compound" and len(h.shape.Solids) == 1:
            h.shape = h.shape.Solids[0]                  # rev L: keep the part a flat solid (nested compounds overflowed the stack when moved)
        return h

    def fit(self, name, host, kind="fitted", note="", tool=None):
        """The part sits in a hole of its own shape in the host (pressed, glued or sliding fit).
        tool: the hole, where it is not simply the shape of the part (a bush needs a plain bore, not a ring-shaped one)."""
        p = self.get(name)
        self.cut(host, tool if tool is not None else p.shape, p.group)
        p.fit.append(host)
        self.joint(kind, name, host, note)

    def joint(self, kind, a, b, note="", gap=0.02):
        """Record what holds a to b.  kind: screwed | welded | bonded | pressed | fitted | clamped | seated | hinge |
        slide | bearing | thread | spring | bought (parts of one bought unit).  gap: largest distance allowed between them."""
        self.joints.append(dict(kind=kind, a=a, b=b, note=note, gap=gap))


# ------------------------------------------------------------------------------------------------------------
LABEL_STD = ("Product label, 0.2 mm polyester or polycarbonate film, UV- and dew-resistant, permanent acrylic adhesive, -20 to +60 C, matt black "
             "with red text (>= 620 nm); sun warnings yellow/black triangle with black text [ASSUME material, HUMAN supplier; text: "
             "dvp/stage5/safety/labels/LABELS.md, final wording by a technical author, HUMAN]")


def label_on(A, name, host, group, target, w, h, up, text, std=LABEL_STD, t=0.2, off=0.05):
    """rev L (P5-SAF-18): a thin flat label (w x h x t mm) on the face of 'host' nearest to the point 'target' (in the host's own frame),
    tangent to that face and off its surface by 'off' (so it touches nothing else and does not overlap the host); 'up' is a direction
    in the face along which the h side lies.  Registers a bonded joint to the host.  Returns the part."""
    hp = A.get(host)
    shp = hp.shape
    tv = V(*target) if not isinstance(target, App.Vector) else target
    best = None
    for f in shp.Faces:
        try:
            d, pts, _ = f.distToShape(Part.Vertex(tv))
        except Exception:
            continue
        if best is None or d < best[0]:
            best = (d, f, pts[0][0])
    d, f, p = best
    u_, v_ = f.Surface.parameter(p)
    n = f.normalAt(u_, v_)
    n.normalize()
    if shp.isInside(p + n * 0.3, 1e-4, True):
        n = n * -1.0
    upv = V(*up)
    upv = upv - n * upv.dot(n)
    if upv.Length < 0.2:
        upv = V(0, 1, 0) - n * n.y if abs(n.y) < 0.9 else V(1, 0, 0) - n * n.x
    upv.normalize()
    xv = upv.cross(n)
    xv.normalize()
    M = App.Matrix(xv.x, upv.x, n.x, 0, xv.y, upv.y, n.y, 0, xv.z, upv.z, n.z, 0, 0, 0, 0, 1)
    M.move(p + n * off)
    lab = place(box(-w / 2, w / 2, -h / 2, h / 2, 0.0, t), M)
    part = A.add(name, lab, group, "label", "bought", std=std, look="flat_black", note=f"rev L (P5-SAF-18): {text}")
    A.joint("bonded", name, host, "self-adhesive label (modelled 0.05 mm off the face)", gap=off + 0.05)
    part.label_at = (p, n)
    return part
