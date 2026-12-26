"""Round 10: the hand controller's coiled lead connected at both ends (world frame, mm).
The lead was drawn loose, and its port was a 7 mm hole in the beam hidden behind the cradle. Here the hole moves 68 mm sideways, clear of the cradle,
and takes an M12 panel socket; the fixed lead inside the beam ends on the socket; the coiled lead runs from the boot of the hand controller to a right-angle plug in the socket.
Run: GB_EXT=ext freecadcmd mod_handset.py"""
from r3lib import *
M = Module("handset"); PX, PZ = -368.0, 880.0; A = "AZ_Axis"
w = lambda n: to_global(shp(n), cont_of(n)); l = lambda s, n="Fork_CrossBeam": to_local(s, cont_of(n)); keep = lambda n: IDX["parts"][n]["props"]
def yc(r, y0, y1, x=PX, z=PZ): return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))
def zc(r, z0, z1, y, x=PX): return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))
def sweep(P, r):
    import cablelib as cl
    s = cl.tube_solid(np.asarray(P, float), r); c = cl.centre_curve(np.asarray(P, float)); s = s[0] if isinstance(s, tuple) else s
    if s.Volume < 0: s.reverse()
    L = c.length(); print("sweep length", round(L, 1), "tightest bend", round(float(np.min(cl.curve_rmin(c))), 2), "valid", s.isValid(), len(s.Solids)); return s, L
def line(a, b, step=4.0):
    a, b = np.array(a, float), np.array(b, float); n = max(2, int(np.linalg.norm(b - a) / step)); return [a + (b - a) * i / n for i in range(n + 1)]
def smooth(P, it):
    P = np.array(P, float)
    for _ in range(it): Q = P.copy(); Q[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4; Q[1], Q[-2] = P[1], P[-2]; P = Q
    return P
def even(P, h):
    P = np.array(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, s[-1], int(s[-1] / h) + 1); return np.c_[tuple(np.interp(t, s, P[:, k]) for k in range(3))]

# ---- beam: the hole for the handset lead moves from behind the cradle to beside it
b = w("Fork_CrossBeam"); b2 = b.fuse(yc(3.5, -228, -222, -300, 885)).removeSplitter().cut(yc(6.1, -235, -215)); rho = keep("Fork_CrossBeam")["Mass_kg"] / b.Volume
print("beam faces", len(b.Faces), len(b2.Faces), "solids", len(b2.Solids), "dV", round(b2.Volume - b.Volume, 1), "expected", round(6 * math.pi * (3.5 ** 2 - 6.1 ** 2), 1))
M.put("Fork_CrossBeam", l(b2), mass=round(b2.Volume * rho, 5), note=(keep("Fork_CrossBeam").get("Note") or "") + "; 12.2 mm hole for the hand controller's socket in the front face, 68 mm outboard of the cradle's centre (replaces the 7 mm hole behind the cradle)")

# ---- socket and plug
hexy = lambda af, y0, y1: Part.Face(Part.makePolygon([V(PX + af / math.sqrt(3) * math.cos(math.radians(60 * k)), y0, PZ + af / math.sqrt(3) * math.sin(math.radians(60 * k))) for k in range(7)])).extrude(V(0, y1 - y0, 0))
port = fuse([yc(9.0, -222, -219.5), yc(5.95, -240, -219.5), hexy(16, -232, -228)]).cut(yc(4.3, -224.5, -219)); port = fuse([port, yc(4.4, -244, -240)])
M.put("Fork_HandsetPort", l(port), like="Fork_HandsetCradle", mat="alu_black", mass=0.015,
      note="handset port: M12 x 1 panel socket, A-coded, 8 poles (6 used: J13 pins 1 to 6), IP67 mated, fixed with its nut inside the beam. Part and mass are estimates: confirm with the hand controller chosen")
plug = fuse([yc(4.25, -224.5, -219.5), yc(7.3, -219.5, -208.5), yc(6.4, -208.5, -200.5), zc(5.6, 858, 880, -206.5), place(revolve([(0, 846), (3.0, 846), (5.6, 858), (0, 858)]), App.Matrix(1, 0, 0, PX, 0, 1, 0, -206.5, 0, 0, 1, 0, 0, 0, 0, 1))])
M.put("Cbl_HandsetCoil_Plug", l(plug), like="Fork_HandsetCradle", mat="rubber_grip", mass=0.015, note="right-angle M12 plug, A-coded, 8 poles, moulded on the coiled lead of the hand controller; screwed into the handset port. Part and mass are estimates")

# ---- fixed lead inside the beam: unchanged up to x = -130, then to the back of the socket
f = max(w("Cbl_Handset").Faces, key=lambda q: q.Area); u0, u1, v0, v1 = f.ParameterRange; C = []
for i in range(401):
    q = [f.valueAt(u0 + (u1 - u0) * i / 400, v0 + (v1 - v0) * k / 12) for k in range(12)]; C.append([sum(p[j] for p in q) / 12 for j in range(3)])
C = np.array(C); C = C if C[0][0] > 0 else C[::-1]; old = [p for p in C if p[0] > -130]
W = [tuple(old[-1]), (-290, -276, 859), (-335, -284, 862), (-362, -282, 874), (PX, -268, PZ), (PX, -244, PZ)]; new = [np.array(W[0])]
for p, q in zip(W, W[1:]): new += line(p, q, 2.0)[1:]
P = np.array(old[:-1] + list(smooth(new, 110))); P = even(P, 5.0)
s, L = sweep(P, 2.0)
M.put("Cbl_Handset", l(s, "Cbl_Handset"), note=(keep("Cbl_Handset").get("Note") or "") + "; round 10: ends on the back of the M12 socket Fork_HandsetPort")

# ---- coiled lead: boot of the hand controller - hanging loop - plug
t = V(0, math.sin(math.radians(7.99)), -math.cos(math.radians(7.99))); a = np.array([-300.0, -195.76, 843.87]); d = np.array([t.x, t.y, t.z]); e = np.array([PX, -206.5, 846.0])
ax = [a + d * k for k in range(0, 26, 3)]; zb = 760.0; R = abs(PX + 300) / 2; y1 = ax[-1][1]
mid = [np.array([-300.0, y1, z]) for z in np.arange(ax[-1][2] - 3, zb, -3)] + [np.array([-300 - R + R * math.cos(g), y1 + (e[1] - y1) * g / math.pi, zb - R * math.sin(g)]) for g in np.linspace(0, math.pi, 36)] + [np.array([PX, e[1], z]) for z in np.arange(zb + 3, 846, 3)] + [e]
ax = even(smooth(ax + mid, 3), 0.25); ax[0], ax[-1] = a, e; n = len(ax); S = np.arange(n) * 0.25; LA = S[-1]; T = np.gradient(ax, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
RC, PITCH = 7.2, 3.95; lead_in = 9.0; ramp = 18.0
rad = RC * np.array([(lambda x: x * x * (3 - 2 * x))(min(1, max(0, (min(q, LA - q) - lead_in) / ramp))) for q in S]); pit = np.array([18.0 + (PITCH - 18.0) * (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (min(q, LA - q) - lead_in - 0.7 * ramp) / 8.0))) for q in S])
phi = np.r_[0, np.cumsum(2 * math.pi * 0.25 / pit[1:])]
N = np.cross(T, [0, 1, 0]); N /= np.linalg.norm(N, axis=1)[:, None]; B = np.cross(T, N); H = ax + rad[:, None] * (np.cos(phi)[:, None] * N + np.sin(phi)[:, None] * B)
H = even(H, 2.6)
s, L = sweep(H, 1.55); print("coil axis", round(LA), "wire", round(L), "lowest", round(s.BoundBox.ZMin, 1))
M.put("Cbl_HandsetCoil", l(s, "Cbl_HandsetCoil"), mass=0.105, ang=18.0, note="Coiled (retractile) lead of the wired hand controller, PUR, 2.5 m extended, from the boot of the hand controller to the plug Cbl_HandsetCoil_Plug in the handset port on the front of the beam")
M.save()

# ---- fit
NEW = {}
for n in M.meta["parts"]:
    q = Part.Shape(); q.importBrep(os.path.join(M.dir, n + ".brep")); NEW[n] = to_global(q, M.meta["parts"][n]["cont"])
T = {}
for n, p in IDX["parts"].items():
    if p["cont"] == "OTA_Origin" or n in NEW or n.startswith("LightPath"): continue
    q = w(n)
    if any(q.BoundBox.intersect(s.BoundBox) for s in NEW.values()): T[n] = q
print("OVERLAPS", len(T)); names = list(NEW)
for i, n in enumerate(names):
    for m, q in list(T.items()) + [(k, NEW[k]) for k in names[i + 1:]]:
        if n == "Fork_CrossBeam" and m not in NEW: continue
        bb = App.BoundBox(NEW[n].BoundBox); bb.enlarge(3)
        if not bb.intersect(q.BoundBox): continue
        try: v = NEW[n].common(q).Volume; g = NEW[n].distToShape(q)[0]
        except Exception as x: v = g = -1
        if v > .02 or g < 3: print("  ", n, "|", m, "common", round(v, 2), "gap", round(g, 3))
