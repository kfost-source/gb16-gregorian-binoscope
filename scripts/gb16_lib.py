"""
GB-16 build library: mesh helpers (all dimensions in millimetres), materials, mass properties.
Blender 5.x.  Scene units are metres; MM converts.
"""
import math
from math import sin, cos, pi, radians, sqrt, atan2, hypot

import bpy
import bmesh
from mathutils import Vector, Matrix

MM = 0.001
MAT = {}          # name -> material
COLL = {}         # name -> collection
_SCREW_CACHE = {}


# --------------------------------------------------------------------------------------
# scene / collections / objects
# --------------------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = 'MILLIMETERS'
    return sc


def collection(name, parent=None):
    if name in COLL:
        return COLL[name]
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    COLL[name] = c
    return c


def empty(name, loc=(0, 0, 0), parent=None, coll=None, size=50, kind='PLAIN_AXES'):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = kind
    e.empty_display_size = size * MM
    e.location = Vector(loc) * MM
    (coll or bpy.context.scene.collection).objects.link(e)
    if parent:
        e.parent = parent
    return e


def obj_from_bm(name, bm, mats=None, coll=None, parent=None, loc=(0, 0, 0), rot=None,
                sharp=32.0, smooth=True):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=radians(sharp))
    ob = bpy.data.objects.new(name, me)
    for m in (mats or []):
        me.materials.append(MAT[m] if isinstance(m, str) else m)
    (coll or bpy.context.scene.collection).objects.link(ob)
    if parent:
        ob.parent = parent
    ob.location = Vector(loc) * MM
    if rot is not None:
        ob.rotation_euler = rot
    return ob


def depsgraph_mesh(ob):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    return bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)


def apply_modifiers(ob):
    me = depsgraph_mesh(ob)
    old = ob.data
    ob.modifiers.clear()
    me.name = old.name
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


def finish(ob, bevel=None, segs=2, angle=38.0, wn=True, sharp=32.0):
    """Edge bevel (mm) + weighted normals, baked into the mesh."""
    if bevel:
        md = ob.modifiers.new("bevel", 'BEVEL')
        md.width = bevel * MM
        md.segments = segs
        md.limit_method = 'ANGLE'
        md.angle_limit = radians(angle)
        md.profile = 0.6
        md.miter_outer = 'MITER_ARC'
        md.use_clamp_overlap = True
    if wn:
        md = ob.modifiers.new("wn", 'WEIGHTED_NORMAL')
        md.keep_sharp = True
        md.weight = 60
    apply_modifiers(ob)
    ob.data.shade_smooth()
    ob.data.set_sharp_from_angle(angle=radians(sharp))
    return ob


def boolean(ob, cutters, op='DIFFERENCE', solver='EXACT'):
    """Apply a boolean with one or more cutter objects (consumed)."""
    if not isinstance(cutters, (list, tuple)):
        cutters = [cutters]
    tmp = bpy.data.collections.new("_cut")
    bpy.context.scene.collection.children.link(tmp)
    for c in cutters:
        for uc in list(c.users_collection):
            uc.objects.unlink(c)
        tmp.objects.link(c)
    md = ob.modifiers.new("bool", 'BOOLEAN')
    md.operation = op
    md.operand_type = 'COLLECTION'
    md.collection = tmp
    md.solver = solver
    apply_modifiers(ob)
    for c in cutters:
        me = c.data
        bpy.data.objects.remove(c)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tmp)
    ob.data.shade_smooth()
    ob.data.set_sharp_from_angle(angle=radians(32))
    return ob


def bake_matrix(ob, M):
    """Transform mesh data by M (given in mm translation units already converted by caller)."""
    ob.data.transform(M)
    if M.determinant() < 0:
        ob.data.flip_normals()
    ob.data.update()


def T(x=0, y=0, z=0):
    return Matrix.Translation(Vector((x, y, z)) * MM)


def R(axis, deg):
    return Matrix.Rotation(radians(deg), 4, axis)


def place(ob, M):
    """Set object matrix (parent-relative)."""
    ob.matrix_basis = M
    return ob


def mirror_x(ob, name=None, coll=None):
    """Mirrored copy across the plane x=0 of the parent frame (mesh baked, proper normals)."""
    me = ob.data.copy()
    if name is None:
        if "_L" in ob.name:
            name = ob.name.replace("_L", "_R")
        elif "_R" in ob.name:
            name = ob.name.replace("_R", "_L")
        else:
            name = ob.name + "_mirror"
    cp = bpy.data.objects.new(name, me)
    for c in ([coll] if coll else ob.users_collection):
        c.objects.link(cp)
    cp.parent = ob.parent
    S = Matrix.Scale(-1, 4, Vector((1, 0, 0)))
    # bake: new_local = S * M * v
    M = ob.matrix_basis.copy()
    me.transform(S @ M)
    me.flip_normals()
    cp.matrix_basis = Matrix.Identity(4)
    for k in ob.keys():
        try:
            cp[k] = ob[k]
        except Exception:
            pass
    return cp


def link_copy(ob, name, M, parent=None, coll=None):
    cp = bpy.data.objects.new(name, ob.data)
    for c in ([coll] if coll else ob.users_collection):
        c.objects.link(cp)
    cp.parent = parent if parent is not None else ob.parent
    cp.matrix_basis = M
    for k in ob.keys():
        try:
            cp[k] = ob[k]
        except Exception:
            pass
    return cp


# --------------------------------------------------------------------------------------
# 2D profile utilities
# --------------------------------------------------------------------------------------

def clean_profile(pts, eps=1e-6):
    out = []
    for p in pts:
        if not out or hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append((float(p[0]), float(p[1])))
    if len(out) > 1 and hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


def fillet(pts, r, n=3, only=None, skip=None):
    """Round the corners of a closed polygon. r: radius or list per vertex. n: arc segments."""
    pts = clean_profile(pts)
    N = len(pts)
    out = []
    for i, P in enumerate(pts):
        ri = r[i] if isinstance(r, (list, tuple)) else r
        if (only is not None and i not in only) or (skip is not None and i in skip) or ri <= 0:
            out.append(P)
            continue
        A = pts[i - 1]
        B = pts[(i + 1) % N]
        v1 = Vector((A[0] - P[0], A[1] - P[1]))
        v2 = Vector((B[0] - P[0], B[1] - P[1]))
        l1, l2 = v1.length, v2.length
        if l1 < 1e-9 or l2 < 1e-9:
            out.append(P)
            continue
        v1 /= l1
        v2 /= l2
        d = max(-1.0, min(1.0, v1.dot(v2)))
        phi = math.acos(d)
        if phi > pi - 0.05 or phi < 0.05:
            out.append(P)
            continue
        t = ri / math.tan(phi / 2)
        tmax = 0.45 * min(l1, l2)
        if t > tmax:
            t = tmax
            ri = t * math.tan(phi / 2)
        T1 = Vector(P) + v1 * t
        T2 = Vector(P) + v2 * t
        bis = (v1 + v2).normalized()
        C = Vector(P) + bis * (ri / math.sin(phi / 2))
        a1 = atan2(T1.y - C.y, T1.x - C.x)
        a2 = atan2(T2.y - C.y, T2.x - C.x)
        da = a2 - a1
        while da > pi:
            da -= 2 * pi
        while da < -pi:
            da += 2 * pi
        for k in range(n + 1):
            a = a1 + da * k / n
            out.append((C.x + ri * cos(a), C.y + ri * sin(a)))
    return clean_profile(out)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle_pts(r, n=48, cx=0.0, cy=0.0, a0=0.0):
    return [(cx + r * cos(a0 + 2 * pi * k / n), cy + r * sin(a0 + 2 * pi * k / n)) for k in range(n)]


def obround_pts(half_span, r, n=48):
    """Stadium: two semicircles radius r centred at (+-half_span, 0)."""
    pts = []
    for k in range(n + 1):
        a = -pi / 2 + pi * k / n
        pts.append((half_span + r * cos(a), r * sin(a)))
    for k in range(n + 1):
        a = pi / 2 + pi * k / n
        pts.append((-half_span + r * cos(a), r * sin(a)))
    return pts


# --------------------------------------------------------------------------------------
# solids
# --------------------------------------------------------------------------------------

def lathe(name, profile, segs=96, seg_mat=None, close=True, rmod=None, uv_r=None, **kw):
    """Solid of revolution about local Z. profile = [(r, z), ...] in mm (closed polygon)."""
    profile = clean_profile(profile) if seg_mat is None else [(float(a), float(b)) for a, b in profile]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    n = len(profile)
    rings = []
    for (r, z) in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, z * MM))])
        else:
            ring = []
            for k in range(segs):
                th = 2 * pi * k / segs
                rr = rmod(th, r, z) if rmod else r
                ring.append(bm.verts.new((rr * cos(th) * MM, rr * sin(th) * MM, z * MM)))
            rings.append(ring)
    cum = [0.0]
    for i in range(n):
        r0, z0 = profile[i]
        r1, z1 = profile[(i + 1) % n]
        cum.append(cum[-1] + hypot(r1 - r0, z1 - z0))
    nseg = n if close else n - 1
    for i in range(nseg):
        j = (i + 1) % n
        A, B = rings[i], rings[j]
        if len(A) == 1 and len(B) == 1:
            continue
        ra = uv_r if uv_r else max(profile[i][0], 1e-3)
        rb = uv_r if uv_r else max(profile[j][0], 1e-3)
        mi = seg_mat[i] if seg_mat else 0
        for k in range(segs):
            k2 = (k + 1) % segs
            if len(A) == 1:
                vs = [A[0], B[k], B[k2]]
                uvs = [((k + 0.5) / segs * 2 * pi * rb, cum[i]), (k / segs * 2 * pi * rb, cum[i + 1]),
                       ((k + 1) / segs * 2 * pi * rb, cum[i + 1])]
            elif len(B) == 1:
                vs = [A[k], B[0], A[k2]]
                uvs = [(k / segs * 2 * pi * ra, cum[i]), ((k + 0.5) / segs * 2 * pi * ra, cum[i + 1]),
                       ((k + 1) / segs * 2 * pi * ra, cum[i])]
            else:
                vs = [A[k], B[k], B[k2], A[k2]]
                uvs = [(k / segs * 2 * pi * ra, cum[i]), (k / segs * 2 * pi * rb, cum[i + 1]),
                       ((k + 1) / segs * 2 * pi * rb, cum[i + 1]), ((k + 1) / segs * 2 * pi * ra, cum[i])]
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            f.material_index = mi
            f.smooth = True
            for lp, (uu, vv) in zip(f.loops, uvs):
                lp[uv].uv = (uu * MM, vv * MM)
    return obj_from_bm(name, bm, **kw)


def tube_profile(r_in, r_out, z0, z1, ch=0.0):
    """Hollow cylinder cross-section with optional chamfers."""
    if ch <= 0:
        return [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)]
    return [(r_in + ch, z0), (r_out - ch, z0), (r_out, z0 + ch), (r_out, z1 - ch), (r_out - ch, z1),
            (r_in + ch, z1), (r_in, z1 - ch), (r_in, z0 + ch)]


def cyl_profile(r, z0, z1, ch=0.0):
    if ch <= 0:
        return [(0, z0), (r, z0), (r, z1), (0, z1)]
    return [(0, z0), (r - ch, z0), (r, z0 + ch), (r, z1 - ch), (r - ch, z1), (0, z1)]


def cylinder(name, r, z0, z1, ch=0.5, segs=48, **kw):
    return lathe(name, cyl_profile(r, z0, z1, ch), segs=segs, **kw)


def ring(name, r_in, r_out, z0, z1, ch=0.5, segs=96, **kw):
    return lathe(name, tube_profile(r_in, r_out, z0, z1, ch), segs=segs, **kw)


def prism(name, pts, h0, h1, plane='XY', holes=None, uv_scale=1.0, **kw):
    """Extrude a closed 2D polygon (mm). plane: 'XY' (extrude Z), 'XZ' (extrude Y), 'YZ' (extrude X).
    holes: list of closed polygons cut through (must lie inside the outline)."""
    pts = clean_profile(pts)

    def P(a, b, h):
        if plane == 'XY':
            return (a * MM, b * MM, h * MM)
        if plane == 'XZ':
            return (a * MM, h * MM, b * MM)
        return (h * MM, a * MM, b * MM)

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    loops = [pts] + [clean_profile(h) for h in (holes or [])]
    bot_loops, top_loops = [], []
    ab = {}
    for lp in loops:
        bot = [bm.verts.new(P(a, b, h0)) for a, b in lp]
        top = [bm.verts.new(P(a, b, h1)) for a, b in lp]
        for v, (a, b) in zip(bot, lp):
            ab[v] = (a, b)
        for v, (a, b) in zip(top, lp):
            ab[v] = (a, b)
        bot_loops.append(bot)
        top_loops.append(top)
        n = len(lp)
        s = 0.0
        for i in range(n):
            j = (i + 1) % n
            ds = hypot(lp[j][0] - lp[i][0], lp[j][1] - lp[i][1])
            f = bm.faces.new([bot[i], bot[j], top[j], top[i]])
            for lpv, (uu, vv) in zip(f.loops, [(s, h0), (s + ds, h0), (s + ds, h1), (s, h1)]):
                lpv[uv].uv = (uu * MM * uv_scale, vv * MM * uv_scale)
            s += ds
    side_faces = set(bm.faces)
    if not holes:
        bm.faces.new(bot_loops[0])
        bm.faces.new(top_loops[0])
    else:
        for group in (bot_loops, top_loops):
            edges = []
            for vl in group:
                n = len(vl)
                for i in range(n):
                    e = bm.edges.get((vl[i], vl[(i + 1) % n]))
                    if e is None:
                        e = bm.edges.new((vl[i], vl[(i + 1) % n]))
                    edges.append(e)
            bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    for f in bm.faces:
        if f in side_faces:
            continue
        for lpv in f.loops:
            a, b = ab[lpv.vert]
            lpv[uv].uv = (a * MM * uv_scale, b * MM * uv_scale)
    ob = obj_from_bm(name, bm, **kw)
    return ob


def box(name, sx, sy, sz, r=0.0, n=3, center=(0, 0, 0), **kw):
    """Box with rounded vertical (Z) edges radius r; centred at 'center' (mm)."""
    pts = rect(-sx / 2, -sy / 2, sx / 2, sy / 2)
    if r > 0:
        pts = fillet(pts, r, n)
    ob = prism(name, pts, -sz / 2, sz / 2, **kw)
    ob.data.transform(Matrix.Translation(Vector(center) * MM))
    return ob


def rounded_polyline(points, radius, n=6):
    """3D polyline with rounded interior corners."""
    pts = [Vector(p) for p in points]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        P = pts[i]
        v1 = (pts[i - 1] - P)
        v2 = (pts[i + 1] - P)
        l1, l2 = v1.length, v2.length
        v1.normalize()
        v2.normalize()
        phi = math.acos(max(-1, min(1, v1.dot(v2))))
        if phi > pi - 0.02:
            out.append(P)
            continue
        t = min(radius / math.tan(phi / 2), 0.49 * l1, 0.49 * l2)
        r_eff = t * math.tan(phi / 2)
        T1 = P + v1 * t
        T2 = P + v2 * t
        C = P + (v1 + v2).normalized() * (r_eff / math.sin(phi / 2))
        a = (T1 - C).normalized()
        b = (T2 - C).normalized()
        ang = math.acos(max(-1, min(1, a.dot(b))))
        axis = a.cross(b).normalized()
        for k in range(n + 1):
            q = Matrix.Rotation(ang * k / n, 3, axis) @ a
            out.append(C + q * r_eff)
    out.append(pts[-1])
    return out


def pipe(name, points, radius, segs=20, corner_r=None, caps=True, n_corner=8, **kw):
    """Round bar swept along a 3D polyline (mm)."""
    path = rounded_polyline(points, corner_r, n_corner) if corner_r else [Vector(p) for p in points]
    bm = bmesh.new()
    rings = []
    # parallel transport frame
    t0 = (path[1] - path[0]).normalized()
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    nrm = t0.cross(ref).normalized()
    for i, P in enumerate(path):
        if i == 0:
            t = (path[1] - path[0]).normalized()
        elif i == len(path) - 1:
            t = (path[-1] - path[-2]).normalized()
        else:
            t = ((path[i + 1] - P).normalized() + (P - path[i - 1]).normalized()).normalized()
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bn = t.cross(nrm)
        rings.append([bm.verts.new(((P + (nrm * cos(2 * pi * k / segs) + bn * sin(2 * pi * k / segs)) * radius) * MM))
                      for k in range(segs)])
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    if caps:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    return obj_from_bm(name, bm, **kw)


def join(objs, name=None):
    """Join mesh objects into the first one (bakes transforms relative to first object's parent frame)."""
    base = objs[0]
    bm = bmesh.new()
    mats = []
    for o in objs:
        tmp = o.data.copy()
        tmp.transform(o.matrix_basis)
        if o.matrix_basis.determinant() < 0:
            tmp.flip_normals()
        # material remap
        remap = {}
        for si, m in enumerate(o.data.materials):
            if m not in mats:
                mats.append(m)
            remap[si] = mats.index(m)
        for p in tmp.polygons:
            p.material_index = remap.get(p.material_index, 0)
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name or base.name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=radians(32))
    old = base.data
    base.data = me
    base.matrix_basis = Matrix.Identity(4)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    for o in objs[1:]:
        d = o.data
        bpy.data.objects.remove(o)
        if d.users == 0:
            bpy.data.meshes.remove(d)
    if name:
        base.name = name
    return base


def knob(name, r, h, flutes=18, depth=None, stem_r=None, stem_h=0.0, ch=0.8, top_dish=0.6, segs=None, **kw):
    """Fluted (scalloped) hand knob about Z, base at z=0, optional stem below."""
    depth = depth if depth is not None else r * 0.07
    segs = segs or flutes * 8
    prof = []
    if stem_r and stem_h > 0:
        prof += [(0, -stem_h), (stem_r, -stem_h), (stem_r, 0)]
    else:
        prof += [(0, 0)]
    prof += [(r - ch, 0), (r, ch), (r, h - ch), (r - ch, h), (r * 0.55, h), (r * 0.5, h - top_dish), (0, h - top_dish)]

    def rmod(th, rr, z):
        if rr >= r - ch - 1e-6:
            return rr - depth * (0.5 - 0.5 * cos(flutes * th)) ** 2 * 1.6
        return rr

    return lathe(name, prof, segs=segs, rmod=rmod, **kw)


def knurled_ring_rmod(r_min, n, depth):
    def rmod(th, rr, z):
        if rr >= r_min:
            return rr - depth * (0.5 - 0.5 * cos(n * th))
        return rr
    return rmod


def screw_mesh(d=5.0, head_h=None, head_d=None, kind='SHCS'):
    """Socket-head cap screw head (shank is hidden, only a short stub). Origin at seating plane, +Z out."""
    key = (round(d, 2), kind)
    if key in _SCREW_CACHE:
        return _SCREW_CACHE[key]
    hd = head_d or (1.5 * d if kind == 'SHCS' else 1.9 * d)
    hh = head_h or (d if kind == 'SHCS' else 0.55 * d)
    hexr = (0.8 * d if kind == 'SHCS' else 0.6 * d) / 2 / cos(pi / 6)
    depth = hh * 0.55
    bm = bmesh.new()
    n = 24
    r = hd / 2
    ch = 0.12 * d

    def circ(rad, z):
        return [bm.verts.new((rad * cos(2 * pi * k / n) * MM, rad * sin(2 * pi * k / n) * MM, z * MM)) for k in range(n)]

    if kind == 'SHCS':
        rings = [circ(r, 0), circ(r, hh - ch), circ(r - ch, hh)]
    else:  # button head: domed
        rings = [circ(r, 0), circ(r, hh * 0.25), circ(r * 0.85, hh * 0.75), circ(r * 0.62, hh)]
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(n):
            bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    bm.faces.new(rings[0])
    top = rings[-1]
    hexv = [bm.verts.new((hexr * cos(pi / 6 + pi / 3 * k) * MM, hexr * sin(pi / 6 + pi / 3 * k) * MM, hh * MM)) for k in range(6)]
    hexb = [bm.verts.new((hexr * cos(pi / 6 + pi / 3 * k) * MM, hexr * sin(pi / 6 + pi / 3 * k) * MM, (hh - depth) * MM)) for k in range(6)]
    edges = []
    for k in range(n):
        edges.append(bm.edges.get((top[k], top[(k + 1) % n])) or bm.edges.new((top[k], top[(k + 1) % n])))
    for k in range(6):
        edges.append(bm.edges.new((hexv[k], hexv[(k + 1) % 6])))
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    for k in range(6):
        bm.faces.new([hexv[k], hexv[(k + 1) % 6], hexb[(k + 1) % 6], hexb[k]])
    bm.faces.new(hexb)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"screw_{kind}_M{d:g}")
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=radians(40))
    _SCREW_CACHE[key] = me
    return me


def screws(name, positions, d=5.0, kind='SHCS', mat='steel_black', parent=None, coll=None, mass_each=None):
    """positions: list of 4x4 matrices (parent frame, metres) : screw +Z = outward normal."""
    me = screw_mesh(d, kind=kind)
    if not me.materials:
        me.materials.append(MAT[mat])
    out = []
    for i, M in enumerate(positions):
        ob = bpy.data.objects.new(f"{name}.{i:03d}", me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        if parent:
            ob.parent = parent
        ob.matrix_basis = M
        ob["mass_kg"] = mass_each if mass_each is not None else 7.85e-6 * (pi * (d / 2) ** 2 * d * 3.2)
        ob["fastener"] = True
        out.append(ob)
    return out


def frame_z(p, normal, spin=0.0):
    """Matrix placing local +Z along 'normal' at point p (mm)."""
    nz = Vector(normal).normalized()
    ref = Vector((0, 0, 1)) if abs(nz.z) < 0.95 else Vector((1, 0, 0))
    nx = ref.cross(nz).normalized()
    ny = nz.cross(nx)
    M = Matrix((nx, ny, nz)).transposed().to_4x4()
    M.translation = Vector(p) * MM
    if spin:
        M = M @ Matrix.Rotation(radians(spin), 4, 'Z')
    return M


def text(name, body, size, depth=0.3, mat='text_white', align='CENTER', coll=None, parent=None, spacing=1.0,
         font=None):
    """Text mesh in local XY plane (reads along +X), extruded +-depth/2 along Z. size = cap height approx (mm)."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size * MM * 1.38
    cu.extrude = depth * MM / 2
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    cu.resolution_u = 4
    if font:
        cu.font = font
    tmp = bpy.data.objects.new(name + "_c", cu)
    bpy.context.scene.collection.objects.link(tmp)
    me = depsgraph_mesh(tmp)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    me.name = name
    ob = bpy.data.objects.new(name, me)
    me.materials.append(MAT[mat])
    (coll or bpy.context.scene.collection).objects.link(ob)
    if parent:
        ob.parent = parent
    ob["no_mass"] = True
    return ob


# --------------------------------------------------------------------------------------
# mass properties
# --------------------------------------------------------------------------------------
DENSITY = dict(  # kg / m^3
    alu=2700.0, steel=7850.0, stainless=7900.0, brass=8500.0, glass_fs=2200.0, glass_bk7=2510.0,
    cfrp=1550.0, cf_sandwich=640.0, delrin=1410.0, ptfe=2200.0, rubber=1200.0, abs=1050.0,
    cable=2000.0,   # rev K (Stage 4 P4-INT-70): copper-cored leads [EST]
)


def volume_centroid(me, M=None):
    """Signed volume (m^3) and centroid of a closed mesh (optionally transformed by M)."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol = 0.0
    cx = cy = cz = 0.0
    o = None
    # tetrahedra are taken from a point of the mesh itself and summed in double precision: a small part far from
    # the origin would otherwise lose most of its digits
    for f in bm.faces:
        a, b, d = (v.co for v in f.verts)
        if M is not None:
            a, b, d = M @ a, M @ b, M @ d
        if o is None:
            o = (float(a.x), float(a.y), float(a.z))
        ax, ay, az = a.x - o[0], a.y - o[1], a.z - o[2]
        bx, by, bz = b.x - o[0], b.y - o[1], b.z - o[2]
        dx, dy, dz = d.x - o[0], d.y - o[1], d.z - o[2]
        v = (ax * (by * dz - bz * dy) + ay * (bz * dx - bx * dz) + az * (bx * dy - by * dx)) / 6.0
        vol += v
        cx += (ax + bx + dx) * (v / 4.0)
        cy += (ay + by + dy) * (v / 4.0)
        cz += (az + bz + dz) * (v / 4.0)
    bm.free()
    if abs(vol) < 1e-18:
        return 0.0, Vector((0, 0, 0))
    return abs(vol), Vector((o[0] + cx / vol, o[1] + cy / vol, o[2] + cz / vol))


def set_mass(ob, material=None, mass=None, fill=1.0):
    """Tag an object with its mass. Either a density key + solid fraction, or an explicit mass in kg."""
    if mass is not None:
        ob["mass_kg"] = float(mass)
    else:
        vol, _ = volume_centroid(ob.data)
        ob["mass_kg"] = vol * DENSITY[material] * fill
        ob["material_spec"] = material
    return ob


def mass_report(root_objs, frame_inv=None):
    """Total mass and centre of mass (in the frame given by frame_inv @ world), over objects with mass_kg."""
    bpy.context.view_layer.update()
    total = 0.0
    c = Vector((0, 0, 0))
    rows = []
    for ob in root_objs:
        if ob.type != 'MESH' or "mass_kg" not in ob.keys():
            continue
        m = ob["mass_kg"]
        M = ob.matrix_world if frame_inv is None else frame_inv @ ob.matrix_world
        vol, cen = volume_centroid(ob.data, M)
        if vol <= 0:
            cen = M.translation.copy()
        total += m
        c += cen * m
        rows.append((ob.name, m, cen.copy()))
    return total, (c / total if total else c), rows


# --------------------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------------------
class NT:
    """Tiny node-graph builder."""

    def __init__(self, mat):
        self.mat = mat
        self.nt = mat.node_tree
        self.nodes = self.nt.nodes
        self.links = self.nt.links
        self.out = None
        self.bsdf = None
        for n in self.nodes:
            if n.bl_idname == 'ShaderNodeBsdfPrincipled':
                self.bsdf = n
            if n.bl_idname == 'ShaderNodeOutputMaterial':
                self.out = n

    def node(self, idname, **props):
        n = self.nodes.new(idname)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.links.new(a, b)

    def _feed(self, sock, v):
        if hasattr(v, "is_linked") or hasattr(v, "links"):
            self.links.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, *args, clamp=False):
        n = self.node('ShaderNodeMath', operation=op)
        n.use_clamp = clamp
        for i, a in enumerate(args):
            self._feed(n.inputs[i], a)
        return n.outputs[0]

    def set(self, name, v):
        self._feed(self.bsdf.inputs[name], v)

    def noise(self, vec, scale, detail=2.0, rough=0.5, dims='3D'):
        n = self.node('ShaderNodeTexNoise', noise_dimensions=dims)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        if vec is not None:
            self.links.new(vec, n.inputs['Vector'])
        return n.outputs['Factor']

    def bump(self, height, strength=0.1, distance=0.001, normal=None):
        n = self.node('ShaderNodeBump')
        n.inputs['Strength'].default_value = strength
        n.inputs['Distance'].default_value = distance
        self.links.new(height, n.inputs['Height'])
        if normal is not None:
            self.links.new(normal, n.inputs['Normal'])
        return n.outputs['Normal']

    def ramp(self, fac, stops):
        n = self.node('ShaderNodeValToRGB')
        cr = n.color_ramp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = c if len(c) == 4 else (c[0], c[1], c[2], 1.0)
        self.links.new(fac, n.inputs[0])
        return n.outputs['Color']

    def maprange(self, v, a0, a1, b0, b1):
        n = self.node('ShaderNodeMapRange')
        self.links.new(v, n.inputs[0])
        n.inputs[1].default_value = a0
        n.inputs[2].default_value = a1
        n.inputs[3].default_value = b0
        n.inputs[4].default_value = b1
        return n.outputs[0]

    @property
    def obj_coord(self):
        if not hasattr(self, "_tc"):
            self._tc = self.node('ShaderNodeTexCoord')
        return self._tc.outputs['Object']

    @property
    def uv_coord(self):
        if not hasattr(self, "_tc"):
            self._tc = self.node('ShaderNodeTexCoord')
        return self._tc.outputs['UV']


def new_mat(name, color=(0.8, 0.8, 0.8), metallic=0.0, rough=0.5, **inputs):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = NT(m)
    nt.set('Base Color', (color[0], color[1], color[2], 1.0))
    nt.set('Metallic', metallic)
    nt.set('Roughness', rough)
    for k, v in inputs.items():
        nt.set(k.replace("_", " "), v)
    m.diffuse_color = (color[0], color[1], color[2], 1.0)
    m.metallic = metallic
    m.roughness = rough
    MAT[name] = m
    return nt


def make_materials():
    # ---- optics ----
    new_mat('mirror_coat', (0.955, 0.955, 0.965), 1.0, 0.004)
    nt = new_mat('glass_ground', (0.80, 0.88, 0.86), 0.0, 0.55, IOR=1.46)
    nt.set('Transmission Weight', 0.82)
    nt = new_mat('glass_polished', (0.93, 0.97, 0.96), 0.0, 0.01, IOR=1.46)
    nt.set('Transmission Weight', 1.0)
    nt = new_mat('lens_coated', (1.0, 1.0, 1.0), 0.0, 0.0, IOR=1.6)
    nt.set('Transmission Weight', 1.0)
    nt.set('Thin Film Thickness', 380.0)
    nt.set('Thin Film IOR', 1.38)

    # ---- carbon fibre 2x2 twill under clear coat (UVs in metres) ----
    for name, coat, cr in (('cf_gloss', 1.0, 0.075), ('cf_satin', 0.5, 0.28)):
        nt = new_mat(name, (0.06, 0.06, 0.065), 1.0, 0.38)
        uvn = nt.node('ShaderNodeUVMap')
        uvn.uv_map = "UVMap"
        sep = nt.node('ShaderNodeSeparateXYZ')
        nt.link(uvn.outputs['UV'], sep.inputs[0])
        tow = 0.0021
        u = nt.math('DIVIDE', sep.outputs['X'], tow)
        v = nt.math('DIVIDE', sep.outputs['Y'], tow)
        iu = nt.math('FLOOR', u)
        iv = nt.math('FLOOR', v)
        fu = nt.math('FRACT', u)
        fv = nt.math('FRACT', v)
        dm = nt.math('FLOORED_MODULO', nt.math('SUBTRACT', iu, iv), 4.0)
        warp = nt.math('LESS_THAN', dm, 1.5)            # 1 where the axial tow is on top
        hu = nt.math('SINE', nt.math('MULTIPLY', fu, pi))
        hv = nt.math('SINE', nt.math('MULTIPLY', fv, pi))
        mixh = nt.node('ShaderNodeMix', data_type='FLOAT')
        nt.link(warp, mixh.inputs[0])
        nt.link(hv, mixh.inputs[2])
        nt.link(hu, mixh.inputs[3])
        h = nt.math('POWER', mixh.outputs[0], 0.45)
        nrm = nt.bump(h, strength=0.55, distance=0.00012)
        rot = nt.math('MULTIPLY', warp, 0.25)
        tan = nt.node('ShaderNodeTangent', direction_type='UV_MAP')
        tan.uv_map = "UVMap"
        nt.set('Anisotropic', 0.82)
        nt.set('Anisotropic Rotation', rot)
        nt.link(tan.outputs[0], nt.bsdf.inputs['Tangent'])
        nt.link(nrm, nt.bsdf.inputs['Normal'])
        col = nt.ramp(h, [(0.0, (0.004, 0.004, 0.0045)), (1.0, (0.042, 0.042, 0.046))])
        nt.link(col, nt.bsdf.inputs['Base Color'])
        nt.set('Coat Weight', coat)
        nt.set('Coat Roughness', cr)
        nt.set('Coat IOR', 1.52)

    # ---- metals ----
    def metal(name, color, rough, bump_scale=2600.0, bump_strength=0.035, aniso=0.0, rough_var=0.05):
        nt = new_mat(name, color, 1.0, rough)
        nz = nt.noise(nt.obj_coord, bump_scale, 3.0, 0.6)
        nt.link(nt.bump(nz, strength=bump_strength, distance=0.00005), nt.bsdf.inputs['Normal'])
        nz2 = nt.noise(nt.obj_coord, 9.0, 4.0, 0.6)
        nt.link(nt.maprange(nz2, 0.3, 0.7, rough - rough_var, rough + rough_var), nt.bsdf.inputs['Roughness'])
        if aniso:
            nt.set('Anisotropic', aniso)
        return nt

    metal('alu_black', (0.018, 0.018, 0.020), 0.34)
    metal('alu_black_matte', (0.022, 0.022, 0.024), 0.52, bump_strength=0.06)
    metal('alu_natural', (0.66, 0.67, 0.69), 0.36, bump_strength=0.05)
    metal('alu_machined', (0.74, 0.75, 0.77), 0.22, bump_strength=0.015, aniso=0.55)
    metal('titanium', (0.42, 0.40, 0.38), 0.33, bump_strength=0.04)
    metal('steel', (0.60, 0.61, 0.63), 0.17, bump_strength=0.01, rough_var=0.03)
    metal('steel_black', (0.035, 0.035, 0.038), 0.42, bump_strength=0.03)
    metal('chrome', (0.88, 0.88, 0.90), 0.045, bump_strength=0.0, rough_var=0.01)
    metal('brass', (0.80, 0.58, 0.24), 0.24, bump_strength=0.01)
    metal('copper_anod', (0.78, 0.27, 0.06), 0.27, bump_strength=0.02, rough_var=0.03)
    metal('zinc', (0.55, 0.56, 0.58), 0.38, bump_strength=0.05)

    # ---- paints / polymers ----
    def paint(name, color, rough, peel=0.10, peel_scale=420.0, coat=0.0, grain=0.0):
        nt = new_mat(name, color, 0.0, rough)
        nz = nt.noise(nt.obj_coord, peel_scale, 2.0, 0.5)
        h = nz
        if grain:
            g = nt.noise(nt.obj_coord, 5200.0, 2.0, 0.7)
            h = nt.math('ADD', nz, nt.math('MULTIPLY', g, grain))
        nt.link(nt.bump(h, strength=peel, distance=0.00012), nt.bsdf.inputs['Normal'])
        if coat:
            nt.set('Coat Weight', coat)
            nt.set('Coat Roughness', 0.12)
        return nt

    paint('paint_white', (0.78, 0.775, 0.75), 0.36, peel=0.07, coat=0.25)
    paint('paint_graphite', (0.040, 0.042, 0.046), 0.50, peel=0.16, grain=0.6)
    paint('flat_black', (0.010, 0.010, 0.010), 0.96, peel=0.3, peel_scale=2400.0)
    nt = paint('flocking', (0.006, 0.006, 0.006), 1.0, peel=0.6, peel_scale=5000.0)
    nt.set('Specular IOR Level', 0.1)
    nt = paint('rubber', (0.016, 0.016, 0.017), 0.72, peel=0.35, peel_scale=1800.0)
    nt = paint('rubber_grip', (0.020, 0.020, 0.021), 0.66, peel=0.0)
    # diamond grip texture
    wv1 = nt.node('ShaderNodeTexWave', wave_type='BANDS', bands_direction='DIAGONAL')
    wv1.inputs['Scale'].default_value = 160.0
    nt.link(nt.obj_coord, wv1.inputs['Vector'])
    mp = nt.node('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0.0, 0.0, radians(90))
    nt.link(nt.obj_coord, mp.inputs['Vector'])
    wv2 = nt.node('ShaderNodeTexWave', wave_type='BANDS', bands_direction='DIAGONAL')
    wv2.inputs['Scale'].default_value = 160.0
    nt.link(mp.outputs[0], wv2.inputs['Vector'])
    hh = nt.math('MULTIPLY', wv1.outputs['Factor'], wv2.outputs['Factor'])
    nt.link(nt.bump(hh, strength=0.5, distance=0.0004), nt.bsdf.inputs['Normal'])
    paint('delrin_white', (0.86, 0.86, 0.83), 0.42, peel=0.02)
    paint('delrin_black', (0.022, 0.022, 0.023), 0.40, peel=0.02)
    paint('cut_face', (0.42, 0.010, 0.005), 0.62, peel=0.03)
    paint('text_white', (0.88, 0.88, 0.86), 0.45, peel=0.0)
    nt = paint('text_dark', (0.012, 0.012, 0.013), 0.7, peel=0.0)
    nt.set('Specular IOR Level', 0.25)
    paint('text_copper', (0.75, 0.27, 0.07), 0.40, peel=0.0)
    paint('label_red', (0.70, 0.04, 0.03), 0.40, peel=0.0)
    paint('pcb_green', (0.02, 0.16, 0.06), 0.35, peel=0.0)
    nt = new_mat('ray_glow', (1.0, 0.45, 0.08), 0.0, 0.5)
    nt.set('Emission Color', (1.0, 0.30, 0.03, 1.0))
    nt.set('Emission Strength', 1.5)
    nt = new_mat('led_green', (0.1, 1.0, 0.3), 0.0, 0.4)
    nt.set('Emission Color', (0.1, 1.0, 0.25, 1.0))
    nt.set('Emission Strength', 6.0)
    nt = new_mat('led_red', (1.0, 0.08, 0.04), 0.0, 0.4)          # rev K (Stage 4 P4-INT-60): red status LED and handset screen (R6.6)
    nt.set('Emission Color', (1.0, 0.06, 0.03, 1.0))
    nt.set('Emission Strength', 3.0)
    nt = new_mat('shadow_matte', (0.5, 0.5, 0.5), 0.0, 1.0)
    nt.set('Specular IOR Level', 0.0)
    nt = new_mat('backdrop', (0.105, 0.108, 0.115), 0.0, 0.42)
    nz = nt.noise(nt.obj_coord, 2.2, 5.0, 0.6)
    nt.link(nt.maprange(nz, 0.25, 0.75, 0.38, 0.46), nt.bsdf.inputs['Roughness'])
    return MAT
