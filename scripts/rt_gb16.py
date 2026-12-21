"""
rt_gb16.py -- the GB-16 twin Gregorian described as ray-trace surfaces, plus the helpers the
verification uses (launching rays, obstruction checks, eyepiece models, afocal evaluation).

The prescription below is typed in from the published design (docs/Engineering_Summary.md, section 2);
it is deliberately NOT imported from the design script, so this is an independent check of it.

Coordinates (same as the design): x across the instrument, y up, z along the optical axes toward the sky.
The two optical axes are at x = +235 mm and x = -235 mm.  side = +1 is the channel at +x, which feeds the
observer's LEFT eye (the observer stands behind the instrument looking forward, so their right is -x).
"""
import math
import numpy as np
from rt_core import (Surface, frame, rot_axis, trace, unit, plane_uv, abcd, index, ARCMIN)

# ---------------------------------------------------------------------------------------------------
# DESIGN DATA (one channel; the other is its mirror image in the plane x = 0)
# ---------------------------------------------------------------------------------------------------
D1, R1, K1, M1_HOLE = 406.4, 1625.6, -1.0, 76.0          # primary: clear aperture, vertex radius, conic, perforation
R2, K2, Z2 = 418.616, -0.53778, 1054.309                 # secondary: radius, conic, vertex distance from M1 vertex
M2_CA, M2_HOLDER_R = 127.0, 69.0                         # secondary clear aperture; cell + shroud outer radius
Z3 = -150.0                                              # M3 centre, behind the M1 vertex
S_AXES = 470.0                                           # spacing of the two optical axes
IPD_NOM, IPD_MIN, IPD_MAX = 65.0, 54.0, 76.0         # rev H (DC-004): checked range from 54 mm (rev G: 56)
L45, L56, L6F = 37.0, 56.0, 70.0                         # M4->M5, M5->M6, M6->focal plane (62 / 64 before the mechanical review)
PHI5_DEG, DIAG_DEG = 112.5, 45.0                         # beam direction after M5 / after M6, from -z toward +y
M3_AX, M4_AX, M5_AX, M6_AX = (82.0, 58.0), (58.0, 41.0), (47.0, 40.0), (64.0, 37.0)   # flats: major, minor axis (rev J, P3-OPT-6)
FIELD_DIA = 27.0                                         # design field (1.25-inch format field stop)
# baffles (design/optical_design.json)
ZB, RB_IN, RB_IN_BASE, BAFFLE_WALL = 295.0, 40.094, 31.647, 1.2
ZS, SHROUD_R_IN = 695.0, 67.5
TUBE_ID, TUBE_FRONT_Z = 440.0, 1150.0

WLS = (486.0, 507.0, 588.0, 656.0)
WL_REF = 550.0
RAP = D1 / 2

D4 = np.array([0.0, 0.0, -1.0])
D5 = np.array([0.0, math.sin(math.radians(PHI5_DEG)), -math.cos(math.radians(PHI5_DEG))])
D6 = np.array([0.0, math.sin(math.radians(DIAG_DEG)), -math.cos(math.radians(DIAG_DEG))])
N5, N6 = unit(D5 - D4), unit(D6 - D5)
T5, T6 = np.array([0.0, N5[2], -N5[1]]), np.array([0.0, -N6[2], N6[1]])
# observer's frame while looking down an eyepiece: gaze = -D6
OBS_RIGHT = np.array([-1.0, 0.0, 0.0])
OBS_UP = np.array([0.0, math.cos(math.radians(DIAG_DEG)), math.sin(math.radians(DIAG_DEG))])
# the same observer looking straight at the sky along +z with y up
SKY_RIGHT, SKY_UP = np.array([-1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])

# first-order numbers that follow from the prescription
F1 = R1 / 2
F2 = R2 / 2
L34_NOM = S_AXES / 2 - IPD_NOM / 2
Q_NOM = (Z2 - Z3) + L34_NOM + L45 + L56 + L6F            # M2 vertex -> focal plane along the folded path
XP_FROM_M2 = 1.0 / (1.0 / F2 - 1.0 / Z2)                 # image of the aperture stop (M1) formed by M2
R_REF = Q_NOM - XP_FROM_M2                               # exit pupil -> focal plane (reference-sphere radius)
XP_DIA = D1 * XP_FROM_M2 / Z2


def rb(z):
    return RB_IN_BASE + (RB_IN - RB_IN_BASE) * (z + 20.0) / (ZB + 20.0)


class Rays:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Channel:
    """One telescope.  pert: optional dict of misalignments, e.g.
       {'M2': dict(dx=0.1, tx=1*ARCMIN, dz=0.05, dR=0.1, dK=0.001), 'M3': dict(tx=..., ty=..., dz=...),
        'slide': dict(ay=..., az=...), 'ep': dict(dx=..., dy=..., tx=..., ty=...)}
       Lengths in mm, angles in radians.  M2 'dz' is positive AWAY from the primary."""

    def __init__(self, side=1, ipd=IPD_NOM, pert=None, refocus=0.0):
        self.side, self.ipd = side, ipd
        p = pert or {}
        g = lambda name: dict(p.get(name, {}))
        c0 = np.array([side * S_AXES / 2, 0.0, 0.0])
        self.c0 = c0
        X, Zp = np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])

        q = g("M1")
        m1 = Surface("M1", c0, frame(Zp, X), c=1.0 / (R1 + q.pop("dR", 0.0)), k=K1 + q.pop("dK", 0.0),
                     ap=("annulus", M1_HOLE / 2, D1 / 2)).moved(**q)
        q = g("M2")
        dz = q.pop("dz", 0.0)
        m2 = Surface("M2", c0 + np.array([0.0, 0.0, Z2]), frame(-Zp, X), c=1.0 / (R2 + q.pop("dR", 0.0)),
                     k=K2 + q.pop("dK", 0.0), ap=("circle", M2_CA / 2)).moved(dz=-dz, **q)

        n3 = unit([-side, 0.0, 1.0])
        ex3 = unit([1.0, 0.0, side])
        sl = g("slide")
        self.slide_dir = unit([1.0, sl.get("ay", 0.0), sl.get("az", 0.0)])
        carr = side * (ipd - IPD_NOM) / 2 * self.slide_dir          # carriage displacement from the nominal IPD
        m3c = c0 + np.array([0.0, 0.0, Z3])
        m4c = c0 + np.array([-side * L34_NOM, 0.0, Z3])
        m5c = m4c + L45 * D4
        m6c = m5c + L56 * D5
        fc = m6c + L6F * D6
        m3 = Surface("M3", m3c, frame(n3, ex3), ap=("ellipse", M3_AX[0] / 2, M3_AX[1] / 2)).moved(**g("M3"))
        m4 = Surface("M4", m4c + carr, frame(n3, ex3), ap=("ellipse", M4_AX[0] / 2, M4_AX[1] / 2)).moved(**g("M4"))
        m5 = Surface("M5", m5c + carr, frame(N5, T5), ap=("ellipse", M5_AX[0] / 2, M5_AX[1] / 2)).moved(**g("M5"))
        m6 = Surface("M6", m6c + carr, frame(N6, T6), ap=("ellipse", M6_AX[0] / 2, M6_AX[1] / 2)).moved(**g("M6"))
        self.mirrors = [m1, m2, m3, m4, m5, m6]

        # eyepiece axis and its front focal point.  The helical focuser follows the eye-spacing travel
        # (the path M3 -> M4 changes by half the change of eye spacing) and adds the user's refocus.
        e = g("ep")
        a = D6.copy()
        if e.get("tx", 0.0) or e.get("ty", 0.0):
            a = rot_axis(OBS_RIGHT, e.get("tx", 0.0)) @ rot_axis(OBS_UP, e.get("ty", 0.0)) @ a
        self.a = unit(a)
        self.eu = unit(OBS_RIGHT - (OBS_RIGHT @ self.a) * self.a)
        self.ev = np.cross(self.a, self.eu)
        self.focus_travel = (ipd - IPD_NOM) / 2 + refocus
        self.F = fc + carr + e.get("dx", 0.0) * OBS_RIGHT + e.get("dy", 0.0) * OBS_UP + self.focus_travel * self.a

    # -- rays ---------------------------------------------------------------------------------------
    def launch(self, thx, thy, pup, L=1500.0):
        """Parallel beam from a star at field angle (thx, thy).  pup: Nx2 pupil coordinates in units of
        the aperture radius, in the plane normal to the beam through the M1 vertex.  All rays start on
        one plane wavefront, so optical paths are directly comparable."""
        d = -unit([math.tan(thx), math.tan(thy), 1.0])
        e1 = unit(np.array([1.0, 0.0, 0.0]) - d[0] * d)
        e2 = np.cross(e1, d)
        pup = np.atleast_2d(np.asarray(pup, float))
        P0 = self.c0 + RAP * (pup[:, :1] * e1 + pup[:, 1:2] * e2)
        o = P0 - L * d
        return o, np.repeat(d[None, :], len(o), axis=0)

    def obstruction_masks(self, o, d, rec):
        """Things a purely sequential trace does not see: shadow of the secondary cell and shroud on the
        incoming beam, the outside of the primary baffle on the M1 -> M2 leg, the inside of the baffle
        on the M2 -> M3 leg.  Each mask is True for rays that get past that item."""
        c0 = self.c0

        def r_at(P, dd, z):
            t = (z - P[:, 2]) / dd[:, 2]
            Q = P + t[:, None] * dd - c0
            return np.hypot(Q[:, 0], Q[:, 1])

        m = {}
        m["secondary cell and shroud shadow"] = (r_at(o, d, Z2) > M2_HOLDER_R) & (r_at(o, d, ZS) > M2_HOLDER_R)
        m["tube front"] = r_at(o, d, TUBE_FRONT_Z) < TUBE_ID / 2
        P1, d1 = rec[0]["P"], rec[0]["d"]
        b = np.ones(len(o), bool)
        for z in (ZB, 0.75 * ZB, 0.5 * ZB, 0.25 * ZB, 15.0):
            b &= r_at(P1, d1, z) > rb(z) + BAFFLE_WALL
        m["primary baffle, outside"] = b
        m["shroud mouth"] = r_at(P1, d1, ZS) < SHROUD_R_IN
        P2, d2 = rec[1]["P"], rec[1]["d"]
        b = np.ones(len(o), bool)
        for z in (ZB, 0.5 * ZB, 0.0, -20.0):
            b &= r_at(P2, d2, z) < rb(z)
        m["primary baffle, inside"] = b
        return m

    def obstructed(self, o, d, rec):
        ok = np.ones(len(o), bool)
        for v in self.obstruction_masks(o, d, rec).values():
            ok &= v
        return ok

    def trace(self, thx, thy, pup, wl=WL_REF, apertures=True):
        o, d = self.launch(thx, thy, pup)
        P, dd, opl, ok, rec = trace(self.mirrors, o, d, wl)
        if apertures:
            ok = ok & self.obstructed(o, d, rec)
        else:
            ok = np.ones(len(o), bool)
        return Rays(P=P, d=dd, opl=opl, ok=ok, rec=rec, o0=o, d0=d, pup=np.atleast_2d(pup))

    def chief(self, thx, thy, wl=WL_REF):
        return self.trace(thx, thy, [[0.0, 0.0]], wl, apertures=False)

    def uv(self, rays, dz=0.0):
        """Ray positions in the eyepiece focal plane (u = observer's right, v = observer's up), mm."""
        return plane_uv(rays.P, rays.d, self.F + dz * self.a, self.a, self.eu, self.ev)

    def image_point(self, thx, thy, wl=WL_REF):
        ch = self.chief(thx, thy, wl)
        uv = self.uv(ch)[0]
        return self.F + uv[0] * self.eu + uv[1] * self.ev


def field_angle(frac, az_deg=90.0, efl=None):
    """Field angles for a point at 'frac' of the design field radius, at azimuth az (90 = +y, up in the sky)."""
    th = frac * (FIELD_DIA / 2) / (efl or (F1 * Q_NOM / (Z2 - F1)))
    return th * math.cos(math.radians(az_deg)), th * math.sin(math.radians(az_deg))


def nearest_point(P, d):
    """Least-squares point closest to a bundle of lines (their common focus)."""
    A = np.zeros((3, 3))
    b = np.zeros(3)
    for p, u in zip(P, d):
        M = np.eye(3) - np.outer(u, u)
        A += M
        b += M @ p
    return np.linalg.solve(A, b)


# ---------------------------------------------------------------------------------------------------
# Eyepieces
# ---------------------------------------------------------------------------------------------------
def perfect_eyepiece_dirs(ch, rays, fe, dz=0.0):
    """Ideal eyepiece of focal length fe whose front focal plane is the eyepiece focal plane of the
    channel (moved by dz for refocus): every ray through a focal-plane point at height h leaves as part
    of a parallel beam inclined by the angle h / fe to the axis.  This is the usual conversion
    'angle at the eye = size in the focal plane / eyepiece focal length', and it is close to how real
    wide-field eyepieces map the field.  Returns unit output directions."""
    uv = ch.uv(rays, dz)
    rho = np.linalg.norm(uv, axis=1)
    ang = rho / fe
    s = np.where(rho > 1e-12, np.sin(ang) / np.where(rho > 1e-12, rho, 1.0), 1.0 / fe)
    return unit(np.cos(ang)[:, None] * ch.a - (s * uv[:, 0])[:, None] * ch.eu - (s * uv[:, 1])[:, None] * ch.ev)


def apparent(d_out):
    """Where the eye sees the source of a ray leaving in direction d_out: tangents of the angles to the
    observer's right and up, measured from the nominal eyepiece axis (the head does not move)."""
    w = d_out @ D6
    return np.column_stack([-(d_out @ OBS_RIGHT) / w, -(d_out @ OBS_UP) / w])


def plossl_prescription(fe, shape):
    """Symmetric Ploessl: two identical cemented doublets, crowns facing each other.
    shape = (c1, r2, r3, t_flint, t_crown, gap) for unit focal length; returns the list
    [(curvature, thickness_after, glass_after), ...] scaled so the 588 nm focal length is exactly fe."""
    c1, r2, r3, tf, tc, gap = shape
    base = [(c1, tf, "F2"), (1 / r2, tc, "N-BK7"), (1 / r3, gap, None),
            (-1 / r3, tc, "N-BK7"), (-1 / r2, tf, "F2"), (-c1, 0.0, None)]
    efl, _, _ = abcd(base, 587.5618)
    s = fe / efl
    return [(c / s, t * s, g) for c, t, g in base]


def eyepiece_surfaces(ch, presc, dz=0.0, semi=None):
    """Place a lens prescription on the eyepiece axis of the channel so that its front focal point
    (588 nm) sits on the channel's focal point, moved by dz along the axis (focuser)."""
    _, ffd, _ = abcd(presc, 587.5618)
    R = frame(ch.a, ch.eu)
    z = ffd + dz
    out = []
    for i, (c, t, g) in enumerate(presc):
        out.append(Surface(f"EP{i + 1}", ch.F + z * ch.a, R, c=c, kind="refract", glass=g,
                           ap=None if semi is None else ("circle", semi)))
        z += t
    return out


def through_eyepiece(ch, rays, presc, wl, dz=0.0, semi=None):
    surfs = eyepiece_surfaces(ch, presc, dz, semi)
    P, d, opl, ok, rec = trace(surfs, rays.P, rays.d, wl, opl=rays.opl, ok=rays.ok)
    return Rays(P=P, d=d, opl=opl, ok=ok, rec=rec, last_vertex=surfs[-1].origin)
