"""
gb16_drive_sizing.py -- sizing of the altitude and azimuth drives and clutches.

Plain Python (no FreeCAD).  Masses, inertias and lever arms are read from the checks of the CAD model
(cad/out/checks_rev<REV>.json); gear data are those of cad/gb16_drives.py.  Writes cad/out/drive_sizing_rev<REV>.txt
and .json.

    python gb16_drive_sizing.py [REV]

What is calculated
  1  load torque on each axis: bearing friction, imbalance, wind, acceleration
  2  clutch: clamp force for the working torque, what the hand must do at the knob, the highest torque it can reach
  3  worm gear: efficiency, self-locking, tooth bending in the bronze wheel, load on the worm bearings
  4  belt and motor: torque and speed needed against what the motor gives
  5  resolution of motor and axis encoder; speeds

The assumptions (friction coefficients, wind speed, accessory load) are listed in the output so that they can be changed.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REV = sys.argv[1] if len(sys.argv) > 1 else "J"
OUT = os.path.join(HERE, "out")
C = json.load(open(os.path.join(OUT, f"checks_rev{REV}.json")))
G = 9.81
lines = []


def say(s=""):
    print(s)
    lines.append(s)


# ---------------------------------------------------------------------------------------------- data
MODULE, Z_ALT, Z_AZ = 1.5, 110, 170
D_WORM = 30.0                                  # pitch diameter of the worm, single start
FACE = 16.0                                    # face width of the wheels
BELT = 72 / 24                                 # belt stage
MOTOR_HOLD, I_RATED = 3.0, 4.2                 # N.m and A: NEMA 23 stepper, two-phase, both phases on at the rated current
R_PH, L_PH, POLE_PAIRS = 0.82, 3.6e-3, 50      # ohm and H per phase; 200 full steps a turn
V_BUS, I_SET = 24.0, 2.0                       # supply, and the r.m.s. phase current the controller board sets (TMC5160 driver)
PULL_OUT = 0.7                                 # share of the ideal torque counted on in open-loop running
MICROSTEPS = 200 * 256                         # per turn of the motor


def motor_torque(rpm):
    """Usable torque at a speed: the phase current the 24 V supply can still push against the back-EMF and the
    inductance, up to the set current, times the torque constant, times the pull-out share."""
    k = MOTOR_HOLD / (math.sqrt(2.0) * I_RATED)             # N.m per ampere of peak phase current (sine drive); also V.s/rad
    w = rpm * 2 * math.pi / 60.0
    e, x, v = k * w, POLE_PAIRS * w * L_PH, 0.95 * V_BUS
    i_pk = math.sqrt(2.0) * I_SET
    if e >= v:
        return 0.0
    z2 = R_PH ** 2 + x ** 2
    i_v = (-e * R_PH + math.sqrt((e * R_PH) ** 2 - z2 * (e * e - v * v))) / z2
    return PULL_OUT * k * min(i_pk, i_v)


MOTOR_USE = motor_torque(0.0)                  # about 1.0 N.m
ENC_AXIS = 2 ** 20                             # counts per turn of the axis encoder
MU_RUN, MU_START = 0.08, 0.14                  # hardened steel worm on tin bronze, greased: running and breaking away
ALPHA_N = math.radians(20.0)
ETA_BELT = 0.96
SIGMA_BRONZE = 60.0                            # MPa, allowable bending stress of CuSn12 for static and slow loading
SLEW = 2.0                                     # deg/s, design slewing speed (rev M, D-031 / P6-DEC-1: the firmware caps every slew at 2 deg/s; was 4.0)
T_ACC = 1.0                                    # s to reach it
WIND = 10.0                                    # m/s gust taken for the design case (36 km/h)
ACCESSORY = 1.0                                # kg of unbalanced extra load at the eyepieces (heavier eyepieces, a camera)
OUT_OF_LEVEL = 1.0                             # degrees the base may be out of level
CLUTCH_ALT = 35.0                              # N.m, working torque of the altitude clutch (rev J, P3-STR-13: was 25; the stack bottoms at about 38)
CLUTCH_AZ = 31.0                               # N.m, working torque of the azimuth clutch (rev L, D-030: was 25; set at end of line with a torque sensor U <= 0.5 %)
CLUTCH_T = CLUTCH_AZ
I_ALT, I_AZ = C["drive"]["I_alt_kgm2"], C["drive"]["I_az_kgm2"]
M_TUBE = C["drive"]["tube_g"] / 1000.0
M_TURN = C["drive"]["turning_g"] / 1000.0
ARM_EP = C["drive"]["eyepiece_arm_mm"] / 1000.0
E_ROT = C["mass"]["az_moment_Nm"] / (M_TURN * G)          # offset of the turning mass from the pier axis, m
res = dict(rev=REV)

say(f"GB-16 DRIVE SIZING (CAD revision {REV})")
say("=" * 78)
say(f"tube assembly {M_TUBE:.1f} kg, inertia about the altitude axis {I_ALT:.1f} kg.m2")
say(f"everything that turns in azimuth {M_TURN:.1f} kg, inertia about the pier axis {I_AZ:.1f} kg.m2, centre of gravity {E_ROT * 1000:.0f} mm from the pier axis")
say("")

# ---------------------------------------------------------------------------------------------- 1 loads
say("1  LOAD TORQUE ON EACH AXIS (N.m)")
q = 0.5 * 1.225 * WIND ** 2
alpha = math.radians(SLEW) / T_ACC
# altitude: two 6012-2RS bearings and two felt seals; side area of the twin tube about 0.60 m2, its centre 0.24 m ahead of the axis
alt = dict(friction=0.0015 * M_TUBE * G * 0.030 + 2 * 0.15 + 2 * 0.10,
           imbalance=ACCESSORY * G * ARM_EP,
           wind=q * 1.2 * 0.60 * 0.24,
           acceleration=I_ALT * alpha)
# azimuth: crossed-roller ring 178 mm mean diameter with its preload and seal; frontal area about 1.2 m2, centre of pressure 0.10 m from the pier axis
az = dict(friction=0.005 * M_TURN * G * 0.089 + 1.0,
          imbalance=M_TURN * G * E_ROT * math.sin(math.radians(OUT_OF_LEVEL)),
          wind=q * 1.2 * 1.20 * 0.10,
          acceleration=I_AZ * alpha)
for nm, d in (("altitude", alt), ("azimuth", az)):
    d["total"] = sum(d.values())
    say(f"   {nm:9s} friction {d['friction']:5.2f}   imbalance {d['imbalance']:5.2f}   wind {d['wind']:5.2f}   acceleration {d['acceleration']:5.2f}   total {d['total']:5.1f}")
say(f"   (imbalance: {ACCESSORY:.1f} kg extra at the eyepieces, {ARM_EP * 1000:.0f} mm from the altitude axis; base {OUT_OF_LEVEL:.0f} degree out of level for azimuth;")
say(f"    wind: gust of {WIND:.0f} m/s; acceleration: to {SLEW:.0f} deg/s in {T_ACC:.0f} s)")
say(f"   clutch working torque {CLUTCH_ALT:.0f} N.m altitude: {CLUTCH_ALT / alt['total']:.1f} times the altitude load; {CLUTCH_AZ:.0f} N.m azimuth: {CLUTCH_AZ / az['total']:.1f} times the azimuth load")
res["load_Nm"] = dict(altitude=alt, azimuth=az)
say("")

# ---------------------------------------------------------------------------------------------- 2 clutches
say("2  CLUTCHES")


def belleville(De, Di, t, h0, s, E=206000.0, nu=0.3):
    """Force of one disc spring at deflection s (Almen and Laszlo, as in DIN 2092)."""
    d = De / Di
    K1 = (1 / math.pi) * ((d - 1) / d) ** 2 / ((d + 1) / (d - 1) - 2 / math.log(d))
    return 4 * E / (1 - nu ** 2) * t ** 4 / (K1 * De ** 2) * (s / t) * ((h0 / t - s / t) * (h0 / t - s / (2 * t)) + 1)


# altitude: two friction faces 80 / 132 mm, four DIN 2093 C 56 springs in series, knob on M28 x 1.5 over a needle thrust bearing
MU_C, R_M, N_SPR, STOP = 0.30, (40.0 + 66.0) / 2 / 1000.0, 4, 1.75     # rev L (P5-PRD-4): free stop travel 1.75 mm (rev K 1.5), taken back by a selective shim
WINDOW = (34.8, 36.2)                                                    # rev L (P5-PRD-4): EOL-06 window of the bottomed knob, N.m
F_need = CLUTCH_ALT / (2 * MU_C * R_M)
lo, hi = 0.0, 1.95
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if belleville(56.0, 28.5, 1.5, 1.95, mid) < F_need else (lo, mid)
s_work = lo
travel = N_SPR * s_work
F_stop = belleville(56.0, 28.5, 1.5, 1.95, STOP / N_SPR)
T_stop = 2 * MU_C * F_stop * R_M
d2, pitch = 27.026, 1.5
lam, rho = math.atan(pitch / (math.pi * d2)), math.atan(0.15 / math.cos(math.radians(30)))
T_knob = F_need * (d2 / 2000.0 * math.tan(lam + rho) + 0.005 * 0.0195)
p_face = F_need / (math.pi * (66.0 ** 2 - 40.0 ** 2))
say(f"   altitude: {CLUTCH_ALT:.0f} N.m needs {F_need:.0f} N on the two friction faces (friction {MU_C}, mean radius {R_M * 1000:.0f} mm), {p_face:.2f} MPa on the facing")
say(f"             each disc spring is flattened {s_work:.2f} mm of 1.95 mm; four in series: the knob travels {travel:.2f} mm = {travel / pitch:.2f} turn")
say(f"             torque at the 92 mm knob {T_knob:.1f} N.m ({T_knob / 0.046:.0f} N at its rim)")
# rev L (P5-PRD-4): the selective stop shim: the knob bottoms on it at the centre of the EOL window (nominal facing friction)
T_tr = lambda tr: 2 * MU_C * belleville(56.0, 28.5, 1.5, 1.95, tr / N_SPR) * R_M
t_mid = 0.5 * (WINDOW[0] + WINDOW[1])
lo, hi = 0.0, STOP
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if T_tr(mid) < t_mid else (lo, mid)
SHIM = round((STOP - lo) / 0.025) * 0.025                    # shim set in 0.025 mm steps
T_shim = T_tr(STOP - SHIM)
say(f"             unshimmed the knob would bottom after {STOP:.2f} mm: {F_stop:.0f} N, {T_stop:.1f} N.m; with the selected stop shim {SHIM:.3f} mm "
    f"(set 0.05-0.60 mm in 0.025 mm steps, EOL-06) it bottoms after {STOP - SHIM:.3f} mm at {T_shim:.2f} N.m (window {WINDOW[0]}-{WINDOW[1]} N.m)")
res["clutch_alt"] = dict(force_N=F_need, spring_deflection_mm=s_work, knob_travel_mm=travel, knob_turns=travel / pitch, knob_torque_Nm=T_knob,
                         stop_torque_unshimmed_Nm=T_stop, stop_free_travel_mm=STOP, shim_nominal_mm=SHIM, stop_torque_Nm=T_shim, window_Nm=list(WINDOW),
                         facing_pressure_MPa=p_face)
T_stop = T_shim                                              # rev L (P5-PRD-4): the worm sees the shimmed stop
# azimuth: bronze shoe 17.8 mm on the 110 mm tube, pushed by the ball end of an M10 stud; the tube bears on its two bronze bushes opposite
MU_SHOE, MU_BUSH, R_T = 0.18, 0.15, 0.055
N_shoe = CLUTCH_AZ / (R_T * 2 * MU_SHOE)            # rev J (P3-STR-11): two opposed shoes (was one shoe against the two bushes)
d2, pitch = 9.026, 1.5
lam = math.atan(pitch / (math.pi * d2))
T_knob_az = N_shoe * (d2 / 2000.0 * math.tan(lam + rho) + 0.10 * 0.001)
p_shoe = N_shoe / (math.pi * 8.9 ** 2)
say(f"   azimuth:  {CLUTCH_AZ:.0f} N.m needs {N_shoe:.0f} N on the two opposed shoes (friction {MU_SHOE} at each), {p_shoe:.1f} MPa on each face")
say(f"             torque at the 70 mm knob {T_knob_az:.1f} N.m ({T_knob_az / 0.035:.0f} N at its rim)")
res["clutch_az"] = dict(force_N=N_shoe, knob_torque_Nm=T_knob_az, shoe_pressure_MPa=p_shoe)
say("")

# ---------------------------------------------------------------------------------------------- 3 worm gears
say("3  WORM GEARS (module 1.5, single-start worm of 30 mm pitch diameter, bronze wheels 16 mm wide)")
gamma = math.atan(MODULE / D_WORM)
rho_run, rho_start = math.atan(MU_RUN / math.cos(ALPHA_N)), math.atan(MU_START / math.cos(ALPHA_N))
eta_run, eta_start = math.tan(gamma) / math.tan(gamma + rho_run), math.tan(gamma) / math.tan(gamma + rho_start)
say(f"   lead angle {math.degrees(gamma):.2f} deg; friction angle {math.degrees(rho_run):.2f} deg running, {math.degrees(rho_start):.2f} deg at rest: "
    f"self-locking ({'yes' if gamma < rho_run else 'no'}), so each axis holds with the motor off")
say(f"   efficiency with the worm driving: {eta_run:.2f} running, {eta_start:.2f} breaking away")
res["worm"] = dict(lead_angle_deg=math.degrees(gamma), eta_run=eta_run, eta_start=eta_start, self_locking=gamma < rho_run, axes={})
for nm, z in (("altitude", Z_ALT), ("azimuth", Z_AZ)):
    r = MODULE * z / 2000.0
    CLUTCH_T = CLUTCH_ALT if nm == "altitude" else CLUTCH_AZ
    Ft = CLUTCH_T / r
    y = 0.154 - 0.912 / z                                   # Lewis form factor, 20 deg full depth, on the circular pitch
    F_allow = SIGMA_BRONZE * FACE * math.pi * MODULE * y
    Fr = Ft * math.tan(ALPHA_N) / math.cos(gamma)
    T_stop_here = T_stop if nm == "altitude" else CLUTCH_T
    say(f"   {nm:9s} {z} teeth, {2000 * r:.0f} mm: at {CLUTCH_T:.0f} N.m the tooth load is {Ft:.0f} N (allowed on one tooth {F_allow:.0f} N: factor {F_allow / Ft:.1f}"
        + (f"; {F_allow * r / T_stop:.1f} at the {T_stop:.0f} N.m the clutch can reach)" if nm == "altitude" else ")"))
    say(f"             the worm bearings carry {Ft:.0f} N along the worm and {Fr:.0f} N across it (7001 pair: about 2700 N static)")
    res["worm"]["axes"][nm] = dict(teeth=z, pitch_diameter_mm=2000 * r, tooth_load_N=Ft, allowed_N=F_allow, factor=F_allow / Ft, worm_axial_N=Ft)
say("")

# ---------------------------------------------------------------------------------------------- 4 belt and motor
say(f"4  BELT AND MOTOR (GT2 belt 9 mm, 24 : 72 teeth; NEMA 23 stepper, {MOTOR_HOLD:.1f} N.m holding torque at {I_RATED:.1f} A, driven at {I_SET:.1f} A r.m.s. from {V_BUS:.0f} V)")
say(f"   usable motor torque (open loop, {PULL_OUT:.0%} of the ideal): {MOTOR_USE:.2f} N.m at low speed, " + ", ".join(f"{motor_torque(n):.2f} at {n}" for n in (200, 300, 400, 600))
    + " rev/min: above about 250 rev/min the 24 V supply limits the current")
res["motor"] = {}
for nm, z, load in (("altitude", Z_ALT, alt["total"]), ("azimuth", Z_AZ, az["total"])):
    ratio = z * BELT
    CLUTCH_T = CLUTCH_ALT if nm == "altitude" else CLUTCH_AZ
    Tw_run, Tw_start = CLUTCH_T / (z * eta_run), CLUTCH_T / (z * eta_start)
    Tm_run, Tm_start = Tw_run / (BELT * ETA_BELT), Tw_start / (BELT * ETA_BELT)
    Tm_load = load / (z * eta_run * BELT * ETA_BELT)
    rpm = SLEW * ratio / 6.0
    T_slew = motor_torque(rpm)
    rpm_max = max(n for n in range(50, 2000, 10) if motor_torque(n) >= 2.0 * Tm_run)       # twice what slips the clutch, so the axis never stalls before it slips
    belt_N = Tw_start / 0.02292
    say(f"   {nm:9s} ratio {ratio:.0f} : 1; motor torque for the design load {Tm_load:.2f} N.m, to slip the clutch {Tm_run:.2f} N.m running and {Tm_start:.2f} N.m from rest")
    say(f"             from rest {MOTOR_USE:.2f} N.m usable: factor {MOTOR_USE / Tm_start:.1f} at the clutch limit; {SLEW:.0f} deg/s needs {rpm:.0f} rev/min, where "
        f"{T_slew:.2f} N.m is usable: factor {T_slew / Tm_run:.1f} on slipping the clutch, {T_slew / Tm_load:.0f} on the design load")
    say(f"             fastest slewing with twice the torque that slips the clutch: {rpm_max} rev/min = {rpm_max * 6.0 / ratio:.1f} deg/s; belt pull {belt_N:.0f} N "
        f"(working pull taken as 160 N); one turn of the worm moves the axis {360.0 / z:.2f} deg")
    res["motor"][nm] = dict(ratio=ratio, torque_design_Nm=Tm_load, torque_clutch_run_Nm=Tm_run, torque_clutch_start_Nm=Tm_start, usable_low_speed_Nm=MOTOR_USE,
                            usable_at_slew_Nm=T_slew, factor_clutch=MOTOR_USE / Tm_start, factor_clutch_at_slew=T_slew / Tm_run, factor_design=T_slew / Tm_load,
                            rpm_at_slew=rpm, max_slew_rpm=rpm_max, max_slew_deg_s=rpm_max * 6.0 / ratio, belt_pull_N=belt_N)
say("")

# ---------------------------------------------------------------------------------------------- 5 resolution
say("5  RESOLUTION")
res["resolution"] = {}
for nm, z in (("altitude", Z_ALT), ("azimuth", Z_AZ)):
    ratio = z * BELT
    step = 1296000.0 / (MICROSTEPS * ratio)
    sid_rpm = 15.0 * ratio / 1296000.0 * 60.0
    say(f"   {nm:9s} one microstep (1/256 of a full step) moves the axis {step:.3f} arcsec; at 15 arcsec/s the motor turns at {sid_rpm:.2f} rev/min, "
        f"{15.0 / step:.0f} microsteps a second")
    res["resolution"][nm] = dict(microstep_arcsec=step, motor_rpm_at_sidereal=sid_rpm)
say(f"   axis encoders: 20 bit, {1296000.0 / ENC_AXIS:.2f} arcsec per count; they read the axes themselves, so the pointing is kept when a clutch slips")
res["resolution"]["axis_encoder_arcsec"] = 1296000.0 / ENC_AXIS
say("")
say("ASSUMPTIONS")
say(f"   friction: worm on wheel {MU_RUN} running and {MU_START} at rest; clutch facing {MU_C}; bronze shoe on the anodised tube {MU_SHOE}; threads 0.15")
say(f"   motor: {R_PH} ohm and {L_PH * 1000:.1f} mH a phase; torque constant from the holding torque; current in step with the back-EMF, then {PULL_OUT:.0%} of that "
    f"torque counted on; iron losses left out; allowable bending stress of the bronze {SIGMA_BRONZE:.0f} MPa")
say("   tooth strength: Lewis formula with one tooth carrying the whole load (two to three share it in a worm gear)")
say("   belt: working pull of a 9 mm GT2 belt taken as 160 N; to be confirmed from the maker's table for the 24-tooth pulley")
ok = (CLUTCH_ALT > alt["total"] and CLUTCH_AZ > az["total"] and gamma < rho_run and all(v["factor"] > 1.5 for v in res["worm"]["axes"].values())
      and all(v["factor_clutch"] > 2.0 and v["factor_clutch_at_slew"] > 2.0 for v in res["motor"].values()) and T_stop * 1000 / (MODULE * Z_ALT / 2) < res["worm"]["axes"]["altitude"]["allowed_N"])
say("")
say("RESULT: " + ("the drives carry the design loads with the factors listed" if ok else "A LIMIT IS EXCEEDED"))
res["ok"] = bool(ok)
with open(os.path.join(OUT, f"drive_sizing_rev{REV}.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
json.dump(res, open(os.path.join(OUT, f"drive_sizing_rev{REV}.json"), "w"), indent=1)
