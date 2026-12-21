"""Controller board in the Remote Slew box, from the routed KiCad board (electronics/kicad): board, copper, pads, silkscreen and
every part with its KiCad 3D model, plus the plug-in modules, the terminal plugs and the wiring harness to the port."""
import json, collections
from r3lib import *
W4 = W + "/../w4"
M = Module("pcb")
BD = json.load(open(W + "/kboard.json"))          # footprints and pads read from the routed KiCad board (kparse.py)
PARTS = {q["ref"]: q for q in BD["parts"]}
Z0 = 41.3                                   # component face of the board (it hangs, parts down)
T = App.Matrix(1, 0, 0, 152.75, 0, -1, 0, -100.25, 0, 0, -1, 42.9, 0, 0, 0, 1)    # STEP frame of KiCad -> box frame: turned over about the x axis, J1 J3 J4 by the cable port
def mp(bx, by, h=0.0): return V(212.75 + bx, by - 60.25, Z0 - h)                    # board coordinates (electronics json) -> box frame
def grp(n):
    s = Part.Shape(); s.importBrep(W4 + "/grp/%s.brep" % n); s.transformShape(T, True); return s
def faces_out(s, zs):
    """keep only the flat faces that face away from the board (tops of copper), drop the rest"""
    out = []
    for f in s.Faces:
        try:
            if f.Surface.TypeId == "Part::GeomPlane" and abs(f.Surface.Axis.z) > 0.99 and min(abs(f.BoundBox.ZMin - z) for z in zs) < 0.06: out.append(f)
        except Exception: pass
    return Part.makeCompound(out)
LIKE = "Ctl_PCB"
def put(n, s, mat, note, mass=0.0, lin=0.05, ang=12.0): M.put(n, s, like=LIKE, mat=mat, note=note, mass=mass, lin=lin, ang=ang)

# ---------------------------------------------------------------- the board itself, as KiCad exports it
core = grp("core"); print("core bb", core.BoundBox)
zt, zb = core.BoundBox.ZMin, core.BoundBox.ZMax       # component face (low), solder face (high)
put("Ctl_PCB", core, "pcb_core", "controller board GB16_Controller_P1, 160 x 120 x 1.6 mm FR-4, 4 layers, 35 um copper; outline, holes and drills from the routed KiCad board (electronics/kicad)", 0.050)
put("Ctl_PCB_Mask", grp("mask"), "pcb_mask", "green solder mask, both faces, with the openings of the KiCad board", 0.0)
cu = faces_out(grp("copper"), (zt - 0.04, zt - 0.03, zt - 0.02, zb, zb + 0.01, zb + 0.02, zb + 0.03)); print("copper faces", len(cu.Faces))
put("Ctl_PCB_Copper", cu, "pcb_copper", "outer copper: tracks, ground and power pours, vias (seen through the mask)", 0.0, 0.2, 20.0)
put("Ctl_PCB_Pads", grp("pads"), "tin", "pads, lead-free HASL", 0.0, 0.15, 20.0)
put("Ctl_PCB_Silk", grp("silk"), "text_white", "white silkscreen: references, outlines, board name", 0.0)
# parts with the KiCad 3D models of their footprints, sorted by the colour of each face
P = {"Ctl_Parts_Metal": (["tin"], "tin", "tinned leads, terminations, regulator and inductor bodies, fuse clips", 0.030),
     "Ctl_Parts_CapTops": (["alu"], "alu_natural", "aluminium cans of the electrolytic capacitors, diode markings", 0.010),
     "Ctl_Parts_Black": (["black", "traco"], "ic_black", "moulded bodies: ICs, transistors, diodes, regulator modules (TRACO TSR 1/2 are black), fuse holder, buzzer", 0.040),
     "Ctl_Parts_Ceramic": (["mlcc"], "mlcc_tan", "ceramic capacitors", 0.003),
     "Ctl_Parts_Headers": (["term"], "terminal_green", "Phoenix Contact MCV 1,5 and MSTBVA 2,5 pin headers", 0.040),
     "Ctl_Parts_CapSleeves": (["capblue"], "cap_blue", "sleeves of the electrolytic capacitors", 0.012),
     "Ctl_Parts_ModulePCB": (["modpcb"], "pcb_green", "boards of the Murata OKI-78SR regulators", 0.002),
     "Ctl_Parts_Gold": (["gold"], "gold_pin", "gold-plated header pins", 0.002)}
for n, (gs, mat, note, m) in P.items():
    put(n, Part.makeCompound([grp(g) for g in gs]), mat, note, m)
term = grp("term")

# ---------------------------------------------------------------- plug-in modules on their socket strips
SOCK_H, MOD_T = 8.5, 1.6
sock, pcb_g, pcb_b, chips, metal, white, joints, sinks, leds = [], [], [], [], [], [], [], [], []
def blk(c, a, b, h0, h1, rot=None):
    """box in board terms: centre c (bx, by), half sizes a (along bx) b (along by), from h0 to h1 above the component face"""
    return Part.makeBox(2 * a, 2 * b, h1 - h0, V(212.75 + c[0] - a, c[1] - 60.25 - b, Z0 - h1))
def strip(pads):
    xs = [p[1] for p in pads]; ys = [p[2] for p in pads]
    c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2); along_x = max(xs) - min(xs) > max(ys) - min(ys)
    L = (max(xs) - min(xs) if along_x else max(ys) - min(ys)) / 2 + 1.27
    s = blk(c, L if along_x else 1.27, 1.27 if along_x else L, 0, SOCK_H)
    s = s.cut([blk((p[1], p[2]), 0.45, 0.45, SOCK_H - 3, SOCK_H + 1) for p in pads])
    return s
OUTL = {"MOD1": (17.78, 1.25, 1.25), "MOD2": (27.94, 9.77, 1.36), "DRV": (15.24, 1.27, 1.27)}   # width, length past pin 1, length past the last pin
def module(ref, color, tall):
    q = PARTS[ref]; pads = sorted(q["pads"], key=lambda p: (p[0][0], int(p[0][1:]))); L = [p for p in pads if p[0].startswith("L")]; R = [p for p in pads if p[0].startswith("R")]
    sock.extend([strip(L), strip(R)])
    w, m1, m2 = OUTL.get(ref, OUTL["DRV"])
    ax = abs(L[0][1] - L[-1][1]) > abs(L[0][2] - L[-1][2])       # rows along board x
    k = 1 if ax else 2; s = 1 if L[0][k] > L[-1][k] else -1
    lo, hi = (L[-1][k] - m2, L[0][k] + m1) if s > 0 else (L[0][k] - m1, L[-1][k] + m2)
    mid = (L[0][3 - k] + R[0][3 - k]) / 2
    x0, x1, y0, y1 = (lo, hi, mid - w / 2, mid + w / 2) if ax else (mid - w / 2, mid + w / 2, lo, hi)
    c = ((x0 + x1) / 2, (y0 + y1) / 2)
    b = blk(c, (x1 - x0) / 2, (y1 - y0) / 2, SOCK_H, SOCK_H + MOD_T)
    b = b.cut([Part.makeCylinder(1.6, 10, mp(*h[:2], 20) , V(0, 0, 1)) for h in []])
    (pcb_g if color == "g" else pcb_b).append(b)
    for p in pads:    # solder joints of the module pins on its far face
        o = mp(p[1], p[2], SOCK_H + MOD_T); joints.append(Part.makeCone(0.95, 0.45, 0.6, o, V(0, 0, -1)).fuse(Part.makeCylinder(0.32, 1.4, o, V(0, 0, -1))))
    return q, c, (x1 - x0) / 2, (y1 - y0) / 2, L, R
H0 = SOCK_H + MOD_T
# MOD1: Teensy 4.1 outline (the prototype carries a Teensy 4.1; the GB16-MCU1 keeps its outline)
q, c, a, b, L, R = module("MOD1", "g", 0)
e = 1 if L[0][1] > L[-1][1] else -1          # +1: pin 1 (USB end) at the high bx end
end = c[0] + e * a
metal.append(blk((end - e * 2.6, c[1]), 2.85, 3.8, H0, H0 + 2.6))                                   # micro-USB B socket, overhanging the end
chips.append(blk((c[0] + e * 5.5, c[1]), 6.0, 6.0, H0, H0 + 1.2))                                  # i.MX RT1062, 12 x 12 BGA
chips.append(blk((end - e * 9.5, c[1] + 4.2), 1.5, 1.5, H0, H0 + 0.9))                            # bootloader chip
chips.append(blk((c[0] - e * 6.5, c[1] - 4.0), 1.5, 1.5, H0, H0 + 0.9))                           # Ethernet PHY
chips.append(blk((c[0] + e * 15.5, c[1] - 4.5), 1.0, 1.6, H0, H0 + 1.0))                          # regulator
metal.append(blk((c[0] - e * 24.0, c[1]), 6.0, 5.6, H0, H0 + 1.5))                                 # micro SD socket at the far end
white.append(blk((c[0] - e * 13.0, c[1] + 5.4), 1.6, 1.2, H0, H0 + 1.6))                          # Program button
for k in range(6): metal.append(Part.makeCylinder(0.5, 0.3, mp(c[0] - e * (10.0 + (k // 2) * 2.0), c[1] - 1.0 + (k % 2) * 2.0, H0 + 0.3), V(0, 0, 1)))   # Ethernet pads
leds.append(blk((c[0] + e * 11.0, c[1] + 6.2), 0.5, 0.8, H0, H0 + 0.6))
for k in range(10): chips.append(blk((c[0] + e * (17.0 - k * 1.1), c[1] - 6.6 + (k % 3) * 0.8), 0.35, 0.2, H0, H0 + 0.45))
# MOD2: ESP32-DevKitC-32UE, module end over pin 1
q, c, a, b, L, R = module("MOD2", "b", 0)
e = 1 if L[0][1] > L[-1][1] else -1
end = c[0] + e * a
can = blk((end - e * 9.6, c[1]), 9.0, 9.6, H0, H0 + 3.1)                                           # ESP32-WROOM-32UE, metal shield
metal.append(can)
ufl = mp(end - e * 2.3, c[1] - 6.8, H0 + 3.1)
metal.append(Part.makeCylinder(1.0, 1.25, ufl, V(0, 0, -1)))                                        # U.FL socket on the module
metal.append(blk((end - 2 * a * e + e * 2.6, c[1]), 2.85, 3.8, H0, H0 + 2.6))                       # micro USB at the other end
chips.append(blk((end - 2 * a * e + e * 12.0, c[1] + 3.0), 2.5, 2.5, H0, H0 + 0.9))                # USB-UART bridge
chips.append(blk((end - 2 * a * e + e * 19.0, c[1] - 5.0), 3.25, 1.75, H0, H0 + 1.6))              # 3.3 V regulator, SOT-223
for s in (-1, 1):
    metal.append(blk((end - 2 * a * e + e * 6.5, c[1] + s * 9.0), 2.1, 1.6, H0, H0 + 1.5))         # EN and BOOT buttons
    chips.append(blk((end - 2 * a * e + e * 6.5, c[1] + s * 9.0), 0.9, 0.9, H0 + 1.5, H0 + 2.0))
leds.append(blk((end - 2 * a * e + e * 9.0, c[1] - 9.5), 0.5, 0.8, H0, H0 + 0.6))
ESP = dict(ufl=ufl)
# DRV1..4: SilentStepStick TMC5160 with heat sinks
for ref in ("DRV1", "DRV2", "DRV3", "DRV4"):
    q, c, a, b, L, R = module(ref, "g", 0)
    ra, rb = (5.2, 7.0) if a < b else (7.0, 5.2)        # between the pin rows (12.7 mm apart, joints 1.9 mm across)
    fin = blk(c, ra, rb, H0, H0 + 2.5)
    for k in range(6):
        t = -4.5 + k * 1.8
        fin = fin.fuse(blk((c[0] + t, c[1]) if a < b else (c[0], c[1] + t), 0.4 if a < b else ra, rb if a < b else 0.4, H0 + 2.5, H0 + 12.0))
    sinks.append(fin.removeSplitter())
put("Ctl_Mod_Sockets", Part.makeCompound(sock), "ic_black", "socket strips 2.54 mm for the plug-in modules (2 x 24, 2 x 19, 4 x 2 x 8)", 0.020)
put("Ctl_Mod_Boards_Green", Part.makeCompound(pcb_g), "pcb_green", "MOD1 (Teensy 4.1 outline, 61 x 17.8 mm) and the four SilentStepStick TMC5160 v1.5 driver boards (15.2 x 20.3 mm)", 0.020)
put("Ctl_Mod_Board_ESP32", Part.makeCompound(pcb_b), "pcb_black", "MOD2 ESP32-DevKitC-32UE board, external antenna on the U.FL socket", 0.010)
put("Ctl_Mod_Chips", Part.makeCompound(chips), "ic_black", "chips on the modules: i.MX RT1062, USB-UART bridge, regulators, driver ICs", 0.004)
put("Ctl_Mod_Metal", Part.makeCompound(metal + joints), "tin", "micro-USB sockets, micro-SD socket, ESP32-WROOM-32UE shield can, U.FL socket, buttons, module pin joints", 0.012)
put("Ctl_Mod_Buttons", Part.makeCompound(white), "delrin_white", "Program button of MOD1", 0.0)
put("Ctl_Mod_LEDs", Part.makeCompound(leds), "led_red", "power LEDs of the modules", 0.0)
put("Ctl_Mod_Heatsinks", Part.makeCompound(sinks), "alu_black", "SilentStepStick heat sinks, black anodised aluminium, 10.4 x 14 x 12 mm, on thermal tape between the pin rows", 0.016)
print("modules done")

# ---------------------------------------------------------------- terminal plugs on the Phoenix headers, and the J9 lead
plugs, screws, cores = [], [], collections.defaultdict(list)
EXITS = {}
def hdr_top(q, along_x, pitch):
    """height of the header and its outline (box frame), from the faces of its KiCad model"""
    x0, y0, x1, y1 = q["box"]; bb = App.BoundBox(); n = 0
    lo = mp(x0, y0); hi = mp(x1, y1); ea, ep = pitch / 2 + 0.3, 7.0
    ex, ey = (ea, ep) if along_x else (ep, ea)
    for f in term.Faces:
        c = f.BoundBox.Center
        if lo.x - ex < c.x < hi.x + ex and lo.y - ey < c.y < hi.y + ey: bb.add(f.BoundBox); n += 1
    return (Z0 - bb.ZMin if n else 8.6), bb
for ref, q in sorted(PARTS.items()):
    if not ref.startswith("J") or not q["footprint"].startswith("PhoenixContact"): continue
    pads = sorted(q["pads"], key=lambda p: int(p[0])); p5 = "5,08" in q["footprint"]; pitch = 5.08 if p5 else 3.81
    xs = [p[1] for p in pads]; ys = [p[2] for p in pads]; along_x = (max(xs) - min(xs)) >= (max(ys) - min(ys))
    c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2); n = len(pads)
    H, hb = hdr_top(q, along_x, pitch); h1 = H + (15.0 if p5 else 12.0); half_L = n * pitch / 2 + 0.3
    half_D = ((hb.YMax - hb.YMin) if along_x else (hb.XMax - hb.XMin)) / 2 - 0.2; off = ((hb.YMax + hb.YMin) / 2 - mp(0, 0).y - (sum(p[2] for p in pads) / n)) if along_x else ((hb.XMax + hb.XMin) / 2 - mp(0, 0).x - (sum(p[1] for p in pads) / n))
    a, b = (half_L, half_D) if along_x else (half_D, half_L)
    # side the wires leave from: toward the harness (box y = 0) for rows along x; toward the board edge for rows along y
    cc = mp(*c) + (V(0, off, 0) if along_x else V(off, 0, 0))
    if along_x: d = V(0, -1 if cc.y > 0 else 1, 0)
    else: d = V(1 if cc.x > 292.75 else -1, 0, 0)
    body = Part.makeBox(2 * a, 2 * b, h1 - H, V(cc.x - a, cc.y - b, Z0 - h1))
    try: body = body.makeFillet(0.4, [e for e in body.Edges if abs(e.tangentAt(0).z) < 0.1 and e.BoundBox.ZMin < Z0 - h1 + 0.1])
    except Exception: pass
    hz = Z0 - (H + (10.5 if p5 else 8.3))           # height of the wire entries
    for k in range(n):
        t = (k - (n - 1) / 2) * pitch
        pc = cc + (V(t, 0, 0) if along_x else V(0, t, 0))
        hole = Part.makeBox(*( (2.6, 2.6, 2.6) if p5 else (2.0, 2.0, 2.0)))
        body = body.cut(Part.makeCylinder(1.3 if p5 else 1.0, 8, pc + d * (b if along_x else a) - d * 6 + V(0, 0, hz - (Z0 - 0)), d))
        body = body.cut(Part.makeCylinder(1.5 if p5 else 1.2, 2.0, V(pc.x, pc.y, Z0 - h1 - 0.1) + (d * -1.2), V(0, 0, 1)))
        hd = V(pc.x, pc.y, Z0 - h1 + 0.6) - d * 1.2
        sc = Part.makeCylinder(1.35 if p5 else 1.05, 1.2, hd, V(0, 0, 1)).cut(Part.makeBox(0.45, 4, 1, hd + V(-0.225, -2, -0.05)) if along_x else Part.makeBox(4, 0.45, 1, hd + V(-2, -0.225, -0.05)))
        screws.append(sc)
        w0 = pc + d * (b if along_x else a) - d * 2.5; w0.z = hz
        cores[k % 4].append((w0, d))
    plugs.append(body)
    EXITS[ref] = (cc + d * ((b if along_x else a) + 0.0), d, hz, n, p5)
# J9: 4-way crimp housing on the 2.54 mm header, lead to the weather probe gland
q = PARTS["J9"]; xs = [p[1] for p in q["pads"]]; ys = [p[2] for p in q["pads"]]; c9 = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
du = blk(c9, (max(xs) - min(xs)) / 2 + 1.27, 1.27, 2.5, 2.5 + 14.0); plugs_dupont = [du]
EXITS["J9"] = (mp(c9[0], c9[1], 16.5), V(0, 0, -1), Z0 - 16.5, 4, False)
put("Ctl_Plugs", Part.makeCompound(plugs), "terminal_green", "pluggable screw terminal blocks Phoenix Contact MC 1,5/..-ST-3,81 and MSTB 2,5/..-ST-5,08 in the headers, screws up, wires out of the side", 0.045)
put("Ctl_Plug_Screws", Part.makeCompound(screws), "tin", "clamping screws of the plugs", 0.004)
put("Ctl_Plug_J9", Part.makeCompound(plugs_dupont), "ic_black", "4-way 2.54 mm crimp housing of the weather probe lead on J9", 0.001)
json.dump({k: [list(v[0]), list(v[1]), v[2], v[3], v[4]] for k, v in EXITS.items()} | {"ufl": list(ufl)}, open(W + "/pcb_exits.json", "w"), indent=0)
for n in ("Ctl_Components", "Ctl_Modules", "Ctl_Connectors"): M.remove(n)
M.save()
