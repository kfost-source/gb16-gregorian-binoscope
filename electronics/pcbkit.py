"""
pcbkit.py -- a small board-design kit: parts, pins, nets, electrical rule checks, and writers for the parts list,
the netlist and a KiCad board file.

KiCad is not needed to run it.  The design lives in Python (gb16_controller.py): every part is declared with its pins
and what each pin is (power in, output, input ...), every connection is a named net, and check() applies the rules a
schematic editor's electrical rule check applies, plus voltage and current checks that an editor does not make:

  - every pin is on exactly one net or is marked not-connected on purpose
  - no net with a single pin; no two outputs driving one net; every input is driven (by an output, a pull resistor
    or a connector); every power net has a source
  - no pin sees more than its rated voltage; each supply rail carries no more than its source can give

Pin kinds: "pwr_in", "pwr_out", "in", "out", "io", "oc" (open drain), "passive", "nc".
Dimensions in millimetres.  Board origin at its lower left corner, x to the right, y up, seen from the top.
"""
import csv
import math
import uuid


# ------------------------------------------------------------------------------------------------ footprints
class Pad:
    def __init__(self, num, x, y, shape="circle", size=(1.7, 1.7), drill=1.0, smd=False):
        self.num, self.x, self.y, self.shape, self.size, self.drill, self.smd = str(num), x, y, shape, size, drill, smd


class Footprint:
    """Pads in the footprint's own frame (pin 1 at or near the origin), a body box and a body height for the 3D model."""

    def __init__(self, name, pads, body, height, origin_note=""):
        self.name, self.pads, self.body, self.height = name, pads, body, height          # body = (x0, y0, x1, y1)


def header(rows, cols, pitch=2.54, name=None, drill=1.0, pad=1.7, height=8.5, numbering="zigzag"):
    """Pin header or socket, cols long (x) and rows wide (y, downward).  Pin 1 at the origin."""
    pads = []
    n = 0
    if numbering == "zigzag":
        for c in range(cols):
            for r in range(rows):
                n += 1
                pads.append(Pad(n, c * pitch, -r * pitch, "rect" if n == 1 else "circle", (pad, pad), drill))
    else:                                               # "dip": down one row, back up the other
        for c in range(cols):
            n += 1
            pads.append(Pad(n, c * pitch, 0.0, "rect" if n == 1 else "circle", (pad, pad), drill))
        for c in range(cols - 1, -1, -1):
            n += 1
            pads.append(Pad(n, c * pitch, -(rows - 1) * pitch, "circle", (pad, pad), drill))
    h = pitch / 2
    return Footprint(name or f"Header_{rows}x{cols:02d}_P{pitch}", pads, (-h, -(rows - 1) * pitch - h, (cols - 1) * pitch + h, h), height)


def terminal(n, pitch=5.08, name=None, depth=8.2, height=10.0, drill=1.3, pad=2.6):
    """Pluggable terminal block header, n ways in a row along x; pin 1 at the origin; the plug enters from -y."""
    pads = [Pad(i + 1, i * pitch, 0.0, "rect" if i == 0 else "circle", (pad, pad), drill) for i in range(n)]
    return Footprint(name or f"Terminal_1x{n:02d}_P{pitch}", pads, (-pitch / 2, -depth + 2.0, (n - 1) * pitch + pitch / 2, 2.0), height)


def soic(n, pitch=1.27, span=5.4, name=None, body_w=3.9, height=1.75, pad=(1.55, 0.6)):
    """Two-row gull-wing package; pin 1 at the upper left pad; rows along y, span between pad centres along x."""
    half = n // 2
    pads = []
    for i in range(half):
        pads.append(Pad(i + 1, 0.0, -i * pitch, "rect", pad, 0.0, True))
    for i in range(half):
        pads.append(Pad(half + i + 1, span, -(half - 1 - i) * pitch, "rect", pad, 0.0, True))
    return Footprint(name or f"SOIC-{n}", pads, ((span - body_w) / 2, -(half - 1) * pitch - 0.9, (span + body_w) / 2, 0.9), height)


def chip(code="0805", height=None):
    """Two-pad chip part; pad 1 at the origin, pad 2 along +x."""
    dims = {"0603": (1.6, 0.8, 1.6, (0.9, 0.95), 0.8), "0805": (2.0, 1.25, 1.9, (1.0, 1.3), 0.9), "1206": (3.2, 1.6, 2.9, (1.15, 1.7), 1.0),
            "1210": (3.2, 2.5, 2.9, (1.15, 2.6), 1.8), "2512": (6.3, 3.2, 5.9, (1.4, 3.3), 0.7), "SMA": (4.3, 2.6, 4.0, (2.0, 1.8), 2.3),
            "SMC": (7.0, 6.0, 6.9, (2.6, 3.3), 2.5), "SOD-123": (2.7, 1.6, 3.3, (0.9, 1.2), 1.2)}
    length, width, span, pad, h = dims[code]
    return Footprint(code, [Pad(1, 0.0, 0.0, "rect", pad, 0.0, True), Pad(2, span, 0.0, "rect", pad, 0.0, True)],
                     ((span - length) / 2, -width / 2, (span + length) / 2, width / 2), height or h)


def sot23(n=3, name=None):
    """SOT-23-3/5/6: pin 1 at the origin (lower left pad), pads along x at 0.95 pitch, rows 2.6 apart."""
    if n == 3:
        pads = [Pad(1, 0.0, 0.0, "rect", (0.6, 1.1), 0.0, True), Pad(2, 1.9, 0.0, "rect", (0.6, 1.1), 0.0, True), Pad(3, 0.95, 2.4, "rect", (0.6, 1.1), 0.0, True)]
    else:
        lower = [Pad(i + 1, i * 0.95, 0.0, "rect", (0.6, 1.1), 0.0, True) for i in range(3)]
        upper_x = (1.9, 0.0) if n == 5 else (1.9, 0.95, 0.0)
        upper = [Pad(4 + i, x, 2.6, "rect", (0.6, 1.1), 0.0, True) for i, x in enumerate(upper_x)]
        pads = lower + upper
    return Footprint(name or f"SOT-23-{n}", pads, (-0.5, 0.45, 2.4, 2.05), 1.15)


def radial(diameter, pitch, height, name=None, drill=0.9, pad=1.8):
    """Radial electrolytic capacitor: pad 1 (+) at the origin, pad 2 along +x."""
    return Footprint(name or f"CP_Radial_D{diameter}_P{pitch}", [Pad(1, 0.0, 0.0, "rect", (pad, pad), drill), Pad(2, pitch, 0.0, "circle", (pad, pad), drill)],
                     (pitch / 2 - diameter / 2, -diameter / 2, pitch / 2 + diameter / 2, diameter / 2), height)


def dual_row(name, n, row, height, pitch=2.54, over=(1.3, 1.3), drill=1.0, pad=1.7):
    """A plug-in module on two rows of pins: pads L1..Ln down the left row (x = 0) and R1..Rn down the right row (x = row).
    over: how far the module board reaches beyond the first and beyond the last pin."""
    pads = [Pad(f"L{i + 1}", 0.0, -i * pitch, "rect" if i == 0 else "circle", (pad, pad), drill) for i in range(n)]
    pads += [Pad(f"R{i + 1}", row, -i * pitch, "circle", (pad, pad), drill) for i in range(n)]
    return Footprint(name, pads, (-1.27, -(n - 1) * pitch - over[1], row + 1.27, over[0]), height)


def sip(n, name, body_w, body_d, height, pitch=2.54, drill=1.0, pad=1.7):
    """Single-in-line module standing on n pins along x; pin 1 at the origin; body centred on the pins."""
    pads = [Pad(i + 1, i * pitch, 0.0, "rect" if i == 0 else "circle", (pad, pad), drill) for i in range(n)]
    cx = (n - 1) * pitch / 2
    return Footprint(name, pads, (cx - body_w / 2, -body_d / 2, cx + body_w / 2, body_d / 2), height)


def custom(name, pads, body, height):
    return Footprint(name, [Pad(*p) if not isinstance(p, Pad) else p for p in pads], body, height)


# ------------------------------------------------------------------------------------------------ parts and nets
class Part:
    def __init__(self, ref, value, footprint, pins, mpn="", maker="", sheet="", note="", fit=True, vmax=None, **extra):
        self.ref, self.value, self.fp, self.mpn, self.maker, self.sheet, self.note, self.fit = ref, value, footprint, mpn, maker, sheet, note, fit
        # pins: {number: (name, kind)} or {number: (name, kind, vmax)}
        self.pins = {}
        for num, spec in pins.items():
            name, kind = spec[0], spec[1]
            self.pins[str(num)] = dict(name=name, kind=kind, vmax=(spec[2] if len(spec) > 2 else vmax), net=None)
        self.x = self.y = self.rot = None
        self.side = "top"
        self.extra = extra
        fp_nums = {p.num for p in footprint.pads}
        missing = [n for n in self.pins if n not in fp_nums]
        if missing:
            raise ValueError(f"{ref}: pins {missing} have no pad in footprint {footprint.name}")

    def pin(self, key):
        """Pin number from a number or a pin name."""
        key = str(key)
        if key in self.pins:
            return key
        hits = [n for n, p in self.pins.items() if p["name"] == key]
        if len(hits) != 1:
            raise KeyError(f"{self.ref}: pin '{key}' " + ("not found" if not hits else "is ambiguous"))
        return hits[0]


class Board:
    def __init__(self, name, size, layers=4):
        self.name, self.size, self.layers = name, size, layers
        self.parts, self.nets, self.holes, self.notes = {}, {}, [], []
        self.extras = []
        self.rails = {}                                  # net name -> dict(volts, source_amps)
        self.loads = []                                  # (rail, amps, what)

    # -------------------------------------------------------------------------------------------- building
    def add(self, ref, value, footprint, pins, **kw):
        if ref in self.parts:
            raise ValueError(f"duplicate reference {ref}")
        self.parts[ref] = Part(ref, value, footprint, pins, **kw)
        return self.parts[ref]

    def two(self, ref, value, fp, sheet="", **kw):
        """A two-pin passive part."""
        return self.add(ref, value, fp, {1: ("1", "passive"), 2: ("2", "passive")}, sheet=sheet, **kw)

    def diode(self, ref, value, fp, sheet="", **kw):
        """A diode on a two-pad footprint: pad 1 is the cathode (K), pad 2 the anode (A), as on the footprints of every library."""
        return self.add(ref, value, fp, {1: ("K", "passive"), 2: ("A", "passive")}, sheet=sheet, **kw)

    def extra(self, quantity, value, maker="", mpn="", note=""):
        """A line of the parts list that is not a part on the board: sockets, plugs, fuses, heat sinks, fixings."""
        self.extras.append((quantity, value, maker, mpn, note))

    def net(self, name, *nodes, volts=None):
        """Connect pins ("U1.3" or "U1.VCC") on a named net.  May be called several times for one net."""
        n = self.nets.setdefault(name, dict(nodes=[], volts=volts))
        if volts is not None:
            n["volts"] = volts
        for node in nodes:
            ref, key = node.split(".", 1)
            if ref not in self.parts:
                raise KeyError(f"net {name}: no part {ref}")
            part = self.parts[ref]
            num = part.pin(key)
            if part.pins[num]["net"] not in (None, name):
                raise ValueError(f"{ref}.{num} ({part.pins[num]['name']}) is already on net {part.pins[num]['net']}, cannot join {name}")
            if part.pins[num]["net"] is None:
                part.pins[num]["net"] = name
                n["nodes"].append((ref, num))
        return name

    def nc(self, *nodes):
        for node in nodes:
            ref, key = node.split(".", 1)
            part = self.parts[ref]
            part.pins[part.pin(key)]["net"] = "~NC"

    def rail(self, name, volts, source_amps):
        self.rails[name] = dict(volts=volts, amps=source_amps)
        self.nets.setdefault(name, dict(nodes=[], volts=volts))["volts"] = volts

    def load(self, rail, amps, what):
        self.loads.append((rail, amps, what))

    def place(self, ref, x, y, rot=0, side="top"):
        p = self.parts[ref]
        p.x, p.y, p.rot, p.side = x, y, rot, side

    def hole(self, x, y, drill=3.2, pad=6.0):
        self.holes.append((x, y, drill, pad))

    # -------------------------------------------------------------------------------------------- geometry
    def pad_xy(self, part, pad):
        a = math.radians(part.rot or 0)
        px, py = (pad.x, pad.y) if part.side == "top" else (-pad.x, pad.y)
        return part.x + px * math.cos(a) - py * math.sin(a), part.y + px * math.sin(a) + py * math.cos(a)

    def body_box(self, part, margin=0.0):
        x0, y0, x1, y1 = part.fp.body
        if part.side != "top":
            x0, x1 = -x1, -x0
        a = math.radians(part.rot or 0)
        pts = [(part.x + x * math.cos(a) - y * math.sin(a), part.y + x * math.sin(a) + y * math.cos(a)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        # pads count too
        pts += [self.pad_xy(part, p) for p in part.fp.pads]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin

    # -------------------------------------------------------------------------------------------- checks
    def check(self):
        """Electrical rule check and placement check.  Returns a list of findings (strings); empty means clean."""
        bad = []
        for ref, part in self.parts.items():
            for num, pin in part.pins.items():
                if pin["net"] is None and pin["kind"] != "nc":
                    bad.append(f"{ref}.{num} ({pin['name']}) is not connected and not marked as unused")
        for name, net in self.nets.items():
            nodes = net["nodes"]
            kinds = [self.parts[r].pins[n]["kind"] for r, n in nodes]
            if len(nodes) < 2:
                bad.append(f"net {name} has {len(nodes)} pin" + ("" if len(nodes) == 1 else "s"))
                continue
            outs = [f"{r}.{n}" for (r, n), k in zip(nodes, kinds) if k == "out"]
            if len(outs) > 1:
                bad.append(f"net {name}: more than one output drives it ({', '.join(outs)})")
            pouts = [f"{r}.{n}" for (r, n), k in zip(nodes, kinds) if k == "pwr_out"]
            if len(pouts) > 1:
                bad.append(f"net {name}: more than one power source ({', '.join(pouts)})")
            if "pwr_in" in kinds and not pouts and "passive" not in kinds:
                bad.append(f"net {name}: power pins with nothing feeding them")
            if "in" in kinds and not (set(kinds) & {"out", "io", "oc", "passive", "pwr_out"}):
                bad.append(f"net {name}: inputs with nothing driving them")
            if "oc" in kinds and "out" not in kinds and "passive" not in kinds and "io" not in kinds:
                bad.append(f"net {name}: open-drain output without a pull-up")
            v = net.get("volts")
            if v is not None:
                for r, n in nodes:
                    vm = self.parts[r].pins[n]["vmax"]
                    if vm is not None and v > vm + 1e-9:
                        bad.append(f"net {name} is at {v:g} V but {r}.{n} ({self.parts[r].pins[n]['name']}) is rated {vm:g} V")
        for rail, spec in self.rails.items():
            total = sum(a for r, a, w in self.loads if r == rail)
            if total > spec["amps"] + 1e-9:
                bad.append(f"rail {rail}: loads add up to {total:.2f} A, the source gives {spec['amps']:.2f} A")
        # placement: everything placed, inside the board, no two bodies overlapping on the same side, holes kept clear
        placed = [p for p in self.parts.values() if p.fit]
        for p in placed:
            if p.x is None:
                bad.append(f"{p.ref} is not placed")
        placed = [p for p in placed if p.x is not None]
        boxes = {p.ref: self.body_box(p) for p in placed}
        w, h = self.size
        for p in placed:
            x0, y0, x1, y1 = boxes[p.ref]
            over = p.extra.get("overhang", 0.0)
            if x0 < -over - 1e-6 or y0 < -over - 1e-6 or x1 > w + over + 1e-6 or y1 > h + over + 1e-6:
                bad.append(f"{p.ref} reaches outside the board ({x0:.1f}, {y0:.1f}) to ({x1:.1f}, {y1:.1f})")
            for hx, hy, drill, pad in self.holes:
                if x0 - pad / 2 < hx < x1 + pad / 2 and y0 - pad / 2 < hy < y1 + pad / 2:
                    bad.append(f"{p.ref} covers the mounting hole at ({hx:g}, {hy:g})")
        refs = sorted(boxes)
        for i, a in enumerate(refs):
            for b in refs[i + 1:]:
                pa, pb = self.parts[a], self.parts[b]
                if pa.side != pb.side:
                    continue
                if pa.extra.get("under") == b or pb.extra.get("under") == a:
                    continue                                   # a part that sits under a socketed module on purpose
                ax0, ay0, ax1, ay1 = boxes[a]
                bx0, by0, bx1, by1 = boxes[b]
                if ax0 < bx1 - 0.05 and bx0 < ax1 - 0.05 and ay0 < by1 - 0.05 and by0 < ay1 - 0.05:
                    bad.append(f"{a} and {b} overlap on the {pa.side} side")
        return bad

    def rail_table(self):
        rows = []
        for rail, spec in self.rails.items():
            items = [(a, w) for r, a, w in self.loads if r == rail]
            rows.append((rail, spec["volts"], spec["amps"], sum(a for a, w in items), items))
        return rows

    # -------------------------------------------------------------------------------------------- writers
    def bom(self, path):
        groups = {}
        for p in self.parts.values():
            if not p.fit:
                continue
            key = (p.value, p.mpn, p.maker, p.fp.name, p.note)
            groups.setdefault(key, []).append(p.ref)

        def order(refs):
            r = refs[0]
            return ("".join(c for c in r if c.isalpha()), int("".join(c for c in r if c.isdigit()) or 0))
        rows = sorted(groups.items(), key=lambda kv: order(sorted(kv[1], key=lambda r: (len(r), r))))
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["references", "quantity", "value", "manufacturer", "part number", "footprint", "note"])
            for (value, mpn, maker, fp, note), refs in rows:
                refs = sorted(refs, key=lambda r: (len(r), r))
                w.writerow([" ".join(refs), len(refs), value, maker, mpn, fp, note])
            for quantity, value, maker, mpn, note in self.extras:
                w.writerow(["", quantity, value, maker, mpn, "", note])
        return len(rows) + len(self.extras), sum(len(r) for r in groups.values())

    def netlist_csv(self, path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["net", "volts", "pins"])
            for name in sorted(self.nets):
                net = self.nets[name]
                w.writerow([name, "" if net.get("volts") is None else net["volts"],
                            " ".join(f"{r}.{n}({self.parts[r].pins[n]['name']})" for r, n in net["nodes"])])

    def kicad_netlist(self, path):
        """Netlist in KiCad's own format (File > Import > Netlist in the board editor)."""
        out = ['(export (version "E")', "  (components"]
        for p in self.parts.values():
            out.append(f'    (comp (ref "{p.ref}") (value "{p.value}") (footprint "GB16:{p.fp.name}"))')
        out.append("  )")
        out.append("  (nets")
        for i, name in enumerate(sorted(self.nets), start=1):
            out.append(f'    (net (code "{i}") (name "{name}")')
            for r, n in self.nets[name]["nodes"]:
                out.append(f'      (node (ref "{r}") (pin "{n}"))')
            out.append("    )")
        out.append("  )")
        out.append(")")
        open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")

    def kicad_pcb(self, path, tracks=(), zones=()):
        """Board file for KiCad 7 or later: outline, mounting holes, every footprint placed with its nets.
        tracks: list of (net, layer, width, [(x, y), ...]); vias as (net, x, y)."""
        w, h = self.size
        names = [""] + sorted(self.nets)
        code = {n: i for i, n in enumerate(names)}
        Y = lambda y: h - y                                        # KiCad's y axis points down

        def uid():
            return str(uuid.uuid4())
        o = ['(kicad_pcb (version 20221018) (generator "gb16_pcbkit")', '  (general (thickness 1.6))', '  (paper "A4")', "  (layers",
             '    (0 "F.Cu" signal)']
        if self.layers == 4:
            o += ['    (1 "In1.Cu" power)', '    (2 "In2.Cu" power)']
        o += ['    (31 "B.Cu" signal)', '    (36 "B.SilkS" user "B.Silkscreen")', '    (37 "F.SilkS" user "F.Silkscreen")', '    (38 "B.Mask" user)',
              '    (39 "F.Mask" user)', '    (34 "B.Paste" user)', '    (35 "F.Paste" user)', '    (44 "Edge.Cuts" user)', '    (46 "B.CrtYd" user "B.Courtyard")',
              '    (47 "F.CrtYd" user "F.Courtyard")', '    (48 "B.Fab" user)', '    (49 "F.Fab" user)', "  )",
              "  (setup (pad_to_mask_clearance 0.05))"]
        for n in names:
            o.append(f'  (net {code[n]} "{n}")')
        for a, b in (((0, 0), (w, 0)), ((w, 0), (w, h)), ((w, h), (0, h)), ((0, h), (0, 0))):
            o.append(f'  (gr_line (start {a[0]:.3f} {Y(a[1]):.3f}) (end {b[0]:.3f} {Y(b[1]):.3f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (tstamp {uid()}))')
        for i, (hx, hy, drill, pad) in enumerate(self.holes, start=1):
            o += [f'  (footprint "GB16:MountingHole_{drill:g}mm" (layer "F.Cu") (tstamp {uid()}) (at {hx:.3f} {Y(hy):.3f})',
                  f'    (fp_text reference "H{i}" (at 0 -{pad / 2 + 1:.1f}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))) (tstamp {uid()}))',
                  f'    (fp_text value "M3" (at 0 {pad / 2 + 1:.1f}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))) (tstamp {uid()}))',
                  f'    (pad "1" thru_hole circle (at 0 0) (size {pad:g} {pad:g}) (drill {drill:g}) (layers "*.Cu" "*.Mask") (net {code.get("GND", 0)} "{"GND" if "GND" in code else ""}") (tstamp {uid()}))',
                  "  )"]
        for p in self.parts.values():
            if p.x is None or not p.fit:
                continue
            top = p.side == "top"
            lay = "F" if top else "B"
            rot = p.rot or 0
            o.append(f'  (footprint "GB16:{p.fp.name}" (layer "{lay}.Cu") (tstamp {uid()}) (at {p.x:.3f} {Y(p.y):.3f} {rot:g})')
            x0, y0, x1, y1 = p.fp.body
            sx = 1 if top else -1
            o.append(f'    (fp_text reference "{p.ref}" (at {sx * (x0 + x1) / 2:.2f} {-(y1 + 1.2):.2f} {rot:g}) (layer "{lay}.SilkS") (effects (font (size 0.9 0.9) (thickness 0.14)){"" if top else " (justify mirror)"}) (tstamp {uid()}))')
            o.append(f'    (fp_text value "{p.value}" (at {sx * (x0 + x1) / 2:.2f} {-(y0 - 1.2):.2f} {rot:g}) (layer "{lay}.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)){"" if top else " (justify mirror)"}) (tstamp {uid()}))')
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                for layer_, wd in ((f"{lay}.Fab", 0.1), (f"{lay}.CrtYd", 0.05)):
                    o.append(f'    (fp_line (start {sx * ax:.3f} {-ay:.3f}) (end {sx * bx:.3f} {-by:.3f}) (stroke (width {wd}) (type solid)) (layer "{layer_}") (tstamp {uid()}))')
            for pad in p.fp.pads:
                pin = p.pins.get(pad.num)
                net = pin["net"] if pin and pin["net"] not in (None, "~NC") else ""
                nets = f' (net {code[net]} "{net}")' if net else ""
                px, py = sx * pad.x, -pad.y
                if pad.smd:
                    o.append(f'    (pad "{pad.num}" smd {"rect" if pad.shape == "rect" else "roundrect"} (at {px:.3f} {py:.3f} {rot:g}) (size {pad.size[0]:g} {pad.size[1]:g}) '
                             f'(layers "{lay}.Cu" "{lay}.Paste" "{lay}.Mask"){nets} (tstamp {uid()}))')
                else:
                    o.append(f'    (pad "{pad.num}" thru_hole {pad.shape} (at {px:.3f} {py:.3f} {rot:g}) (size {pad.size[0]:g} {pad.size[1]:g}) (drill {pad.drill:g}) '
                             f'(layers "*.Cu" "*.Mask"){nets} (tstamp {uid()}))')
            o.append("  )")
        for item in tracks:
            if len(item) == 3:
                net, vx, vy = item
                o.append(f'  (via (at {vx:.3f} {Y(vy):.3f}) (size 0.8) (drill 0.4) (layers "F.Cu" "B.Cu") (net {code[net]}) (tstamp {uid()}))')
            else:
                net, layer, width, pts = item
                for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                    o.append(f'  (segment (start {ax:.3f} {Y(ay):.3f}) (end {bx:.3f} {Y(by):.3f}) (width {width:g}) (layer "{layer}") (net {code[net]}) (tstamp {uid()}))')
        for net, layer, pts in zones:
            poly = " ".join(f"(xy {x:.3f} {Y(y):.3f})" for x, y in pts)
            o += [f'  (zone (net {code[net]}) (net_name "{net}") (layer "{layer}") (tstamp {uid()}) (hatch edge 0.5)',
                  "    (connect_pads (clearance 0.3))", "    (min_thickness 0.25) (filled_areas_thickness no)",
                  "    (fill yes (thermal_gap 0.4) (thermal_bridge_width 0.5))", f"    (polygon (pts {poly}))", "  )"]
        o.append(")")
        open(path, "w", encoding="utf-8").write("\n".join(o) + "\n")
