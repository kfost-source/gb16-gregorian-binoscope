"""
kicad_board.py -- the controller board as a KiCad project.  Run with KiCad's own Python (it needs the pcbnew module):

    <KiCad>/bin/python.exe kicad_board.py build     the board with KiCad's library footprints, planes and rules; no tracks
    <KiCad>/bin/python.exe kicad_board.py route     adds the tracks and vias of kicad/routes.json, fills the planes, saves

'build' reads out/GB16_Controller_P1_board.json (written by gb16_controller.py: parts, places, nets) and writes, to kicad/:

    GB16_Controller_P1.kicad_pcb / .kicad_pro   the project
    GB16.pretty/                                footprints of the three kinds of plug-in module (not in KiCad's libraries)
    fp-lib-table                                tells KiCad where GB16.pretty is
    pads.json                                   every pad as KiCad placed it, for the router
    footprint_check.txt                         each part's library footprint against the footprint the circuit script drew

Every other part uses the footprint of KiCad's standard library.  Each one is placed so that its pads lie on the pads of
the circuit script; the report lists how far they differ, so a wrong pin order or pitch in the script would show here.

Board frame: x to the right, y up, origin at the board's lower left corner, millimetres.  KiCad's y axis points down.
"""
import json
import math
import os
import shutil
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "GB16_Controller_P1"
SRC = os.path.join(HERE, "out", NAME + "_board.json")
PRJ = os.path.join(HERE, "kicad")
PCB = os.path.join(PRJ, NAME + ".kicad_pcb")
PCB0 = os.path.join(PRJ, "work", NAME + "_unrouted.kicad_pcb")
OX, OY = 60.0, 40.0                                  # where the board's upper left corner lies on the sheet
KLIB = os.path.join(os.path.dirname(os.path.dirname(pcbnew.__file__)) if False else os.path.dirname(sys.executable), "..", "share", "kicad", "footprints")
KLIB = os.path.normpath(KLIB)
mm, to_mm = pcbnew.FromMM, pcbnew.ToMM

# the circuit script's footprint name -> KiCad library footprint (and pad names that differ)
MSTB = "Connector_Phoenix_MSTB:PhoenixContact_MSTBVA_2,5_{0}-G-5,08_1x{0:02d}_P5.08mm_Vertical"
MCV = "Connector_Phoenix_MC:PhoenixContact_MCV_1,5_{0}-G-3.81_1x{0:02d}_P3.81mm_Vertical"
KICAD = {
    "Teensy41_socket": "GB16:Teensy41_Socket_2x24", "ESP32_DevKitC_V4_socket": "GB16:ESP32_DevKitC_Socket_2x19", "StepStick_socket": "GB16:StepStick_Socket_2x08",
    "Terminal_1x02_P5.08": MSTB.format(2), "Terminal_1x04_P5.08": MSTB.format(4),
    "Terminal_1x02_P3.81": MCV.format(2), "Terminal_1x03_P3.81": MCV.format(3), "Terminal_1x04_P3.81": MCV.format(4), "Terminal_1x06_P3.81": MCV.format(6), "Terminal_1x08_P3.81": MCV.format(8),
    "Header_1x02_P2.54": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "Header_1x04_P2.54": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "Header_1x05_P2.54": "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
    "SIP-3_OKI-78SR": "Converter_DCDC:Converter_DCDC_Murata_OKI-78SR_Vertical", "SIP-3_TSR-1": "Converter_DCDC:Converter_DCDC_TRACO_TSR-1_THT", "SOIC-8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "SOT-23-3": "Package_TO_SOT_SMD:SOT-23-3", "SOT-23-5": "Package_TO_SOT_SMD:SOT-23-5", "SOT-223": "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "TO-252_DPAK": "Package_TO_SOT_SMD:TO-252-2",
    "Fuseholder_5x20_PCB": "Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open",
    "CP_Radial_D12.5_P5.0": "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm", "CP_Radial_D8.0_P3.5": "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
    "Buzzer_12mm_P7.6": "Buzzer_Beeper:Buzzer_12x9.5RM7.6",
    "0805": {"R": "Resistor_SMD:R_0805_2012Metric", "C": "Capacitor_SMD:C_0805_2012Metric"},
    "1206": {"C": "Capacitor_SMD:C_1206_3216Metric", "F": "Fuse:Fuse_1206_3216Metric"}, "1210": "Capacitor_SMD:C_1210_3225Metric",
    "SOD-123": "Diode_SMD:D_SOD-123", "SMA": "Diode_SMD:D_SMA", "SMC": "Diode_SMD:D_SMC",
    "TestPoint_Pad_D1.5": "TestPoint:TestPoint_Pad_D1.5mm",          # rev L P5-PRD-3
}
REF_AT = {"C19": (26.5, 63.6), "C21": (26.5, 32.7), "Q2": (57.3, 111.3), "Q1": (48.8, 111.3), "U3": (98.0, 93.5), "U4": (113.0, 93.5),
          # rev J: designators that would lie on a neighbour
          "DRV3": (46.5, 82.2), "DRV4": (82.0, 80.3), "C23": (68.8, 84.3), "J8": (68.5, 81.2),
          # rev L: J20 and the anvil-input parts sit where the J17 and J18 designators were
          "J17": (147.5, 82.2), "J20": (138.0, 103.5), "J18": (133.0, 107.4)}
PADMAP = {"SOT-223": {"4": "2"}}                      # the tab of the SOT-223 is the second pad "2" in KiCad's footprint
MODULES = {"Teensy41_socket": "Teensy41_Socket_2x24", "ESP32_DevKitC_V4_socket": "ESP32_DevKitC_Socket_2x19", "StepStick_socket": "StepStick_Socket_2x08"}

# net classes: track width, clearance, via (pad, drill)
CLASSES = {"Default": (0.25, 0.20, 0.8, 0.4), "Rail": (0.60, 0.20, 0.8, 0.4), "Motor": (1.00, 0.20, 1.0, 0.6), "Power": (2.00, 0.20, 1.0, 0.6)}
RAIL_NETS = ("+5V", "+5V_AUX", "+12V_FAN", "+12V_AUX", "+3V3", "TEENSY_VIN", "AZ_ENC_5V", "ALT_ENC_5V", "CRADLE_5V", "FAN_OUT", "DEW1_OUT", "DEW2_OUT", "AUX4_OUT", "+12V_ACC",   # rev J: the 1 A accessory rail; DEW3/DEW4 (0.13 A) and +3V3_EXT stay Default
             "LED_K", "LED_RING-", "GND")
POWER_NETS = ("+24V_IN", "+24V_F", "+24V_MID", "+24V")
PLANE_24V = [(44.0, 93.0), (126.0, 93.0), (126.0, 119.0), (44.0, 119.0)]          # the 24 V island of the power plane


def net_class(net):
    if net in POWER_NETS:
        return "Power"
    if net.endswith(("_M1A", "_M1B", "_M2A", "_M2B")):
        return "Motor"
    return "Rail" if net in RAIL_NETS else "Default"


def P(x, y):
    """Board frame (y up) -> KiCad sheet position."""
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + SIZE[1] - y))


def from_k(v):
    return to_mm(v.x) - OX, SIZE[1] - (to_mm(v.y) - OY)


# ------------------------------------------------------------------------------------------------ module footprints
def write_module_footprints(parts):
    lib = os.path.join(PRJ, "GB16.pretty")
    os.makedirs(lib, exist_ok=True)
    done = set()
    for p in parts:
        if p["footprint"] not in MODULES or p["footprint"] in done:
            continue
        done.add(p["footprint"])
        name = MODULES[p["footprint"]]
        # back to the footprint's own frame: undo the part's place and turn
        a = math.radians(-(p["rot"] or 0))
        loc = []
        for num, x, y, sx, sy, drill, net in p["pads"]:
            dx, dy = x - p["x"], y - p["y"]
            loc.append((num, dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a), sx, sy, drill))
        bx = [q[1] for q in loc]
        by = [q[2] for q in loc]
        x0, y0, x1, y1 = p["body_local"]
        o = [f'(footprint "{name}" (version 20221018) (generator "gb16_kicad_board") (layer "F.Cu")',
             f'  (descr "{p["value"]} on two socket strips, 2.54 mm; rows {max(bx) - min(bx):.2f} mm apart; pad names L1.. (pin 1 row) and R1..")',
             '  (attr through_hole)',
             f'  (fp_text reference "REF**" (at {(x0 + x1) / 2:.2f} {-(y1 + 1.2):.2f}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
             f'  (fp_text value "{name}" (at {(x0 + x1) / 2:.2f} {-(y0 + y1) / 2:.2f}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
        for (ax, ay), (bx_, by_) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            for layer, wd, grow in (("F.Fab", 0.1, 0.0), ("F.SilkS", 0.12, 0.12), ("F.CrtYd", 0.05, 0.25)):
                gx = lambda v, lo=x0, hi=x1: v - grow if v == lo else v + grow
                gy = lambda v, lo=y0, hi=y1: v - grow if v == lo else v + grow
                o.append(f'  (fp_line (start {gx(ax):.3f} {-gy(ay):.3f}) (end {gx(bx_):.3f} {-gy(by_):.3f}) (stroke (width {wd}) (type solid)) (layer "{layer}"))')
        o.append(f'  (fp_circle (center -2.2 0) (end -1.95 0) (stroke (width 0.25) (type solid)) (fill solid) (layer "F.SilkS"))')        # pin 1 mark
        for num, x, y, sx, sy, drill in loc:
            o.append(f'  (pad "{num}" thru_hole {"rect" if num == "L1" else "circle"} (at {x:.3f} {-y:.3f}) (size {sx:g} {sy:g}) (drill {drill:g}) (layers "*.Cu" "*.Mask"))')
        o.append(")")
        open(os.path.join(lib, name + ".kicad_mod"), "w", encoding="utf-8").write("\n".join(o) + "\n")
    open(os.path.join(PRJ, "fp-lib-table"), "w", encoding="utf-8").write(
        '(fp_lib_table\n  (version 7)\n  (lib (name "GB16")(type "KiCad")(uri "${KIPRJMOD}/GB16.pretty")(options "")(descr "GB-16 controller: plug-in module sockets"))\n)\n')
    return lib


def load_fp(lib_id):
    lib, name = lib_id.split(":")
    path = os.path.join(PRJ, "GB16.pretty") if lib == "GB16" else os.path.join(KLIB, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError(f"footprint {lib_id} not found in {path}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def pad_box(pad):
    """Pad size along the board's x and y, whatever way it is turned."""
    s = pad.GetSize(pcbnew.F_Cu) if pad.IsOnLayer(pcbnew.F_Cu) else pad.GetSize(pcbnew.B_Cu)
    w, h = to_mm(s.x), to_mm(s.y)
    a = round(pad.GetOrientationDegrees()) % 180
    return (h, w) if a == 90 else (w, h)


SHAPES = {pcbnew.PAD_SHAPE_CIRCLE: "circle", pcbnew.PAD_SHAPE_RECT: "rect", pcbnew.PAD_SHAPE_OVAL: "oval", pcbnew.PAD_SHAPE_ROUNDRECT: "roundrect"}


# ------------------------------------------------------------------------------------------------ build
def build():
    global SIZE
    J = json.load(open(SRC))
    SIZE = J["size"]
    os.makedirs(os.path.join(PRJ, "work"), exist_ok=True)
    for p in J["parts"]:                                # the module footprints need each body in its own frame
        if p["footprint"] in MODULES:
            a = math.radians(-(p["rot"] or 0))
            cs = [(x - p["x"], y - p["y"]) for x, y in ((p["box"][0], p["box"][1]), (p["box"][2], p["box"][3]))]
            pts = [(dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)) for dx, dy in cs]
            p["body_local"] = [min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)]
    write_module_footprints(J["parts"])
    for ext in (".kicad_pcb", ".kicad_pro", ".kicad_prl"):
        if os.path.exists(os.path.join(PRJ, NAME + ext)):
            os.remove(os.path.join(PRJ, NAME + ext))
    board = pcbnew.NewBoard(PCB)
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    for attr, v in (("m_MinClearance", 0.2), ("m_TrackMinWidth", 0.2), ("m_ViasMinSize", 0.6), ("m_MinThroughDrill", 0.3), ("m_ViasMinAnnularWidth", 0.13),
                    ("m_HoleClearance", 0.25), ("m_HoleToHoleMin", 0.25), ("m_CopperEdgeClearance", 0.4), ("m_SolderMaskExpansion", 0.05)):
        setattr(ds, attr, mm(v))
    ds.SetAuxOrigin(pcbnew.VECTOR2I(mm(OX), mm(OY + SIZE[1])))            # drill and placement files count from the lower left corner
    nets = {}
    for name in sorted(J["nets"]):
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    # outline
    for a, b in (((0, 0), (SIZE[0], 0)), ((SIZE[0], 0), (SIZE[0], SIZE[1])), ((SIZE[0], SIZE[1]), (0, SIZE[1])), ((0, SIZE[1]), (0, 0))):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
        board.Add(s)
    for i, (hx, hy, drill, pad) in enumerate(J["holes"], start=1):
        fp = load_fp("MountingHole:MountingHole_3.2mm_M3_Pad_Via")
        fp.SetReference(f"H{i}"); fp.SetValue("M3")
        fp.SetPosition(P(hx, hy))
        for q in fp.Pads():
            q.SetNet(nets["GND"])
        fp.Reference().SetVisible(False)
        board.Add(fp)
    report, pads_out, worst = [], [], 0.0
    for p in J["parts"]:
        spec = KICAD[p["footprint"]]
        lib_id = spec[p["ref"][0]] if isinstance(spec, dict) else spec
        fp = load_fp(lib_id)
        pm = PADMAP.get(p["footprint"], {})
        mine = {}
        for num, x, y, sx, sy, drill, net in p["pads"]:
            mine.setdefault(pm.get(num, num), []).append((x, y, sx, sy, drill, net, num))
        theirs = {}
        for q in fp.Pads():
            if q.GetNumber():
                theirs.setdefault(q.GetNumber(), []).append(q)
        missing = sorted(set(mine) - set(theirs))
        if missing:
            raise RuntimeError(f"{p['ref']}: pads {missing} are not in {lib_id}")
        keys = [k for k in mine if len(mine[k]) == 1 and len(theirs[k]) == 1]
        best = None
        for rot in (0, 90, 180, 270):
            a = math.radians(rot)
            loc = {k: (to_mm(theirs[k][0].GetPosition().x), -to_mm(theirs[k][0].GetPosition().y)) for k in keys}       # y up
            tur = {k: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for k, (x, y) in loc.items()}
            tx = sum(mine[k][0][0] - tur[k][0] for k in keys) / len(keys)
            ty = sum(mine[k][0][1] - tur[k][1] for k in keys) / len(keys)
            err = max(math.hypot(tur[k][0] + tx - mine[k][0][0], tur[k][1] + ty - mine[k][0][1]) for k in keys)
            if best is None or err < best[0] - 1e-9:
                best = (err, rot, tx, ty)
        err, rot, tx, ty = best
        # a part held by through-hole pins keeps pin 1 exactly on the routing grid where the circuit script put it
        if "1" in keys and theirs["1"][0].GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            a = math.radians(rot)
            x, y = to_mm(theirs["1"][0].GetPosition().x), -to_mm(theirs["1"][0].GetPosition().y)
            tx, ty = mine["1"][0][0] - (x * math.cos(a) - y * math.sin(a)), mine["1"][0][1] - (x * math.sin(a) + y * math.cos(a))
        fp.SetReference(p["ref"])
        fp.SetValue(p["value"])
        if p["footprint"] in ("0805", "1206", "1210", "SOD-123", "SMA", "SOT-23-3", "SOT-23-5", "TestPoint_Pad_D1.5"):
            # small parts stand close together: their designators go on the assembly layer, at the middle of the part
            r = fp.Reference()
            r.SetLayer(pcbnew.F_Fab)
            r.SetPosition(fp.GetPosition())
            r.SetTextSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
            r.SetTextThickness(mm(0.08))
        fp.SetPosition(P(tx, ty))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        if p.get("dnp"):
            fp.SetDNP(True)
            fp.SetExcludedFromBOM(True)
            fp.SetExcludedFromPosFiles(True)
        if p["ref"] in REF_AT:                          # a designator that would lie on a neighbour's outline
            fp.Reference().SetPosition(P(*REF_AT[p["ref"]]))
        for k, qs in theirs.items():
            if k in mine and mine[k][0][5] in nets:
                for q in qs:
                    q.SetNet(nets[mine[k][0][5]])
        # high-current pins join their plane without thermal spokes
        if p["ref"] in ("J1", "C2", "C3") or p["footprint"] == "StepStick_socket":
            for q in fp.Pads():
                if q.GetNetname() in ("GND", "+24V"):
                    q.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        sizes = []
        for k in mine:
            w, h = pad_box(theirs[k][0])
            sizes.append(f"{k}: {mine[k][0][2]:g}x{mine[k][0][3]:g} -> {w:g}x{h:g}")
        # every pad, also those that share a name (tabs): each pad of the script must lie on a library pad of that name
        a = math.radians(rot)
        for k, ms in mine.items():
            for m in ms:
                d = min(math.hypot(from_k(q.GetPosition())[0] - m[0], from_k(q.GetPosition())[1] - m[1]) for q in theirs[k])

                err = max(err, d)
        worst = max(worst, err)
        flag = "  <-- CHECK" if err > 0.15 else ""
        report.append(f"{p['ref']:5s} {p['footprint']:24s} -> {lib_id:82s} turn {rot:3d}  pads off by {err:5.3f} mm{flag}")
        if err > 0.15:
            report.append("        pad sizes (script -> library): " + "; ".join(sizes))
    board.BuildListOfNets()
    for fp in board.GetFootprints():
        for q in fp.Pads():
            x, y = from_k(q.GetPosition())
            w, h = pad_box(q)
            dr = q.GetDrillSize()
            att = q.GetAttribute()
            pads_out.append(dict(ref=fp.GetReference(), num=q.GetNumber(), net=q.GetNetname(), x=round(x, 4), y=round(y, 4), w=round(w, 4), h=round(h, 4),
                                 shape=SHAPES.get(q.GetShape(pcbnew.F_Cu if q.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu), "rect"), drill=round(to_mm(dr.x), 3),
                                 kind="smd" if att == pcbnew.PAD_ATTRIB_SMD else ("npth" if att == pcbnew.PAD_ATTRIB_NPTH else "tht"),
                                 copper=bool(q.IsOnLayer(pcbnew.F_Cu) or q.IsOnLayer(pcbnew.B_Cu))))
    # planes: ground on In1; on In2 a 24 V island inside the 3.3 V plane
    W, Hh = SIZE

    def zone(net, layer, pts, prio, name):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(nets[net])
        z.SetZoneName(name)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            v = P(x, y)
            ol.Append(v.x, v.y)
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(0.2))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.25))
        z.SetThermalReliefSpokeWidth(mm(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        board.Add(z)
        return z
    full = [(0, 0), (W, 0), (W, Hh), (0, Hh)]
    zone("GND", pcbnew.In1_Cu, full, 0, "ground plane")
    zone("+3V3", pcbnew.In2_Cu, full, 0, "3.3 V plane")
    zone("+24V", pcbnew.In2_Cu, PLANE_24V, 1, "24 V island")
    t = pcbnew.PCB_TEXT(board)
    t.SetText("GB16 Controller P1")
    t.SetLayer(pcbnew.F_SilkS)
    t.SetPosition(P(46.5, 93.2))
    t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
    t.SetTextThickness(mm(0.15))
    board.Add(t)
    pcbnew.SaveBoard(PCB, board)
    shutil.copyfile(PCB, PCB0)                          # the unrouted board, kept as a working file for 'route'
    json.dump(dict(size=SIZE, pads=pads_out, plane_24v=PLANE_24V, classes=CLASSES, net_class={n: net_class(n) for n in J["nets"]}),
              open(os.path.join(PRJ, "pads.json"), "w"), indent=0)
    head = [f"{NAME}: library footprints against the footprints of the circuit script", "=" * 78,
            f"{len(J['parts'])} parts; largest difference in pad position {worst:.3f} mm", ""]
    open(os.path.join(PRJ, "footprint_check.txt"), "w", encoding="utf-8").write("\n".join(head + report) + "\n")
    print("\n".join(head))
    print("\n".join(r for r in report if "CHECK" in r or r.startswith("  ")))
    write_project()
    print("saved", PCB)


def write_project():
    """Design rules and net classes live in the project file."""
    path = os.path.join(PRJ, NAME + ".kicad_pro")
    pro = json.load(open(path)) if os.path.exists(path) else {}
    J = json.load(open(SRC))
    b = pro.setdefault("board", {}).setdefault("design_settings", {})
    rules = b.setdefault("rules", {})
    rules.update(dict(min_clearance=0.2, min_track_width=0.2, min_via_diameter=0.6, min_through_hole_diameter=0.3, min_via_annular_width=0.13,
                      min_hole_clearance=0.25, min_hole_to_hole=0.25, min_copper_edge_clearance=0.4, min_silk_clearance=0.0, min_text_height=0.8,
                      min_text_thickness=0.08, min_microvia_diameter=0.2, min_microvia_drill=0.1, solder_mask_to_copper_clearance=0.0,
                      min_connection=0.2, min_resolved_spokes=2, use_height_for_length_calcs=True))
    ns = pro.setdefault("net_settings", {})
    classes = []
    for prio, (name, (w, cl, via, drill)) in enumerate(CLASSES.items()):
        classes.append(dict(name=name, priority=2147483647 if name == "Default" else prio, clearance=cl, track_width=w, via_diameter=via, via_drill=drill,
                            microvia_diameter=0.3, microvia_drill=0.1, diff_pair_width=0.2, diff_pair_gap=0.25, diff_pair_via_gap=0.25,
                            bus_width=12, wire_width=6, line_style=0, pcb_color="rgba(0, 0, 0, 0.000)", schematic_color="rgba(0, 0, 0, 0.000)", tuning_profile=""))
    ns["classes"] = classes
    ns["meta"] = ns.get("meta", {"version": 4})
    ns["netclass_patterns"] = [dict(netclass=net_class(n), pattern=n) for n in sorted(J["nets"]) if net_class(n) != "Default"]
    ns.setdefault("netclass_assignments", None)
    ns.setdefault("net_colors", None)
    pro.setdefault("meta", {"filename": NAME + ".kicad_pro", "version": 3})
    json.dump(pro, open(path, "w"), indent=2)


# ------------------------------------------------------------------------------------------------ route
def route():
    global SIZE
    R = json.load(open(os.path.join(PRJ, "routes.json")))
    SIZE = R["size"]
    board = pcbnew.LoadBoard(PCB0)                    # the board as 'build' left it: no tracks
    layer = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
    for net, lay, width, x0, y0, x1, y1 in R["tracks"]:
        if abs(x0 - x1) < 1e-6 and abs(y0 - y1) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1)); t.SetWidth(mm(width)); t.SetLayer(layer[lay])
        t.SetNet(board.FindNet(net))
        board.Add(t)
    for net, x, y, pad, drill in R["vias"]:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetPosition(P(x, y))
        try:
            v.SetWidth(pcbnew.F_Cu, mm(pad))
        except TypeError:
            v.SetWidth(mm(pad))
        v.SetDrill(mm(drill))
        v.SetNet(board.FindNet(net))
        board.Add(v)
    board.BuildConnectivity()
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.BuildConnectivity()
    pcbnew.SaveBoard(PCB, board)
    write_project()
    n_tr = sum(1 for t in board.GetTracks() if t.GetClass() == "PCB_TRACK")
    n_via = sum(1 for t in board.GetTracks() if t.GetClass() == "PCB_VIA")
    length = sum(t.GetLength() for t in board.GetTracks() if t.GetClass() == "PCB_TRACK")
    print(f"tracks {n_tr}, vias {n_via}, track length {to_mm(length):.0f} mm, unconnected (KiCad's count) {board.GetConnectivity().GetUnconnectedCount(True)}")


if __name__ == "__main__":
    {"build": build, "route": route}[sys.argv[1]]()
