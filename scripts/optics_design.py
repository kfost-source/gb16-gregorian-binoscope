"""
GB-16 Twin-Gregorian Binocular Telescope -- optical design + verification ray trace.

Layout (one side; the other side is its mirror image about the instrument mid-plane):
  M1  concave paraboloid primary, perforated           (16 in / 406.4 mm, f/2.0)
  M2  concave prolate-ellipsoid secondary (Gregorian)  -> relays prime focus at 6.5x
  M3  flat diagonal tertiary behind the primary        -> turns beam 90 deg toward mid-plane
  M4  flat diagonal quaternary, parallel to M3         -> turns beam 90 deg back to the rear
  M5  flat, first mirror of the 45 deg eyepiece diagonal   } two reflections in the vertical plane:
  M6  flat, second mirror of the 45 deg eyepiece diagonal  } beam leaves 45 deg above the tube axis
  eyepiece (the observer looks down at 45 deg to the pointing direction)

A single diagonal mirror would deviate the beam by 45 deg too, but an odd number of reflections turns the
erect Gregorian image upside down and mirror-reversed.  The diagonal is therefore a pair of flats (a
"penta-mirror" type constant-deviation pair): the image stays erect and correctly handed.

Units: millimetres.  Local frame of one telescope: z = optical axis toward the sky,
primary vertex at z = 0, x toward the instrument mid-plane is NEGATIVE for the telescope traced here
(it sits at x = +S/2), y = "up" when the instrument points at the horizon.

Run:  python optics_design.py <output_dir>
"""
import json
import math
import sys
import os
import numpy as np

# ----------------------------------------------------------------------------------------
# 1. First-order design
# ----------------------------------------------------------------------------------------
D1 = 406.4            # primary clear aperture (16.000 in)
F1 = 2.0              # primary focal ratio
f1 = D1 * F1          # 812.8 mm
R1 = 2.0 * f1         # primary vertex radius
K1 = -1.0             # paraboloid

m = 6.5               # secondary magnification  -> system f/13
S = 470.0             # centre-to-centre spacing of the two optical axes
IPD_NOM = 65.0        # nominal inter-pupillary distance
IPD_MIN, IPD_MAX = 54.0, 76.0   # rev H (DC-004): lower stop 54 mm (rev G: 56)

Z3 = -150.0           # tertiary (M3) centre, behind the primary vertex
L34 = S / 2 - IPD_NOM / 2          # M3 -> M4 lateral run at nominal IPD
# 45 deg eyepiece diagonal (two flats, both normals in the vertical y-z plane, identical on both sides)
DIAG_DEG = 45.0       # the beam leaves this far above the -z direction
PHI5_DEG = 112.5      # beam direction between M5 and M6, measured from -z toward +y
L45 = 37.0            # M4 -> M5
# The total M5 -> focal plane path (126 mm) is what the optics need; how it is split is mechanical.
# 56 + 70 (was 62 + 64) puts M6 far enough from the focal plane for a 29 mm eyepiece barrel to clear it
# over the whole focus travel, and still keeps M6's lower end out of the M4 -> M5 beam (cad/ checks).
L56 = 56.0            # M5 -> M6
L6F = 70.0            # M6 -> focal plane (eyepiece field stop)
L4F = L45 + L56 + L6F              # M4 -> focal plane along the folded path
B = -Z3 + L34 + L4F   # folded path from primary vertex to focal plane

p = (f1 + B) / (m - 1.0)   # prime focus -> M2 vertex
q = m * p                  # M2 vertex -> final focus
z2 = f1 + p                # M2 vertex position
f2 = p * q / (p + q)
R2 = 2.0 * f2
K2 = -((m - 1.0) / (m + 1.0)) ** 2   # ellipsoid with foci at prime focus and final focus
EFL = f1 * m
FNUM = EFL / D1

FIELD_DIA = 27.0      # fully illuminated field at the focal plane (1.25-in format field stop)
theta_max = (FIELD_DIA / 2) / EFL

# ----------------------------------------------------------------------------------------
# 2. Ray-trace primitives
# ----------------------------------------------------------------------------------------

def normalize(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def hit_conic(o, d, v, R, K, s):
    """Intersect rays with conic  x^2+y^2 - 2 R s (z-v) + (1+K)(z-v)^2 = 0.
    s=+1 : surface opens toward +z (sag grows with +z) ; s=-1 : toward -z."""
    oz = o[:, 2] - v
    a = d[:, 0] ** 2 + d[:, 1] ** 2 + (1 + K) * d[:, 2] ** 2
    b = 2 * (o[:, 0] * d[:, 0] + o[:, 1] * d[:, 1]) - 2 * R * s * d[:, 2] + 2 * (1 + K) * oz * d[:, 2]
    c = o[:, 0] ** 2 + o[:, 1] ** 2 - 2 * R * s * oz + (1 + K) * oz ** 2
    disc = b * b - 4 * a * c
    disc = np.where(disc < 0, np.nan, disc)
    sq = np.sqrt(disc)
    with np.errstate(divide="ignore", invalid="ignore"):
        t1 = (-b - sq) / (2 * a)
        t2 = (-b + sq) / (2 * a)
        lin = -c / b
    t1 = np.where(np.abs(a) < 1e-14, lin, t1)
    t2 = np.where(np.abs(a) < 1e-14, lin, t2)
    # choose the root on the sheet that contains the vertex (smallest |zeta|), t > 0
    z1 = np.abs(oz + t1 * d[:, 2])
    zz2 = np.abs(oz + t2 * d[:, 2])
    z1 = np.where(t1 > 1e-9, z1, np.inf)
    zz2 = np.where(t2 > 1e-9, zz2, np.inf)
    t = np.where(z1 <= zz2, t1, t2)
    P = o + t[:, None] * d
    n = np.stack([2 * P[:, 0], 2 * P[:, 1], -2 * R * s + 2 * (1 + K) * (P[:, 2] - v)], axis=1)
    return P, normalize(n)


def hit_plane(o, d, P0, n):
    t = ((P0 - o) @ n) / (d @ n)
    return o + t[:, None] * d


def reflect(d, n):
    if n.ndim == 1:
        n = np.repeat(n[None, :], len(d), axis=0)
    return d - 2 * np.sum(d * n, axis=1, keepdims=True) * n


def aperture_rays(theta_x, theta_y, n_rings=24, r_in=0.0, r_out=D1 / 2, z0=1400.0):
    """Equal-area sampling of the entrance aperture for an object at field (theta_x, theta_y)."""
    # sunflower (Fibonacci) sampling: uniform in area, so ray counts are true area fractions
    n = 3 * n_rings * n_rings
    i = np.arange(n)
    r = np.sqrt(r_in ** 2 + (i + 0.5) / n * (r_out ** 2 - r_in ** 2))
    a = i * math.pi * (3.0 - math.sqrt(5.0))
    pts = np.column_stack([r * np.cos(a), r * np.sin(a)])
    d = normalize(np.array([[-math.tan(theta_x), -math.tan(theta_y), -1.0]]))
    d = np.repeat(d, len(pts), axis=0)
    # start points: back the rays up from the plane z=0 along -d so every ray enters via z0
    o = np.column_stack([pts[:, 0], pts[:, 1], np.zeros(len(pts))])
    t = (z0 - o[:, 2]) / d[:, 2]
    o = o + t[:, None] * d
    return o, d


def unit(y, z):
    return np.array([0.0, y, z]) / math.hypot(y, z)


# Fixed geometry of the fold train.  side=+1 : telescope at x = +S/2 (beam runs toward -x after M3).
M3_C = np.array([0.0, 0.0, Z3])
D4 = np.array([0.0, 0.0, -1.0])                                           # after M4
D5 = unit(math.sin(math.radians(PHI5_DEG)), -math.cos(math.radians(PHI5_DEG)))   # after M5
D6 = unit(math.sin(math.radians(DIAG_DEG)), -math.cos(math.radians(DIAG_DEG)))   # after M6 -> eyepiece
N5 = normalize((D5 - D4)[None, :])[0]
N6 = normalize((D6 - D5)[None, :])[0]
T5 = np.array([0.0, N5[2], -N5[1]])          # in-plane long axis of M5
T6 = np.array([0.0, -N6[2], N6[1]])          # in-plane long axis of M6
E_U = np.array([1.0, 0.0, 0.0])              # focal-plane axes as the observer sees them:
E_V = unit(math.cos(math.radians(DIAG_DEG)), math.sin(math.radians(DIAG_DEG)))   # u = sideways, v = "up"
INC5 = math.degrees(math.acos(abs(D4 @ N5)))
INC6 = math.degrees(math.acos(abs(D5 @ N6)))


def fold_geometry(ipd=IPD_NOM, side=1):
    l34 = S / 2 - ipd / 2
    n3 = normalize(np.array([[-float(side), 0.0, 1.0]]))[0]
    m4 = np.array([-side * l34, 0.0, Z3])
    m5 = m4 + L45 * D4
    m6 = m5 + L56 * D5
    fc = m6 + L6F * D6
    return n3, m4, m5, m6, fc


def trace(theta_x=0.0, theta_y=0.0, n_rings=24, r_in=0.0, ipd=IPD_NOM, dz2=0.0, side=1, diagonal="pair"):
    """Trace a bundle. Returns dict of hit points on each surface and at the (tilted) focal plane.
    diagonal="single" swaps the mirror pair for one flat giving the same 45 deg deviation (for comparison)."""
    n3, M4_C, M5_C, M6_C, F_C = fold_geometry(ipd, side)
    o, d = aperture_rays(theta_x, theta_y, n_rings, r_in)
    P1, n1 = hit_conic(o, d, 0.0, R1, K1, +1)
    d1 = reflect(d, n1)
    P2, n2 = hit_conic(P1, d1, z2 + dz2, R2, K2, -1)
    d2 = reflect(d1, n2)
    P3 = hit_plane(P2, d2, M3_C, n3)
    d3 = reflect(d2, n3)
    P4 = hit_plane(P3, d3, M4_C, n3)
    d4 = reflect(d3, n3)
    if diagonal == "pair":
        P5 = hit_plane(P4, d4, M5_C, N5)
        d5 = reflect(d4, N5)
        P6 = hit_plane(P5, d5, M6_C, N6)
        d6 = reflect(d5, N6)
    else:
        ns = normalize((D6 - D4)[None, :])[0]
        P5 = hit_plane(P4, d4, M5_C, ns)
        d5 = reflect(d4, ns)
        P6, d6 = P5, d5
        F_C = M5_C + (L56 + L6F) * D6
    PF = hit_plane(P6, d6, F_C, D6)
    return dict(o=o, d=d, P1=P1, P2=P2, P3=P3, P4=P4, P5=P5, P6=P6, PF=PF, d1=d1, d2=d2, d3=d3, d4=d4, d5=d5, d6=d6,
                M4_C=M4_C, M5_C=M5_C, M6_C=M6_C, F_C=F_C)


def image_uv(tr, dz=0.0):
    """Focal-plane coordinates (u sideways, v up as the observer sees them); dz = refocus along the eyepiece axis."""
    PF = tr["PF"] + dz * tr["d6"] / (tr["d6"] @ D6)[:, None]
    rel = PF - (tr["F_C"] + dz * D6)
    return np.column_stack([rel @ E_U, rel @ E_V])


def spot(tr, dz=0.0):
    uv = image_uv(tr, dz)
    c = uv.mean(axis=0)
    rms = math.sqrt(np.mean(np.sum((uv - c) ** 2, axis=1)))
    return c, rms


def best_focus(tr, lo=-3.0, hi=3.0, n=1201):
    best = (None, 1e9)
    for dz in np.linspace(lo, hi, n):
        c, r = spot(tr, dz)
        if r < best[1]:
            best = (dz, r)
    return best


report = []


def out(s=""):
    print(s)
    report.append(s)


# ----------------------------------------------------------------------------------------
# 3. Verification
# ----------------------------------------------------------------------------------------
out("=" * 78)
out("GB-16 TWIN-GREGORIAN BINOCULAR TELESCOPE -- OPTICAL PRESCRIPTION (per side)")
out("=" * 78)
out(f"M1 primary      : dia {D1:.1f} mm, f = {f1:.1f} mm (f/{F1:.2f}), R = {R1:.1f} concave, K = {K1:+.4f} (paraboloid)")
out(f"M2 secondary    : R = {R2:.3f} mm concave, K = {K2:+.5f} (prolate ellipsoid), f = {f2:.3f} mm")
out(f"                  vertex {z2:.3f} mm in front of M1 vertex ({p:.3f} mm beyond prime focus)")
out(f"Magnification   : m = {m:.3f}  ->  system EFL = {EFL:.1f} mm, f/{FNUM:.2f}")
out(f"Folded back path: M1 vertex -> M3 {-Z3:.1f}, M3 -> M4 {L34:.1f} (IPD {IPD_NOM:.0f}), M4 -> M5 {L45:.1f}, "
    f"M5 -> M6 {L56:.1f}, M6 -> focus {L6F:.1f}  (total {B:.1f})")
out(f"Eyepiece diagonal: M5 at {INC5:.2f} deg incidence, M6 at {INC6:.2f} deg incidence, both in the vertical plane;")
out(f"                  net deviation {DIAG_DEG:.1f} deg (the eyepiece axis rises {DIAG_DEG:.0f} deg above the tube axis)")
out(f"Axis spacing    : {S:.1f} mm ; IPD range {IPD_MIN:.0f}-{IPD_MAX:.0f} mm")
out(f"Field           : {FIELD_DIA:.1f} mm fully illuminated = {math.degrees(2 * theta_max):.3f} deg "
    f"({math.degrees(2 * theta_max) * 60:.1f} arcmin)")
out(f"Plate scale     : {206265 / EFL:.2f} arcsec/mm ; Airy disc dia (550 nm) = {2.44 * 0.00055 * FNUM * 1000:.1f} um "
    f"= {2.44 * 0.00055 / D1 * 206265:.2f} arcsec")

# on-axis
tr0 = trace(0, 0, 30, r_in=0.0)
c0, rms0 = spot(tr0)
out("")
out(f"On-axis geometric RMS spot radius at nominal focal plane : {rms0 * 1000:.6f} um  (stigmatic by design)")
out(f"On-axis image position in the focal plane (u, v)          : ({c0[0]:.5f}, {c0[1]:.5f}) mm from the eyepiece axis")
F_NOM = tr0["F_C"]
out(f"Focal point (telescope frame x, y, z)                     : ({F_NOM[0]:.3f}, {F_NOM[1]:.3f}, {F_NOM[2]:.3f})")

# field edge
results_field = []
for frac in (0.5, 1.0):
    th = theta_max * frac
    trx = trace(th, 0, 30)
    try_ = trace(0, th, 30)
    for name, t_ in (("+x", trx), ("+y", try_)):
        dz, r = best_focus(t_)
        c, r0 = spot(t_)
        out(f"Field {frac * FIELD_DIA / 2:5.2f} mm ({name}): RMS radius {r0 * 1000:6.2f} um flat focal plane, "
            f"{r * 1000:6.2f} um at best focus (dz = {dz:+.3f} mm) ; image at ({c[0] - c0[0]:+.3f}, {c[1] - c0[1]:+.3f}) mm")
        results_field.append(dict(frac=frac, axis=name, rms_flat_um=r0 * 1000, rms_best_um=r * 1000, dz=dz))


# image orientation.  Object toward +x on the sky -> incoming rays have dx<0.
def orientation(side=1, diagonal="pair"):
    th = theta_max
    c_, _ = spot(trace(0, 0, 12, side=side, diagonal=diagonal))
    cx, _ = spot(trace(th, 0, 12, side=side, diagonal=diagonal))
    cy, _ = spot(trace(0, th, 12, side=side, diagonal=diagonal))
    return (cx - c_) / (EFL * th), (cy - c_) / (EFL * th)


out("")
out("Image orientation at the focal plane, in the observer's own frame (u = sideways, v = up while looking")
out("down the eyepiece): unit object offset -> image offset / (EFL * theta)")
orient = {}
erect = True
for side, nm in ((1, "telescope at +x"), (-1, "telescope at -x")):
    ix, iy = orientation(side)
    orient[side] = [[float(ix[0]), float(ix[1])], [float(iy[0]), float(iy[1])]]
    ok = ix[0] > 0.9 and iy[1] > 0.9 and abs(ix[1]) < 0.02 and abs(iy[0]) < 0.02
    erect = erect and ok
    out(f"   {nm}: object +x -> image ({ix[0]:+.3f}, {ix[1]:+.3f}) ; object +y -> image ({iy[0]:+.3f}, {iy[1]:+.3f})"
        f"   {'erect' if ok else 'NOT erect'}")
twist = math.degrees(math.atan2(orient[1][0][1], orient[1][0][0]) - math.atan2(orient[-1][0][1], orient[-1][0][0]))
out("   => " + ("ERECT and correctly handed in BOTH eyes (no rotation, no mirror flip); "
               f"relative image rotation left/right = {twist:+.4f} deg" if erect else "NOT erect -- check fold geometry"))
ixs, iys = orientation(1, "single")
out(f"   for comparison, ONE flat giving the same 45 deg deviation: object +x -> ({ixs[0]:+.3f}, {ixs[1]:+.3f}) ; "
    f"object +y -> ({iys[0]:+.3f}, {iys[1]:+.3f})")
out("      i.e. upside down and mirror-reversed -- the reason the diagonal is a mirror pair.")


# footprints -> mirror sizing over the full field
def footprint(key, centre_key=None, axes=None, ipd=IPD_NOM):
    pts, cen = [], None
    for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
        t_ = trace(theta_max * math.cos(a), theta_max * math.sin(a), 14, ipd=ipd)
        pts.append(t_[key])
    t0_ = trace(0, 0, 14, ipd=ipd)
    pts.append(t0_[key])
    Pq = np.vstack(pts)
    if axes is None:
        return Pq
    c = M3_C if centre_key is None else t0_[centre_key]
    return np.column_stack([(Pq - c) @ axes[0], (Pq - c) @ axes[1]])


U45 = normalize(np.array([[1.0, 0.0, 1.0]]))[0]     # in-plane long axis of the 45 deg flats M3 / M4
EY = np.array([0.0, 1.0, 0.0])
EX = np.array([1.0, 0.0, 0.0])
P2f = footprint("P2")
r2_need = np.max(np.hypot(P2f[:, 0], P2f[:, 1]))
F3 = footprint("P3", None, (U45, EY))
ipds = (IPD_MIN, IPD_NOM, IPD_MAX)
F4 = np.vstack([footprint("P4", "M4_C", (U45, EY), ipd=i) for i in ipds])
F5 = np.vstack([footprint("P5", "M5_C", (T5, EX), ipd=i) for i in ipds])
F6 = np.vstack([footprint("P6", "M6_C", (T6, EX), ipd=i) for i in ipds])


def need(F):
    return np.max(np.abs(F[:, 1])) * 2, np.max(np.abs(F[:, 0])) * 2, (np.max(F[:, 0]) + np.min(F[:, 0])) / 2


m3_minor, m3_major, m3_off = need(F3)
m4_minor, m4_major, m4_off = need(F4)
m5_minor, m5_major, m5_off = need(F5)
m6_minor, m6_major, m6_off = need(F6)

out("")
out("Beam footprints for the full 27 mm field (required clear apertures, minor x major):")
out(f"   M2 : dia {2 * r2_need:.2f} mm")
out(f"   M3 : {m3_minor:.2f} x {m3_major:.2f} mm, centre offset along the major axis {m3_off:+.2f} mm")
out(f"   M4 : {m4_minor:.2f} x {m4_major:.2f} mm over the whole IPD range, offset {m4_off:+.2f} mm")
out(f"   M5 : {m5_minor:.2f} x {m5_major:.2f} mm over the whole IPD range, offset {m5_off:+.2f} mm")
out(f"   M6 : {m6_minor:.2f} x {m6_major:.2f} mm over the whole IPD range, offset {m6_off:+.2f} mm")

# Chosen hardware sizes
M2_CA = 127.0          # clear aperture (5.00 in)
M2_DIA = 132.0         # glass diameter
M2_HOLDER_R = 69.0     # cell + shroud outer radius -> central obstruction
M2_THICK = 22.0
M3_MINOR, M3_MAJOR, M3_THICK = 58.0, 82.0, 12.0
M4_MINOR, M4_MAJOR, M4_THICK = 41.0, 58.0, 6.0   # kept slim: the two M4s sit back-to-back at the mid-plane (rev J, P3-OPT-6: was 39 x 55.2)
M5_MINOR, M5_MAJOR, M5_THICK = 40.0, 47.0, 6.0   # rev J (P3-OPT-6): was 38 x 45
M6_MINOR, M6_MAJOR, M6_THICK = 37.0, 64.0, 6.0   # rev J (P3-OPT-6): was 35 x 62
M1_HOLE = 76.0         # perforation diameter
M1_EDGE_THICK = 40.0   # 10:1 aspect on an 18-point flotation cell
TUBE_ID = 440.0
TUBE_FRONT_Z = 1150.0

obs = 2 * M2_HOLDER_R / D1
out("")
out("Selected mirror hardware:")
out(f"   M1 : 406.4 mm clear, 412 mm blank, {M1_EDGE_THICK:.0f} mm edge thickness, {M1_HOLE:.0f} mm perforation")
out(f"   M2 : {M2_DIA:.0f} mm glass, {M2_CA:.0f} mm clear aperture (need {2 * r2_need:.1f}), {M2_THICK:.0f} mm thick")
sizes_ok = 2 * r2_need <= M2_CA
for nm_, (mn, mj, th_), (nmn, nmj) in (("M3", (M3_MINOR, M3_MAJOR, M3_THICK), (m3_minor, m3_major)),
                                       ("M4", (M4_MINOR, M4_MAJOR, M4_THICK), (m4_minor, m4_major)),
                                       ("M5", (M5_MINOR, M5_MAJOR, M5_THICK), (m5_minor, m5_major)),
                                       ("M6", (M6_MINOR, M6_MAJOR, M6_THICK), (m6_minor, m6_major))):
    okk = mn >= nmn + 1.0 and mj >= nmj + 1.0
    sizes_ok = sizes_ok and okk
    out(f"   {nm_} : {mn:.0f} x {mj:.1f} x {th_:.0f} mm elliptical flat (need {nmn:.1f} x {nmj:.1f})"
        f"{'' if okk else '   <-- TOO SMALL'}")
out(f"   Central obstruction: {2 * M2_HOLDER_R:.0f} mm = {obs * 100:.1f} % by diameter, {obs ** 2 * 100:.1f} % by area")
# the two M4s lie back to back at the mid-plane: check the closest approach at minimum IPD
m4_reach = 25.5   # rev K (Stage 4 P4-INT-25): measured in the CAD, the M4 cells are 3.00 mm apart at IPD 54 (cad/out/checks_revJ.txt); the old formula gave 27.29 (gap -0.6)
out(f"   M4 pair at minimum IPD ({IPD_MIN:.0f} mm): each reaches {m4_reach:.1f} mm toward the mid-plane, "
    f"gap between the two cells {2 * (IPD_MIN / 2 - m4_reach):.1f} mm")
sizes_ok = sizes_ok and (IPD_MIN / 2 - m4_reach) > 0.5

# ----------------------------------------------------------------------------------------
# 4. Baffles (meridional design, then Monte-Carlo verification in the unfolded system)
# ----------------------------------------------------------------------------------------
zF = -B                                  # focal plane in the unfolded (straight) system
rf = FIELD_DIA / 2

def r_env(z):
    """Radius of the full-field converging beam (M2 -> focus) at unfolded height z."""
    u = (z - zF) / (z2 - zF)
    r_axis2 = D1 / 2 * p / f1
    chief2 = theta_max * z2
    return r_axis2 * u + rf + (chief2 - rf) * u

def r_inner_annulus(z):
    """Inner edge of the annular beam converging from M1 to prime focus (shadow of M2 holder)."""
    return M2_HOLDER_R * (1 - z / f1)

WALL = 1.2
MARGIN_IN, MARGIN_OUT = 1.0, 2.2
zb = 0.0
for z in np.arange(100, 500, 0.5):
    if r_env(z) + MARGIN_IN + WALL <= r_inner_annulus(z) - MARGIN_OUT:
        zb = z
ZB = math.floor(zb / 5) * 5.0            # primary baffle front edge
RB_IN = r_env(ZB) + MARGIN_IN            # inner radius at the front edge
RB_IN_BASE = r_env(-20.0) + MARGIN_IN + 1.5   # inner radius where it passes the primary
# secondary shroud: block the ray from the far field edge through the near baffle lip
SHROUD_R_IN = M2_HOLDER_R - 1.5
slope = (RB_IN + rf) / (ZB - zF)
z_crit = zF + (SHROUD_R_IN + rf) / slope
ZS = math.floor((z_crit - 12) / 5) * 5.0  # shroud lower edge (with margin)
out("")
out("Baffling:")
out(f"   Primary baffle tube : conical, front lip at z = {ZB:.0f} mm, lip inner radius {RB_IN:.2f} mm, "
    f"base inner radius {RB_IN_BASE:.2f} mm, wall {WALL} mm")
out(f"   Secondary shroud    : inner radius {SHROUD_R_IN:.1f} mm, from M2 down to z = {ZS:.0f} mm "
    f"(critical z = {z_crit:.1f}) -> length {z2 - ZS:.0f} mm")
out(f"   Perforation         : beam radius at the M1 vertex {r_env(0.0):.2f} mm, hole radius {M1_HOLE / 2:.1f} mm")

# Monte-Carlo: straight lines from the focal surface to the sky in the unfolded system
rng = np.random.default_rng(7)
N = 400000
rr = rf * np.sqrt(rng.random(N)); aa = 2 * math.pi * rng.random(N)
o = np.column_stack([rr * np.cos(aa), rr * np.sin(aa), np.full(N, zF)])
# aim at a disc of radius RB_IN at the baffle lip (the only way out of the baffle)
rt = (RB_IN) * np.sqrt(rng.random(N)); at = 2 * math.pi * rng.random(N)
tgt = np.column_stack([rt * np.cos(at), rt * np.sin(at), np.full(N, ZB)])
d = normalize(tgt - o)

def r_at(z):
    t = (z - o[:, 2]) / d[:, 2]
    P = o + t[:, None] * d
    return np.hypot(P[:, 0], P[:, 1])

blocked = np.zeros(N, bool)
# baffle interior (cone between base and lip)
for z in np.linspace(-20, ZB, 60):
    rin = RB_IN_BASE + (RB_IN - RB_IN_BASE) * (z + 20) / (ZB + 20)
    blocked |= r_at(z) > rin
# secondary shroud + cell: ray is blocked if it is inside shroud radius anywhere between ZS and z2
# (then it runs into the cell / mirror), or crosses the shroud wall
r_s = r_at(ZS); r_2 = r_at(z2)
blocked |= r_s <= M2_HOLDER_R            # enters the shroud mouth or hits its lip
blocked |= r_2 <= M2_HOLDER_R            # hits shroud wall from outside or the cell
blocked |= r_at(TUBE_FRONT_Z) > TUBE_ID / 2
leak = np.count_nonzero(~blocked)
out(f"   Monte-Carlo direct-sky check: {leak} of {N} sampled focal-plane sight lines reach the sky unobstructed")


def in_ellipse(F, minor, major):
    return (F[:, 0] / (major / 2)) ** 2 + (F[:, 1] / (minor / 2)) ** 2 <= 1.0


# Unvignetted throughput check: fraction of aperture rays that clear M2 CA, baffle lip, perforation and all four flats
def clear_fraction(thx, thy, ipd=IPD_NOM):
    t_ = trace(thx, thy, 40, r_in=0.0, ipd=ipd)
    o_, P1_, P2_, d2_ = t_["o"], t_["P1"], t_["P2"], t_["d2"]
    r1 = np.hypot(P1_[:, 0], P1_[:, 1])
    ok = r1 <= D1 / 2
    # entering beam must miss the M2 holder/shroud (shadow)
    tt = (z2 - o_[:, 2]) / t_["d"][:, 2]
    Pin = o_ + tt[:, None] * t_["d"]
    ok &= np.hypot(Pin[:, 0], Pin[:, 1]) > M2_HOLDER_R
    tt = (ZS - o_[:, 2]) / t_["d"][:, 2]
    Pin = o_ + tt[:, None] * t_["d"]
    ok &= np.hypot(Pin[:, 0], Pin[:, 1]) > M2_HOLDER_R
    # M1 -> M2 leg must miss the primary baffle (outside) and enter the shroud mouth
    d1_ = t_["d1"]
    for z in (ZB, ZB * 0.5, 5.0):
        tt = (z - P1_[:, 2]) / d1_[:, 2]
        Pq = P1_ + tt[:, None] * d1_
        rout = RB_IN_BASE + (RB_IN - RB_IN_BASE) * (z + 20) / (ZB + 20) + WALL
        ok &= np.hypot(Pq[:, 0], Pq[:, 1]) > rout
    ok &= np.hypot(P2_[:, 0], P2_[:, 1]) <= M2_CA / 2
    # M2 -> M3 leg must pass inside the baffle and the perforation
    for z in (ZB, 0.0, -20.0):
        tt = (z - P2_[:, 2]) / d2_[:, 2]
        Pq = P2_ + tt[:, None] * d2_
        rin = RB_IN_BASE + (RB_IN - RB_IN_BASE) * (z + 20) / (ZB + 20)
        ok &= np.hypot(Pq[:, 0], Pq[:, 1]) < rin
    # the four flats
    for key, cen, axes, (mn, mj) in (("P3", M3_C, (U45, EY), (M3_MINOR, M3_MAJOR)),
                                     ("P4", t_["M4_C"], (U45, EY), (M4_MINOR, M4_MAJOR)),
                                     ("P5", t_["M5_C"], (T5, EX), (M5_MINOR, M5_MAJOR)),
                                     ("P6", t_["M6_C"], (T6, EX), (M6_MINOR, M6_MAJOR))):
        Fq = np.column_stack([(t_[key] - cen) @ axes[0], (t_[key] - cen) @ axes[1]])
        ok &= in_ellipse(Fq, mn, mj)
    geom = np.count_nonzero(ok) / len(ok)
    ideal = 1 - (2 * M2_HOLDER_R / D1) ** 2
    return geom, ideal


g0, ideal = clear_fraction(0, 0)
g1, _ = clear_fraction(theta_max, 0)
g2, _ = clear_fraction(0, theta_max)
g_ipd = min(min(clear_fraction(tx_, ty_, ipd=i)[0] for tx_, ty_ in ((theta_max, 0), (-theta_max, 0), (0, theta_max), (0, -theta_max)))
            for i in (IPD_MIN, IPD_MAX))
out(f"   Clear-aperture fraction: on-axis {g0 * 100:.2f} % , field edge {g1 * 100:.2f} % / {g2 * 100:.2f} % "
    f"(obstruction-only ideal {ideal * 100:.2f} %)")
out(f"   Worst field-edge clear fraction at the two ends of the IPD range: {g_ipd * 100:.2f} %")

# Throughput: number of reflections and coating budget
R_AL, R_DI = 0.96, 0.99
thru_new = R_AL ** 4 * R_DI ** 2
thru_old = R_AL ** 4
out("")
out("Reflections and coating budget:")
out(f"   6 reflections per side: M1-M4 enhanced aluminium ({R_AL * 100:.0f} % each), M5-M6 dielectric ({R_DI * 100:.0f} % each)")
out(f"   mirror train reflectance {thru_new * 100:.1f} % (was {thru_old * 100:.1f} % with four mirrors): "
    f"{(1 - thru_new / thru_old) * 100:.1f} % less light = {2.5 * math.log10(thru_old / thru_new):.3f} mag")

# ----------------------------------------------------------------------------------------
# 5. Alignment sensitivities (what the adjusters must resolve)
# ----------------------------------------------------------------------------------------
out("")
out("Alignment sensitivities:")
dfoc = []
for dz in (-0.02, 0.02):
    t_ = trace(0, 0, 24, dz2=dz)
    bz, _ = best_focus(t_)
    dfoc.append(bz)
sens = (dfoc[1] - dfoc[0]) / 0.04
arcmin = math.radians(1 / 60)
out(f"   M2 despace -> focus shift: {abs(sens):.1f} mm per mm  (theory m^2+1 = {m * m + 1:.1f})")
out(f"   M3 tilt -> image shift at focal plane: {2 * (L34 + L4F) * arcmin:.3f} mm per arcmin")
out(f"   M4 tilt -> image shift at focal plane: {2 * L4F * arcmin:.3f} mm per arcmin")
out(f"   M5 tilt -> image shift at focal plane: {2 * (L56 + L6F) * arcmin:.3f} mm per arcmin  (user image-merge adjustment)")
out(f"   M6 tilt -> image shift at focal plane: {2 * L6F * arcmin:.3f} mm per arcmin")
# focus change over the IPD range: the carriage carries M4, M5, M6 and the eyepiece, only M3 -> M4 changes
foc_ipd = []
for i in (IPD_MIN, IPD_MAX):
    bz, _ = best_focus(trace(0, 0, 16, ipd=i), -8, 8, 3201)
    foc_ipd.append(bz)
out(f"   IPD {IPD_MIN:.0f} -> {IPD_MAX:.0f} mm moves the focus by {foc_ipd[0]:+.2f} .. {foc_ipd[1]:+.2f} mm along the eyepiece axis "
    f"-> taken up by the helical focusers")

# Eyepiece table
out("")
out("Eyepiece table (1.25-in format):")
for fe, afov in ((40, 43), (32, 52), (24, 68), (19, 68), (13, 82), (10, 72)):
    mag = EFL / fe
    # field stop = focal length x apparent field in radians, limited by the barrel.  (An earlier version
    # used 0.93 * 2 f tan(A/2), which overstated the stop of the 19, 13 and 10 mm eyepieces.)
    tf = min(FIELD_DIA, fe * math.radians(afov)) / EFL
    out(f"   {fe:>2d} mm : {mag:5.0f}x , exit pupil {D1 / mag:4.2f} mm , true field {math.degrees(tf) * 60:5.1f} arcmin")

# ----------------------------------------------------------------------------------------
# 6. Ray sets for the light-path visualisation in the 3D model
# ----------------------------------------------------------------------------------------
n3_, M4c, M5c, M6c, Fc = fold_geometry(IPD_NOM, 1)
vis = []
for rfrac in (0.42, 0.62, 0.80, 0.97):
    for ang_deg in (0, 45, 90, 135, 180, 225, 270, 315):
        r = rfrac * D1 / 2
        a = math.radians(ang_deg)
        o_ = np.array([[r * math.cos(a), r * math.sin(a), 1400.0]])
        d_ = np.array([[0.0, 0.0, -1.0]])
        P1_, n1_ = hit_conic(o_, d_, 0.0, R1, K1, +1)
        d1_ = reflect(d_, n1_)
        P2_, n2_ = hit_conic(P1_, d1_, z2, R2, K2, -1)
        d2_ = reflect(d1_, n2_)
        P3_ = hit_plane(P2_, d2_, M3_C, n3_)
        d3_ = reflect(d2_, n3_)
        P4_ = hit_plane(P3_, d3_, M4c, n3_)
        d4_ = reflect(d3_, n3_)
        P5_ = hit_plane(P4_, d4_, M5c, N5)
        d5_ = reflect(d4_, N5)
        P6_ = hit_plane(P5_, d5_, M6c, N6)
        d6_ = reflect(d5_, N6)
        PF_ = hit_plane(P6_, d6_, Fc, D6)
        start = np.array([[o_[0, 0], o_[0, 1], TUBE_FRONT_Z + 180.0]])
        vis.append([list(map(float, v[0])) for v in (start, P1_, P2_, P3_, P4_, P5_, P6_, PF_)])

design = dict(
    D1=D1, F1=F1, f1=f1, R1=R1, K1=K1, m=m, S=S, IPD_NOM=IPD_NOM, IPD_MIN=IPD_MIN, IPD_MAX=IPD_MAX,
    Z3=Z3, L34=L34, L45=L45, L56=L56, L6F=L6F, L4F=L4F, B=B, p=p, q=q, z2=z2, f2=f2, R2=R2, K2=K2, EFL=EFL, FNUM=FNUM,
    DIAG_DEG=DIAG_DEG, PHI5_DEG=PHI5_DEG, D5=D5.tolist(), D6=D6.tolist(), N5=N5.tolist(), N6=N6.tolist(),
    T5=T5.tolist(), T6=T6.tolist(), E_V=E_V.tolist(), INC5=INC5, INC6=INC6,
    FIELD_DIA=FIELD_DIA, M2_CA=M2_CA, M2_DIA=M2_DIA, M2_HOLDER_R=M2_HOLDER_R, M2_THICK=M2_THICK,
    M3_MINOR=M3_MINOR, M3_MAJOR=M3_MAJOR, M3_THICK=M3_THICK, M4_MINOR=M4_MINOR, M4_MAJOR=M4_MAJOR,
    M4_THICK=M4_THICK, M5_MINOR=M5_MINOR, M5_MAJOR=M5_MAJOR, M5_THICK=M5_THICK,
    M6_MINOR=M6_MINOR, M6_MAJOR=M6_MAJOR, M6_THICK=M6_THICK,
    M1_HOLE=M1_HOLE, M1_EDGE_THICK=M1_EDGE_THICK, M1_BLANK=412.0,
    TUBE_ID=TUBE_ID, TUBE_FRONT_Z=TUBE_FRONT_Z,
    ZB=ZB, RB_IN=RB_IN, RB_IN_BASE=RB_IN_BASE, BAFFLE_WALL=WALL, ZS=ZS, SHROUD_R_IN=SHROUD_R_IN,
    obstruction=obs, rms_on_axis_um=rms0 * 1000, field=results_field, erect=bool(erect), orientation=orient,
    single_mirror_orientation=[[float(ixs[0]), float(ixs[1])], [float(iys[0]), float(iys[1])]],
    stray_leaks=int(leak), clear_on_axis=g0, clear_edge=min(g1, g2), clear_edge_ipd=g_ipd, sizes_ok=bool(sizes_ok),
    reflections=6, throughput=thru_new, throughput_4mirror=thru_old, focus_shift_ipd=foc_ipd, vis_rays=vis,
)

outdir = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith(".py") else "."
os.makedirs(outdir, exist_ok=True)
with open(os.path.join(outdir, "optical_design.json"), "w") as f:
    json.dump(design, f, indent=1)
with open(os.path.join(outdir, "optical_design_report.txt"), "w") as f:
    f.write("\n".join(report) + "\n")
out("")
out("wrote " + os.path.join(outdir, "optical_design.json"))
if not (erect and sizes_ok and leak == 0):
    out("*** DESIGN CHECK FAILED ***")
