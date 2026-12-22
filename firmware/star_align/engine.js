/* engine.js -- star alignment for the GB-16: from "which group of stars is the tube pointing at?" to a pointing model.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Pure functions, no page and no network, so that the phone page, the tests and the simulation all run this same file.
 * Angles are in radians unless a name ends in Deg; azimuth from north through east.  Sky formulae: J. Meeus, Astronomical
 * Algorithms, 2nd edition, the same as controls/gb16_pointing.py, which this file is checked against (tests/).
 *
 * What the pieces do
 *   sky            catalogue place -> azimuth and altitude now, refraction included
 *   mount model    axis encoder readings <-> direction in the sky: the seven geometric terms of gb16_pointing.py, plus seven
 *                  that describe the slow error of the two axis encoders round the circle
 *   fit            all terms at once, each held by how large it can be; gives the model AND how uncertain it still is
 *   groups         which star groups are up, and which of them the tube can be pointing at, given the altitude encoder
 *   sweep          the short strip of sky in which the lead star must cross the eyepiece
 *   identify       which stars have been centred, from the encoder readings alone (the named group is only a hint)
 *   nextStar       the star that improves go-to over the whole sky the most, and will still land in the eyepiece
 *   centre         the true centre of the field from the moments a star vanishes at its edges
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(); else root.StarAlign = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  const D2R = Math.PI / 180, AS = D2R / 3600, AM = D2R / 60, TAU = 2 * Math.PI;
  const { sin, cos, tan, atan2, asin, sqrt, abs, max, min, floor } = Math;
  const mod = (x, m) => ((x % m) + m) % m, wrap = (x) => mod(x + Math.PI, TAU) - Math.PI;
  const clamp1 = (x) => max(-1, min(1, x));

  // ------------------------------------------------------------------------------------------------ sky
  const jdFromMs = (ms) => ms / 86400000 + 2440587.5;
  const centuries = (jd) => (jd - 2451545) / 36525;
  function nutation(jd) {
    const t = centuries(jd), om = (125.04452 - 1934.136261 * t) * D2R, ls = (280.4665 + 36000.7698 * t) * D2R, lm = (218.3165 + 481267.8813 * t) * D2R;
    const dpsi = (-17.20 * sin(om) - 1.32 * sin(2 * ls) - 0.23 * sin(2 * lm) + 0.21 * sin(2 * om)) * AS;
    const deps = (9.20 * cos(om) + 0.57 * cos(2 * ls) + 0.10 * cos(2 * lm) - 0.09 * cos(2 * om)) * AS;
    const eps0 = (23 + 26 / 60 + 21.448 / 3600 - (46.8150 * t + 0.00059 * t * t - 0.001813 * t * t * t) / 3600) * D2R;
    return { dpsi, deps, eps: eps0 + deps };
  }
  function lst(jd, lon) {
    const t = centuries(jd), n = nutation(jd);
    const th = 280.46061837 + 360.98564736629 * (jd - 2451545) + 0.000387933 * t * t - t * t * t / 38710000;
    return mod(mod(th, 360) * D2R + n.dpsi * cos(n.eps) + lon, TAU);
  }
  function precess(ra, dec, jd) {
    const t = centuries(jd);
    const zeta = (2306.2181 * t + 0.30188 * t * t + 0.017998 * t ** 3) * AS, z = (2306.2181 * t + 1.09468 * t * t + 0.018203 * t ** 3) * AS;
    const th = (2004.3109 * t - 0.42665 * t * t - 0.041833 * t ** 3) * AS;
    const a = cos(dec) * sin(ra + zeta), b = cos(th) * cos(dec) * cos(ra + zeta) - sin(th) * sin(dec), c = sin(th) * cos(dec) * cos(ra + zeta) + cos(th) * sin(dec);
    return [mod(atan2(a, b) + z, TAU), asin(clamp1(c))];
  }
  function sunLongitude(jd) {
    const t = centuries(jd), l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t, m = (357.52911 + 35999.05029 * t - 0.0001537 * t * t) * D2R;
    return mod(l0 + (1.914602 - 0.004817 * t - 0.000014 * t * t) * sin(m) + (0.019993 - 0.000101 * t) * sin(2 * m) + 0.000289 * sin(3 * m), 360) * D2R;
  }
  /* J2000 place -> apparent place of date.  pmRa (times cos dec) and pmDec in mas per year. */
  function apparent(ra0, dec0, jd, pmRa, pmDec) {
    const y = (jd - 2451545) / 365.25;
    let [ra, dec] = precess(ra0 + (pmRa || 0) * y * AS / 1000 / cos(dec0), dec0 + (pmDec || 0) * y * AS / 1000, jd);
    const { dpsi, deps, eps } = nutation(jd), k = 20.49552 * AS, lam = sunLongitude(jd);
    let dra = (cos(eps) + sin(eps) * sin(ra) * tan(dec)) * dpsi - cos(ra) * tan(dec) * deps, dde = sin(eps) * cos(ra) * dpsi + sin(ra) * deps;
    dra += -k * (cos(ra) * cos(lam) * cos(eps) + sin(ra) * sin(lam)) / cos(dec);
    dde += -k * (cos(lam) * cos(eps) * (tan(eps) * cos(dec) - sin(ra) * sin(dec)) + cos(ra) * sin(dec) * sin(lam));
    return [mod(ra + dra, TAU), dec + dde];
  }
  function refraction(alt, site) {                                       // to add to a true altitude
    const h = max(alt / D2R, -1), r = 1.02 / tan((h + 10.3 / (h + 5.11)) * D2R);
    return r * AM * ((site.pressure || 1010) / 1010) * (283 / (273 + (site.temp === undefined ? 10 : site.temp)));
  }
  function horizontal(raApp, decApp, jd, site, sidereal) {               // apparent place -> azimuth, altitude as seen
    const ha = (sidereal === undefined ? lst(jd, site.lon) : sidereal) - raApp, sl = sin(site.lat), cl = cos(site.lat);
    const alt = asin(clamp1(sl * sin(decApp) + cl * cos(decApp) * cos(ha)));
    const az = atan2(-cos(decApp) * sin(ha), sin(decApp) * cl - cos(decApp) * cos(ha) * sl);
    return [mod(az, TAU), alt + refraction(alt, site)];
  }
  const vec = (az, alt) => [cos(alt) * cos(az), cos(alt) * sin(az), sin(alt)];
  const azalt = (v) => [mod(atan2(v[1], v[0]), TAU), atan2(v[2], Math.hypot(v[0], v[1]))];
  function separation(a, b) {
    const u = vec(a[0], a[1]), w = vec(b[0], b[1]);
    return atan2(Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]), u[0] * w[0] + u[1] * w[1] + u[2] * w[2]);
  }
  function sunPosition(jd, site) {
    const l = sunLongitude(jd), { eps } = nutation(jd);
    return horizontal(mod(atan2(cos(eps) * sin(l), cos(l)), TAU), asin(sin(eps) * sin(l)), jd, site);
  }
  /* The bright planets, to a few arcminutes: only to warn that a brilliant "star" is a planet.  Mean elements for 1800-2050,
   * E. M. Standish, JPL, "Approximate positions of the planets".  a, e, I, L, long. of perihelion, long. of node; and per century. */
  const PLANETS = {
    Venus: [0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255, 0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418],
    Earth: [1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0, 0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0],
    Mars: [1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891, 0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343],
    Jupiter: [5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909, -0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106],
    Saturn: [9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448, -0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794],
  };
  function helio(name, jd) {
    const p = PLANETS[name], t = centuries(jd), q = p.slice(0, 6).map((v, i) => v + p[i + 6] * t);
    const [a, e, I, L, pi, om] = q, M = wrap((L - pi) * D2R), w = (pi - om) * D2R, i = I * D2R, o = om * D2R;
    let E = M + e * sin(M);
    for (let k = 0; k < 8; k++) E -= (E - e * sin(E) - M) / (1 - e * cos(E));
    const x = a * (cos(E) - e), y = a * sqrt(1 - e * e) * sin(E);
    return [(cos(w) * cos(o) - sin(w) * sin(o) * cos(i)) * x + (-sin(w) * cos(o) - cos(w) * sin(o) * cos(i)) * y,
      (cos(w) * sin(o) + sin(w) * cos(o) * cos(i)) * x + (-sin(w) * sin(o) + cos(w) * cos(o) * cos(i)) * y, sin(w) * sin(i) * x + cos(w) * sin(i) * y];
  }
  function planetJ2000(name, jd) {
    const e = helio("Earth", jd);
    let p = helio(name, jd), g = p.map((v, i) => v - e[i]);
    p = helio(name, jd - Math.hypot(...g) * 0.0057755183); g = p.map((v, i) => v - e[i]);            // light time
    const ob = 23.43928 * D2R, y = cos(ob) * g[1] - sin(ob) * g[2], z = sin(ob) * g[1] + cos(ob) * g[2];
    return [mod(atan2(y, g[0]), TAU), atan2(z, Math.hypot(g[0], y))];
  }

  // ------------------------------------------------------------------------------------------------ mount model
  /* 0-6: gb16_pointing.py.  7-13: slow error of the axis encoders, first and second harmonic of the raw reading (the cosine of
   * the altitude reading is already TF).  They belong to the instrument and stay valid when the mount is moved. */
  const TERMS = ["IA", "IE", "AN", "AE", "NPAE", "CA", "TF", "A1S", "A1C", "A2S", "A2C", "E1S", "E2S", "E2C"], N = TERMS.length;
  const NIGHT = [0, 2, 3];                                               // change when the mount is moved: heading and tilt
  /* how large each term can be before anything is known (1 sigma, arcsec); IA is free */
  const PRIOR0 = [1e7, 600, 600, 600, 60, 90, 45, 25, 25, 8, 8, 25, 8, 8];
  function pointing(p, ea, ee) {                                         // encoder readings -> direction (north, east, up)
    const a = ea + p[0] + p[7] * sin(ea) + p[8] * cos(ea) + p[9] * sin(2 * ea) + p[10] * cos(2 * ea);
    const e = ee + p[1] + p[6] * cos(ee) + p[11] * sin(ee) + p[12] * sin(2 * ee) + p[13] * cos(2 * ee);
    const sa = sin(a), ca = cos(a), cn = cos(p[4]), sn = sin(p[4]), cc = cos(p[5]), sc = sin(p[5]), ce = cos(e), se = sin(e);
    // the optical axis: cc along the level direction raised by e about the altitude axis u, sc along u itself
    const ux = -sa * cn, uy = ca * cn, uz = sn;
    // -(u x f) with f = (ca, sa, 0) is the direction the level line moves toward as the tube rises
    const wx = uz * sa, wy = -uz * ca, wz = uy * ca - ux * sa;
    let x = cc * (ca * ce + wx * se) + sc * ux, y = cc * (sa * ce + wy * se) + sc * uy, z = cc * wz * se + sc * uz, t;
    t = x * cos(p[2]) + z * sin(p[2]); z = z * cos(p[2]) - x * sin(p[2]); x = t;                        // axis leans north
    t = y * cos(p[3]) + z * sin(p[3]); z = z * cos(p[3]) - y * sin(p[3]); y = t;                        // axis leans east
    return [x, y, z];
  }
  function toEncoders(p, az, alt, near) {                                // direction -> encoder readings
    const w = vec(az, alt);
    let a = near ? near[0] : az - p[0], e = near ? near[1] : alt - p[1];
    for (let k = 0; k < 15; k++) {
      const v = pointing(p, a, e), h = 1e-6, d = [w[0] - v[0], w[1] - v[1], w[2] - v[2]];
      if (Math.hypot(...d) < 1e-12) break;
      const va = pointing(p, a + h, e), ve = pointing(p, a, e + h);
      let aa = 0, ae = 0, eer = 0, ba = 0, be = 0;
      for (let i = 0; i < 3; i++) { const ja = (va[i] - v[i]) / h, je = (ve[i] - v[i]) / h; aa += ja * ja; ae += ja * je; eer += je * je; ba += ja * d[i]; be += je * d[i]; }
      const det = aa * eer - ae * ae;
      if (det < 1e-18) break;
      a += (ba * eer - be * ae) / det; e += (be * aa - ba * ae) / det;
    }
    return [mod(a, TAU), e];
  }
  /* derivative of the direction, resolved along azimuth (on the sky) and altitude, for every term: two rows of N */
  function jacobian(p, ea, ee) {
    const v = pointing(p, ea, ee), [az, alt] = azalt(v), E = [-sin(az), cos(az), 0], U = [-sin(alt) * cos(az), -sin(alt) * sin(az), cos(alt)], r1 = [], r2 = [];
    for (let j = 0; j < N; j++) {
      const q = p.slice(); q[j] += 1e-6;
      const w = pointing(q, ea, ee), d = [(w[0] - v[0]) / 1e-6, (w[1] - v[1]) / 1e-6, (w[2] - v[2]) / 1e-6];
      r1.push(d[0] * E[0] + d[1] * E[1]); r2.push(d[0] * U[0] + d[1] * U[1] + d[2] * U[2]);
    }
    return [r1, r2];
  }
  function invert(A) {                                                   // symmetric positive definite, by Cholesky
    const n = A.length, L = A.map((r) => r.map(() => 0)), X = A.map((r) => r.map(() => 0));
    for (let i = 0; i < n; i++) for (let j = 0; j <= i; j++) {
      let s = A[i][j]; for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k];
      if (i === j) { if (!(s > 0)) return null; L[i][i] = sqrt(s); } else L[i][j] = s / L[j][j];
    }
    for (let c = 0; c < n; c++) {
      const y = [];
      for (let i = 0; i < n; i++) { let s = i === c ? 1 : 0; for (let k = 0; k < i; k++) s -= L[i][k] * y[k]; y[i] = s / L[i][i]; }
      for (let i = n - 1; i >= 0; i--) { let s = y[i]; for (let k = i + 1; k < n; k++) s -= L[k][i] * X[k][c]; X[i][c] = s / L[i][i]; }
    }
    return X;
  }
  /* What is known before the first star tonight: {mean, info}.  'learned' is an instrument record from learn(). */
  function priorFor(learned) {
    const mean = new Array(N).fill(0), info = mean.map(() => new Array(N).fill(0));
    if (!learned) { for (let j = 0; j < N; j++) info[j][j] = 1 / (PRIOR0[j] * AS) ** 2; return { mean, info }; }
    const keep = [...Array(N).keys()].filter((j) => !NIGHT.includes(j));
    keep.forEach((j, i) => { mean[j] = learned.mean[i]; });
    // a little is forgotten between nights: 5 arcsec on every term, 60 on the altitude index
    const C = learned.cov.map((r, i) => r.map((v, k) => v + (i === k ? ((keep[i] === 1 ? 60 : 5) * AS) ** 2 : 0))), I = invert(C);
    keep.forEach((j, i) => keep.forEach((k, l) => { info[j][k] = I[i][l]; }));
    for (const j of NIGHT) info[j][j] = 1 / (PRIOR0[j] * AS) ** 2;
    return { mean, info };
  }
  /* obs: [{ea, ee, az, alt, sigma}] encoder readings with a star centred, where the star was, and how well it was centred.
   * Returns {p, cov, n, res: [[azimuth on the sky, altitude] per star]}. */
  function fit(obs, prior) {
    const p = prior.mean.slice();
    if (obs.length && prior.info[0][0] < 1) p[0] = wrap(obs[0].az - obs[0].ea);      // heading unknown: start from the first star
    const p0 = prior.mean.slice(); p0[0] = p[0];
    let A = null;
    const residual = (o) => {
      const v = pointing(p, o.ea, o.ee), w = vec(o.az, o.alt), d = [w[0] - v[0], w[1] - v[1], w[2] - v[2]];
      return [-d[0] * sin(o.az) + d[1] * cos(o.az), -d[0] * sin(o.alt) * cos(o.az) - d[1] * sin(o.alt) * sin(o.az) + d[2] * cos(o.alt)];
    };
    for (let it = 0; it < 12; it++) {
      A = prior.info.map((r) => r.slice());
      const b = A.map((r) => r.reduce((s, v, k) => s + v * (p0[k] - p[k]), 0));
      for (const o of obs) {
        const J = jacobian(p, o.ea, o.ee), r = residual(o), w = 1 / (o.sigma * o.sigma);
        for (let q = 0; q < 2; q++) for (let i = 0; i < N; i++) { b[i] += w * J[q][i] * r[q]; for (let k = 0; k < N; k++) A[i][k] += w * J[q][i] * J[q][k]; }
      }
      const C = invert(A); let big = 0;
      for (let i = 0; i < N; i++) { let s = 0; for (let k = 0; k < N; k++) s += C[i][k] * b[k]; p[i] += s; big = max(big, abs(s)); }
      if (big < 1e-10) break;
    }
    return { p, cov: invert(A), info: A, n: obs.length, res: obs.map(residual) };
  }
  /* fit(), when the telescope may have errors of its own that none of the terms describes (it rests a little differently each time,
   * the mirrors shift, it bends oddly).  How large these are is judged from how well the stars agree: each size in SCATTER is tried,
   * weighted by how probable it makes the stars seen, and by a preference for small ones (mean 25 arcsec).  extra: their size, rad, 1 sigma an axis. */
  const SCATTER = [0, 8, 16, 28, 45, 70, 110, 170, 260];
  function solve(obs, prior) {
    const tries = SCATTER.map((s, k) => {
      const x = s * AS, f = fit(obs.map((o) => ({ ...o, sigma: Math.hypot(o.sigma, x) })), prior), d = f.p.map((v, j) => j === 0 && prior.info[0][0] < 1 ? 0 : v - prior.mean[j]);
      let q = d.reduce((t, v, i) => t + v * prior.info[i].reduce((r, u, j) => r + u * d[j], 0), 0) - logDet(f.cov);
      obs.forEach((o, i) => { const v = o.sigma * o.sigma + x * x; q += (f.res[i][0] ** 2 + f.res[i][1] ** 2) / v + 2 * Math.log(v); });
      const width = (SCATTER[min(k + 1, SCATTER.length - 1)] - SCATTER[max(k - 1, 0)]) / 2;
      return { f, x, l: -q / 2 - s / 25 + Math.log(width) };
    });
    const top = max(...tries.map((t) => t.l)); let sum = 0, x2 = 0;
    for (const t of tries) { t.w = Math.exp(t.l - top); sum += t.w; x2 += t.w * t.x * t.x; }
    // the average of the tries; what they disagree about is added to the uncertainty
    const f0 = tries.reduce((a, b) => (b.w > a.w ? b : a)).f, dp = tries.map((t) => t.f.p.map((v, j) => (j === 0 ? wrap(v - f0.p[0]) : v - f0.p[j])));
    const m = f0.p.map((_, j) => tries.reduce((s, t, k) => s + t.w * dp[k][j], 0) / sum), p = f0.p.map((v, j) => v + m[j]);
    const cov = f0.cov.map((r, i) => r.map((_, j) => tries.reduce((s, t, k) => s + t.w * (t.f.cov[i][j] + (dp[k][i] - m[i]) * (dp[k][j] - m[j])), 0) / sum));
    return { p, cov, info: invert(cov), n: obs.length, res: f0.res, extra: sqrt(x2 / sum) };
  }
  function logDet(A) {
    const n = A.length, L = A.map((r) => r.map(() => 0)); let t = 0;
    for (let i = 0; i < n; i++) for (let j = 0; j <= i; j++) { let s = A[i][j]; for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k]; if (i === j) { L[i][i] = sqrt(s); t += Math.log(s); } else L[i][j] = s / L[j][j]; }
    return t;
  }
  /* the whole result, as what is known before the next star (the mount has not been moved); heading and tilt may creep 15 arcsec */
  function carryOn(f) {
    return { mean: f.p.slice(), info: invert(f.cov.map((r, i) => r.map((v, k) => v + (i === k ? ((NIGHT.includes(i) ? 15 : 3) * AS) ** 2 : 0)))) };
  }
  /* the instrument's own terms, to keep for the next night */
  function learn(f) {
    const keep = [...Array(N).keys()].filter((j) => !NIGHT.includes(j));
    return { v: 1, mean: keep.map((j) => f.p[j]), cov: keep.map((j) => keep.map((k) => f.cov[j][k])) };
  }
  /* how far off a go-to may be at one place: 2 x 2 covariance (azimuth on the sky, altitude) */
  function skyCov(f, ea, ee) {
    const J = jacobian(f.p, ea, ee), CJ = J.map((r) => f.cov.map((c) => c.reduce((s, v, k) => s + v * r[k], 0)));
    const d = (a, b) => a.reduce((s, v, k) => s + v * b[k], 0);
    return [[d(J[0], CJ[0]), d(J[0], CJ[1])], [d(J[1], CJ[0]), d(J[1], CJ[1])]];
  }
  const GRID = []; for (const h of [20, 40, 60, 75]) for (let k = 0; k < (h > 70 ? 4 : 8); k++) GRID.push([(k + (h % 40 ? 0.5 : 0)) * TAU / (h > 70 ? 4 : 8), h * D2R]);
  /* expected go-to error over the whole sky, arcmin: rms and the 95 % figure; floor = what no star can remove (arcsec, 1 sigma an axis) */
  const FLOOR = 5;
  function expected(f) {
    let s = 0;
    for (const [a, e] of GRID) { const [ea, ee] = toEncoders(f.p, a, e), C = skyCov(f, ea, ee); s += C[0][0] + C[1][1]; }
    const rms = sqrt(s / GRID.length + 2 * ((FLOOR * AS) ** 2 + (f.extra || 0) ** 2)) / AM;
    return { rms, p95: rms * 1.75 };                                     // 1.73 for a round error, a little more for a mixture
  }

  // ------------------------------------------------------------------------------------------------ the sky above the site now
  function skyNow(cat, ms, site) {
    const jd = jdFromMs(ms);
    if (!cat._app || abs(cat._jd - jd) > 0.5) {
      cat._app = cat.stars.map((s) => apparent(s[0] * D2R, s[1] * D2R, jd, s[2], s[3])); cat._jd = jd;
    }
    const th = lst(jd, site.lon);
    return cat._app.map((a) => horizontal(a[0], a[1], jd, site, th));
  }
  function planetsNow(ms, site) {
    const jd = jdFromMs(ms);
    return ["Venus", "Mars", "Jupiter", "Saturn"].map((n) => { const [r, d] = planetJ2000(n, jd), a = apparent(r, d, jd); return { name: n, pos: horizontal(a[0], a[1], jd, site) }; });
  }
  const SUN_LIMIT = 16 * D2R;                                            // the mount itself refuses 15 degrees
  function groupCentre(g, sky) {
    const s = [0, 0, 0]; for (const i of new Set(g[1].flat())) { const v = vec(...sky[i]); for (let k = 0; k < 3; k++) s[k] += v[k]; }
    return azalt(s);
  }
  /* Groups that are up, the likeliest first.  tubeAlt: altitude encoder reading, or null for all. */
  function groupsUp(cat, sky, tubeAlt) {
    const out = [];
    cat.groups.forEach((g, i) => {
      const ids = [...new Set(g[1].flat())], up = ids.filter((k) => sky[k][1] > 8 * D2R);
      if (up.length < ids.length * 0.7) return;
      const alts = ids.map((k) => sky[k][1]), lo = min(...alts), hi = max(...alts), bright = min(...ids.map((k) => cat.stars[k][4]));
      const off = tubeAlt === null || tubeAlt === undefined ? 0 : max(0, lo - tubeAlt, tubeAlt - hi) / D2R;
      out.push({ i, name: g[0], ids, centre: groupCentre(g, sky), off, bright, score: off + 1.5 * bright });
    });
    return out.sort((a, b) => a.score - b.score);
  }

  // ------------------------------------------------------------------------------------------------ first star
  /* The user has said where in the sky the tube points (az, from a tap in the drawing of the group), good to a few degrees on the sky.
   * Returns the first guess of the model, with its uncertainty. */
  const SIGHT = 3 * D2R;
  function fromSight(enc, azSight, prior, sigma) {
    const pr = { mean: prior.mean.slice(), info: prior.info.map((r) => r.slice()) };
    pr.mean[0] = wrap(azSight - enc[0]); pr.info[0][0] = (cos(min(enc[1], 80 * D2R)) / (sigma || SIGHT)) ** 2;
    return { p: pr.mean, cov: invert(pr.info), info: pr.info, n: 0, res: [], sight: true };
  }
  /* The star to look for first: bright, in or near the group, at a comfortable altitude, with no rival in the strip. */
  function leadStar(cat, sky, group, sun, planets) {
    let best = null;
    for (const t of cat.targets) {
      const s = sky[t], alt = s[1] / D2R, m = cat.stars[t][4];
      if (alt < 18 || alt > 68 || (sun && separation(s, sun) < SUN_LIMIT)) continue;
      const near = group.ids.includes(t) ? 0 : separation(s, group.centre) / D2R;
      if (near > 35) continue;
      let rivals = 0;
      const rival = (q, mm) => { if (abs(q[1] - s[1]) < 0.8 * D2R && abs(wrap(q[0] - s[0])) * cos(s[1]) < 8 * D2R && mm < m + 2) rivals += mm < m + 1 ? 1 : 0.4; };
      sky.forEach((q, k) => { if (k !== t) rival(q, cat.stars[k][4]); });
      for (const q of planets || []) rival(q.pos, -1);
      const cost = 1.2 * m + 0.12 * near + 1.5 * rivals + 0.02 * abs(alt - 45);
      if (!best || cost < best.cost) best = { i: t, cost, rivals };
    }
    return best;
  }
  /* The strip in which the star must be.  Only the heading is uncertain by degrees; the altitude is known from its encoder to a
   * quarter of a degree, so the strip is a few passes at almost constant altitude.  Offsets from the predicted place, on the sky. */
  function sweepPlan(f, enc, fieldDiam, wide) {
    const C = skyCov(f, enc[0], enc[1]), k = wide ? 4 : 2.3, half = max(k * sqrt(C[0][0]), fieldDiam), sAlt = sqrt(C[1][1]);
    const step = 0.8 * fieldDiam, rows = [0], n = Math.ceil(max(0, k * sAlt - 0.4 * fieldDiam) / step);
    for (let r = 1; r <= n; r++) rows.push(r * step, -r * step);
    const rate = min(0.5 * D2R, 1.8 * D2R * cos(min(enc[1], 80 * D2R)));    // on the sky; the azimuth axis stays under its 2 deg/s cap
    return { half, rows, rate, passTime: 2 * half / rate, sAlt };
  }

  // ------------------------------------------------------------------------------------------------ which stars were they?
  /* obs: [{ea, ee, ms}] centred stars whose names are not trusted.  hint: {az, sigma} from the named group, or null.
   * Every star at the right altitude is tried as the first; the others must then fall on stars too.
   * Returns [{ids, chi2, p}] best first.  A wrong group name costs at most 'hint' chi2 9, so the geometry can overrule it. */
  function identify(cat, obs, site, prior, hint) {
    const skies = obs.map((o) => skyNow(cat, o.ms, site)), res = [], LIM = 4.0;
    const o0 = obs[0], f0 = fit([], { mean: prior.mean, info: prior.info });
    const sA = sqrt(abs(skyCov({ p: f0.p, cov: f0.cov }, o0.ea, o0.ee)[1][1])), alt0 = o0.ee + prior.mean[1] + prior.mean[6] * cos(o0.ee);
    cat.stars.forEach((s, i) => {
      if (s[4] > LIM) return;
      const q = skies[0][i], d = (q[1] - alt0) / sA;
      if (abs(d) > 4) return;
      let chi = 0; const ids = [i];                                          // the altitude is judged by the fit itself
      if (hint) chi += min(9, (wrap(q[0] - o0.ea - hint.ia) / hint.sigma) ** 2);
      const fo = [{ ea: o0.ea, ee: o0.ee, az: q[0], alt: q[1], sigma: 20 * AS }];
      let f = fit(fo, prior);
      for (let k = 1; k < obs.length; k++) {
        const o = obs[k], [az, alt] = azalt(pointing(f.p, o.ea, o.ee)), C = skyCov(f, o.ea, o.ee);
        const a = C[0][0] + (20 * AS) ** 2, b = C[0][1], c = C[1][1] + (20 * AS) ** 2, det = a * c - b * b;
        let bj = -1, bc = 60;
        cat.stars.forEach((t, j) => {
          if (t[4] > LIM || abs(skies[k][j][1] - alt) > 3 * D2R) return;
          const x = wrap(skies[k][j][0] - az) * cos(alt), y = skies[k][j][1] - alt;
          if (abs(x) > 6 * D2R) return;
          const c2 = (c * x * x - 2 * b * x * y + a * y * y) / det + 1.5 * max(0, t[4] - 2.5);
          if (c2 < bc) { bc = c2; bj = j; }
        });
        ids.push(bj); chi += bc;
        if (bj < 0) continue;
        fo.push({ ea: o.ea, ee: o.ee, az: skies[k][bj][0], alt: skies[k][bj][1], sigma: 20 * AS }); f = fit(fo, prior);
      }
      const an = (f.p[2] ** 2 + f.p[3] ** 2) / (PRIOR0[2] * AS) ** 2 + ((f.p[1] - prior.mean[1]) ** 2) * prior.info[1][1];
      chi += an + 1.5 * max(0, s[4] - 2.5);
      res.push({ ids, chi2: chi, fit: f });
    });
    res.sort((a, b) => a.chi2 - b.chi2);
    const out = res.filter((r) => r.chi2 < res[0].chi2 + 25), z = out.reduce((t, r) => t + Math.exp(-(r.chi2 - res[0].chi2) / 2), 0);
    out.forEach((r) => { r.prob = Math.exp(-(r.chi2 - res[0].chi2) / 2) / z; });
    return out;
  }

  // ------------------------------------------------------------------------------------------------ next star
  /* used: indices already centred.  Each candidate must land in the eyepiece (two-dimensional 2.4 sigma inside 85 % of the field radius);
   * of those, the one that leaves the smallest expected error over the whole sky.  Returns {i, p95, hit} or null. */
  function nextStar(cat, sky, f, used, opt) {
    const { sun, enc, sigma, fieldRadius, group } = opt, cands = [], x2 = (f.extra || 0) ** 2, g = GRID.map(([a, e]) => jacobian(f.p, ...toEncoders(f.p, a, e))).flat();
    const Cg = g.map((r) => f.cov.map((c) => c.reduce((s, v, k) => s + v * r[k], 0)));
    const base = g.reduce((s, r, i) => s + r.reduce((t, v, k) => t + v * Cg[i][k], 0), 0);
    for (const t of cat.targets) {
      const q = sky[t];
      if (used.includes(t) || q[1] < 22 * D2R || q[1] > 74 * D2R || (sun && separation(q, sun) < SUN_LIMIT)) continue;
      const e = toEncoders(f.p, q[0], q[1]), C = skyCov(f, e[0], e[1]), big = sqrt(x2 + (C[0][0] + C[1][1]) / 2 + sqrt(((C[0][0] - C[1][1]) / 2) ** 2 + C[0][1] ** 2));
      const hit = 0.85 * fieldRadius / big;
      const J = jacobian(f.p, e[0], e[1]), s2 = sigma * sigma + x2, a = C[0][0] + s2, b = C[0][1], c = C[1][1] + s2, det = a * c - b * b;
      let gain = 0;
      for (const h of Cg) {
        const u = J[0].reduce((s, v, k) => s + v * h[k], 0), w = J[1].reduce((s, v, k) => s + v * h[k], 0);
        gain += (c * u * u - 2 * b * u * w + a * w * w) / det;
      }
      const slew = enc ? max(abs(wrap(e[0] - enc[0])), abs(e[1] - enc[1])) / D2R : 0;
      const left = (base - gain) * (1 + slew / 900) * (cat.stars[t][4] > 2.4 ? 1.03 : 1) * (group && group.includes(t) ? 0.9 : 1);
      cands.push({ i: t, left, hit, rms: sqrt((base - gain) / GRID.length + 2 * ((FLOOR * AS) ** 2 + x2)) / AM });
    }
    let ok = cands.filter((c) => c.hit > 2.4);
    if (!ok.length) ok = cands.sort((a, b) => b.hit - a.hit).slice(0, 1);           // none is sure to land: the surest
    ok.sort((a, b) => a.left - b.left);
    return ok.length ? { i: ok[0].i, hit: ok[0].hit, p95: ok[0].rms * 1.75 } : null;
  }
  /* is the star just centred where the model says it can be?  chi2 with 2 degrees of freedom; above 14 (1 in 1000) ask the user */
  function surprise(f, o) {
    const [az, alt] = azalt(pointing(f.p, o.ea, o.ee)), C = skyCov(f, o.ea, o.ee), x2 = (f.extra || 0) ** 2 + o.sigma ** 2, a = C[0][0] + x2, b = C[0][1], c = C[1][1] + x2;
    const x = wrap(o.az - az) * cos(alt), y = o.alt - alt;
    return (c * x * x - 2 * b * x * y + a * y * y) / (a * c - b * b);
  }

  // ------------------------------------------------------------------------------------------------ centring without a crosshair
  /* The mount carries the star out of the field to the left, right, top and bottom; the observer presses at the moment it vanishes.
   * e: {left, right, up, down}, taken in this order, tube offsets (x to the right, y up, rad) at the presses.  The middle of a chord is the middle of
   * the field whatever the chord, and the observer's reaction time is the same both ways and drops out.
   * Returns {x, y, diam, ok}: the offset at which the star is in the centre. */
  function centre(e, fieldDiam, startY) {
    const x = (e.left + e.right) / 2, y = (e.up + e.down) / 2, w = abs(e.right - e.left), h = abs(e.up - e.down), R = fieldDiam / 2;
    // up and down are taken through the middle found from left and right, so they span the whole field; left and right were
    // taken at the height startY and span the chord there
    const off = startY === undefined ? 0 : min(abs(y - startY), 0.95 * R), chord = 2 * sqrt(R * R - off * off);
    return { x, y, diam: h, ok: abs(h - fieldDiam) < 0.12 * fieldDiam && abs(w - chord) < 0.14 * fieldDiam };
  }

  return { D2R, AS, AM, TAU, TERMS, PRIOR0, wrap, mod, jdFromMs, lst, precess, apparent, refraction, horizontal, vec, azalt, separation, sunPosition, planetJ2000, planetsNow,
    pointing, toEncoders, priorFor, fit, solve, learn, carryOn, skyCov, expected, skyNow, groupsUp, groupCentre, fromSight, leadStar, sweepPlan, identify, nextStar, surprise, centre, SUN_LIMIT };
});
