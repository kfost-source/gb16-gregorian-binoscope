# Smooth cable routing: drawn waypoints -> curvature-limited relaxed centre line -> one C2 swept solid.
import math
import numpy as np
import FreeCAD as App, Part
V = App.Vector

def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v

def arclen(P):
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(d)])

def resample(P, h=None, n=None):
    P = np.asarray(P, dtype=float)
    s = arclen(P)
    L = s[-1]
    if n is None:
        n = max(4, int(round(L / h)))
    t = np.linspace(0.0, L, n + 1)
    out = np.empty((n + 1, 3))
    for k in range(3):
        out[:, k] = np.interp(t, s, P[:, k])
    return out

def catmull(p0, p1, p2, p3, n, alpha=0.5):
    def tj(ti, a, b):
        return ti + max(np.linalg.norm(b - a), 1e-9) ** alpha
    t0 = 0.0; t1 = tj(t0, p0, p1); t2 = tj(t1, p1, p2); t3 = tj(t2, p2, p3)
    out = []
    for k in range(n):
        t = t1 + (t2 - t1) * k / n
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return out

def turning(P, i):
    a = _unit(P[i] - P[i - 1]); b = _unit(P[i + 1] - P[i])
    return math.acos(max(-1.0, min(1.0, float(np.dot(a, b)))))

def refine_arcs(P, arc_ang=math.radians(36), max_chord=75.0, step=2.0):
    """Chords that approximate an arc (gentle turns at both ends, short) are replaced by a smooth interpolating
    curve through the vertices, so a polygon drawn round a column becomes a true arc."""
    P = [np.asarray(p, dtype=float) for p in P]
    n = len(P)
    if n < 4:
        return np.array(P)
    gentle = [False] * n
    for i in range(1, n - 1):
        gentle[i] = turning(P, i) <= arc_ang
    arc_chord = [False] * (n - 1)
    for i in range(1, n - 2):
        if gentle[i] and gentle[i + 1] and np.linalg.norm(P[i + 1] - P[i]) <= max_chord:
            arc_chord[i] = True
    out = []
    for i in range(n - 1):
        out.append(P[i])
        if arc_chord[i]:
            p0 = P[i - 1] if (i > 0 and (arc_chord[i - 1] or True)) else P[i] - (P[i + 1] - P[i])
            p3 = P[i + 2] if i + 2 < n else P[i + 1] + (P[i + 1] - P[i])
            # at the ends of a run, take the tangent of the adjoining straight
            if not arc_chord[i - 1]:
                l = np.linalg.norm(P[i + 1] - P[i])
                p0 = P[i] - _unit(P[i] - P[i - 1]) * l
            if i + 1 >= n - 1 or not arc_chord[i + 1]:
                l = np.linalg.norm(P[i + 1] - P[i])
                p3 = P[i + 1] + _unit(P[i + 2] - P[i + 1]) * l
            m = max(2, int(np.linalg.norm(P[i + 1] - P[i]) / step))
            out.extend(catmull(p0, P[i], P[i + 1], p3, m)[1:])
    out.append(P[-1])
    return np.array(out)

def curvature(X):
    """Discrete curvature at interior points (Menger curvature)."""
    a = X[1:-1] - X[:-2]; b = X[2:] - X[1:-1]; c = X[2:] - X[:-2]
    la = np.linalg.norm(a, axis=1); lb = np.linalg.norm(b, axis=1); lc = np.linalg.norm(c, axis=1)
    cr = np.linalg.norm(np.cross(a, b), axis=1)
    k = 2 * cr / np.maximum(la * lb * lc, 1e-12)
    return k

def polyline_project(X, P):
    """Nearest point on polyline P (Mx3) for every row of X (Nx3). Returns (Q, dist)."""
    A = P[:-1]; B = P[1:]
    AB = B - A
    L2 = np.maximum((AB ** 2).sum(1), 1e-18)
    t = ((X[:, None, :] - A[None, :, :]) * AB[None, :, :]).sum(2) / L2[None, :]
    t = np.clip(t, 0.0, 1.0)
    Q = A[None, :, :] + t[:, :, None] * AB[None, :, :]
    D = np.linalg.norm(X[:, None, :] - Q, axis=2)
    j = np.argmin(D, axis=1)
    idx = np.arange(len(X))
    return Q[idx, j], D[idx, j]

def relax(P0, r_lim_fn, h, route=None, dmax_fn=None, iters=8000, tol=1.03):
    """Curvature-limited relaxation inside a corridor round the drawn route.
    Points move only where the local bend is tighter than allowed; the end point and its direction stay fixed.
    r_lim_fn(X) -> minimum bend radius per point; dmax_fn(X) -> allowed distance from the drawn route."""
    X = resample(P0, h)
    n = len(X)
    route = np.asarray(route if route is not None else P0, dtype=float)
    it = 0
    for it in range(iters):
        if it % 40 == 0:
            X = resample(X, n=n - 1)
            klim = 1.0 / r_lim_fn(X)[1:-1]
            dmax = dmax_fn(X) if dmax_fn is not None else None
        k = curvature(X)
        over = k > klim * tol
        if it % 40 == 39 and not over.any():
            break
        lap = (X[:-2] + X[2:]) * 0.5 - X[1:-1]
        w = np.where(over, 1.0 - klim / np.maximum(k, 1e-12), 0.0)
        g = lap * w[:, None]
        disp = np.zeros_like(X)
        disp[1:-1] = 0.55 * g
        # the two end points are fixed (position + exit direction): relieve a bend there by moving the next point
        disp[2] -= 1.0 * g[0]
        disp[-3] -= 1.0 * g[-1]
        disp[:2] = 0.0; disp[-2:] = 0.0
        X += disp
        if dmax is not None and it % 8 == 7:
            Q, D = polyline_project(X, route)
            far = D > dmax
            far[:2] = False; far[-2:] = False
            if far.any():
                X[far] = Q[far] + (X[far] - Q[far]) * (dmax[far] / D[far])[:, None]
    X = resample(X, n=n - 1)
    return X, it

def gentle_smooth(X, passes, npin):
    """A few passes of plain smoothing to blend curvature steps (keeps ends)."""
    X = X.copy()
    for _ in range(passes):
        lap = (X[:-2] + X[2:]) * 0.5 - X[1:-1]
        lap[:npin] = 0; lap[len(lap) - npin:] = 0
        X[1:-1] += 0.5 * lap
    return X

# ------------------------------------------------------------------ tube solid
def rmf_frames(C):
    """Rotation-minimising frames along the pole polygon C (double reflection)."""
    n = len(C)
    T = np.zeros_like(C)
    T[1:-1] = C[2:] - C[:-2]; T[0] = C[1] - C[0]; T[-1] = C[-1] - C[-2]
    T /= np.linalg.norm(T, axis=1)[:, None]
    h = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    r = _unit(h - T[0] * np.dot(h, T[0]))
    R = [r]
    for i in range(n - 1):
        v1 = C[i + 1] - C[i]; c1 = np.dot(v1, v1)
        if c1 < 1e-18:
            R.append(R[-1]); continue
        rL = R[-1] - (2 / c1) * np.dot(v1, R[-1]) * v1
        tL = T[i] - (2 / c1) * np.dot(v1, T[i]) * v1
        v2 = T[i + 1] - tL; c2 = np.dot(v2, v2)
        rn = rL - (2 / c2) * np.dot(v2, rL) * v2 if c2 > 1e-18 else rL
        rn = _unit(rn - T[i + 1] * np.dot(rn, T[i + 1]))
        R.append(rn)
    R = np.array(R)
    B = np.cross(T, R)
    return T, R, B

def tube_solid(C, radius, M=12, section=None):
    """Solid tube round the cubic B-spline with poles C (Nx3). `section` = optional list of (x, y) offsets
    (closed, smooth) instead of a circle."""
    C = np.asarray(C, dtype=float)
    N = len(C)
    T, R, B = rmf_frames(C)
    if section is None:
        rho = radius * 3.0 / (2.0 + math.cos(2 * math.pi / M))
        section = [(rho * math.cos(2 * math.pi * j / M), rho * math.sin(2 * math.pi * j / M)) for j in range(M)]
    M = len(section)
    poles = []
    for i in range(N):
        row = []
        for (x, y) in section:
            p = C[i] + R[i] * x + B[i] * y
            row.append(V(float(p[0]), float(p[1]), float(p[2])))
        poles.append(row)
    umults = [4] + [1] * (N - 4) + [4]
    uknots = [float(i) for i in range(N - 2)]
    vmults = [1] * (M + 1)
    vknots = [float(j) for j in range(M + 1)]
    srf = Part.BSplineSurface()
    srf.buildFromPolesMultsKnots(poles, umults, vmults, uknots, vknots, False, True, 3, 3)
    face = srf.toShape()
    caps = []
    for e in face.Edges:
        if e.isClosed():
            try:
                caps.append(Part.Face(Part.Wire([e])))
            except Exception:
                pass
    sh = Part.Shell([face] + caps)
    so = Part.Solid(sh)
    if so.Volume < 0:
        so.reverse()
    if not so.isValid():
        sew = Part.makeShell([face] + caps)
        sew.sewShape()
        so2 = Part.Solid(sew)
        if so2.Volume < 0:
            so2.reverse()
        if so2.isValid():
            return so2
    return so

def centre_curve(C):
    poles = [V(float(c[0]), float(c[1]), float(c[2])) for c in C]
    bs = Part.BSplineCurve()
    bs.buildFromPoles(poles, False, 3)
    return bs

def helix_on_path(X, coil_r, pitch, lead_in=12.0, n_per_turn=14):
    """Curly (retractile) cord: helix of radius coil_r wound round the path X (dense points); tails on the axis."""
    X = np.asarray(X, dtype=float)
    s = arclen(X); L = s[-1]
    n = max(12, int(L / pitch * n_per_turn))
    Xr = resample(X, n=n)
    T, R, B = rmf_frames(Xr)
    out = []
    for k in range(n + 1):
        sk = L * k / n
        ramp = min(1.0, sk / lead_in, (L - sk) / lead_in)
        ramp = 0.5 - 0.5 * math.cos(math.pi * max(0.0, ramp))
        a = 2 * math.pi * sk / pitch
        out.append(Xr[k] + R[k] * (coil_r * ramp * math.cos(a)) + B[k] * (coil_r * ramp * math.sin(a)))
    return np.array(out)

def curve_rmin(bs, step=0.5, skip=1.0):
    """Minimum radius of curvature of a B-spline curve (sampled), ignoring `skip` mm at both ends."""
    L = bs.length()
    f = bs.FirstParameter
    n = max(20, int(L / step))
    rmin = 1e9
    for k in range(n + 1):
        sk = L * k / n
        if sk < skip or sk > L - skip:
            continue
        t = bs.parameterAtDistance(sk, f)
        c = bs.curvature(t)
        if c > 1e-9:
            rmin = min(rmin, 1.0 / c)
    return rmin

def relax_loop(P0, h, r_lim, iters=4000, stiff=0.05, gravity=0.0, floor=None):
    """Free service loop: an inextensible rod (drawn length kept) with pinned end points and exit directions,
    bending stiffness, a curvature limit and optional gravity. Gives the natural round loop of a real lead."""
    X = resample(np.asarray(P0, dtype=float), h)
    n = len(X)
    rest = np.linalg.norm(X[1] - X[0])
    fix = np.zeros(n, dtype=bool); fix[:2] = True; fix[-2:] = True
    X0 = X.copy()
    klim = 1.0 / r_lim
    for it in range(iters):
        lap = (X[:-2] + X[2:]) * 0.5 - X[1:-1]
        k = curvature(X)
        w = np.where(k > klim, 1.0 - klim / np.maximum(k, 1e-12), 0.0)
        disp = np.zeros_like(X)
        disp[1:-1] = lap * (stiff + 0.5 * w)[:, None]
        disp[2] -= lap[0] * (stiff + 0.5 * w[0]); disp[-3] -= lap[-1] * (stiff + 0.5 * w[-1])
        disp[:, 2] -= gravity
        disp[fix] = 0.0
        X += disp
        for sweep in range(6):
            for par in (0, 1):
                i = np.arange(par, n - 1, 2)
                dv = X[i + 1] - X[i]
                L = np.maximum(np.linalg.norm(dv, axis=1), 1e-12)
                corr = dv * ((L - rest) / L)[:, None]
                wa = np.where(fix[i], 0.0, 1.0); wb = np.where(fix[i + 1], 0.0, 1.0)
                ws = np.maximum(wa + wb, 1e-12)
                X[i] += corr * (wa / ws)[:, None]
                X[i + 1] -= corr * (wb / ws)[:, None]
        if floor is not None:
            X[:, 2] = np.where(fix, X[:, 2], np.maximum(X[:, 2], floor))
    return X
