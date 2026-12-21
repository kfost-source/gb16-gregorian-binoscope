"""
rt_stage2.py -- the full system through an eyepiece (afocal: what arrives at the eye).

Two eyepiece models are used, and both are labelled as such in every output:
  * "perfect"  : an ideal lens.  It adds nothing, so the result is the telescope's own contribution.
  * "Ploessl"  : a symmetric Ploessl whose shape is GENERATED HERE by optimisation (N-BK7 / F2), then
                 scaled to each focal length.  It is representative of a simple four-element eyepiece;
                 it is not any manufacturer's prescription.

Run:  python rt_stage2.py <output_dir>     (needs results/stage1.json)
"""
import json
import math
import os
import sys
import types

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt_core import (Surface, frame, trace, unit, hex_pupil, abcd, index, ARCMIN)
from rt_gb16 import (Channel, field_angle, plossl_prescription, eyepiece_surfaces, through_eyepiece,
                     perfect_eyepiece_dirs, apparent, D1, FIELD_DIA, R_REF, XP_DIA, WLS, OBS_RIGHT, OBS_UP,
                     IPD_NOM)
from rt_plot import (plt, style, bare, scale_bar, save, INK, INK2, GRID, AXIS, WL_COL, WL_MARK, SERIES)

OUT = sys.argv[1] if len(sys.argv) > 1 else "verification"
FIG = os.path.join(OUT, "figures")
RES = os.path.join(OUT, "results")
style()
S1 = json.load(open(os.path.join(RES, "stage1.json")))
EFL = S1["first_order"]["efl"]
FOC0 = S1["first_order"]["focus_offset_mm"]
X, Y, Z = np.eye(3)
RAD2AM = 1.0 / ARCMIN
res = {}


def say(*a):
    print(*a)
    sys.stdout.flush()


# ---------------------------------------------------------------------------------------------------
# Afocal metrics shared by the design step and the full-system analysis
# ---------------------------------------------------------------------------------------------------
def afocal_metrics(data, right_hint=OBS_RIGHT):
    """data: {wavelength: (P, d, ok, Pc, dc)} -- ray positions / directions leaving the eyepiece and the
    chief ray, for one field point.  Angles are measured about the 588 nm chief ray.
    Returns blur numbers in arcminutes and vergences in dioptres (negative = diverging, i.e. the
    image appears nearer than infinity and a normal eye focuses on it by accommodating)."""
    ref = data[588.0][4]
    Pref = data[588.0][3]
    e1 = unit(right_hint - (right_hint @ ref) * ref)
    e2 = np.cross(ref, e1)
    A, Rr, lam, pts = [], [], [], {}
    for w, (P, d, ok, Pc, dc) in data.items():
        a = -np.column_stack([(d[ok] - ref) @ e1, (d[ok] - ref) @ e2])
        r = np.column_stack([(P[ok] - Pref) @ e1, (P[ok] - Pref) @ e2])
        A.append(a)
        Rr.append(r)
        lam.append(np.full(len(a), w))
        pts[w] = a
    A, Rr, lam = np.vstack(A), np.vstack(Rr), np.concatenate(lam)
    cen = A.mean(0)

    def blur(resid):
        return 2.0 * math.sqrt(float(np.mean((resid ** 2).sum(1)))) * RAD2AM

    n = len(A)
    one, zero = np.ones(n), np.zeros(n)
    b = np.concatenate([A[:, 0], A[:, 1]])
    # eye re-focused for this field point: one isotropic defocus term
    M1 = np.column_stack([np.concatenate([one, zero]), np.concatenate([zero, one]), np.concatenate([Rr[:, 0], Rr[:, 1]])])
    x1 = np.linalg.lstsq(M1, b, rcond=None)[0]
    res1 = (b - M1 @ x1).reshape(2, n).T
    # astigmatism removed as well: full 2x2 vergence matrix
    M2 = np.column_stack([np.concatenate([one, zero]), np.concatenate([zero, one]),
                          np.concatenate([Rr[:, 0], zero]), np.concatenate([Rr[:, 1], zero]),
                          np.concatenate([zero, Rr[:, 0]]), np.concatenate([zero, Rr[:, 1]])])
    x2 = np.linalg.lstsq(M2, b, rcond=None)[0]
    res2 = (b - M2 @ x2).reshape(2, n).T
    res3 = res2.copy()
    for w in data:
        m = lam == w
        res3[m] -= res3[m].mean(0)
    fixed, acc, noast, nolat = blur(A - cen), blur(res1), blur(res2), blur(res3)
    q = lambda hi, lo: math.sqrt(max(hi * hi - lo * lo, 0.0))
    parts = {"field curvature": q(fixed, acc), "astigmatism": q(acc, noast), "lateral colour": q(noast, nolat),
             "coma and higher": nolat}
    # tangential / sagittal vergence at 588 nm
    m = lam == 588.0
    nn = int(m.sum())
    o1, z1 = np.ones(nn), np.zeros(nn)
    Mg = np.column_stack([np.concatenate([o1, z1]), np.concatenate([z1, o1]),
                          np.concatenate([Rr[m, 0], z1]), np.concatenate([z1, Rr[m, 1]])])
    xg = np.linalg.lstsq(Mg, np.concatenate([A[m, 0], A[m, 1]]), rcond=None)[0]
    dc486, dc656 = data[486.0][4], data[656.0][4]
    latcol = float(-((dc486 - dc656) @ e2)) * RAD2AM
    return dict(blur_fixed=fixed, blur_refocused=acc, accommodation_D=1000.0 * float(x1[2]), parts=parts,
                limiting=max(parts, key=parts.get), V_sag=1000.0 * float(xg[2]), V_tan=1000.0 * float(xg[3]),
                lateral_colour=latcol,
                rms_by_wl={str(int(w)): math.sqrt(float(np.mean(((pts[w] - pts[w].mean(0)) ** 2).sum(1)))) * RAD2AM
                           for w in data}), {w: (pts[w] - cen) * RAD2AM for w in data}


# ---------------------------------------------------------------------------------------------------
# 1. Generate the representative Ploessl (generic f/13 source, flat field, pupil 1309 mm upstream)
# ---------------------------------------------------------------------------------------------------
AXIS_OBJ = types.SimpleNamespace(F=np.zeros(3), a=Z, eu=X, ev=Y)
DES_PUP = hex_pupil(2)
DES_WLS = (486.0, 588.0, 656.0)


def generic_rays(h, pup):
    src = np.column_stack([pup[:, 0] * XP_DIA / 2, pup[:, 1] * XP_DIA / 2, np.full(len(pup), -R_REF)])
    tgt = np.array([0.0, h, 0.0])
    return np.repeat(tgt[None, :], len(pup), 0), unit(tgt - src)


def generic_eval(presc, h, wls=DES_WLS, pup=DES_PUP):
    surfs = eyepiece_surfaces(AXIS_OBJ, presc)
    data = {}
    for w in wls:
        o, d = generic_rays(h, pup)
        P, dd, _, ok, _ = trace(surfs, o, d, w)
        oc, dc = generic_rays(h, np.zeros((1, 2)))
        Pc, ddc, _, okc, _ = trace(surfs, oc, dc, w)
        if not (ok.all() and okc.all()):
            return None
        data[w] = (P, dd, ok, Pc[0], ddc[0])
    return afocal_metrics(data, right_hint=X)[0]


# Classical Ploessl proportions are held fixed (thin flint, thick crown, small air gap); only the three
# radii are optimised.  Left free, the optimiser trades the proportions for a few percent less blur and
# returns a lens with 20 % distortion that no longer represents the type.
FE_DES, T_FLINT, T_CROWN, GAP = 25.0, 0.08, 0.30, 0.03
HS_DES = np.array([0.0, 0.5, 0.7, 0.85, 1.0]) * 0.42 * FE_DES


def shape_of(x):
    return (x[0], x[1], x[2], T_FLINT, T_CROWN, GAP)


def merit(x):
    c1, r2, r3 = x
    if not (0.45 < r2 < 3.0 and -3.0 < r3 < -0.45 and abs(c1) < 1.2):
        return 1e3
    try:
        presc = plossl_prescription(FE_DES, shape_of(x))
    except Exception:
        return 1e3
    # crown edge thickness at a 0.52 f semi-diameter must stay positive
    semi = 0.52 * FE_DES
    c2, c3, tcs = presc[1][0], presc[2][0], presc[1][1]
    if abs(c2 * semi) >= 1 or abs(c3 * semi) >= 1:
        return 1e3
    sag = lambda c: c * semi * semi / (1 + math.sqrt(1 - (c * semi) ** 2))
    edge = tcs - sag(c2) + sag(c3)
    pen = 0.0 if edge > 0.04 * FE_DES else 50.0 * (0.04 * FE_DES - edge) ** 2
    # merit: blur over the field, counted both for an eye that stays focused on the centre and for an
    # eye that refocuses at each field point, plus lateral colour (which an RMS number under-weights)
    tot = 0.0
    for h in HS_DES:
        m = generic_eval(presc, h)
        if m is None:
            return 1e3
        tot += m["blur_fixed"] ** 2 + m["blur_refocused"] ** 2 + 2.0 * m["lateral_colour"] ** 2
    return tot / len(HS_DES) + pen


shape_file = os.path.join(RES, "plossl_shape.json")
if os.path.exists(shape_file):
    xbest = json.load(open(shape_file))["x"]
    say("1. Ploessl shape loaded from", shape_file)
else:
    say("1. optimising the representative Ploessl ...")
    best = None
    for x0 in ([0.0, 0.95, -0.85], [0.2, 0.8, -1.0], [-0.2, 1.1, -0.75], [0.4, 0.7, -1.2]):
        o_ = minimize(merit, x0, method="Nelder-Mead", options=dict(maxiter=6000, xatol=1e-6, fatol=1e-10))
        o_ = minimize(merit, o_.x, method="Nelder-Mead", options=dict(maxiter=6000, xatol=1e-7, fatol=1e-12))
        say(f"   start {x0} -> merit {o_.fun:.4f} at {np.round(o_.x, 4).tolist()}")
        if best is None or o_.fun < best.fun:
            best = o_
    xbest = [float(v) for v in best.x]
    json.dump(dict(x=xbest, merit=float(best.fun)), open(shape_file, "w"))
SHAPE = shape_of(xbest)
p25 = plossl_prescription(25.0, SHAPE)
e25, ffd25, bfd25 = abcd(p25, 587.5618)
res["plossl"] = dict(shape=list(SHAPE), fe=25.0, efl=e25, ffd=ffd25, bfd=bfd25,
                     surfaces=[dict(radius=(1 / c if abs(c) > 1e-9 else None), thickness=t, glass=g or "air")
                               for c, t, g in p25],
                     length=sum(t for _, t, _ in p25),
                     efl_486=abcd(p25, 486.1327)[0], efl_656=abcd(p25, 656.2725)[0])
say("   25 mm prescription:", [(None if abs(c) < 1e-9 else round(1 / c, 3), round(t, 3), g) for c, t, g in p25])
say(f"   EFL {e25:.4f}, front focal distance {ffd25:.3f}, back focal distance {bfd25:.3f}")
# real-ray check of the focal length (another validation of the refraction code)
surfs = eyepiece_surfaces(AXIS_OBJ, p25)
hh = 0.01
Pq, dq, _, _, _ = trace(surfs, np.array([[0.0, hh, -5.0]]), np.array([[0.0, 0.0, 1.0]]), 587.5618)
res["plossl"]["efl_real_ray"] = float(-hh / (dq[0, 1] / dq[0, 2]))
say(f"   EFL by real ray {res['plossl']['efl_real_ray']:.4f}")
des_rows = []
for h in HS_DES:
    m = generic_eval(p25, h, wls=WLS, pup=hex_pupil(6))
    des_rows.append(dict(h=float(h), **{k: m[k] for k in ("blur_fixed", "blur_refocused", "accommodation_D", "V_tan",
                                                         "V_sag", "lateral_colour")}))
    say(f"   h {h:5.2f}: blur {m['blur_fixed']:.2f}' fixed / {m['blur_refocused']:.2f}' refocused, "
        f"T {m['V_tan']:+.2f} D, S {m['V_sag']:+.2f} D, lateral colour {m['lateral_colour']:+.2f}'")
res["plossl"]["generic_f13"] = des_rows

# ---------------------------------------------------------------------------------------------------
# 2. Full system
# ---------------------------------------------------------------------------------------------------
say("2. full system")
ch = Channel(1, refocus=FOC0)
EP_PUP = hex_pupil(9)
FES = [40.0, 32.0, 24.0, 19.0, 13.0, 10.0]
WIDE_AFOV = {40.0: 43, 32.0: 52, 24.0: 68, 19.0: 68, 13.0: 82, 10.0: 72}      # as in the design's eyepiece table


def fs_plossl(fe):
    return min(FIELD_DIA, 0.84 * fe)


def fs_wide(fe):
    """Field stop of a wide-field eyepiece of the stated apparent field: focal length x apparent field in
    radians, limited by the 1.25-inch barrel.  (The design's own eyepiece table used 0.93 x 2 f tan(A/2),
    which gives larger stops for the 19, 13 and 10 mm eyepieces: 23.8, 21.0 and 13.5 mm.)"""
    return min(FIELD_DIA, fe * math.radians(WIDE_AFOV[fe]))


FOCUS_DZ = {}


def out_rays(kind, fe, presc, thx, thy, wl, pup):
    rays = ch.trace(thx, thy, pup, wl)
    chief = ch.chief(thx, thy, wl)
    if kind == "plossl":
        dz = FOCUS_DZ.get(fe, 0.0)
        o_ = through_eyepiece(ch, rays, presc, wl, dz=dz)
        oc = through_eyepiece(ch, chief, presc, wl, dz=dz)
        return (o_.P, o_.d, o_.ok, oc.P[0], oc.d[0]), o_.last_vertex
    d = perfect_eyepiece_dirs(ch, rays, fe)
    dc = perfect_eyepiece_dirs(ch, chief, fe)[0]
    uv = ch.uv(rays)
    Pl = ch.F + uv[:, :1] * ch.eu + uv[:, 1:2] * ch.ev + fe * rays.d / (rays.d @ ch.a)[:, None]
    uvc = ch.uv(chief)[0]
    Pc = ch.F + uvc[0] * ch.eu + uvc[1] * ch.ev + fe * chief.d[0] / (chief.d[0] @ ch.a)
    return (Pl, d, rays.ok, Pc, dc), ch.F + fe * ch.a


def field_point(kind, fe, presc, frac_design, pup=EP_PUP, wls=WLS):
    thx, thy = field_angle(frac_design, 90.0, EFL)
    data = {}
    for w in wls:
        data[w], last = out_rays(kind, fe, presc, thx, thy, w, pup)
    m, pts = afocal_metrics(data)
    dc = data[588.0][4]
    tan_app = float(np.linalg.norm(apparent(dc[None, :])[0]))
    tan_true = math.tan(math.hypot(thx, thy))
    m.update(tan_app=tan_app, tan_true=tan_true, app_deg=math.degrees(math.atan(tan_app)),
             image_mm=frac_design * FIELD_DIA / 2)
    # where the chief ray crosses the eyepiece axis (exit pupil), measured from the last lens vertex
    Pc = data[588.0][3]
    w0 = Pc - ch.F
    a, b_, c_ = 1.0, float(ch.a @ dc), 1.0
    d0, e0 = float(ch.a @ w0), float(dc @ w0)
    den = a * c_ - b_ * b_
    if den > 1e-12:
        s_axis = (d0 * c_ - b_ * e0) / den            # hmm: parameter along the axis of the closest point
        m["eye_relief"] = float(s_axis - (last - ch.F) @ ch.a)
    return m, pts


def magnification(kind, fe, presc):
    th = 2e-5
    (_, _, _, _, dc), _ = out_rays(kind, fe, presc, 0.0, th, 588.0, np.zeros((1, 2)))
    return float(apparent(dc[None, :])[0][1] / math.tan(th))


ill = S1["illumination"]
radii = np.array(ill["radii"])


def rel_illum(r_mm):
    worst_nom = min(np.interp(r_mm, radii, ill["rel"][str(int(IPD_NOM))][a]) for a in ("0", "90", "180", "270"))
    worst_all = min(np.interp(r_mm, radii, v[a]) for v in ill["rel"].values() for a in ("0", "90", "180", "270"))
    return float(worst_nom), float(worst_all)


def focus_eyepiece(fe, presc):
    """Turn the focuser until the axial star is in focus for a relaxed eye (all four wavelengths):
    secant search on the mean vergence of the axial beam."""
    def verg(dz):
        FOCUS_DZ[fe] = dz
        data = {w: out_rays("plossl", fe, presc, 0.0, 0.0, w, EP_PUP)[0] for w in WLS}
        return afocal_metrics(data)[0]["accommodation_D"]
    z0, z1 = 0.0, 0.02 * fe / 25.0
    v0, v1 = verg(z0), verg(z1)
    for _ in range(6):
        if abs(v1 - v0) < 1e-12:
            break
        z0, z1, v0 = z1, z1 - v1 * (z1 - z0) / (v1 - v0), v1
        v1 = verg(z1)
    FOCUS_DZ[fe] = z1
    return z1, v1


FR = [0.0, 0.5, 0.7, 1.0]
eps, plots = [], {}
for fe in FES:
    presc = plossl_prescription(fe, SHAPE)
    dzf, vres = focus_eyepiece(fe, presc)
    say(f"   {fe:4.0f} mm Ploessl focused: focuser {dzf * 1e3:+.1f} um from the paraxial setting, residual {vres:+.4f} D")
    for kind, fs in (("plossl", fs_plossl(fe)), ("perfect", fs_wide(fe))):
        M = magnification(kind, fe, presc)
        rows = []
        for fr in FR:
            m, pts = field_point(kind, fe, presc, fr * fs / FIELD_DIA)
            m["frac"] = fr
            m["distortion_pct"] = 0.0 if fr == 0 else 100.0 * (m["tan_app"] / (abs(M) * m["tan_true"]) - 1.0)
            rows.append(m)
            plots[(fe, kind, fr)] = pts
        xp = D1 / abs(M)
        high = xp <= 1.5
        lim = 1.0 if high else 3.0
        for m in rows:
            m["criterion"] = lim
            m["ok_fixed"] = bool(m["blur_fixed"] <= lim)
            m["ok_refocused"] = bool(m["blur_refocused"] <= lim)
        ri_nom, ri_all = rel_illum(fs / 2)
        eps.append(dict(fe=fe, kind=kind, field_stop=fs, M=M, exit_pupil=xp, high_power=high, criterion=lim,
                        true_field_arcmin=2 * math.degrees(math.atan(fs / 2 / EFL)) * 60,
                        afov_deg=2 * rows[-1]["app_deg"], eye_relief=rows[2].get("eye_relief") if kind == "plossl" else None,
                        airy_dia_arcmin=2.44 * 588e-6 / xp * RAD2AM, vignetting_nom=1 - ri_nom, vignetting_all=1 - ri_all,
                        exit_pupil_ok=bool(xp <= 7.0), rows=rows))
        say(f"   {fe:4.0f} mm {kind:8s} M {M:7.1f}  XP {xp:.2f}  FS {fs:5.2f}  AFOV {2 * rows[-1]['app_deg']:5.1f}  "
            + "  ".join(f"{r_['blur_fixed']:.2f}/{r_['blur_refocused']:.2f}" for r_ in rows)
            + f"  edge: T {rows[-1]['V_tan']:+.2f} S {rows[-1]['V_sag']:+.2f} D, dist {rows[-1]['distortion_pct']:+.1f} %, "
              f"LC {rows[-1]['lateral_colour']:+.2f}', limit: {rows[-1]['limiting']}")
res["eyepieces"] = eps

# curves across the field (Ploessl through the telescope; perfect eyepiece = telescope alone)
curves = {}
fr_dense = np.linspace(0.0, 1.0, 11)
for fe in FES:
    presc = plossl_prescription(fe, SHAPE)
    for kind, fs in (("plossl", fs_plossl(fe)), ("perfect", fs_plossl(fe))):
        M = magnification(kind, fe, presc)
        rows = []
        for fr in fr_dense:
            m, _ = field_point(kind, fe, presc, fr * fs / FIELD_DIA, pup=hex_pupil(4))
            rows.append(dict(frac=float(fr), app_deg=m["app_deg"], V_tan=m["V_tan"], V_sag=m["V_sag"],
                             lateral_colour=m["lateral_colour"],
                             distortion_pct=0.0 if fr == 0 else 100.0 * (m["tan_app"] / (abs(M) * m["tan_true"]) - 1.0)))
        curves[f"{int(fe)}_{kind}"] = rows
res["curves"] = curves

# ---------------------------------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------------------------------
say("3. figures")


def spot_grid(kind, fname, title):
    fig, axs = plt.subplots(len(FES), 4, figsize=(7.6, 11.2))
    for i, fe in enumerate(FES):
        e = next(q for q in eps if q["fe"] == fe and q["kind"] == kind)
        ext = max(np.abs(np.vstack(list(plots[(fe, kind, fr)].values()))).max() for fr in FR)
        lim = max(ext * 1.25, e["criterion"] * 0.75, 0.25)
        bar = min([0.1, 0.2, 0.5, 1, 2, 5, 10, 20], key=lambda b: abs(b - lim * 0.45))
        for j, fr in enumerate(FR):
            ax = axs[i, j]
            bare(ax)
            for w in WLS:
                p = plots[(fe, kind, fr)][w]
                ax.scatter(p[:, 0], p[:, 1], s=5, color=WL_COL[int(w)], marker=WL_MARK[int(w)], linewidths=0,
                           label=f"{int(w)} nm" if (i == 0 and j == 0) else None)
            ax.add_patch(plt.Circle((0, 0), e["criterion"] / 2, fill=False, ec=INK, lw=0.9))
            ax.set_xlim(-lim, lim)
            ax.set_ylim(-lim, lim)
            r_ = e["rows"][j]
            ax.text(0.04, 0.96, f"{r_['blur_fixed']:.2f}′", transform=ax.transAxes, va="top", fontsize=7, color=INK2)
            scale_bar(ax, bar, f"{bar:g}′", lim)
            if i == 0:
                ax.set_title(f"{fr:.1f} of the field radius", fontsize=8)
            if j == 0:
                ax.set_ylabel(f"{fe:.0f} mm, {abs(e['M']):.0f}×\nfield stop {e['field_stop']:.1f} mm", color=INK, fontsize=8)
    fig.legend(loc="upper right", ncol=4, bbox_to_anchor=(0.99, 0.985), markerscale=2.2, handletextpad=0.2)
    fig.suptitle(title, x=0.01, y=0.995, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.965))
    save(fig, os.path.join(FIG, fname))


spot_grid("plossl", "ep_spots_plossl.png",
          "At the eye, representative Plössl. Number: blur (2 × RMS), arcmin. Circle: pass limit")
spot_grid("perfect", "ep_spots_perfect.png",
          "At the eye, perfect eyepiece (telescope alone). Number: blur (2 × RMS), arcmin. Circle: pass limit")

# field curvature / astigmatism, one small panel per eyepiece
fig, axs = plt.subplots(2, 3, figsize=(9.6, 5.2), sharex=True)
for ax, fe in zip(axs.ravel(), FES):
    cp, ci = curves[f"{int(fe)}_plossl"], curves[f"{int(fe)}_perfect"]
    xs = [c["frac"] for c in cp]
    ax.plot(xs, [c["V_tan"] for c in cp], color=SERIES[0], label="tangential, with Plössl")
    ax.plot(xs, [c["V_sag"] for c in cp], color=SERIES[1], label="sagittal, with Plössl")
    ax.plot(xs, [(c["V_tan"] + c["V_sag"]) / 2 for c in ci], color=SERIES[2], label="telescope alone (mean)")
    ax.axhline(0, color=AXIS, lw=0.8)
    ax.set_title(f"{fe:.0f} mm, field stop {fs_plossl(fe):.1f} mm", loc="left")
for ax in axs[1]:
    ax.set_xlabel("fraction of the field radius")
for ax in axs[:, 0]:
    ax.set_ylabel("focus at the eye (dioptres)")
axs[0, 2].legend(loc="best")
fig.suptitle("Field curvature and astigmatism at the eye (negative = image nearer than infinity)", x=0.01, ha="left",
             fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.95))
save(fig, os.path.join(FIG, "ep_field_curvature.png"))

fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.1))
for k, fe in enumerate(FES):
    cp = curves[f"{int(fe)}_plossl"]
    axs[0].plot([c["app_deg"] for c in cp], [c["distortion_pct"] for c in cp], color=SERIES[k], label=f"{fe:.0f} mm")
    axs[1].plot([c["app_deg"] for c in cp], [c["lateral_colour"] for c in cp], color=SERIES[k], label=f"{fe:.0f} mm")
axs[0].set_title("Distortion, representative Plössl", loc="left")
axs[0].set_ylabel("distortion (%)")
axs[1].set_title("Lateral colour, 486 nm against 656 nm", loc="left")
axs[1].set_ylabel("separation at the eye (arcmin)")
for ax in axs:
    ax.set_xlabel("apparent angle from the field centre (degrees)")
    ax.axhline(0, color=AXIS, lw=0.8)
axs[1].legend(title="eyepiece", ncol=2, title_fontsize=7.5)
fig.tight_layout()
save(fig, os.path.join(FIG, "ep_distortion_colour.png"))

# drawing of the generated Ploessl (25 mm) with rays from three field points
fig, ax = plt.subplots(figsize=(7.6, 3.0))
surfs = eyepiece_surfaces(AXIS_OBJ, p25)
semi = 0.52 * 25.0
yy = np.linspace(-semi, semi, 81)
zs = []
for s_, (c, t, g) in zip(surfs, p25):
    zz = s_.origin[2] + c * yy * yy / (1 + np.sqrt(1 - (c * yy) ** 2))
    zs.append(zz)
    ax.plot(zz, yy, color=INK, lw=1.0)
for a_, b_ in ((0, 1), (1, 2), (3, 4), (4, 5)):
    for sgn in (0, -1):
        ax.plot([zs[a_][sgn], zs[b_][sgn]], [yy[sgn], yy[sgn]], color=INK, lw=1.0)
ax.plot([0, 0], [-0.42 * 25, 0.42 * 25], color=INK2, lw=1.0)
ax.text(0, 0.42 * 25 + 0.8, "focal plane", ha="center", fontsize=7.5, color=INK2)
zend = surfs[-1].origin[2] + 30
for k, h in enumerate((0.0, 0.7 * 0.42 * 25, 0.42 * 25)):
    o, d = generic_rays(h, np.array([[0, -1.0], [0, 0.0], [0, 1.0]]))
    P, dd, _, _, rec = trace(surfs, o, d, 587.5618)
    for i in range(3):
        zz = [o[i, 2]] + [q["P"][i, 2] for q in rec]
        yv = [o[i, 1]] + [q["P"][i, 1] for q in rec]
        tt = (zend - P[i, 2]) / dd[i, 2]
        ax.plot(zz + [zend], yv + [P[i, 1] + tt * dd[i, 1]], color=SERIES[k], lw=0.8)
ax.set_aspect("equal")
ax.set_xlabel("mm along the eyepiece axis (eye to the right)")
ax.set_ylabel("mm")
ax.set_title("Representative symmetric Plössl generated for this check, 25 mm (flint outside, crown inside)", loc="left")
save(fig, os.path.join(FIG, "ep_plossl_layout.png"))

json.dump(res, open(os.path.join(RES, "stage2.json"), "w"), indent=1)
say("stage 2 done")
