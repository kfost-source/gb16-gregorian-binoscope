"""Base: rugged treaded caster wheels with rims, welded caster pads (weld beads), threaded levelling rods,
larger levelling foot pads with treaded soles, and a cap under the hub."""
import sys, math, time, os
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gbx import *
ONLY = os.environ.get("GB_ARGS", "").split()
T0 = time.time()
HUB = V(0, -330, 0)
def rotz(s, deg):
    s = s.copy(); s.rotate(V(HUB.x, HUB.y, 0), V(0, 0, 1), deg); return s

# =============================================================== 1. caster wheels
def axis_of(s, r):
    for f in s.Faces:
        su = f.Surface
        if type(su).__name__ == "Cylinder" and abs(su.Radius - r) < 0.01:
            c, a = V(su.Center), V(su.Axis); a.normalize(); return c, a
    raise ValueError

def tyre(w):
    """tyre in the local frame (z = axle, centred), OD 200, block-chevron tread 5.5 mm deep"""
    R_O, R_C, R_B = 100.0, 94.5, 64.0           # tread tip, carcass, bead seat
    sh = 9.0                                    # shoulder radius of the carcass
    hw = w / 2
    car = revolve([(R_B, -hw + 3.6), (R_C - sh, -hw), (R_C - 2.0, -hw + 1.2), (R_C, -hw + sh * 0.6), (R_C, hw - sh * 0.6),
                   (R_C - 2.0, hw - 1.2), (R_C - sh, hw), (R_B, hw - 3.6)])
    # crown envelope that rounds the lug tops and shoulders
    env = revolve([(R_B, -hw - 1), (R_O - 7.0, -hw - 1), (R_O - 2.5, -hw + 0.6), (R_O - 0.6, -hw + 4.0), (R_O, -hw + 9.0), (R_O, hw - 9.0),
                   (R_O - 0.6, hw - 4.0), (R_O - 2.5, hw - 0.6), (R_O - 7.0, hw + 1), (R_B, hw + 1)])
    N = 30
    lugs = []
    for i in range(N):
        for side in (-1, 1):
            a = 2 * math.pi * (i + (0.5 if side > 0 else 0.0)) / N
            # chevron arm footprint (t tangential, z axial)
            zz0, zz1 = side * (hw - 0.5), side * 1.6
            pts = [(-3.6, zz0), (4.2, zz0), (10.5, zz1), (2.7, zz1)] if side < 0 else [(-3.6, zz0), (4.2, zz0), (10.5, zz1), (2.7, zz1)][::-1]
            ca, sa = math.cos(a), math.sin(a)
            r0 = R_C - 1.0
            def P3(t, z, r):
                return V(r * ca - t * sa, r * sa + t * ca, z)
            base = [P3(t, z, r0) for t, z in pts]
            f = Part.Face(Part.makePolygon(base + [base[0]]))
            lugs.append(f.extrude(V(ca, sa, 0) * (R_O + 2.0 - r0)))
    tread = [l.common(env) for l in lugs]
    t = car.multiFuse(tread).removeSplitter()
    if not t.isValid():
        t.fix(1e-4, 1e-4, 1e-4)
    # sidewall rib (curb guard) and bead groove
    rib = revolve([(R_C - 16, -hw + 0.2), (R_C - 8, -hw - 0.0), (R_C - 8, -hw + 0.6), (R_C - 16, -hw + 0.8)])
    rib2 = revolve([(R_C - 16, hw - 0.8), (R_C - 8, hw - 0.6), (R_C - 8, hw), (R_C - 16, hw - 0.2)])
    return t, R_B

def rim(w, r_seat, bore=6.0):
    """pressed-steel / cast rim: hub boss, dished web with 6 holes, flanged bead seat"""
    hw = w / 2
    prof = [(bore, -hw), (24.0, -hw), (24.0, -hw + 4), (30.0, -9.0), (r_seat - 6, -9.0), (r_seat - 6, -hw + 4.5), (r_seat + 3.5, -hw + 2.5),
            (r_seat + 3.5, -hw + 0.5), (r_seat + 1.0, -hw + 0.0), (r_seat + 1.0, -hw + 0.0)]
    # build half profile then mirror
    half = [(bore, 0.0), (bore, -hw), (24.0, -hw), (28.0, -hw + 3), (30.0, -4.0), (r_seat - 8, -4.0), (r_seat - 5, -hw + 6.0),
            (r_seat - 1.0, -hw + 3.0), (r_seat + 3.0, -hw + 3.0), (r_seat + 3.0, -hw + 0.5), (r_seat + 1.5, -hw), (r_seat - 1.5, -hw),
            (r_seat - 1.5, -hw + 1.0)]
    # simpler, robust profile (closed polygon, symmetric)
    pr = [(bore, -hw), (22.0, -hw), (26.0, -hw + 3.0), (30.0, -4.0), (r_seat - 9.0, -4.0), (r_seat - 3.0, -hw + 6.0), (r_seat + 0.01, -hw + 6.0),
          (r_seat + 0.01, -hw + 2.8), (r_seat + 3.0, -hw + 2.8), (r_seat + 3.0, -hw), (r_seat + 5.0, -hw), (r_seat + 5.0, -hw + 0.0)]
    pr = [(bore, -hw), (22.0, -hw), (26.0, -hw + 3.0), (30.0, -4.0), (r_seat - 9.0, -4.0), (r_seat - 4.0, -hw + 4.0), (r_seat - 4.0, -hw),
          (r_seat + 4.0, -hw), (r_seat + 4.0, -hw + 2.5), (r_seat, -hw + 2.5), (r_seat, hw - 2.5), (r_seat + 4.0, hw - 2.5), (r_seat + 4.0, hw),
          (r_seat - 4.0, hw), (r_seat - 4.0, hw - 4.0), (r_seat - 9.0, 4.0), (30.0, 4.0), (26.0, hw - 3.0), (22.0, hw), (bore, hw)]
    s = revolve(pr)
    holes = [Part.makeCylinder(9.0, 20, V(45.0 * math.cos(a), 45.0 * math.sin(a), -10)) for a in [2 * math.pi * k / 6 for k in range(6)]]
    s = s.cut(Part.makeCompound(holes)).removeSplitter()
    return s

def do_wheels(M):
    for i in (1, 2, 3):
        n = "Base_Caster_Wheel_%d" % i
        old = shp(n)
        c, a = axis_of(old, 100.0)
        ts = [(v.Point - c).dot(a) for v in old.Vertexes]
        # width from the extreme points of the shape along the axis
        bb = [(old.Vertexes[k].Point - c).dot(a) for k in range(len(old.Vertexes))]
        lo, hi = min(bb), max(bb)
        # side planes may have no vertices: use distToShape against planes
        pl = [f for f in old.Faces if type(f.Surface).__name__ == "Plane"]
        offs = sorted(((f.CenterOfMass - c).dot(a)) for f in pl)
        lo, hi = offs[0], offs[-1]
        w = hi - lo
        ctr = c + a * ((lo + hi) / 2)
        Mf = frame(ctr, a)
        t, rs = tyre(w)
        r = rim(w, rs)
        print("  tyre", t.isValid(), len(t.Solids))
        M.put(n, place(t, Mf), mat="rubber_tyre", note="rugged caster tyre: solid elastic rubber, 200 x %.0f mm, chevron block tread 5.5 mm deep, rounded "
              "shoulders; non-marking grey-black compound; on a steel rim (Base_Caster_WheelRim_%d)" % (w, i), mass=0.55, lin=0.05, ang=10)
        M.put("Base_Caster_WheelRim_%d" % i, place(r, Mf), like="Base_Caster_Plate_%d" % i, mat="zinc",
              note="caster rim: pressed steel, zinc plated, two flanges holding the tyre beads, six lightening holes, 12 mm axle bore with "
              "roller bearing", mass=0.35, lin=0.05, ang=10)
        print("wheel", i, "width %.1f" % w, "%.0fs" % (time.time() - T0))

# =============================================================== 2. weld beads pad <-> leg
def bead_line(p0, p1, n1, n2, leg=6.0, pitch=2.2):
    """TIG fillet weld along p0->p1 in the corner between faces with outward normals n1, n2 (stack-of-dimes ripples)"""
    d = p1 - p0; L = d.Length; d.normalize()
    bis = n1 + n2; bis.normalize()
    r = leg * 0.62
    k = max(2, int(L / pitch))
    sph = []
    for j in range(k + 1):
        q = p0 + d * (L * j / k) + bis * (leg * 0.28)
        s = Part.makeSphere(r, q)
        # flatten the puddle along the weld direction: scale with a matrix about q
        m = App.Matrix(); m.move(q * -1)
        # build an ellipsoid: stretch along bisector less, along d less
        sph.append(s)
    b = Part.makeCompound(sph)
    # keep the bead inside the corner wedge (out of both parent bodies' faces planes)
    return b

def do_welds(M):
    leg = shp("Base_Leg_1"); pad = shp("Base_CasterPad_1")
    # leg 1 runs along -Y; the pad's web lies against the leg's +X face (x = 46)
    X = 46.0; ya, yb = -1243.0, -1087.0; zb = 167.0
    # top of the leg (sloped): z at the pad ends from the leg's top face
    def leg_top(y):
        ln = Part.makeLine(V(30.0, y, 300), V(30.0, y, 100))
        d, pts, _ = leg.distToShape(Part.Vertex(V(30.0, y, 300)))
        hits = [v.Point.z for v in leg.common(Part.makeBox(1, 0.2, 300, V(30, y - 0.1, 0))).Vertexes]
        return max(hits)
    zta, ztb = leg_top(ya), leg_top(yb)
    print("leg top under the pad: %.2f .. %.2f" % (zta, ztb))
    lines = [
        # under the web: corner between leg side (n = +x) and web underside (n = -z)
        (V(X, ya + 1, zb), V(X, yb - 1, zb), V(1, 0, 0), V(0, 0, -1)),
        # the two web ends: corner between leg side (+x) and web end (-y / +y)
        (V(X, ya, zb + 1), V(X, ya, zta - 1), V(1, 0, 0), V(0, -1, 0)),
        (V(X, yb, zb + 1), V(X, yb, ztb - 1), V(1, 0, 0), V(0, 1, 0)),
        # along the top of the leg: corner between leg top (+z) and web inner face (-x)
        (V(X, ya + 1, zta), V(X, yb - 1, ztb), V(-1, 0, 0), V(0, 0, 1)),
    ]
    beads = []
    for p0, p1, n1, n2 in lines:
        beads.append(bead_line(p0, p1, n1, n2))
    allb = Part.makeCompound(beads)
    fused = allb.Solids[0].multiFuse(allb.Solids[1:])
    fused = fused.cut(leg).cut(pad).removeSplitter()
    print("weld volume %.0f mm3, %d solids, %.0fs" % (fused.Volume, len(fused.Solids), time.time() - T0))
    for i, ang in ((1, 0.0), (2, 120.0), (3, -120.0)):
        s = rotz(fused, ang)
        M.put("Base_CasterPad_Weld_%d" % i, s, like="Base_CasterPad_%d" % i, mat="paint_graphite", mass=0.06,
              note="fillet welds (TIG, 6 mm leg, 6061 / 4043 filler) that join the caster outrigger to the leg: along the underside of the web, "
              "up both ends of the web and along the top of the leg; ground smooth at the ends and painted with the frame", lin=0.05, ang=12)
        # weld symbol note on the pad itself
    for i in (1, 2, 3):
        n = "Base_CasterPad_%d" % i
        M.put(n, shp(n), note=IDX["parts"][n]["props"]["Note"] + "; welded to the side of the leg all round (Base_CasterPad_Weld_%d)" % i, lin=0.1)

# =============================================================== 3. levelling feet
def iso_thread(d, P, z0, z1, chamfer=True):
    """external ISO metric thread (60 deg), right hand, between z0 and z1, with chamfered ends; core included"""
    H = 0.866025 * P
    r_maj = d / 2; r_min = (d - 1.0825 * P) / 2 - 0.04
    hw_root, hw_crest = 0.375 * P, P / 16
    prof = [V(r_min - 0.35, 0, -hw_root - 0.02), V(r_min, 0, -hw_root), V(r_maj, 0, -hw_crest), V(r_maj, 0, hw_crest), V(r_min, 0, hw_root),
            V(r_min - 0.35, 0, hw_root + 0.02)]
    w = Part.makePolygon(prof + [prof[0]])
    L = z1 - z0
    hel = Part.makeLongHelix(P, L + 2 * P, r_min, 0, False)
    hel.translate(V(0, 0, z0 - P)); w.translate(V(0, 0, z0 - P))
    sw = Part.Wire(hel).makePipeShell([w], True, True)
    if sw.Volume < 0: sw.reverse()
    c = r_maj - r_min + 0.3
    env = revolve([(0, z0), (r_min - 0.3, z0), (r_maj + 0.05, z0 + c), (r_maj + 0.05, z1 - c), (r_min - 0.3, z1), (0, z1)])
    th = sw.common(env)
    core = cyl(r_min + 0.01, L, z0)
    return core.fuse(th).removeSplitter()

def foot_pad():
    """swivel levelling pad, local frame: z up, origin on the floor under the rod. Returns (pad, sole)"""
    R = 80.0
    # cast body: low dome with a raised socket boss for the ball end of the rod
    body = revolve([(0.0, 9.0), (R - 2.0, 9.0), (R, 11.0), (R, 14.0), (R - 3.0, 17.0), (46.0, 25.0), (30.0, 30.0), (24.0, 31.0),
                    (24.0, 46.0), (21.0, 48.0), (0.0, 48.0)])
    # six radial ribs on the dome
    ribs = []
    for k in range(6):
        a = math.radians(30 + 60 * k)
        rb = Part.makeBox(52.0, 6.0, 30.0, V(22.0, -3.0, 9.0))
        rb = rb.common(revolve([(0.0, 9.0), (R - 6.0, 9.0), (R - 6.0, 16.0), (46.0, 29.0), (24.0, 40.0), (0.0, 40.0)]))
        rb.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(a))
        ribs.append(rb)
    body = body.fuse(ribs).removeSplitter()
    # bore for the rod's ball end and two wrench flats on the boss
    body = body.cut(cyl(12.4, 30.0, 36.0)).cut(Part.makeSphere(12.1, V(0, 0, 36.0)))
    for sg in (-1, 1):
        body = body.cut(Part.makeBox(10, 60, 20, V(sg * 20.5 - (10 if sg < 0 else 0), -30, 30.0)))
    # three holes for anchoring screws through the rim
    for k in range(3):
        a = math.radians(60 + 120 * k)
        p = V(66.0 * math.cos(a), 66.0 * math.sin(a), 0)
        body = body.cut(Part.makeCylinder(4.5, 30, p + V(0, 0, 5))).cut(Part.makeCylinder(8.0, 10, p + V(0, 0, 13.5)))
    # rubber sole, 9 mm, with concentric grooves and a cross-hatch on its underside
    sole = revolve([(0.0, 0.0), (R - 2.5, 0.0), (R, 2.5), (R, 9.0), (0.0, 9.0)])
    grooves = [Part.makeCylinder(r + 1.6, 2.0, V(0, 0, -0.01)).cut(Part.makeCylinder(r, 2.2, V(0, 0, -0.1))) for r in (18.0, 32.0, 46.0, 60.0)]
    cuts = []
    for k in range(12):
        a = math.radians(15 * k)
        b = Part.makeBox(150.0, 2.0, 2.0, V(-75.0, -1.0, -0.01)); b.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(a)); cuts.append(b)
    # radial cuts only between r 18 and 74
    rad = Part.makeCompound(cuts).common(Part.makeCylinder(74.0, 3, V(0, 0, -0.5)).cut(Part.makeCylinder(18.0, 3, V(0, 0, -0.5))))
    sole = sole.cut(Part.makeCompound(grooves)).cut(rad)
    for k in range(3):
        a = math.radians(60 + 120 * k)
        sole = sole.cut(Part.makeCylinder(8.5, 12, V(66.0 * math.cos(a), 66.0 * math.sin(a), -1)))
    return body.removeSplitter(), sole.removeSplitter()

def do_feet(M):
    body, sole = foot_pad()
    for i in (1, 2, 3):
        rod = shp("Base_LevellingFoot_Rod_%d" % i)
        c = rod.BoundBox.Center; base = V(c.x, c.y, 0.0)
        z0, z1 = rod.BoundBox.ZMin, rod.BoundBox.ZMax
        # thread from the pad socket up into the knob, plain shank ends (ball end below, spigot in the knob)
        th = iso_thread(24.0, 3.0, 46.0, 402.0)
        ball = Part.makeSphere(12.0, V(0, 0, 36.0)).fuse(cyl(9.0, 12.0, 36.0)).fuse(cyl(10.38, 4.0, 44.0))
        top = cyl(10.0, z1 - 400.0, 400.0)
        r = th.fuse([ball, top]).removeSplitter()
        r.translate(base)
        M.put("Base_LevellingFoot_Rod_%d" % i, r, note="levelling screw M24 x 3, steel, zinc-nickel plated: rolled ISO metric thread (60 deg, "
              "right hand) from the pad socket to the knob, ball end swaged into the swivel pad", lin=0.02, ang=10)
        M.put("Base_LevellingFoot_Pad_%d" % i, place(body, App.Matrix(1, 0, 0, base.x, 0, 1, 0, base.y, 0, 0, 1, 0, 0, 0, 0, 1)),
              note="swivel levelling pad, 160 mm, cast aluminium, black: ball socket for the rod (10 deg swivel), six ribs, wrench flats, three "
              "holes to screw it down outdoors", mass=0.95, lin=0.04, ang=10)
        M.put("Base_LevellingFoot_Sole_%d" % i, place(sole, App.Matrix(1, 0, 0, base.x, 0, 1, 0, base.y, 0, 0, 1, 0, 0, 0, 0, 1)),
              note="anti-slip sole, 160 x 9 mm NBR rubber (70 Shore A), concentric and radial grooves, bonded to the pad", mass=0.17, lin=0.04, ang=10)
        print("foot", i, "%.0fs" % (time.time() - T0))

# =============================================================== 4. hub cap
def do_cap(M):
    hub = shp("Base_Hub")
    zb = hub.BoundBox.ZMin
    R = 128.0; t = 3.0
    cap = revolve([(0, zb - t), (R - 1.5, zb - t), (R, zb - t + 1.5), (R, zb), (0, zb)])
    cap.translate(V(HUB.x, HUB.y, 0))
    # embossed ring and a small drain hole
    ring = Part.makeCylinder(90.0, 0.8, V(HUB.x, HUB.y, zb - t - 0.8)).cut(Part.makeCylinder(84.0, 1.0, V(HUB.x, HUB.y, zb - t - 0.9)))
    cap = cap.fuse(ring).cut(Part.makeCylinder(3.0, 10, V(HUB.x, HUB.y, zb - 6)))
    scr = []
    for k in range(6):
        a = math.radians(-90 + 60 * k)
        p = V(HUB.x + 118.0 * math.cos(a), HUB.y + 118.0 * math.sin(a), 0)
        # countersunk hole
        cs = Part.makeCone(5.0, 2.7, 2.3, p + V(0, 0, zb - t - 0.01)).fuse(Part.makeCylinder(2.7, 10, p + V(0, 0, zb - 5)))
        cap = cap.cut(cs)
        # ISO 10642 M5 x 12 countersunk screw, hex socket
        head = Part.makeCone(4.9, 2.5, 2.4, p + V(0, 0, zb - t)).cut(Part.makeCylinder(1.6, 1.8, p + V(0, 0, zb - t - 0.1), V(0, 0, 1), 360).common(
            Part.makePolygon([p + V(1.73 * math.cos(math.radians(60 * j)), 1.73 * math.sin(math.radians(60 * j)), zb - t - 0.1) for j in range(7)]).extrude(V(0, 0, 0)) if False else Part.makeCylinder(1.6, 1.8, p + V(0, 0, zb - t - 0.1))))
        hexs = Part.Face(Part.makePolygon([p + V(1.5 * math.cos(math.radians(60 * j)), 1.5 * math.sin(math.radians(60 * j)), zb - t - 0.1) for j in range(7)])).extrude(V(0, 0, 1.6))
        head = Part.makeCone(4.9, 2.5, 2.4, p + V(0, 0, zb - t)).cut(hexs)
        shank = Part.makeCylinder(2.5, 12.0 - 2.4, p + V(0, 0, zb - t + 2.4))
        s = head.fuse(shank).removeSplitter()
        scr.append(s)
    cap = cap.removeSplitter()
    holes = [Part.makeCylinder(2.55, 12.0, V(HUB.x + 118.0 * math.cos(math.radians(-90 + 60 * k)), HUB.y + 118.0 * math.sin(math.radians(-90 + 60 * k)), zb - 0.5)) for k in range(6)]
    hub2 = hub.cut(holes).removeSplitter()
    print("  hub", hub2.isValid(), len(hub2.Solids), "removed", hub.Volume - hub2.Volume)
    M.put("Base_Hub", hub2, note=IDX["parts"]["Base_Hub"]["props"].get("Note", "") + "; six M5 tapped holes in the underside for the hub cap", lin=0.05)
    M.put("Base_HubCap", cap, like="Base_HubCollar", mat="alu_black", mass=0.30,
          note="cover under the hub: 3 mm 5052 aluminium disc, black anodised, chamfered edge, 6 x M5 countersunk screws into the six ribs of "
          "the hub pocket; closes the column socket and the cored ring pocket from below; 6 mm drain hole in the centre", lin=0.05)
    for k, s in enumerate(scr, 1):
        M.put("Scr_HubCap_%d" % k, s, like="Scr_HubCollar_1", mat="steel", mass=0.003,
              note="ISO 10642 M5 x 12 countersunk socket screw, stainless A2-70, into a tapped hole in the rib of the hub pocket", lin=0.01)

jobs = {"wheels": do_wheels, "welds": do_welds, "feet": do_feet, "cap": do_cap}
for j in (ONLY or list(jobs)):
    M = Module("base_" + j)
    jobs[j](M)
    M.save()
print("done %.0fs" % (time.time() - T0))
