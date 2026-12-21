"""
gb16_mech_analysis.py -- does each adjuster do its job?  (plain Python, no FreeCAD needed)

For every adjustment in the optical train this works out, from the thread pitch and the lever arm in the
CAD model and from the ray-traced sensitivities (verification/results/stage3.json):
  * how far the image moves, or how much wavefront error appears, per turn of the knob;
  * how many degrees of knob rotation correspond to the step the adjustment has to resolve;
  * whether the adjustment range and the spring preload are enough.
An adjustment is called "too coarse" when the required step is under 3 degrees of knob rotation
(about 0.4 mm at the rim of a 15 mm knob), which is where fingers stop being repeatable.

Run:  python cad/gb16_mech_analysis.py A      (or B ... H)

Revision H (DC-001): the user's image merge is on the M3 stage (two differential adjusters, 0.05 mm per turn, 36 mm from the
pivot); the M5 adjusters are set in the factory.  The adjuster 36 mm along y turns the stalk about the global x axis, which
tilts M3 about its long axis by only cos 45 degrees of that angle: its effective lever is 36 / cos 45 = 50.9 mm.
(DC-004) eye spacing from 54 mm; focuser travel 10.0 in / 10.5 out of the nominal shoulder position.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REV = sys.argv[1] if len(sys.argv) > 1 else "A"
L6F = float(sys.argv[2]) if len(sys.argv) > 2 else (64.0 if REV == "A" else 70.0)
L56 = 126.0 - L6F
S3 = json.load(open(os.path.join(HERE, "..", "verification", "results", "stage3.json")))
sens = {s["name"]: s for s in S3["sensitivity"]}
AM = math.radians(1 / 60)
MIN_DEG = 3.0


def um_per_arcmin(name):
    s = sens[name]
    return math.hypot(s["du_um"], s["dv_um"])


# image shift at the focal plane per arcminute of mirror tilt.  M5 and M6 depend on the diagonal's
# leg lengths: shift = 2 x (distance to the focal plane) x tilt x (geometry factor from the ray trace)
k5_long = um_per_arcmin("M5 tilt about its long axis") / (2 * (62 + 64) * AM * 1000)
k5_short = um_per_arcmin("M5 tilt about its short axis") / (2 * (62 + 64) * AM * 1000)
k6_long = um_per_arcmin("M6 tilt about its long axis") / (2 * 64 * AM * 1000)
k6_short = um_per_arcmin("M6 tilt about its short axis") / (2 * 64 * AM * 1000)
S = dict(M3_long=um_per_arcmin("M3 tilt about its long axis"), M3_short=um_per_arcmin("M3 tilt about its short axis"),
         M4_long=um_per_arcmin("M4 tilt about its long axis"), M4_short=um_per_arcmin("M4 tilt about its short axis"),
         M5_long=k5_long * 2 * 126 * AM * 1000, M5_short=k5_short * 2 * 126 * AM * 1000,
         M6_long=k6_long * 2 * L6F * AM * 1000, M6_short=k6_short * 2 * L6F * AM * 1000,
         M1_tilt_nm=sens["M1 tilt about x"]["wfe_nm"], M2_tilt_nm=sens["M2 tilt about x"]["wfe_nm"],
         M2_dec_nm_per_0p1=sens["M2 decentre, across (x)"]["wfe_nm"], focus_per_mm_spacing=abs(S3["focus_per_mm_spacing"]))

B = REV != "A"
H = REV >= "H"
rows = []


def adj(name, where, pitch, lever, need_arcmin, basis, um=None, kind="user", range_need=None, range_have=None):
    per_turn = pitch / lever / AM                       # arcmin of tilt per turn
    deg = need_arcmin / per_turn * 360.0
    r = dict(name=name, where=where, pitch=pitch, lever=lever, arcmin_per_turn=per_turn, need_arcmin=need_arcmin, deg_for_step=deg,
             ok=bool(deg >= MIN_DEG), basis=basis, kind=kind)
    if um:
        r["image_um_per_turn"] = per_turn * um
        r["eye_arcmin_per_turn_132x"] = per_turn * um / 1000 / 40.0 / AM
        r["eye_arcmin_per_turn_528x"] = per_turn * um / 1000 / 10.0 / AM
    if range_need is not None:
        r.update(range_need=range_need, range_have=range_have, range_ok=bool(range_have >= range_need))
    rows.append(r)


# --- curved mirrors
adj("M1 collimation bolts (3)", "rear of the bulkhead", 1.0, 166.0, 0.5,
    "coarse: aim the primary at the secondary within 0.5 arcmin; the secondary's tilt screws do the fine work", kind="shop",
    range_need=30.0, range_have=3.0 / 166.0 / AM)
adj("M2 tilt screws (3)", "behind the secondary, reached from the tube mouth", 0.25, 48.0, 8.0 / S["M2_tilt_nm"],
    f"axial coma under 8 nm RMS; 1 arcmin of tilt gives {S['M2_tilt_nm']:.0f} nm", kind="shop",
    range_need=20.0, range_have=1.5 / 48.0 / AM)
# --- flats
if H:
    lev3 = 36.0
    adj("M3 merge, horizontal (short axis)", "rear face of the bridge, knob outside the back plate", 0.05, lev3, 3.0 * 10.0 * AM * 1000 / S["M3_short"],
        "set the two images within 3 arcmin horizontally at the eye at 528x", um=S["M3_short"],
        range_need=30.0, range_have=1.0 / lev3 / AM)          # M3 also does the coarse alignment (30'); 1 mm of adjuster travel assumed
    adj("M3 merge, vertical (long axis)", "rear face of the bridge, knob outside the back plate", 0.05, lev3 / math.cos(math.radians(45)),
        3.0 * 10.0 * AM * 1000 / S["M3_long"], "set the two images within 3 arcmin vertically at the eye at 528x (stalk turns about x: "
        "effective lever 36 / cos 45 mm)", um=S["M3_long"], range_need=30.0, range_have=1.0 / (lev3 / math.cos(math.radians(45))) / AM)
else:
    adj("M3 tilt, about its short axis", "rear face of the bridge", 0.25, 27.0, 300.0 / S["M3_short"],
        "coarse: bring the image within 0.3 mm of the eyepiece axis; M5 does the fine work", um=S["M3_short"], kind="shop",
        range_need=30.0, range_have=2.0 / 27.0 / AM)
    adj("M3 tilt, about its long axis", "rear face of the bridge", 0.25, 27.0, 300.0 / S["M3_long"],
        "as above", um=S["M3_long"], kind="shop")
adj("M4 push screws (3)", "back of the M4 bracket, bench only", 0.5, 21.0 if REV in ("A", "B", "C") else 15.0, 1.0, "set once: square within 1 arcmin (keeps image rotation and drift small)",
    um=S["M4_short"], kind="shop")
merge_pitch = 0.05 if B else 0.25
m5 = "M5 factory adjuster" if H else "M5 merge"
adj(f"{m5}, vertical", "rear of each carriage" + (", locked and capped" if H else ""), merge_pitch, 20.0, 3.0 * 10.0 * AM * 1000 / S["M5_short"],
    "set the two images within 3 arcmin vertically at the eye at 528x", um=S["M5_short"], kind="shop" if H else "user",
    range_need=300.0 / S["M5_short"], range_have=(0.25 if B else 3.0) / 20.0 / AM)
adj(f"{m5}, horizontal", "rear of each carriage" + (", locked and capped" if H else ""), merge_pitch, 24.0, 5.0 * 10.0 * AM * 1000 / S["M5_long"],
    "set the two images within 5 arcmin horizontally at the eye at 528x", um=S["M5_long"], kind="shop" if H else "user",
    range_need=300.0 / S["M5_long"], range_have=(0.25 if B else 3.0) / 24.0 / AM)
adj("M6 push screws (3)", "front of the turret, bench only", 0.5, 28.0, 1.0, "set once: square within 1 arcmin", um=S["M6_short"], kind="shop")
for r in rows:
    r["kind_text"] = "user" if r["kind"] == "user" else "shop"

# --- linear adjustments
lin = []


def linadj(name, per_turn, need, basis, deg_min=MIN_DEG, extra=""):
    deg = need / per_turn * 360.0
    lin.append(dict(name=name, mm_per_turn=per_turn, need_mm=need, deg_for_step=deg, ok=bool(deg >= deg_min), basis=basis, extra=extra))


linadj("M2 spacing ring", 1.0, 1.0 / S["focus_per_mm_spacing"], f"put the focus within 1 mm; focus moves {S['focus_per_mm_spacing']:.1f} mm per mm of spacing")
linadj("M2 centring nuts (4)", 0.8, 0.05, f"centre within 0.05 mm; 0.1 mm gives {S['M2_dec_nm_per_0p1']:.0f} nm of coma before the tilt screws remove it")
linadj("Eye-spacing knob", math.pi * 12.0, 0.5, "set each eyepiece within 0.5 mm of the eye")
foc_lead = 4.0 if B else 12.0
linadj("Helical focuser", foc_lead, 0.05, "depth of focus is 0.19 mm either way at f/13; resolve a quarter of it")

# --- focus travel budget
need_in, need_out = (5.5 if H else 4.5), 5.5      # eye-spacing travel moves the image this far in / out (rev H: from 54 mm)
allow = 5.0                                        # parfocal spread of eyepieces and the observer's eyesight
have_in, have_out = (6.5, 9.0) if not B else ((10.0, 10.5) if H else (9.5, 11.0))
focus = dict(image_in=need_in, image_out=need_out, allowance=allow, need_in=need_in + allow, need_out=need_out + allow,
             have_in=have_in, have_out=have_out, ok=bool(have_in >= need_in + allow and have_out >= need_out + allow), L6F=L6F, L56=L56)

# --- preloads against weight
pre = []


def preload(name, force, mass_kg, basis, need=3.0):
    w = mass_kg * 9.81
    pre.append(dict(name=name, preload_N=force, weight_N=w, factor=force / w, ok=bool(force / w >= need), need=need, basis=basis))


preload("M1 collimation springs (each of 3)", 150.0 if B else 100.0, (9.55 + 1.05) / 3, "the spring must hold the yoke on the bolt with the mirror's weight on it at the zenith")
preload("M2 pull bolt disc springs", 150.0, 1.0, "cell and mirror, about 1.0 kg, hanging face down at the zenith")
preload("M3 pull-bolt spring", 48.0, 0.33, "stalk and mirror")
preload("M4 pull screw disc springs", 40.0, 0.045, "cell and mirror")
preload("M5 tension spring", 6.0, 0.027, "cell and mirror; also holds through a 5 g knock (1.3 N)")
preload("M6 pull screw disc springs", 40.0, 0.045, "cell and mirror")

# --- linear guide: what clearance in the blocks would do, and why preload is specified
blk_dx, blk_dy = 46.0, 78.0
play_um = 5.0
yaw = play_um * 1e-3 / blk_dx                       # carriage rotation from 5 um of clearance, rad
img = 2 * 163.0 * yaw * 1000 / 2                    # image movement relative to the eyepiece, um (rigid carriage: about L x angle)
guide = dict(play_um=play_um, tilt_arcsec=yaw / AM * 60, image_um=img, eye_arcmin_528x=img / 1000 / 10.0 / AM,
             text="5 um of clearance in the guide blocks would let a carriage rock and move the image at the eye by this much; hence preloaded blocks "
                  + ("(medium preload from rev H, DC-009)" if H else "(light preload)"))

# --- joint between the bridge box and the bulkhead (revision C on)
joint = None
try:
    CK = json.load(open(os.path.join(HERE, "out", f"checks_rev{REV}.json")))
    BJ = json.load(open(os.path.join(HERE, "..", "verification", "results", "bridge_joint.json")))
except FileNotFoundError:
    CK, BJ = {}, None
if CK.get("joint", {}).get("has_joint") and BJ:
    J = CK["joint"]
    W = J["mass_g"] / 1000.0 * 9.81                         # weight carried by the joint, N
    Mb = W * J["arm_mm"] / 1000.0                           # bending moment at the joint with the tube horizontal, N.m
    n, preload, mu = J["bolts"], 5000.0, 0.15               # M6 at 6 N.m: about 5 kN each; aluminium on aluminium, dry
    clamp = n * preload
    row_gap = 2 * J["bolt_row_y"] / 1000.0                  # distance between the upper and lower rows of screws, m
    pull_per_bolt = Mb / row_gap / 7.0                      # the moment shared by the seven screws of one row
    roll_per_arcsec = BJ["roll_arcmin_at_eye_per_arcsec_528x"]
    fit_play = 0.010                                        # worst relative play of an 8 H7 / m6 dowel pair, mm
    repeat_arcsec = fit_play / J["dowel_base_mm"] / AM * 60.0
    # torsion of the box under an observer's sideways push on one eyepiece: 5 N at 130 mm above the axis.
    # Closed thin-wall section 592 x 92 mm (mid-wall), 4 mm wall, 120 mm long; taken at one tenth of its closed
    # value because the top is notched for the turrets and the rear is closed only by the bolted back plate.
    A_encl, perim, t_w, Lb, G_al = 596.0 * 96.0, 2 * (596.0 + 96.0), 4.0, 120.0, 26000.0
    Jt = 4 * A_encl ** 2 * t_w / perim / 10.0
    push_T = 5.0 * 130.0
    twist_arcsec = push_T * Lb / (G_al * Jt) / AM * 60.0
    # the bulkhead as a spring: how far the bridge nods (pitch) between zenith and horizon.  The flange is taken
    # as rigid; the strips of the 12 mm plate above and below it (as long as the flange, from the flange edge to
    # the plate's perimeter screws 228 mm from the tube axes) bend like beams clamped at the housing wall.
    # Pitch moves both images together and does not separate them (bridge_joint.json), so this only needs to be small.
    E_al, t_p, nu = 70000.0, 12.0, 0.33
    c_f = J["bolt_row_y"] + J["flange"][0] / 2.0             # half height of the flange, mm
    b_f = 2.0 * (300.0 + J["flange"][0])                    # length of the flange, mm
    L_s = 228.0 - c_f                                       # free length of each strip, mm
    EI = E_al * t_p ** 3 / (12 * (1 - nu ** 2)) * b_f       # N.mm2
    k_strip = 4 * EI / L_s + 2 * (6 * EI / L_s ** 2) * c_f + 12 * EI / L_s ** 3 * c_f ** 2      # N.mm per rad, one strip
    pitch_arcsec = Mb * 1000.0 / (2 * k_strip) / AM * 60.0
    pitch_row = [r for r in BJ["rows"] if "pitch" in r["name"].lower()]
    um_per_arcmin = (pitch_row[0].get("common_um", 124.4) if pitch_row else 124.4)
    joint = dict(mass_kg=J["mass_g"] / 1000.0, weight_N=W, arm_mm=J["arm_mm"], moment_Nm=Mb, bolts=n, preload_N=preload, clamp_N=clamp,
                 slip_capacity_N=mu * clamp, slip_factor=mu * clamp / W, slip_factor_3g=mu * clamp / (3 * W),
                 pull_per_bolt_N=pull_per_bolt, pull_fraction_of_preload=pull_per_bolt / preload,
                 roll_arcmin_at_eye_per_arcsec=roll_per_arcsec, roll_limit_arcsec_15=15.0 / roll_per_arcsec, roll_limit_arcsec_3=3.0 / roll_per_arcsec,
                 dowel_base_mm=J["dowel_base_mm"], dowel_play_mm=fit_play, refit_roll_arcsec=repeat_arcsec,
                 refit_at_eye_arcmin=repeat_arcsec * roll_per_arcsec, push_twist_arcsec=twist_arcsec,
                 push_at_eye_arcmin=twist_arcsec * roll_per_arcsec,
                 bulkhead_pitch_arcsec=pitch_arcsec, bulkhead_pitch_image_um=pitch_arcsec / 60.0 * um_per_arcmin,
                 head_bearing_MPa=preload / (math.pi / 4 * (11.0 ** 2 - 6.6 ** 2)), sens_rows=BJ["rows"])   # 11 mm washer over a 6.6 mm hole
    joint["ok"] = bool(joint["slip_factor_3g"] >= 5 and joint["pull_fraction_of_preload"] <= 0.1 and joint["refit_at_eye_arcmin"] <= 15.0
                       and joint["push_at_eye_arcmin"] <= 3.0 and joint["bulkhead_pitch_image_um"] <= 50.0)

out = dict(rev=REV, adjusters=rows, linear=lin, focus=focus, preloads=pre, guide=guide, sens=S, joint=joint)
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
json.dump(out, open(os.path.join(HERE, "out", f"analysis_rev{REV}.json"), "w"), indent=1)

print(f"Adjuster check, revision {REV}  (diagonal legs: M5-M6 {L56:.0f} mm, M6-focus {L6F:.0f} mm)")
for r in rows:
    eye = f", {r['eye_arcmin_per_turn_528x']:.0f}' per turn at the eye at 528x" if "eye_arcmin_per_turn_528x" in r else ""
    rng = f", range {r['range_have']:.0f}' of {r['range_need']:.0f}' needed {'ok' if r['range_ok'] else 'SHORT'}" if "range_need" in r else ""
    print(f"  {'ok        ' if r['ok'] else 'TOO COARSE'} {r['name']:30s} {r['arcmin_per_turn']:6.1f}' per turn; step {r['need_arcmin']:.2f}' = {r['deg_for_step']:5.1f} deg of knob{eye}{rng}")
for r in lin:
    print(f"  {'ok        ' if r['ok'] else 'TOO COARSE'} {r['name']:30s} {r['mm_per_turn']:6.2f} mm per turn; step {r['need_mm']:.3f} mm = {r['deg_for_step']:5.1f} deg of knob")
print(f"  focus travel: need {focus['need_in']:.1f} in / {focus['need_out']:.1f} out, have {have_in:.1f} / {have_out:.1f}: {'ok' if focus['ok'] else 'SHORT'}")
for p in pre:
    print(f"  {'ok        ' if p['ok'] else 'TOO WEAK  '} {p['name']:36s} preload {p['preload_N']:.0f} N = {p['factor']:.1f} x weight")
print(f"  guide clearance of 5 um would move the image {guide['image_um']:.0f} um = {guide['eye_arcmin_528x']:.1f}' at the eye at 528x")
if joint:
    j = joint
    print(f"  bridge joint ({'ok' if j['ok'] else 'NOT OK'}): carries {j['mass_kg']:.2f} kg, centre of gravity {j['arm_mm']:.0f} mm behind the bulkhead -> "
          f"{j['weight_N']:.0f} N shear, {j['moment_Nm']:.1f} N.m with the tube horizontal")
    print(f"     {j['bolts']} x M6 at 5 kN = {j['clamp_N'] / 1000:.0f} kN clamp; friction holds {j['slip_capacity_N'] / 1000:.0f} kN = {j['slip_factor']:.0f} x the weight "
          f"({j['slip_factor_3g']:.0f} x at 3 g); the moment adds {j['pull_per_bolt_N']:.1f} N per screw = {j['pull_fraction_of_preload'] * 100:.2f} % of preload")
    print(f"     roll: {j['roll_arcmin_at_eye_per_arcsec']:.2f}' apart at the eye (528x) per arcsec; limit 15' at {j['roll_limit_arcsec_15']:.0f} arcsec; "
          f"dowels {j['dowel_base_mm']:.0f} mm apart with {j['dowel_play_mm'] * 1000:.0f} um play refit within {j['refit_roll_arcsec']:.1f} arcsec = "
          f"{j['refit_at_eye_arcmin']:.1f}' at the eye")
    print(f"     a 5 N sideways push on one eyepiece twists the box about {j['push_twist_arcsec']:.2f} arcsec = {j['push_at_eye_arcmin']:.2f}' at the eye (hand estimate)")
    print(f"     the 12 mm bulkhead lets the bridge nod {j['bulkhead_pitch_arcsec']:.1f} arcsec between zenith and horizon: both images move together "
          f"{j['bulkhead_pitch_image_um']:.1f} um, none apart (hand estimate); pressure of each washer on the flange {j['head_bearing_MPa']:.0f} MPa")
