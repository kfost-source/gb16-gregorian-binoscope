"""Round 8: the plate-solving camera package made to fit (tube frame = OTA_Origin, mm; +z is where the telescope points).
Round 7 bored the bracket for a 500 mm ring, but the front ring is 462 mm outside, so the bracket stood 19 mm off it; the cable gland
floated in front of the housing plate, and the 24 V lead ended in mid-air. Here the whole package moves 19.0 mm inwards onto the ring, the ring
gets its two tapped holes, the gland sits in the side of the housing shell, and the lead runs on to the tube junction box.
Run: GB_EXT=ext freecadcmd mod_psc2.py"""
from r3lib import *
M = Module("psc2"); DX = -19.0; LIKE = "Tube_FrontRing_L"; RC = (235.0, 0.0); RR = 231.0; AS = {"Assembly": "Plate_Solver"}
CX, CY = 518.0 + DX, 30.0; ALU = 2.70e-6; PUR = 1.4e-6
P = IDX["parts"]
def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def zc(r, z0, z1, x=CX, y=CY): return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))
def xc(r, x0, x1, y, z): return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))
def yc(r, y0, y1, x, z): return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))
def yz_plate(y0, y1, z0, z1, x0, t, r):
    s = Part.Face(rounded_rect_wire(y1 - y0, z1 - z0, r)).extrude(V(0, 0, t))
    return place(s, App.Matrix(0, 0, 1, x0, 1, 0, 0, (y0 + y1) / 2, 0, 1, 0, (z0 + z1) / 2, 0, 0, 0, 1))
def keep(n): return P[n]["props"]
def pol(R, a, z): a = math.radians(a); return (RC[0] + R * math.cos(a), RC[1] + R * math.sin(a), z)
def new(n, s, mat, mass, note, **ex): M.put(n, s, like=LIKE, mat=mat, mass=round(mass, 5), note=note, extra=dict(AS, **ex))
def old(n, s, mass=None, note=None): M.put(n, s, mass=mass, note=note)

# ---- parts that only move
for n in sorted(P):
    if n.startswith(("PSC_", "Scr_PSC_Camera")) and n not in ("PSC_Bracket", "PSC_Gland", "PSC_Cbl_24V", "PSC_Cbl_5V", "PSC_Cbl_5V_Plug", "PSC_Cbl_Ribbon", "PSC_ConvBox_Base", "PSC_Pi_Ports") \
            and not n.startswith("PSC_CableClip"):
        old(n, shp(n).translated(V(DX, 0, 0)))

# ---- bracket: same part, saddle bored to the ring
sad = box(449, 472, -40, 40, 1084, 1120).cut(zc(RR, 1080, 1124, *RC))
plate = yz_plate(-82, 60, 1008, 1126, 472, 4.0, 8.0)
camp = box(475, 521, 8, 52, 1050, 1056); camp = camp.makeFillet(5.0, [e for e in camp.Edges if e.BoundBox.ZLength > 5 and e.BoundBox.XMin > 511])
gus = Part.Face(Part.makePolygon([V(476, 49.5, 1056), V(506, 49.5, 1056), V(476, 49.5, 1086), V(476, 49.5, 1056)])).extrude(V(0, 2.5, 0))
br = fuse([sad, plate, camp, gus]); SCR = [(-2.85, 1090.0), (-2.85, 1112.0)]
PI = [(y, z) for y in (-67.35, -18.35) for z in (1110.5, 1052.5)]; BX_ = [(8.0, 1022.0), (45.5, 1022.0)]
for y, z in SCR: br = br.cut(xc(2.25, 440, 480, y, z))
for dx, dy in ((-15, -15), (15, -15), (-15, 15), (15, 15)): br = br.cut(zc(1.025, 1049, 1057, CX + dx, CY + dy))
for y, z in PI + BX_: br = br.cut(xc(1.025, 469.0, 477, y, z))
new("PSC_Bracket", br, "alu_black", br.Volume * ALU,
    "plate-solving camera bracket: one 6061-T6 part, black anodised; saddle bored to the front ring's 462 mm, two M4 x 16 screws into tapped holes in the ring; "
    "6 mm camera shelf with gusset (camera tilt under its own weight < 10 arcsec, calculated); ten M2.5 tapped holes carry the camera, the Raspberry Pi 5 and the converter box. "
    "The camera and Pi hole patterns are assumed: check them against the real parts before machining")
def button(ax_pt, L, x_head):      # M2.5 button head, axis +x, head from x_head outwards
    y, z = ax_pt; return xc(1.25, x_head - L, x_head, y, z).fuse(xc(2.25, x_head, x_head + 1.4, y, z).cut(xc(0.75, x_head + 0.5, x_head + 2, y, z)))
for i, (y, z) in enumerate(SCR):
    s = xc(2.0, 460, 476, y, z).fuse(xc(3.5, 476, 480, y, z)).cut(place(Part.Face(Part.makePolygon([V(1.732 * math.cos(k * math.pi / 3), 1.732 * math.sin(k * math.pi / 3), 0) for k in range(7)])).extrude(V(0, 0, 3)), App.Matrix(0, 0, 1, 478, 1, 0, 0, y, 0, 1, 0, z, 0, 0, 0, 1)))
    new("Scr_PSC_Bracket_%d" % (i + 1), s, "steel", 0.0022, "ISO 4762 M4 x 16, A2-70, bracket into the front ring (tapped M4 through the 7 mm ring wall, 6 mm engaged)", StandardPart="ISO 4762 - M4 x 16 - A2-70")
for i, p in enumerate(PI): new("Scr_PSC_Pi_%d" % (i + 1), button(p, 12, 482.6), "steel", 0.0006, "ISO 7380 M2.5 x 12 button head, A2, through the Raspberry Pi and the case base into the bracket", StandardPart="ISO 7380 - M2.5 x 12 - A2-70")
for i, p in enumerate(BX_): new("Scr_PSC_ConvBox_%d" % (i + 1), button(p, 8, 478.0), "steel", 0.0005, "ISO 7380 M2.5 x 8 button head, A2, through the floor of the converter box into the bracket", StandardPart="ISO 7380 - M2.5 x 8 - A2-70")
cb = shp("PSC_ConvBox_Base").translated(V(DX, 0, 0))
for y, z in BX_: cb = cb.cut(xc(1.45, 475, 479, y, z))
old("PSC_ConvBox_Base", cb, note="Hammond 1551G box, 50 x 35 x 20 mm, black ABS: holds the 24 V to 5 V converter; two M2.5 x 8 screws into the bracket")

# ---- front ring: two M4 tapped holes (drawn as the tap drill)
ring = shp("Tube_FrontRing_L"); r2 = ring
for y, z in SCR: r2 = r2.cut(xc(1.65, 450, 475, y, z))
old("Tube_FrontRing_L", r2, mass=round(keep("Tube_FrontRing_L")["Mass_kg"] - (ring.Volume - r2.Volume) * ALU, 5), note=keep("Tube_FrontRing_L")["Note"] + "; left ring only: two M4 tapped holes through the wall for the camera bracket, made before the ring is bonded to the tube")

# ---- Pi camera socket, ribbon, 5 V plug and lead: both ends meet what they plug into
ports = shp("PSC_Pi_Ports").translated(V(DX, 0, 0)); cam = box(482.6, 485.4, -32.5, -17.5, 1056.6, 1059.8)
old("PSC_Pi_Ports", Part.makeCompound(ports.Solids + cam.Solids), note="USB, Ethernet, USB-C (5 V in) and micro-HDMI sockets of the Pi 5, and its CAM connector for the camera ribbon")
rib = fuse([box(491, 507, -31, CY - 15, 1058.9, 1059.2), box(484.6, 491, -31, -19, 1058.9, 1059.2)]).cut(cam.common(box(482, 484.6, -40, 0, 1050, 1070)))
old("PSC_Cbl_Ribbon", rib, note="Raspberry Pi 5 camera cable, 22-way to 15-way, 200 mm: from the camera through the slot in the case into the Pi's CAM connector (spare length folded inside the case, not drawn)")
plug = shp("PSC_Cbl_5V_Plug").translated(V(DX, 0, 0)).fuse(box(483.0, 485.4, -9.6, -7.0, 1098.7, 1106.9)).removeSplitter()
old("PSC_Cbl_5V_Plug", plug, note="right-angle USB-C plug of the 5 V lead, seated in the Pi's USB-C socket")
c5 = bent([(484.5, -3.35, 1097.3), (484.5, -3.35, 1035.0), (484.5, 20.0, 1035.0)], 6.0, 2.0)
old("PSC_Cbl_5V", c5, mass=round(c5.Volume * PUR, 5), note="5 V lead, 2 x 0.75 mm2, converter to the Pi's USB-C socket (Pi set to accept 5 A: usb_max_current_enable=1)")

# ---- 24 V lead: converter - round the tube - three clips - gland in the side of the housing shell - along the shell - bulkhead - tube junction box
TH, ZG, RL = -31.75, 392.0, 229.0
out = [(486, 27, 1024.0), (486, 27, 985.0), pol(236, -9, 968.0), pol(234.5, -21, 953.0), pol(RL, TH, 925.0), pol(RL, TH, 512.0), pol(277, TH, 440.0), pol(277, TH, ZG)]
ins = [pol(212.5, TH, ZG), pol(233.0, TH - 1, 340.0)] + [pol(234.2, a, z) for a, z in ((-37, 290), (-42, 240), (-47, 190), (-52, 140), (-57, 90))] + \
      [pol(234.2, -57, 0.0), pol(218.5, -57, -55.0), pol(218.5, -57, -102.0), (300, -222.9, -102.0), (95, -222.9, -102.0), (62, -222.9, -111.0), (30, -222.9, -111.0), (30, -199.0, -111.0)]
def tube(pts, ro, r):
    """sweep with the bend radius cut down where the legs are short"""
    q = [V(*p) for p in pts]; E = []; cur = q[0]; rmin = 1e9
    for i in range(1, len(q) - 1):
        a = (q[i - 1] - q[i]); b = (q[i + 1] - q[i]); la, lb = a.Length, b.Length; a.normalize(); b.normalize(); th = a.getAngle(b)
        if math.pi - th < 1e-3: continue
        rr = min(r if not isinstance(r, dict) else r.get(i, 60.0), (0.49 * min(la, lb) if i < len(q) - 2 else min(0.49 * la, 0.9 * lb)) * math.tan(th / 2)); rmin = min(rmin, rr); t = rr / math.tan(th / 2)
        p1, p2 = q[i] + a * t, q[i] + b * t; bi = (a + b).normalize(); c = q[i] + bi * (rr / math.sin(th / 2)); m = c - bi * rr
        E.append(Part.makeLine(cur, p1)); E.append(Part.Arc(p1, m, p2).toShape()); cur = p2
    E.append(Part.makeLine(cur, q[-1])); w = Part.Wire(E); d = (q[1] - q[0]).normalize()
    s = w.makePipeShell([Part.Wire([Part.makeCircle(ro, q[0], d)])], True, False)
    if s.Volume < 0: s.reverse()
    print("lead", round(w.Length, 1), "mm, tightest bend", round(rmin, 1), "valid", s.isValid(), len(s.Solids)); return s, w.Length
rad = {i: 60.0 for i in range(40)}; rad.update({1: 20.0, len(out) - 1: 20.0, len(out): 16.0}); N = len(out) + len(ins)
rad.update({N - 2: 16.0, len(out) + ins.index(pol(218.5, -57, -102.0)): 14.0})
c24, L24 = tube(out + ins, 2.4, rad)
old("PSC_Cbl_24V", c24, mass=round(c24.Volume * PUR, 5), note="24 V lead, 2 x 0.5 mm2 PUR, 4.8 mm, %.1f m: from the tube junction box through a sealed 6 mm hole in the bulkhead, along the inside of the housing shell, out through the cable gland, "
    "along the left tube in three clips to the converter" % (L24 / 1000))
nrm = V(math.cos(math.radians(TH)), math.sin(math.radians(TH)), 0); tng = V(-nrm.y, nrm.x, 0)
# local z = outwards from the tube axis, local x along the tube, local y round it
GM = App.Matrix(0, tng.x, nrm.x, RC[0], 0, tng.y, nrm.y, RC[1], 1, 0, 0, ZG, 0, 0, 0, 1)
def hexp(af, z0, z1):
    R = af / math.sqrt(3); return poly_face([(R * math.cos(math.radians(60 * k)), R * math.sin(math.radians(60 * k))) for k in range(6)], z0).extrude(V(0, 0, z1 - z0))
g = fuse([hexp(15, 240, 246), revolve([(0, 246), (6.5, 246), (5.2, 250), (3.0, 252.5), (0, 252.5)]), cyl(5.95, 9, 231), hexp(15, 231.8, 236.8)]).cut(cyl(2.4, 40, 220))
old("PSC_Gland", place(g, GM), note="cable gland M12 x 1.5, black nylon, IP68, for 3 to 6.5 mm, in the side of the housing shell with its lock nut inside")
hole = lambda r, z0, z1: place(cyl(r, z1 - z0, z0), GM)
sh = shp("Housing_Shell"); s2 = sh.cut(hole(6.1, 225, 260)); dens = keep("Housing_Shell")["Mass_kg"] / sh.Volume
old("Housing_Shell", s2, mass=round(s2.Volume * dens, 5), note=keep("Housing_Shell")["Note"] + "; 12.2 mm hole on the lower left side for the camera's cable gland")
bh = shp("Housing_Bulkhead"); hx, hy, _ = pol(218.5, -57, 0); b2 = bh.cut(zc(3.0, -95, -70, hx, hy))
old("Housing_Bulkhead", b2, mass=round(keep("Housing_Bulkhead")["Mass_kg"] * b2.Volume / bh.Volume, 5), note=keep("Housing_Bulkhead")["Note"] + "; 6 mm hole for the camera's 24 V lead, sealed round the lead")
fp = keep("Housing_FrontPlate")
old("Housing_FrontPlate", shp("Housing_FrontPlate"), note=fp["Note"].replace("; 12.2 mm hole for the camera's cable gland", ""))
print("changes of volume: ring", round(ring.Volume - r2.Volume, 1), "shell", round(sh.Volume - s2.Volume, 1), "bulkhead", round(bh.Volume - b2.Volume, 1), "bracket kg", round(br.Volume * ALU, 4))
M.save()

# ---- fit: every changed part against the whole tube
T = {n: shp(n) for n, p in P.items() if p["cont"] == "OTA_Origin" and not n.startswith("LightPath")}
def rd(n): s = Part.Shape(); s.importBrep(os.path.join(M.dir, n + ".brep")); return s
NEW = {n: rd(n) for n in M.meta["parts"]}; T.update(NEW); T = {k: v for k, v in T.items() if not v.isNull()}
done = set(); ov = []
for n, s in NEW.items():
    if n in ("Housing_FrontPlate",): continue
    for m, q in T.items():
        if m == n or (m, n) in done or not s.BoundBox.intersect(q.BoundBox): continue
        done.add((n, m)); 
        try: v = s.common(q).Volume
        except Exception as e: v = -1
        o = 0
        if n in P and m in P and v > .05:
            try: o = shp(n).common(shp(m)).Volume
            except Exception: pass
        if v > .05 or v < 0: ov.append((round(v, 2), round(o, 2), n, m))
print("OVERLAPS now, before"); [print("  ", *o) for o in sorted(ov, reverse=True)]
print("GAPS")
for a, b in [("PSC_Bracket", "Tube_FrontRing_L"), ("Scr_PSC_Bracket_1", "Tube_FrontRing_L"), ("Scr_PSC_Bracket_1", "PSC_Bracket"), ("PSC_Gland", "Housing_Shell"), ("PSC_Cbl_24V", "PSC_Gland"), ("PSC_Cbl_24V", "Tube_JunctionBox"),
             ("PSC_Cbl_24V", "PSC_Converter"), ("PSC_Cbl_24V", "Tube_RearFlange_L"), ("PSC_Cbl_24V", "Tube_L"), ("PSC_Cbl_24V", "Tube_FrontRing_L"), ("PSC_Cbl_24V", "Cbl_Tube_Trunk"), ("PSC_Cbl_24V", "Cbl_Fan_Upper_L"), ("PSC_Cbl_24V", "Cbl_Heater_Wall_L"),
             ("PSC_Cbl_24V", "Rear_Cover"), ("PSC_Cbl_24V", "M1_Primary_L"), ("PSC_Cbl_24V", "Cell_EdgePost_4_L"), ("PSC_Cbl_24V", "Nut_Cell_EdgePlunger_4_L"), ("PSC_Cbl_24V", "PSC_CableClip_1"), ("PSC_Cbl_24V", "Housing_Shell"), ("PSC_Cbl_5V", "PSC_Converter"), ("PSC_Cbl_5V", "PSC_Cbl_5V_Plug"),
             ("PSC_Cbl_5V_Plug", "PSC_Pi_Ports"), ("PSC_Cbl_Ribbon", "PSC_Pi_Ports"), ("PSC_Cbl_Ribbon", "PSC_Camera_Connector"), ("PSC_LensHood", "Front_Bridge"), ("PSC_Pi_CaseBase", "Tube_FrontRing_L"), ("PSC_Bracket", "Tube_L")]:
    print("  ", a, b, round(T[a].distToShape(T[b])[0], 3))
lp = zc(203.5, -20, 1100, *RC); print("lead to the incoming light (203.5 mm radius)", round(T["PSC_Cbl_24V"].distToShape(lp)[0], 2))
