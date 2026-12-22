"""pointing.py -- sky and pointing model for the sky camera.  The same equations as ../star_align/engine.js and ../gb16/gb16_align.c
(checked against both in tests/).  Angles in rad, azimuth from north through east.  SPDX-License-Identifier: GPL-3.0-or-later"""
import math
import erfa, numpy as np
D, AS, AM, TAU = math.pi / 180, math.pi / 648000, math.pi / 10800, 2 * math.pi
N, NIGHT = 14, [0, 2, 3]                                                  # IA IE AN AE NPAE CA TF A1S A1C A2S A2C E1S E2S E2C; NIGHT changes when the mount is moved
KEEP = [j for j in range(N) if j not in NIGHT]
PRIOR0 = np.array([1e7, 600, 600, 600, 60, 90, 45, 25, 25, 8, 8, 25, 8, 8]) * AS
SCATTER = [0, 8, 16, 28, 45, 70, 110, 170, 260]                           # arcsec
wrap = lambda a: math.remainder(a, TAU)
jd_of = lambda ms: ms / 864e5 + 2440587.5

# ---- sky
def apparent(ra, dec, jd):                                                # J2000 -> apparent place of date
    r, d, eo = erfa.atci13(ra % TAU, dec, 0, 0, 0, 0, jd, 69.2 / 86400); return float((r - eo) % TAU), float(d)
def j2000(ra, dec, jd):
    eo = erfa.atci13(0., 0., 0, 0, 0, 0, jd, 69.2 / 86400)[2]; r, d, _ = erfa.atic13((ra + eo) % TAU, dec, jd, 69.2 / 86400); return float(r % TAU), float(d)
def altaz(ra, dec, ms, site):                                             # apparent place -> azimuth, altitude as seen
    lat, lon, hpa, c = site; jd = jd_of(ms); ha = float(erfa.gst06a(jd, 0, jd, 69.2 / 86400)) + lon - ra
    h = math.asin(max(-1, min(1, math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(ha))))
    az = math.atan2(-math.cos(dec) * math.sin(ha), math.sin(dec) * math.cos(lat) - math.cos(dec) * math.cos(ha) * math.sin(lat)) % TAU; d = max(h / D, -1)
    return az, h + 1.02 / math.tan((d + 10.3 / (d + 5.11)) * D) * AM * (hpa / 1010) * (283 / (273 + c))
def from_altaz(az, alt, ms, site):                                        # the other way, by undoing the refraction first
    t = alt
    for _ in range(4): d = max(t / D, -1); t = alt - 1.02 / math.tan((d + 10.3 / (d + 5.11)) * D) * AM * (site[2] / 1010) * (283 / (273 + site[3]))
    s = math.sin(site[0]); c = math.cos(site[0]); dec = math.asin(max(-1, min(1, s * math.sin(t) + c * math.cos(t) * math.cos(az))))
    ha = math.atan2(-math.sin(az) * math.cos(t), math.sin(t) * c - math.cos(t) * s * math.cos(az)); jd = jd_of(ms)
    return (float(erfa.gst06a(jd, 0, jd, 69.2 / 86400)) + site[1] - ha) % TAU, dec
def sep(a, b):
    v = lambda p: np.array([math.cos(p[1]) * math.cos(p[0]), math.cos(p[1]) * math.sin(p[0]), math.sin(p[1])]); u, w = v(a), v(b)
    return math.atan2(np.linalg.norm(np.cross(u, w)), float(u @ w))
def sun(ms):                                                              # apparent place, good to an arcminute
    n = jd_of(ms) - 2451545; g = (357.528 + .9856003 * n) * D; l = (280.46 + .9856474 * n + 1.915 * math.sin(g) + .02 * math.sin(2 * g)) * D; e = 23.437 * D
    return math.atan2(math.cos(e) * math.sin(l), math.cos(l)) % TAU, math.asin(math.sin(e) * math.sin(l))

# ---- mount model
def pointing(p, ea, ee):                                                  # encoder readings -> direction (north, east, up); p may be one model or many (N, k)
    s, c = np.sin, np.cos
    a = ea + p[0] + p[7] * s(ea) + p[8] * c(ea) + p[9] * s(2 * ea) + p[10] * c(2 * ea); e = ee + p[1] + p[6] * c(ee) + p[11] * s(ee) + p[12] * s(2 * ee) + p[13] * c(2 * ee)
    sa, ca, cn, sn, cc, sc, ce, se = s(a), c(a), c(p[4]), s(p[4]), c(p[5]), s(p[5]), c(e), s(e); ux, uy, uz = -sa * cn, ca * cn, sn; wx, wy, wz = uz * sa, -uz * ca, uy * ca - ux * sa
    x = cc * (ca * ce + wx * se) + sc * ux; y = cc * (sa * ce + wy * se) + sc * uy; z = cc * wz * se + sc * uz
    x, z = x * c(p[2]) + z * s(p[2]), z * c(p[2]) - x * s(p[2]); y, z = y * c(p[3]) + z * s(p[3]), z * c(p[3]) - y * s(p[3])
    return np.array([x, y, z])
def to_sky(p, ea, ee): v = pointing(p, ea, ee); return math.atan2(v[1], v[0]) % TAU, math.atan2(v[2], math.hypot(v[0], v[1]))
def jacobian(p, ea, ee):
    v = pointing(p, ea, ee); az, alt = math.atan2(v[1], v[0]), math.atan2(v[2], math.hypot(v[0], v[1])); d = (pointing(p[:, None] + 1e-6 * np.eye(N), ea, ee) - v[:, None]) / 1e-6
    return np.array([[-math.sin(az), math.cos(az), 0], [-math.sin(alt) * math.cos(az), -math.sin(alt) * math.sin(az), math.cos(alt)]]) @ d
def prior_for(rec=None):                                                  # rec: what the instrument has learned about itself, (mean, cov) of the KEEP terms
    mean, info = np.zeros(N), np.diag(1 / PRIOR0 ** 2)
    if rec:
        k = np.ix_(KEEP, KEEP); mean[KEEP] = rec[0]; info[k] = np.linalg.inv(np.array(rec[1]) + np.diag([(60 if j == 1 else 5) * AS for j in KEEP]) ** 2)
    return mean, info
def residuals(p, obs):
    r = np.empty((len(obs), 2))
    for i, o in enumerate(obs):
        az, alt = o["az"], o["alt"]; d = np.array([math.cos(alt) * math.cos(az), math.cos(alt) * math.sin(az), math.sin(alt)]) - pointing(p, o["ea"], o["ee"])
        r[i] = -d[0] * math.sin(az) + d[1] * math.cos(az), -d[0] * math.sin(alt) * math.cos(az) - d[1] * math.sin(alt) * math.sin(az) + d[2] * math.cos(alt)
    return r
def fit(obs, prior, extra=0.):
    p0, info = prior[0].copy(), prior[1]
    if info[0, 0] < 1: p0[0] = wrap(obs[0]["az"] - obs[0]["ea"])
    p = p0.copy()
    for _ in range(12):
        A, b, R = info.copy(), info @ (p0 - p), residuals(p, obs)
        for o, r in zip(obs, R): J = jacobian(p, o["ea"], o["ee"]); w = 1 / (o["sigma"] ** 2 + extra ** 2); A += w * J.T @ J; b += w * J.T @ r
        s = np.linalg.solve(A, b); p = p + s
        if abs(s).max() < 1e-10: break
    return p, np.linalg.inv(A), residuals(p, obs)
def solve(obs, prior):
    """fit() with the telescope's own unexplained scatter judged from how well the places agree; see solve() in engine.js.  -> p, cov, extra"""
    T = []
    for k, s in enumerate(SCATTER):
        p, C, R = fit(obs, prior, s * AS); d = p - prior[0]
        if prior[1][0, 0] < 1: d[0] = 0
        q = d @ prior[1] @ d - np.linalg.slogdet(C)[1] + sum((r @ r) / v + 2 * math.log(v) for r, v in ((r, o["sigma"] ** 2 + (s * AS) ** 2) for r, o in zip(R, obs)))
        T.append((-q / 2 - s / 25 + math.log((SCATTER[min(k + 1, 8)] - SCATTER[max(k - 1, 0)]) / 2), p, C))
    w = np.exp(np.array([t[0] for t in T]) - max(t[0] for t in T)); w /= w.sum(); f0 = T[int(w.argmax())][1]
    dp = np.array([t[1] - f0 for t in T]); dp[:, 0] = [wrap(v) for v in dp[:, 0]]; m = w @ dp
    return f0 + m, sum(wi * (t[2] + np.outer(d - m, d - m)) for wi, t, d in zip(w, T, dp)), math.sqrt(sum(wi * (s * AS) ** 2 for wi, s in zip(w, SCATTER)))
def learn(p, C): return [float(p[j]) for j in KEEP], [[float(C[i, j]) for j in KEEP] for i in KEEP]
