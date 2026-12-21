"""
gb16_fold.py -- the fold-optics module: everything that carries and adjusts M3, M4, M5, M6 and the eyepieces,
including the eye-spacing (interpupillary) slide.

One "optics back plate" closes the rear of the bridge box.  It carries the two M3 tilt stages, two
miniature linear guide rails and the pinion bearing.  Each eye has a carriage: a plate on four guide
blocks outside the back plate, and a one-piece body that reaches through a window in the back plate and
carries M4, M5, M6, the focuser and the eyepiece.  A pinion between two racks moves the two carriages
by equal and opposite amounts.

Revision history of this module: A first complete design; B the changes that came out of checking A; C the joint
between the bridge box and the bulkhead; D every fastener a standard part with its own holes, and every part
tied to its neighbour by a registered joint.
Revision H (design changes DC-001 ... DC-009, see docs/Engineering_Summary.md): the user's image merge moves from M5 to the
M3 stage (two differential adjusters on a 36 mm lever, knobs outside the back plate); the M5 adjusters become factory
adjusters, locked and capped; eye-spacing stop at 54 mm; V-seat eyepiece holder; located focuser; 1.0 mm bond gap under
M4-M6; edge ribs on the optics back plate, which is now screwed to the box all along its rim.
"""
import math

from gb16_lib import (V, box, cyl, tube, cone, sphere, prism_yz, prism_xz, prism_xy, rect, mframe, frame, lathe, place, lpt, ellipse_plate,
                      lbox, fuse, unit, mirror_x, COPPER)

SQ = math.sqrt(0.5)


class Geo:
    def __init__(self, rev="D", L56=None, L6F=None):
        self.rev = rev
        # the eyepiece diagonal: M6 sits 56 mm after M5 and the focal plane 70 mm after M6 (rev A: 62 and 64),
        # so that an eyepiece barrel clears M6
        L56 = L56 if L56 is not None else (62.0 if rev == "A" else 56.0)
        L6F = L6F if L6F is not None else (64.0 if rev == "A" else 70.0)
        self.XA, self.Z3, self.C0 = 235.0, -150.0, 32.5
        # rev H (DC-004): checked range and stops start at 54 mm (rev G: 56 / 55.5); dvp/stage2/ipd
        self.IPD_MIN, self.IPD_NOM, self.IPD_MAX = 54.0, 65.0, 76.0
        self.IPD_STOPS = (54.0, 76.5)
        self.L45, self.L56, self.L6F = 37.0, L56, L6F
        a5, a6 = math.radians(112.5), math.radians(45.0)
        self.D4 = V(0, 0, -1)
        self.D5 = V(0, math.sin(a5), -math.cos(a5))
        self.D6 = V(0, math.sin(a6), -math.cos(a6))
        self.N5, self.N6 = unit(self.D5 - self.D4), unit(self.D6 - self.D5)
        self.T5 = V(0, self.N5.z, -self.N5.y)
        self.T6 = V(0, -self.N6.z, self.N6.y)
        self.EV = V(0, SQ, SQ)
        self.n3, self.u3 = V(-SQ, 0, SQ), V(SQ, 0, SQ)
        self.n4, self.x4 = V(SQ, 0, -SQ), V(-SQ, 0, -SQ)
        self.M3, self.M4, self.M5, self.M6 = (82.0, 58.0, 12.0), (58.0, 41.0, 6.0), (47.0, 40.0, 6.0), (64.0, 37.0, 6.0)   # rev J (P3-OPT-6): M4 was 55.2 x 39, M5 45 x 38, M6 62 x 35
        # bridge box and the stack behind it
        self.BX, self.BY, self.Z0, self.Z1, self.WALL = 300.0, 50.0, -208.0, -88.0, 4.0
        self.ZBP = self.Z0 - 8.0            # outer face of the optics back plate (8 mm plate)
        self.ZBLK = self.ZBP - 10.0         # top of the guide blocks = inner face of the carriage plate (MGN9: H = 10)
        self.ZCP = self.ZBLK - 8.0          # outer face of the carriage plate (8 mm plate)
        self.RAIL_Y, self.RAIL_L = 39.0, 195.0
        self.BLK_X = (-12.0, 34.0)          # guide-block centres relative to the eyepiece axis
        self.CELL_T, self.CELL_GAP = 4.0, 1.0        # rev H (DC-008): 1.0 mm RTV bond gap under M4, M5, M6 (rev G: 0.6)
        self.wc = -(6.0 + self.CELL_GAP + self.CELL_T)       # back of a 6 mm mirror's cell, local w
        # helical focuser, measured from its mounting face along the eyepiece axis:
        #   HFOC  mounting face -> eyepiece shoulder at the nominal eye spacing
        #   FOC_BARREL / FOC_RING  top of the fixed barrel / of the rotating ring
        #   FOC_DT / FOC_COLLAR    drawtube length / thickness of its top collar
        #   FOC_DOWN / FOC_UP      travel below / above the nominal shoulder position
        if rev == "A":
            self.HFOC, self.FOC_BARREL, self.FOC_RING, self.FOC_DT, self.FOC_COLLAR = 29.5, 14.0, 17.0, 32.0, 6.0
            self.FOC_DOWN, self.FOC_UP, self.FOC_LEAD = 6.5, 9.0, 12.0
        else:
            # rev H (DC-004, focus reserve option b): the focuser sits 0.5 mm deeper in the turret, so the eyepiece shoulder
            # is 0.5 mm further out in the focuser's 20.5 mm travel: 10.0 in / 10.5 out (rev G: HFOC 35.0, 9.5 / 11.0)
            self.HFOC, self.FOC_BARREL, self.FOC_RING, self.FOC_DT, self.FOC_COLLAR = 35.5, 20.0, 20.0, 31.0, 4.0   # rev K (P4-INT-5): FOC_RING 21 -> 20, ring top 1 mm below the clamp lever at full-in
            self.FOC_DOWN, self.FOC_UP, self.FOC_LEAD = 10.0, 10.5, 4.0
        self.NOTCH_Z1 = -139.0
        # joint between the bridge box and the bulkhead: flange width / thickness, screw and dowel positions (x, y)
        self.FL_W, self.FL_T = 18.0, 8.0
        yb = self.BY + self.FL_W / 2
        self.JOINT_BOLTS = [(x, s * yb) for x in (-285.0, -200.0, -100.0, 0.0, 100.0, 200.0, 285.0) for s in (1, -1)] + \
                           [(-(self.BX + self.FL_W / 2), 0.0), (self.BX + self.FL_W / 2, 0.0)]
        # both dowels above the centre line: the slot then points exactly at the round hole, and the box cannot be fitted upside down
        self.JOINT_DOWELS = [(-(self.BX + self.FL_W / 2), 30.0), (self.BX + self.FL_W / 2, 30.0)]
        self.JOINT_WASHER_T = 1.6

    def pts(self, c):
        C4 = V(c, 0, self.Z3)
        C5 = C4 + self.D4 * self.L45
        C6 = C5 + self.D5 * self.L56
        CF = C6 + self.D6 * self.L6F
        return C4, C5, C6, CF, CF - self.D6 * self.HFOC

    def beam_r(self, d):
        """Radius of the full-field (27 mm) beam at path distance d before the focal plane."""
        return 13.5 + 0.03158 * d


def build_fold(A, F, G):
    c = G.C0
    C4, C5, C6, CF, Q = G.pts(c)
    X = V(1, 0, 0)
    D6, N5, N6, T5, T6, EV = G.D6, G.N5, G.N6, G.T5, G.T6, G.EV
    F3 = mframe(V(G.XA, 0, G.Z3), G.u3, G.n3)
    F4, F5, F6 = mframe(C4, G.x4, G.n4), mframe(C5, T5, N5), mframe(C6, T6, N6)
    BX, BY, Z0, Z1, ZBP, ZBLK, ZCP, wc = G.BX, G.BY, G.Z0, G.Z1, G.ZBP, G.ZBLK, G.ZCP, G.wc

    # ------------------------------------------------------------------------------------------------
    # bridge box with its mounting flange, and the optics back plate
    # ------------------------------------------------------------------------------------------------
    A.asm = "Bridge"
    bx = box(-BX, BX, -BY, BY, Z0, Z1).cut(box(-BX + 4, BX - 4, -BY + 4, BY - 4, Z0 - 1, Z1 + 1))
    bx = bx.cut(box(-66, 66, BY - 5, BY + 1, Z0 - 1, G.NOTCH_Z1))        # top notch for the two turrets, open to the rear
    bx = bx.cut(box(-4, 4, -BY - 1, -BY + 5, Z0 - 1, -192))              # slot for the pinion shaft
    FW, FT, CH = G.FL_W, G.FL_T, 14.0
    X1, Y1 = BX + FW, BY + FW
    fl = prism_xy([(-X1 + CH, -Y1), (X1 - CH, -Y1), (X1, -Y1 + CH), (X1, Y1 - CH), (X1 - CH, Y1), (-X1 + CH, Y1), (-X1, Y1 - CH), (-X1, -Y1 + CH)],
                  Z1 - FT, Z1).cut(box(-BX + 4, BX - 4, -BY + 4, BY - 4, Z1 - FT - 1, Z1 + 1))
    bx = bx.fuse(fl)
    # tapped blocks welded inside the rear rim take the back-plate screws (the 4 mm wall is too thin to tap)
    BP_X, BP_Y = (-285.0, -190.0, -108.0, 108.0, 190.0, 285.0), BY - 8.0
    # rev H (DC-009): the back plate is clamped all along the rim, M4 screws at 27-33 mm pitch.  Beyond the rails (|x| > 120)
    # they come from outside like the first twelve; under the rails and guide blocks (|x| < 100) they come from inside the box,
    # head on the tapped block, thread in the back plate.  Top: not over the turret notch (|x| < 66); bottom: clear of the
    # pinion block and the left rack screws (|x| < 37).
    BP_X2 = [(x, sy) for x in (-222.0, -163.0, -135.0, 135.0, 163.0, 222.0) for sy in (1, -1)] + [(-268.0, 1), (268.0, 1), (-253.0, -1), (253.0, -1)]
    BP_IN = [(x, 1) for x in (-75.0, 75.0)] + [(x, -1) for x in (-75.0, -45.0, 45.0, 75.0)]
    blocks = [(x, sy) for x in BP_X for sy in (1, -1)] + BP_X2 + BP_IN
    for x, sy in blocks:
        bx = bx.fuse(box(x - 8, x + 8, min(sy * (BY - 12), sy * (BY - 4)), max(sy * (BY - 12), sy * (BY - 4)), Z0, Z0 + 10.0))
    for sx in (1, -1):
        bx = bx.fuse(box(sx * 250 - 6, sx * 250 + 6, BY - 12, BY - 4, Z0, Z0 + 10.0))
    try:
        bx = bx.removeSplitter()
    except Exception:
        pass
    (dx1, dy1), (dx2, dy2) = G.JOINT_DOWELS
    bx = bx.cut(box(dx2 - 5.5, dx2 + 5.5, dy2 - 4.0, dy2 + 4.0, Z1 - FT - 1, Z1 + 1))        # slot along x for the second dowel: points at the first
    A.add("Bridge_Box", bx, "fixed", "alu", look="paint_white|flat_black@bridgebox",
          note="welded 6061 box, 4 mm wall, with an 8 mm mounting flange welded on all round from the inside only and thirty-six tapped blocks "
               "inside the rear rim; stress-relieved, then the flange face machined flat within 0.05 mm; rear open, closed by the optics back plate")
    # Joint to the telescope: the flange sits on the machined rear face of the bulkhead.  Sixteen M6 screws clamp it;
    # two 8 mm dowels (one in a round hole, one in a slot) fix its position and, above all, its roll about the tube
    # axis, which is the one movement that would pull the two images apart (scripts/rt_bridge_joint.py).
    for i, (x, y) in enumerate(G.JOINT_BOLTS):
        F.screw(f"Scr_BridgeJoint_{i + 1:02d}", "fixed", (x, y, Z1 - FT), (0, 0, 1), 6, 20, through=["Bridge_Box"], into="Housing_Bulkhead",
                washer="ISO 7092", insert=True)
    for i, (x, y) in enumerate(G.JOINT_DOWELS):
        F.dowel(f"Dowel_BridgeJoint_{i + 1}", "fixed", (x, y, Z1 - FT), (x, y, Z1 + 10.0), 8, press=["Housing_Bulkhead"],
                slide=["Bridge_Box"] if i == 0 else [],
                note=("in a reamed 8 H7 hole in the flange" if i == 0 else "in a slot in the flange, 8 H7 wide, that points at the other dowel"))
    A.joint("fitted", "Dowel_BridgeJoint_2", "Bridge_Box", "8 mm pin in the 8 H7 slot")

    bp = box(-BX, BX, -BY, BY, ZBP, Z0).cut(box(-67, 67, -32, 32, ZBP - 1, Z0 + 1))
    # slot for the travel-stop pin of each carriage: the pin is 5 mm, the slot lets the eye spacing run from 54.0 to 76.5 mm
    # (rev H, DC-004: 0.75 mm longer at its inboard end than in rev G)
    xs = c + 45.0
    s0, s1 = xs - (G.IPD_NOM - G.IPD_STOPS[0]) / 2 - 2.5, xs + (G.IPD_STOPS[1] - G.IPD_NOM) / 2 + 2.5
    slot = prism_xy(rect(s0, -2.5, s1, 2.5), ZBP - 1, Z0 + 1, r=2.5)
    bp = bp.cut(slot).cut(mirror_x(slot))
    A.add("Optics_BackPlate", bp, "fixed", "alu", note="8 mm tooling plate; carries both M3 stages, both rails and the pinion bearing; "
          "screwed to the box all along its rim (34 M4 screws) and stiffened by two edge ribs (rev H, DC-009)")
    k = 0
    for x, sy in [(x, sy) for x in BP_X for sy in (1, -1)] + BP_X2:
        k += 1
        F.screw(f"Scr_BackPlate_{k:02d}", "fixed", (x, sy * BP_Y, ZBP), (0, 0, 1), 4, 16, through=["Optics_BackPlate"], into="Bridge_Box", blind=False)
    for x, sy in BP_IN:
        k += 1
        F.screw(f"Scr_BackPlate_{k:02d}", "fixed", (x, sy * BP_Y, Z0 + 10.0), (0, 0, -1), 4, 16, through=["Bridge_Box"], into="Optics_BackPlate", bottom=0.5,
                note="from inside the box (fitted before the box goes on the bulkhead): the rail and guide blocks cover the outer face here")
    # rev H (DC-009): edge ribs.  A 6 x 22 mm bar along the top and the bottom edge of the back plate over |x| <= 120 mm: 8 mm of it is
    # the flange screwed and bonded to the edge of the plate, 14 mm stands proud of the outer face as the rib.  The bottom rib is
    # cut back to the plate's outer face over |x| < 16 mm, where the lower bearing plate of the eye-spacing shaft sits.
    # dvp/stage2/fea_alignment (variant dc_rib_rim_k100)
    RIB_X, RIB_W, RIB_H = 120.0, 6.0, 14.0
    G.RIB = (RIB_X, RIB_W, RIB_H)
    for sy, nm in ((1, "Top"), (-1, "Bottom")):
        y0, y1 = sorted((sy * BY, sy * (BY + RIB_W)))
        rib = box(-RIB_X, RIB_X, y0, y1, ZBP - RIB_H, Z0)
        if sy > 0:          # 1.5 mm chamfer on the outer top edge: the turret wall passes just above it
            rib = rib.cut(prism_yz([(BY + RIB_W - 1.5, Z0 + 0.01), (BY + RIB_W + 0.01, Z0 + 0.01), (BY + RIB_W + 0.01, Z0 - 1.5)], -RIB_X - 1, RIB_X + 1))
        if sy < 0:
            rib = rib.cut(box(-16.0, 16.0, y0 - 1, y1 + 1, ZBP - 1.0, Z0 + 1))
        A.add(f"Optics_BackPlate_Rib_{nm}", rib, "fixed", "alu",
              note="6061 bar 6 x 22 x 240 mm: flange on the edge of the back plate, 14 x 6 mm rib proud of its outer face; "
                   "bonded (structural epoxy) and screwed to the plate edge (rev H, DC-009)")
        A.joint("bonded", f"Optics_BackPlate_Rib_{nm}", "Optics_BackPlate", "structural epoxy on the plate edge")
        for i, x in enumerate((-100.0, -70.0, -35.0, 0.0, 35.0, 70.0, 100.0) if sy > 0 else (-100.0, -70.0, -35.0, 35.0, 70.0, 100.0)):
            # rev K (Stage 4 P4-INT-4): M3 x 12 at ZBP + 3 (rev J M4 x 12 at ZBP + 4, whose head stood 0.28 mm into the path of the carriages); 12 (not 10) for 6 mm of thread in the plate
            F.screw(f"Scr_BackPlateRib_{nm}_{i + 1}", "fixed", (x, sy * (BY + RIB_W), ZBP + 3.0), (0, -sy, 0), 3, 12, std="ISO 10642",
                    through=[f"Optics_BackPlate_Rib_{nm}"], into="Optics_BackPlate", note="rev K (P4-INT-4): M3, head below the rib top")
    for i, sx in enumerate((1, -1)):
        F.dowel(f"Dowel_BackPlate_{i + 1}", "fixed", (sx * 250, BP_Y, ZBP + 2.0), (sx * 250, BP_Y, Z0 + 6.0), 4, press=["Bridge_Box"], slide=["Optics_BackPlate"],
                note="puts the back plate back in the same place after service")

    A.asm = "IPD_Slide"
    for sy, nm in ((1, "Top"), (-1, "Bottom")):
        y = sy * G.RAIL_Y
        A.add(f"IPD_Rail_{nm}", box(-G.RAIL_L / 2, G.RAIL_L / 2, y - 4.5, y + 4.5, ZBP - 6.5, ZBP), "fixed", "steel", "bought",
              std="Miniature linear guide rail, size 9 (MGN9R), 195 mm, 20 mm hole pitch, stainless, accuracy class P (rev J, P3-DET-8; was H), "
                  "matched to its blocks (rev H requirement, DC-005); mounting holes at x = +-50, +-70, +-90 opened to 4.0 H7 by line-reaming "
                  "with the back plate at assembly (rev J, P3-STR-21; supplier to confirm machinability)",
              note="rail seat on the back plate flat within 0.005 mm over the rail length (rev H requirement, DC-005)")
        for i, x in enumerate(range(-90, 91, 20)):
            if abs(x) >= 50:
                # rev J (P3-STR-21): fitted screw at the rail ends -- M3 thread, 4.0 mm ground shank (m6) through the rail and 4.5 mm into
                # the plate, both holes line-reamed 4.0 H7 after the rails are aligned; the shank carries the shear, the 4 standard screws
                # clamp, so the 3 mm of thread below the reamed hole only holds the screw in (modelled as a non-clamping screw)
                p_ = F.screw(f"Scr_RailFitted_{nm}_{i + 1:02d}", "fixed", (x, y, ZBP - 6.5), (0, 0, 1), 3, 3, std="ISO 7379", shoulder=8.0,
                             through=[f"IPD_Rail_{nm}"], into="Optics_BackPlate", sink=3.0, clamp=False,
                             note="fitted screw M3, 4.0 mm ground shank m6 x 8 mm, 11 mm under the head, hardened stainless (e.g. 1.4125), custom "
                                  "(rev J, P3-STR-21); rail and plate holes line-reamed 4.0 H7 together at assembly")
                p_.std = "Fitted screw M3, 4.0 mm ground shank m6, 8 mm shank + 3 mm thread, hardened stainless 1.4125, custom (rev J, P3-STR-21)"
            else:
                F.screw(f"Scr_Rail_{nm}_{i + 1:02d}", "fixed", (x, y, ZBP - 6.5), (0, 0, 1), 3, 8, through=[f"IPD_Rail_{nm}"], into="Optics_BackPlate", sink=3.0)

    # pinion, shaft and bearings (inside the box, below the beam), knob under the bridge
    zp, yp0, yp1 = -196.0, -37.0, -31.0
    blk = box(-9, 9, -45.5, -38, Z0, -186).cut(cyl((0, -46, zp), (0, -37, zp), 4.0))
    A.add("IPD_PinionBlock", blk, "fixed", "alu", note="on the inner face of the back plate; its two screws sit under the lower rail")
    for i, x in enumerate((-5.5, 5.5)):
        F.screw(f"Scr_PinionBlock_{i + 1}", "fixed", (x, -41.75, ZBP), (0, 0, 1), 3, 16, std="ISO 10642", through=["Optics_BackPlate"], into="IPD_PinionBlock")
    A.add("IPD_Bushing_Upper", tube((0, -45.0, zp), (0, -38.5, zp), 4.0, 2.5), "fixed", "bronze", "bought", std="Sintered bronze bush 5 x 8 x 6.5")
    A.joint("pressed", "IPD_Bushing_Upper", "IPD_PinionBlock")
    A.add("IPD_Shaft", cyl((0, -64, zp), (0, yp1, zp), 2.5), "fixed", "stainless", "bought", std="Ground shaft 5 mm h6 x 33 mm")
    A.joint("bearing", "IPD_Shaft", "IPD_Bushing_Upper", "5 mm shaft in a bronze bush")
    A.add("IPD_Pinion", tube((0, yp0, zp), (0, yp1, zp), 6.0, 2.5), "fixed", "brass", "bought", std="Spur gear, module 0.5, 24 teeth, bore 5 mm, face 6 mm, lead-free brass CW724R or equal (rev L, P5-SAF-19) [HUMAN: supplier REACH / Prop 65 declaration]",
          note="modelled as its pitch cylinder (12 mm)")
    A.joint("pressed", "IPD_Pinion", "IPD_Shaft", "pressed on with retaining compound")
    lp = box(-14, 14, -54, -50, ZBP, -184).cut(cyl((0, -55, zp), (0, -49, zp), 4.0))
    A.add("IPD_LowerBearingPlate", lp, "fixed", "alu", note="screwed to the bottom edge of the back plate; closes the shaft slot of the box")
    for i, x in enumerate((-10.0, 10.0)):
        F.screw(f"Scr_LowerBearingPlate_{i + 1}", "fixed", (x, -54.0, (ZBP + Z0) / 2), (0, 1, 0), 3, 10, std="ISO 10642", through=["IPD_LowerBearingPlate"],
                into="Optics_BackPlate")
    A.add("IPD_Bushing_Lower", tube((0, -54, zp), (0, -50, zp), 4.0, 2.5), "fixed", "bronze", "bought", std="Sintered bronze bush 5 x 8 x 4")
    A.joint("pressed", "IPD_Bushing_Lower", "IPD_LowerBearingPlate")
    A.joint("bearing", "IPD_Shaft", "IPD_Bushing_Lower", "5 mm shaft in a bronze bush")
    A.add("IPD_FrictionWasher", tube((0, -55.2, zp), (0, -54, zp), 5.0, 2.6), "fixed", "steel", "bought", std="Wave spring washer for a 5 mm shaft, 10 mm outside")
    A.joint("seated", "IPD_FrictionWasher", "IPD_LowerBearingPlate")
    A.add("IPD_Knob", tube((0, -64, zp), (0, -55.2, zp), 12.0, 2.5), "fixed", "alu", "bought", color=COPPER, std="Knurled knob 24 mm x 8.8 mm, 5 mm bore")
    F.setscrew("Scr_IPDKnob", "fixed", (0, -59.6, zp + 2.5), (0, 0, -1), 3, 8, into="IPD_Knob", std="ISO 4027", bears_on="IPD_Shaft")
    A.joint("seated", "IPD_Knob", "IPD_FrictionWasher")

    # ------------------------------------------------------------------------------------------------
    # M3 tilt stage (fixed, one per side)
    # ------------------------------------------------------------------------------------------------
    A.asm = "M3_Stage"
    zb3 = -204.0
    # rev H (DC-001): M3 carries the user's image merge.  The stalk stands on a cone-seated pivot screw (set in the factory and
    # locked) and on two differential adjusters, each 36 mm from the pivot along x or along y, so that each turns the stalk
    # about one axis only: the one 36 mm along x turns it about y (horizontal merge), the one 36 mm along y about x
    # (vertical merge).  The pivot, the two adjusters and the pull bolt make a right triangle round the stalk axis, the
    # pull bolt at its centroid.  A 32 mm flange at the foot of the stalk carries the three seats.
    LEV3 = 36.0
    p3 = {"Pivot": (-12.0, -12.0), "Horizontal": (-12.0 + LEV3, -12.0), "Vertical": (-12.0, -12.0 + LEV3)}
    G.merge = dict(stage="M3", lever_h=LEV3, lever_v=LEV3, pitch=0.05, pts=p3)
    stalk = cyl((G.XA, 0, zb3), (G.XA, 0, -100), 27.0).fuse(cyl((G.XA, 0, zb3), (G.XA, 0, zb3 + 6.0), 32.0))
    stalk = stalk.cut(place(lbox(-300, 300, -300, 300, -13.0, 400), F3))
    A.add("M3_Stalk", stalk, "fixedL", "alu_black", note="45 degree holder with a 64 mm foot flange; the mirror is bonded on three silicone pads")
    A.add("M3_Mirror", place(ellipse_plate(G.M3[0] / 2, G.M3[1] / 2, -G.M3[2], 0), F3), "fixedL", "glass", "optic")
    A.joint("bonded", "M3_Mirror", "M3_Stalk", "three RTV silicone pads 10 mm x 1 mm", gap=1.05)
    for i, (pu, pv) in enumerate(((24, 0), (-14, 14), (-14, -14))):
        A.add(f"M3_Pad_{i + 1}", place(cyl((pu, pv, -13.0), (pu, pv, -12.0), 5.0), F3), "fixedL", "rubber", "soft", std="RTV silicone pad 10 mm x 1 mm")
        A.joint("bonded", f"M3_Pad_{i + 1}", "M3_Stalk")
    seat_std = {"Pivot": "Hardened cone seat 8 mm x 2 mm", "Horizontal": "Hardened vee seat 8 mm x 2 mm, groove pointing at the pivot",
                "Vertical": "Hardened flat seat 8 mm x 2 mm"}
    for nm, (ax, ay) in p3.items():
        px, py = G.XA + ax, ay
        A.add(f"M3_Seat_{nm}", cyl((px, py, zb3), (px, py, zb3 + 2.0), 4.0), "fixedL", "steel", std=seat_std[nm], fit=["M3_Stalk"])
    # pivot: ball-ended screw straight in the back plate, set once in the factory, locked by a thin nut on the outer face
    px, py = G.XA + p3["Pivot"][0], p3["Pivot"][1]
    A.cut("Optics_BackPlate", cyl((px, py, ZBP - 0.01), (px, py, Z0 + 0.01), 3.0), "fixedL")          # M6 x 0.5 tapped (modelled at the thread size)
    A.add("M3_PivotScrew", cyl((px, py, ZBP - 10.0), (px, py, zb3), 3.0), "fixedL", "stainless", "bought",
          std="Ball-ended thrust screw M6 x 0.5, 22 mm, hardened ball tip", note="pivot of the M3 stage: set in the factory, then locked (rev H, DC-001)")
    A.joint("thread", "M3_PivotScrew", "Optics_BackPlate", "M6 x 0.5 tapped in the back plate")
    A.joint("seated", "M3_PivotScrew", "M3_Seat_Pivot", "ball tip in the cone seat")
    F.nut("Nut_M3_PivotScrew", "fixedL", (px, py, ZBP), (0, 0, -1), 6, std="ISO 4035", on="M3_PivotScrew", against="Optics_BackPlate",
          note="locks the factory-set pivot screw")
    adj3 = ("Differential adjuster: sleeve M8 x 0.75 outside / M5 x 0.8 inside, non-rotating M5 plunger with ball tip, 0.05 mm per turn, "
            "14 mm knob; on a 36 mm lever: 4.8 arcmin of M3 tilt per turn (rev H, DC-001)")
    for nm in ("Horizontal", "Vertical"):
        px, py = G.XA + p3[nm][0], p3[nm][1]
        A.add(f"M3_MergeBushing_{nm}", tube((px, py, ZBP - 2), (px, py, Z0 + 2), 4.0, 3.0), "fixedL", "brass", "bought", unit="M3 merge adjuster",
              std=adj3, fit=["Optics_BackPlate"], fit_tool=cyl((px, py, ZBP - 0.01), (px, py, Z0 + 0.01), 4.0))
        A.add(f"M3_MergeScrew_{nm}", cyl((px, py, ZBP - 12), (px, py, zb3), 3.0), "fixedL", "stainless", "bought", unit="M3 merge adjuster")
        A.joint("thread", f"M3_MergeScrew_{nm}", f"M3_MergeBushing_{nm}", "differential thread")
        A.joint("seated", f"M3_MergeScrew_{nm}", f"M3_Seat_{nm}", "ball tip on its seat")
        A.add(f"M3_MergeKnob_{nm}", cyl((px, py, ZBP - 20), (px, py, ZBP - 12), 12.0), "fixedL", "alu", "bought", unit="M3 merge adjuster", color=COPPER,
              note=f"user's {nm.lower()} image-merge knob, on the outer face of the back plate; rev J (P3-MNT-8): 24 mm (was 14 mm)")
        A.joint("bought", f"M3_MergeKnob_{nm}", f"M3_MergeScrew_{nm}", "knob on the adjuster")
    A.add("M3_PullSpring", tube((G.XA, 0, ZBP - 16), (G.XA, 0, ZBP), 6.5, 4.0), "fixedL", "steel", "bought",
          std="Compression spring 13 mm outside, 2.5 mm wire, 16 mm at work, about 20 N/mm, 150 N at working length [HUMAN part] (rev L, P5-ENV-2: was 2 mm wire, 48 N)")
    A.joint("seated", "M3_PullSpring", "Optics_BackPlate")
    F.screw("M3_PullBolt", "fixedL", (G.XA, 0, ZBP - 16), (0, 0, 1), 6, 45, through=["Optics_BackPlate"], into="M3_Stalk", washer="ISO 7093-1", clamp=False,
            note="sprung pull bolt: holds the stalk on its pivot and two adjusters")
    A.joint("seated", "Wsh_M3_PullBolt", "M3_PullSpring")

    # ------------------------------------------------------------------------------------------------
    # carriage (L side at the nominal eye spacing; the R side is the mirror image)
    # ------------------------------------------------------------------------------------------------
    A.asm = "Carriage"
    pA = C5 + T5 * 16.0 + X * (-12.0) + N5 * wc           # factory adjuster tip on the back of the M5 cell (rev G: horizontal merge)
    pB = C5 + T5 * (-4.0) + X * 12.0 + N5 * wc            # factory adjuster tip (rev G: vertical merge)
    pP = C5 + T5 * 16.0 + X * 12.0 + N5 * (wc - 1.75)     # pivot ball centre
    tA = (pA.z - ZCP) / N5.z
    tB = (pB.z - ZCP) / N5.z
    G.m5_adj = dict(pA=pA, pB=pB, pP=pP, lever_h=24.0, lever_v=20.0)

    # rev H (DC-004): inner edge at c - 26 (rev G: c - 27), so the two plates keep 2.0 mm at 54 mm eye spacing
    cp = box(c - 26, c + 52, -49, 49, ZCP, ZBLK)
    for p_, t_ in ((pA, tA), (pB, tB)):
        cp = cp.cut(cyl(p_ - N5 * 2.0, p_ - N5 * (t_ + 3.0), 3.4))
        cp = cp.cut(cyl(p_ - N5 * (t_ - 4.0), p_ - N5 * (t_ + 3.0), 6.5))        # counterbore for the lock nut and the cap
    A.add("IPD_CarriagePlate", cp, "car", "alu_black", note="8 mm plate on four guide blocks")
    F.dowel("IPD_StopPin", "car", (xs, 0, ZCP + 1.0), (xs, 0, ZCP + 25.0), 5, press=["IPD_CarriagePlate"],
            note=f"travel stop: runs in a slot of the back plate and limits the eye spacing to {G.IPD_STOPS[0]:.1f} ... {G.IPD_STOPS[1]:.1f} mm")
    A.joint("slide", "IPD_StopPin", "Optics_BackPlate", "5 mm pin in a 5 mm slot", gap=0.05)
    k = 0
    for xb in G.BLK_X:
        for sy in (1, -1):
            k += 1
            y = sy * G.RAIL_Y
            b = box(c + xb - 14.45, c + xb + 14.45, y - 10, y + 10, ZBLK, ZBP - 2.0)
            b = b.cut(box(c + xb - 15, c + xb + 15, y - 4.7, y + 4.7, ZBP - 6.7, ZBP - 1.9))
            A.add(f"IPD_GuideBlock_{k}", b, "car", "steel", "bought", std="Miniature linear guide block, size 9 (MGN9C), stainless, accuracy class P (rev J, P3-DET-8; was H), medium preload "
                      "(Z2 class or equivalent; rev H requirement, DC-009, supersedes the Z1 light preload of DC-005)")
            A.joint("slide", f"IPD_GuideBlock_{k}", f"IPD_Rail_{'Top' if sy > 0 else 'Bottom'}", "recirculating balls", gap=0.25)
            for i, (dx, dy) in enumerate(((5, 7.5), (5, -7.5), (-5, 7.5), (-5, -7.5))):
                F.screw(f"Scr_GuideBlock_{k}_{i + 1}", "car", (c + xb + dx, y + dy, ZCP), (0, 0, 1), 3, 8, through=["IPD_CarriagePlate"],
                        into=f"IPD_GuideBlock_{k}", sink=3.0, bottom=0.5)

    # one-piece carriage body: neck through the back-plate window, M5 seat, floor, side walls, turret
    pw = C5 + N5 * (wc - 3.5)

    def zs(y):
        return pw.z + (y - pw.y) * T5.z / T5.y
    neck = prism_yz([(-28, ZBLK), (28, ZBLK), (28, -204), (22, -204), (22, zs(22)), (-24, zs(-24)), (-28, zs(-24))], c - 25, c + 25)
    floor = box(c - 25, c + 25, -30, -25, -207, -108)
    rib = box(c - 3, c + 3, -38, -30, -180, -108)
    p13, p18 = C6 - N6 * 13.5, C6 - N6 * 18.5

    def f13(y):
        return p13.z + (y - p13.y) * T6.z / T6.y

    def f18(y):
        return p18.z + (y - p18.y) * T6.z / T6.y
    G.f18 = f18
    Fa, Fb = Q - EV * 27.0, Q + EV * 27.0                      # lower / upper edge of the focuser face
    Fai, Fbi = Fa - D6 * 5.0, Fb - D6 * 5.0
    yE = Fb.y
    prof = [(-25, -204), (-25, -176), (24, -176), (24, f13(24)), (yE, f13(yE)), (Fb.y, Fb.z), (Fa.y, Fa.z), (56, -204)]
    walls = [prism_yz(prof, c - 25, c - 21.5), prism_yz(prof, c + 21.5, c + 25)]
    rear_up = box(c - 21.5, c + 21.5, 28, Fai.y, -204, -200.5)
    face = prism_yz([(Fa.y, Fa.z), (Fb.y, Fb.z), (Fbi.y, Fbi.z), (Fai.y, Fai.z)], c - 21.5, c + 21.5)
    topcap = prism_yz([(Fb.y, Fb.z), (yE, f13(yE)), (yE - 3.5, f13(yE - 3.5)), (Fbi.y, Fbi.z)], c - 21.5, c + 21.5)
    body = fuse([neck, floor, rib] + walls + [rear_up, face, topcap])
    body = body.cut(cyl(Q - D6 * 9.0, Q + D6 * 2.0, 18.2))                      # focuser bore
    for p_, t_ in ((pA, tA), (pB, tB)):
        body = body.cut(cyl(p_ - N5 * 2.0, p_ - N5 * (t_ + 3.0), 3.4))          # adjuster clearance
    pS = C5 + T5 * 9.3 + X * 4.0 + N5 * wc
    body = body.cut(cyl(pS - N5 * 3.0, pS - N5 * 17.0, 3.2))                     # spring pocket
    A.add("Carriage_Body", body, "car", "alu_black",
          note="one piece: neck through the back-plate window, M5 seat, floor with M4 bracket seat, side walls, turret with focuser face. "
               "Focuser seat face: square to the carriage datum (the face on the carriage plate) within 2 arcmin, with two 3 mm dowel holes "
               "for the focuser (rev H requirement, DC-002 / DC-005)")
    # rev H: the first screw moved from (-17, -20) to (-20, -23), clear of the counterbore of the M5 factory adjuster
    for i, (dx, dy) in enumerate(((-20, -23), (17, -20), (-17, 18), (17, 18))):
        F.screw(f"Scr_Body_{i + 1}", "car", (c + dx, dy, ZCP), (0, 0, 1), 4, 16, through=["IPD_CarriagePlate"], into="Carriage_Body", sink=4.0)
    for i, (dx, dy) in enumerate(((-20, 0), (20, 0))):
        F.dowel(f"Dowel_Body_{i + 1}", "car", (c + dx, dy, ZCP + 1.0), (c + dx, dy, ZCP + 15.0), 4, press=["IPD_CarriagePlate"], slide=["Carriage_Body"])
    fine_stage(A, F, G, c, ZCP, ZBLK)

    # M4 on its bracket (set once in the shop: three push screws and a sprung pull screw)
    br = fuse([place(lbox(-27, 18, -25, 21, -18, -12), F4), place(lbox(-17, -13, -21, 15, -34, -18), F4),
               prism_xz([(c + 6.36, -118.18), (c - 24, -148.5), (c - 24, -118.18)], -25, -21)])
    A.add("M4_Bracket", br, "car", "alu_black", note="angle bracket on the carriage floor: two M3 screws and two 2 mm dowels")
    for i, (dx, dz) in enumerate(((-12, -124), (-18, -132))):
        F.screw(f"Scr_M4Bracket_{i + 1}", "car", (c + dx, -21, dz), (0, -1, 0), 3, 10, through=["M4_Bracket"], into="Carriage_Body", blind=False)
    for i, (dx, dz) in enumerate(((-2, -121), (-21, -142))):
        F.dowel(f"Dowel_M4Bracket_{i + 1}", "car", (c + dx, -29, dz), (c + dx, -21, dz), 2, press=["Carriage_Body"], slide=["M4_Bracket"])
    A.add("M4_Mirror", place(ellipse_plate(G.M4[0] / 2, G.M4[1] / 2, -6, 0), F4), "car", "glass", "optic")
    m4cell = place(ellipse_plate(G.M4[0] / 2 - 0.5, G.M4[1] / 2 - 0.5, wc, wc + G.CELL_T), F4)
    # rev H (DC-004): the inboard tip of the cell is cut by the plane x = c - 25.5 (behind the glass, outside the beam and the pads)
    m4cell = m4cell.cut(box(c - 85.5, c - 25.5, -60, 60, -260, -60))
    A.add("M4_Cell", m4cell, "car", "alu_black", note="back plate of the mirror; inboard tip cut at 25.5 mm from the eyepiece axis")
    A.joint("bonded", "M4_Mirror", "M4_Cell", "three RTV pads, 1.0 mm thick", gap=1.05)
    for i, (u, v) in enumerate(((-8, 0), (7, 12), (7, -12))):
        F.setscrew(f"M4_Push_{i + 1}", "car", lpt(F4, u, v, wc), G.n4, 3, 10, into="M4_Bracket", bears_on="M4_Cell", locknut=True)
    A.add("M4_PullSprings", place(tube((0, 0, -19.0), (0, 0, -18.0), 4.0, 1.6), F4), "car", "steel", "bought",
          std="DIN 2093 disc spring 8 x 3.2 x 0.3, two in series", note="about 40 N at working height")
    A.joint("seated", "M4_PullSprings", "M4_Bracket")
    F.screw("M4_Pull", "car", lpt(F4, 0, 0, -19.0), G.n4, 3, 12, through=["M4_Bracket"], into="M4_Cell", clamp=False, blind=False)
    A.joint("seated", "M4_Pull", "M4_PullSprings")

    # M5: pivot ball plus two adjusters at right angles, one tension spring.  Rev H (DC-001): no longer the user's merge (that is
    # on M3 now); the two adjusters are set in the factory, locked by a thin nut in a counterbore of the carriage plate and covered by a cap.
    A.add("M5_Mirror", place(ellipse_plate(G.M5[0] / 2, G.M5[1] / 2, -6, 0), F5), "car", "glass", "optic")
    A.add("M5_Cell", place(ellipse_plate(G.M5[0] / 2 - 0.5, G.M5[1] / 2 - 0.5, wc, wc + G.CELL_T), F5), "car", "alu_black")
    # rev K (Stage 4, 0.05 mm3 interference tolerance): the cell rim met the carriage body in a 0.2 mm3 sliver; 0.3 mm clearance round the cell
    A.cut("Carriage_Body", place(ellipse_plate(G.M5[0] / 2 - 0.2, G.M5[1] / 2 - 0.2, wc - 0.3, wc + G.CELL_T + 0.3), F5))
    A.joint("bonded", "M5_Mirror", "M5_Cell", "three RTV pads, 1.0 mm thick", gap=1.05)
    A.add("M5_PivotBall", sphere(pP, 2.5), "car", "steel", "bought", std="Bearing ball 5 mm, grade 25")
    A.fit("M5_PivotBall", "M5_Cell", "seated", "90 degree cone seat")
    A.fit("M5_PivotBall", "Carriage_Body", "seated", "90 degree cone seat")
    # tension spring between two 2 mm cross pins: one across a pocket in the back of the cell, one across the pocket in the body
    A.cut("M5_Cell", cyl(pS - N5 * 0.01, pS + N5 * 2.6, 2.7))
    F.dowel("M5_SpringPin_Cell", "car", pS + N5 * 1.4 - X * 4.0, pS + N5 * 1.4 + X * 4.0, 2, press=["M5_Cell"])
    F.dowel("M5_SpringPin_Body", "car", pS - N5 * 14.5 - X * 5.0, pS - N5 * 14.5 + X * 5.0, 2, press=["Carriage_Body"])
    A.add("M5_Spring", tube(pS - N5 * 1.0, pS - N5 * 12.5, 2.5, 1.4), "car", "steel", "bought",
          std="Extension spring 5 mm outside, 1.1 mm wire, hooks at 16 mm, about 20 N at length [HUMAN part] (rev L, P5-ENV-2: was 0.8 mm wire, 6 N)", note="hooked onto the two cross pins")
    A.joint("spring", "M5_Spring", "M5_SpringPin_Cell", "hook", gap=3.5)
    A.joint("spring", "M5_Spring", "M5_SpringPin_Body", "hook", gap=3.5)
    adj_std = ("Differential adjuster: sleeve M8 x 0.75 outside / M5 x 0.8 inside, non-rotating M5 plunger, 0.05 mm per turn, no knob; "
               "factory setting only (rev H, DC-001)")
    for nm, p_, t_ in (("Horizontal", pA, tA), ("Vertical", pB, tB)):
        A.add(f"M5_AdjBushing_{nm}", tube(p_ - N5 * 3.5, p_ - N5 * 15.5, 4.0, 3.0), "car", "brass", "bought", unit="M5 factory adjuster",
              std=adj_std, fit=["Carriage_Body"], fit_tool=cyl(p_ - N5 * 3.5, p_ - N5 * 15.5, 4.0))
        # the screw ends 0.8 mm inside the outer face of the carriage plate: nothing to turn from outside
        scr = cyl(p_, p_ - N5 * (t_ - 0.8), 3.0)
        A.add(f"M5_AdjScrew_{nm}", scr, "car", "stainless", "bought", unit="M5 factory adjuster")
        A.joint("thread", f"M5_AdjScrew_{nm}", f"M5_AdjBushing_{nm}", "differential thread")
        A.joint("seated", f"M5_AdjScrew_{nm}", "M5_Cell", "plunger tip on the back of the cell")
        F.nut(f"Nut_M5_AdjScrew_{nm}", "car", p_ - N5 * (t_ - 4.0), N5 * -1.0, 6, std="ISO 4035", on=f"M5_AdjScrew_{nm}", against="IPD_CarriagePlate",
              note="locks the factory-set M5 adjuster")
        cap = cyl(p_ - N5 * (t_ - 0.8), p_ - N5 * (t_ + 3.0), 6.5).common(box(c - 60, c + 60, -60, 60, ZCP, ZCP + 10))
        A.add(f"M5_AdjCap_{nm}", cap, "car", "abs", std="Press-in cover cap for a 13 mm bore, black ABS", note="covers the factory-set M5 adjuster")
        A.joint("pressed", f"M5_AdjCap_{nm}", "IPD_CarriagePlate", "in the counterbore, flush with the outer face")

    # M6 behind a removable cover on the front of the turret (set once in the shop)
    A.add("M6_Mirror", place(ellipse_plate(G.M6[0] / 2, G.M6[1] / 2, -6, 0), F6), "car", "glass", "optic")
    A.add("M6_Cell", place(ellipse_plate(G.M6[0] / 2 - 0.5, G.M6[1] / 2 - 0.5, wc, wc + G.CELL_T), F6), "car", "alu_black")
    A.joint("bonded", "M6_Mirror", "M6_Cell", "three RTV pads, 1.0 mm thick", gap=1.05)
    cover = prism_yz([(24, f13(24)), (yE, f13(yE)), (yE, f18(yE)), (24, f18(24))], c - 25, c + 25)
    A.add("M6_Cover", cover, "car", "alu_black", note="5 mm plate parallel to M6; carries the M6 push and pull screws; four M2 screws into the side walls")
    for i, (u, v) in enumerate(((-28.5, 23.25), (-28.5, -23.25), (34, 23.25), (34, -23.25))):
        F.screw(f"Scr_M6Cover_{i + 1}", "car", lpt(F6, u, v, -18.5), N6, 2, 8, through=["M6_Cover"], into="Carriage_Body", blind=False)
    for i, (u, v) in enumerate(((20, 0), (-8, 10), (-8, -10))):
        F.setscrew(f"M6_Push_{i + 1}", "car", lpt(F6, u, v, wc), N6, 3, 10, into="M6_Cover", bears_on="M6_Cell", locknut=True)
    A.add("M6_PullSprings", place(tube((4, 0, -19.5), (4, 0, -18.5), 4.0, 1.6), F6), "car", "steel", "bought",
          std="DIN 2093 disc spring 8 x 3.2 x 0.3, two in series", note="about 40 N at working height")
    A.joint("seated", "M6_PullSprings", "M6_Cover")
    F.screw("M6_Pull", "car", lpt(F6, 4, 0, -19.5), N6, 3, 12, through=["M6_Cover"], into="M6_Cell", clamp=False, blind=False)
    A.joint("seated", "M6_Pull", "M6_PullSprings")

    # helical focuser: base and ring ride on the turret, drawtube and eyepiece travel
    base = fuse([cyl(Q, Q + D6 * 5.0, 25.0), cyl(Q + D6 * 5.0, Q + D6 * G.FOC_BARREL, 21.0)]).cut(cyl(Q - D6 * 1.0, Q + D6 * (G.FOC_BARREL + 1.0), 18.1))
    A.add("Focuser_Base", base, "car", "alu_black", "bought", unit="Helical focuser",
          std=f"1.25 inch non-rotating helical focuser, 50 mm flange with four M3 tapped holes on 45 mm and two 3 mm dowel holes, "
              f"travel at least {G.FOC_DOWN + G.FOC_UP:.1f} mm ({G.FOC_DOWN:.1f} in / {G.FOC_UP:.1f} out of the nominal shoulder position), "
              f"{G.FOC_LEAD:.0f} mm per turn, V-seat eyepiece holder with top clamp.  Rev H requirements: drawtube guide preloaded (zero play); "
              f"over the whole travel the eyepiece seat wanders sideways no more than 0.005 mm per axis and tilts no more than 0.5 arcmin per axis; "
              f"focuser axis square to the flange face within 2 arcmin (DC-002, DC-003, DC-005)",
          note="located on the turret face by two 3 mm dowel pins, not by its screws (rev H, DC-005)")
    A.add("Focuser_Ring", tube(Q + D6 * 5.5, Q + D6 * G.FOC_RING, 26.0, 21.2), "car", "alu", "bought", unit="Helical focuser", color=COPPER)
    A.joint("bought", "Focuser_Ring", "Focuser_Base", "focusing ring on the base", gap=0.6)
    for i, a in enumerate((45, 135, 225, 315)):
        pq = Q + X * (22.5 * math.cos(math.radians(a))) + EV * (22.5 * math.sin(math.radians(a))) - D6 * 5.0
        F.screw(f"Scr_Focuser_{i + 1}", "car", pq, D6, 3, 10, through=["Carriage_Body"], into="Focuser_Base", blind=False,
                note="from inside the turret, reached with the M6 cover off")
    for i, a in enumerate((0, 180)):            # rev H (DC-005): the focuser is located by two dowels; rev G floated on its four screws
        pq = Q + X * (22.5 * math.cos(math.radians(a)))
        F.dowel(f"Dowel_Focuser_{i + 1}", "car", pq - D6 * 4.0, pq + D6 * 3.0, 3, press=["Carriage_Body"], slide=["Focuser_Base"],
                note="locates the focuser on the turret face")
    sh = G.HFOC
    dt = fuse([cyl(Q + D6 * (sh - G.FOC_DT), Q + D6 * sh, 18.0), cyl(Q + D6 * (sh - G.FOC_COLLAR), Q + D6 * sh, 22.5)])
    # rev H (DC-003): the top 10 mm of the drawtube is a 90 degree V-seat.  In the frame of the eyepiece (z along its axis, y = down,
    # i.e. away from the top of the turret) the barrel lies in two flats at +-45 degrees from straight down and is pressed into them
    # by a spring plunger from the top; elsewhere the bore is 0.75 mm clear of the barrel.  The shoulder face is square to the axis.
    VL, RB = 10.0, 15.85
    DTOP = frame(Q + D6 * sh, D6, X)
    vee = prism_xy([(0, RB / SQ), (40, RB / SQ - 40), (40, -40), (-40, -40), (-40, RB / SQ - 40)], -VL, 0.01).common(cyl((0, 0, -VL), (0, 0, 0.01), RB + 0.75))
    dt = dt.cut(cyl(Q + D6 * (sh - G.FOC_DT - 0.1), Q + D6 * (sh - VL + 0.01), 15.9)).cut(place(vee, DTOP))
    A.add("Focuser_Drawtube", dt, "foc", "alu_black", "bought", unit="Helical focuser",
          note="non-rotating; the eyepiece barrel sits in a 90 degree V-seat in its top end, pushed into it by a spring plunger "
               "(rev H, DC-003; rev G: compression ring and thumbscrew)")
    A.joint("slide", "Focuser_Drawtube", "Focuser_Base", "drawtube in the focuser", gap=0.15)
    # top clamp: spring plunger with a knurled head, radial through the collar, 2 mm below the shoulder face, from the top side
    A.cut("Focuser_Drawtube", place(cyl((0, -RB - 0.01, -2.0), (0, -22.51, -2.0), 1.25), DTOP))         # M3 tapped hole (modelled at the tap drill)
    # rev M (OI-034, REQ-ME-011, P3-MNT-8 remainder): the 22 mm lever moved radially out from r 22.5 to r 46 on a 3.5 mm stainless shank, so it stands
    # 20 mm outside the focus ring (r 26) instead of in the ring's own radius band (rev L: focus ring to clamp 2.2 mm by the r512 method).  The
    # shank stays below the shoulder plane (z <= -0.25), so any eyepiece body (<= 48 mm, docs/Eyepiece_Purchase_Spec.md) clears it; at full-in
    # focus the shank passes 1.75 mm above the top of the ring (rev L lever 1.0 mm).
    R_LEV = 46.0
    clamp = fuse([place(cyl((0, -RB, -2.0), (0, -22.5, -2.0), 1.25), DTOP), place(cyl((0, -22.5, -2.0), (0, -R_LEV, -2.0), 1.75), DTOP)])
    A.add("Focuser_ClampPlunger", clamp, "foc", "stainless", "bought", unit="Helical focuser",
          std="Spring plunger M3 with acetal tip, about 5 N end force, with a 3.5 mm stainless extension shank to r 46 mm (rev M, OI-034; "
              "rev J-L: 22 mm lever directly on the plunger at r 22.5) [HUMAN part: custom length]",
          note="presses the eyepiece barrel into the V-seat; pulled out by the lever Focuser_ClampLever")
    A.joint("thread", "Focuser_ClampPlunger", "Focuser_Drawtube", "M3 tapped radially in the collar")
    A.add("Focuser_ClampLever", place(box(-11.0, 11.0, -R_LEV - 3.5, -R_LEV, -4.5, -0.5), DTOP), "foc", "stainless", "bought", unit="Helical focuser",
          std="T-lever 22 x 3.5 x 4 mm on the end of the plunger shank (rev M, OI-034; P3-MNT-8: 22 mm lever)",
          note="rev M (OI-034): the eyepiece-clamp control, 20 mm radially outside the focus ring (REQ-ME-011 glove rule)")
    A.joint("pressed", "Focuser_ClampLever", "Focuser_ClampPlunger", "cross-pinned on the end of the shank", gap=0.05)
    # eyepiece: 24 mm wide-field, 1.25 inch barrel.  Local frame: z along the eyepiece axis toward the eye, shoulder at z = 0.
    A.asm = "Eyepieces"
    ME = frame(CF, D6, X)
    ep_std = ("Wide-field eyepiece 24 mm, 68 degrees apparent field, 1.25 inch barrel, 27 mm field stop; supplied as a matched pair "
              "(rev H requirement, DC-003): focal lengths within 0.2 % of each other, barrel diameters within 0.004 mm of each other (rev J, P3-DET-7; was 0.01), "
              "optical axis centred within 0.005 mm on the barrel axis, shoulder face square to the barrel")
    ep = lambda prof, r=0.0: place(lathe(prof, r=r), ME)
    A.add("Eyepiece_Barrel", ep([(14.35, -29.0), (15.85, -28.0), (15.85, -17.0), (15.3, -16.2), (15.3, -9.0), (15.85, -8.2), (15.85, 0.0), (14.35, 0.0)]),
          "foc", "brass", "bought", look="chrome", unit="Eyepiece 24 mm", std=ep_std, mass_g=55.0)
    A.add("Eyepiece_Body", ep([(13.5, 0.0), (20.5, 0.0), (23.0, 3.0), (23.0, 9.0), (22.0, 9.6), (22.0, 31.0), (23.0, 31.6), (23.0, 40.0), (21.0, 47.0), (14.0, 47.0),
                               (13.5, 45.0)]), "foc", "alu_black", "bought", unit="Eyepiece 24 mm", mass_g=140.0)
    grip = lathe([(22.0, 10.2), (23.3, 10.2), (23.3, 30.4), (22.0, 30.4)], r=[0, 0.5, 0.5, 0])
    for k in range(60):                                                    # fluted rubber grip
        a_ = 2 * math.pi * k / 60
        grip = grip.cut(cyl((23.55 * math.cos(a_), 23.55 * math.sin(a_), 10.0), (23.55 * math.cos(a_), 23.55 * math.sin(a_), 30.6), 0.6))
    A.add("Eyepiece_Grip", place(grip, ME), "foc", "rubber", "bought", unit="Eyepiece 24 mm", mass_g=8.0)
    A.add("Eyepiece_Accent", ep([(23.0, 34.0), (23.25, 34.0), (23.25, 36.0), (23.0, 36.0)]), "foc", "alu", "bought", look="copper_anod", color=COPPER,
          unit="Eyepiece 24 mm", mass_g=1.0)
    A.add("Eyepiece_EyeCup", ep([(18.0, 47.0), (21.0, 47.0), (22.5, 52.0), (23.5, 60.0), (22.0, 60.5), (20.5, 53.0), (18.0, 50.0)]), "foc", "rubber", "bought",
          unit="Eyepiece 24 mm", mass_g=6.0)
    A.add("Eyepiece_FieldLens", ep([(0.0, 6.0)] + [(r_, 6.0 + r_ * r_ / 90.0) for r_ in (4, 8, 11, 13.5)] + [(13.5, 10.5), (0.0, 10.5)]), "foc", "glass", "bought",
          look="lens_coated", unit="Eyepiece 24 mm", mass_g=12.0)
    A.add("Eyepiece_EyeLens", ep([(0.0, 47.6)] + [(r_, 47.6 - r_ * r_ / 70.0) for r_ in (3, 6, 9, 11, 13.5)] + [(13.5, 43.0), (0.0, 43.0)]), "foc", "glass", "bought",
          look="lens_coated", unit="Eyepiece 24 mm", mass_g=18.0)
    # rev J (P3-DET-2 / P3-ELE-1): dew heater strap round each eyepiece, 1.5 W at 12 V, from the accessory output, closed loop
    A.add("Eyepiece_HeaterStrap", ep([(23.3, 31.7), (25.0, 31.7), (25.0, 39.7), (23.3, 39.7)]), "foc", "rubber", "bought", look="flat_black",
          mass_g=15.0, std="Dew heater strap for a 46 mm eyepiece body, 8 mm wide, 96 ohm (1.5 W at 12 V), with 1 m lead and a 3.5 mm plug [HUMAN part choice]",
          note="rev J (P3-DET-2): keeps the eye lens at or above 21 C (above the dew point)")
    A.joint("clamped", "Eyepiece_HeaterStrap", "Eyepiece_Body", "hook-and-loop strap", gap=0.35)
    A.joint("clamped", "Eyepiece_Barrel", "Focuser_Drawtube", "barrel in the 90 degree V-seat of the drawtube", gap=0.02)
    A.joint("seated", "Focuser_ClampPlunger", "Eyepiece_Barrel", "plunger tip on the barrel", gap=0.02)
    A.joint("seated", "Eyepiece_Body", "Focuser_Drawtube", "shoulder of the eyepiece on the top of the drawtube")
    for nm in ("Barrel", "Grip", "Accent", "EyeCup", "FieldLens", "EyeLens"):
        A.joint("bought", f"Eyepiece_{nm}", "Eyepiece_Body", "part of the eyepiece", gap=0.05)
    A.asm = "Carriage"

    # racks: L behind the pinion, R in front of it, so the two carriages move by equal and opposite amounts.
    # A 1 mm spacer under each rack; two M2.5 screws from below through rack and spacer into the carriage floor.
    A.add("IPD_Rack_L", box(c - 48, c - 4, yp0, yp1, -207, -202), "carL", "brass", "bought", std="Rack, module 0.5, 5 x 6 mm section, 44 mm long, lead-free brass CW724R or equal (rev L, P5-SAF-19) [HUMAN: supplier REACH / Prop 65 declaration]",
          note="modelled up to its pitch line")
    A.add("IPD_Rack_R", box(-(c - 4), -(c - 48), yp0, yp1, -190, -185), "carR", "brass", "bought", std="Rack, module 0.5, 5 x 6 mm section, 44 mm long, lead-free brass CW724R or equal (rev L, P5-SAF-19) [HUMAN: supplier REACH / Prop 65 declaration]")
    # rev H (DC-004): spacers end at c - 22 (rev G: c - 25), clear of the pinion's tooth tips at 54 mm eye spacing
    A.add("IPD_RackSpacer_L", box(c - 22, c - 4, -31, -30, -207, -202), "carL", "stainless", std="Shim 1 x 5 x 18 mm, stainless")
    A.add("IPD_RackSpacer_R", box(-(c - 4), -(c - 22), -31, -30, -190, -185), "carR", "stainless", std="Shim 1 x 5 x 18 mm, stainless")
    for tag, sgn, zr in (("L", 1, -204.5), ("R", -1, -187.5)):
        A.joint("gear", f"IPD_Rack_{tag}", "IPD_Pinion", "module 0.5 mesh", gap=0.05)
        for i, dx in enumerate((-14, -7)):
            F.screw(f"Scr_Rack_{tag}_{i + 1}", "car" + tag, (sgn * (c + dx), yp0, zr), (0, 1, 0), 2.5, 12, through=[f"IPD_Rack_{tag}", f"IPD_RackSpacer_{tag}"],
                    into="Carriage_Body", blind=False)

    # light seals: an angle on each turret slides over the top of the bridge; a pleated seal sits between the turrets
    # rev H: the leaf starts 0.5 mm above the top rib of the back plate (rev G: z = -209)
    shut = box(c + 25, c + 58, BY + 0.6, BY + 2.1, Z0 + 0.5, G.NOTCH_Z1 + 3).fuse(box(c + 25, c + 26.5, BY + 0.6, BY + 12.0, -200, -170))
    A.add("IPD_Shutter", shut, "car", "alu_black", note="1.5 mm folded sheet: a leaf over the bridge and a tab on the turret wall")
    for i, zt in enumerate((-192.0, -178.0)):
        F.screw(f"Scr_Shutter_{i + 1}", "car", (c + 26.5, BY + 7.0, zt), (-1, 0, 0), 2, 5, through=["IPD_Shutter"], into="Carriage_Body", blind=False)
    A.add("IPD_Bellows", box(-(c - 25), c - 25, BY + 0.6, BY + 5.0, -204, G.NOTCH_Z1 + 3), "fixed", "rubber", "soft", std="Pleated neoprene seal, 15 x 4.4 x 68 mm",
          note="bonded to the inner wall of each turret")
    A.joint("bonded", "IPD_Bellows", "Bridge_Box", "rests on the box; bonded to the two turret walls", gap=1.0)
    # eye-spacing scale on the outer face of the top rib (rev G: on the top edge of the back plate), pointer on each carriage plate
    zr = G.ZBP - G.RIB[2]
    A.add("IPD_Scale", box(-45, 45, G.BY, G.BY + G.RIB[1], zr - 0.4, zr), "fixed", "alu",
          note=f"engraved strip, {math.ceil(G.IPD_STOPS[0]):.0f} to 76 mm in 1 mm steps (each carriage moves half)",
          color=(0.9, 0.9, 0.88), std="Anodised aluminium strip 90 x 6 x 0.4 mm, laser engraved")
    A.joint("bonded", "IPD_Scale", "Optics_BackPlate_Rib_Top", "self-adhesive")
    A.add("IPD_Pointer", box(c - 0.6, c + 0.6, 49.0, G.BY + 5.0, G.ZCP + 1.0, zr - 1.0), "car", "stainless",
          note="index on the top edge of the carriage plate, reaching under the scale", std="Stainless index 1.2 x 6 x 2 mm")
    A.joint("bonded", "IPD_Pointer", "IPD_CarriagePlate", "epoxy")


def beam_legs(G, c, sx=1, margin=1.0):
    """Solids that the light occupies (full 27 mm field plus a margin), for one side at half eye spacing c.
    Each leg is a cone clipped by the planes of the mirrors at its two ends."""
    C3 = V(G.XA, 0, G.Z3)
    C4, C5, C6, CF, Q = G.pts(c)
    F3 = mframe(C3, G.u3, G.n3)
    F4, F5, F6 = mframe(C4, G.x4, G.n4), mframe(C5, G.T5, G.N5), mframe(C6, G.T6, G.N6)
    d6, d5, d4 = G.L6F, G.L6F + G.L56, G.L6F + G.L56 + G.L45
    d3 = d4 + (G.XA - c)
    behind = lambda F_: place(lbox(-400, 400, -400, 400, -800, 0.0), F_)
    r = lambda d: G.beam_r(d) + margin
    legs = []

    def leg(p0, d0, p1, d1, clips, ext=45.0):
        ax = unit(p1 - p0)
        a, b = p0 - ax * ext, p1 + ax * ext
        s = cone(a, b, r(d0 + ext), r(d1 - ext))
        for F_ in clips:
            s = s.cut(behind(F_))
        return s
    legs.append(("M2-M3", leg(C3 + V(0, 0, 90), d3 + 90, C3, d3, [F3], ext=0.0).fuse(leg(C3 + V(0, 0, 40), d3 + 40, C3, d3, [F3]))))
    legs.append(("M3-M4", leg(C3, d3, C4, d4, [F3, F4])))
    legs.append(("M4-M5", leg(C4, d4, C5, d5, [F4, F5])))
    legs.append(("M5-M6", leg(C5, d5, C6, d6, [F5, F6])))
    legs.append(("M6-focus", cone(C6 - G.D6 * 40.0, CF, r(d6 + 40.0), r(0.0)).cut(behind(F6))))
    if sx < 0:
        legs = [(n, mirror_x(s)) for n, s in legs]
    return legs


# ------------------------------------------------------------------------------------------------
# rev J, P3-TUB-3: two-axis fine stage of the right eyepiece channel
# ------------------------------------------------------------------------------------------------
STAGE = dict(stroke_x=0.25, stroke_y=0.15, lead=0.25, steps=200, micro=4, slot=0.6)


def fine_stage(A, F, G, c, ZCP, ZBLK):
    """The carriage plate becomes a monolithic two-axis flexure: wire-EDM slots 0.6 mm wide separate a platform (under the
    carriage body: body screws and dowels) from the frame (on the four guide blocks); four bridges in the slots stand for the
    flexure blades (detail design and FE of the blades: open item).  The plate is the same part on both sides.  On the left the
    platform is locked to the frame by two lock plates; on the right two captive linear steppers on the outer face of the plate move
    it (x +/-0.25 mm, y +/-0.15 mm) from the altitude/temperature table of the firmware.  L coordinates below; the right-hand parts
    are mirrored (group carR)."""
    s = STAGE["slot"]
    # platform outline: x c-26 (inner edge of the plate) .. c+25, y -28 .. +28, plus a tongue under the vertical M5 adjuster
    x0, x1, y0, y1 = c - 27.0, c + 25.0, -28.0, 28.0
    t0, t1, ty = c + 3.5, c + 19.0, -46.0
    slots = [box(x0, x1 + s, y1, y1 + s, ZCP - 1, ZBLK + 1),                       # top
             box(x1, x1 + s, y0 - s, y1 + s, ZCP - 1, ZBLK + 1),                    # outer side
             box(x0, t0, y0 - s, y0, ZCP - 1, ZBLK + 1), box(t1, x1 + s, y0 - s, y0, ZCP - 1, ZBLK + 1),   # bottom, either side of the tongue
             box(t0 - s, t0, ty - s, y0, ZCP - 1, ZBLK + 1), box(t1, t1 + s, ty - s, y0, ZCP - 1, ZBLK + 1),
             box(t0 - s, t1 + s, ty - s, ty, ZCP - 1, ZBLK + 1)]
    sl = fuse(slots)
    # the bridges (flexure blades): two across the top / bottom slots (bend in x), two across the side slot (bend in y)
    for b in (box(c + 8.0, c + 10.0, y1 - 0.1, y1 + s + 0.1, ZCP - 2, ZBLK + 2), box(c - 12.0, c - 10.0, y0 - s - 0.1, y0 + 0.1, ZCP - 2, ZBLK + 2),
              box(x1 - 0.1, x1 + s + 0.1, -10.0, -8.0, ZCP - 2, ZBLK + 2), box(x1 - 0.1, x1 + s + 0.1, 12.0, 14.0, ZCP - 2, ZBLK + 2)):
        sl = sl.cut(b)
    A.cut("IPD_CarriagePlate", sl)
    p = A.get("IPD_CarriagePlate")
    p.note = ("8 mm plate on four guide blocks; rev J (P3-TUB-3): monolithic two-axis flexure stage, platform under the carriage body cut "
              "free by 0.6 mm wire-EDM slots; blade detail (four compound blades about 0.6 x 18 mm) and its FE are an open item")
    G.stage = dict(platform=(x0, x1, y0, y1), tongue=(t0, t1, ty))

    def R(shape):
        return mirror_x(shape)

    def RP(x, y, z):
        return (-x, y, z)

    zo = ZCP                                                    # outer face of the plate
    # ---- left: two lock plates across the slots
    A.asm = "Carriage"
    for nm, bx_, pa, pb in (("X", box(c + 18.0, c + 33.0, -9.0, -1.0, zo - 6.0, zo), (c + 21.5, -5.0), (c + 29.5, -5.0)),
                            ("Y", box(c - 5.0, c + 2.0, -35.0, -21.0, zo - 6.0, zo), (c - 1.5, -25.5), (c - 1.5, -32.0))):
        A.add(f"Stage_LockPlate_{nm}_L", bx_, "carL", "stainless", note="rev J (P3-TUB-3): locks the flexure platform of the left carriage to its frame")
        for k, (px, py) in enumerate((pa, pb)):
            F.screw(f"Scr_StageLock_{nm}_{k + 1}_L", "carL", (px, py, zo - 6.0), (0, 0, 1), 3, 12, through=[f"Stage_LockPlate_{nm}_L"],
                    into="IPD_CarriagePlate", sink=0.0)
    # ---- right: push lugs on the platform, motor brackets on the frame, two captive linear steppers, two home sensors
    zc = zo - 11.0                                              # actuator axis
    mstd = ("Captive linear stepper, NEMA 8 (20 mm square), 0.25 mm lead (1.25 um per full step), 200 steps, bipolar, about 0.5 A per phase rated, "
            "self-locking lead screw, >= 1 mm stroke, >= 10 N thrust [HUMAN part choice; e.g. a size-8 captive linear actuator]; driven by a TMC5160 "
            "(DRV3 x, DRV4 y) at 256 microsteps = 204.8 microsteps per um; run current 0.3 A rms, hold current 0 after each move (the screw is "
            "self-locking) [ASSUME, set in GB16_FS_*]")
    sstd = ("Subminiature snap-action switch (home), 2 wires, normally closed, to the reference input of the driver (REF and 0 V of J17 / J18) "
            "[HUMAN part choice; rev J: a 2-wire switch because J17/J18 carry no sensor supply]")
    lugs = {"X": box(c + 0.0, c + 12.0, 2.0, 12.0, zo - 16.0, zo), "Y": box(c - 5.0, c + 2.0, -27.4, -17.5, zo - 16.0, zo)}
    for nm, lg in lugs.items():
        A.add(f"Stage_PushLug_{nm}_R", R(lg), "carR", "stainless", note="rev J (P3-TUB-3): hardened pad for the actuator tip, on the flexure platform")
    F.screw("Scr_StageLug_X_R", "carR", RP(c + 6.0, 7.0, zo - 16.0), (0, 0, 1), 3, 12, through=["Stage_PushLug_X_R"], into="IPD_CarriagePlate", sink=10.0)
    F.screw("Scr_StageLug_Y_R", "carR", RP(c - 1.5, -21.0, zo - 16.0), (0, 0, 1), 3, 12, through=["Stage_PushLug_Y_R"], into="IPD_CarriagePlate", sink=10.0)
    # X: bracket on the outer frame, wall square to x at c+30..c+34, motor body outboard
    brx = fuse([box(c + 27.0, c + 50.0, -14.0, 28.0, zo - 6.0, zo), box(c + 30.0, c + 34.0, -8.0, 22.0, zo - 22.0, zo)]).cut(
        cyl((c + 29.0, 7.0, zc), (c + 35.0, 7.0, zc), 4.0)).cut(box(c + 34.0, c + 51.0, 7.0 - 10.5, 7.0 + 10.5, zo - 23.0, zo + 1.0))  # U round the motor body
    bry = fuse([box(c - 24.0, c + 2.4, -45.0, -33.0, zo - 6.0, zo), box(c - 15.0, c + 2.4, -45.0, -41.0, zo - 22.0, zo)]).cut(
        cyl((c - 1.5, -46.0, zc), (c - 1.5, -40.0, zc), 4.0))
    A.add("Stage_Bracket_X_R", R(brx), "carR", "alu_black", note="rev J (P3-TUB-3): carries the x actuator on the frame of the plate")
    A.add("Stage_Bracket_Y_R", R(bry), "carR", "alu_black", note="rev J (P3-TUB-3): carries the y actuator on the frame of the plate")
    for k, (px, py) in enumerate(((c + 46.0, -10.5), (c + 46.0, 24.0))):
        F.screw(f"Scr_StageBracket_X_{k + 1}_R", "carR", RP(px, py, zo - 6.0), (0, 0, 1), 3, 12, through=["Stage_Bracket_X_R"], into="IPD_CarriagePlate")
    for k, (px, py) in enumerate(((c - 21.0, -37.0), (c - 12.0, -37.0))):
        F.screw(f"Scr_StageBracket_Y_{k + 1}_R", "carR", RP(px, py, zo - 6.0), (0, 0, 1), 3, 12, through=["Stage_Bracket_Y_R"], into="IPD_CarriagePlate")
    A.asm = "Fine_Stage_R"
    mx = fuse([box(c + 34.0, c + 66.0, 7.0 - 10.15, 7.0 + 10.15, zc - 10.15, zc + 10.15), cyl((c + 34.0, 7.0, zc), (c + 12.3, 7.0, zc), 3.0)])
    my = fuse([box(c - 1.5 - 10.15, c - 1.5 + 10.15, -77.0, -45.0, zc - 10.15, zc + 10.15), cyl((c - 1.5, -45.0, zc), (c - 1.5, -27.7, zc), 3.0)])
    for nm, sh, br in (("X", mx, "Stage_Bracket_X_R"), ("Y", my, "Stage_Bracket_Y_R")):
        A.add(f"Stage_Actuator_{nm}_R", R(sh), "carR", "steel", "bought", mass_g=60.0, std=mstd,
              note=f"rev J (P3-TUB-3): {nm} axis of the right-channel fine stage; 1.25 um per full step, 0.0049 um per 1/256 microstep; the blades preload the platform onto its tip")
        A.joint("screwed", f"Stage_Actuator_{nm}_R", br, "two M2 screws in the motor flange (not drawn)", gap=0.05)
        A.joint("seated", f"Stage_Actuator_{nm}_R", f"Stage_PushLug_{nm}_R", "ball tip on the hardened lug, preloaded by the flexure blades", gap=0.35)
    for nm, sh, br in (("X", box(c + 34.0, c + 40.0, 22.0, 28.0, zo - 16.0, zo - 6.0), "Stage_Bracket_X_R"),
                       ("Y", box(c + 2.4, c + 8.4, -44.0, -35.0, zo - 16.0, zo - 6.0), "Stage_Bracket_Y_R")):
        A.add(f"Stage_HomeSensor_{nm}_R", R(sh), "carR", "abs", "bought", mass_g=3.0, std=sstd,
              note="rev J (P3-TUB-3): home / reference of the stage axis")
        A.joint("bonded", f"Stage_HomeSensor_{nm}_R", br, "screwed with one M2 (not drawn)", gap=0.1)
