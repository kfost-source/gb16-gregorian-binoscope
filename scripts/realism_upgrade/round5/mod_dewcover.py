"""Dew protection for the eyepieces in the pier accessory tray: a moulded rubber cap on each of the 12 eyepieces, and a
two-piece dew hood over the tray (lid-over-rim fit, split at az 57 deg so each piece slides off past the column)."""
from r3lib import *
M = Module("dewcover")
CX, CY = 0.0, -330.0
ZF, ZR = 521.0, 530.0          # tray floor and rim top
# ---------------------------------------------------------------- rubber caps
names = sorted(set(n[:-len("_EyeCup")] for n in IDX["parts"] if n.startswith("Tray_Eyepiece_") and n.endswith("_EyeCup")))
caps = []
for base in names:
    e = shp(base + "_EyeCup"); bb = e.BoundBox
    cx, cy = (bb.XMin + bb.XMax) / 2, (bb.YMin + bb.YMax) / 2
    R = max(bb.XLength, bb.YLength) / 2
    zt = bb.ZMax; skirt = min(8.0, bb.ZLength - 0.3)
    ri, ro = R + 0.25, R + 1.45            # slim: the pier top flange (r 150) passes the inner caps when the column goes down
    prof = [(0, zt + 1.8), (ro - 1.0, zt + 1.8), (ro, zt + 0.8), (ro, zt - skirt), (ri, zt - skirt), (ri, zt), (0, zt)]
    c = revolve(prof)
    # moulded grip flutes round the top edge
    for k in range(24):
        a = 2 * math.pi * k / 24
        c = c.cut(Part.makeCylinder(0.55, 4.0, V((ro + 0.25) * math.cos(a), (ro + 0.25) * math.sin(a), zt - 2.0), V(0, 0, 1)))
    # shallow raised ring on the top face
    c = c.fuse(revolve([(R * 0.55, zt + 1.8), (R * 0.62, zt + 1.8), (R * 0.62, zt + 2.3), (R * 0.55, zt + 2.3)])).removeSplitter()
    c = c.translated(V(cx, cy, 0))
    fl = base.replace("Tray_Eyepiece_", "")
    vol = c.Volume
    M.put(base + "_DustCap", c, like=base + "_EyeCup", mat="rubber", mass=round(vol * 1.15e-6, 4),
          note="rubber dust cap over the eye cup of the %s eyepiece (moulded EPDM, push-on, 1.2 mm wall, %d mm skirt): keeps dew and dust off the eye lens while the eyepiece waits in the tray" % (fl.replace("_", " "), round(skirt)))
    caps.append((base, cx, cy, R + 1.45, zt + 2.3))
print("caps", len(caps), "highest cap top %.2f, outermost r %.2f" % (max(c[4] for c in caps), max(math.hypot(c[1] - CX, c[2] - CY) + c[3] for c in caps)))
# ---------------------------------------------------------------- dew hood
T = 2.5
ZT = 616.5                      # top surface
RI, RO = 140.0, 216.0           # inner face (towards the column), outer face of the skirt
def arc(c, r, a0, a1):
    a0, a1 = math.radians(a0), math.radians(a1); am = (a0 + a1) / 2
    p = lambda a: V(c[0] + r * math.cos(a), 0, c[1] + r * math.sin(a))
    return Part.Arc(p(a0), p(am), p(a1)).toShape()
def L(p, q): return Part.makeLine(V(p[0], 0, p[1]), V(q[0], 0, q[1]))
Ro_f, Ri_f = 16.0, 14.0         # outer / inner top fillets (outside faces)
ZS = 523.0                      # bottom of the skirt (7 mm over the tray rim)
ZL = 533.0                      # ledge underside rests on the rim top 530 -> ledge 530..533
RIT = 152.5                     # inner edge of the top: open towards the column, so the pier top flange (r 150) can pass when lowered
ed = [
    L((RO - T, ZS), (RO, ZS)),
    L((RO, ZS), (RO, ZT - Ro_f)),
    arc((RO - Ro_f, ZT - Ro_f), Ro_f, 0, 90),
    L((RO - Ro_f, ZT), (RIT + T / 2, ZT)),
    arc((RIT + T / 2, ZT - T / 2), T / 2, 90, 270),
    L((RIT + T / 2, ZT - T), (RO - Ro_f, ZT - T)),
    arc((RO - Ro_f, ZT - Ro_f), Ro_f - T, 90, 0),
    L((RO - T, ZT - Ro_f), (RO - T, ZL)),
    L((RO - T, ZL), (204.0, ZL)),
    L((204.0, ZL), (204.0, ZR)),
    L((204.0, ZR), (RO - T, ZR)),
    L((RO - T, ZR), (RO - T, ZS)),
]
prof = Part.Face(Part.Wire(Part.__sortEdges__(ed)))
def piece(a0, a1):
    s = prof.revolve(V(0, 0, 0), V(0, 0, 1), a1 - a0).rotate(V(), V(0, 0, 1), a0)
    return s.translated(V(CX, CY, 0))
A0, AS, A1 = -46.0, 57.0, 188.5     # B ends short of the pier bonding stud (az 190) that comes down with the column
GAP = 0.25                      # half the joint gap at the split, deg
pieces = {"A": (A0, AS - GAP), "B": (AS + GAP, A1)}
trim_prof = Part.Face(Part.Wire(Part.__sortEdges__([L((RO, 526.0), (RO + 0.6, 526.0)), L((RO + 0.6, 526.0), (RO + 0.6, 530.0)),
                                                     L((RO + 0.6, 530.0), (RO, 530.0)), L((RO, 530.0), (RO, 526.0))])))
for k, (a0, a1) in pieces.items():
    s = piece(a0, a1)
    try:
        ends = [e for e in s.Edges if e.Curve.TypeId == "Part::GeomLine" and e.BoundBox.ZMin > ZT - 0.01]
        s = s.makeFillet(1.2, ends)
    except Exception as ex: print("fillet", k, ex)
    am = math.radians((a0 + a1) / 2)
    side = "front-right" if k == "A" else "left"
    M.put("Pier_DewHood_%s" % k, s, like="Pier_AccessoryTray", mat="abs_dark", mass=round(s.Volume * 1.05e-6, 3),
          note="dew hood, %s piece (%.0f deg arc): moulded 2.5 mm black ABS with a needle-felt lining, fits over the tray rim like a lid and is open on the column side (the pier top passes it when the column is lowered); "
               "the plastic shell stays near air temperature, so the eyepieces under it do not radiate to the sky and stay above the dew point. "
               "The two pieces meet at az 57 deg on two 6 mm magnets and each slides off sideways past the column (rear 125 deg left open for the bubble level, bonding stud and cables)" % (side, a1 - a0))
    tr = trim_prof.revolve(V(0, 0, 0), V(0, 0, 1), a1 - a0 - 2.0).rotate(V(), V(0, 0, 1), a0 + 1.0).translated(V(CX, CY, 0))
    M.put("Pier_DewHood_%s_Trim" % k, tr, like="Pier_AccessoryTray", mat="copper_anod", mass=round(tr.Volume * 2.7e-6, 4),
          note="copper-anodised aluminium trim band round the foot of the dew hood (matches the eyepiece accents)")
    # arched lift handle on top, tangential, at mid-arc
    rh = 178.0
    path = Part.Arc(V(-24, 0, 0), V(0, 0, 13), V(24, 0, 0)).toShape()
    circ = Part.Wire(Part.makeCircle(3.5, V(-24, 0, 0), path.tangentAt(path.FirstParameter)))
    h = Part.Wire(path).makePipeShell([circ], True, True)
    feet = [Part.makeCylinder(6.0, 2.0, V(x, 0, -1.6), V(0, 0, 1)) for x in (-23.0, 23.0)]
    h = h.fuse(feet).removeSplitter()
    Mh = App.Matrix(); Mh.rotateZ(am + math.pi / 2); Mh.move(V(CX + rh * math.cos(am), CY + rh * math.sin(am), ZT + 0.4))
    h = place(h, Mh)
    M.put("Pier_DewHood_%s_Handle" % k, h, like="Pier_AccessoryTray", mat="copper_anod", mass=round(h.Volume * 2.7e-6, 4),
          note="arched lift handle, 7 mm copper-anodised aluminium, two M4 screws from inside")
M.save()
