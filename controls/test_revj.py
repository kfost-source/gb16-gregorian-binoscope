"""
test_revj.py -- checks of the design revision J control laws: the fine-stage correction (gb16_finestage.py, P3-TUB-3) and
the closed-loop heaters (gb16_dew.py, P3-ELE-1).  Runs as a script (prints "N of N checks pass") or under pytest.

    python test_revj.py
"""
import math
import sys

import numpy as np

import gb16_dew as D
import gb16_finestage as F

results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"  {'PASS' if ok else 'FAIL'}  {name} {detail}")


def run():
    print("fine stage (P3-TUB-3)")
    hx, vy, rx, ry = F.sensitivities_from_c3()
    check("sensitivities equal the tube-redesign ray trace", math.isclose(hx, F.H_PER_UM_X) and math.isclose(vy, F.V_PER_UM_Y)
          and math.isclose(rx, F.RES_UM[0]) and math.isclose(ry, F.RES_UM[1]))
    check("dead band is half the 0.25 arcmin resolution", abs(F.DEADBAND_UM[0] * abs(F.H_PER_UM_X) - 0.125) < 1e-6 and abs(F.DEADBAND_UM[1] * F.V_PER_UM_Y - 0.125) < 1e-6)
    check("stroke covers the C2 need (127 um x, 110 um y)", F.STROKE_UM[0] >= 127 and F.STROKE_UM[1] >= 110)
    x, y = F.stage_for_error(3.0, -2.0)
    rh, rv = F.residual_arcmin(3.0, -2.0, x, y)
    check("stage_for_error cancels the error", abs(rh) < 1e-12 and abs(rv) < 1e-12, f"({x:.2f}, {y:.2f}) um")
    tab = np.fromfunction(lambda i, j: 3.0 * i - 2.0 * j + 0.5 * i * j, (len(F.ALT_NODES), len(F.T_NODES)))
    exact = all(abs(F.interpolate(tab, F.ALT_NODES[i], F.T_NODES[j]) - tab[i, j]) < 1e-12 for i in range(10) for j in range(9))
    check("interpolation is exact at the nodes", exact)
    mid = F.interpolate(tab, 15.0, 2.5)
    check("bilinear between nodes", abs(mid - (3.0 * 1.5 - 2.0 * 2.5 + 0.5 * 1.5 * 2.5)) < 1e-12, f"{mid:.4f}")
    check("clamped outside the grid", F.interpolate(tab, -20.0, 50.0) == F.interpolate(tab, 0.0, 30.0) and F.interpolate(tab, 120, -40) == F.interpolate(tab, 90, -10))
    check("table quantised to 0.1 um", np.allclose(F.quantise_table(np.array([[1.234]])), [[1.2]]))
    pts = [(a, t, *F.synthetic_instrument(a, t)) for a, t in F.calibration_plan()]
    tx, ty = F.calibrate(pts)
    rng = np.random.default_rng(7)
    fs = F.FineStage(tx, ty)
    worst = 0.0
    for _ in range(1000):
        a, t = rng.uniform(0, 90), rng.uniform(-10, 30)
        fs.pos = [0.0, 0.0]
        h, v = F.synthetic_instrument(a, t)
        rh, rv = F.residual_arcmin(h, v, *fs.update(a, t))
        worst = max(worst, abs(rh), abs(rv))
    check("calibrated table holds a smooth instrument within 0.25 arcmin", worst <= 0.25, f"(worst {worst:.3f} arcmin)")
    fs = F.FineStage(tx, ty)
    fs.update(40.0, 10.0)
    n = fs.moves
    fs.update(40.05, 10.01)
    check("no move inside the dead band", fs.moves == n)
    p = tuple(fs.pos)
    check("holds during a slew", fs.update(80.0, 25.0, slewing=True) == p)
    big = F.FineStage(np.full((10, 9), 400.0), np.full((10, 9), -400.0))
    big.update(30.0, 0.0)
    check("limited to the stroke and flagged", big.pos == [250.0, -150.0] and big.limited)
    print("heaters (P3-ELE-1)")
    check("dew point at 100 % RH equals the temperature", abs(D.dew_point(10.0, 100.0) - 10.0) < 1e-9)
    td = D.dew_point(20.0, 50.0)
    check("dew point 20 C / 50 % is 9.3 C within 0.2 K", abs(td - 9.3) < 0.2, f"({td:.2f} C) [hand: psychrometric table value about 9.3 C]")
    check("setpoint = max(ambient, dew point + 1 K)", D.setpoint(5.0, 2.0) == 5.0 and D.setpoint(5.0, 4.5) == 5.5)
    for p in (0.06, 0.21):
        s = D.summary(D.simulate_night(p_sky=p))
        check(f"night run, sky loss {p} W: M2 within +1 K of ambient", s["max_M2_above_ambient_K"] <= 1.0, str(s))
        check(f"night run, sky loss {p} W: M2 stays above the dew point", s["min_M2_above_dewpoint_K"] > 0.5)
    h = D.M2Heater()
    check("heater off when M2 is over setpoint + 1 K", h.duty(5.0, 0.0, 6.5) == 0.0)
    check("fail-safe duty when the sensor is lost", h.duty(5.0, 0.0, None) == D.FAILSAFE_DUTY)
    check("eyepiece straps: full near the dew point, off when dry", D.eyepiece_duty(5.0, 4.5) == 1.0 and D.eyepiece_duty(5.0, -5.0) == 0.0
          and abs(D.eyepiece_duty(5.0, 2.0) - 0.5) < 1e-12)
    print(f"RESULT: {sum(results)} of {len(results)} checks pass")
    return all(results)


def test_revj():
    assert run()


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
