"""
gb16_board_drawings.py -- drawings of the GB-16 controller board, made from the board description that
gb16_controller.py writes, so that they cannot differ from the netlist:

    out/GB16_Controller_P1_drawings.pdf     1 block diagram, 2 board layout, 3 connectors, 4 module pins, 5 supply rails and notes
    out/GB16_Controller_P1_block.png, _layout.png     the first two sheets as pictures

    python gb16_board_drawings.py
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
B = json.load(open(os.path.join(OUT, "GB16_Controller_P1_board.json")))
PARTS = {p["ref"]: p for p in B["parts"]}
INK, INK2, LINE, PAPER = "#191919", "#5f5f5f", "#9a9a9a", "#ffffff"
FILL = {"1 Power": "#fde3d3", "2 Mount computer": "#d6e8fb", "3 Wi-Fi and encoders": "#d5f1e6", "4 Motor drivers": "#fbe9b8", "5 Ports": "#e7e2f6", "6 Fine stage": "#fbe9b8"}
EDGE = {"1 Power": "#c9541c", "2 Mount computer": "#1f6fc4", "3 Wi-Fi and encoders": "#0b8f6b", "4 Motor drivers": "#a67c00", "5 Ports": "#6a55b8", "6 Fine stage": "#a67c00"}
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 8, "text.color": INK, "pdf.fonttype": 42})
WHERE = {
    "J1": "24 V from the slip ring (fork side leads)", "J2": "power switch on the box: contact and light ring", "J3": "azimuth motor, through the slip ring (two rings a lead)",
    "J4": "altitude motor cable, through the right arm", "J5": "azimuth encoder (in the cross-beam)", "J6": "altitude encoder (left arm)",
    "J8": "GPS module (option)", "J9": "pressure, temperature and humidity probe outside the box (rev J)", "J11": "lead of the tube: fans, M2 heaters, temperature sensors",
    "J12": "switched 12 V, 1 A: accessory socket on the box", "J13": "wired handset (option)", "J14": "charging contacts of the handset cradle", "J15": "Program button on the box (rev J)",
    "J16": "eyepiece heater straps, through the tube lead (rev J)", "J17": "fine stage x: actuator and home switch (rev J)", "J18": "fine stage y: actuator and home switch (rev J)",
    "J19": "lead to the Teensy's Program pad (rev J)", "J20": "docking-anvil switch on the right fork arm, ANVIL_OK (rev L, D-029); pin 3: safety loop, cage clamps and red lock (December 2026)"}


def sheet(title, n):
    fig = plt.figure(figsize=(11.69, 8.27))
    ax = fig.add_axes([0.03, 0.05, 0.94, 0.86])
    ax.set_axis_off()
    fig.text(0.03, 0.955, f"GB-16 controller board, revision P1 (design revision L)", fontsize=13, weight="bold", va="center")
    fig.text(0.03, 0.925, title, fontsize=10, color=INK2, va="center")
    fig.text(0.97, 0.955, f"sheet {n} of 6", fontsize=9, color=INK2, ha="right", va="center")
    fig.text(0.97, 0.02, "prototype P1: circuit checked by rule; board routed, KiCad 10 design-rule check without a finding (electronics/kicad)", fontsize=7.5, color=INK2, ha="right")
    return fig, ax


def block_diagram(pdf):
    fig, ax = sheet("Block diagram: what is on the board and how it is joined", 1)
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 80)

    def blk(x, y, w, h, title, sub, grp):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8", fc=FILL[grp], ec=EDGE[grp], lw=1.1))
        ax.text(x + w / 2, y + h - 1.5, title, ha="center", va="top", fontsize=8.5, weight="bold")
        ax.text(x + w / 2, y + h - 4.6, sub, ha="center", va="top", fontsize=7, color=INK2, linespacing=1.25)
        return (x, y, w, h)

    def wire(pts, text="", at=0.5, dy=0.9, col=INK, both=False, lw=1.1):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        ax.plot(xs, ys, color=col, lw=lw, solid_capstyle="round", zorder=1)
        ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>", color=col, lw=lw, shrinkA=0, shrinkB=0))
        if both:
            ax.annotate("", xy=pts[0], xytext=pts[1], arrowprops=dict(arrowstyle="-|>", color=col, lw=lw, shrinkA=0, shrinkB=0))
        if text:
            i = max(0, min(len(pts) - 2, int(at * (len(pts) - 1))))
            mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
            ax.text(mx, my + dy, text, ha="center", va="bottom", fontsize=6.6, color=INK2)

    P, C, E, M, O = "1 Power", "2 Mount computer", "3 Wi-Fi and encoders", "4 Motor drivers", "5 Ports"
    # supply, along the top
    blk(2, 68, 13, 9, "J1", "24 V in\nfrom the slip ring", P)
    blk(19, 68, 11, 9, "F1", "fuse 8 A", P)
    blk(34, 68, 20, 9, "Q1 Q2", "reverse-polarity block\nand soft power switch", P)
    blk(58, 68, 15, 9, "J2", "switch and\nlight ring on the box", O)
    wire([(15, 72.5), (19, 72.5)])
    wire([(30, 72.5), (34, 72.5)])
    wire([(58, 72.5), (54, 72.5)], "on / off", dy=0.6)
    ax.plot([44, 44], [68, 63.5], color=EDGE[P], lw=2.2, solid_capstyle="round")
    ax.plot([26, 117.5], [63.5, 63.5], color=EDGE[P], lw=2.2, solid_capstyle="round")
    ax.text(117.5, 64.3, "+24 V rail, fused and switched", ha="right", va="bottom", fontsize=7.5, color=EDGE[P], weight="bold")
    regs = (("U1", "5 V 1.5 A\nlogic", 56), ("U2", "5 V 1.5 A\nhandset", 68.5), ("U3", "12 V 1 A\nfans", 81), ("U4", "12 V 1 A\nheaters", 93.5), ("U8", "12 V 1 A\naccessory", 106))
    for ref, sub, x in regs:
        blk(x, 50, 11.5, 9, ref, sub, P)
        wire([(x + 5.75, 63.5), (x + 5.75, 59)], col=EDGE[P])
    blk(60, 38.5, 12, 8, "U5", "3.3 V\nfrom the 5 V", P)
    wire([(66, 50), (66, 46.5)], col=EDGE[P])
    # drivers and motors, on the left
    for ref, name, y, j in (("DRV1", "azimuth", 44, "J3"), ("DRV2", "altitude", 26, "J4")):
        blk(20, y, 17, 13, ref, f"TMC5160 module\n{name} driver\n2.0 A, 256 microsteps", M)
        blk(2, y + 2, 12, 9, j, f"{name}\nmotor", M)
        wire([(20, y + 6.5), (14, y + 6.5)], "2 phases", dy=0.5)
        wire([(28.5, 63.5), (28.5, 57)] if ref == "DRV1" else [(39, 63.5), (39, 41.5), (33, 41.5), (33, 39)], col=EDGE[P])
    # the mount computer
    blk(44, 14, 22, 21, "MOD1", "Teensy 4.1\nmount computer\nOnStepX firmware:\npointing model, go-to,\ntracking, step timing", C)
    wire([(44, 30), (41.5, 30), (41.5, 50.5), (37, 50.5)])
    ax.text(42.6, 45.5, "SPI, step, direction\nand enable\nto each driver", ha="left", va="top", fontsize=6.6, color=INK2)
    wire([(44, 27), (37, 27)], "", both=False)
    # Wi-Fi and encoders, on the right
    blk(76, 22, 20, 13, "MOD2", "ESP32 module\nWi-Fi, Bluetooth, web page\nreads both axis encoders", E)
    wire([(66, 28.5), (76, 28.5)], "serial", both=True, dy=0.5)
    blk(100, 29, 8.5, 9, "U6", "RS-422", E)
    blk(100, 19, 8.5, 9, "U7", "RS-422", E)
    blk(111, 29, 8.5, 9, "J5", "azimuth\nencoder", E)
    blk(111, 19, 8.5, 9, "J6", "altitude\nencoder", E)
    wire([(96, 31.5), (98, 31.5), (98, 33.5), (100, 33.5)], both=True)
    wire([(96, 25.5), (98, 25.5), (98, 23.5), (100, 23.5)], both=True)
    wire([(108.5, 33.5), (111, 33.5)], both=True)
    wire([(108.5, 23.5), (111, 23.5)], both=True)
    ax.text(109.5, 39, "BiSS-C: clock out, data in", ha="center", fontsize=6.6, color=INK2)
    blk(76, 39, 20, 7, "antenna socket", "on the box, lead to the module", E)
    wire([(86, 35), (86, 39)], both=True)
    # ports, along the bottom
    ports = (("J8", "GPS module\n(option)", 2), ("J9", "weather probe\noutside the box", 15.5), ("Q3 to Q8  J11 J12 J16", "six switched 12 V outputs:\nfans, M2 and eyepiece heaters,\naccessory; temperature sensors", 29),
             ("Q9 Q10 Q11  BZ1", "status light (red ring)\nand buzzer", 56.5), ("J13  J14", "handset: wired port,\ncradle charging 5 V", 76), ("J15  J19", "Program\nbutton", 93.5),
             ("DRV3 DRV4  J17 J18", "fine stage x, y\n(TMC5160, SPI)", 105))
    widths = (12, 12, 26, 18, 16, 10, 14.5)
    for (title, sub, x), w in zip(ports, widths):
        blk(x, 1, w, 9.5, title, sub, O)
        xm = x + w / 2
        tx = min(max(xm, 46), 64)
        wire([(tx, 14), (tx, 12.2), (xm, 12.2), (xm, 10.5)], both=True, lw=0.9, col=LINE)
    ax.text(2, 77.8, "supply", fontsize=7.5, color=EDGE[P], weight="bold")
    pdf.savefig(fig)
    fig.savefig(os.path.join(OUT, "GB16_Controller_P1_block.png"), dpi=170)
    plt.close(fig)


def layout(pdf):
    fig, ax = sheet("Board layout, seen from the component side (as it hangs in its box: this side faces down); dimensions in mm", 2)
    W, H = B["size"]
    ax.set_xlim(-22, W + 62)
    ax.set_ylim(-16, H + 12)
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((0, 0), W, H, fc="#f3f6f1", ec=INK, lw=1.3))
    ax.add_patch(Rectangle((0, 0), W, 16, fc="#e3e9de", ec="none"))
    ax.text(W / 2, -2.2, "rear edge: toward the observer's side of the box, where switch and sockets are; low parts only in the shaded strip", ha="center", va="top", fontsize=7, color=INK2)
    ax.text(W / 2, H + 2, "front edge", ha="center", va="bottom", fontsize=7, color=INK2)
    ax.text(-2.5, H / 2, "cable port of the box on this side", rotation=90, ha="right", va="center", fontsize=7, color=INK2)
    for x, y, d, pad in B["holes"]:
        ax.add_patch(Circle((x, y), pad / 2, fc="#d9c27a", ec=INK2, lw=0.5))
        ax.add_patch(Circle((x, y), d / 2, fc=PAPER, ec=INK2, lw=0.5))
    big = ("MOD", "DRV", "J", "F1", "U1", "U2", "U3", "U4", "U8", "BZ", "Q1", "Q2")
    for p in B["parts"]:
        x0, y0, x1, y1 = p["box"]
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=FILL.get(p["sheet"], "#eeeeee"), ec=EDGE.get(p["sheet"], INK2), lw=0.6))
        if p["ref"].startswith(big) and (x1 - x0) * (y1 - y0) > 30:
            name = {"MOD1": "MOD1\nTeensy 4.1", "MOD2": "MOD2\nESP32 module", "DRV1": "DRV1\naz", "DRV2": "DRV2\nalt"}.get(p["ref"], p["ref"])
            rot = 90 if (y1 - y0) > 1.6 * (x1 - x0) and "\n" not in name else 0
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, name, ha="center", va="center", fontsize=6.3, rotation=rot, linespacing=1.1)
    for ref, p in PARTS.items():
        if ref[0] in "CD" and ref[1:].isdigit() and p["height"] >= 9:
            x0, y0, x1, y1 = p["box"]
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, ref, ha="center", va="center", fontsize=5.5)
    # dimensions
    ax.annotate("", xy=(0, -9), xytext=(W, -9), arrowprops=dict(arrowstyle="<->", color=INK2, lw=0.7))
    ax.text(W / 2, -9.6, f"{W:g}", ha="center", va="top", fontsize=7.5)
    ax.annotate("", xy=(-12, 0), xytext=(-12, H), arrowprops=dict(arrowstyle="<->", color=INK2, lw=0.7))
    ax.text(-13, H / 2, f"{H:g}", ha="right", va="center", fontsize=7.5, rotation=90)
    # key
    xk, yk = W + 8, H - 4
    ax.text(xk, yk + 5, "Function groups", fontsize=8, weight="bold")
    for i, (name, col) in enumerate(FILL.items()):
        ax.add_patch(Rectangle((xk, yk - 7 * i - 3), 5, 4, fc=col, ec=EDGE[name], lw=0.7))
        ax.text(xk + 7, yk - 7 * i - 1, name[2:], va="center", fontsize=7.5)
    n_mod = sum(1 for r in PARTS if r.startswith(("MOD", "DRV")))
    info = [f"{len(PARTS)} parts on the board, {B['bom_lines']} lines in the parts list", f"{n_mod} plug-in modules on socket strips", f"{len(B['nets'])} nets",
            f"{B['layers']} layers, {B['thickness']:g} mm", "four 3.2 mm holes, 152 x 112 mm", "tallest: connectors with plugs, 26 mm"]
    for i, s in enumerate(info):
        ax.text(xk, yk - 44 - 5.2 * i, s, fontsize=7.2, color=INK2)
    pdf.savefig(fig)
    fig.savefig(os.path.join(OUT, "GB16_Controller_P1_layout.png"), dpi=170)
    plt.close(fig)


def table(ax, x, y, title, rows, widths, head, size=6.6, lead=2.05):
    ax.text(x, y, title, fontsize=8, weight="bold", va="bottom")
    y -= 1.2
    xs = [x]
    for w in widths:
        xs.append(xs[-1] + w)
    for i, h in enumerate(head):
        ax.text(xs[i], y, h, fontsize=size, color=INK2, va="top")
    y -= lead
    ax.plot([x, xs[-1]], [y + 0.25, y + 0.25], color=LINE, lw=0.5)
    for r in rows:
        for i, c in enumerate(r):
            ax.text(xs[i], y, str(c), fontsize=size, va="top")
        y -= lead
    return y


def connectors(pdf):
    fig, ax = sheet("Connectors: every pin, its signal, and where its cable goes", 3)
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 96)                                  # rev J: 17 connectors, so the columns are longer
    refs = sorted([r for r in PARTS if r.startswith("J")], key=lambda r: int(r[1:]))
    cols = [(1, 95), (31, 95), (61, 95), (91, 95)]
    ci, (x, y) = 0, cols[0]
    for ref in refs:
        p = PARTS[ref]
        rows = [(n, v[0], v[2] if v[2] != "~NC" else "not used") for n, v in sorted(p["pins"].items(), key=lambda kv: int(kv[0]))]
        need = 1.2 + 2.05 * (len(rows) + 1) + 3.6
        if y - need < 0:
            ci += 1
            x, y = cols[ci]
        ax.text(x, y - 2.6, WHERE.get(ref, ""), fontsize=6.4, color=INK2, va="top")
        ax.text(x, y, f"{ref}   {p['value']}", fontsize=8, weight="bold", va="bottom")
        y = table(ax, x, y - 2.6, "", rows, (4, 9, 15), ("pin", "name", "net")) - 2.2
    pdf.savefig(fig)
    plt.close(fig)


def modules(pdf):
    fig, ax = sheet("Module pins: what each pin of the Teensy 4.1 and of the ESP32 module is used for", 4)
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 80)
    nets = {name: [nd if isinstance(nd, str) else ".".join(str(q) for q in nd[:2]) for nd in nodes] for name, nodes in B["nets"].items()}

    def others(ref, pin_name, net):
        out = []
        for nd in nets.get(net, []):
            r = nd.split(".")[0]
            if r != ref and not r.startswith(("R", "C")):
                out.append(nd)
        return ", ".join(out[:4]) + (" ..." if len(out) > 4 else "")
    for ref, x, title in (("MOD1", 1, "MOD1  Teensy 4.1"), ("MOD2", 62, "MOD2  ESP32-DevKitC-32UE")):
        p = PARTS[ref]
        rows = []
        for n, v in p["pins"].items():
            if v[2] in ("~NC", None) or v[0].startswith(("GND",)):
                continue
            rows.append((n, v[0], v[2], others(ref, v[0], v[2]) if v[2] not in ("GND", "+5V", "+3V3") else ""))
        rows.sort(key=lambda r: (r[0][0], int(r[0][1:])))
        table(ax, x, 79, title, rows, (6, 8, 15, 28), ("pad", "pin", "net", "goes to"), size=6.2, lead=1.86)
    ax.text(62, 40, "Pads are counted along each socket strip from the USB end: L on the left with the USB socket up, R on the right.\n"
            "The Teensy pins for the two motor drivers follow the MaxPCB4 pin map of OnStepX, and the ESP32 pins the map of its\nSmart Web Server; "
            "the firmware then needs only one short pin file of our own, for the remaining Teensy pins.", fontsize=6.8, color=INK2, va="top", linespacing=1.4)
    pdf.savefig(fig)
    plt.close(fig)


def rails(pdf):
    fig, ax = sheet("Supply rails, and notes for the build", 5)
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 80)
    rows = [(r, f"{v:g} V", f"{a:.2f} A", f"{t:.2f} A", f"{(a - t) / a * 100:.0f} %") for r, v, a, t in B["rails"]]
    y = table(ax, 1, 78, "Supply rails", rows, (16, 12, 16, 16, 12), ("rail", "voltage", "source can give", "loads add up to", "margin"), size=7.5, lead=2.6)
    p24 = [r for r in B["rails"] if r[0] == "+24V"][0]
    ax.text(1, y - 2, f"At 24 V the board draws up to {p24[3]:.1f} A ({24 * p24[3]:.0f} W) with both motors slewing, fans, dew heaters and handset charging on; "
            f"tracking with fans on is about 1.3 A (31 W).\nSupply: sealed mains adaptor 24 V 8.3 A (Mean Well OWA-200U-24, or OWA-200E-24 on 230 V); the 8 A fuse protects the board.",
            fontsize=7.5, va="top", linespacing=1.5)
    notes = [l.strip()[2:] for l in open(os.path.join(OUT, "GB16_Controller_P1_checks.txt"), encoding="utf-8").read().split("Notes for the build")[1].split("Findings")[0].strip().splitlines()]
    ax.text(1, y - 12, "Notes for the build", fontsize=8, weight="bold")
    import textwrap
    yy = y - 15
    for nline in notes:
        for k, part in enumerate(textwrap.wrap(nline, 165)):
            ax.text(1 if k == 0 else 2.5, yy, ("- " if k == 0 else "") + part, fontsize=7.2, va="top")
            yy -= 2.4
        yy -= 0.8
    pdf.savefig(fig)
    plt.close(fig)


def routing(pdf):
    """The routed board, from the files the router and KiCad wrote: tracks on the two outer layers, vias, pads."""
    kd = os.path.join(HERE, "kicad")
    if not os.path.exists(os.path.join(kd, "routes.json")):
        return
    R = json.load(open(os.path.join(kd, "routes.json")))
    P = json.load(open(os.path.join(kd, "pads.json")))
    W_, H_ = P["size"]
    length = sum(((t[5] - t[3]) ** 2 + (t[6] - t[4]) ** 2) ** 0.5 for t in R["tracks"])
    fig, ax = sheet(f"Routing: {len(R['tracks'])} track segments ({length / 1000:.1f} m), {len(R['vias'])} vias; inner layers: ground plane, and a 3.3 V plane with a 24 V island", 6)
    ax.set_aspect("equal")
    ax.set_xlim(-48, W_ + 48)
    ax.set_ylim(-8, H_ + 8)
    ax.add_patch(Rectangle((0, 0), W_, H_, fc="#f6f7f4", ec=INK, lw=1.0, zorder=1))
    x0, x1 = min(p[0] for p in P["plane_24v"]), max(p[0] for p in P["plane_24v"])
    y0, y1 = min(p[1] for p in P["plane_24v"]), max(p[1] for p in P["plane_24v"])
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#fde3d3", ec="#c9541c", lw=0.6, ls="--", alpha=0.55, zorder=1.5))
    ax.text(x1 - 1, y1 - 1, "24 V island of the power plane", fontsize=6, color="#c9541c", ha="right", va="top", zorder=6)
    k = 72.0 * 0.94 * 11.69 / (W_ + 96)                 # points per millimetre on the sheet
    for colour, lay, z in (("#1f6fc4", "B", 2), ("#c9541c", "F", 3)):
        for net, layer, w, ax0, ay0, ax1, ay1 in R["tracks"]:
            if layer == lay:
                ax.plot([ax0, ax1], [ay0, ay1], color=colour, lw=max(w * k, 0.35), alpha=0.8, solid_capstyle="round", zorder=z)
    for p in P["pads"]:
        if not p["copper"]:
            continue
        col = "#8d8d8d" if p["kind"] == "smd" else "#c9a227"
        if p["shape"] == "circle":
            ax.add_patch(Circle((p["x"], p["y"]), p["w"] / 2, fc=col, ec="none", zorder=4))
        else:
            ax.add_patch(Rectangle((p["x"] - p["w"] / 2, p["y"] - p["h"] / 2), p["w"], p["h"], fc=col, ec="none", zorder=4))
    for net, x, y, pad, drill in R["vias"]:
        ax.add_patch(Circle((x, y), pad / 2, fc="#1a7f4b", ec="none", zorder=5))
    for i, (col, txt) in enumerate((("#c9541c", "tracks, component side"), ("#1f6fc4", "tracks, solder side"), ("#1a7f4b", "vias"), ("#c9a227", "through-hole pads"),
                                    ("#8d8d8d", "surface-mount pads"))):
        ax.add_patch(Rectangle((W_ + 6, H_ - 8 - 6 * i), 5, 2.4, fc=col, ec="none"))
        ax.text(W_ + 13, H_ - 6.8 - 6 * i, txt, fontsize=7.5, va="center")
    ax.text(W_ + 6, H_ - 44, "widths: 24 V input 2.0 to 2.4 mm,\nmotors 1.0 mm, supplies 0.6 mm,\nplane stubs 0.4 mm, signals 0.25 mm\n\nclearance 0.2 mm\nvias 0.8 / 0.4 mm, power 1.0 / 0.6 mm\n\n"
            "checked by KiCad 10:\nno clearance error,\nno unconnected pad", fontsize=7.2, va="top", linespacing=1.45)
    pdf.savefig(fig)
    fig.savefig(os.path.join(OUT, "GB16_Controller_P1_routing.png"), dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    path = os.path.join(OUT, "GB16_Controller_P1_drawings.pdf")
    with PdfPages(path) as pdf:
        block_diagram(pdf)
        layout(pdf)
        connectors(pdf)
        modules(pdf)
        rails(pdf)
        routing(pdf)
    print("wrote", path)
