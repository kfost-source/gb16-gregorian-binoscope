"""
gb16_dew.py -- design revision J, P3-ELE-1 / P3-DET-2: closed-loop heater control law of the GB-16 OnStepX fork
(GB16_DEW_* in firmware/config/OnStepX.Config.gb16.h), with a lumped thermal model of one secondary mirror to check it.

Law (per M2 heater, 2 W at 12 V):
    setpoint = max(T_ambient, T_dewpoint + MARGIN_K)            T_ambient, RH from the BME280 outside the box
    duty     = clip(KP * e + I, 0, 1), e = setpoint - T_M2      T_M2 from the DS18B20 on the back of that M2
    I       += KI * e * dt, held inside 0..1 (anti-windup)
    T_M2 > setpoint + OVER_K -> duty 0; sensor missing -> FAILSAFE_DUTY
Eyepiece straps (1.5 W, no sensor): duty 1 at T_amb - T_dew <= 1 K, 0 at >= 5 K, linear between.

Dew point: Magnus form with a = 17.625, b = 243.04 C (Alduchov and Eskridge coefficients) [ASSUME: standard meteorological
formula, quoted from memory, not fetched in this session; its accuracy, about 0.1-0.4 K, is below the BME280's own].

M2 thermal model [EST]: C dT/dt = P_heater * duty - G (T - T_amb) - P_sky
    G = 5 W / 35.6 K = 0.140 W/K from the detail workstream's model (5 W heater -> +34.9...+37.4 K, dvp/stage3/electronics
        README R6.13); P_sky = 0.06-0.21 W, the radiative loss that P3-DET-1 sizes the heater for; C = 300 J/K [ASSUME].

    python gb16_dew.py          prints a night simulation (ambient falling, dew point rising to meet it)
"""
import math

import numpy as np

MARGIN_K, OVER_K = 1.0, 1.0
KP, KI = 0.5, 0.002
FAILSAFE_DUTY = 0.25
PERIOD_S = 10.0
EYE_FULL_K, EYE_OFF_K = 1.0, 5.0
P_M2_W, P_EYE_W = 2.0, 1.5
G_W_PER_K = 5.0 / 35.6
C_J_PER_K = 300.0


def dew_point(t_c, rh_pct):
    a, b = 17.625, 243.04
    g = math.log(max(rh_pct, 0.1) / 100.0) + a * t_c / (b + t_c)
    return b * g / (a - g)


def setpoint(t_amb, t_dew):
    return max(t_amb, t_dew + MARGIN_K)


class M2Heater:
    def __init__(self):
        self.i = 0.0

    def duty(self, t_amb, t_dew, t_m2, dt=PERIOD_S):
        if t_m2 is None or not (-60.0 < t_m2 < 80.0):
            self.i = 0.0
            return FAILSAFE_DUTY
        sp = setpoint(t_amb, t_dew)
        if t_m2 > sp + OVER_K:
            self.i = 0.0
            return 0.0
        e = sp - t_m2
        self.i = min(max(self.i + KI * e * dt, 0.0), 1.0)
        return min(max(KP * e + self.i, 0.0), 1.0)


def eyepiece_duty(t_amb, t_dew):
    m = t_amb - t_dew
    return float(min(max((EYE_OFF_K - m) / (EYE_OFF_K - EYE_FULL_K), 0.0), 1.0))


def simulate_night(hours=6.0, p_sky=0.21, t0=10.0, dT_per_h=-1.0, rh0=70.0, rh_per_h=5.0, dt=PERIOD_S):
    """Ambient falls, relative humidity rises (dew point approaches ambient).  Returns per-step records."""
    h = M2Heater()
    t_m2 = t0 - p_sky / G_W_PER_K
    out = []
    for k in range(int(hours * 3600 / dt)):
        tt = k * dt / 3600.0
        t_amb = t0 + dT_per_h * tt
        rh = min(rh0 + rh_per_h * tt, 99.0)
        t_dew = dew_point(t_amb, rh)
        d = h.duty(t_amb, t_dew, t_m2, dt)
        t_m2 += dt / C_J_PER_K * (P_M2_W * d - G_W_PER_K * (t_m2 - t_amb) - p_sky)
        out.append(dict(t_h=tt, t_amb=t_amb, t_dew=t_dew, sp=setpoint(t_amb, t_dew), t_m2=t_m2, duty=d))
    return out


def summary(run, settle_h=0.5):
    r = [x for x in run if x["t_h"] >= settle_h]
    over_amb = max(x["t_m2"] - x["t_amb"] for x in r)
    below_dew_margin = min(x["t_m2"] - x["t_dew"] for x in r)
    mean_w = float(np.mean([x["duty"] for x in r]) * P_M2_W)
    return dict(max_M2_above_ambient_K=round(over_amb, 3), min_M2_above_dewpoint_K=round(below_dew_margin, 3), mean_heater_W=round(mean_w, 3))


if __name__ == "__main__":
    for p in (0.06, 0.21):
        print(f"P_sky {p} W:", summary(simulate_night(p_sky=p)))
    print("open loop at 100 % (rev H law, 2 W):", round(P_M2_W / G_W_PER_K, 1), "K above ambient [CALC]")
