"""Wiring inside the Remote Slew box: a laced harness from the cable port along the board, a cable from every terminal plug
into it, leads to the power switch, the Program button, the accessory socket and the weather probe gland, and the antenna coax."""
import json
from r3lib import *
M = Module("wire")
X = json.load(open(W + "/pcb_exits.json"))
ZR = 12.0                   # routing height between the parts and the lid
def P3(p): return tuple(float(v) for v in p)
def cable(pts, ro, rb=None):
    rb = rb or max(4.0, 2.2 * ro)
    for r in (rb, rb * 0.7, rb * 0.5, ro * 1.05):
        try:
            s = bent([P3(p) for p in pts], r, ro)
            if s.isValid() and s.Volume > 0: return s
        except Exception: pass
    raise RuntimeError("cable %s" % pts)
jackets, cores = [], {0: [], 1: [], 2: [], 3: []}
COREC = ["wire_red", "wire_black", "wire_blue", "wire_white"]
def branch(ref, ro, route):
    e, d, hz, n, p5 = X[ref]; e = V(*e); d = V(*d); e.z = hz
    pitch = 5.08 if p5 else 3.81; side = V(-d.y, d.x, 0)
    for k in range(n):                                   # cores from the wire entries to the end of the jacket
        t = (k - (n - 1) / 2) * pitch
        a = e + side * t - d * 2.0; b = e + d * 3.0 + side * (t * 0.35)
        cores[k % 4].append(cable([a, a + d * 2.5, b], 0.65 if p5 else 0.5, 1.5))
    s0 = e + d * 3.0
    jackets.append(cable([s0] + route(s0, d), ro))
TY, RT = -3.9, 4.6                     # harness lane between the J3 and J4 plugs, radius
TRUNK_X0, XD = 384.0, 199.0            # far end of the harness; x where it drops to the cable port (incoming cables end at z 44 there)
def to_trunk(s0, d):
    p1 = s0 + d * 5.0
    return [p1, V(p1.x, p1.y, ZR), V(p1.x, TY + (2.0 if p1.y > TY else -2.0), ZR)] if abs(d.y) > 0.5 or abs(p1.y - TY) > 3 else [p1, V(p1.x, p1.y, ZR), V(max(p1.x, XD + 10.0), p1.y, ZR)]
RO = {"J1": 3.0, "J3": 3.1, "J4": 3.1, "J2": 2.2, "J5": 2.5, "J6": 2.5, "J11": 2.8, "J12": 1.9, "J13": 2.5, "J14": 1.9, "J15": 1.75, "J16": 2.2, "J17": 2.5, "J18": 2.5, "J20": 2.0}
for ref, ro in RO.items(): branch(ref, ro, to_trunk)
# J9 (weather probe): crimp housing on the pin header, lead down into the harness
e9 = V(*X["J9"][0]); jackets.append(cable([(e9.x, e9.y, e9.z), (e9.x, e9.y, ZR), (e9.x, TY + (2.0 if e9.y > TY else -2.0), ZR)], 1.75, 4.0))
# the harness: from the end of the incoming cables under the clamp, down to the routing height, along the middle of the board
trunk = cable([(XD, 0, 43.5), (XD, 0, 30.0), (XD, TY, 24.0), (XD, TY, ZR), (TRUNK_X0, TY, ZR)], RT, 10.0)
# leads out of the harness to the parts on the walls
def lead(pts, ro): jackets.append(cable(pts, ro, 4.5))
lead([(212.0, TY, ZR), (212.0, 27.0, ZR), (212.0, 27.0, 30.9), (198.0, 27.0, 30.9), (198.0, 36.0, 30.9)], 2.2)              # power switch (J2)
lead([(222.25, TY, ZR), (222.25, 48.5, ZR), (222.25, 48.5, 30.85), (222.25, 54.6, 30.85)], 1.75)                             # Program button (J15)
lead([(280.0, TY, ZR), (280.0, 48.5, ZR), (280.0, 48.5, 30.9), (280.0, 54.6, 30.9)], 1.9)                                    # accessory socket (J12)
lead([(TRUNK_X0, TY, ZR), (390.0, TY, ZR), (390.0, -40.0, ZR), (390.0, -40.0, 30.9), (396.5, -40.0, 30.9)], 1.75)              # weather probe gland (J9)
# antenna: U.FL plug on the ESP32 module, 1.13 mm coax past the end of the board to the RP-SMA bulkhead jack
u = V(*X["ufl"]); ufl = Part.makeCylinder(1.05, 2.0, u + V(0, 0, -2.0), V(0, 0, 1)).fuse(Part.makeBox(3.0, 4.0, 1.2, u + V(-1.5, -4.0, -2.0)))
coax = cable([(u.x, u.y - 3.0, u.z - 1.4), (u.x, u.y - 3.0, 25.0), (378.0, u.y - 3.0, 25.0), (378.0, 40.0, 25.0), (378.0, 40.0, 30.5), (386.5, 40.0, 30.5)], 0.6, 3.0)
# cable ties on the harness every 40 mm, heads to the side
ties = []
for x in range(int(XD) + 30, int(TRUNK_X0) - 8, 40):
    ring = Part.makeCylinder(RT + 1.0, 2.6, V(x, TY, ZR), V(1, 0, 0)).cut(Part.makeCylinder(RT, 3.0, V(x - 0.2, TY, ZR), V(1, 0, 0)))
    ties.append(ring.fuse(Part.makeBox(2.6, 3.0, 4.2, V(x, TY - RT - 3.8, ZR - 2.1))).removeSplitter())
L = "Ctl_PCB"
M.put("Ctl_Harness", trunk, like=L, mat="braid_sleeve", mass=0.090, note="laced wiring harness in braided sleeving, from the cable port along the middle of the board; every terminal plug has its own lead into it")
M.put("Ctl_Leads", Part.makeCompound(jackets), like=L, mat="cable_pur", mass=0.060, note="multi-core leads of the terminal plugs (motor and supply leads 2 x / 4 x 0.75 mm2, signal leads 0.14 to 0.25 mm2), the power switch, Program button, accessory socket and weather probe leads")
for k, l in cores.items(): M.put("Ctl_Lead_Cores_%d" % (k + 1), Part.makeCompound(l), like=L, mat=COREC[k], mass=0.002, note="coloured cores between the plug and the end of the lead's jacket, with ferrules")
M.put("Ctl_Harness_Ties", Part.makeCompound(ties), like=L, mat="delrin_black", mass=0.004, note="cable ties, black PA 6.6, UV stable")
M.put("Ctl_Antenna_Coax", Part.makeCompound([coax, ufl]), like=L, mat="wire_black", mass=0.003, note="U.FL to RP-SMA lead, 1.13 mm coax, 200 mm")
M.save()
