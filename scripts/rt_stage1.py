"""
rt_stage1.py -- (A) validation of the ray tracer against known cases, (B) the objective alone.

Run:  python rt_stage1.py <output_dir>
Writes <output_dir>/results/stage1.json and figures into <output_dir>/figures.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt_core import (Surface, frame, trace, unit, plane_uv, rms_radius, opl_to_sphere, wavefront, strehl,
                     grid_pupil, hex_pupil, sunflower_pupil, abcd, index, abbe, ARCMIN)
from rt_gb16 import (Channel, field_angle, nearest_point, plossl_prescription, D1, R1, K1, R2, K2, Z2, F1, RAP,
                     M2_HOLDER_R, M1_HOLE, FIELD_DIA, IPD_MIN, IPD_NOM, IPD_MAX, R_REF, XP_DIA, XP_FROM_M2,
                     Q_NOM, WLS, D6)
from rt_plot import (plt, style, bare, scale_bar, save, INK, INK2, GRID, AXIS, WL_COL, WL_MARK, SERIES, DIVERGE)

OUT = sys.argv[1] if len(sys.argv) > 1 else "verification"
FIG = os.path.join(OUT, "figures")
RES = os.path.join(OUT, "results")
os.makedirs(FIG, exist_ok=True)
os.makedirs(RES, exist_ok=True)
style()
res = {}
X, Y, Z = np.eye(3)


def say(*a):
    print(*a)
    sys.stdout.flush()


# ===================================================================================================
# A. VALIDATION
# ===================================================================================================
say("A. validation")
val = []


def check(name, got, expect, tol, unit_="", rel=True, note=""):
    err = abs(got - expect) / (abs(expect) if (rel and expect != 0) else 1.0)
    ok = bool(err <= tol)
    val.append(dict(name=name, got=float(got), expect=float(expect), err=float(err), tol=tol, rel=rel, unit=unit_,
                    ok=ok, note=note))
    say(f"   [{'ok' if ok else 'FAIL'}] {name}: traced {got:.6g}, expected {expect:.6g} {unit_}")
    return ok


def parab(D, F, theta, pup):
    """Bare paraboloid, aperture stop at the mirror, star at field angle theta (in the y-z plane)."""
    f = D * F
    m = Surface("P", [0, 0, 0], frame(Z, X), c=1 / (2 * f), k=-1.0)
    d = -unit([0.0, math.tan(theta), 1.0])
    e2 = np.cross(X, d)
    pup = np.atleast_2d(np.asarray(pup, float))
    o = (D / 2) * (pup[:, :1] * X + pup[:, 1:2] * e2) - 3 * f * d
    P, dd, opl, ok, rec = trace([m], o, np.repeat(d[None], len(o), 0))
    return P, dd, opl, f


# A1: perfect on-axis image of the f/2 paraboloid
P, dd, opl, f = parab(D1, 2.0, 0.0, hex_pupil(12))
uv = plane_uv(P, dd, f * Z, Z, X, Y)
r_on = rms_radius(uv)[0]
W = opl_to_sphere(P, dd, opl, f * Z, f)
check("f/2 paraboloid, on-axis RMS spot radius", r_on * 1e3, 0.0, 1e-6, "um", rel=False,
      note="a paraboloid images an axial star perfectly")
check("f/2 paraboloid, on-axis RMS wavefront error", (W - W.mean()).std() * 1e6, 0.0, 1e-3, "nm", rel=False)

# A2: off-axis coma against the analytic value
five = [[0, 0], [0, 1], [0, -1], [1, 0], [-1, 0]]
coma_rows = []
for F in (8.0, 4.0, 2.0):
    th = math.radians(0.02)
    P, dd, opl, f = parab(D1, F, th, five)
    v = plane_uv(P, dd, f * Z, Z, X, Y)[:, 1]
    cs = abs(v[3] - v[0])
    ct = abs((v[1] + v[2]) / 2 - v[0])
    cs_th = math.tan(th) * f / (16 * F * F)
    check(f"f/{F:g} paraboloid, sagittal coma at 0.02 deg", cs * 1e3, cs_th * 1e3, 2e-4, "um",
          note="theta f / (16 F^2), exact in aperture")
    check(f"f/{F:g} paraboloid, tangential coma at 0.02 deg", ct * 1e3, 3 * cs_th * 1e3,
          0.002 if F >= 8 else (0.008 if F >= 4 else 0.03), "um",
          note="3 theta f / (16 F^2) is third-order theory; faster mirrors add higher orders")
    coma_rows.append(dict(F=F, cs=cs * 1e3, cs_th=cs_th * 1e3, ct=ct * 1e3, ct_th=3 * cs_th * 1e3))
res["coma_rows"] = coma_rows

# A3: RMS wavefront error of that coma (f/8) against theory  W131 / (6 sqrt 2),  W131 = theta f / (32 F^3)
F, th = 8.0, math.radians(0.02)
pup = grid_pupil(72)
P, dd, opl, f = parab(D1, F, th, pup)
Pc, dc, _, _ = parab(D1, F, th, [[0, 0]])
C0 = np.array([*plane_uv(Pc, dc, f * Z, Z, X, Y)[0], f])
Wc, _, _ = wavefront(P, dd, opl, np.ones(len(P), bool), C0, Z, X, Y, f, refocus=True)
check("f/8 paraboloid, RMS wavefront of coma at 0.02 deg", Wc.std() * 1e6,
      math.tan(th) * f / (32 * F ** 3) / (6 * math.sqrt(2)) * 1e6, 0.01, "nm")

# A4: classical Gregorian (this telescope, full unobstructed pupil)
EXACT = {"M2": dict(dR=418.6157575757575 - R2, dK=-0.5377777777777777 - K2, dz=1054.3090909090909 - Z2)}
chx = Channel(1, pert=EXACT)
r = chx.trace(0, 0, hex_pupil(12), apertures=False)
Fb = nearest_point(r.P, r.d)
uv = plane_uv(r.P, r.d, Fb, chx.a, chx.eu, chx.ev)
check("Gregorian (unrounded prescription), on-axis RMS spot radius", rms_radius(uv)[0] * 1e3, 0.0, 1e-5, "um",
      rel=False, note="paraboloid + ellipsoid with its foci at prime focus and final focus is stigmatic")
check("Gregorian, focal point: distance from the design focal point", np.linalg.norm(Fb - chx.F) * 1e3, 0.0, 0.01,
      "um", rel=False, note="design value (-202.500, 102.535, -208.528) mm in telescope coordinates")
th = 1e-4
efl = chx.uv(chx.chief(0, th))[0][1] / math.tan(th)
check("Gregorian, effective focal length", efl, F1 * 6.5, 1e-5, "mm", note="f1 x secondary magnification")
FNO = efl / D1
th = math.radians(0.02)
r5 = chx.trace(0, th, five, apertures=False)
v = chx.uv(r5)[:, 1]
cs_th = math.tan(th) * efl / (16 * FNO ** 2)
check("Gregorian, sagittal coma at 0.02 deg", abs(v[3] - v[0]) * 1e3, cs_th * 1e3, 0.01, "um",
      note="a classical Gregorian has the coma of a paraboloid of the same focal length")
check("Gregorian, tangential coma at 0.02 deg", abs((v[1] + v[2]) / 2 - v[0]) * 1e3, 3 * cs_th * 1e3, 0.01, "um")

# A5: defocus -> wavefront and Strehl, against closed forms
r = chx.trace(0, 0, [[0, 0], [1, 0]], apertures=False)
cosU = float(r.d[1] @ r.d[0])
dfc = 0.2
Wd = opl_to_sphere(r.P, r.d, r.opl, Fb + dfc * chx.a, R_REF)
w020 = abs(Wd[1] - Wd[0])
check("0.2 mm defocus at f/13: edge-to-centre wavefront", w020 * 1e6, dfc * (1 - cosU) * 1e6, 1e-3, "nm",
      note="delta (1 - cos U); the paraxial form delta / 8F^2 gives %.2f nm" % (dfc / (8 * FNO ** 2) * 1e6))
g = grid_pupil(96)
r = chx.trace(0, 0, g, apertures=False)
Wd = opl_to_sphere(r.P, r.d, r.opl, Fb + dfc * chx.a, R_REF)
x = math.pi * w020 / 550e-6
check("Strehl of that defocus, full circular pupil, 550 nm", strehl(Wd - Wd.mean(), 550), (math.sin(x) / x) ** 2,
      0.003, "", note="sinc^2(pi W020 / lambda)")
r = chx.trace(0, 0, g)
Wd = opl_to_sphere(r.P, r.d, r.opl, Fb + dfc * chx.a, R_REF)[r.ok]
eps = 2 * M2_HOLDER_R / D1
x = math.pi * w020 * (1 - eps ** 2) / 550e-6
check("Strehl of that defocus, obstructed pupil, 550 nm", strehl(Wd - Wd.mean(), 550), (math.sin(x) / x) ** 2,
      0.004, "", note="sinc^2(pi W020 (1 - eps^2) / lambda), eps = 0.34")
check("Transmitted fraction of the aperture on axis", r.ok.mean(), 1 - eps ** 2, 0.003, "",
      note="1 - (138 / 406.4)^2")

# A6: refraction
for gname, nd, vd in (("N-BK7", 1.51680, 64.17), ("F2", 1.62004, 36.37)):
    n, v_ = abbe(gname)
    check(f"{gname} index nd from the Sellmeier formula", n, nd, 2e-5, "", rel=False, note="catalogue value")
    check(f"{gname} Abbe number", v_, vd, 0.02, "", rel=False, note="catalogue value")
n = index("N-BK7", 587.5618)
Ra, Rb, t = 60.0, -60.0, 8.0
f_th = 1.0 / ((n - 1) * (1 / Ra - 1 / Rb + (n - 1) * t / (n * Ra * Rb)))
bfd_th = f_th * (1 - (n - 1) * t / (n * Ra))
lens = [Surface("a", [0, 0, 0], frame(Z, X), c=1 / Ra, kind="refract", glass="N-BK7"),
        Surface("b", [0, 0, t], frame(Z, X), c=1 / Rb, kind="refract", glass=None)]
h = 0.02
P, dd, _, _, _ = trace(lens, np.array([[0.0, h, -50.0]]), np.array([[0.0, 0.0, 1.0]]), 587.5618)
u = dd[0, 1] / dd[0, 2]
check("Thick biconvex lens, focal length by real ray", -h / u, f_th, 1e-6, "mm", note="thick-lens formula")
check("Thick biconvex lens, back focal distance", (P[0, 2] - P[0, 1] / u) - t, bfd_th, 1e-6, "mm")
e_, f_, b_ = abcd([(1 / Ra, t, "N-BK7"), (1 / Rb, 0.0, None)], 587.5618)
check("Same lens by the paraxial matrix code", e_, f_th, 1e-9, "mm")

# A7: independent agreement with the design script (which used an unobstructed pupil and its own code)
thx, thy = field_angle(1.0, 0.0, efl)
r = chx.trace(thx, thy, sunflower_pupil(1728), apertures=False)
flat = rms_radius(chx.uv(r))[0] * 1e3
dzs = np.arange(-1.0, 1.5001, 0.005)
rr = [rms_radius(chx.uv(r, dz))[0] for dz in dzs]
check("Field edge RMS spot radius, flat focal plane (design script: 11.99)", flat, 11.99, 0.01, "um")
check("Field edge RMS spot radius, best focus (design script: 4.51)", min(rr) * 1e3, 4.51, 0.01, "um")
check("Field edge best-focus position (design script: +0.41)", float(dzs[int(np.argmin(rr))]), 0.41, 0.011, "mm",
      rel=False)
res["validation"] = val
res["validation_all_ok"] = all(v["ok"] for v in val)
say("   all validation checks passed:", res["validation_all_ok"])

# ===================================================================================================
# B. OBJECTIVE ALONE (published, rounded prescription)
# ===================================================================================================
say("B. objective")
ch = Channel(1)
r = ch.trace(0, 0, grid_pupil(64))
W, C, sh = wavefront(r.P, r.d, r.opl, r.ok, ch.F, ch.a, ch.eu, ch.ev, R_REF, refocus=True)
FOC0 = float(sh @ ch.a)                  # where the published prescription actually focuses
ch = Channel(1, refocus=FOC0)            # eyepiece focal plane set on the axial image
th = 1e-4
EFL = float(ch.uv(ch.chief(0, th))[0][1] / math.tan(th))
EFLx = float(ch.uv(ch.chief(th, 0))[0][0] / math.tan(th))
FNO = EFL / D1
rm = ch.trace(0, 0, [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]], apertures=False)
FNO_work = 1.0 / (2 * math.sin(math.acos(float(np.mean(rm.d[1:] @ rm.d[0])))))
res["first_order"] = dict(efl=EFL, efl_x=EFLx, fno=FNO, fno_working=FNO_work, focus_offset_mm=FOC0,
                          plate_scale=206264.806 / EFL, field_dia=FIELD_DIA,
                          field_arcmin=2 * math.degrees(math.atan(FIELD_DIA / 2 / EFL)) * 60,
                          obstruction_dia=2 * M2_HOLDER_R / D1, obstruction_area=(2 * M2_HOLDER_R / D1) ** 2,
                          xp_dia=XP_DIA, xp_to_focus=R_REF, q=Q_NOM,
                          airy_um={str(int(w)): 1.22 * w * 1e-3 * FNO for w in WLS},
                          depth_of_focus_mm=2 * 550e-6 * FNO ** 2)
say(f"   EFL {EFL:.2f} mm, f/{FNO:.3f}, focus {FOC0 * 1e3:+.1f} um from the nominal plane")

FR = [0.0, 0.5, 0.7, 1.0]
SPOT_PUP = hex_pupil(18)
WF_PUP = grid_pupil(72)


def decompose(W, pup):
    """How much each low-order aberration contributes to the RMS wavefront error (quadrature)."""
    x, y = pup[:, 0], pup[:, 1]
    r2 = x * x + y * y
    groups = [("tilt", [np.ones_like(x), x, y]), ("field curvature (defocus)", [r2]),
              ("astigmatism", [x * x - y * y, 2 * x * y]), ("coma", [r2 * x, r2 * y]),
              ("spherical", [r2 * r2])]
    cols, out, prev = [], {}, None
    for name, cs in groups:
        cols += cs
        A = np.column_stack(cols)
        rms = float((W - A @ np.linalg.lstsq(A, W, rcond=None)[0]).std())
        if prev is not None:
            out[name] = math.sqrt(max(prev ** 2 - rms ** 2, 0.0)) * 1e6
        prev = rms
    out["higher order"] = prev * 1e6
    return out


def field_eval(chn, frac, az=90.0):
    thx, thy = field_angle(frac, az, EFL)
    Ci = chn.image_point(thx, thy)
    rs = chn.trace(thx, thy, SPOT_PUP)
    uvc = chn.uv(chn.chief(thx, thy))[0]
    uv = chn.uv(rs)
    rms_flat, cen = rms_radius(uv, rs.ok)
    geo = float(np.max(np.linalg.norm(uv[rs.ok] - cen, axis=1)))
    dzs = np.arange(-1.0, 1.5001, 0.005)
    rr = np.array([rms_radius(chn.uv(rs, dz), rs.ok)[0] for dz in dzs])
    rw = chn.trace(thx, thy, WF_PUP)
    Wf, Cf, shf = wavefront(rw.P, rw.d, rw.opl, rw.ok, Ci, chn.a, chn.eu, chn.ev, R_REF, refocus=False)
    Wb, Cb, shb = wavefront(rw.P, rw.d, rw.opl, rw.ok, Ci, chn.a, chn.eu, chn.ev, R_REF, refocus=True)
    return dict(frac=frac, az=az, theta_arcmin=math.degrees(math.hypot(thx, thy)) * 60,
                image_mm=float(np.linalg.norm(uvc)), uvc=uvc.tolist(),
                rms_flat_um=rms_flat * 1e3, geo_flat_um=geo * 1e3, rms_best_um=float(rr.min()) * 1e3,
                dz_best_spot=float(dzs[int(rr.argmin())]),
                wfe_flat_nm=float(Wf.std()) * 1e6, pv_flat_nm=float(np.ptp(Wf)) * 1e6,
                wfe_best_nm=float(Wb.std()) * 1e6, pv_best_nm=float(np.ptp(Wb)) * 1e6,
                dz_best_wf=float(shb @ chn.a), transmitted=float(rw.ok.mean()),
                strehl_flat={str(int(w)): strehl(Wf, w) for w in WLS + (550.0,)},
                strehl_best={str(int(w)): strehl(Wb, w) for w in WLS + (550.0,)},
                parts=decompose(Wf, rw.pup[rw.ok])), (thx, thy, rs, uv, cen, rw, Wf, Wb, Cf, Cb)


fields, keep = [], []
for fr in FR:
    d_, k_ = field_eval(ch, fr)
    fields.append(d_)
    keep.append(k_)
    say(f"   field {fr:.1f}: spot RMS {d_['rms_flat_um']:.2f} um flat / {d_['rms_best_um']:.2f} best ; "
        f"WFE {d_['wfe_flat_nm']:.1f} nm flat / {d_['wfe_best_nm']:.1f} best ; Strehl588 "
        f"{d_['strehl_flat']['588']:.3f} / {d_['strehl_best']['588']:.3f} ; dz {d_['dz_best_wf']:+.3f}")
res["fields"] = fields
# the same at other azimuths (the mirrors are symmetric; only the elliptical flats and baffles are not)
res["fields_az"] = [field_eval(ch, 1.0, az)[0] for az in (0.0, 180.0, 270.0)]

# what-if: coma-free (aplanatic) conic constants, nothing else changed.  Third-order formulas for a
# two-mirror aplanat (m negative for a Gregorian, beta = back focal distance / f1), then checked by trace.
m_g, beta = -Q_NOM / (Z2 - F1), (Q_NOM - Z2) / F1
K1a = -1 - 2 * (1 + beta) / (m_g ** 2 * (m_g - beta))
K2a = -((m_g + 1) / (m_g - 1)) ** 2 - 2 * m_g * (m_g + 1) / ((m_g - beta) * (m_g - 1) ** 3)
pa = {"M1": dict(dK=K1a - K1), "M2": dict(dK=K2a - K2)}
ca = Channel(1, pert=pa)
ra = ca.trace(0, 0, grid_pupil(64))
Wa, _, sha = wavefront(ra.P, ra.d, ra.opl, ra.ok, ca.F, ca.a, ca.eu, ca.ev, R_REF, refocus=True)
ca = Channel(1, pert=pa, refocus=float(sha @ ca.a))
res["aplanatic"] = dict(K1=K1a, K2=K2a, on_axis_wfe_nm=float(Wa.std()) * 1e6, fields=[field_eval(ca, fr)[0] for fr in FR])
say(f"   what-if aplanatic conics K1 {K1a:.5f}, K2 {K2a:.5f}: on-axis WFE {Wa.std() * 1e6:.3f} nm; field edge "
    f"WFE {res['aplanatic']['fields'][-1]['wfe_flat_nm']:.1f} flat / {res['aplanatic']['fields'][-1]['wfe_best_nm']:.1f} nm best, "
    f"spot {res['aplanatic']['fields'][-1]['rms_best_um']:.2f} um best")

# pass / fail table for the objective
pf = []
for d_ in fields:
    for w in WLS:
        airy = 1.22 * w * 1e-3 * FNO
        lim = w / 14.0
        big = max(d_["parts"], key=lambda k: d_["parts"][k])
        pf.append(dict(frac=d_["frac"], wl=w, airy_um=airy, rms_flat_um=d_["rms_flat_um"], rms_best_um=d_["rms_best_um"],
                       spot_flat_ok=bool(d_["rms_flat_um"] <= airy), spot_best_ok=bool(d_["rms_best_um"] <= airy),
                       wfe_lim_nm=lim, wfe_flat_nm=d_["wfe_flat_nm"], wfe_best_nm=d_["wfe_best_nm"],
                       wfe_flat_ok=bool(d_["wfe_flat_nm"] <= lim), wfe_best_ok=bool(d_["wfe_best_nm"] <= lim),
                       strehl_flat=d_["strehl_flat"][str(int(w))], strehl_best=d_["strehl_best"][str(int(w))],
                       limiting=big))
res["objective_passfail"] = pf

# ---- relative illumination and what clips first -------------------------------------------------
say("   illumination")
ILL_PUP = sunflower_pupil(24000)
radii = np.arange(0.0, 20.01, 0.5)
ill = {}
for ipd in (IPD_MIN, IPD_NOM, IPD_MAX):
    c = Channel(1, ipd=ipd, refocus=FOC0)
    base = c.trace(0, 0, ILL_PUP).ok.mean()
    ill[str(int(ipd))] = {}
    for az in (0.0, 90.0, 180.0, 270.0):
        row = []
        for rmm in radii:
            thx, thy = field_angle(rmm / (FIELD_DIA / 2), az, EFL)
            row.append(float(c.trace(thx, thy, ILL_PUP).ok.mean() / base))
        ill[str(int(ipd))][str(int(az))] = row
res["illumination"] = dict(radii=radii.tolist(), rel=ill, on_axis_clear=float(ch.trace(0, 0, ILL_PUP).ok.mean()))
# breakdown at the edge of the 27 mm field (nominal eye spacing): light lost at each item, by itself
brk = {}
for az in (0.0, 90.0, 180.0, 270.0):
    thx, thy = field_angle(1.0, az, EFL)
    o, d = ch.launch(thx, thy, ILL_PUP)
    _, _, _, okseq, rec = trace(ch.mirrors, o, d)
    items = {f"{s.name} aperture": rec[i]["inside"] for i, s in enumerate(ch.mirrors)}
    items.update(ch.obstruction_masks(o, d, rec))
    brk[str(int(az))] = {k: float(1 - v.mean()) for k, v in items.items()}
res["illumination_breakdown_edge"] = brk
worst_edge = min(min(v[str(int(a))][int(round(FIELD_DIA))] for a in (0, 90, 180, 270)) for v in ill.values())

# ===================================================================================================
# Figures
# ===================================================================================================
say("   figures")

# -- layout ---------------------------------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.6), gridspec_kw=dict(width_ratios=[1.55, 1]))
LAB_OFF = {0: {"M1": (6, 6), "M2": (-6, 8), "M3": (8, 2), "M4": (8, 6), "focus": (-34, -4)},
           1: {"M1": (6, 6), "M3": (4, -12), "M4": (-18, -12), "M5": (-22, 4), "M6": (6, 5), "focus": (6, -3)}}
for ax, (hi, lab), fan in ((axs[0], (0, "x (mm)"), [[t, 0] for t in (-1, -0.6, 0.6, 1)]),
                           (axs[1], (1, "y (mm), up"), [[0, t] for t in (-1, -0.6, 0.6, 1)])):
    rs = ch.trace(0, 0, fan, apertures=False)
    pts = [rs.o0 - 250 * rs.d0 * 0] + [q["P"] for q in rs.rec] + [rs.P + ((ch.F - rs.P) @ ch.a)[:, None] / (rs.d @ ch.a)[:, None] * rs.d]
    pts = [p_ - ch.c0 for p_ in pts]
    for i in range(len(fan)):
        ax.plot([p_[i, 2] for p_ in pts], [p_[i, hi] for p_ in pts], color=SERIES[0], lw=0.7)
    for j, s in enumerate(ch.mirrors):
        q = s.origin - ch.c0
        ax.plot(q[2], q[hi], "o", ms=3.2, color=INK)
        if s.name in LAB_OFF[hi]:
            ax.annotate(s.name, (q[2], q[hi]), textcoords="offset points", xytext=LAB_OFF[hi][s.name],
                        fontsize=7.5, color=INK)
    q = ch.F - ch.c0
    ax.plot(q[2], q[hi], "s", ms=3.2, color=SERIES[1])
    ax.annotate("M5, M6, focus" if hi == 0 else "focus", (q[2], q[hi]), textcoords="offset points",
                xytext=(-58, -14) if hi == 0 else LAB_OFF[1]["focus"], fontsize=7.5, color=INK)
    ax.set_xlabel("z (mm), sky to the right")
    ax.set_ylabel(lab)
    ax.set_aspect("equal")
axs[0].set_xlim(-330, 1500)
axs[0].set_ylim(-290, 240)
axs[0].set_title("Top view (x-z): M3 and M4 fold the beam to the eye spacing", loc="left")
axs[1].set_xlim(-330, 60)
axs[1].set_ylim(-60, 140)
axs[1].set_title("Side view near the eyepiece (y-z): M5 and M6", loc="left")
save(fig, os.path.join(FIG, "layout.png"))

# -- spot diagrams: 4 fields x 4 wavelengths ------------------------------------------------------
LIM = 34.0
fig, axs = plt.subplots(4, 4, figsize=(7.6, 8.0))
for i, (d_, k_) in enumerate(zip(fields, keep)):
    thx, thy, rs, uv, cen, *_ = k_
    pts = (uv[rs.ok] - cen) * 1e3
    for j, w in enumerate(WLS):
        ax = axs[i, j]
        bare(ax)
        ax.scatter(pts[:, 0], pts[:, 1], s=1.6, color=WL_COL[int(w)], marker=WL_MARK[int(w)], linewidths=0)
        ax.add_patch(plt.Circle((0, 0), 1.22 * w * 1e-3 * FNO, fill=False, ec=INK, lw=0.9))
        ax.set_xlim(-LIM, LIM)
        ax.set_ylim(-LIM, LIM)
        ax.text(0.04, 0.95, f"RMS {d_['rms_flat_um']:.1f} µm", transform=ax.transAxes, va="top", fontsize=7, color=INK2)
        scale_bar(ax, 20, "20 µm", LIM)
        if i == 0:
            ax.set_title(f"{int(w)} nm   Airy radius {1.22 * w * 1e-3 * FNO:.1f} µm", fontsize=8)
        if j == 0:
            ax.set_ylabel(f"{d_['frac']:.1f} field\n{d_['image_mm']:.2f} mm, {d_['theta_arcmin']:.1f}′", color=INK,
                          fontsize=8)
fig.suptitle("Objective alone at the eyepiece focal plane. Circle: Airy disc (first dark ring)", x=0.01, ha="left",
             fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.97))
save(fig, os.path.join(FIG, "obj_spots.png"))

# -- through focus ------------------------------------------------------------------------------
DZ = [-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8]
LIM2 = 42.0
fig, axs = plt.subplots(4, len(DZ), figsize=(9.6, 5.9))
for i, (d_, k_) in enumerate(zip(fields, keep)):
    thx, thy, rs, *_ = k_
    for j, dz in enumerate(DZ):
        ax = axs[i, j]
        bare(ax)
        uvz = ch.uv(rs, dz)
        rq, cq = rms_radius(uvz, rs.ok)
        pts = (uvz[rs.ok] - cq) * 1e3
        ax.scatter(pts[:, 0], pts[:, 1], s=1.2, color=SERIES[0], linewidths=0)
        ax.add_patch(plt.Circle((0, 0), 1.22 * 507e-3 * FNO, fill=False, ec=INK, lw=0.9))
        ax.set_xlim(-LIM2, LIM2)
        ax.set_ylim(-LIM2, LIM2)
        ax.text(0.05, 0.95, f"{rq * 1e3:.1f}", transform=ax.transAxes, va="top", fontsize=7, color=INK2)
        if i == 0:
            ax.set_title(f"{dz:+.1f} mm", fontsize=8)
        if j == 0:
            ax.set_ylabel(f"{d_['frac']:.1f} field", color=INK, fontsize=8)
        if i == 3 and j == 0:
            scale_bar(ax, 20, "20 µm", LIM2)
fig.suptitle("Through focus (positive = toward the eyepiece). Number: RMS radius in µm. Circle: Airy disc at 507 nm",
             x=0.01, ha="left", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96))
save(fig, os.path.join(FIG, "obj_through_focus.png"))

# -- ray fans ---------------------------------------------------------------------------------------
tt = np.linspace(-1, 1, 161)
fig, axs = plt.subplots(4, 4, figsize=(9.6, 7.6), sharex=True)
titles = ["Tangential ray error (µm)", "Sagittal ray error (µm)", "Tangential OPD (waves, 588 nm)",
          "Sagittal OPD (waves, 588 nm)"]
for i, (d_, k_) in enumerate(zip(fields, keep)):
    thx, thy, rs, uv, cen, rw, Wf, Wb, Cf, Cb = k_
    dzb = d_["dz_best_wf"]
    chief = ch.chief(thx, thy)
    mean_f = opl_to_sphere(rw.P, rw.d, rw.opl, Cf, R_REF)[rw.ok].mean()
    mean_b = opl_to_sphere(rw.P, rw.d, rw.opl, Cb, R_REF)[rw.ok].mean()
    for kk, (fan, comp) in enumerate((([[0, t] for t in tt], 1), ([[t, 0] for t in tt], 0))):
        rf = ch.trace(thx, thy, fan)
        m = rf.ok
        for dz, col, lab, Cc, mean_ in ((0.0, SERIES[0], "at the eyepiece focal plane", Cf, mean_f),
                                        (dzb, SERIES[1], "refocused for this field point", Cb, mean_b)):
            e = (ch.uv(rf, dz) - ch.uv(chief, dz)[0])[:, comp] * 1e3
            opd = (opl_to_sphere(rf.P, rf.d, rf.opl, Cc, R_REF) - mean_) / 588e-6
            for ax, yv in ((axs[i, kk], e), (axs[i, 2 + kk], opd)):
                yv = np.where(m, yv, np.nan)
                ax.plot(tt, yv, color=col, lw=1.5, label=lab if (i == 0 and kk == 0 and ax is axs[0, 0]) else None)
    for j in range(4):
        axs[i, j].axhline(0, color=AXIS, lw=0.8)
        lo, hi = axs[i, j].get_ylim()
        floor = 1.0 if j < 2 else 0.02          # do not blow numerical zero up to full scale
        if max(abs(lo), abs(hi)) < floor:
            axs[i, j].set_ylim(-floor, floor)
        if i == 0:
            axs[i, j].set_title(titles[j], fontsize=8.5, loc="left")
        if i == 3:
            axs[i, j].set_xlabel("pupil coordinate")
    axs[i, 0].set_ylabel(f"{d_['frac']:.1f} field", color=INK)
fig.legend(loc="upper right", ncol=2, bbox_to_anchor=(0.99, 1.0))
fig.suptitle("Ray fans, objective alone (gap in the middle = central obstruction)", x=0.01, ha="left", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96))
save(fig, os.path.join(FIG, "obj_fans.png"))

# -- wavefront maps ---------------------------------------------------------------------------------
n = 72
g = (np.arange(n) + 0.5) / n * 2 - 1
GX, GY = np.meshgrid(g, g)
inside = GX * GX + GY * GY <= 1.0
fig, axs = plt.subplots(2, 4, figsize=(9.6, 4.9))
for row, (key, ttl) in enumerate(((6, "at the eyepiece focal plane"), (7, "refocused for each field point"))):
    vmax = max(np.abs(k_[key]).max() for k_ in keep) / 588e-6
    for i, (d_, k_) in enumerate(zip(fields, keep)):
        rw = k_[5]
        img = np.full(n * n, np.nan)
        idx = np.flatnonzero(inside.ravel())[rw.ok]
        img[idx] = k_[key] / 588e-6
        ax = axs[row, i]
        im = ax.imshow(img.reshape(n, n), origin="lower", extent=(-1, 1, -1, 1), cmap=DIVERGE, vmin=-vmax, vmax=vmax)
        bare(ax)
        rmsnm = d_["wfe_flat_nm"] if row == 0 else d_["wfe_best_nm"]
        ax.set_title(f"{d_['frac']:.1f} field   RMS {rmsnm:.1f} nm = λ/{588 / max(rmsnm, 1e-9):.1f}" if rmsnm > 0.5 else
                     f"{d_['frac']:.1f} field   RMS {rmsnm:.2f} nm", fontsize=8)
        if i == 0:
            ax.set_ylabel(ttl, color=INK, fontsize=8)
    cb = fig.colorbar(im, ax=axs[row, :], fraction=0.018, pad=0.015)
    cb.set_label("waves at 588 nm", fontsize=7.5)
    cb.outline.set_visible(False)
fig.suptitle("Wavefront error maps, objective alone (tilt removed)", x=0.01, ha="left", fontsize=10)
save(fig, os.path.join(FIG, "obj_wavefront.png"))

# -- relative illumination -------------------------------------------------------------------------
names = {"0": "toward the outer side", "90": "up", "180": "toward the mid-plane", "270": "down"}
fig, axs = plt.subplots(1, 3, figsize=(9.6, 2.9), sharey=True)
for ax, ipd in zip(axs, (IPD_MIN, IPD_NOM, IPD_MAX)):
    for j, az in enumerate(("0", "90", "180", "270")):
        ax.plot(radii, np.array(ill[str(int(ipd))][az]) * 100, color=SERIES[j], lw=1.6, label=names[az])
    ax.axvline(FIELD_DIA / 2, color=INK2, lw=0.8)
    ax.text(FIELD_DIA / 2 - 0.3, 62, "27 mm field stop", rotation=90, va="bottom", ha="right", fontsize=7, color=INK2)
    ax.set_title(f"Eye spacing {int(ipd)} mm", loc="left")
    ax.set_xlabel("distance from the field centre (mm)")
    ax.set_ylim(60, 101)
axs[0].set_ylabel("illumination, % of the centre")
axs[2].legend(title="field direction (sky)", loc="lower left", title_fontsize=7.5)
fig.suptitle("Relative illumination across the field", x=0.01, ha="left", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.95))
save(fig, os.path.join(FIG, "obj_illumination.png"))

res["illumination_worst_edge"] = worst_edge
with open(os.path.join(RES, "stage1.json"), "w") as fh:
    json.dump(res, fh, indent=1)
say("stage 1 done; worst relative illumination at 13.5 mm:", round(worst_edge, 4))

