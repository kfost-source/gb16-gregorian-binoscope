"""
rt_stage3.py -- binocular checks, sensitivity table and Monte Carlo tolerance run.

Left eye = channel at +x (side +1), right eye = channel at -x (side -1).
Pointing "at the eye" uses an ideal eyepiece (angle = image offset / focal length) and is measured in
the observer's head frame, so it includes eyepiece-axis errors as well as image-position errors.

Run:  python rt_stage3.py <output_dir> [n_instruments]
"""
import copy
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt_core import (unit, wavefront, strehl, grid_pupil, ARCMIN, ARCSEC)
from rt_gb16 import (Channel, apparent, D1, R1, R2, R_REF, FIELD_DIA, IPD_MIN, IPD_NOM, IPD_MAX, M2_HOLDER_R)
from rt_plot import (plt, style, save, INK, INK2, GRID, AXIS, SERIES, CRIT, GOOD)

OUT = sys.argv[1] if len(sys.argv) > 1 else "verification"
NMC = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
FIG = os.path.join(OUT, "figures")
RES = os.path.join(OUT, "results")
style()
S1 = json.load(open(os.path.join(RES, "stage1.json")))
EFL = S1["first_order"]["efl"]
FOC0 = S1["first_order"]["focus_offset_mm"]
WL0 = 550.0
LIM_V, LIM_DIV, LIM_CONV = 15.0, 20.0, 60.0          # arcmin at the eye (from the brief)
res = {}


def say(*a):
    print(*a)
    sys.stdout.flush()


PUP = grid_pupil(26)
_x, _y = PUP[:, 0], PUP[:, 1]
_r2 = _x * _x + _y * _y
FITB = np.column_stack([np.ones_like(_x), _x, _y, _r2, _x * _x - _y * _y, 2 * _x * _y, _r2 * _x, _r2 * _y, _r2 * _r2])
ZFIG = np.column_stack([math.sqrt(6) * (_x * _x - _y * _y), math.sqrt(6) * 2 * _x * _y,
                        math.sqrt(8) * (3 * _r2 - 2) * _x, math.sqrt(8) * (3 * _r2 - 2) * _y,
                        math.sqrt(8) * (_x ** 3 - 3 * _x * _y * _y), math.sqrt(8) * (3 * _x * _x * _y - _y ** 3),
                        math.sqrt(5) * (6 * _r2 * _r2 - 6 * _r2 + 1)])
COS_INC = dict(M1=1.0, M2=1.0, M3=math.cos(math.radians(45)), M4=math.cos(math.radians(45)),
               M5=math.cos(math.radians(33.75)), M6=math.cos(math.radians(56.25)))


def analyse(side, pert, ipd=IPD_NOM, figW=None):
    """On-axis star through one channel: best image point, focus, wavefront, Strehl, coma."""
    ch = Channel(side, ipd, pert, refocus=FOC0)
    r = ch.trace(0.0, 0.0, PUP)
    if r.ok.sum() < 40:
        nan = float("nan")
        return dict(ch=ch, lost=True, rms=nan, strehl=nan, u=nan, v=nan, focus=nan, coma=np.array([nan, nan]),
                    sph=nan, frac=0.0)
    W, C, sh = wavefront(r.P, r.d, r.opl, r.ok, ch.F, ch.a, ch.eu, ch.ev, R_REF, refocus=True, iters=4)
    B = FITB[r.ok]
    if figW is not None:
        W = W + figW[r.ok]
        W = W - B[:, :4] @ np.linalg.lstsq(B[:, :4], W, rcond=None)[0]
    coef = np.linalg.lstsq(B, W, rcond=None)[0]
    return dict(ch=ch, lost=False, rms=float(W.std()), strehl=strehl(W, WL0), u=float(sh @ ch.eu), v=float(sh @ ch.ev),
                focus=float(sh @ ch.a), coma=coef[6:8].copy(), sph=float(coef[8]), frac=float(r.ok.mean()))


def eye_angles(an, fe):
    """Apparent direction of the star at the eye (arcmin to the observer's right, up) for an ideal eyepiece."""
    ch, u, v = an["ch"], an["u"], an["v"]
    rho = math.hypot(u, v)
    ang = rho / fe
    s = math.sin(ang) / rho if rho > 1e-12 else 1.0 / fe
    d = unit(math.cos(ang) * ch.a - s * u * ch.eu - s * v * ch.ev)
    X, Y = apparent(d[None, :])[0]
    return math.atan(X) / ARCMIN, math.atan(Y) / ARCMIN


def image_matrix(side, pert, ipd=IPD_NOM):
    """2x2 matrix from sky angles (observer's right, up) to focal-plane position (observer's right, up)."""
    ch = Channel(side, ipd, pert, refocus=FOC0)
    t = 5 * ARCMIN
    p = {k: ch.uv(ch.chief(*a))[0] for k, a in (("r+", (-t, 0)), ("r-", (t, 0)), ("u+", (0, t)), ("u-", (0, -t)))}
    J = np.column_stack([(p["r+"] - p["r-"]) / (2 * math.tan(t)), (p["u+"] - p["u-"]) / (2 * math.tan(t))])
    return J


def rot_scale(J):
    return (math.degrees(math.atan2(J[1, 0] - J[0, 1], J[0, 0] + J[1, 1])), math.sqrt(abs(np.linalg.det(J))),
            int(np.sign(np.linalg.det(J))))


# ===================================================================================================
# 1. Nominal binocular checks
# ===================================================================================================
say("1. nominal binocular checks")
nom = {}
for side, eye in ((1, "left"), (-1, "right")):
    J = image_matrix(side, None)
    rot, scale, par = rot_scale(J)
    nom[eye] = dict(J=J.tolist(), rotation_deg=rot, efl=scale, parity=par)
    say(f"   {eye}: matrix {np.round(J / scale, 6).tolist()}, rotation {rot:+.5f} deg, EFL {scale:.3f}, parity {par:+d}")
nom["relative_rotation_deg"] = nom["left"]["rotation_deg"] - nom["right"]["rotation_deg"]
nom["magnification_mismatch_pct"] = 100 * (nom["left"]["efl"] / nom["right"]["efl"] - 1)
rows = []
for ipd in np.arange(IPD_MIN, IPD_MAX + 0.1, 2.0):
    aL, aR = analyse(1, None, ipd), analyse(-1, None, ipd)
    row = dict(ipd=float(ipd), focus_travel=float(aL["ch"].focus_travel - FOC0), residual_focus_um=aL["focus"] * 1e3,
               strehl=aL["strehl"])
    for fe in (40.0, 10.0):
        XL, YL = eye_angles(aL, fe)
        XR, YR = eye_angles(aR, fe)
        row[f"dX_{int(fe)}"], row[f"dY_{int(fe)}"] = XL - XR, YL - YR
    rows.append(row)
nom["ipd_rows"] = rows
say("   pointing error across the eye-spacing range (10 mm eyepiece), arcmin:",
    [f"{r_['dX_10']:+.1e}/{r_['dY_10']:+.1e}" for r_ in rows])
res["nominal"] = nom

# ===================================================================================================
# 2. Sensitivities (one error at a time, left channel; right channel perfect)
# ===================================================================================================
say("2. sensitivities")
base = analyse(1, None)
J0 = image_matrix(1, None)
rot0, scale0, _ = rot_scale(J0)
AM = ARCMIN
SENS = [
    ("M1 radius of curvature", "+1 mm", {"M1": dict(dR=1.0)}),
    ("M1 conic constant", "+0.001", {"M1": dict(dK=0.001)}),
    ("M1 decentre, across (x)", "0.1 mm", {"M1": dict(dx=0.1)}),
    ("M1 decentre, vertical (y)", "0.1 mm", {"M1": dict(dy=0.1)}),
    ("M1 tilt about x", "1 arcmin", {"M1": dict(tx=AM)}),
    ("M1 tilt about y", "1 arcmin", {"M1": dict(ty=AM)}),
    ("M2 radius of curvature", "+0.1 mm", {"M2": dict(dR=0.1)}),
    ("M2 conic constant", "+0.001", {"M2": dict(dK=0.001)}),
    ("M1 to M2 spacing", "+0.1 mm", {"M2": dict(dz=0.1)}),
    ("M2 decentre, across (x)", "0.1 mm", {"M2": dict(dx=0.1)}),
    ("M2 decentre, vertical (y)", "0.1 mm", {"M2": dict(dy=0.1)}),
    ("M2 tilt about x", "1 arcmin", {"M2": dict(tx=AM)}),
    ("M2 tilt about y", "1 arcmin", {"M2": dict(ty=AM)}),
]
for m_ in ("M3", "M4", "M5", "M6"):
    SENS += [(f"{m_} tilt about its long axis", "1 arcmin", {m_: dict(tx=AM)}),
             (f"{m_} tilt about its short axis", "1 arcmin", {m_: dict(ty=AM)}),
             (f"{m_} position along its normal", "0.1 mm", {m_: dict(dz=0.1)})]
SENS += [("Eyepiece decentre, sideways", "0.1 mm", {"ep": dict(dx=0.1)}),
         ("Eyepiece decentre, vertical", "0.1 mm", {"ep": dict(dy=0.1)}),
         ("Eyepiece axis tilt, sideways", "1 arcmin", {"ep": dict(ty=AM)}),
         ("Eyepiece axis tilt, vertical", "1 arcmin", {"ep": dict(tx=AM)})]
sens = []
for name, unit_, pert in SENS:
    a = analyse(1, pert)
    J = image_matrix(1, pert)
    rot, scale, _ = rot_scale(J)
    du, dv = (a["u"] - base["u"]) * 1e3, (a["v"] - base["v"]) * 1e3
    e40, e10 = eye_angles(a, 40.0), eye_angles(a, 10.0)
    sens.append(dict(name=name, unit=unit_, focus_mm=a["focus"] - base["focus"], wfe_nm=a["rms"] * 1e6,
                     strehl=a["strehl"], dstrehl=a["strehl"] - base["strehl"], du_um=du, dv_um=dv,
                     sky_arcsec=math.hypot(du, dv) * 1e-3 / EFL / ARCSEC,
                     eye40_h=e40[0], eye40_v=e40[1], eye10_h=e10[0], eye10_v=e10[1],
                     rot_arcmin=(rot - rot0) * 60, mag_pct=100 * (scale / scale0 - 1)))
    say(f"   {name:34s} {unit_:9s} focus {sens[-1]['focus_mm']:+8.3f} mm  WFE {sens[-1]['wfe_nm']:6.1f} nm  "
        f"Strehl {a['strehl']:.3f}  shift ({du:+8.1f},{dv:+8.1f}) um  eye10 ({e10[0]:+6.2f},{e10[1]:+6.2f})'  "
        f"rot {sens[-1]['rot_arcmin']:+.3f}'  mag {sens[-1]['mag_pct']:+.4f} %")
# eye-spacing slide direction: pointing change over the travel 65 -> 76 mm
for name, pert in (("Eye-spacing slide direction error, vertical", {"slide": dict(ay=AM)}),
                   ("Eye-spacing slide direction error, fore-aft", {"slide": dict(az=AM)})):
    a0, a1 = analyse(1, pert, IPD_NOM), analyse(1, pert, IPD_MAX)
    du, dv = (a1["u"] - a0["u"]) * 1e3, (a1["v"] - a0["v"]) * 1e3
    e40 = np.subtract(eye_angles(a1, 40.0), eye_angles(a0, 40.0))
    e10 = np.subtract(eye_angles(a1, 10.0), eye_angles(a0, 10.0))
    sens.append(dict(name=name, unit="1 arcmin, over 65 to 76 mm", focus_mm=a1["focus"] - a0["focus"], wfe_nm=a1["rms"] * 1e6,
                     strehl=a1["strehl"], dstrehl=a1["strehl"] - base["strehl"], du_um=du, dv_um=dv,
                     sky_arcsec=math.hypot(du, dv) * 1e-3 / EFL / ARCSEC, eye40_h=float(e40[0]), eye40_v=float(e40[1]),
                     eye10_h=float(e10[0]), eye10_v=float(e10[1]), rot_arcmin=0.0, mag_pct=0.0))
    say(f"   {name:34s} shift ({du:+6.2f},{dv:+6.2f}) um  eye10 ({e10[0]:+5.2f},{e10[1]:+5.2f})'")
res["sensitivity"] = sens
res["sensitivity_base"] = dict(strehl=base["strehl"], wfe_nm=base["rms"] * 1e6)

# ===================================================================================================
# 3. Monte Carlo
# ===================================================================================================
TOL = dict(
    R1_pct=0.3, K1=0.003, R2_pct=0.3, K2=0.005,
    irr_curved_nm=10.0, irr_flat_nm=6.0,
    spacing_resid=0.1,
    M2_dec=0.3, M2_tilt_asm=3.0, M2_tilt_resid=0.25, M2_cen_resid=0.05,
    M1_tilt=2.0, M1_dec=0.5,
    flat_tilt=5.0, flat_piston=0.2,
    slide=3.0, ep_tilt=5.0, ep_dec=0.1, ep_f_pct=0.5,
)
res["tolerances"] = TOL
rng = np.random.default_rng(20261213)
U = lambda t: float(rng.uniform(-t, t))


def draw_channel(groups=("figure", "radii", "align")):
    p = {k: {} for k in ("M1", "M2", "M3", "M4", "M5", "M6", "slide", "ep")}
    if "radii" in groups:
        p["M1"].update(dR=R1 * U(TOL["R1_pct"]) / 100, dK=U(TOL["K1"]))
        p["M2"].update(dR=R2 * U(TOL["R2_pct"]) / 100, dK=U(TOL["K2"]))
    if "align" in groups:
        p["M1"].update(dx=U(TOL["M1_dec"]), dy=U(TOL["M1_dec"]), tx=U(TOL["M1_tilt"]) * AM, ty=U(TOL["M1_tilt"]) * AM)
        p["M2"].update(dx=U(TOL["M2_dec"]), dy=U(TOL["M2_dec"]), tx=U(TOL["M2_tilt_asm"]) * AM, ty=U(TOL["M2_tilt_asm"]) * AM)
        for m_ in ("M3", "M4", "M5", "M6"):
            p[m_].update(tx=U(TOL["flat_tilt"]) * AM, ty=U(TOL["flat_tilt"]) * AM, dz=U(TOL["flat_piston"]))
        p["slide"].update(ay=U(TOL["slide"]) * AM, az=U(TOL["slide"]) * AM)
        p["ep"].update(dx=U(TOL["ep_dec"]), dy=U(TOL["ep_dec"]), tx=U(TOL["ep_tilt"]) * AM, ty=U(TOL["ep_tilt"]) * AM)
    figW = None
    if "figure" in groups:
        figW = np.zeros(len(PUP))
        ann = _r2 >= (2 * M2_HOLDER_R / D1) ** 2
        for m_, c in COS_INC.items():
            tol = TOL["irr_curved_nm"] if m_ in ("M1", "M2") else TOL["irr_flat_nm"]
            s = ZFIG @ unit(rng.normal(size=ZFIG.shape[1]))
            s = s / s[ann].std() * rng.uniform(0.5, 1.0) * tol * 1e-6          # surface error, mm RMS over the beam
            figW += 2 * c * s
    return p, figW


def fd_jacobian(side, key, f, step=AM):
    """Numerical 2x2 Jacobian of the vector function f(analysis) with respect to (tx, ty) of mirror 'key'."""
    cols = []
    for ax in ("tx", "ty"):
        cols.append((np.array(f(side, {key: {ax: step}})) - np.array(f(side, {key: {ax: -step}}))) / (2 * step))
    return np.column_stack(cols)


f_coma = lambda side, pert: analyse(side, pert)["coma"]
f_uv = lambda side, pert: (lambda a: (a["u"], a["v"]))(analyse(side, pert))
def f_cu(side, pert):
    a = analyse(side, pert)
    return np.array([a["coma"][0], a["coma"][1], a["u"], a["v"]])


def jac_m2(side):
    """4x4 Jacobian of (axial coma x, y ; image position u, v) with respect to the secondary's tilt and
    centring -- the two adjustments that together set where the coma-free image lands."""
    cols = []
    for ax, step in (("tx", AM), ("ty", AM), ("dx", 0.05), ("dy", 0.05)):
        cols.append((f_cu(side, {"M2": {ax: step}}) - f_cu(side, {"M2": {ax: -step}})) / (2 * step))
    return np.column_stack(cols)


JAC = {s: dict(coma=fd_jacobian(s, "M2", f_coma), uv5=fd_jacobian(s, "M5", f_uv), m2=jac_m2(s)) for s in (1, -1)}
S_FOC = (analyse(1, {"M2": dict(dz=0.05)})["focus"] - analyse(1, {"M2": dict(dz=-0.05)})["focus"]) / 0.1
res["focus_per_mm_spacing"] = S_FOC
say(f"3. Monte Carlo, {NMC} instruments; focus moves {S_FOC:+.1f} mm per mm of M2 spacing")


def bump(p, key, ax, val):
    p[key][ax] = p[key].get(ax, 0.0) + float(val)


def align_channel(side, p, figW, resid=True):
    """The adjustments the instrument provides, in the order they would be done:
       1. secondary spacing ring -> coarse focus;
       2. secondary centring nuts and tilt screws together -> the coma-free image on the eyepiece axis,
          then a final star collimation with the tilt screws alone;
       3. M5 fine screws -> star exactly on the eyepiece axis.
    resid=False leaves out the setting errors of the adjustments themselves (used to cost one tolerance
    group at a time).  The mount points both telescopes at the same star throughout."""
    out = {}
    rs = 1.0 if resid else 0.0
    for _ in range(3):                                   # coarse focus with the secondary spacing ring
        a = analyse(side, p, figW=figW)
        if a["lost"]:
            return None
        bump(p, "M2", "dz", -a["focus"] / S_FOC)
    bump(p, "M2", "dz", rs * U(TOL["spacing_resid"]))
    a = analyse(side, p, figW=figW)
    if a["lost"]:
        return None
    out["asm"] = a
    for _ in range(3):                                   # secondary centring + tilt: no coma, star on axis
        d = np.linalg.solve(JAC[side]["m2"], -np.array([a["coma"][0], a["coma"][1], a["u"], a["v"]]))
        for ax, val in zip(("tx", "ty", "dx", "dy"), d):
            bump(p, "M2", ax, val)
        a = analyse(side, p, figW=figW)
        if a["lost"]:
            return None
    bump(p, "M2", "dx", rs * U(TOL["M2_cen_resid"]))
    bump(p, "M2", "dy", rs * U(TOL["M2_cen_resid"]))
    for _ in range(2):                                   # final star collimation with the tilt screws alone
        a = analyse(side, p, figW=figW)
        if a["lost"]:
            return None
        d = np.linalg.solve(JAC[side]["coma"], -a["coma"])
        bump(p, "M2", "tx", d[0])
        bump(p, "M2", "ty", d[1])
    bump(p, "M2", "tx", rs * U(TOL["M2_tilt_resid"]) * AM)
    bump(p, "M2", "ty", rs * U(TOL["M2_tilt_resid"]) * AM)
    out["m2_dec"] = math.hypot(p["M2"].get("dx", 0.0), p["M2"].get("dy", 0.0))
    for _ in range(2):                                   # M5: star on the eyepiece axis
        a = analyse(side, p, figW=figW)
        if a["lost"]:
            return None
        d = np.linalg.solve(JAC[side]["uv5"], -np.array([a["u"], a["v"]]))
        bump(p, "M5", "tx", d[0])
        bump(p, "M5", "ty", d[1])
    out["final"] = analyse(side, p, figW=figW)
    return out


def merge_left(pL, pR, fe, figL, figR):
    """User merge: the left M5 is turned until both eyes see the star in the same direction."""
    aR = analyse(-1, pR, figW=figR)
    tgt = np.array(eye_angles(aR, fe))
    Jm = JAC[1]["uv5"] / fe / ARCMIN                     # arcmin at the eye per radian of M5 tilt (small angles)
    Jm = np.array([[Jm[0, 0], Jm[0, 1]], [Jm[1, 0], Jm[1, 1]]])
    for _ in range(3):
        aL = analyse(1, pL, figW=figL)
        err = np.array(eye_angles(aL, fe)) - tgt
        d = np.linalg.solve(Jm, -err)
        bump(pL, "M5", "tx", d[0])
        bump(pL, "M5", "ty", d[1])


def pointing(pL, pR, fe, ipd, figL, figR):
    aL, aR = analyse(1, pL, ipd, figL), analyse(-1, pR, ipd, figR)
    if aL["lost"] or aR["lost"]:
        return float("nan"), float("nan")
    XL, YL = eye_angles(aL, fe)
    XR, YR = eye_angles(aR, fe)
    return XL - XR, YL - YR           # horizontal: + = eyes must converge, - = diverge ; vertical


def run_mc(n, fes=(40.0, 10.0), verbose=True):
    """Build n instruments (two channels each), align them, merge them, change the eye spacing."""
    mc = dict(strehl_asm=[], strehl=[], wfe=[], focus=[], rot=[], mag=[], mag_tel=[], asm_h10=[], asm_v10=[],
              asm_h40=[], asm_v40=[], m3=[], m2tilt=[])
    for fe in (40, 10):
        for ipd in (56, 65, 76):
            mc[f"h{fe}_{ipd}"], mc[f"v{fe}_{ipd}"] = [], []
    lost = 0
    for it in range(n):
        pL, fL = draw_channel()
        pR, fR = draw_channel()
        oL, oR = align_channel(1, pL, fL), align_channel(-1, pR, fR)
        if oL is None or oR is None or oL["final"]["lost"] or oR["final"]["lost"]:
            lost += 1
            continue
        for o in (oL, oR):
            mc["strehl_asm"].append(o["asm"]["strehl"])
            mc["strehl"].append(o["final"]["strehl"])
            mc["wfe"].append(o["final"]["rms"] * 1e6)
            mc["focus"].append(o["final"]["focus"])
            mc["m3"].append(o["m2_dec"])
        for p_ in (pL, pR):
            mc["m2tilt"].append(math.hypot(p_["M2"].get("tx", 0.0), p_["M2"].get("ty", 0.0)) / AM)
        for fe in (40.0, 10.0):                     # pointing as assembled: after coarse focus only
            (XL, YL), (XR, YR) = eye_angles(oL["asm"], fe), eye_angles(oR["asm"], fe)
            mc[f"asm_h{int(fe)}"].append(XL - XR)
            mc[f"asm_v{int(fe)}"].append(YL - YR)
        JL, JR = image_matrix(1, pL), image_matrix(-1, pR)
        rL, sL, _ = rot_scale(JL)
        rR, sR, _ = rot_scale(JR)
        mc["rot"].append((rL - rR) * 60)
        fe_ratio = (1 + U(TOL["ep_f_pct"]) / 100) / (1 + U(TOL["ep_f_pct"]) / 100)
        mc["mag"].append(100 * (sL / sR / fe_ratio - 1))
        mc["mag_tel"].append(100 * (sL / sR - 1))
        for fe in fes:
            qL = copy.deepcopy(pL)
            merge_left(qL, pR, fe, fL, fR)
            for ipd in (56, 65, 76):
                h, v = pointing(qL, pR, fe, float(ipd), fL, fR)
                mc[f"h{int(fe)}_{ipd}"].append(h)
                mc[f"v{int(fe)}_{ipd}"].append(v)
        if verbose and (it + 1) % 250 == 0:
            say(f"   {it + 1} instruments")
    return {k: np.array(v, float) for k, v in mc.items()}, lost


def headline(m):
    """The pass shares used to compare tolerance sets."""
    p10 = lambda ipd: (np.abs(m[f"v10_{ipd}"]) <= LIM_V) & (m[f"h10_{ipd}"] >= -LIM_DIV) & (m[f"h10_{ipd}"] <= LIM_CONV)
    half52, half82 = math.radians(52.7 / 2), math.radians(82.0 / 2)
    return dict(strehl_ge_080=float(np.mean(m["strehl"] >= 0.80)), wfe_l14_486=float(np.mean(m["wfe"] <= 486 / 14)),
                wfe_p50=float(np.percentile(m["wfe"], 50)),
                pointing_10mm=float(min(p10(56).mean(), p10(76).mean())),
                rotation_82=float(np.mean(np.abs(m["rot"]) <= LIM_V / half82)),
                magnification_52=float(np.mean(np.abs(m["mag"]) <= 100 * LIM_V * ARCMIN / half52)),
                magnification_82=float(np.mean(np.abs(m["mag"]) <= 100 * LIM_V * ARCMIN / half82)))


mc, lost = run_mc(NMC)


def stats(a, absolute=False):
    a = a[np.isfinite(a)]
    if absolute:
        a = np.abs(a)
    if len(a) == 0:
        return dict(mean=float("nan"), p50=float("nan"), p90=float("nan"), p975=float("nan"), max=float("nan"),
                    min=float("nan"))
    return dict(mean=float(a.mean()), p50=float(np.percentile(a, 50)), p90=float(np.percentile(a, 90)),
                p975=float(np.percentile(a, 97.5)), max=float(a.max()), min=float(a.min()))


summ = dict(n=NMC, lost=lost,
            strehl_asm=stats(mc["strehl_asm"]), strehl=stats(mc["strehl"]), wfe=stats(mc["wfe"]),
            focus=stats(mc["focus"], True), rot_arcmin=stats(mc["rot"], True), mag_pct=stats(mc["mag"], True),
            m2_decentre_mm=stats(mc["m3"]), m2_tilt_arcmin=stats(mc["m2tilt"]),
            strehl_ge_080=float(np.mean(mc["strehl"] >= 0.80)),
            wfe_le_l14_550=float(np.mean(mc["wfe"] <= 550 / 14)), wfe_le_l14_486=float(np.mean(mc["wfe"] <= 486 / 14)),
            wfe_le_l14_656=float(np.mean(mc["wfe"] <= 656 / 14)),
            asm={f"{k}{fe}": stats(mc[f"asm_{k}{fe}"], True) for fe in (40, 10) for k in ("h", "v")})
pt = {}
for fe in (40, 10):
    for ipd in (56, 65, 76):
        h, v = mc[f"h{fe}_{ipd}"], mc[f"v{fe}_{ipd}"]
        okv, okh = np.abs(v) <= LIM_V, (h >= -LIM_DIV) & (h <= LIM_CONV)
        pt[f"{fe}_{ipd}"] = dict(v=stats(v, True), h=stats(h, True), div_max=float(-np.nanmin(h)), conv_max=float(np.nanmax(h)),
                                 pass_v=float(okv.mean()), pass_h=float(okh.mean()), pass_all=float((okv & okh).mean()))
summ["pointing"] = pt
# Limits for rotation and magnification mismatch that follow from the brief's own 15 arcmin vertical
# limit: either error produces a vertical mismatch that grows toward the edge of the apparent field.
summ["mag_tel_pct"] = stats(mc["mag_tel"], True)
derived = {}
for afov in (52.7, 82.0):
    half = math.radians(afov / 2)
    rot_lim = LIM_V / half                         # arcmin of relative rotation
    mag_lim = 100 * LIM_V * ARCMIN / half          # percent
    derived[str(afov)] = dict(rot_lim_arcmin=rot_lim, mag_lim_pct=mag_lim,
                              rot_pass=float(np.mean(np.abs(mc["rot"]) <= rot_lim)),
                              mag_pass=float(np.mean(np.abs(mc["mag"]) <= mag_lim)),
                              mag_tel_pass=float(np.mean(np.abs(mc["mag_tel"]) <= mag_lim)))
summ["derived_limits"] = derived
res["mc"] = summ
say("   derived limits:", json.dumps(derived))
say(f"   M2 decentre used: median {summ['m2_decentre_mm']['p50']:.2f} mm, max {summ['m2_decentre_mm']['max']:.2f} mm; "
    f"M2 tilt median {summ['m2_tilt_arcmin']['p50']:.1f}', max {summ['m2_tilt_arcmin']['max']:.1f}'; "
    f"focuser travel 97.5 % {summ['focus']['p975']:.2f} mm")
say(f"   Strehl(550) as assembled: median {summ['strehl_asm']['p50']:.3f}; after alignment: median {summ['strehl']['p50']:.3f}, "
    f"10th pct {np.percentile(mc['strehl'], 10):.3f}; share >= 0.80: {summ['strehl_ge_080'] * 100:.1f} %")
say(f"   WFE after alignment: median {summ['wfe']['p50']:.1f} nm, 90th pct {summ['wfe']['p90']:.1f} nm; "
    f"share <= lambda/14 at 550 nm: {summ['wfe_le_l14_550'] * 100:.1f} %, at 486 nm: {summ['wfe_le_l14_486'] * 100:.1f} %")
for k, v in pt.items():
    say(f"   merged at 65, eyepiece_ipd {k}: vertical 97.5 % {v['v']['p975']:.2f}', horizontal 97.5 % {v['h']['p975']:.2f}', "
        f"pass {v['pass_all'] * 100:.1f} %")
say(f"   as assembled, 10 mm: horizontal 97.5 % {summ['asm']['h10']['p975']:.0f}', vertical {summ['asm']['v10']['p975']:.0f}'")
say(f"   rotation between channels 97.5 % {summ['rot_arcmin']['p975']:.2f}'; magnification mismatch 97.5 % {summ['mag_pct']['p975']:.2f} %")

# which group of tolerances costs the most Strehl (each alone, same alignment steps)
grp = {}
for name, g in (("mirror irregularity (six mirrors)", ("figure",)), ("radii and conic constants", ("radii",)),
                ("assembly and alignment residuals", ("align",))):
    ss, ww = [], []
    for it in range(max(200, NMC // 5)):
        p, f = draw_channel(g)
        o = align_channel(1, p, f, resid=("align" in g))
        if o is None or o["final"]["lost"]:
            continue
        ss.append(o["final"]["strehl"])
        ww.append(o["final"]["rms"] * 1e6)
    grp[name] = dict(strehl_p50=float(np.percentile(ss, 50)), strehl_p10=float(np.percentile(ss, 10)),
                     wfe_p50=float(np.percentile(ww, 50)), wfe_p90=float(np.percentile(ww, 90)))
    say(f"   {name:36s}: median Strehl {grp[name]['strehl_p50']:.3f}, WFE median {grp[name]['wfe_p50']:.1f} nm, 90th pct {grp[name]['wfe_p90']:.1f} nm")
res["mc_groups"] = grp

# what would help: the same run with one tolerance set tightened at a time
res["mc_headline"] = headline(mc)
VARIANTS = {
    "Matched optics: radii of both pairs within 0.1 %, eyepieces within 0.2 %": dict(R1_pct=0.1, R2_pct=0.1, ep_f_pct=0.2),
    "Curved mirrors smoother: irregularity 6 nm instead of 10 nm": dict(irr_curved_nm=6.0),
    "Flat mirrors squarer: tilt 2 arcmin instead of 5": dict(flat_tilt=2.0),
}
var = {}
for name, over in VARIANTS.items():
    keep_ = dict(TOL)
    TOL.update(over)
    mv, _ = run_mc(max(300, NMC // 3), fes=(10.0,), verbose=False)
    var[name] = headline(mv)
    TOL.clear()
    TOL.update(keep_)
    say(f"   variant: {name}: " + ", ".join(f"{k} {v * 100:.1f} %" if k != "wfe_p50" else f"{k} {v:.1f} nm" for k, v in var[name].items()))
say("   baseline: " + ", ".join(f"{k} {v * 100:.1f} %" if k != "wfe_p50" else f"{k} {v:.1f} nm" for k, v in res["mc_headline"].items()))
res["mc_variants"] = var


# how strongly the focal length (hence magnification) follows each radius once the telescope is refocused
def efl_refocused(pert):
    p = copy.deepcopy(pert)
    p.setdefault("M2", {})
    for _ in range(3):
        bump(p, "M2", "dz", -analyse(1, p)["focus"] / S_FOC)
    return rot_scale(image_matrix(1, p))[1]


e0 = efl_refocused({})
res["match_sens"] = dict(R1=100 * (efl_refocused({"M1": dict(dR=R1 * 0.001)}) / e0 - 1) / 0.1,
                         R2=100 * (efl_refocused({"M2": dict(dR=R2 * 0.001)}) / e0 - 1) / 0.1)
say(f"   focal length change per 1 % of radius, after refocusing: M1 {res['match_sens']['R1']:+.2f} %, M2 {res['match_sens']['R2']:+.2f} %")


# ---- figures ------------------------------------------------------------------------------------------
fig, axs = plt.subplots(1, 3, figsize=(9.6, 2.9))
ax = axs[0]
ax.hist(mc["strehl"], bins=np.linspace(0.3, 1.0, 36), color=SERIES[0], edgecolor="white", linewidth=0.6)
ax.axvline(0.80, color=INK, lw=1.0)
ax.text(0.795, ax.get_ylim()[1] * 0.96, "0.80 (λ/14)", ha="right", va="top", fontsize=7.5, color=INK2)
ax.set_title("On-axis Strehl at 550 nm, after alignment", loc="left")
ax.set_xlabel("Strehl ratio")
ax.set_ylabel("telescopes")
ax = axs[1]
ax.hist(mc["wfe"], bins=np.linspace(0, 90, 37), color=SERIES[0], edgecolor="white", linewidth=0.6)
for w, ha, dx in ((486, "right", -1.0), (656, "left", 1.0)):
    ax.axvline(w / 14, color=INK, lw=1.0)
    ax.text(w / 14 + dx, ax.get_ylim()[1] * 0.98, f"λ/14 at\n{w} nm", ha=ha, va="top", fontsize=7, color=INK2,
            bbox=dict(fc="white", ec="none", pad=1.2))
ax.set_title("RMS wavefront error, after alignment", loc="left")
ax.set_xlabel("nm")
ax = axs[2]
names = list(grp)
ax.barh(range(len(names)), [grp[n]["wfe_p50"] for n in names], height=0.5, color=SERIES[0])
for i, n in enumerate(names):
    ax.text(grp[n]["wfe_p50"] + 0.6, i, f"{grp[n]['wfe_p50']:.0f} nm", va="center", fontsize=7.5, color=INK)
ax.set_yticks(range(len(names)))
ax.set_yticklabels(["mirror irregularity\n(six mirrors)", "radii and\nconic constants", "assembly and\nalignment residuals"],
                   fontsize=7.5)
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set_xlabel("median RMS wavefront error, that group alone (nm)")
ax.set_title("What costs the most", loc="left")
fig.tight_layout()
save(fig, os.path.join(FIG, "mc_strehl.png"))

fig, axs = plt.subplots(1, 2, figsize=(9.6, 3.6))
for ax, fe in zip(axs, (40, 10)):
    for k, ipd in enumerate((56, 76)):
        ax.scatter(mc[f"h{fe}_{ipd}"], mc[f"v{fe}_{ipd}"], s=5, color=SERIES[k], linewidths=0, alpha=0.7,
                   label=f"eye spacing {ipd} mm")
    ax.plot([-LIM_DIV, LIM_CONV, LIM_CONV, -LIM_DIV, -LIM_DIV], [-LIM_V, -LIM_V, LIM_V, LIM_V, -LIM_V], color=INK, lw=1.0)
    ax.text(LIM_CONV - 1, LIM_V - 1, "allowed", ha="right", va="top", fontsize=7.5, color=INK2)
    ax.set_xlim(-26, 66)
    ax.set_ylim(-20, 20)
    ax.set_title(f"{fe} mm eyepiece ({EFL / fe:.0f}×), merged at 65 mm", loc="left")
    ax.set_xlabel("horizontal error at the eye, arcmin (− diverge, + converge)")
    ax.set_ylabel("vertical error at the eye, arcmin")
hd, lb = axs[0].get_legend_handles_labels()
fig.legend(hd, lb, loc="upper right", ncol=2, bbox_to_anchor=(0.99, 0.93), markerscale=2.5)
fig.suptitle("Pointing error between the two eyes after the eye spacing is changed without re-merging", x=0.01,
             ha="left", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.9))
save(fig, os.path.join(FIG, "mc_pointing.png"))

json.dump(res, open(os.path.join(RES, "stage3.json"), "w"), indent=1)
say("stage 3 done")
