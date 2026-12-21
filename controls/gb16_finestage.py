"""
gb16_finestage.py -- design revision J, P3-TUB-3 (decision D-012): the altitude- and temperature-scheduled correction of the
2-axis fine stage under the right eyepiece carriage.  Reference implementation of the GB-16 OnStepX fork's GB16_FS_* logic
(firmware/config/OnStepX.Config.gb16.h) and of the factory calibration that fills its table.

Optics (dvp/stage3/tube_redesign/c3/c3_actuator.json, ray trace [CALC], read 2026-12-15):
    stage x moves the right image in H by -0.34377 arcmin per um; stage y moves it in V by +0.13156 arcmin per um.
    For 0.25 arcmin: x 0.727 um, y 1.900 um.  Stroke needed after P3-TUB-2: x 127 um, y 110 um.
Stage (tube_redesign README C3): stroke >= +-0.25 mm (x), +-0.15 mm (y).

Table: x, y (um) on a grid altitude 0..90 deg (10 deg steps) x structure temperature -10..+30 C (5 C steps); bilinear
interpolation, clamped at the edges; a linear term in the right-minus-left shell temperature (0 by default); a user trim.
Commands are rounded to the dead band (half the resolution) and limited to the stroke.

Calibration: measured vergence errors H, V (arcmin) at (altitude, temperature) points with the stage at zero; the stage
correction that cancels them is x = H / 0.34377, y = -V / 0.13156 (sign: the stage must move the image back); the table
is the least-squares bilinear surface through those points (a small smoothing term keeps nodes without data defined).

    python gb16_finestage.py      prints a demonstration on a synthetic instrument (no measured data exist yet: [TEST] OI-TR-4)
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_C3 = os.path.join(HERE, "..", "dvp", "stage3", "tube_redesign", "c3", "c3_actuator.json")

ALT_NODES = np.arange(0.0, 90.0 + 1e-9, 10.0)                 # 10 nodes
T_NODES = np.arange(-10.0, 30.0 + 1e-9, 5.0)                  # 9 nodes
H_PER_UM_X = -0.34377467707769266                             # arcmin of H per um of x  [CALC c3_actuator.json]
V_PER_UM_Y = 0.1315568733802379                               # arcmin of V per um of y  [CALC c3_actuator.json]
STROKE_UM = (250.0, 150.0)                                    # +- soft limits, x and y
RES_UM = (0.727220521665999, 1.9003188018723034)              # um for 0.25 arcmin [CALC c3_actuator.json]
DEADBAND_UM = (RES_UM[0] / 2, RES_UM[1] / 2)
TABLE_LSB_UM = 0.1                                            # stored as int16 in units of 0.1 um: +-3276 um range
FS_IHOLD_MA = 0                                               # rev K (Stage 4 P4-INT-62): self-locking lead screws: drive off between moves (no heat in the fold, R7.6)


def sensitivities_from_c3(path=_C3):
    """Re-read the sensitivities from the tube-redesign ray trace, so a change there shows up in the tests."""
    d = json.load(open(path))
    return d["carriage_x_per_um"]["H"], d["carriage_y_per_um"]["V"], d["resolution_x_um_for_0.25_arcmin"], d["resolution_y_um_for_0.25_arcmin"]


def _weights(alt, temp):
    """Bilinear weights of the four nodes around (alt, temp), clamped to the grid."""
    a = float(np.clip(alt, ALT_NODES[0], ALT_NODES[-1]))
    t = float(np.clip(temp, T_NODES[0], T_NODES[-1]))
    i = min(int((a - ALT_NODES[0]) // 10.0), len(ALT_NODES) - 2)
    j = min(int((t - T_NODES[0]) // 5.0), len(T_NODES) - 2)
    u = (a - ALT_NODES[i]) / 10.0
    v = (t - T_NODES[j]) / 5.0
    return [((i, j), (1 - u) * (1 - v)), ((i + 1, j), u * (1 - v)), ((i, j + 1), (1 - u) * v), ((i + 1, j + 1), u * v)]


def interpolate(table, alt, temp):
    """table: array (len(ALT_NODES), len(T_NODES)) -> value at (alt, temp)."""
    return sum(w * table[k] for k, w in _weights(alt, temp))


def quantise_table(table):
    """As stored in the factory record: int16 in units of TABLE_LSB_UM."""
    q = np.round(np.asarray(table) / TABLE_LSB_UM)
    if np.any(np.abs(q) > 32767):
        raise ValueError("table value out of int16 range")
    return q.astype(np.int16) * TABLE_LSB_UM


class FineStage:
    """The fork's correction logic for one instrument."""

    def __init__(self, table_x, table_y, grad=(0.0, 0.0), trim=(0.0, 0.0)):
        self.tx, self.ty = quantise_table(table_x), quantise_table(table_y)
        self.grad, self.trim = grad, trim
        self.pos = [0.0, 0.0]                                 # where the stage is (um), counted from home-centred zero
        self.moves = 0
        self.limited = False

    def target(self, alt, t_struct, t_right_minus_left=0.0):
        x = interpolate(self.tx, alt, t_struct) + self.grad[0] * t_right_minus_left + self.trim[0]
        y = interpolate(self.ty, alt, t_struct) + self.grad[1] * t_right_minus_left + self.trim[1]
        return x, y

    def update(self, alt, t_struct, t_right_minus_left=0.0, slewing=False):
        """One GB16_FS_UPDATE_S step: move an axis only when it is off target by more than its dead band; hold while slewing."""
        if slewing:
            return tuple(self.pos)
        self.limited = False
        for k, want in enumerate(self.target(alt, t_struct, t_right_minus_left)):
            lim = STROKE_UM[k]
            if abs(want) > lim:
                want = float(np.clip(want, -lim, lim))
                self.limited = True                           # reported to the user: correction out of range
            if abs(want - self.pos[k]) > DEADBAND_UM[k]:
                self.pos[k] = want
                self.moves += 1
        return tuple(self.pos)


def stage_for_error(h_arcmin, v_arcmin):
    """Stage position that cancels a measured vergence error (H, V) of the right image."""
    return -h_arcmin / H_PER_UM_X, -v_arcmin / V_PER_UM_Y


def residual_arcmin(h_arcmin, v_arcmin, x_um, y_um):
    """Error left with the stage at (x, y)."""
    return h_arcmin + H_PER_UM_X * x_um, v_arcmin + V_PER_UM_Y * y_um


def calibrate(points, smooth=1e-3):
    """points: iterable of (alt_deg, temp_C, H_arcmin, V_arcmin) measured with the stage at zero.
    Returns (table_x, table_y): least-squares bilinear surfaces with a small Laplacian smoothing term."""
    na, nt = len(ALT_NODES), len(T_NODES)
    n = na * nt
    rows, bx, by = [], [], []
    for alt, temp, h, v in points:
        r = np.zeros(n)
        for (i, j), w in _weights(alt, temp):
            r[i * nt + j] += w
        x, y = stage_for_error(h, v)
        rows.append(r)
        bx.append(x)
        by.append(y)
    for i in range(na):                                       # smoothing: second differences along both grid directions
        for j in range(nt):
            for di, dj in ((1, 0), (0, 1)):
                if 0 < i < na - 1 and di or 0 < j < nt - 1 and dj:
                    r = np.zeros(n)
                    r[(i - di) * nt + (j - dj)] += smooth
                    r[i * nt + j] -= 2 * smooth
                    r[(i + di) * nt + (j + dj)] += smooth
                    rows.append(r)
                    bx.append(0.0)
                    by.append(0.0)
    A = np.array(rows)
    sx = np.linalg.lstsq(A, np.array(bx), rcond=None)[0].reshape(na, nt)
    sy = np.linalg.lstsq(A, np.array(by), rcond=None)[0].reshape(na, nt)
    return sx, sy


def calibration_plan(alts=tuple(ALT_NODES), temps=(-10.0, 0.0, 10.0, 20.0, 30.0)):
    """The factory calibration points: every altitude node at each soak temperature (chamber), stage at zero."""
    return [(a, t) for t in temps for a in alts]


def synthetic_instrument(alt, temp):
    """A smooth made-up vergence error for the demonstration and the tests only [ASSUME]; sized to the stroke the
    tube-redesign workstream gives (x 127 um and y 110 um after P3-TUB-2), i.e. about 44 arcmin H and 14 arcmin V."""
    s = np.sin(np.radians(alt))
    h = 9.0 * (1 - np.cos(np.radians(alt))) - 0.8 * (temp - 10.0) + 0.6 * s * (temp - 10.0) / 10.0
    v = 2.4 * s + 0.25 * (temp - 10.0)
    return h, v


def demo():
    pts = [(a, t, *synthetic_instrument(a, t)) for a, t in calibration_plan()]
    tx, ty = calibrate(pts)
    fs = FineStage(tx, ty)
    worst = 0.0
    rng = np.random.default_rng(3)
    for _ in range(2000):
        a, t = rng.uniform(0, 90), rng.uniform(-10, 30)
        h, v = synthetic_instrument(a, t)
        fs.pos = [0.0, 0.0]
        x, y = fs.update(a, t)
        rh, rv = residual_arcmin(h, v, x, y)
        worst = max(worst, abs(rh), abs(rv))
    return dict(points=len(pts), table_x_range_um=[float(tx.min()), float(tx.max())], table_y_range_um=[float(ty.min()), float(ty.max())],
                worst_residual_arcmin_synthetic=round(worst, 3))


if __name__ == "__main__":
    print(json.dumps(demo(), indent=1))
