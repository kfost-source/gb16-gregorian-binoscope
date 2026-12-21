"""Weather probe: BME280 in a stainless probe with a sintered PTFE filter cap, in a small multi-plate radiation shield hung
under the cross-beam (in the style of the compact louvred shields used on weather stations)."""
from r3lib import *
M = Module("probe")
CX, CY = 458.0, -40.0                      # centre under the beam (beam floor at z 60)
Zb = 60.0
def at(s, z=0.0): return s.translated(V(CX, CY, z))
def rev(pts): return revolve(pts)
RODS = [(26.0 * math.cos(math.radians(a)), 26.0 * math.sin(math.radians(a))) for a in (90, 210, 330)]
def plate(z0):
    top = [(19.0, 3.5), (26.0, 0.8), (30.5, 0.8), (38.0, -5.6)]; bot = [(38.0, -7.0), (30.5, -0.6), (26.0, -0.6), (19.0, 2.1)]
    s = rev([(r, z) for r, z in top + bot])
    s = s.fuse([Part.makeCylinder(4.0, 2.8, V(x, y, -0.6), V(0, 0, 1)) for x, y in RODS]).removeSplitter()
    return s.cut([Part.makeCylinder(2.2, 9, V(x, y, -4), V(0, 0, 1)) for x, y in RODS]).translated(V(0, 0, z0))
ZC = 44.0
cap = rev([(0, 2.5), (30.5, 2.5), (38.0, -5.6), (38.0, -7.0), (30.5, 1.1), (0, 1.1)]).cut([Part.makeCylinder(2.2, 9, V(x, y, -4), V(0, 0, 1)) for x, y in RODS]).translated(V(0, 0, ZC))
try: cap = cap.makeFillet(0.6, [e for e in cap.Edges if e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - 38.0) < 0.01])
except Exception as ex: print("cap fillet", ex)
ZP = [35.5, 27.0, 18.5, 10.0]
plates = [plate(z) for z in ZP]
for k, p in enumerate(plates):
    try: plates[k] = p.makeFillet(0.5, [e for e in p.Edges if e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - 38.0) < 0.01])
    except Exception: pass
ZB = 1.5
base = plate(ZB)
hub = rev([(6.1, ZB - 3.0), (9.0, ZB - 3.0), (9.0, ZB + 3.0), (6.1, ZB + 3.0)])
arms = [Part.makeBox(16.0, 3.0, 2.2, V(7.0, -1.5, ZB - 0.6)).rotate(V(), V(0, 0, 1), a) for a in (30, 150, 270)]
base = base.fuse([hub] + arms).removeSplitter().cut(Part.makeCylinder(1.3, 20, V(0, 0, ZB), V(1, 0, 0)).rotate(V(), V(0, 0, 1), 90))
spac = [Part.makeCylinder(3.5, z1 - z0, V(x, y, z0), V(0, 0, 1)).cut(Part.makeCylinder(2.2, 30, V(x, y, z0 - 1), V(0, 0, 1)))
        for (x, y) in RODS for z0, z1 in [(ZC + 2.5, 57.0)] + [(ZP[i] + 2.2, (ZP[i - 1] - 0.6) if i else ZC + 1.1) for i in range(4)] + [(ZB + 2.2, ZP[3] - 0.6)]]
rods = [Part.makeCylinder(2.0, 59.5 - (ZB - 0.6 - 2.5), V(x, y, ZB - 0.6 - 2.5), V(0, 0, 1)) for x, y in RODS]
nuts = []
for x, y in RODS:
    n = Part.makePolygon([V(x + 3.6 * math.cos(math.radians(60 * k)), y + 3.6 * math.sin(math.radians(60 * k)), 0) for k in range(7)])
    nut = Part.Face(n).extrude(V(0, 0, 3.2)).translated(V(0, 0, ZB - 0.65 - 3.2)).fuse(Part.makeSphere(3.1, V(x, y, ZB - 0.6 - 3.2))).removeSplitter()
    nuts.append(nut.common(Part.makeBox(20, 20, 9, V(x - 10, y - 10, ZB - 0.6 - 6.6))))
mount = Part.Face(Part.Wire(Part.makeCircle(36.0, V(), V(0, 0, 1)))).extrude(V(0, 0, 3.0)).translated(V(0, 0, 57.0))
mount = mount.cut([Part.makeCylinder(2.2, 10, V(x, y, 55), V(0, 0, 1)) for x, y in RODS] + [Part.makeCylinder(2.25, 10, V(sx * 14.0, 0, 55), V(0, 0, 1)) for sx in (-1, 1)]
                  + [Part.makeCylinder(10.0, 10, V(0, 0, 55), V(0, 0, 1))])
try: mount = mount.makeChamfer(0.6, [e for e in mount.Edges if e.BoundBox.ZMax < 57.01 and e.Curve.TypeId == "Part::GeomCircle" and e.Curve.Radius > 30])
except Exception: pass
# probe: stainless body, sintered PTFE filter cap at the top, held in the hub of the base plate
body = rev([(0, -6.0), (5.4, -6.0), (6.0, -5.4), (6.0, 21.0), (5.6, 21.0), (5.6, 22.5), (0, 22.5)])
body = body.fuse(rev([(0, -13.0), (3.6, -13.0), (4.2, -12.0), (4.2, -6.0), (0, -6.0)])).removeSplitter()        # strain relief
cap_f = rev([(0, 22.5), (5.9, 22.5), (5.9, 33.0), (5.3, 34.2), (0, 34.2)])
for k in range(4): cap_f = cap_f.cut(Part.makeBox(0.6, 14, 0.5, V(-0.3, -7, 24.5 + k * 2.2)).rotate(V(), V(0, 0, 1), 0))
clamp = Part.makeCylinder(1.2, 6.0, V(6.2, 0, ZB), V(1, 0, 0)).fuse(Part.makeCylinder(2.4, 1.6, V(9.0, 0, ZB), V(1, 0, 0))).rotate(V(), V(0, 0, 1), 90)
B = "Ctl_WeatherProbe"
M.put("Ctl_WeatherProbe", at(body), mat="stainless" if "stainless" in open(W + "/fc_mat.py").read() else "steel", mass=0.030,
      note="weather probe: BME280 (I2C 0x76) on a small board inside a 12 mm stainless tube, sealed, with strain relief; held in the hub of the shield base by a thumb screw [HUMAN part choice: catalogue BME280 probe of this form]")
M.put("Ctl_WeatherProbe_Membrane", at(cap_f), mat="ptfe_white", mass=0.002, note="sintered PTFE filter cap (lets air and water vapour through, keeps out water and dust) over the sensor")
M.put("Ctl_WeatherShield_Cap", at(cap), like=B, mat="asa_white", mass=0.025, note="top cap of the radiation shield, UV-stable white ASA, 76 mm")
M.put("Ctl_WeatherShield_Plates", Part.makeCompound([at(p) for p in plates]), like=B, mat="asa_white", mass=0.060, note="four louvred plates of the radiation shield, 76 mm, 8.5 mm apart: shade the sensor from sky and ground radiation, let air through")
M.put("Ctl_WeatherShield_Base", at(base), like=B, mat="asa_white", mass=0.020, note="bottom plate with the hub that holds the probe")
M.put("Ctl_WeatherShield_Spacers", Part.makeCompound([at(s) for s in spac]), like=B, mat="asa_white", mass=0.010, note="spacers between the plates")
M.put("Ctl_WeatherShield_Rods", Part.makeCompound([at(r) for r in rods] + [at(n) for n in nuts]), like=B, mat="steel", mass=0.020, note="three M4 stainless rods with cap nuts, threaded into the mounting plate")
M.put("Ctl_WeatherShield_Mount", at(mount), like=B, mat="steel", mass=0.030, note="stainless mounting plate, 72 mm, two M4 countersunk screws into rivet nuts in the floor of the cross-beam")
M.put("Ctl_WeatherShield_ClampScrew", at(clamp), like=B, mat="delrin_black", mass=0.001, note="thumb screw of the probe hub")
for i, sx in enumerate((-1, 1), 1):
    s = Part.makeCone(4.0, 2.2, 1.8, V(CX + sx * 14.0, CY, 57.0), V(0, 0, 1)).fuse(Part.makeCylinder(2.0, 8.0, V(CX + sx * 14.0, CY, 58.0), V(0, 0, 1)))
    M.put("Scr_WeatherShield_%d" % i, s.cut(Part.makeBox(0.8, 5, 1.0, V(CX + sx * 14.0 - 0.4, CY - 2.5, 56.9))), like="Scr_CtlBox_5", mat="steel", mass=0.002, note="ISO 10642 M4 x 10, A2, into a rivet nut in the beam floor")
# lead: out of the bottom of the probe, a drip loop, up to the gland in the end wall of the box
cab = bent([(CX, CY, ZB - 15.0), (CX, CY, -18.0), (416.5, CY, -18.0), (416.5, CY, 30.9), (413.5, CY, 30.9)], 6.0, 1.75)
M.put("Cbl_WeatherProbe", cab, mat="cable_pur", mass=0.010, note="lead of the weather probe, 4 x 0.14 mm2 screened PUR, 3.5 mm: drip loop under the shield, then up into the gland")
M.save()
