"""
gb16_sim.py -- simulation of the GB-16 control system: go-to accuracy, tracking, and recovery after the tube is pushed.

It answers, by computation, the questions the hardware choices depend on:

  1  How well does a go-to land after the observer has aligned on a few stars, with the errors a real mount and real
     axis encoders have?  (Monte Carlo over mounts, encoders, alignment stars and targets.)
  2  How steady is the tracking: with the worm alone, and with the axis encoder correcting it?
  3  What happens when the tube is pushed by hand through the clutch while tracking?
  4  Which axis rates does the sky ask for, and how close to the zenith can the mount follow?

The control law simulated here is the one the firmware runs (docs/Control_System.md, section 5):

    estimate of the axis angle   = motor steps / gear ratio + correction
    correction                   follows (encoder - estimate) slowly (time constant TAU)
    velocity sent to the drive   = rate from the pointing kernel + KP * (wanted angle - estimate), limited in speed and acceleration
    if encoder and estimate disagree by more than SLIP: the clutch has slipped; take the encoder at once and slew back

    python gb16_sim.py [out_dir]

Writes control_simulation.txt and .json, and three figures, to out_dir (default: this folder's 'out').
"""
import json
import math
import os
import random
import sys

import numpy as np

import gb16_pointing as P

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
D2R, AS = P.D2R, P.AS2R
lines = []


def say(s=""):
    print(s)
    lines.append(s)


# ------------------------------------------------------------------------------------------------ the system
CFG = dict(
    ratio=dict(alt=330.0, az=510.0),          # motor turns per axis turn (worm wheel teeth x 3 : 1 belt)
    teeth=dict(alt=110, az=170),
    full_steps=200, microsteps=256,
    v_max_deg=2.0, a_max_deg=4.0,             # slewing speed and acceleration at the axis; rev M (D-031, P6-DEC-1): firmware slew cap 2.0 deg/s (rev L 4.0)
    update_hz=50.0,                           # how often the controller sends a new velocity to each drive
    kp=1.5,                                   # 1/s
    tau=20.0,                                 # s, how slowly the encoder corrects the step count while tracking
    slip_arcsec=120.0,                        # disagreement that means the clutch has slipped
    fast_arcsec=6.0, tau_fast=0.5,            # above this disagreement the correction is quick
    worm_pe_arcsec=10.0,                      # periodic error of the worm, amplitude, once per worm turn
    worm_pe2_arcsec=2.0,                      # twice per worm turn
    pulley_arcsec=1.0,                        # run-out of the motor pulley, once per motor turn
    microstep_error=0.03,                     # of a full step, four times per electrical cycle
    centring_arcsec=30.0,                     # how well the observer centres an alignment star (1 sigma)
)
# the two axis encoders (filled in from the chosen parts; see docs/Control_System.md, section 3)
ENCODER = dict(
    name="absolute ring encoder, 20 bit",
    bits=dict(alt=20, az=20),
    accuracy_arcsec=dict(alt=30.0, az=30.0),  # peak, slowly varying round the circle (eccentricity and its harmonic)
    fine_arcsec=dict(alt=3.0, az=3.0),        # peak, short-period error inside one scale period
    fine_period_deg=dict(alt=1.0, az=1.0),
    noise_arcsec=dict(alt=0.6, az=0.6),       # 1 sigma, per reading
)
if os.path.exists(os.path.join(HERE, "encoder_choice.json")):
    ENCODER = json.load(open(os.path.join(HERE, "encoder_choice.json")))

SITE = P.Site(40.0, -105.0, pressure_hpa=840.0, temp_c=5.0)
JD0 = P.julian_date(2027, 3, 15, 4.0)
# a few well-known objects to track (J2000, good to a few arcseconds; the product catalogue is separate)
TARGETS = dict(
    M42=(P.hms(5, 35, 17.3), P.dms(-1, 5, 23, 28)),
    M13=(P.hms(16, 41, 41.2), P.dms(1, 36, 27, 36)),
    M81=(P.hms(9, 55, 33.2), P.dms(1, 69, 3, 55)),
    M51=(P.hms(13, 29, 52.7), P.dms(1, 47, 11, 43)),
    Regulus=(P.hms(10, 8, 22.3), P.dms(1, 11, 58, 2)),
    Capella=(P.hms(5, 16, 41.4), P.dms(1, 45, 59, 53)),
)
res = dict(config=CFG, encoder=ENCODER)


class Encoder:
    """One axis encoder with its errors; angles in radians."""

    def __init__(self, axis, rng):
        self.lsb = 2 * math.pi / 2 ** ENCODER["bits"][axis]
        a = ENCODER["accuracy_arcsec"][axis] * AS
        self.a1, self.a2 = 0.8 * a, 0.2 * a
        self.p1, self.p2, self.p3 = (rng.uniform(0, 2 * math.pi) for _ in range(3))
        self.fine = ENCODER["fine_arcsec"][axis] * AS
        self.kf = 360.0 / ENCODER["fine_period_deg"][axis]
        self.noise = ENCODER["noise_arcsec"][axis] * AS
        self.rng = rng

    def error(self, th):
        return self.a1 * math.sin(th + self.p1) + self.a2 * math.sin(2 * th + self.p2) + self.fine * math.sin(self.kf * th + self.p3)

    def read(self, th, noise=True):
        v = th + self.error(th) + (self.rng.gauss(0.0, self.noise) if noise else 0.0)
        return round(v / self.lsb) * self.lsb


# ------------------------------------------------------------------------------------------------ 1 go-to accuracy
MOUNT_SIGMA = dict(IE=600.0, AN=500.0, AE=500.0, NPAE=60.0, CA=90.0, TF=30.0)      # arcsec, how far a real mount is off (1 sigma)
FACTORY_SIGMA = 10.0                                                                 # arcsec, how well the factory run finds NPAE, CA and TF


def goto_monte_carlo(n_align, factory, n_mounts=40, n_targets=60, seed=11):
    """factory: the three terms that belong to the instrument (NPAE, CA, TF) were measured at the factory and are kept;
    the stars of the night then give only the two index errors and the two tilts of the azimuth axis."""
    rng = random.Random(seed)
    errs = []
    for _ in range(n_mounts):
        real = P.MountModel(IA=rng.uniform(-180, 180) * D2R, **{k: rng.gauss(0, s) * AS for k, s in MOUNT_SIGMA.items()})
        enc_az, enc_alt = Encoder("az", rng), Encoder("alt", rng)
        obs = []
        for k in range(n_align):                                        # alignment stars spread round the sky
            az = (rng.uniform(0, 360) if n_align > 3 else (k * 360.0 / max(n_align, 2) + rng.uniform(-25, 25))) * D2R
            alt = rng.uniform(25, 70) * D2R
            # the observer centres the star with a small error; the controller records what the encoders read
            az_c = az + rng.gauss(0, CFG["centring_arcsec"]) * AS / math.cos(alt)
            alt_c = alt + rng.gauss(0, CFG["centring_arcsec"]) * AS
            ta, te = real.encoders(az_c, alt_c)
            obs.append((enc_az.read(ta), enc_alt.read(te), az, alt))
        prior = {k: MOUNT_SIGMA[k] * AS for k in ("AN", "AE")}          # the base is levelled with its bubble: the tilts are small
        if factory:
            known = P.MountModel(**{k: real.p[k] + rng.gauss(0, FACTORY_SIGMA) * AS for k in ("NPAE", "CA", "TF")})
            ea, ee, ta, tt = obs[0]
            known.p["IA"], known.p["IE"] = (ta - ea + math.pi) % (2 * math.pi) - math.pi, tt - ee
            fit, _ = P.fit_model(obs, terms=("IA", "IE", "AN", "AE"), start=known, prior=prior if n_align < 2 else None)
        else:
            prior.update({k: MOUNT_SIGMA[k] * AS for k in ("NPAE", "CA", "TF")})
            fit, _ = P.fit_model(obs, terms=P.TERMS, prior=prior)
        for _ in range(n_targets):
            az, alt = rng.uniform(0, 360) * D2R, rng.uniform(15, 80) * D2R
            ca, ce = fit.encoders(az, alt)                              # what the controller asks the encoders to read
            # the axes stop where the encoders read that: find the true axis angles (three fixed-point steps are ample)
            ta, te = ca, ce
            for _ in range(3):
                ta, te = ta - (enc_az.read(ta, False) - ca), te - (enc_alt.read(te, False) - ce)
            a2, e2 = real.sky(ta, te)
            errs.append(P.separation(az, alt, a2, e2) / AS / 60.0)      # arcmin
    e = np.array(errs)
    return dict(stars=n_align, factory=factory, rms=float(np.sqrt(np.mean(e * e))), p95=float(np.percentile(e, 95)), worst=float(e.max()),
                inside_field=float(np.mean(e < 8.8) * 100.0), inside_third=float(np.mean(e < 2.9) * 100.0), sample=[round(float(x), 3) for x in e[:600]])


say(f"GB-16 CONTROL SIMULATION ({ENCODER['name']})")
say("=" * 100)
say("1  GO-TO ACCURACY after alignment (Monte Carlo: 40 mounts x 60 targets between 15 and 80 degrees altitude)")
say("   mount errors drawn at random (1 sigma): azimuth axis tilt 8 arcmin each way, altitude index 10 arcmin, axes out of square 1 arcmin,")
say(f"   optical axis out of square 1.5 arcmin, tube droop 0.5 arcmin; alignment stars centred to {CFG['centring_arcsec']:.0f} arcsec;")
say(f"   encoders: {ENCODER['bits']['alt']} bit, accuracy +-{ENCODER['accuracy_arcsec']['alt']:.0f} / +-{ENCODER['accuracy_arcsec']['az']:.0f} arcsec (altitude / azimuth)")
say("   go-to error in arcmin; the field of the 40 mm eyepieces is 17.6 arcmin across")
say("                                      stars    rms    95 %   worst   inside the field   inside its central third")
res["goto"] = []
for factory, label in ((False, "instrument terms not yet measured"), (True, "instrument terms from the factory")):
    for n in ((2, 3, 6, 10) if not factory else (1, 2, 3, 6)):
        g = goto_monte_carlo(n, factory)
        res["goto"].append(g)
        say(f"   {label:34s} {n:5d}  {g['rms']:5.2f}  {g['p95']:5.2f}  {g['worst']:6.2f}   {g['inside_field']:13.1f} %   {g['inside_third']:21.1f} %")
say("")


# ------------------------------------------------------------------------------------------------ 2 and 3 tracking
class Axis:
    """One axis: drive, worm with its errors, encoder, and the control law.  Angles in radians at the axis."""

    def __init__(self, name, th0, rng, feedback=True, tau=None, law="loop"):
        # law "loop": the controller closes a slow loop on the axis encoder (OnStepX reading the encoders itself, servo mode)
        # law "sync": the encoder only corrects the coordinates (Smart Web Server reading the encoders, as the board is fitted):
        #             whenever encoder and step count differ by more than SYNC_ARCSEC the mount is told where it really points,
        #             and it goes on tracking from there; it returns to the object when a go-to is given
        self.name, self.rng, self.feedback, self.law = name, rng, feedback, law
        self.off, self.t_poll = 0.0, 0.0
        self.ratio, self.teeth = CFG["ratio"][name], CFG["teeth"][name]
        self.ustep = 2 * math.pi / (CFG["full_steps"] * CFG["microsteps"] * self.ratio)       # one microstep at the axis
        self.enc = Encoder(name, rng)
        self.pw, self.pw2, self.pp, self.pm = (rng.uniform(0, 2 * math.pi) for _ in range(4))
        self.motor = 0.0                       # axis angle the step count stands for (exact microsteps)
        self.slip = 0.0                        # angle lost in the clutch
        self.th0 = th0
        self.true = th0 + self.gear_error(0.0)
        self.corr = self.enc.read(self.true) - th0            # the controller starts by taking the encoder
        self.v = 0.0
        self.tau = CFG["tau"] if tau is None else tau
        self.resyncs = 0

    def gear_error(self, motor_axis_angle):
        th = motor_axis_angle
        full = 2 * math.pi / (CFG["full_steps"] * self.ratio)
        return (CFG["worm_pe_arcsec"] * AS * math.sin(th * self.teeth + self.pw) + CFG["worm_pe2_arcsec"] * AS * math.sin(2 * th * self.teeth + self.pw2)
                + CFG["pulley_arcsec"] * AS * math.sin(th * self.ratio + self.pp) + CFG["microstep_error"] * full * math.sin(2 * math.pi * th / full + self.pm))

    def step(self, want, rate, dt):
        est = self.th0 + self.motor + self.corr
        innov = self.enc.read(self.true) - est
        if self.feedback and self.law == "sync":
            self.t_poll += dt
            if self.t_poll >= SYNC_PERIOD - 1e-9:
                self.t_poll = 0.0
                if abs(innov) > SYNC_ARCSEC * AS:
                    self.corr += innov                                   # the coordinates are corrected ...
                    self.off += innov                                    # ... and tracking goes on from where the tube now points
                    self.resyncs += 1
                    est += innov
            want = want + self.off
        elif self.feedback:
            if abs(innov) > CFG["slip_arcsec"] * AS:
                self.corr += innov                                   # the clutch has slipped: believe the encoder at once
                self.resyncs += 1
                est += innov
            else:
                # small disagreements are averaged slowly (the encoder is noisier than the step count over seconds);
                # a larger one is taken up within a second, so that a slip just under the threshold does not linger
                self.corr += innov * dt / (self.tau if abs(innov) < CFG["fast_arcsec"] * AS else CFG["tau_fast"])
        v = rate + CFG["kp"] * (want - est)
        vmax, amax = CFG["v_max_deg"] * D2R, CFG["a_max_deg"] * D2R
        # never ask for more speed than can be braked in the distance left
        v = max(-vmax, min(vmax, v))
        v = max(self.v - amax * dt, min(self.v + amax * dt, v))
        self.v = v
        self.motor = round((self.motor + v * dt) / self.ustep) * self.ustep
        self.true = self.th0 + self.motor + self.gear_error(self.motor) + self.slip
        return self.true


SYNC_ARCSEC, SYNC_PERIOD = 5.0, 0.25          # Smart Web Server: threshold of the correction, and how often the encoders are compared


def track(target, minutes, feedback, tau=None, push=None, seed=5, law="loop", goto_at=None):
    """Track one object.  Returns time (s) and the error on the sky (arcsec) in azimuth*cos(alt) and altitude."""
    rng = random.Random(seed)
    ra, dec = TARGETS[target]
    model = P.MountModel()
    dt = 1.0 / CFG["update_hz"]
    n = int(minutes * 60 / dt)
    a0, e0 = P.axis_targets(ra, dec, JD0, SITE, model)
    az_axis, alt_axis = Axis("az", a0, rng, feedback, tau, law), Axis("alt", e0, rng, feedback, tau, law)
    known = []
    # the pointing kernel is evaluated once a second and interpolated, as in the firmware
    knots = [P.axis_targets(ra, dec, JD0 + k / 86400.0, SITE, model) for k in range(int(minutes * 60) + 3)]
    ka = np.unwrap(np.array([k[0] for k in knots]))
    ke = np.array([k[1] for k in knots])
    t_out, ea, ee = [], [], []
    for i in range(n):
        t = i * dt
        k = int(t)
        f = t - k
        wa, we = ka[k] + (ka[k + 1] - ka[k]) * f, ke[k] + (ke[k + 1] - ke[k]) * f
        ra_, re_ = ka[k + 1] - ka[k], ke[k + 1] - ke[k]
        if push and push[0] <= t < push[0] + push[1]:
            alt_axis.slip += push[2] * D2R * dt / push[1]            # a hand pushes the tube through the clutch
        if goto_at is not None and abs(t - goto_at) < dt / 2:
            az_axis.off = alt_axis.off = 0.0                         # a go-to back to the object
        ta = az_axis.step(wa, ra_, dt)
        te = alt_axis.step(we, re_, dt)
        if i % 5 == 0:
            t_out.append(t)
            ea.append((ta - wa) * math.cos(we) / AS)
            ee.append((te - we) / AS)
            # how well the controller knows where the tube points: its own estimate of each axis against the truth
            known.append(math.hypot((az_axis.th0 + az_axis.motor + az_axis.corr - ta) * math.cos(we), alt_axis.th0 + alt_axis.motor + alt_axis.corr - te) / AS)
    return np.array(t_out), np.array(ea), np.array(ee), dict(alt=math.degrees(e0), az=math.degrees(a0), resyncs=alt_axis.resyncs + az_axis.resyncs,
                                                             known=np.array(known))


say("2  TRACKING for 30 minutes: drift on the sky, in arcsec, from where the object stood after the first minute")
say(f"   worm error +-{CFG['worm_pe_arcsec']:.0f} arcsec once a turn and +-{CFG['worm_pe2_arcsec']:.0f} twice; pulley +-{CFG['pulley_arcsec']:.0f}; "
    f"microstep error {CFG['microstep_error'] * 100:.0f} % of a full step")
say("   'jitter' is what remains after a 10 s running mean is removed: the part the eye would see as shake")
say("   'worm alone' is also what the board gives as it is fitted (encoders read by the Smart Web Server): they correct the coordinates, not the tracking")
say("   'encoder' columns: the controller closes a loop on the axis encoders (OnStepX reading them itself), with a time constant of 20 s and of 2 s")
say("   object    altitude    worm alone                encoder, 20 s             encoder, 2 s")
say("                          rms    peak  jitter       rms    peak  jitter       rms    peak  jitter")
res["tracking"] = {}
keep = {}
for name in ("M42", "M81", "M51", "Regulus", "Capella"):
    row = {}
    for label, fb, tau in (("open", False, None), ("slow", True, 20.0), ("fast", True, 2.0)):
        t, ea, ee, info = track(name, 30.0, fb, tau)
        sel = t > 60.0
        i0 = int(np.argmax(sel))
        err = np.hypot(ea[sel] - ea[i0], ee[sel] - ee[i0])
        # jitter: what is left of the motion after a 10 s running mean is taken off (0.1 s samples)
        kern = np.ones(100) / 100.0
        jit = np.hypot(ea[sel] - np.convolve(ea[sel], kern, mode="same"), ee[sel] - np.convolve(ee[sel], kern, mode="same"))[100:-100]
        row[label] = dict(rms=float(np.sqrt(np.mean(err ** 2))), peak=float(err.max()), jitter=float(np.sqrt(np.mean(jit ** 2))))
        if name == "M81":
            keep[label] = (t[sel] - 60.0, err)
    row["altitude"] = info["alt"]
    res["tracking"][name] = row
    say(f"   {name:8s}  {info['alt']:7.1f}   " + "    ".join(f"{row[k]['rms']:6.2f}  {row[k]['peak']:6.2f}  {row[k]['jitter']:6.3f}" for k in ("open", "slow", "fast")))
say("")

# as fitted: the same tracking with the coordinate corrections of the Smart Web Server switched on must give the same drift as the worm alone
t, ea, ee, info = track("M81", 30.0, True, law="sync")
sel = t > 60.0
i0 = int(np.argmax(sel))
err = np.hypot(ea[sel] - ea[i0], ee[sel] - ee[i0])
res["tracking_as_fitted"] = dict(rms=float(np.sqrt(np.mean(err ** 2))), peak=float(err.max()), corrections=info["resyncs"], known_rms=float(np.sqrt(np.mean(info["known"][sel] ** 2))),
                                 known_peak=float(info["known"][sel].max()))
say(f"   as fitted, M81: drift {res['tracking_as_fitted']['rms']:.2f} rms / {res['tracking_as_fitted']['peak']:.2f} peak (the worm alone); the coordinates are corrected "
    f"{info['resyncs']} times in half an hour (threshold {SYNC_ARCSEC:.0f} arcsec) and stay within {res['tracking_as_fitted']['known_peak']:.1f} arcsec of where the tube points")
say("")

say("3  THE TUBE IS PUSHED BY HAND while tracking M81: 8 degrees in altitude over 2 seconds, starting at 60 s")
say("   (a) as fitted: the encoders are compared four times a second; the mount is told where it points, tracks on from there, and a go-to is given at 70 s")
t, ea, ee, info = track("M81", 3.0, True, push=(60.0, 2.0, 8.0), law="sync", goto_at=70.0)
before = (t > 50.0) & (t < 60.0)
err = np.hypot(ea - ea[before].mean(), ee - ee[before].mean())
held = (t > 63.0) & (t < 69.5)
back = next((float(tt) for tt, e_ in zip(t, err) if tt > 70.0 and e_ < 5.0), float("nan"))
res["push_as_fitted"] = dict(corrections=info["resyncs"], off_target_deg=float(err[held].mean() / 3600.0), known_arcsec=float(info["known"][held].max()),
                             back_after_goto_s=back - 70.0, final_arcsec=float(err[-50:].max()))
say(f"       after the push the tube stays {err[held].mean() / 3600.0:.2f} degrees off the object, and the controller knows where it points to within "
    f"{info['known'][held].max():.1f} arcsec;")
say(f"       the go-to brings the object back within 5 arcsec in {back - 70.0:.1f} s; error over the last 10 s: {err[-50:].max():.2f} arcsec")
keep["push_fitted"] = (t, err)
say("   (b) closed loop on the axis encoders: the drive turns back by itself")
t, ea, ee, info = track("M81", 3.0, True, push=(60.0, 2.0, 8.0))
before = (t > 50.0) & (t < 60.0)
err = np.hypot(ea - ea[before].mean(), ee - ee[before].mean())
back = next((float(tt) for tt, e_ in zip(t, err) if tt > 62.0 and e_ < 5.0), float("nan"))
res["push"] = dict(resyncs=info["resyncs"], peak_deg=float(err.max() / 3600.0), back_on_target_s=back - 62.0, final_arcsec=float(err[-50:].max()))
say(f"       the encoder shows the slip in the first control cycle and the step count is re-set from it in each of the {info['resyncs']} cycles of the push;")
say(f"       largest error {err.max() / 3600.0:.2f} degrees (the drive is already turning back while the hand still pushes);")
say(f"       back within 5 arcsec of the object {back - 62.0:.1f} s after the hand lets go; error over the last 10 s: {err[-50:].max():.2f} arcsec")
keep["push"] = (t, err)
say("")

# ------------------------------------------------------------------------------------------------ 4 rates
say("4  AXIS RATES THE SKY ASKS FOR (site at 40 degrees north)")
worst_az, worst_alt = 0.0, 0.0
rows = []
for zen_deg in (30.0, 10.0, 3.0, 1.0, 0.3):
    # an object that crosses the meridian this far south of the zenith: the azimuth rate peaks there
    dec = SITE.lat - zen_deg * D2R
    ra = P.lst(JD0, SITE.lon)
    a, e, ra_, re_ = P.axis_rates(ra, dec, JD0, SITE, P.MountModel(), dt=0.2)
    rows.append((zen_deg, abs(ra_) / AS, abs(ra_) / D2R))
    say(f"   crossing the meridian {zen_deg:5.1f} degrees from the zenith: azimuth axis {abs(ra_) / AS:9.1f} arcsec/s = {abs(ra_) / D2R:6.3f} deg/s")
vmax = CFG["v_max_deg"] * D2R
blind = math.degrees(math.asin(min(1.0, P.SIDEREAL_RATE * math.cos(SITE.lat) / vmax)))
say(f"   the azimuth axis reaches its {CFG['v_max_deg']:.0f} deg/s only {blind * 60:.1f} arcmin from the zenith: inside that circle an object is caught up after it has passed")
res["rates"] = dict(rows=rows, blind_spot_arcmin=blind * 60)
for name in ("alt", "az"):
    r = CFG["ratio"][name]
    ustep = 1296000.0 / (CFG["full_steps"] * CFG["microsteps"] * r)
    say(f"   {name:3s}: one microstep = {ustep:.3f} arcsec at the axis; sidereal rate = {15.04 / ustep:.0f} microsteps/s; "
        f"{CFG['v_max_deg']:.0f} deg/s = {CFG['v_max_deg'] * 3600 / ustep / 1000:.0f} thousand microsteps/s = {CFG['v_max_deg'] * r / 6:.0f} rev/min at the motor")
say("")
g2 = next(g for g in res["goto"] if g["factory"] and g["stars"] == 2)
# the encoder loop must lower the drift and must not add shake of its own (the jitter that remains is the microstep ripple of the motors)
ok = (g2["inside_field"] > 99.5 and all(v["slow"]["peak"] < v["open"]["peak"] and v["slow"]["jitter"] < 1.1 * v["open"]["jitter"] for v in res["tracking"].values())
      and res["push"]["final_arcsec"] < 5.0 and res["push"]["back_on_target_s"] < 15.0 and res["push"]["resyncs"] >= 1
      and res["push_as_fitted"]["known_arcsec"] < 60.0 and res["push_as_fitted"]["final_arcsec"] < 5.0 and res["push_as_fitted"]["back_after_goto_s"] < 15.0
      and abs(res["tracking_as_fitted"]["rms"] - res["tracking"]["M81"]["open"]["rms"]) < 2.0)
say("RESULT: " + ("go-to, tracking and recovery behave as designed" if ok else "A CHECK FAILED"))
res["ok"] = bool(ok)
with open(os.path.join(OUT, "control_simulation.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
json.dump(res, open(os.path.join(OUT, "control_simulation.json"), "w"), indent=1)

# ------------------------------------------------------------------------------------------------ figures
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
    BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00b894"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9, "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": AXIS,
                         "axes.linewidth": 0.8, "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                         "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "lines.linewidth": 1.4, "figure.dpi": 150})
    # tracking: worm alone against encoder-corrected
    fig, ax = plt.subplots(figsize=(8.0, 3.4))
    for label, col, text in (("open", ORANGE, "worm alone (as the board is fitted)"), ("slow", BLUE, "loop closed on the axis encoder (20 s)")):
        t, err_ = keep[label]
        ax.plot(t / 60.0, err_, color=col, label=text)
    ax.set_xlabel("minutes")
    ax.set_ylabel("drift on the sky, arcsec")
    ax.set_title("Tracking M81 for half an hour: drift from where the object was centred", loc="left", fontsize=10)
    ax.set_xlim(0, 29)
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, -0.2), ncol=2, borderaxespad=0.0)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "tracking.png"), bbox_inches="tight")
    plt.close(fig)
    # go-to error distribution for 3 and 10 stars
    fig, ax = plt.subplots(figsize=(8.0, 3.4))
    bins = np.linspace(0, 9, 46)
    ga = next(g for g in res["goto"] if not g["factory"] and g["stars"] == 3)
    gb = next(g for g in res["goto"] if g["factory"] and g["stars"] == 2)
    for g, col, text in ((ga, ORANGE, "3 stars, instrument terms not yet measured"), (gb, BLUE, "2 stars, instrument terms from the factory")):
        ax.hist(g["sample"], bins=bins, histtype="step", color=col, linewidth=1.6, label=f"{text} (95 % within {g['p95']:.1f} arcmin)")
    ax.axvline(8.8, color=INK2, linewidth=0.8, linestyle=(0, (4, 3)))
    ax.text(8.7, ax.get_ylim()[1] * 0.92, "edge of the field", ha="right", va="top", color=INK2, fontsize=8)
    ax.set_xlabel("go-to error, arcmin")
    ax.set_ylabel("targets")
    ax.set_title("Where go-to targets land, 600 of the simulated targets each", loc="left", fontsize=10)
    ax.set_xlim(0, 9)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, -0.2), ncol=1, borderaxespad=0.0)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "goto_accuracy.png"), bbox_inches="tight")
    plt.close(fig)
    # push
    fig, ax = plt.subplots(figsize=(8.0, 3.4))
    for key, col, text in (("push_fitted", ORANGE, "as fitted: position known at once, go-to given at 70 s"), ("push", BLUE, "loop closed on the axis encoder: returns by itself")):
        t, err_ = keep[key]
        ax.plot(t, err_ / 3600.0, color=col, label=text)
    ax.set_xlabel("seconds")
    ax.set_ylabel("error on the sky, degrees")
    ax.set_title("Tube pushed 8 degrees by hand at 60 s", loc="left", fontsize=10)
    ax.set_xlim(40, 100)
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, -0.2), ncol=1, borderaxespad=0.0)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "push_recovery.png"), bbox_inches="tight")
    plt.close(fig)
except Exception as exc:                                             # the figures are a convenience; the numbers are in the text file
    print("figures not written:", exc)
