"""Plate-solving camera on the outer side of the left front ring (tube frame = OTA_Origin, mm; +z is where the telescope points).
Raspberry Pi Global Shutter Camera (IMX296, C/CS mount) + Computar M2514-MP2 25 mm f/1.4 + rubber hood; Raspberry Pi 5 in its
official case; Pololu D36V50F5 24 V -> 5 V in a Hammond 1551G box; one machined bracket. The two balance bars are thinned so the
tube's centre of gravity stays on the altitude axis. Run: GB_EXT=ext5 freecadcmd mod_psc.py"""
from r3lib import *
import json
M = Module("psc")
LIKE = "Tube_FrontRing_L"
RC = (235.0, 0.0); RR = 250.033                     # front ring outside, about the left tube's axis
CX, CY = 518.0, 30.0                                # camera optical axis
AS = {"Assembly": "Plate_Solver"}
def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def zc(r, z0, z1, x=CX, y=CY): return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))
def xc(r, x0, x1, y, z): return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))
def yc(r, y0, y1, x, z): return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))
def ann(ro, ri, z0, z1, x=CX, y=CY): return zc(ro, z0, z1, x, y).cut(zc(ri, z0 - 1, z1 + 1, x, y))
def yz_plate(y0, y1, z0, z1, x0, t, r):
    """rounded plate in the y-z plane, x0..x0+t"""
    f = Part.Face(rounded_rect_wire(y1 - y0, z1 - z0, r)); s = f.extrude(V(0, 0, t))
    return place(s, App.Matrix(0, 0, 1, x0, 1, 0, 0, (y0 + y1) / 2, 0, 1, 0, (z0 + z1) / 2, 0, 0, 0, 1))
def knurl(s, r, z0, z1, n=48, rc=0.45):
    for k in range(n):
        a = 2 * math.pi * k / n
        s = s.cut(zc(rc, z0 - 1, z1 + 1, CX + r * math.cos(a), CY + r * math.sin(a)))
    return s
def hexprism(af, z0, z1, x, y):
    R = af / math.sqrt(3); pts = [(x + R * math.cos(math.radians(30 + 60 * k)), y + R * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    return poly_face(pts, z0).extrude(V(0, 0, z1 - z0))
def fil_all(s, r, tag):
    return try_steps(s, lambda q: q.Edges, [r, r * 0.6, r * 0.3], tag)
ALU, ABS, RUB, STL = 2.70e-6, 1.05e-6, 1.20e-6, 7.9e-6
parts = {}
def put(name, s, mat, mass, note, **kw):
    M.put(name, s, like=LIKE, mat=mat, mass=round(mass, 5), note=note, extra=dict(AS, **kw.pop("extra", {})), **kw)
    parts[name] = (s, mass)

# ---------------------------------------------------------------- bracket (one machined part, 6061-T6, black anodised)
sad = box(468, 491, -40, 40, 1084, 1120).cut(zc(RR + 0.05, 1080, 1124, *RC))
plate = yz_plate(-82, 60, 1008, 1126, 491, 4.0, 8.0)
camp = box(494, 540, 8, 52, 1050, 1056)
try: camp = camp.makeFillet(5.0, [e for e in camp.Edges if e.BoundBox.ZLength > 5 and e.BoundBox.XMin > 530])
except Exception as ex: print("camp fillet", ex)
gus = place(Part.Face(Part.makePolygon([V(495, 49.5, 1056), V(525, 49.5, 1056), V(495, 49.5, 1086), V(495, 49.5, 1056)])).extrude(V(0, 2.5, 0)), App.Matrix())
br = fuse([sad, plate, camp, gus])
SCR = [(-2.85, 1090.0), (-2.85, 1112.0)]
for y, z in SCR: br = br.cut(xc(2.75, 465, 500, y, z))
for dx, dy in ((-15, -15), (15, -15), (-15, 15), (15, 15)): br = br.cut(zc(1.45, 1049, 1057, CX + dx, CY + dy))   # M2.5 tapped (drawn as the tap drill)
put("PSC_Bracket", br, "alu_black", br.Volume * ALU,
    "plate-solving camera bracket: one 6061-T6 part, black anodised; saddle bored to the front ring's 500 mm, two M5 x 20 screws into tapped holes in the ring; "
    "6 mm camera shelf with gusset (camera tilt under its own weight < 10 arcsec, calculated); carries the camera, the Raspberry Pi 5 and the converter box")
for i, (y, z) in enumerate(SCR):
    s = xc(2.5, 475, 495, y, z).fuse(xc(4.25, 495, 500, y, z)).cut(Part.makeBox(5, 4, 4, V(497.6, y - 2, z - 2)).common(xc(2.0, 497, 501, y, z)))
    put("Scr_PSC_Bracket_%d" % (i + 1), s, "steel", 0.0045, "ISO 4762 M5 x 20, A2-70, bracket into the front ring (tapped M5, 10 mm deep)",
        extra={"StandardPart": "ISO 4762 - M5 x 20 - A2-70"})
for i, (dx, dy) in enumerate(((-15, -15), (15, -15), (-15, 15), (15, 15))):
    x, y = CX + dx, CY + dy
    st = zc(2.5, 1056, 1062, x, y).cut(zc(1.35, 1055, 1063, x, y))
    put("PSC_Standoff_%d" % (i + 1), st, "alu_natural", st.Volume * ALU, "M2.5 x 6 aluminium spacer between the shelf and the camera board")
    sc = zc(1.25, 1050.5, 1063.6, x, y).fuse(zc(2.25, 1063.6, 1065.4, x, y))
    put("Scr_PSC_Camera_%d" % (i + 1), sc, "steel", 0.0006, "ISO 7380 M2.5 x 12 button head, A2, through the camera board into the shelf (thread locker)",
        extra={"StandardPart": "ISO 7380 - M2.5 x 12 - A2-70"})

# ---------------------------------------------------------------- Raspberry Pi Global Shutter Camera (SC0926)
pcb = box(CX - 19, CX + 19, CY - 19, CY + 19, 1062, 1063.6)
for dx, dy in ((-15, -15), (15, -15), (-15, 15), (15, 15)): pcb = pcb.cut(zc(1.4, 1061, 1065, CX + dx, CY + dy))
put("PSC_Camera_Board", pcb, "pcb_green", 0.006, "Raspberry Pi Global Shutter Camera (SC0926): 38 x 38 mm board, Sony IMX296LQR-C, 1456 x 1088, 3.45 um, global shutter; "
    "open-source libcamera driver on the Pi 5; holes 30 x 30 mm, M2.5")
rear = box(CX - 10, CX + 10, CY - 18, CY - 13, 1059.2, 1062).fuse(box(CX - 6, CX + 6, CY - 5, CY + 7, 1061, 1062))
put("PSC_Camera_Connector", rear, "ic_black", 0.002, "15-way FPC camera connector and parts on the back of the camera board")
mnt = zc(17.0, 1063.6, 1066.0).fuse(zc(15.0, 1066.0, 1079.8)).cut(zc(12.75, 1064.4, 1081))
mnt = mnt.cut(zc(6.0, 1063.0, 1065.0))
put("PSC_Camera_Mount", mnt, "alu_black", 0.020, "the camera's CS lens mount (aluminium) with its back-focus adjustment; tripod screw not used")
fr = ann(18.0, 15.05, 1069.0, 1075.0); fr = knurl(fr, 18.0, 1069, 1075, 40, 0.5)
put("PSC_Camera_FocusRing", fr, "alu_black", 0.005, "back-focus adjustment ring, locked by its screw once the stars are sharp")
flt = zc(6.0, 1064.6, 1065.4)
put("PSC_Camera_Filter", flt, "lens_coated", 0.0005, "IR-cut window over the sensor")
csc = ann(15.0, 12.75, 1079.8, 1084.8)
put("PSC_Camera_CSC", csc, "alu_black", 0.007, "C-CS adapter ring, 5 mm, supplied with the camera: makes the CS mount a C mount for the lens")

# ---------------------------------------------------------------- Computar M2514-MP2, 25 mm f/1.4, C mount, 33.5 x 36 mm, 71.2 g
Z0 = 1084.8
core = zc(12.6, Z0 - 4, Z0).fuse(zc(15.0, Z0, Z0 + 32)).fuse(zc(15.5, Z0 + 16, Z0 + 18)).fuse(zc(16.75, Z0 + 32, Z0 + 36))
core = core.cut(zc(8.9, Z0 + 24, Z0 + 37)).cut(zc(15.25, Z0 + 33, Z0 + 37)).cut(zc(10.5, Z0 - 5, Z0 + 2))
put("PSC_Lens_Body", core, "alu_black", 0.036, "Computar M2514-MP2 lens, 25 mm f/1.4, C mount (2/3 inch): field 11.5 x 8.6 deg on the IMX296, 28.5 arcsec per pixel; "
    "M30.5 x 0.5 filter thread; body 33.5 mm x 36 mm, 71.2 g in all")
ir = knurl(ann(16.75, 15.05, Z0 + 6, Z0 + 16), 16.75, Z0 + 6, Z0 + 16, 44, 0.5)
put("PSC_Lens_IrisRing", ir, "alu_black_matte", 0.012, "iris ring, set fully open (f/1.4) and locked")
fo = knurl(ann(16.75, 15.05, Z0 + 18, Z0 + 32), 16.75, Z0 + 18, Z0 + 32, 44, 0.5)
put("PSC_Lens_FocusRing", fo, "alu_black_matte", 0.018, "focus ring, set to infinity and locked: nothing moves between camera and telescope")
gl = zc(8.9, Z0 + 24, Z0 + 33)
put("PSC_Lens_Glass", gl, "lens_coated", 0.004, "front element, 17.8 mm clear")
ls = Part.Shape()
lsl = []
for z in (Z0 + 11, Z0 + 25):
    lsl.append(yc(1.6, CY + 16.75, CY + 19.5, CX, z).fuse(yc(3.0, CY + 19.5, CY + 22.5, CX, z)))
ls = fuse(lsl)
put("PSC_Lens_LockScrews", ls, "chrome", 0.0012, "the lens's two lock screws (iris and focus)")
hood = revolve([(15.2, Z0 + 33.1), (15.2, Z0 + 36), (16.6, Z0 + 36), (21.5, Z0 + 58), (20.0, Z0 + 58), (15.0, Z0 + 37.2), (13.8, Z0 + 37.2), (13.8, Z0 + 33.1)]).translated(V(CX, CY, 0))
put("PSC_LensHood", hood, "rubber", hood.Volume * RUB, "screw-in rubber lens hood, 30.5 mm thread: keeps dew and stray light off the front lens; clear of the 11.5 x 8.6 deg field")

# ---------------------------------------------------------------- Raspberry Pi 5 in the official case (98.5 x 70.3 x 33 mm)
PX0, PX1, PY0, PY1, PZ0, PZ1 = 495.0, 528.0, -78.0, -7.7, 1027.0, 1125.5
outer = yz_plate(PY0, PY1, PZ0, PZ1, PX0, PX1 - PX0, 7.0)
outer = fil_all(outer, 2.5, "case")
cav = yz_plate(PY0 + 1.8, PY1 - 1.8, PZ0 + 1.8, PZ1 - 1.8, PX0 + 1.8, PX1 - PX0 - 3.6, 5.2)
shell = outer.cut(cav)
# Pi 5 board: 85 x 56, ports on the low-z end, USB-C and HDMI on the +y edge
BY0, BY1, BZ0, BZ1, BX = -70.85, -14.85, 1029.0, 1114.0, 500.0
ports = []
for yc_, w, h in ((-61.85, 13.2, 15.6), (-43.85, 13.2, 15.6), (-25.1, 16.0, 13.5)):
    ports.append(box(BX + 1.6, BX + 1.6 + h, yc_ - w / 2, yc_ + w / 2, PZ0 + 0.3, PZ0 + 21))
usbc = box(BX + 1.6, BX + 4.8, -16.0, -9.6, 1098.3, 1107.3)
hdmi = [box(BX + 1.6, BX + 5.2, -16.5, -9.6, z - 3.25, z + 3.25) for z in (1088.2, 1074.8)]
holes = [box(p.BoundBox.XMin - 0.4, p.BoundBox.XMax + 0.4, p.BoundBox.YMin - 0.4, p.BoundBox.YMax + 0.4, PZ0 - 1, PZ0 + 3) for p in ports]
holes += [box(BX + 0.9, BX + 5.6, -11, -6, 1097.8, 1107.8)] + [box(BX + 0.9, BX + 6.0, -11, -6, z - 3.8, z + 3.8) for z in (1088.2, 1074.8)]
holes += [box(510, 526, -11, -6, 1057.5, 1060.5)]                         # slot cut for the camera ribbon
for h in holes: shell = shell.cut(h)
bosses = [xc(3.0, PX0 + 1.0, BX, y, z) for y in (-67.35, -18.35) for z in (1110.5, 1052.5)]
shell = fuse([shell] + bosses)
for b in bosses: shell = shell.cut(xc(1.3, PX0 - 1, BX + 1, b.BoundBox.Center.y, b.BoundBox.Center.z))
base = shell.common(box(PX0 - 1, 515.0, PY0 - 1, PY1 + 1, PZ0 - 1, PZ1 + 1))
lid = shell.common(box(515.0, PX1 + 1, PY0 - 1, PY1 + 1, PZ0 - 1, PZ1 + 1))
put("PSC_Pi_CaseBase", base, "abs_dark", 0.040, "Raspberry Pi Case for Raspberry Pi 5 (official, black), base; four M2.5 x 16 screws through the Pi's holes and the base into the bracket; "
    "slot cut in its side for the camera ribbon")
put("PSC_Pi_CaseLid", lid, "plastic_grey", 0.026, "Raspberry Pi Case for Raspberry Pi 5, lid with its built-in fan (fan not drawn)")
board = box(BX, BX + 1.6, BY0, BY1, BZ0, BZ1)
for y in (-67.35, -18.35):
    for z in (1110.5, 1052.5): board = board.cut(xc(1.35, BX - 1, BX + 3, y, z))
chips = fuse([box(BX + 1.6, BX + 3.2, -52, -37, 1068, 1083), box(BX + 1.6, BX + 2.6, -36, -26, 1060, 1070), box(BX + 1.6, BX + 2.8, -62, -52, 1088, 1098)])
put("PSC_Pi_Board", board.fuse(chips), "pcb_green", 0.030, "Raspberry Pi 5, 4 GB: runs the open-source solver (ASTAP, G05 star database) on each picture and sends the result to the mount over Wi-Fi")
put("PSC_Pi_Ports", fuse(ports + [usbc] + hdmi), "chrome", 0.016, "USB, Ethernet, USB-C (5 V in) and micro-HDMI sockets of the Pi 5")

# ---------------------------------------------------------------- camera ribbon (Pi 5 camera cable, 22-to-15 way, 200 mm; drawn where it shows)
rib = box(510, 526, -12, CY - 15, 1058.85, 1059.15)
put("PSC_Cbl_Ribbon", rib, "polyimide", 0.002, "Raspberry Pi 5 camera cable, 22-way to 15-way, 200 mm: camera to the Pi's CAM connector through the slot in the case; the spare length is folded inside the case")

# ---------------------------------------------------------------- 24 V -> 5 V converter box (Hammond 1551G, 50 x 35 x 20 mm, black ABS)
BXo = box(495, 515, 2, 52, 1013, 1048)
try: BXo = BXo.makeFillet(2.0, [e for e in BXo.Edges if e.BoundBox.XLength > 15])
except Exception as ex: print("box fillet", ex)
cv = box(497, 513, 4, 50, 1015, 1046)
cbx = BXo.cut(cv).cut(yc(2.45, 0, 6, 503.5, 1035)).cut(zc(2.45, 1010, 1018, 505, 27))
put("PSC_ConvBox_Base", cbx.common(box(494, 513, 0, 54, 1011, 1050)), "abs_dark", 0.016, "Hammond 1551G box, 50 x 35 x 20 mm, black ABS: holds the 24 V to 5 V converter; two M3 screws into the bracket (not drawn)")
put("PSC_ConvBox_Lid", cbx.common(box(513, 516, 0, 54, 1011, 1050)), "abs_dark", 0.005, "Hammond 1551G lid")
pol = box(497.0, 498.6, 14, 39.4, 1018, 1043.4).fuse(box(498.6, 506.5, 20, 33, 1024, 1037))
put("PSC_Converter", pol, "pcb_green", 0.007, "Pololu D36V50F5, 5 V 5.5 A step-down regulator (25.4 x 25.4 x 9.5 mm, 7 g), fed with 24 V from the tube junction box: "
    "the 5 V lead to the Pi is 0.2 m, so the Pi 5's peak current (up to 5 A) drops under 0.1 V")

# ---------------------------------------------------------------- leads
plug = box(500.5, 507, -7.7, 1.0, 1097.3, 1108.3)
put("PSC_Cbl_5V_Plug", plug, "cable_pur", 0.004, "right-angle USB-C plug of the 5 V lead")
c5 = bent([(503.5, -3.35, 1097.3), (503.5, -3.35, 1035.0), (503.5, 4.0, 1035.0)], 3.0, 2.0)
put("PSC_Cbl_5V", c5, "cable_pur", c5.Volume * 1.4e-6, "5 V lead, 2 x 0.75 mm2, converter to the Pi's USB-C socket (Pi set to accept 5 A: usb_max_current_enable=1)")
TH = math.radians(-31.75); RT = 229.0
TX, TY = RC[0] + RT * math.cos(TH), RC[1] + RT * math.sin(TH)
GA = math.radians(-40.0); RG = 268.0
GX, GY = RC[0] + RG * math.cos(GA), RC[1] + RG * math.sin(GA)
pts24 = [(505, 27, 1013.0), (505, 27, 998.0), (468, -60, 985.0), (TX, TY, 960.0), (TX, TY, 505.0), (GX, GY, 490.0), (GX, GY, 420.0)]
c24 = bent(pts24, 6.0, 2.4)
put("PSC_Cbl_24V", c24, "cable_pur", c24.Volume * 1.4e-6, "24 V lead to the converter, 2 x 0.5 mm2 PUR, 4.8 mm: along the left tube in three clips, into the housing through the cable gland, "
    "to the tube junction box (inside run not drawn)")
nrm = V(math.cos(TH), math.sin(TH), 0); tng = V(-math.sin(TH), math.cos(TH), 0)
for i, z in enumerate((900.0, 720.0, 540.0)):
    Mx = App.Matrix(tng.x, 0, nrm.x, RC[0] + 224.15 * nrm.x, tng.y, 0, nrm.y, RC[1] + 224.15 * nrm.y, 0, 1, 0, z, 0, 0, 0, 1)
    pad = box(-6, 6, -6, 6, 0, 1.2)
    arch = Part.Face(Part.Wire(Part.makeCircle(3.6, V(0, 0, RT - 224.15), V(0, 1, 0)))).extrude(V(0, 10, 0)).translated(V(0, -5, 0))
    arch = arch.cut(Part.Face(Part.Wire(Part.makeCircle(2.45, V(0, 0, RT - 224.15), V(0, 1, 0)))).extrude(V(0, 12, 0)).translated(V(0, -6, 0)))
    arch = arch.fuse(box(-3.6, 3.6, -5, 5, 0, RT - 224.15)).cut(Part.Face(Part.Wire(Part.makeCircle(2.45, V(0, 0, RT - 224.15), V(0, 1, 0)))).extrude(V(0, 12, 0)).translated(V(0, -6, 0)))
    clip = place(pad.fuse(arch).removeSplitter(), Mx)
    put("PSC_CableClip_%d" % (i + 1), clip, "delrin_black", 0.002, "adhesive-base cable clip (3M VHB), black nylon")
gl_ = fuse([hexprism(15, 440, 446, GX, GY), revolve([(0, 446), (6.5, 446), (5.2, 450), (3.0, 452.5), (0, 452.5)]).translated(V(GX, GY, 0)),
            zc(5.95, 430, 440, GX, GY), hexprism(15, 424, 430, GX, GY)]).cut(zc(2.45, 410, 460, GX, GY))
put("PSC_Gland", gl_, "delrin_black", 0.006, "cable gland M12 x 1.5, black nylon, IP68, for 3 to 6.5 mm, with lock nut inside the housing")
fp = shp("Housing_FrontPlate"); fpn = fp.cut(zc(6.1, 420, 450, GX, GY))
M.put("Housing_FrontPlate", fpn, mass=round(IDX["parts"]["Housing_FrontPlate"]["props"]["Mass_kg"] - (fp.Volume - fpn.Volume) * ALU, 5),
      note=IDX["parts"]["Housing_FrontPlate"]["props"]["Note"] + "; 12.2 mm hole for the camera's cable gland")

# ---------------------------------------------------------------- rebalance: thin the two balance bars
tot_m = sum(m for s, m in parts.values()); mom = V()
for n, (s, m) in parts.items():
    sol = s.Solids; vol = sum(x.Volume for x in sol)
    c = sum((x.CenterOfMass * x.Volume for x in sol), V()) * (1 / vol)
    mom += c * m
print("new parts %.4f kg, cg %s" % (tot_m, mom * (1 / tot_m)))
d = App.openDocument(os.environ["GB_MODEL"], True); ota = d.getObject("OTA_Origin"); inv = ota.getGlobalPlacement().inverse()
ax = V(0, -ota.Placement.Base.y, -ota.Placement.Base.z); m0 = 0; c0 = V()
for o in d.Objects:
    if o.TypeId != "Part::Feature" or ota not in o.InListRecursive or not o.Shape.Solids: continue
    w = getattr(o, "Mass_kg", 0) or 0
    if not w or o.Assembly in ("Alt_Drive", "Alt_Encoder"): continue
    s = o.Shape.copy(); s.Placement = inv.multiply(o.getGlobalPlacement()); vol = sum(x.Volume for x in s.Solids)
    c0 += sum((x.CenterOfMass * x.Volume for x in s.Solids), V()) * (w / vol); m0 += w
d.Name and App.closeDocument(d.Name)
print("tube now %.3f kg cg %s axis %s" % (m0, c0 * (1 / m0), ax))
# moments about the axis that the bars must cancel (y, z); front-plate hole is negligible
My = (c0.y - ax.y * m0) + (mom.y - ax.y * tot_m); Mz = (c0.z - ax.z * m0) + (mom.z - ax.z * tot_m)
bt, bb_ = shp("Balance_Weight_Top"), shp("Balance_Weight_Bottom")
mt, mb = IDX["parts"]["Balance_Weight_Top"]["props"]["Mass_kg"], IDX["parts"]["Balance_Weight_Bottom"]["props"]["Mass_kg"]
def com(q):
    so = q.Solids; return sum((x.CenterOfMass * x.Volume for x in so), V()) * (1 / sum(x.Volume for x in so))
ct, cb = com(bt), com(bb_)
# solve dt*(ct-ax) + db*(cb-ax) = -(My, Mz)  (centres move slightly as the bars thin; one refinement step)
import numpy as np
def solve(ct, cb):
    A = np.array([[ct.y - ax.y, cb.y - ax.y], [ct.z - ax.z, cb.z - ax.z]]); return np.linalg.solve(A, -np.array([My, Mz]))
# Thinning both bars cannot cancel both moments (the bottom bar would have to lose more than it weighs). Taking the bottom bar off
# altogether and thinning the top bar to cancel the moment along the tube leaves almost nothing across the tube.
Z0B = bt.BoundBox.ZMin; TB = bt.BoundBox.ZLength
def cut_top(tt):
    """keep the rear tt mm of the bar (with its counterbores) and move it forward against the bridge"""
    return bt.common(box(-200, 200, -400, 400, Z0B - 1, Z0B + tt)).translated(V(0, 0, TB - tt))
def resid(tt):
    nt = cut_top(tt); mn = mt * nt.Volume / bt.Volume; cn = com(nt)
    return (My - mb * (cb.y - ax.y) + mn * (cn.y - ax.y) - mt * (ct.y - ax.y),
            Mz - mb * (cb.z - ax.z) + mn * (cn.z - ax.z) - mt * (ct.z - ax.z), nt, mn)
t0, t1 = 8.0, 14.0; f0, f1 = resid(t0)[1], resid(t1)[1]
for it in range(20):
    t2 = t1 - f1 * (t1 - t0) / (f1 - f0); t0, f0, t1 = t1, f1, t2; f1 = resid(t1)[1]
    if abs(f1) < 1e-3: break
tt = t1; resY, resZ, nt, mn = resid(tt); dt = mn - mt; db = -mb
mtot = m0 + tot_m + dt + db
print("residual offset y %.3f mm z %.3f mm, torque %.3f N.m" % (resY / mtot, resZ / mtot, 9.81e-3 * math.hypot(resY, resZ)))
print("bars: top %.4f -> %.4f kg (%.2f mm), bottom %.4f -> removed" % (mt, mt + dt, tt, mb))
if tt < 4: raise SystemExit("bar too thin")
M.put("Balance_Weight_Top", nt, mass=round(mt + dt, 5), note="balance weight, black-coated steel bar, %.2f kg (%.1f mm thick, thinned for the plate-solving camera, which now does most of its work): trim the thickness after weighing the built tube" % (mt + dt, tt))
M.remove("Balance_Weight_Bottom"); M.remove("Scr_Balance_Bottom_1"); M.remove("Scr_Balance_Bottom_2")
for k in (1, 2):
    s = shp("Scr_Balance_Top_%d" % k); dz = TB - tt
    z1 = s.BoundBox.ZMax; s = s.translated(V(0, 0, dz)).common(box(-300, 300, -400, 400, 1000, z1))
    p = IDX["parts"]["Scr_Balance_Top_%d" % k]["props"]
    M.put("Scr_Balance_Top_%d" % k, s, mass=round(p["Mass_kg"] * s.Volume / shp("Scr_Balance_Top_%d" % k).Volume, 5), note=p["Note"] + " (%.0f mm shorter with the thinner bar)" % dz)
tb = 0.0
json.dump(dict(resid_Nm=9.81e-3 * math.hypot(resY, resZ), resid_y=resY / mtot, resid_z=resZ / mtot, tube_kg=mtot, new_mass=tot_m, bars=dict(top=[mt, mt + dt, tt], bottom=[mb, 0, 0]), My=My, Mz=Mz), open(os.path.join(W, "psc_bal.json"), "w"))
M.save()
