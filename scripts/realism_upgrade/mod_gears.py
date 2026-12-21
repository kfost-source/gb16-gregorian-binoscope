"""Worm gears with real teeth, GT2 pulleys and toothed belts, for both axes."""
import sys, math, time
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gearlib import *
T0 = time.time()
MOD, RPW = 1.5, 15.0          # module, worm pitch radius

def gl_point(p, cont):  return G(cont).multVec(p)
def gl_dir(d, cont):
    m = G(cont); o = m.multVec(V(0, 0, 0)); return m.multVec(d) - o

import os
ONLY = os.environ.get("GB_ARGS", "")
if ONLY != "belts": M = Module("gears")
for ax, wheel, zt in ((() if ONLY == "belts" else (("Az", "Az_WormWheel", 170), ("Alt", "Alt_WormWheel", 110)))):
    wn = ax + "_Drive_Worm"
    ws, cw_ = shp(wn), cont_of(wn)
    cw, aw, (t0, t1), (s0, s1) = axis_info(ws, RPW)
    # worm local frame: origin on the axis, z along aw
    Mw = frame(cw, aw)
    worm_l, info = worm_thread(MOD, RPW, 1, t0, t1)
    shaft = cyl(6.0, s1 - s0, s0)
    # wheel
    hs, ch_ = shp(wheel), cont_of(wheel)
    R = zt * MOD / 2
    cg, ag, (b0, b1), _ = axis_info(hs, R)
    b = b1 - b0
    Mg = frame(cg + ag * ((b0 + b1) / 2), ag)
    r_in = R - 1.25 * MOD - 0.3          # teeth ring only just inside the root circle: the old core keeps its bore and holes
    core = hs.common(place(cyl(R - 1.25 * MOD + 0.05, b + 2, -b / 2 - 1), Mg))
    # geometry in the global frame for phasing
    Cw, Aw = gl_point(cw, cw_), gl_dir(aw, cw_); Aw.normalize()
    Cg, Ag = gl_point(cg + ag * ((b0 + b1) / 2), ch_), gl_dir(ag, ch_); Ag.normalize()
    # common perpendicular: u from wheel axis toward the worm axis
    d = Cw - Cg
    u = d - Ag * d.dot(Ag) - Aw * (d - Ag * d.dot(Ag)).dot(Aw)
    u.normalize()
    centre_dist = (d - Ag * d.dot(Ag)).dot(u)
    tdir = Ag.cross(u)
    sigma = 1.0 if Aw.dot(tdir) > 0 else -1.0
    # wheel local axes in global
    Gg = G(ch_).multiply(Mg)
    xg = gl_dir(V(1, 0, 0), ch_); xg = (G(ch_).multiply(Mg)).multVec(V(1, 0, 0)) - Gg.multVec(V(0, 0, 0))
    yg = Gg.multVec(V(0, 1, 0)) - Gg.multVec(V(0, 0, 0))
    phi_u = math.atan2(u.dot(yg), u.dot(xg))
    # worm local axes in global
    Gw = G(cw_).multiply(Mw)
    xw = Gw.multVec(V(1, 0, 0)) - Gw.multVec(V(0, 0, 0)); yw = Gw.multVec(V(0, 1, 0)) - Gw.multVec(V(0, 0, 0))
    psi_c = math.atan2((-u).dot(yw), (-u).dot(xw))
    P = Cg + u * R
    zP = (P - Cw).dot(Aw)
    lead = info["lead"]
    print(ax, "centre distance %.3f  sigma %+d  zP %.2f" % (centre_dist, sigma, zP))
    best = None
    for tw in (1, -1):
        wh_l, g = worm_wheel(zt, MOD, b, tw, RPW, info["rf"], r_in)
        dth = tw * (b * math.atan(MOD / (2 * RPW))) / g["rp"]
        theta_gap = math.pi / zt + dth / 2
        # gap nearest the contact
        k = round((phi_u - theta_gap) / (2 * math.pi / zt))
        th = theta_gap + k * 2 * math.pi / zt
        zgap = zP + sigma * R * (th - phi_u)
        beta = psi_c - 2 * math.pi * (zgap - t0) / lead
        wl = worm_l.copy(); wl.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(beta))
        wg = to_global(place(wl, Mw), cw_)
        hg = to_global(place(wh_l, Mg), ch_)
        boxc = Part.makeBox(60, 60, 60, P - V(30, 30, 30))
        inter = wg.common(hg.common(boxc)).Volume
        print("   twist %+d beta %.1f deg  interference %.2f mm3" % (tw, math.degrees(beta) % 360, inter))
        if best is None or inter < best[0]:
            best = (inter, tw, beta, wh_l)
    inter, tw, beta, wh_l = best
    wl = worm_l.copy(); wl.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(beta))
    worm = place(shaft.fuse(wl).removeSplitter(), Mw)
    wheel_new = core.fuse(place(wh_l, Mg)).removeSplitter()
    M.put(wn, worm, note="hardened single-start worm, module 1.5, 30 mm pitch diameter (33 mm outside, 26.25 mm root), 20 deg pressure angle, ZA "
          "(straight-sided axial) thread over 40 mm with chamfered thread ends, right hand, lead 4.712 mm, lead angle 2.86 deg (self-locking); "
          "on its 12 mm shaft; case-hardened and ground", lin=0.02, ang=8)
    M.put(wheel, wheel_new, note="worm wheel, %d teeth, module 1.5, 20 deg involute teeth helical at the 2.86 deg lead angle, throated to wrap the "
          "worm (throat radius %.2f mm), tip chamfers; CuSn12 bronze rim; %s" % (zt, info["rf"] + 0.375, IDX["parts"][wheel]["props"].get("Note", "").replace("drawn as its pitch cylinder; ", "").replace("drawn as its pitch cylinder", "")),
          lin=0.02, ang=8)
    print(ax, "worm/wheel done %.0fs (interference %.2f mm3)" % (time.time() - T0, inter))

# ---------------------------------------------------------------- GT2 belt stage
GT2_P, GT2_PLD, GT2_H, GT2_BACK = 2.0, 0.254, 0.75, 0.63
TOOTH = [(-0.62, -0.05), (-0.6, 0.0), (-0.52, 0.3), (-0.4, 0.55), (-0.22, 0.71), (0.0, 0.75), (0.22, 0.71), (0.4, 0.55), (0.52, 0.3), (0.6, 0.0), (0.62, -0.05)]
GROOVE = [(-0.75, -0.6), (-0.66, 0.0), (-0.56, 0.32), (-0.43, 0.58), (-0.24, 0.75), (0.0, 0.8), (0.24, 0.75), (0.43, 0.58), (0.56, 0.32), (0.66, 0.0), (0.75, -0.6)]

def belt_path(ra, rb, C):
    """open belt round pulley A (centre 0,0, radius ra) and B (centre C,0, radius rb): returns sampler s -> (point, outward normal), length"""
    beta = math.asin((rb - ra) / C)
    # upper tangent: touches A at angle (90+beta) and B at (90+beta); lower symmetrical
    aA0, aA1 = math.pi / 2 + beta, 3 * math.pi / 2 - beta          # wrap on A (left side), ccw from top to bottom
    aB0, aB1 = -math.pi / 2 - beta, math.pi / 2 + beta             # wrap on B (right side), ccw from bottom to top
    segs = []
    # A arc (ccw from top to bottom)
    segs.append(("arc", (0.0, 0.0), ra, aA0, aA1))
    pA = (ra * math.cos(aA1), ra * math.sin(aA1)); pB = (C + rb * math.cos(aB0), rb * math.sin(aB0))
    segs.append(("line", pA, pB))
    segs.append(("arc", (C, 0.0), rb, aB0, aB1))
    pB2 = (C + rb * math.cos(aB1), rb * math.sin(aB1)); pA2 = (ra * math.cos(aA0), ra * math.sin(aA0))
    segs.append(("line", pB2, pA2))
    lens = []
    for sg in segs:
        if sg[0] == "arc": lens.append(sg[2] * (sg[4] - sg[3]))
        else: lens.append(math.hypot(sg[2][0] - sg[1][0], sg[2][1] - sg[1][1]))
    L = sum(lens)
    def at(s):
        s = s % L
        for sg, l in zip(segs, lens):
            if s <= l + 1e-12:
                if sg[0] == "arc":
                    (cx, cy), r, a0, a1 = sg[1], sg[2], sg[3], sg[4]
                    a = a0 + s / r
                    return (cx + r * math.cos(a), cy + r * math.sin(a)), (math.cos(a), math.sin(a)), ("arc", sg[1])
                p0, p1 = sg[1], sg[2]
                tx, ty = (p1[0] - p0[0]) / l, (p1[1] - p0[1]) / l
                # outward normal of a ccw loop = tangent rotated -90
                return (p0[0] + tx * s, p0[1] + ty * s), (ty, -tx), ("line", None)
            s -= l
        raise ValueError
    return at, L, segs, lens

def belt_stage(ax):
    pm, pw, bn = ax + "_Drive_Pulley_Motor", ax + "_Drive_Pulley_Worm", ax + "_Drive_Belt"
    c = cont_of(pm)
    sm, sw = shp(pm), shp(pw)
    cm, am, (m0, m1), _ = axis_info(sm, 7.64)
    cwp, aw2, (w0, w1), _ = axis_info(sw, 22.92)
    a = am
    # common plane frame: origin at the motor pulley centre (at the start of the toothed band), x toward the worm pulley
    o = cm + a * m0
    dvec = cwp - cm; dvec = dvec - a * dvec.dot(a)
    Cd = dvec.Length
    x = V(dvec); x.normalize()
    Mf = frame(o, a, x)
    width = m1 - m0
    ra, rb = 24 * GT2_P / (2 * math.pi), 72 * GT2_P / (2 * math.pi)
    at, L, segs, lens = belt_path(ra, rb, Cd)
    nT = 130
    pitch = L / nT
    print(ax, "belt: centre distance %.3f, pitch length %.3f (nominal 260), tooth spacing %.4f" % (Cd, L, pitch))
    s0 = lens[0] / 2            # a tooth in the middle of the motor wrap
    inner = []
    for k in range(nT):
        sk = s0 + k * pitch
        for tt, dd in TOOTH:
            (px, py), (nx, ny), _ = at(sk + tt)
            r = -GT2_PLD - dd
            inner.append((px + nx * r, py + ny * r))
    outer = []
    n_out = int(L / 0.4)
    for i in range(n_out):
        (px, py), (nx, ny), _ = at(L * i / n_out)
        outer.append((px + nx * (GT2_BACK + GT2_H - GT2_PLD - 0.75 + 0.376 + 0.0), py + ny * (0.376)))
    # (the back lies 0.376 mm outside the pitch line)
    outer = []
    for i in range(n_out):
        (px, py), (nx, ny), _ = at(L * i / n_out)
        outer.append((px + nx * 0.376, py + ny * 0.376))
    wo = Part.makePolygon([V(p[0], p[1], 0) for p in outer] + [V(outer[0][0], outer[0][1], 0)])
    wi = Part.makePolygon([V(p[0], p[1], 0) for p in inner] + [V(inner[0][0], inner[0][1], 0)])
    belt = Part.Face(wo).extrude(V(0, 0, width)).cut(Part.Face(wi).extrude(V(0, 0, width + 2)).translated(V(0, 0, -1)))
    print("   belt valid", belt.isValid(), "area check", Part.Face(wo).Area - Part.Face(wi).Area)
    belt = place(belt, Mf)
    M.put(bn, belt, note="GT2 timing belt, 2 mm pitch, 9 mm wide, 130 teeth (260 mm pitch length), glass-fibre cords, neoprene; "
          "round-profile teeth 0.75 mm high, 1.38 mm overall", lin=0.01, ang=8)
    # pulleys: angle of a belt tooth on each wrap -> groove phase
    for pn, s_, N, rp, ctr, tooth_s in ((pm, sm, 24, ra, (0.0, 0.0), s0), (pw, sw, 72, rb, (Cd, 0.0), None)):
        if tooth_s is None:
            # a tooth on the worm-pulley wrap
            sB = lens[0] + lens[1] + lens[2] / 2
            k = round((sB - s0) / pitch); tooth_s = s0 + k * pitch
        (px, py), _, _ = at(tooth_s)
        th0 = math.atan2(py - ctr[1], px - ctr[0])
        r_od = rp - GT2_PLD
        band = Part.makeCylinder(rp + 1.0, width, V(ctr[0], ctr[1], 0), V(0, 0, 1)).cut(Part.makeCylinder(r_od, width, V(ctr[0], ctr[1], 0), V(0, 0, 1)))
        cutters = []
        for j in range(N):
            th = th0 + 2 * math.pi * j / N
            tx, ty = -math.sin(th), math.cos(th)
            nx, ny = math.cos(th), math.sin(th)
            pts = []
            for tt, dd in GROOVE:
                r = r_od - dd
                pts.append(V(ctr[0] + nx * r + tx * tt * (r / rp), ctr[1] + ny * r + ty * tt * (r / rp), 0))
            cutters.append(Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, width)))
        cut = band.fuse(cutters)
        new = s_.cut(place(cut, Mf)).removeSplitter()
        tag = "motor" if N == 24 else "worm"
        M.put(pn, new, note="GT2 timing pulley, %d teeth, 2 mm pitch, %.2f mm pitch diameter (%.2f mm outside), for 9 mm belt, two flanges, "
              "set screw on the flat of the %s shaft" % (N, 2 * rp, 2 * r_od, tag), lin=0.01, ang=8)

if ONLY != "belts": M.save()
M = Module("belts")
for ax in ("Az", "Alt"):
    belt_stage(ax)
M.save()
print("done %.0fs" % (time.time() - T0))
