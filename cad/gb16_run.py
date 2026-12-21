"""
gb16_run.py -- build the whole GB-16 in FreeCAD, check it, and export it.

Run headless:   freecadcmd.exe cad/gb16_run.py        (settings through environment variables)
    GB16_STEPS = check,export   what to do (default both); "leads" alone runs only the check of the leads (under a minute)
    GB16_ONLY  = mount          leave out the checks of the tube assembly (quick run while working on the mount)
    GB16_LEAD_ENDS = 1          list also how far each lead goes into the parts it ends in

The model is the master for every part of the instrument: the Blender model imports it.

Checks (written to cad/out/checks_rev<REV>.txt and .json):
  0. the leads (soft parts, left out of check 1): each against every solid part.  A lead may enter the plug, gland or
     box it ends in, and share volume with nothing else.  The leads are also in the light-path check
  1. interference between every pair of solids, at 54 / 65 / 76 mm eye spacing (56 before rev H), tube assembly against the mount at
     three altitudes.  No exemption for fasteners: a screw may overlap only the thread of the part it screws into.
  2. light-path clearance: nothing mechanical inside the beam (full 27 mm field + 1 mm)
  3. every threaded fastener: head seated, shank free in its clearance holes, thread engaged, standard length
  4. every part tied to its neighbours by a registered joint, the two parts of each joint actually touching, and
     the whole instrument one connected assembly
  5. named clearances, travel limits, focus travel against the eyepiece barrel, masses and centre of gravity

Revision J (Stage 3 accepted proposals, dvp/stage3/integration/revJ_mech/README.md): cell bases, fine stage, TMDs, jet plates,
hard stops, guard deck, outrigger casters, 22-conductor tube lead and the rest; the manifest carries a 'revJ' block (jets,
supply lead lengths, stop angles, cell-base pads, stage outline) for the checks in that folder.

Revision K (Stage 4: dvp/stage4/revK/README.md): D-028 mount mass reduction (P4-MASS-1..4), TMD x pair re-tuned to the D-028 mount,
stops at -150 deg with soft pads and the anvil turned 6.2 deg (P4-INT-1..3), countersunk rib screws (P4-INT-4), conic M1/M2 (P4-INT-20),
lead branches, strap jacks, structure sensors, weather probe, column control box (P4-INT-22, 40..49, P4-FW-3), red indicators
(P4-INT-60), cable density, finishes and mass allowance (P4-INT-70..73); interference tolerance 0.05 mm3 for solid pairs (0.5 for fasteners).

Revision L (Stage 5: dvp/stage5/revL/cad/README.md): D-029 one -5 deg docking anvil on the right arm fitted after docking (keyed, captive screws
into inserts, switch Sw_AnvilPresent and lead Cbl_AnvilSwitch), drive plate slot 72 mm (OI-065), D-030 azimuth clutch 31 N.m, altitude clutch
stop shim (P5-PRD-4), stop-slot guards (P5-SAF-9), column gaiter and low axis 1384 mm (P5-SAF-10), handles 25 x 3 (P5-SAF-11), lid gasket and
bonding studs (P5-SAF-16), ferrites (P5-SAF-15), 17 labels (P5-SAF-18), material texts (P5-SAF-19), drains and drip lips (P5-ENV-6), M2
transport lock (P5-ENV-3), stronger M3/M5 springs (P5-ENV-2), one 24-contact tube connector (P5-ENV-7), tooling-ball holes (P5-PRD-5);
packaging, covers, tie-downs, ramps and chair as BOM lines; the prototype-only controller lines in BOM_Prototype_rev<REV>.csv.

Revision M (Stage 6: dvp/stage6/revM/cad/README.md, interface dvp/stage6/revM/INTERFACE_revM.md): red-dot finder on a top-centre shoe, added before
the balance is taken so the trunnions follow it (P6-CX-1, option a); captive bearing-cap screws, tool roll, docked storage (P6-CX-2); hand lock-wheels
and a tray bubble level (P6-CX-3); floor cups (P6-CX-4) and fan plugs (P6-CX-5) as BOM lines; stop-zone pad Fork_DogPathPad_L (P6-DEC-1); one mains
cord: load-priority switch, 24 V column lead and COLUMN_INHIBIT lead (P6-DEC-2); industrial adaptor and wired handset (P6-DEC-3); tie-down kit
standard, >= 500 N (P6-DEC-4); eyepiece-clamp lever moved 20 mm out from the focus ring (OI-034, REQ-ME-011).
"""
import itertools
import json
import math
import os
import sys
import time
import traceback

import FreeCAD as App

if getattr(App, "_gb16_started", False):          # freecadcmd re-runs a script that raised; do not
    raise SystemExit
App._gb16_started = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import Part
import MeshPart
from gb16_lib import V, mirror_x, moved, com, density, Assembly, place, rot_x, shift
from gb16_fasteners import Fasteners, audit, TAP
from gb16_fold import Geo, build_fold, beam_legs
from gb16_curved import build_curved
from gb16_structure import build_structure, add_handles, add_trunnions, add_finder
from gb16_mountcad import build_mount, XT, RAKE, DROP, FOOT_RISE
from gb16_drives import alt_drive_tube_side, A_ALT, A_AZ
from gb16_harness import tube_internal, tube_trunk, bridge_branches

REV = "M"
MASS_ALLOWANCE_KG = 0.666        # rev K (Stage 4 P4-INT-73): not-modelled mass still outside the CAD after P4-INT-70..72 [EST]: cable ties and clips 0.10 kg,
                                 # heaviest supplied eyepiece pair over the drawn 24 mm pair 2 x 0.145 = 0.29 kg (OI-033); dvp/stage4/revK/README.md
                                 # rev L: + 0.14 kg [EST] of rev L items on the instrument that are BOM lines only: tethered eyepiece caps 0.06 (P5-SAF-6),
                                 # two M4 eye studs and lanyard clips 0.02, ten drain plugs 0.02 (P5-ENV-6), three bonding leads 0.045 (P5-SAF-16)
                                 # rev M: + 0.136 kg [EST] of rev M items on the instrument that are BOM lines only: four DIN 6799 rings of the captive
                                 # bearing-cap screws 0.008 (P6-CX-2), four keyed fan plug pairs 0.008 (P6-CX-5), the 2.5 m coiled lead of the wired
                                 # handset 0.12 (P6-DEC-3; the pendant itself is drawn, Fork_Handset 0.25 kg)
# rev K: BOM lines with no solid in the model (assembly, part, quantity, kind, material, standard / spec, note).  Their mass is not in the instrument mass.
_EP = ("matched pair: focal lengths within 0.2 %, barrel diameters within 0.004 mm, optical axis centred within 0.005 mm, 1.25 in barrel, body <= 48 mm "
       "over its whole height (docs/Eyepiece_Purchase_Spec.md) [HUMAN product choice, OI-033]")
BOM_EXTRA = [("Eyepieces", f"Eyepiece pair {f} mm (supplied set)", 1, "bought (supplied)", "-", f"{f} mm, {m}x, {af} deg apparent field assumed, field stop {fs} mm; " + _EP,
              "rev K (Stage 4 OI-033): one of the six pairs supplied (REQ-PD-002, docs/Engineering_Summary.md section 2)"
              + ("; this is the pair drawn in the model (unit 'Eyepiece 24 mm'), its mass is counted there" if f == 24 else
                 "; not drawn: one pair is in the focusers at a time, the drawn 24 mm pair stands for it; mass difference in the allowance"))
             for f, m, af, fs in ((40, 132, 43, 27.0), (32, 165, 52, 27.0), (24, 220, 68, 27.0), (19, 278, 68, 22.5), (13, 406, 82, 18.6), (10, 528, 72, 12.6))] + [
    # rev L (P5-ENV-1): packaging set
    ("Packaging", "Crate A, tube on its cart", 1, "bought", "-", "Skidded plywood crate, roll-out ramp door, about 2.2 m high at altitude 0, floating inner deck on four "
     "316 x 316 x 150 mm cushion pads (secant 0.076 MPa class), 100 mm side pads, ISTA 3B qualified (rev M, D-033) [HUMAN: crate drawing, supplier cushion curve, "
     "ISTA 3B test]; rev M: about 60 mm more height for the finder (OI-R11-10) [HUMAN]",
     "rev L (P5-ENV-1): payload about 194 kg + crate about 60 kg [EST]; 8.0 g at the tube for a 300 mm drop [CALC], 11.4 g [SIM]"),
    ("Packaging", "Crate M, mount", 1, "bought", "-", "Skidded crate, mount on its casters, column down, casters locked, floating deck on cushion pads, ISTA 3B qualified "
     "(rev M, D-033) [HUMAN: ISTA 3B test]; the mains adaptor travels fitted to the column bracket (rev M, D-R11-5)",
     "rev L (P5-ENV-1): about 151 kg + crate [CALC from manifest groups / EST]"),
    ("Packaging", "Carton C, accessories", 1, "bought", "-", "Double-wall carton with foam inserts: eyepiece pairs, wired handset, covers, ramps, tie-down kit, tool roll, "
     "folded observing chair; ISTA 3A (< 30 kg) [HUMAN: carton mass with the chair to be confirmed]",
     "rev L (P5-ENV-1); rev M (R11 box findings): the mains adaptor is fitted at the factory to the column bracket (not in the carton); chair and tool roll "
     "listed here; tie-down kit standard (P6-DEC-4)"),
    ("Packaging", "Floating inner deck", 2, "bought", "-", "Plywood deck 25 kg [EST] with tie-down points and rubber blocks (crates A and M) [HUMAN]", "rev L (P5-ENV-1)"),
    ("Packaging", "Cushion pad 316 x 316 x 150 mm", 8, "bought", "-", "PE or PU foam, secant-modulus design target 0.076 MPa, static stress 4.8 kPa [HUMAN: supplier cushion curve]",
     "rev L (P5-ENV-1): four under each deck"),
    ("Packaging", "Side cushion pad 100 mm", 8, "bought", "-", "PE foam, 100 mm thick [HUMAN]", "rev L (P5-ENV-1)"),
    ("Packaging", "Desiccant 1 kg with humidity indicator card", 3, "bought", "-", "Silica gel 1 kg bag per package, humidity indicator card [HUMAN]", "rev L (P5-ENV-1, P5-ENV-4)"),
    # rev L (P5-ENV-4, P5-SAF-6): covers and caps
    ("Covers", "Front aperture cap", 2, "bought", "-", "Slip-on cap for the front ring, about 510 mm [CALC from the tube outline], printed L3 sun warning (SUN pictogram, "
     "'Front cover ON in daylight') [HUMAN]", "rev L (P5-ENV-4, P5-SAF-6): stored off the instrument when observing; lanyard clip to the handle; about 0.5 kg each [EST]"),
    ("Covers", "Lanyard for front cap", 2, "bought", "-", "Lanyard with clip to the handle [HUMAN]", "rev L (P5-SAF-6)"),
    ("Covers", "Eye stud M4 on the front bridge", 2, "bought", "-", "Eye stud M4, stainless, in a tapped hole of Front_Bridge (not drawn) [HUMAN]", "rev L (P5-SAF-6): anchors the cap lanyards"),
    ("Covers", "Eyepiece cap, tethered", 2, "bought", "-", "Push-on cap for the 1.25 in eyepieces, with a tether to the focuser [HUMAN]", "rev L (P5-SAF-6, P5-ENV-4): 0.06 kg the pair in the allowance [EST]"),
    ("Covers", "Tube cover", 1, "bought", "-", "Fitted water-resistant cover over the tube assembly, drip hem, drawstring under the housing [HUMAN: fabric hydrostatic rating]",
     "rev L (P5-ENV-4): mandatory at the horizon park (the top slot field faces up)"),
    # rev L (P5-ENV-5): park and tie-downs (manual: docs/User_Manual_Wind_Warning.md)
    ("Accessories", "Tie-down kit", 1, "bought", "-", "Standard equipment (D-034): three ratchet straps to the fork cross-beam ends and the pier, three screw-in ground "
     "anchors, each strap and anchor rated >= 500 N (rev M, P6-DEC-4; rev L >= 400 N) [HUMAN part, H-P6-3]",
     "rev M (P6-DEC-4): packed in carton C, about 2.1 kg [EST], not counted in REQ-PD-007; fitted whenever the instrument is left parked outdoors; "
     "factor >= 1.5 up to Cd 2.2 needs 396 N per anchor at the 1 deg park [CALC, dvp/stage6/decisions]"),
    # rev M (P6-CX-2, P6-CX-4, P6-CX-5): BOM lines with no solid
    ("Accessories", "Tool roll", 1, "bought", "-", "Tool roll with ball-end hex keys 8, 5, 4 and 1.5 mm (bearing caps M10, docking anvil M6, encoder cup M5 / "
     "stop guards M4, set screws) [HUMAN part]", "rev M (P6-CX-2, OI-R11-5): packed in carton C, not counted in REQ-PD-007"),
    ("Accessories", "Home floor cup x3 with template (optional)", 1, "bought (optional)", "-", "Three anchored floor cups for the levelling feet and a drilling "
     "template, for a fixed home site [HUMAN part]", "rev M (P6-CX-4): optional site kit, about 0.75 kg [EST], not on the instrument; the firmware 'keep the "
     "pointing model' part is not in rev M (OnStepX setting to be confirmed [HUMAN])"),
    ("Mount", "Retaining ring DIN 6799 for the captive bearing-cap screws", 4, "bought", "stainless", "DIN 6799 - 8 (for the relieved M10 shank) [HUMAN: ring size "
     "to the relieved shank]", "rev M (P6-CX-2): one under the head of each Scr_BearingCap_*; not drawn; 2 g each in the mass allowance"),
    ("Fans", "Inline 4-pin keyed connector pair, IP67", 4, "bought", "-", "Keyed 4-pin inline plug and socket, IP67, for 0.25 mm2 fan leads [HUMAN part; IP at "
     "the bulkhead HUMAN]", "rev M (P6-CX-5): one per fan, at the fan frame; the user can swap a fan; not drawn, 2 g each in the mass allowance"),
    # rev L (P5-ENV-6): drain plugs
    ("Housing", "Breather / drain plug", 10, "bought", "-", "Vented drain plug for 5 mm (6 off) and 4 mm (4 off) holes in Housing_Bulkhead, light-tight [HUMAN part]",
     "rev L (P5-ENV-6): in the bulkhead drains (G.drains); not drawn; mass in the allowance"),
    # rev L (P5-SAF-16): bonding leads
    ("Controller", "Bonding lead 1.5 mm2 green-yellow", 3, "bought", "-", "Bonding lead 1.5 mm2, green-yellow, ring terminals M5, 0.3 m [HUMAN]: box stud to board 0 V, "
     "box to beam stud, beam to pier flange stud (via the slip-ring bonding conductor)", "rev L (P5-SAF-16, ICD R-ME-05): not drawn; mass in the allowance"),
    # rev L (OI-066): ramps and observing chair
    ("Accessories", "Caster ramp", 3, "bought", "-", "HDPE ramp 80 x 90 x 12 mm, 1:6 slope over 72 mm, 18 mm landing, anti-slip base, for a 10 mm step (D-026) [HUMAN part]",
     "rev L (OI-066): drawn in cad/out/GB16_Cart_revL (Acc_Ramp_1..3); push per wheel (W/3)(1/6 + 0.02), 152 N at the rev L mass [CALC, dvp/stage5/revL/cad/ramp/ramp_L.py]"),
    ("Accessories", "Observing chair", 1, "bought", "-", "Adjustable observing chair, seat 400-700 mm, stable on lawn [HUMAN product choice, D-025]",
     "rev L (OI-066): seat range needed 418-693 mm at rev K (dvp/stage3/mount_ergo r56) [CALC]; the 8 mm higher low axis of rev L moves the lower end up by up to 8 mm [EST]; "
     "rev M (R11 box finding): packed folded in carton C"),
    # rev L (P5-SAF-18): labels not on the instrument
    ("Labels", "Label L3 on the front caps", 2, "bought", "-", "Printed or moulded SUN warning on each front aperture cap, 120 mm (LABELS.md) [HUMAN]", "rev L (P5-SAF-5)"),
    ("Labels", "Label L12 mains cord tag", 1, "bought", "-", "Cord tag 40 x 70 mm, 150 mm from the plug, on the mains lead of the adaptor [HUMAN supplier]",
     "rev L (P5-SAF-18); rev M (D-036): one mains cord, so one tag (rev L 2)"),
    ("Labels", "Label L13 carton warning", 3, "bought", "-", "Not a toy / small parts / supervision, on each package and in the manual [HUMAN]", "rev L (P5-SAF-18)"),
    ("Labels", "Label L14 Prop 65", 0, "bought", "-", "California Proposition 65 short-form warning, only if P5-SAF-19 does not remove the listed substances [HUMAN: OEHHA wording]",
     "rev L (P5-SAF-18): quantity 0 unless needed"),
    ("Labels", "Label L16 battery marks", 0, "bought", "-", "Battery marks inside the handset battery cover (separate collection, chemistry, capacity) [HUMAN supplier]",
     "rev L (P5-SAF-18); rev M (P6-DEC-3, D-033): quantity 0, the wired handset has no battery"),
]
# rev L (Stage 5 item 7): the three prototype-only controller lines are not in the production BOM; they are written to BOM_Prototype_rev<REV>.csv
BOM_PROTOTYPE = [
    ("Controller", "Box heater 40 W (PROTOTYPE ONLY)", 1, "bought (prototype only)", "-",
     "Silicone heater pad 24 V 40 W with adhesive, on the inside of the lid of Ctl_Box; fed upstream of the board's power switch through its own fuse "
     "and a normally-closed thermostat that opens at +15 C [HUMAN parts]",
     "rev K (Stage 4 D-014 A, P4-ELE): only while the prototype carries a consumer-grade Teensy 4.1 (rated 0 C); warm-up -20 -> +5 C 13.7 min [CALC on EST box model]; "
     "not drawn, not in the instrument mass"),
    ("Controller", "Heater fuse and NC thermostat +15 C (PROTOTYPE ONLY)", 1, "bought (prototype only)", "-",
     "Inline fuse for the 40 W heater (1.6 A at 24 V [EST]) and bimetal thermostat, normally closed, opens at +15 C [HUMAN parts]",
     "rev K (D-014 A): heater feed; not drawn"),
    ("Controller", "Start-up interlock thermostat NO +5 C (PROTOTYPE ONLY)", 1, "bought (prototype only)", "-",
     "Bimetal thermostat, normally open, closes at +5 C, in series with the power-switch line (J2 pin 1) [HUMAN part]",
     "rev K (D-014 A): the board cannot be switched on until the box is at +5 C; not drawn"),
]
STEPS = os.environ.get("GB16_STEPS", "check,export").split(",")
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, f"{'checks' if 'check' in STEPS else ('leads' if STEPS == ['leads'] else 'export')}_rev{REV}.txt"), "w", encoding="utf-8")
ALT_DEG, H_AXIS = 38.0, 1500.0
OTA_GROUPS = ("fixed", "fixedL", "car", "foc", "carL", "carR")
DRIVE_ASM = ("Alt_Drive", "Alt_Encoder")        # parts of the altitude drive that sit on the trunnions: they turn with the tube but belong to the mount
SHOW_ENDS = os.environ.get("GB16_LEAD_ENDS", "") == "1"     # list also how far each lead goes into the parts it ends in
FAST = os.environ.get("GB16_ONLY", "") == "mount"   # quick run while working on the mount: tube-assembly checks are skipped


def say(*a):
    s = " ".join(str(x) for x in a)
    LOG.write(s + "\n")
    LOG.flush()
    print("[gb16] " + s)
    sys.stdout.flush()


class Item:
    def __init__(self, name, shape, rigid, part):
        self.name, self.shape, self.rigid, self.part = name, shape, rigid, part
        self.kind, self.mat = part.kind, part.mat
        self.bb = shape.BoundBox

    def mass_g(self):
        return self.part.mass_g()


def instantiate(A, G, ipd, focus=None, groups=None):
    """All solids in place for one eye spacing.  focus: drawtube travel from the nominal shoulder position
    (None = where the image actually is at that eye spacing).  Tube-assembly parts are in the telescope frame,
    mount parts in the floor frame."""
    dx = ipd / 2 - G.C0
    f = (ipd - G.IPD_NOM) / 2 if focus is None else focus
    out = []
    for p in A.parts:
        g = p.group
        if groups and g not in groups:
            continue
        if g in ("fixed", "az", "base"):
            out.append(Item(p.name, p.shape, g, p))
        elif g == "fixedL":
            out.append(Item(p.name + "_L", p.shape, "fixed", p))
            out.append(Item(p.name + "_R", mirror_x(p.shape), "fixed", p))
        elif g == "car":
            out.append(Item(p.name + "_L", moved(p.shape, (dx, 0, 0)), "carL", p))
            out.append(Item(p.name + "_R", moved(mirror_x(p.shape), (-dx, 0, 0)), "carR", p))
        elif g == "foc":
            out.append(Item(p.name + "_L", moved(p.shape, V(dx, 0, 0) + G.D6 * f), "focL", p))
            out.append(Item(p.name + "_R", moved(mirror_x(p.shape), V(-dx, 0, 0) + G.D6 * f), "focR", p))
        elif g == "carL":
            out.append(Item(p.name, moved(p.shape, (dx, 0, 0)), "carL", p))
        elif g == "carR":
            out.append(Item(p.name, moved(p.shape, (-dx, 0, 0)), "carR", p))
        else:
            raise ValueError(g)
    return out


def allowed_overlap(a, b):
    """Volume a fastener may share with a part: the thread of the part it screws into, nothing else."""
    for s, q in ((a, b), (b, a)):
        m = s.part.meta
        if m and m["into"] == q.part.name and not m["insert"]:
            d = m["d"]
            return math.pi / 4 * (d * d - TAP[d] ** 2) * (m["eng"] + 0.6) * 1.1 + 0.3
    return 0.0


def interference(items, tol=0.5, only=None, seen=None, tol_solid=0.05):
    """Pairs of solids that overlap.  only(a, b) limits the pairs looked at.  tol: allowed numerical overlap (mm3) of a pair with a threaded
    fastener; tol_solid: of any other pair (rev K, Stage 4 P4-INT-4: 0.05 mm3, was 0.5 for every pair, which hid a 0.14 mm3 screw-head clash)."""
    hits = []
    order = sorted(items, key=lambda i: i.bb.XMin)
    for ia, a in enumerate(order):
        for b in order[ia + 1:]:
            if b.bb.XMin > a.bb.XMax:
                break
            if only and not only(a, b):
                continue
            if "soft" in (a.kind, b.kind) or (a.kind == "context" and b.kind == "context"):
                continue
            if not a.bb.intersect(b.bb):
                continue
            try:
                vol = a.shape.common(b.shape).Volume
            except Exception:
                vol = -1.0
            t_ = tol if (a.part.meta or b.part.meta) else tol_solid
            if vol < 0 or vol > max(t_, allowed_overlap(a, b)):
                hits.append((a.name, b.name, round(vol, 2)))
    return hits


def lead_check(A, items, only=None, tol=0.5, at_end=30.0):
    """The leads are soft parts, which the interference check leaves out.  Here every lead is measured against every solid part.
    A lead may enter the parts it is joined to (plug, gland, clip, the box it ends in) by at_end mm3, and share nothing with any other."""
    ends = {}
    for j in A.joints:
        for a, b in ((j["a"], j["b"]), (j["b"], j["a"])):
            if a.startswith("Cbl_"):
                ends.setdefault(a, set()).add(b)
    hard = [it for it in items if it.kind not in ("soft", "context")]
    leads = [it for it in items if it.part.name.startswith("Cbl_")]
    hits = []
    for c in leads:
        for o in hard:
            if (only and not only(c, o)) or not c.bb.intersect(o.bb):
                continue
            try:
                cm = c.shape.common(o.shape)
                vol = cm.Volume
            except Exception:
                cm, vol = None, -1.0
            if SHOW_ENDS and tol < vol <= at_end and o.part.name in ends.get(c.part.name, ()):
                say(f"    (end)  {c.name} in {o.name}: {vol:.1f} mm3")
            if vol < 0 or vol > (at_end if o.part.name in ends.get(c.part.name, ()) else tol):
                at = com(cm) if (cm is not None and vol > 0) else V(0, 0, 0)
                bb = cm.BoundBox if (cm is not None and vol > 0) else None
                hits.append((c.name, o.name, round(vol, 1), [round(at.x, 1), round(at.y, 1), round(at.z, 1)],
                             [round(q, 1) for q in (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)] if bb else []))
    return leads, hits


def beam_check(items, G, ipd):
    hits, near = [], []
    for sx, tag in ((1, "L"), (-1, "R")):
        for nm, leg in beam_legs(G, ipd / 2, sx):
            bb = leg.BoundBox
            best = (1e9, None)
            for it in items:
                if (it.kind == "soft" and not it.part.name.startswith("Cbl_")) or it.name.startswith("Eyepiece"):
                    continue                          # pads, gaskets and bellows are left out; the leads are not
                if it.kind == "optic" and (it.name[:2] in nm or not it.name.endswith("_" + tag)):
                    continue                          # a mirror belongs in the two legs it joins, and nowhere else
                if not bb.intersect(it.bb):
                    continue
                vol = leg.common(it.shape).Volume
                if vol > 0.05:
                    hits.append((f"{nm} {tag}", it.name, round(vol, 1)))
                else:
                    d = leg.distToShape(it.shape)[0]
                    if d < best[0]:
                        best = (d, it.name)
            near.append((f"{nm} {tag}", best[1], round(best[0] + 1.0, 2)))      # +1: the margin built into the beam solid
    return hits, near


def dist(items, a, b):
    A_ = next(i for i in items if i.name == a)
    B_ = next(i for i in items if i.name == b)
    return A_.shape.distToShape(B_.shape)[0]


def mass_cg(items, sel=lambda it: True):
    m, c = 0.0, V(0, 0, 0)
    for it in items:
        if sel(it):
            mi = it.mass_g()
            if mi > 0:
                m += mi
                c = c + com(it.shape) * mi
    return m, (c * (1.0 / m) if m else c)


def inertia_about(items, point, axis):
    """Moment of inertia (kg.m2) of the items about the line through 'point' along 'axis' (unit vector); mm in, SI out."""
    tot = 0.0
    for it in items:
        m = it.mass_g() / 1000.0
        sols = it.shape.Solids
        vol = sum(s.Volume for s in sols)
        if m <= 0 or vol <= 0:
            continue
        for s in sols:
            ms = m * s.Volume / vol
            c = s.CenterOfMass - point
            d2 = (c - axis * c.dot(axis)).Length ** 2
            own = 0.0
            try:
                mi = s.MatrixOfInertia                          # about the centre of mass, for unit density (mm5)
                w = mi.multVec(axis) - mi.multVec(V(0, 0, 0))
                own = max(w.dot(axis), 0.0) * ms / s.Volume
            except Exception:
                pass
            tot += (ms * d2 + own) * 1e-6
    return tot


def pose(alt_deg, y_cg, z_cg):
    """Telescope frame -> floor frame at the given altitude (azimuth 0)."""
    return shift((0, 0, H_AXIS)).multiply(rot_x(90.0 - alt_deg).multiply(shift((0, -y_cg, -z_cg))))


def main():
    t0 = time.time()
    G = Geo(REV)
    P = json.load(open(os.path.join(HERE, "..", "design", "optical_design.json")))
    A = Assembly()
    F = Fasteners(A)
    build_structure(A, F, G, P)
    build_curved(A, F, G, REV)
    build_fold(A, F, G)
    add_handles(A, F, G)
    tube_internal(A, F, G)                              # junction box, fan, sensor and heater leads: before the balance is taken
    bridge_branches(A, F, G)                            # rev K (P4-INT-22/48, P4-FW-3): fine-stage and strap leads, structure sensors
    add_finder(A, F, G)                                 # rev M (P6-CX-1): before the balance is taken, so the trunnions follow the finder (option a)
    m0, c0 = mass_cg(instantiate(A, G, G.IPD_NOM, groups=OTA_GROUPS))
    y_cg, z_cg = round(c0.y, 1), round(c0.z, 1)
    add_trunnions(A, F, G, y_cg, z_cg)
    n_ota = len(A.parts)
    alt_drive_tube_side(A, F, G, y_cg, z_cg, G.XA + 240.0 + 32.0 + XT)
    n_drive = len(A.parts)
    tube_trunk(A, F, G, y_cg, z_cg, G.XA + 240.0 + 32.0 + XT)          # the lead from the mount, through the left trunnion
    n_ota += len(A.parts) - n_drive
    build_mount(A, F, G, H=H_AXIS, xa=G.XA)
    A.asm = ""
    A.joint("bearing", "Trunnion_Shaft", "Alt_Bearing_L", "60 mm journal in the altitude bearing (both sides)", gap=0.02)
    say(f"GB-16 revision {REV}: {n_ota} part definitions in the tube assembly, {len(A.parts) - n_ota} in the mount, {len(F.rows)} fastener definitions, "
        f"{len(A.joints)} joints   ({time.time() - t0:.0f} s)")
    res = dict(rev=REV, alt_deg=ALT_DEG, h_axis=H_AXIS)
    ota_nom = instantiate(A, G, G.IPD_NOM, groups=OTA_GROUPS)
    mount = instantiate(A, G, G.IPD_NOM, groups=("az", "base"))
    tube_only = lambda it: it.part.asm not in DRIVE_ASM
    m1, c1 = mass_cg(ota_nom, tube_only)
    res["mass"] = dict(ota_g=m1, ota_cg=[c1.x, c1.y, c1.z], trunnion_y=y_cg, trunnion_z=z_cg)
    say(f"tube assembly: {m1 / 1000:.2f} kg, centre of gravity ({c1.x:.2f}, {c1.y:.2f}, {c1.z:.1f}) mm; trunnion axis at y = {y_cg}, z = {z_cg}; "
        f"residual imbalance {m1 / 1000 * 9.81 * math.hypot(c1.y - y_cg, c1.z - z_cg) / 1000:.3f} N.m")

    if "check" in STEPS or "leads" in STEPS:
        # ---- 0: the leads.  First those of the tube against the tube, in its own frame; then everything in place on the mount
        # (tube at the altitude of the export), for the pairs that are not both in the tube
        l1, h1 = lead_check(A, ota_nom)
        Ml = pose(ALT_DEG, y_cg, z_cg)
        posed_all = [Item(it.name, place(it.shape, Ml), "ota", it.part) for it in ota_nom]
        l2, h2 = lead_check(A, posed_all + mount, only=lambda a, b: not (a.rigid == "ota" and b.rigid == "ota"))
        res["leads"] = dict(count=len(l2), hits_tube=h1, hits_mount=h2)
        say(f"leads: {len(l2)} leads measured against every solid part; {len(h1) + len(h2)} places where a lead passes through a part "
            f"or goes deeper into its own end than 30 mm3   ({time.time() - t0:.0f} s)")
        for frame_, hh in (("tube frame", h1), ("floor frame", h2)):
            for h in hh:
                if not (h[0].endswith("_R") and h[1].endswith("_R")):
                    say(f"    LEAD  {h[0]}  x  {h[1]} : {h[2]} mm3 at {h[3]} ({frame_}), box {h[4]}")

    if "check" in STEPS:
        # ---- 1 + 2: interference and light-path clearance over the eye-spacing travel
        res["interference"], res["beam"], res["beam_near"] = {}, {}, {}
        moving = lambda a, b: a.rigid != "fixed" or b.rigid != "fixed"
        for ipd in (() if FAST else (G.IPD_NOM, G.IPD_MIN, G.IPD_MAX)):
            items = ota_nom if ipd == G.IPD_NOM else instantiate(A, G, ipd, groups=OTA_GROUPS)
            hits = interference(items, only=None if ipd == G.IPD_NOM else moving)
            bh, near = beam_check(items, G, ipd)
            res["interference"][str(ipd)] = hits
            res["beam"][str(ipd)] = bh
            res["beam_near"][str(ipd)] = near
            say(f"eye spacing {ipd:.0f} mm: {len(items)} solids in the tube assembly, {len(hits)} interferences, {len(bh)} parts in the light path"
                f"   ({time.time() - t0:.0f} s)")
            for h in hits:
                if not (h[0].endswith("_R") and h[1].endswith("_R")):          # the R side repeats the L side
                    say(f"    INTERFERENCE  {h[0]}  x  {h[1]} : {h[2]} mm3")
            for h in bh:
                say(f"    IN THE BEAM   {h[1]} in leg {h[0]} : {h[2]} mm3")
            for n in near:
                if n[0].endswith("L"):
                    LOG.write(f"    beam {n[0]:12s} closest part {n[1]} at {n[2]:.2f} mm from the 27 mm-field beam\n")
        if not FAST:
            closest = min((n for v in res["beam_near"].values() for n in v), key=lambda n: n[2])
            say(f"closest any part comes to the light path over the whole travel: {closest[1]} at {closest[2]:.2f} mm (leg {closest[0]})")

        # ---- mount by itself, and the tube assembly against the mount at three altitudes
        hits = interference(mount)
        res["interference"]["mount"] = hits
        say(f"mount: {len(mount)} solids, {len(hits)} interferences   ({time.time() - t0:.0f} s)")
        for h in hits:
            say(f"    INTERFERENCE  {h[0]}  x  {h[1]} : {h[2]} mm3")
        near_ota = [it for it in ota_nom if it.name.startswith(("Trunnion", "Scr_Trunnion", "Wsh_Scr_Trunnion", "Housing_Shell", "Lift_Handle", "Scr_Handle",
                                                                 "Housing_Trim", "Tube_L", "Tube_R", "Tube_RearFlange", "Scr_Bulkhead", "Scr_FrontPlate", "Fan_",
                                                                 "Bridge_Box", "Optics_BackPlate", "IPD_Knob", "Eyepiece", "Focuser", "Carriage_Body", "Front_Bridge",
                                                                 "Tube_JunctionBox", "Scr_TubeJunction"))
                    or it.part.asm in DRIVE_ASM]
        res["interference"]["ota_mount"] = {}
        z_low = (1e9, "", 0.0)
        for alt in (0.0, ALT_DEG, 90.0):
            M = pose(alt, y_cg, z_cg)
            posed = [Item(it.name, place(it.shape, M), "ota", it.part) for it in near_ota]
            lo_ = min(posed, key=lambda it: it.shape.BoundBox.ZMin)
            if lo_.shape.BoundBox.ZMin < z_low[0]:
                z_low = (lo_.shape.BoundBox.ZMin, lo_.name, alt)
            hits = interference(posed + mount, only=lambda a, b: (a.rigid == "ota") != (b.rigid == "ota"))
            res["interference"]["ota_mount"][str(alt)] = hits
            say(f"tube assembly against the mount at altitude {alt:.0f} deg: {len(hits)} interferences   ({time.time() - t0:.0f} s)")
            for h in hits:
                say(f"    INTERFERENCE  {h[0]}  x  {h[1]} : {h[2]} mm3")
            if alt == ALT_DEG:
                sh = next(i for i in posed if i.name == "Trunnion_Shaft_L").shape
                res["trunnion_in_bearing_mm"] = [sh.distToShape(next(i for i in mount if i.name == "Alt_Bearing_L").shape)[0],
                                                 next(i for i in posed if i.name == "Trunnion_Shaft_R").shape.distToShape(
                                                     next(i for i in mount if i.name == "Alt_Bearing_R").shape)[0]]
                say(f"trunnion journals in the altitude bearings: gap {res['trunnion_in_bearing_mm'][0]:.3f} / {res['trunnion_in_bearing_mm'][1]:.3f} mm")

        # ---- the drives: how the plate sits on the arm, the two worm gears, and what the drives clear
        mt = {it.name: it.shape for it in mount}
        Mp_ = pose(ALT_DEG, y_cg, z_cg)
        mt.update({it.name: place(it.shape, Mp_) for it in ota_nom if it.part.asm in DRIVE_ASM or it.name.startswith("Trunnion_S")})
        XO_ = G.mount["XI"] + XT
        yp = -G.mount["RAKE"]
        dz = {}
        foot = mt["Alt_DrivePlate"].common(Part.makeBox(1.0, 2000, 2000, V(-XO_ - 1.0, -1000, H_AXIS - 1000)))     # the 1 mm of the plate next to the arm
        dz["alt_plate_area_mm2"] = foot.Volume
        foot.translate(V(1.0, 0, 0))
        over = foot.cut(mt["Fork_Arm_R"]).cut(mt["Fork_BearingCap_R"]).cut(Part.makeCylinder(47.6, 4.0, V(-XO_ - 1, 0, H_AXIS), V(1, 0, 0)))
        over = over.cut(Part.makeBox(4.0, 400, 1.5, V(-XO_ - 1, -200, H_AXIS)))                                    # the pinch gap of the bearing head
        dz["alt_plate_overhang_mm2"] = over.Volume
        arm_ax = V(0, -RAKE, -(DROP - FOOT_RISE))
        arm_ax.normalize()
        dz["alt_plate_overhang_at"] = [[round((s_.CenterOfMass - V(-XO_, 0, H_AXIS)).dot(arm_ax), 1),
                                        round((s_.CenterOfMass - V(-XO_, 0, H_AXIS)).dot(V(0, arm_ax.z, -arm_ax.y)), 1), round(s_.Volume, 1)] for s_ in over.Solids]
        say(f"    overhang (along the arm, across it, mm2): {dz['alt_plate_overhang_at']}")

        def axis_distance(wheel, worm, ax_wheel, ax_worm):
            n = ax_wheel.cross(ax_worm)
            n.normalize()
            return abs((com(mt[worm]) - com(mt[wheel])).dot(n))
        dz["alt_centre_distance_mm"] = axis_distance("Alt_WormWheel", "Alt_Drive_Worm", V(1, 0, 0), V(0, arm_ax.z, -arm_ax.y))
        dz["az_centre_distance_mm"] = axis_distance("Az_WormWheel", "Az_Drive_Worm", V(0, 0, 1), V(1, 0, 0))
        say(f"altitude drive plate: {dz['alt_plate_area_mm2'] / 100:.0f} cm2 on the face of the right arm, {dz['alt_plate_overhang_mm2']:.1f} mm2 hanging over its edge")
        say(f"worm gears: centre distance {dz['alt_centre_distance_mm']:.3f} mm in altitude (nominal {A_ALT:.3f}), "
            f"{dz['az_centre_distance_mm']:.3f} mm in azimuth (nominal {A_AZ:.3f})")
        dpairs = (("Alt_WormWheel", "Alt_Drive_WormBlock"), ("Alt_WormWheel", "Alt_DriveCover"), ("Alt_ClutchPlate", "Alt_Drive_WormBlock"),
                  ("Alt_DriveHub", "Alt_DrivePlate"), ("Alt_ClutchSleeve", "Alt_DriveCover"), ("Alt_ClutchKnob", "Alt_DriveCover"),
                  ("Alt_ClutchKnob", "Alt_ClutchSleeve"), ("Alt_ClutchSpring_1", "Alt_ClutchKnob"), ("Alt_DriveCover", "Fork_Arm_R"),
                  ("Alt_ClutchKnob", "Alt_SlowMotionHandwheel"), ("Alt_Drive_Belt", "Alt_DriveCover"), ("Alt_Drive_Motor", "Alt_DriveCover"),
                  ("Alt_Drive_Motor", "Alt_DrivePlate"), ("Alt_Enc_Rotor", "Alt_Enc_Stator"), ("Alt_Enc_Rotor", "Alt_BearingCover_L"),
                  ("Alt_Enc_CableBlock", "Alt_BearingCover_L"), ("Alt_EncoderHub", "Alt_BearingCover_L"), ("Trunnion_Spacer_L", "Alt_BearingCover_L"),
                  ("Alt_Bearing_R", "Alt_DrivePlate"), ("Trunnion_Sleeve_L", "Fork_Arm_L"),
                  ("Az_WormWheel", "Az_FixedBase"), ("Az_WheelDisc", "Pier_TopFlange"), ("Az_WheelDisc", "Az_Drive_WormBlock"),
                  ("Az_WormWheel", "Az_Drive_WormBlock"), ("Az_Drive_Pulley_Worm", "Az_FixedBase"), ("Az_Drive_WormBlock", "Az_FixedBase"),
                  ("Az_Drive_Belt", "Az_DriveCover"), ("Az_Drive_Motor", "Az_DriveCover"), ("Az_DriveTube", "Az_Bearing_Inner"),
                  ("Az_DriveTube", "Fork_CrossBeam"), ("Az_ClutchKnob", "Az_ScaleRing"),
                  ("Az_ClutchShoe", "Az_TubeBush_1"), ("Az_ClutchShoe", "Az_TubeBush_2"),
                  ("Az_Enc_Rotor", "Az_Enc_Stator"), ("Az_Standpipe", "Az_Enc_Stator"), ("Az_Standpipe", "Az_Enc_Seat"), ("Az_Standpipe", "Az_WheelDisc"),
                  ("Az_Standpipe", "Az_DriveTube"), ("Az_EncoderHub", "Az_Enc_Stator"), ("Az_SlipRing_Body", "Az_Standpipe"), ("Az_SlipRing_Rotor", "Az_Hatch"),
                  ("Az_Enc_Rotor", "Fork_CrossBeam"), ("Az_Enc_Stator", "Fork_CrossBeam"), ("Ctl_Lid", "Az_DriveCover"), ("Ctl_Box", "Az_RotatingHousing"),
                  ("Ctl_Antenna", "Fork_Arm_L"), ("Ctl_Modules", "Ctl_Lid"), ("Ctl_Connectors", "Ctl_Lid"), ("Ctl_PowerSwitch", "Ctl_PCB"),
                  ("Ctl_Conn_USB", "Ctl_Components"), ("Ctl_Conn_Aux", "Ctl_Connectors"), ("Base_Caster_Wheel_1", "Base_CasterPad_1"),
                  ("Base_Caster_Fork_1", "Base_LevellingFoot_Pad_1"),
                  ("Az_Enc_CableBlock", "Az_Enc_Seat"), ("Az_SlipRing_Dog", "Az_Hatch"), ("Ctl_PowerSwitch", "Ctl_Box"), ("Ctl_PowerSwitch", "Ctl_Components"),
                  ("Tube_Conn_Socket", "Fork_Arm_L"), ("Tube_Conn_Plug", "Fork_Arm_L"),
                  ("Pwr_Supply", "Pier_AccessoryTray"), ("Pwr_Supply", "Base_HubCollar"), ("Pwr_Supply", "Pier_LiftColumn_Outer"), ("Pwr_Plug", "Pier_AccessoryTray"),
                  ("Pwr_SupplyBracket", "Pier_TrayClamp"))
        dz["clearance"] = {}
        say("clearances in the drives (mm):")
        for a_, b_ in dpairs:
            d_ = mt[a_].distToShape(mt[b_])[0]
            dz["clearance"][f"{a_} | {b_}"] = round(d_, 2)
            say(f"    {a_:26s} to {b_:26s} {d_:7.2f}")
        # what turns with the fork against what stands still, as the fork goes round.  First each part as its ring of radius and
        # height; then, for the pairs whose rings come within 8 mm, the real distance with the fork turned in steps of 5 degrees.
        def ring(s_):
            rr = [math.hypot(q.x, q.y - yp) for q in s_.tessellate(0.5)[0]]
            return min(rr), max(rr), s_.BoundBox.ZMin, s_.BoundBox.ZMax
        hard = [it for it in mount if it.part.kind != "soft"]
        still_all = [(it.name, ring(it.shape), it.shape) for it in hard if it.rigid == "base" and it.shape.BoundBox.ZMax > 650.0]
        still = [q for q in still_all if q[1][1] > 112.0]                          # the outer parts; those on the axis are taken below
        z_still = max(r_[3] for n_, r_, s_ in still)
        turning_all = [(it.name, ring(it.shape), it.shape) for it in hard if it.rigid == "az" and it.shape.BoundBox.ZMin < z_still + 220.0]
        turning = [q for q in turning_all if q[1][1] > 144.5]                      # outside the rotating housing
        cand = []
        for na, (a0, a1, az0, az1), sa in turning:
            for nb, (b0, b1, bz0, bz1), sb in still:
                gr, gz = max(a0 - b1, b0 - a1, 0.0), max(az0 - bz1, bz0 - az1, 0.0)
                if math.hypot(gr, gz) < 8.0:
                    cand.append((na, sa, nb, sb))
        sweep = (1e9, "", "", 0.0)
        for na, sa, nb, sb in cand:
            for k in range(72):
                s2 = sa.copy()
                s2.rotate(V(0, yp, 0), V(0, 0, 1), 5.0 * k)
                d_ = s2.distToShape(sb)[0]
                if d_ < sweep[0]:
                    sweep = (d_, na, nb, 5.0 * k)
        dz["az_sweep_clearance"] = list(sweep)
        dz["az_sweep_pairs"] = len(cand)
        # the same for what stands still on the axis (standpipe, pot, hub, encoder rotor, slip-ring body) against what turns round it;
        # the pairs that are meant to run close (encoder rotor and stator, the slip ring's own halves) are measured above
        inner_still = [q for q in still_all if q[1][1] <= 112.0 and q[2].BoundBox.ZMin > z_still - 110.0]
        meant = (("Az_Enc_Rotor", "Az_Enc_Stator"), ("Az_SlipRing_Body", "Az_SlipRing_Rotor"), ("Az_SlipRing_Body", "Az_SlipRing_Dog"))
        cand_in = []
        for nb, (b0, b1, bz0, bz1), sb in inner_still:
            for na, (a0, a1, az0, az1), sa in turning_all:
                if (nb, na) in meant or a0 > 112.0:
                    continue
                gr, gz = max(a0 - b1, b0 - a1, 0.0), max(az0 - bz1, bz0 - az1, 0.0)
                if math.hypot(gr, gz) < 8.0:
                    cand_in.append((na, sa, nb, sb))
        sweep_in = (1e9, "", "", 0.0)
        for na, sa, nb, sb in cand_in:
            for k in range(24):
                s2 = sa.copy()
                s2.rotate(V(0, yp, 0), V(0, 0, 1), 15.0 * k)
                d_ = s2.distToShape(sb)[0]
                if d_ < sweep_in[0]:
                    sweep_in = (d_, na, nb, 15.0 * k)
        dz["az_axis_sweep_clearance"] = list(sweep_in)
        dz["az_axis_sweep_pairs"] = len(cand_in)
        say(f"azimuth axis: the closest a turning part passes one that stands still on the axis is {sweep_in[0]:.2f} mm ({sweep_in[1]} past {sweep_in[2]}, "
            f"{len(cand_in)} pairs measured, {len(inner_still)} fixed parts on the axis)")
        dz["tube_low"] = list(z_low)
        say(f"azimuth: as the fork turns through 360 degrees, the closest a turning part passes a fixed one is {sweep[0]:.1f} mm ({sweep[1]} past {sweep[2]}, "
            f"{len(cand)} pairs measured); the fixed parts reach z = {z_still:.0f} mm and the tube assembly never comes below z = {z_low[0]:.0f} mm "
            f"({z_low[1]} at altitude {z_low[2]:.0f} deg)")
        # lifting the tube out of the fork: bearing caps off, left encoder cup off, drive cover off, clutch knob and springs off.
        # The tube rises with both trunnions, the bearings and seals on them, and on the right the hub, the wheel and the pressure plate.
        gone = ("Fork_BearingCap_", "Scr_BearingCap_", "Alt_DriveCover", "Scr_AltDriveCover", "Alt_BearingCover_L", "Scr_AltCover_L", "Scr_AltCupTail", "Alt_Enc_Stator",
                "Alt_Enc_CableBlock", "Scr_Alt_Enc_Stator", "Dowel_Alt_Enc_Stator", "Alt_ClutchKnob", "Alt_ClutchSpring", "Alt_ClutchWasher", "Alt_ClutchThrustBearing")
        with_tube = ("Alt_Bearing_", "Alt_Seal_", "Alt_PreloadSpring")
        in_cap = [it.name for it in mount if it.name.startswith("Scr_AltDrivePlate_") and com(it.shape).z > H_AXIS + 1.5]
        stay = [it for it in mount if not it.name.startswith(gone + with_tube) and it.name not in in_cap]
        rise0 = [Item(it.name, place(it.shape, Mp_), "ota", it.part) for it in near_ota if not it.name.startswith(gone)]
        rise0 += [Item(it.name, it.shape, "ota", it.part) for it in mount if it.name.startswith(with_tube)]
        lift_hits = []
        for h_ in (2.0, 5.0, 10.0, 20.0, 35.0, 50.0, 70.0, 100.0, 140.0, 180.0, 220.0, 260.0):
            up_ = [Item(it.name, moved(it.shape, (0, 0, h_)), "ota", it.part) for it in rise0]
            for hh in interference(up_ + stay, only=lambda a, b: (a.rigid == "ota") != (b.rigid == "ota")):
                lift_hits.append((h_,) + tuple(hh))
        dz["lift_out"] = dict(removed=list(gone) + in_cap, steps_mm=[2, 5, 10, 20, 35, 50, 70, 100, 140, 180, 220, 260], hits=lift_hits)
        say(f"lifting the tube out of the fork (bearing caps, encoder cup, drive cover, clutch knob and springs off; {len(in_cap)} plate screws in the cap out): "
            f"{len(lift_hits)} interferences over 260 mm of lift")
        for hh in lift_hits[:12]:
            say(f"    LIFT  at {hh[0]:.0f} mm: {hh[1]}  x  {hh[2]} : {hh[3]} mm3")
        res["drive_fit"] = dz

        # ---- 3: every threaded fastener
        mine = lambda p: p.group in ("az", "base") or p.asm in DRIVE_ASM
        bad, rows = audit(A, only=mine if FAST else None)
        res["fasteners"] = dict(definitions=len(rows), findings=bad, rows=rows)
        say(f"fasteners: {len(rows)} threaded fastener definitions measured, {len(bad)} with findings   ({time.time() - t0:.0f} s)")
        for nm, txt in bad:
            say(f"    FASTENER  {nm}: {txt}")

        # ---- 4: joints: both parts exist, touch each other, and the instrument is one connected assembly
        Mp = pose(ALT_DEG, y_cg, z_cg)
        jbad, edges = [], []
        for j in A.joints:
            if not (A.has(j["a"]) and A.has(j["b"])):
                jbad.append((j["a"], j["b"], "part missing"))
                continue
            pa, pb = A.get(j["a"]), A.get(j["b"])
            edges.append((pa.name, pb.name))
            if FAST and not (mine(pa) or mine(pb)):
                continue
            if pa.meta or pb.meta or j["gap"] > 20.0:
                continue                          # a threaded fastener is measured by the fastener audit; a long spring needs no contact
            sa, sb = pa.shape, pb.shape
            if (pa.group in OTA_GROUPS) != (pb.group in OTA_GROUPS):
                sa = place(sa, Mp) if pa.group in OTA_GROUPS else sa
                sb = place(sb, Mp) if pb.group in OTA_GROUPS else sb
            elif pa.group == "carR" and pb.group in ("car", "foc"):
                sa = mirror_x(sa)
            elif pb.group == "carR" and pa.group in ("car", "foc"):
                sb = mirror_x(sb)
            elif {pa.group, pb.group} == {"fixed", "fixedL"}:
                one = sa if pa.group == "fixed" else sb
                if one.BoundBox.XMax < 0:
                    if pa.group == "fixed":
                        sa = mirror_x(sa)
                    else:
                        sb = mirror_x(sb)
            ba, bb_ = sa.BoundBox, sb.BoundBox
            sep = max(ba.XMin - bb_.XMax, bb_.XMin - ba.XMax, ba.YMin - bb_.YMax, bb_.YMin - ba.YMax, ba.ZMin - bb_.ZMax, bb_.ZMin - ba.ZMax)
            if sep > j["gap"]:
                dmin = sep
            else:
                # measure against the piece of the bigger part that lies near the smaller one (much faster on the shell and plates)
                small, big = (sa, sb) if ba.DiagonalLength < bb_.DiagonalLength else (sb, sa)
                sbb = small.BoundBox
                if big.BoundBox.DiagonalLength > 3 * sbb.DiagonalLength and len(big.Faces) > 40:
                    e = j["gap"] + 3.0
                    try:
                        loc = big.common(Part.makeBox(sbb.XLength + 2 * e, sbb.YLength + 2 * e, sbb.ZLength + 2 * e, V(sbb.XMin - e, sbb.YMin - e, sbb.ZMin - e)))
                        big = loc if loc.Volume > 1e-6 else big
                    except Exception:
                        pass
                try:
                    dmin = small.distToShape(big)[0]
                except Exception:
                    dmin = -1.0
            if dmin > j["gap"] or dmin < 0:
                jbad.append((j["a"], j["b"], f"{j['kind']}: the parts are {dmin:.2f} mm apart (allowed {j['gap']:.2f})"))
        parent = {p.name: p.name for p in A.parts}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for a_, b_ in edges:
            parent[find(a_)] = find(b_)
        comps = {}
        for p in A.parts:
            if p.kind == "soft":
                continue
            comps.setdefault(find(p.name), []).append(p.name)
        main_c = max(comps.values(), key=len)
        loose = sorted(n for c in comps.values() if c is not main_c for n in c)
        res["joints"] = dict(count=len(A.joints), findings=jbad, components=len(comps), loose=loose,
                             kinds={k: sum(1 for j in A.joints if j["kind"] == k) for k in sorted({j["kind"] for j in A.joints})})
        say(f"joints: {len(A.joints)} registered, {len(jbad)} with findings; the instrument is {len(comps)} connected "
            f"{'assembly' if len(comps) == 1 else 'groups'}; {len(loose)} part definitions not tied in   ({time.time() - t0:.0f} s)")
        for a_, b_, txt in jbad[:80]:
            say(f"    JOINT  {a_} - {b_}: {txt}")
        for n in loose[:80]:
            say(f"    LOOSE  {n}")

        if FAST:
            json.dump(res, open(os.path.join(OUT, f"checks_rev{REV}_mount.json"), "w"), indent=1, default=str)
            say("done (mount only)")
            return
        # ---- 5: named clearances
        pairs56 = [("Carriage_Body_L", "Carriage_Body_R"), ("M4_Bracket_L", "M4_Bracket_R"), ("M4_Cell_L", "M4_Cell_R"),
                   ("M4_Mirror_L", "M4_Mirror_R"), ("IPD_CarriagePlate_L", "IPD_CarriagePlate_R"), ("IPD_GuideBlock_1_L", "IPD_GuideBlock_1_R"),
                   ("Eyepiece_Body_L", "Eyepiece_Body_R"), ("Focuser_Ring_L", "Focuser_Ring_R"), ("IPD_Rack_L", "Carriage_Body_R"),
                   ("IPD_Rack_R", "Carriage_Body_L")]
        pairs_all = [("Carriage_Body_L", "Optics_BackPlate"), ("Carriage_Body_L", "Bridge_Box"), ("M5_AdjScrew_Vertical_L", "IPD_Rail_Bottom"),
                     ("M5_AdjScrew_Vertical_L", "IPD_GuideBlock_2_L"), ("M5_AdjScrew_Vertical_L", "IPD_GuideBlock_4_L"),
                     ("M5_AdjScrew_Vertical_L", "Optics_BackPlate"), ("M5_AdjCap_Vertical_L", "IPD_Rail_Bottom"), ("M5_AdjCap_Horizontal_L", "IPD_GuideBlock_1_L"),
                     ("Nut_M5_AdjScrew_Horizontal_L", "Scr_GuideBlock_1_1_L"), ("Nut_M5_AdjScrew_Vertical_L", "Scr_GuideBlock_2_1_L"),
                     ("M3_MergeKnob_Horizontal_L", "Scr_BackPlate_28"), ("M3_MergeKnob_Vertical_L", "M3_PullBolt_L"), ("M3_MergeKnob_Vertical_L", "Nut_M3_PivotScrew_L"),
                     ("M3_Stalk_L", "Scr_BackPlate_23"), ("M3_Stalk_L", "Scr_BackPlate_24"), ("Optics_BackPlate_Rib_Top", "Carriage_Body_L"),
                     ("Optics_BackPlate_Rib_Top", "IPD_Shutter_L"), ("Optics_BackPlate_Rib_Top", "IPD_CarriagePlate_L"), ("Optics_BackPlate_Rib_Top", "IPD_GuideBlock_1_L"),
                     ("Optics_BackPlate_Rib_Top", "IPD_Pointer_L"), ("IPD_Scale", "IPD_Pointer_L"), ("Optics_BackPlate_Rib_Bottom", "IPD_Knob"),
                     ("Optics_BackPlate_Rib_Bottom", "IPD_LowerBearingPlate"), ("Optics_BackPlate_Rib_Bottom", "IPD_CarriagePlate_L"),
                     ("Scr_BackPlate_33", "IPD_Rack_L"), ("Scr_BackPlate_32", "IPD_Rack_R"), ("Scr_BackPlate_33", "Scr_Rack_L_2"),
                     ("Focuser_ClampPlunger_L", "Focuser_Ring_L"), ("Focuser_ClampPlunger_L", "Eyepiece_Body_L"), ("Focuser_ClampLever_L", "Focuser_Ring_L"),   # rev M: OI-034
                     ("Cell_EdgePlunger_1_L", "Fan_Frame_1_L"), ("Nut_Cell_EdgePlunger_1_L", "Tube_L"), ("M2_Cell_L", "M2_Mirror_L"), ("IPD_Rack_L", "IPD_PinionBlock"), ("Scr_Rack_L_1", "IPD_PinionBlock"),
                     ("IPD_Rack_L", "Optics_BackPlate"), ("IPD_Rack_L", "Bridge_Box"),
                     ("IPD_Rack_R", "IPD_Rack_L"), ("M4_Cell_L", "Carriage_Body_L"), ("M4_Mirror_L", "Carriage_Body_L"), ("M6_Mirror_L", "M4_Bracket_L"),
                     ("IPD_Shutter_L", "Bridge_Box"), ("Carriage_Body_L", "IPD_PinionBlock"), ("M3_Stalk_L", "Carriage_Body_L"),
                     ("M3_Stalk_L", "Bridge_Box"), ("IPD_CarriagePlate_L", "IPD_Rail_Top"), ("IPD_Knob", "Bridge_Box"),
                     ("Bridge_Box", "Cell_Knob_1_L"), ("Bridge_Box", "Cell_Knob_2_L"), ("Bridge_Box", "Cell_Knob_3_L"),
                     ("Bridge_Box", "Cell_LockRing_3_L"), ("Scr_BridgeJoint_16", "Cell_Knob_1_L"), ("Dowel_BridgeJoint_2", "Cell_Knob_1_L"),
                     ("Fan_Frame_1_L", "Cell_Knob_2_L"), ("Fan_Frame_1_L", "Bridge_Box"), ("Scr_EdgePost_1_L", "Fan_Frame_1_L"),
                     ("Trunnion_Saddle_L", "Lift_Handle_Doubler_L"), ("Trunnion_Saddle_L", "M1_Mirror_L"), ("Lift_Handle_Doubler_L", "Cell_EdgePost_1_L"),
                     ("Spider_Nut_1_L", "Housing_FrontPlate"), ("M1_Mirror_L", "Cell_SafetyClip_1_L"), ("M2_Shroud_L", "Spider_Vane_1_L")]
        res["clearance"] = {}
        say(f"named clearances (mm) at {G.IPD_MIN:.0f} / {G.IPD_NOM:.0f} / {G.IPD_MAX:.0f} mm eye spacing:")
        cfg = {ipd: (ota_nom if ipd == G.IPD_NOM else instantiate(A, G, ipd, groups=OTA_GROUPS)) for ipd in (G.IPD_MIN, G.IPD_NOM, G.IPD_MAX)}
        for a, b in pairs56 + pairs_all:
            try:
                ds = [dist(cfg[i], a, b) for i in (G.IPD_MIN, G.IPD_NOM, G.IPD_MAX)]
            except StopIteration:
                say(f"    {a} / {b}: not in the model")
                continue
            res["clearance"][f"{a} | {b}"] = [round(d, 2) for d in ds]
            say(f"    {a:28s} to {b:28s} {ds[0]:7.2f} {ds[1]:7.2f} {ds[2]:7.2f}")

        # ---- travel: where the stop pins act, and how much rack stays in mesh
        ipd_min_stop, ipd_max_stop = G.IPD_STOPS
        ends = []
        for ipd in (ipd_min_stop, ipd_max_stop):
            it = instantiate(A, G, ipd, groups=("fixed", "car"))
            pin = next(i for i in it if i.name == "IPD_StopPin_L").shape
            bp = next(i for i in it if i.name == "Optics_BackPlate").shape
            ends.append(pin.common(bp).Volume)
        mesh_margin = min((G.IPD_MIN / 2 - 4.0) - 0.0, 0.0 - (G.IPD_MAX / 2 - 48.0))
        res["travel"] = dict(ipd_min_stop=ipd_min_stop, ipd_max_stop=ipd_max_stop, rack_margin_mm=mesh_margin, pin_overlap_at_stops_mm3=ends,
                             knob_deg_full_travel=(G.IPD_MAX - G.IPD_MIN) / 2 / (math.pi * 12.0) * 360.0)
        say(f"travel: stop pins reach the ends of their slots at {ipd_min_stop:.1f} and {ipd_max_stop:.1f} mm eye spacing (overlap there "
            f"{ends[0]:.2f} / {ends[1]:.2f} mm3); rack overlap beyond the pinion at the ends {mesh_margin:.1f} mm; "
            f"knob turns {res['travel']['knob_deg_full_travel']:.0f} degrees for the full {G.IPD_MIN:.0f} to {G.IPD_MAX:.0f} mm")

        # ---- focus travel against the eyepiece barrel and M6
        say("focus travel: distance from a 29 mm eyepiece barrel to M6 and to the M5-M6 beam (mm)")
        res["focus"] = []
        for ipd in (G.IPD_MIN, G.IPD_NOM, G.IPD_MAX):
            f_img = (ipd - G.IPD_NOM) / 2
            for extra_in in (0.0, 3.0, 5.0, 8.0):
                f = f_img - extra_in
                items = instantiate(A, G, ipd, focus=f, groups=("car", "foc"))
                d_m6 = min(dist(items, "Eyepiece_Barrel_L", "M6_Mirror_L"), dist(items, "Eyepiece_Barrel_L", "M6_Cell_L"))
                leg = dict(beam_legs(G, ipd / 2, 1, margin=0.0))["M5-M6"]
                bar = next(i for i in items if i.name == "Eyepiece_Barrel_L").shape
                d_beam = leg.distToShape(bar)[0] if leg.common(bar).Volume < 0.01 else -1.0
                sh = G.HFOC + f
                ok_mech = f >= -G.FOC_DOWN - 1e-9
                res["focus"].append(dict(ipd=ipd, inward_of_image=extra_in, travel=f, shoulder=sh, d_m6=round(d_m6, 2), d_beam=round(d_beam, 2),
                                         within_focuser=bool(ok_mech)))
                say(f"    eye spacing {ipd:.0f}, eyepiece {extra_in:.0f} mm inside the image position (travel {f:+.1f}): barrel to M6 {d_m6:6.2f}, "
                    f"to the rising beam {d_beam:6.2f}, focuser can reach it: {'yes' if ok_mech else 'NO'}")

        # ---- curved-mirror mounts: nothing may add to the central obstruction or reach into the aperture
        items = ota_nom
        res["curved"] = {}
        probe = Part.makeCylinder(400, 700, V(G.XA, 0, 600), V(0, 0, 1)).cut(Part.makeCylinder(69.0, 702, V(G.XA, 0, 599), V(0, 0, 1)))
        worst = (0.0, "")
        for it in items:
            if it.name.endswith("_L") and it.name.startswith(("M2_", "Scr_M2", "Ins_M2")) and it.kind != "context":
                vol = it.shape.common(probe).Volume
                if vol > worst[0]:
                    worst = (vol, it.name)
        res["curved"]["m2_outside_shadow_mm3"] = worst[0]
        say(f"M2 assembly: volume of cell, shroud, tilt and spacing hardware outside the 138 mm obstruction: {worst[0]:.1f} mm3 {worst[1]}")
        clip = next(i for i in items if i.name == "Cell_SafetyClip_1_L")
        d_ap = clip.shape.distToShape(Part.makeLine(V(G.XA, 0, -50), V(G.XA, 0, 100)))[0]
        res["curved"]["clip_inner_radius"] = d_ap
        say(f"M1 cell: safety clips start {d_ap:.1f} mm from the axis (clear aperture radius 203.2 mm, blank 206.0 mm)")
        res["curved"]["m2_spacing_travel"] = G.m2["gap_travel"]
        say(f"M2 spacing travel: {G.m2['gap_travel']:.1f} mm each way (stage against the hub one way, sleeve thread in the ring nut the other)")

        # ---- masses
        heavy = lambda it: it.mass_g() * (400.0 / 240.0 if it.name.startswith("Eyepiece") else 1.0)      # a heavy eyepiece: 0.4 kg

        def mass_of(sel):
            m, cx = 0.0, V(0, 0, 0)
            for it in items:
                if sel(it):
                    mi = heavy(it)
                    m += mi
                    cx = cx + com(it.shape) * mi
            return m, (cx * (1.0 / m) if m else cx)
        mL, cL = mass_of(lambda it: it.rigid in ("carL", "focL"))
        fold_asm = ("Bridge", "IPD_Slide", "M3_Stage", "Carriage", "Eyepieces")
        mF, cF = mass_of(lambda it: it.rigid == "fixed" and it.part.asm in fold_asm and it.name != "Bridge_Box")
        res["mass"].update(carriage_g=mL, carriage_cg=[cL.x, cL.y, cL.z], fixed_module_g=mF)
        mJ, cJ = mass_of(lambda it: it.part.asm in fold_asm)
        res["joint"] = dict(mass_g=mJ, cg=[cJ.x, cJ.y, cJ.z], arm_mm=G.Z1 - cJ.z, bolts=len(G.JOINT_BOLTS),
                            dowel_base_mm=math.dist(*G.JOINT_DOWELS), flange=[G.FL_W, G.FL_T], bolt_row_y=G.BY + G.FL_W / 2, has_joint=True)
        say(f"carried by the bridge joint: {mJ:.0f} g, centre of gravity {G.Z1 - cJ.z:.1f} mm behind the bulkhead face "
            f"(x {cJ.x:+.1f}, y {cJ.y:+.1f}); dowels {res['joint']['dowel_base_mm']:.0f} mm apart")
        say(f"moving mass of one carriage with a 0.4 kg eyepiece: {mL:.0f} g, centre of gravity ({cL.x:.1f}, {cL.y:.1f}, {cL.z:.1f}); "
            f"fixed part of the module {mF:.0f} g")
        budget = {}
        for it in ota_nom:
            if tube_only(it):
                budget[it.part.asm] = budget.get(it.part.asm, 0.0) + it.mass_g()
        res["mass"]["ota_budget_g"] = budget
        for k, v in sorted(budget.items(), key=lambda kv: -kv[1]):
            say(f"    {k:18s} {v / 1000:7.2f} kg")
        Mp = pose(ALT_DEG, y_cg, z_cg)
        on_tube = [Item(it.name, place(it.shape, Mp), "az", it.part) for it in ota_nom if not tube_only(it)]      # hub, wheel, clutch, encoder ring
        m_rot, c_rot = mass_cg(mount + on_tube, lambda it: it.rigid == "az")
        m_fix, c_fix = mass_cg(mount, lambda it: it.rigid == "base")
        Mz = m_rot + m1
        c_az = (c_rot * m_rot + V(0, 0, H_AXIS) * m1) * (1.0 / Mz)
        Mt = Mz + m_fix
        c_all = (c_rot * m_rot + V(0, 0, H_AXIS) * m1 + c_fix * m_fix) * (1.0 / Mt)
        y0 = -G.mount["RAKE"]
        e_rot = math.hypot(c_az.x, c_az.y - y0)
        e_fix = math.hypot(c_fix.x, c_fix.y - y0)
        e_worst = (e_rot * Mz + e_fix * m_fix) / Mt
        r_tip = (G.mount["LEG_R"] - 30.0) * 0.5
        tip = math.degrees(math.atan2(r_tip - e_worst, c_all.z))
        mb = {}
        for it in mount + on_tube:
            mb[it.part.asm] = mb.get(it.part.asm, 0.0) + it.mass_g()
        # moments of inertia for the drive calculation: the tube about the altitude axis; everything that turns about the pier axis
        posed_all = [Item(it.name, place(it.shape, Mp), "az", it.part) for it in ota_nom]
        I_alt = inertia_about(posed_all, V(0, 0, H_AXIS), V(1, 0, 0))
        I_az = inertia_about(posed_all + [it for it in mount if it.rigid == "az"], V(0, y0, 0), V(0, 0, 1))
        ep = [it for it in ota_nom if it.name.startswith("Eyepiece") and it.name.endswith("_L")]
        m_ep, c_ep = mass_cg(ep)
        arm_ep = math.hypot(c_ep.y - y_cg, c_ep.z - z_cg)
        res["drive"] = dict(I_alt_kgm2=I_alt, I_az_kgm2=I_az, eyepiece_arm_mm=arm_ep, eyepiece_g=m_ep, tube_g=m1, turning_g=Mz)
        say(f"inertia: tube about the altitude axis {I_alt:.1f} kg.m2; tube and fork about the pier axis {I_az:.1f} kg.m2; "
            f"eyepieces {arm_ep:.0f} mm from the altitude axis")
        res["mass"].update(mount_rotating_g=m_rot, mount_fixed_g=m_fix, total_g=Mt, cg_height_mm=c_all.z, cg_offset_worst_mm=e_worst,
                           tipping_radius_mm=r_tip, tip_angle_deg=tip, az_moment_Nm=Mz / 1000 * 9.81 * e_rot / 1000, mount_budget_g=mb)
        say(f"mount: rotating part {m_rot / 1000:.1f} kg, fixed part {m_fix / 1000:.1f} kg; complete instrument {Mt / 1000:.1f} kg")
        res["mass"]["allowance_not_modelled_kg"] = MASS_ALLOWANCE_KG
        say(f"not modelled (Stage 4 r75 allowance less what rev K models, plus rev L and rev M items not drawn, [EST]): +{MASS_ALLOWANCE_KG:.2f} kg; instrument with allowance "
            f"{Mt / 1000 + MASS_ALLOWANCE_KG:.2f} kg (REQ-PD-007: 250 kg)")
        say(f"stability: centre of gravity {c_all.z:.0f} mm high, worst horizontal offset {e_worst:.0f} mm, tipping radius {r_tip:.0f} mm -> "
            f"tips at {tip:.1f} degrees; moment on the azimuth bearing {res['mass']['az_moment_Nm']:.0f} N.m")
        for k, v in sorted(mb.items(), key=lambda kv: -kv[1]):
            say(f"    {k:18s} {v / 1000:7.2f} kg")
        json.dump(res, open(os.path.join(OUT, f"checks_rev{REV}.json"), "w"), indent=1, default=str)

    if "export" in STEPS:
        Mp = pose(ALT_DEG, y_cg, z_cg)
        allit = ota_nom + mount
        # one OBJ with every solid as its own object, each in its own frame (for the Blender model).  The bounding box of
        # each mesh goes into the manifest: it is tight, where the quick bounding box of a curved solid is not.
        tight = {}
        with open(os.path.join(OUT, f"GB16_rev{REV}.obj"), "w") as fh:
            off = 1
            for it in allit:
                big = max(it.bb.XLength, it.bb.YLength, it.bb.ZLength)
                m = MeshPart.meshFromShape(Shape=it.shape, LinearDeflection=0.04 if big < 300 else 0.06, AngularDeflection=0.28 if big < 300 else 0.12)
                pts, facets = m.Topology
                fh.write(f"o {it.name}\n")
                for p in pts:
                    fh.write(f"v {p.x:.4f} {p.y:.4f} {p.z:.4f}\n")
                for f in facets:
                    fh.write(f"f {f[0] + off} {f[1] + off} {f[2] + off}\n")
                off += len(pts)
                tight[it.name] = m.BoundBox
        say(f"saved GB16_rev{REV}.obj   ({time.time() - t0:.0f} s)")
        manifest = []
        for it in allit:
            bb = tight[it.name]
            c = com(it.shape)
            manifest.append(dict(name=it.name, part=it.part.name, asm=it.part.asm, group=it.rigid, frame="floor" if it.rigid in ("az", "base") else "telescope",
                                 mat=it.mat, kind=it.kind, color=list(it.part.color), look=it.part.look, std=it.part.std, unit=it.part.unit,
                                 note=it.part.note, mass_g=round(it.mass_g(), 2), volume_mm3=round(it.shape.Volume, 1), area_mm2=round(it.shape.Area, 1),
                                 bbox=[round(v, 3) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)], cg=[round(c.x, 2), round(c.y, 2), round(c.z, 2)]))
        json.dump(dict(rev=REV, alt_deg=ALT_DEG, h_axis=H_AXIS, trunnion_y=y_cg, trunnion_z=z_cg, vent_slots=G.vent_slots, handle_z=G.handle_z,
                       mount=G.mount, revJ=dict(jets=getattr(G, "jets", None), supply_lead=getattr(G, "supply_lead", None),
                                                 alt_stop_phi=getattr(G, "alt_stop_phi", None), cell_base_pads=[list(p_) for p_ in getattr(G, "cell_base", {}).get("pads", [])],
                                                 stage=getattr(G, "stage", None)),
                       parts=manifest), open(os.path.join(OUT, f"manifest_rev{REV}.json"), "w"), indent=1)
        # FreeCAD documents: the whole instrument in the floor frame (tube at 38 degrees), and the tube assembly alone in its own frame
        for docname, sel, tf in ((f"GB16_rev{REV}", allit, True), (f"GB16_TubeAssembly_rev{REV}", ota_nom, False)):
            doc = App.newDocument(docname)
            groups, objs = {}, []
            for it in sel:
                gname = it.part.asm or "Other"
                if it.rigid in ("carL", "focL", "carR", "focR"):
                    gname = "Carriage_" + it.rigid[-1]
                elif it.part.group == "fixedL":
                    gname = gname + "_" + it.name[-1]
                if gname not in groups:
                    groups[gname] = doc.addObject("App::DocumentObjectGroup", gname)
                o = doc.addObject("Part::Feature", it.name)
                o.Shape = place(it.shape, Mp) if (tf and it.rigid not in ("az", "base")) else it.shape
                o.Label = it.name
                groups[gname].addObject(o)
                objs.append(o)
            if not tf:
                gb = doc.addObject("App::DocumentObjectGroup", "LightPath")
                for sx, tag in ((1, "L"), (-1, "R")):
                    for nm, leg in beam_legs(G, G.C0, sx, margin=0.0):
                        o = doc.addObject("Part::Feature", f"Beam_{nm.replace('-', '_')}_{tag}")
                        o.Shape = leg
                        gb.addObject(o)
            doc.recompute()
            doc.saveAs(os.path.join(OUT, docname + ".FCStd"))
            Part.export(objs, os.path.join(OUT, docname + ".step"))
            say(f"saved {docname}.FCStd and .step: {len(objs)} solids   ({time.time() - t0:.0f} s)")
            App.closeDocument(doc.Name)
        # bill of materials: one line per kind of part; the members of a bought unit are listed under the unit
        bom = {}
        for it in allit:
            if it.kind == "context":
                continue
            base = it.part.name.rstrip("0123456789").rstrip("_").rstrip("0123456789").rstrip("_")
            if it.part.name.startswith("Lbl_"):         # rev L (P5-SAF-18): one BOM line per label (their ids end in digits and share one spec)
                base = it.part.name
            key = ("unit:" + it.part.unit) if it.part.unit else (base + "|" + it.part.std + "|" + it.mat)
            b = bom.setdefault(key, dict(name=it.part.unit or base, qty=0, mass=0.0, std="", note="", kind=it.kind, mat=it.mat, asm=it.part.asm, members=set(), n=0))
            b["mass"] += it.mass_g()
            b["std"] = b["std"] or it.part.std
            b["note"] = b["note"] or it.part.note
            b["members"].add(base)
            b["n"] += 1
        with open(os.path.join(OUT, f"BOM_rev{REV}.csv"), "w", encoding="utf-8") as fh:
            fh.write("assembly,part,quantity,kind,material,standard part or stock,mass each (g),mass total (g),note\n")
            for key, v in sorted(bom.items(), key=lambda kv: (kv[1]["asm"], kv[1]["kind"], kv[1]["name"])):
                if key.startswith("unit:"):
                    first = sorted(v["members"])[0]
                    qty = sum(1 for it in allit if it.part.unit == v["name"] and it.part.name.rstrip("0123456789").rstrip("_").rstrip("0123456789").rstrip("_") == first)
                    kind, note = "bought unit", (v["note"] + " " if v["note"] else "") + "(in the model as: " + ", ".join(sorted(v["members"])) + ")"
                else:
                    qty, kind, note = v["n"], v["kind"], v["note"]
                fh.write(f"\"{v['asm']}\",\"{v['name']}\",{qty},{kind},{v['mat']},\"{v['std']}\",{v['mass'] / max(qty, 1):.1f},{v['mass']:.1f},\"{note}\"\n")
            for asm_, nm_, q_, k_, m_, std_, note_ in BOM_EXTRA:                # rev K: lines with no solid in the model
                fh.write(f"\"{asm_}\",\"{nm_}\",{q_},{k_},{m_},\"{std_}\",0.0,0.0,\"{note_}\"\n")
        with open(os.path.join(OUT, f"BOM_Prototype_rev{REV}.csv"), "w", encoding="utf-8") as fh:      # rev L: prototype-only lines, kept apart
            fh.write("assembly,part,quantity,kind,material,standard part or stock,mass each (g),mass total (g),note\n")
            for asm_, nm_, q_, k_, m_, std_, note_ in BOM_PROTOTYPE:
                fh.write(f"\"{asm_}\",\"{nm_}\",{q_},{k_},{m_},\"{std_}\",0.0,0.0,\"{note_}\"\n")
        # fastener schedule: every threaded fastener and pin, with its joint
        mult = lambda g: 2 if g in ("fixedL", "car", "foc") else 1
        with open(os.path.join(OUT, f"Fasteners_rev{REV}.csv"), "w", encoding="utf-8") as fh:
            fh.write("designation,what,quantity,through (clearance hole),into (thread),thread,clearance hole (mm),tap or insert drill (mm),grip (mm),"
                     "thread engaged (mm),washer,tightening torque (N.m),names in the model,note\n")
            agg = {}
            for r in F.rows:
                key = (r["designation"], r["title"], r["through"], r["into"], r["thread"], str(r["clear"]), str(r["drill"]), str(r["washer"]), str(r["torque"]), r["note"])
                a = agg.setdefault(key, dict(qty=0, names=[], grip=[], eng=[]))
                a["qty"] += mult(r["group"])
                a["names"].append(r["name"])
                if r["grip"] != "":
                    a["grip"].append(float(r["grip"]))
                if r["engaged"] != "":
                    a["eng"].append(float(r["engaged"]))
            tot = {}
            for key, a in sorted(agg.items()):
                rng = lambda v: "" if not v else (f"{min(v):.1f}" if max(v) - min(v) < 0.15 else f"{min(v):.1f} to {max(v):.1f}")
                nm = a["names"][0] if len(a["names"]) == 1 else f"{a['names'][0]} ... {a['names'][-1]}"
                fh.write(f"\"{key[0]}\",\"{key[1]}\",{a['qty']},\"{key[2]}\",\"{key[3]}\",\"{key[4]}\",{key[5]},{key[6]},{rng(a['grip'])},{rng(a['eng'])},"
                         f"\"{key[7]}\",{key[8]},\"{nm}\",\"{key[9]}\"\n")
                tot[key[0]] = tot.get(key[0], 0) + a["qty"]
            for it in allit:                                         # washers and inserts are made with their screws
                if it.part.name.startswith(("Wsh_", "Ins_")):
                    tot[it.part.std] = tot.get(it.part.std, 0) + 1
        with open(os.path.join(OUT, f"Fasteners_totals_rev{REV}.csv"), "w", encoding="utf-8") as fh:
            fh.write("designation,quantity for one instrument\n")
            for k, v in sorted(tot.items()):
                fh.write(f"\"{k}\",{v}\n")
        with open(os.path.join(OUT, f"Joints_rev{REV}.csv"), "w", encoding="utf-8") as fh:
            fh.write("kind,part,held to,how\n")
            for j in A.joints:
                fh.write(f"{j['kind']},\"{j['a']}\",\"{j['b']}\",\"{j['note']}\"\n")
        say(f"exported {len(allit)} solids: OBJ, manifest, BOM ({len(bom)} lines), fastener schedule ({len(agg)} lines, {sum(tot.values())} fasteners "
            f"of {len(tot)} kinds), joints ({len(A.joints)})   ({time.time() - t0:.0f} s)")
    say("done")


try:
    main()
except SystemExit:
    pass
except Exception:
    say("ERROR\n" + traceback.format_exc())
LOG.close()
