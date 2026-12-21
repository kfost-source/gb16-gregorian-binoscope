"""
rt_core.py -- a small sequential ray tracer (numpy only).

Every surface is a conic of revolution  c(x^2+y^2+(1+k)z^2) - 2z = 0  in its own local frame, and that
frame can sit anywhere in space with any orientation, so tilted and decentred mirrors and lenses are
handled exactly (no small-angle approximations).  Mirrors reflect, 'refract' surfaces apply Snell's law
in vector form with Sellmeier dispersion, 'dummy' surfaces only record where a ray crosses.

Optical path length is accumulated along every ray, which is what the wavefront / Strehl code uses.

This file knows nothing about the GB-16: the telescope is described in rt_gb16.py.
"""
import math
import numpy as np

ARCMIN = math.radians(1.0 / 60.0)
ARCSEC = math.radians(1.0 / 3600.0)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


# ---------------------------------------------------------------------------------------------------
# Glass catalogue: Sellmeier coefficients (Schott), wavelength in micrometres.  Indices are relative
# to air, which is how the catalogue gives them, so air is n = 1 everywhere in this code.
# ---------------------------------------------------------------------------------------------------
GLASS = {
    "N-BK7": ((1.03961212, 0.231792344, 1.01046945), (0.00600069867, 0.0200179144, 103.560653)),
    "F2": ((1.34533359, 0.209073176, 0.937357162), (0.00997743871, 0.0470450767, 111.886764)),
}


def index(glass, wl_nm):
    if glass is None or glass == "air":
        return 1.0
    B, C = GLASS[glass]
    l2 = (wl_nm * 1e-3) ** 2
    return math.sqrt(1.0 + sum(b * l2 / (l2 - c) for b, c in zip(B, C)))


def abbe(glass):
    nd, nF, nC = index(glass, 587.5618), index(glass, 486.1327), index(glass, 656.2725)
    return nd, (nd - 1.0) / (nF - nC)


# ---------------------------------------------------------------------------------------------------
# Frames
# ---------------------------------------------------------------------------------------------------
def frame(ez, ex_hint):
    """3x3 matrix whose columns are the local x, y, z axes written in global coordinates."""
    ez = unit(ez)
    ex = np.asarray(ex_hint, float)
    ex = unit(ex - (ex @ ez) * ez)
    ey = np.cross(ez, ex)
    return np.column_stack([ex, ey, ez])


def rot_xy(tx, ty):
    """Exact rotation by tx about the local x axis, then ty about the local y axis (radians)."""
    cx, sx, cy, sy = math.cos(tx), math.sin(tx), math.cos(ty), math.sin(ty)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    return Rx @ Ry


def rot_axis(axis, ang):
    """Rodrigues rotation matrix about an arbitrary global axis."""
    a = unit(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * (K @ K)


class Surface:
    """kind: 'mirror' | 'refract' | 'dummy'.   ap: None | ('circle', r) | ('annulus', r_in, r_out) |
    ('ellipse', a_x, b_y)   -- all in the surface's own x, y coordinates."""

    def __init__(self, name, origin, R, c=0.0, k=0.0, kind="mirror", glass=None, ap=None):
        self.name, self.kind, self.glass, self.ap = name, kind, glass, ap
        self.origin = np.asarray(origin, float)
        self.R = np.asarray(R, float)
        self.c, self.k = float(c), float(k)

    def copy(self):
        return Surface(self.name, self.origin.copy(), self.R.copy(), self.c, self.k, self.kind, self.glass, self.ap)

    def moved(self, dx=0.0, dy=0.0, dz=0.0, tx=0.0, ty=0.0, dc=0.0, dk=0.0):
        """Perturbed copy: decentre (dx, dy) and piston dz in the local frame, tilt about local x / y."""
        s = self.copy()
        s.origin = self.origin + self.R @ np.array([dx, dy, dz])
        if tx or ty:
            s.R = self.R @ rot_xy(tx, ty)
        s.c += dc
        s.k += dk
        return s

    def shifted(self, vec):
        s = self.copy()
        s.origin = self.origin + np.asarray(vec, float)
        return s

    def inside(self, p):
        if self.ap is None:
            return np.ones(len(p), bool)
        kind = self.ap[0]
        if kind == "circle":
            return np.hypot(p[:, 0], p[:, 1]) <= self.ap[1]
        if kind == "annulus":
            r = np.hypot(p[:, 0], p[:, 1])
            return (r >= self.ap[1]) & (r <= self.ap[2])
        if kind == "ellipse":
            return (p[:, 0] / self.ap[1]) ** 2 + (p[:, 1] / self.ap[2]) ** 2 <= 1.0
        raise ValueError(kind)


def trace(surfs, o, d, wl=550.0, n0=1.0, opl=None, ok=None):
    """Trace rays (o: Nx3 points, d: Nx3 unit directions) through the surfaces in order.
    Returns o, d, opl, ok, rec  where rec[i] holds the hit point / outgoing direction at surface i.
    Rays that miss an aperture stay in the arrays (so indices line up) and are flagged in ok."""
    o = np.array(o, float)
    d = np.array(d, float)
    N = len(o)
    opl = np.zeros(N) if opl is None else opl.copy()
    ok = np.ones(N, bool) if ok is None else ok.copy()
    n_cur = n0
    rec = []
    for s in surfs:
        ol = (o - s.origin) @ s.R
        dl = d @ s.R
        c, k = s.c, s.k
        # step 1: go to the vertex plane z = 0;  step 2: from there to the conic.  Starting from the
        # vertex plane makes the choice of root unambiguous (the one that vanishes for a flat surface).
        t0 = -ol[:, 2] / dl[:, 2]
        q = ol + t0[:, None] * dl
        A = c * (dl[:, 0] ** 2 + dl[:, 1] ** 2 + (1 + k) * dl[:, 2] ** 2)
        B = c * (q[:, 0] * dl[:, 0] + q[:, 1] * dl[:, 1]) - dl[:, 2]
        C = c * (q[:, 0] ** 2 + q[:, 1] ** 2)
        disc = B * B - A * C
        bad = disc < 0
        sq = np.sqrt(np.where(bad, 0.0, disc))
        den = -B + np.where(dl[:, 2] >= 0, 1.0, -1.0) * sq
        with np.errstate(divide="ignore", invalid="ignore"):
            t = t0 + C / den
        bad |= ~np.isfinite(t)
        t = np.where(bad, 0.0, t)
        p = ol + t[:, None] * dl
        ok &= ~bad
        inside = s.inside(p)
        ok &= inside
        nrm = unit(np.column_stack([c * p[:, 0], c * p[:, 1], c * (1 + k) * p[:, 2] - 1.0]))
        cosi = -(dl * nrm).sum(1)
        opl += n_cur * t
        if s.kind == "mirror":
            dl2 = dl + 2 * cosi[:, None] * nrm
        elif s.kind == "refract":
            n2 = index(s.glass, wl)
            eta = n_cur / n2
            nn = np.where((cosi < 0)[:, None], -nrm, nrm)
            ci = np.abs(cosi)
            kk = 1.0 - eta * eta * (1.0 - ci * ci)
            tir = kk < 0
            ok &= ~tir
            dl2 = eta * dl + (eta * ci - np.sqrt(np.where(tir, 0.0, kk)))[:, None] * nn
            n_cur = n2
        else:
            dl2 = dl
        o = s.origin + p @ s.R.T
        d = dl2 @ s.R.T
        rec.append(dict(P=o, d=d, pl=p, cosi=np.abs(cosi), t=t, inside=inside & ~bad))
    return o, d, opl, ok, rec


# ---------------------------------------------------------------------------------------------------
# Pupil sampling (unit disc)
# ---------------------------------------------------------------------------------------------------
def grid_pupil(n):
    """Square grid clipped to the unit disc: equal area per ray, used for wavefront statistics."""
    g = (np.arange(n) + 0.5) / n * 2 - 1
    X, Y = np.meshgrid(g, g)
    m = X * X + Y * Y <= 1.0
    return np.column_stack([X[m], Y[m]])


def hex_pupil(rings):
    """Hexapolar rings (the classic spot-diagram pattern)."""
    pts = [(0.0, 0.0)]
    for k in range(1, rings + 1):
        r = k / rings
        for j in range(6 * k):
            a = 2 * math.pi * j / (6 * k)
            pts.append((r * math.cos(a), r * math.sin(a)))
    return np.array(pts)


def sunflower_pupil(n):
    i = np.arange(n)
    r = np.sqrt((i + 0.5) / n)
    a = i * math.pi * (3.0 - math.sqrt(5.0))
    return np.column_stack([r * np.cos(a), r * np.sin(a)])


# ---------------------------------------------------------------------------------------------------
# Image-space evaluation
# ---------------------------------------------------------------------------------------------------
def plane_uv(P, d, C, a, eu, ev):
    """Where the rays cross the plane through C normal to a, in (u, v) coordinates of that plane."""
    t = ((C - P) @ a) / (d @ a)
    Q = P + t[:, None] * d - C
    return np.column_stack([Q @ eu, Q @ ev])


def rms_radius(uv, ok=None):
    if ok is not None:
        uv = uv[ok]
    c = uv.mean(axis=0)
    return math.sqrt(np.mean(((uv - c) ** 2).sum(1))), c


def opl_to_sphere(P, d, opl, C, Rref):
    """Optical path of each ray to the reference sphere of radius Rref centred on C (the sphere is met
    before the ray reaches C).  Differences of this number between rays are the wavefront error."""
    w = P - C
    b = (w * d).sum(1)
    cc = (w * w).sum(1) - Rref * Rref
    return opl + (-b - np.sqrt(b * b - cc))


def wavefront(P, d, opl, ok, C, a, eu, ev, Rref, refocus=False, iters=3):
    """Wavefront error (mm) on the reference sphere.  The sphere centre is moved inside the image plane
    (removes tilt, i.e. measures about the best image point) and, if refocus=True, also along the axis
    (removes defocus).  Returns W (mean removed, valid rays only), the final centre and the shift."""
    C = np.array(C, float)
    C0 = C.copy()
    Pk, dk, ok_opl = P[ok], d[ok], opl[ok]
    for _ in range(iters):
        W = opl_to_sphere(Pk, dk, ok_opl, C, Rref)
        W = W - W.mean()
        cols = [dk @ eu, dk @ ev]
        if refocus:
            da = dk @ a
            cols.append(da - da.mean())
        A = np.column_stack(cols + [np.ones(len(W))])
        x = np.linalg.lstsq(A, -W, rcond=None)[0]
        C = C + x[0] * eu + x[1] * ev + (x[2] * a if refocus else 0.0)
    W = opl_to_sphere(Pk, dk, ok_opl, C, Rref)
    W = W - W.mean()
    return W, C, C - C0


def strehl(W_mm, wl_nm):
    ph = 2 * math.pi * W_mm / (wl_nm * 1e-6)
    return float(abs(np.mean(np.exp(1j * ph))) ** 2)


# ---------------------------------------------------------------------------------------------------
# Paraxial (ABCD) helper for lens prescriptions: an independent check of the real-ray tracer.
# ---------------------------------------------------------------------------------------------------
def abcd(prescription, wl):
    """prescription: list of (curvature, thickness_after, glass_after).  Returns EFL, FFD, BFD
    (front / back focal distances measured from the first / last vertex)."""
    M = np.eye(2)
    n1 = 1.0
    for i, (c, t, g) in enumerate(prescription):
        n2 = index(g, wl)
        M = np.array([[1.0, 0.0], [-(n2 - n1) * c / n2, n1 / n2]]) @ M
        if i < len(prescription) - 1:
            M = np.array([[1.0, t], [0.0, 1.0]]) @ M
        n1 = n2
    A, B, C, D = M.ravel()
    return -1.0 / C, -D / C, -A / C
