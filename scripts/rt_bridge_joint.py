"""
rt_bridge_joint.py -- what happens to the two images if the fold-optics bridge moves on the bulkhead?

The bridge carries M3, M4, M5, M6 and both eyepieces as one rigid body.  This traces a star on the axis
through both telescopes with the bridge shifted or rotated as a whole about the centre of its joint
face, and reports (a) how far both images move together and (b) how far they move APART, as an angle at
the eye with an ideal eyepiece.  (b) is what the joint has to hold; (a) only re-points the instrument.

Run:  python rt_bridge_joint.py <output_dir>      (needs results/stage1.json)
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt_core import unit, wavefront, strehl, grid_pupil, rot_axis, ARCMIN, ARCSEC
from rt_gb16 import Channel, apparent, R_REF

OUT = sys.argv[1] if len(sys.argv) > 1 else "verification"
S1 = json.load(open(os.path.join(OUT, "results", "stage1.json")))
FOC0 = S1["first_order"]["focus_offset_mm"]
PUP = grid_pupil(26)
PIVOT = np.array([0.0, 0.0, -88.0])           # centre of the joint face (rear face of the bulkhead)


def channel(side, Rm=None, t=None):
    ch = Channel(side, refocus=FOC0)
    if Rm is not None or t is not None:
        Rm = np.eye(3) if Rm is None else Rm
        t = np.zeros(3) if t is None else np.asarray(t, float)
        for s in ch.mirrors[2:]:                 # M3 .. M6 ride on the bridge
            s.origin = PIVOT + Rm @ (s.origin - PIVOT) + t
            s.R = Rm @ s.R
        ch.F = PIVOT + Rm @ (ch.F - PIVOT) + t   # so do the eyepieces
        ch.a, ch.eu, ch.ev = Rm @ ch.a, Rm @ ch.eu, Rm @ ch.ev
    return ch


def look(ch, fe):
    r = ch.trace(0.0, 0.0, PUP)
    W, C, sh = wavefront(r.P, r.d, r.opl, r.ok, ch.F, ch.a, ch.eu, ch.ev, R_REF, refocus=True, iters=4)
    u, v, foc = float(sh @ ch.eu), float(sh @ ch.ev), float(sh @ ch.a)
    rho = math.hypot(u, v)
    ang = rho / fe
    s = math.sin(ang) / rho if rho > 1e-12 else 1.0 / fe
    d = unit(math.cos(ang) * ch.a - s * u * ch.eu - s * v * ch.ev)
    X, Y = apparent(d[None, :])[0]
    return dict(u=u, v=v, focus=foc, X=math.atan(X) / ARCMIN, Y=math.atan(Y) / ARCMIN, strehl=strehl(W, 550.0), frac=float(r.ok.mean()))


base = {(s, fe): look(channel(s), fe) for s in (1, -1) for fe in (10.0, 40.0)}
cases = [("Rotation about the tube axis (z), roll", "1 arcmin", dict(Rm=rot_axis([0, 0, 1], ARCMIN))),
         ("Rotation about the cross axis (x), pitch", "1 arcmin", dict(Rm=rot_axis([1, 0, 0], ARCMIN))),
         ("Rotation about the vertical axis (y), yaw", "1 arcmin", dict(Rm=rot_axis([0, 1, 0], ARCMIN))),
         ("Shift across (x)", "0.1 mm", dict(t=[0.1, 0, 0])),
         ("Shift up (y)", "0.1 mm", dict(t=[0, 0.1, 0])),
         ("Shift along the tube (z)", "0.1 mm", dict(t=[0, 0, 0.1]))]
rows = []
print("Rigid movement of the fold-optics bridge on the bulkhead: effect on the two images")
for name, unit_, kw in cases:
    row = dict(name=name, unit=unit_)
    for fe in (10.0, 40.0):
        L_, R_ = look(channel(1, **kw), fe), look(channel(-1, **kw), fe)
        bL, bR = base[(1, fe)], base[(-1, fe)]
        dXL, dYL, dXR, dYR = L_["X"] - bL["X"], L_["Y"] - bL["Y"], R_["X"] - bR["X"], R_["Y"] - bR["Y"]
        row[f"apart_h_{int(fe)}"], row[f"apart_v_{int(fe)}"] = dXL - dXR, dYL - dYR
        row[f"together_{int(fe)}"] = math.hypot((dXL + dXR) / 2, (dYL + dYR) / 2)
        if fe == 10.0:
            row.update(common_um=1000 * math.hypot((L_["u"] - bL["u"] + R_["u"] - bR["u"]) / 2, (L_["v"] - bL["v"] + R_["v"] - bR["v"]) / 2),
                       focus_diff_mm=(L_["focus"] - bL["focus"]) - (R_["focus"] - bR["focus"]),
                       focus_common_mm=((L_["focus"] - bL["focus"]) + (R_["focus"] - bR["focus"])) / 2,
                       strehl=min(L_["strehl"], R_["strehl"]), light=min(L_["frac"], R_["frac"]) / bL["frac"])
    rows.append(row)
    print(f"  {name:42s} {unit_:9s} images apart at 528x: {row['apart_h_10']:+7.2f}' horizontal, {row['apart_v_10']:+7.2f}' vertical ; "
          f"at 132x: {row['apart_h_40']:+6.2f}', {row['apart_v_40']:+6.2f}' ; both together {row['common_um']:6.1f} um ; "
          f"focus apart {row['focus_diff_mm']:+.3f} mm ; Strehl {row['strehl']:.3f}")
roll = rows[0]
per_arcsec = abs(roll["apart_v_10"]) / 60.0
out = dict(rows=rows, pivot=PIVOT.tolist(), roll_arcmin_at_eye_per_arcsec_528x=per_arcsec,
           roll_limit_arcsec_for_15arcmin=15.0 / per_arcsec, roll_limit_arcsec_for_3arcmin=3.0 / per_arcsec)
json.dump(out, open(os.path.join(OUT, "results", "bridge_joint.json"), "w"), indent=1)
print(f"  roll: {per_arcsec:.3f} arcmin apart at the eye (528x) per arcsecond of bridge roll -> the 15 arcmin vertical limit is reached at "
      f"{out['roll_limit_arcsec_for_15arcmin']:.0f} arcsec of roll; 3 arcmin at {out['roll_limit_arcsec_for_3arcmin']:.1f} arcsec")
