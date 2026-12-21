import FreeCAD as App, Part, math
from gbx import *

def axis_info(s, radius, tol=0.01):
    """axis point c, unit axis a, and the parameter range along a of the cylinder face of given radius and of the whole shape"""
    for f in s.Faces:
        su = f.Surface
        if type(su).__name__ == "Cylinder" and abs(su.Radius - radius) < tol:
            c, a = V(su.Center), V(su.Axis); a.normalize()
            ts = [(v.Point - c).dot(a) for v in f.Vertexes]
            if not ts:
                ts = [(f.valueAt(*uv) - c).dot(a) for uv in ((f.ParameterRange[0], f.ParameterRange[2]), (f.ParameterRange[1], f.ParameterRange[3]))]
            ta = [(v.Point - c).dot(a) for v in s.Vertexes]
            return c, a, (min(ts), max(ts)), (min(ta), max(ta))
    raise ValueError("no cylinder r=%g" % radius)

# ---------------------------------------------------------------- worm
def worm_thread(m, rp, starts, z0, z1, alpha=20.0, rf=None, ra=None):
    """right-hand worm: core + ZA thread (straight-sided axial profile), thread ends chamfered; local frame z = axis"""
    p = math.pi * m; lead = p * starts
    ra = ra or rp + m
    rf = rf or rp - 1.25 * m
    ta = math.tan(math.radians(alpha))
    hw = lambda r: p / 4 - (r - rp) * ta
    rin = rf - 0.4
    prof = [V(rin, 0, -hw(rin)), V(ra, 0, -hw(ra)), V(ra, 0, hw(ra)), V(rin, 0, hw(rin))]
    w = Part.makePolygon(prof + [prof[0]])
    h = (z1 - z0) + 2 * lead
    threads = []
    for k in range(starts):
        hel = Part.makeHelix(lead, h, rp, 0.0, False)
        hel.translate(V(0, 0, z0 - lead))
        pw = w.copy(); pw.translate(V(0, 0, z0 - lead))
        pw.rotate(V(0, 0, 0), V(0, 0, 1), 360.0 * k / starts)
        hel.rotate(V(0, 0, 0), V(0, 0, 1), 360.0 * k / starts)
        sw = Part.Wire(hel).makePipeShell([pw], True, True)
        if sw.Volume < 0: sw.reverse()
        threads.append(sw)
    ch = ra - rf
    env = revolve([(0, z0), (rf, z0), (ra + 0.01, z0 + ch), (ra + 0.01, z1 - ch), (rf, z1), (0, z1)])
    th = threads[0] if len(threads) == 1 else threads[0].fuse(threads[1:])
    th = th.common(env)
    core = cyl(rf, z1 - z0, z0)
    return core.fuse(th).removeSplitter(), dict(lead=lead, ra=ra, rf=rf)

# ---------------------------------------------------------------- involute wheel
def inv(a): return math.tan(a) - a

def gear_outline(z, m, alpha=20.0, add=1.0, ded=1.25, nfl=7, shift=0.0):
    """closed polygon (list of (x,y)) of a spur gear; tooth 0 centred on +X"""
    rp = z * m / 2; rb = rp * math.cos(math.radians(alpha))
    ra = rp + add * m; rf = rp - ded * m
    psi_p = math.pi / (2 * z) + shift
    ap = math.radians(alpha)
    def half(r):
        if r <= rb: return psi_p + inv(ap)
        return psi_p + inv(ap) - inv(math.acos(rb / r))
    rs = [max(rf, min(rb, rf)) + (ra - max(rf, min(rb, rf))) * i / nfl for i in range(nfl + 1)]
    rs[0] = rf
    pts = []
    for k in range(z):
        th = 2 * math.pi * k / z
        # flank 1 (going ccw): root -> tip at angle th - half(r)
        fl = [(r, th - half(r)) for r in rs]
        fr = [(r, th + half(r)) for r in reversed(rs)]
        for r, a in fl + fr:
            pts.append((r * math.cos(a), r * math.sin(a)))
        # root land to the next tooth
        a0 = th + half(rf); a1 = th + 2 * math.pi / z - half(rf)
        for i in (1, 2):
            a = a0 + (a1 - a0) * i / 3
            pts.append((rf * math.cos(a), rf * math.sin(a)))
    return pts, dict(rp=rp, ra=ra, rf=rf, rb=rb)

def worm_wheel(z, m, b, twist_sign, rp_worm, rf_worm, r_inner, alpha=20.0, lead_angle=None):
    """helical worm wheel of face width b (local z from -b/2..b/2), throated for a worm of pitch radius rp_worm"""
    pts, g = gear_outline(z, m, alpha)
    rp = g["rp"]
    if lead_angle is None:
        lead_angle = math.atan(m / (2 * rp_worm))
    # rotation over the face width for helix angle = lead angle
    dth = twist_sign * (b * math.tan(lead_angle)) / rp
    w0 = Part.makePolygon([V(x, y, -b / 2) for x, y in pts] + [V(pts[0][0], pts[0][1], -b / 2)])
    w1 = w0.copy(); w1.translate(V(0, 0, b)); w1.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(dth))
    s = Part.makeLoft([w0, w1], True, True)
    if s.Volume < 0: s.reverse()
    s = s.cut(cyl(r_inner, b + 2, -b / 2 - 1))
    a = rp + rp_worm
    rt = rf_worm + 0.25 * m
    tor = Part.makeTorus(a, rt, V(0, 0, 0), V(0, 0, 1))
    # blank: OD with 45 deg edge chamfers
    rod = g["ra"] + 0.5 * m
    c = 0.5 * m
    blank = revolve([(0, -b / 2), (rod - c, -b / 2), (rod, -b / 2 + c), (rod, b / 2 - c), (rod - c, b / 2), (0, b / 2)])
    s = s.common(blank).cut(tor)
    return s, g
