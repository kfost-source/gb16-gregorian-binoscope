"""
gb16_mountcad.py -- the alt-azimuth mount: raked twin-arm fork, azimuth bearing, motorised lifting pier, three-leg base.

Floor frame (mm): Z up, floor at Z = 0.  The altitude axis is the X axis through (0, 0, H); the instrument looks
toward -Y and the observer stands on the +Y side.  The pier axis is at y = -RAKE.
Groups: 'az' turns with the fork about the pier axis; 'base' stands on the floor.

What is real here and what is an envelope:
  real       fork arms (cored castings), bearing caps, cross-beam (hollow section with end plates), both azimuth
             housings, pier flange, hub with three tongues, legs (hollow, with bosses), every screw and dowel,
             the altitude bearings (6012-2RS) and the azimuth bearing (crossed-roller ring 115 x 240 x 28)
  envelope   altitude and azimuth drive units, clutches, lifting column, casters, levelling feet, handset:
             bought or still to be designed inside; they are in the model with their outside shape, their
             fixing screws and a specification, and are marked 'bought'
"""
import math

from gb16_lib import (V, box, cyl, tube, cone, torus, prism_xy, prism_xz, prism_yz, rect, lathe, frame, place, fuse, compound,
                      rot_z, rot_x, shift, mirror_x, COPPER)
from gb16_drives import alt_drive_fork_side, az_drive, alt_stops, AZ_TONGUE
import gb16_controls as CTL
import gb16_harness as HAR

RAKE, DROP, XT, HEAD_R, BEAM_W, FOOT_RISE, LEG_R = 330.0, 560.0, 60.0, 95.0, 216.0, 30.0, 950.0
Z_COL1 = 560.0
LEG_ANGLES = (-90.0, 30.0, 150.0)

# D-028 (Stage 4 mass reduction, dvp/stage4/mass): lightening of the mount parts.  Rev J values in the comments.
ARM_SKIN, ARM_WALL = 6.0, 8.0          # P4-MASS-3a: cored fork-arm casting skins / edge walls (rev J 8.0 / 10.0)
ARM_FOOT_CORE = True                   # P4-MASS-3b: core the arm foot round bosses at the 6 screws and 2 dowels (rev J solid)
BEAM_T = 6.0                           # P4-MASS-2: cross-beam wall (rev J 8.0)
HUB_CORE = True                        # P4-MASS-1: cored hub casting (tongues and ring pocket) (rev J solid)
AZH_POCKET = True                      # P4-MASS-4: pocket in the top of the azimuth rotating housing under the beam (rev J solid)


def d028_arm_foot_core(XI, XO, y0, z_xb0, P1, P2, zb, zt, aw, env=None):
    """P4-MASS-3b: casting core in the arm foot (12 mm faces, aw bottom/edge walls), joined to the arm core above; solid bosses
    r 13 round the six M10 arm-to-beam screws and r 10 round the two 10 mm dowels.  env: the arm outline prism; the core is
    kept aw inside it (the 90 mm corner rounds of the foot)."""
    cav = box(XI + 12.0, XO - 12.0, P1[0] + aw, P2[0] - aw, zb + aw, zt + 1.0)
    if env is not None:
        cav = cav.common(env.makeOffsetShape(-aw, 0.01, join=2))
    for yy in (-70.0, 0.0, 70.0):
        for zz in (22.0, 68.0):
            cav = cav.cut(cyl((XI - 1, y0 + yy, z_xb0 + zz), (XO + 1, y0 + yy, z_xb0 + zz), 13.0))
    for yy in (-35.0, 35.0):
        cav = cav.cut(cyl((XI - 1, y0 + yy, z_xb0 + 45.0), (XO + 1, y0 + yy, z_xb0 + 45.0), 10.0))
    return cav


def d028_hub_core(PZ):
    """P4-MASS-1: cored hub casting.  (a) each tongue cored from its outer end: 28 mm wide (26 mm side walls take the M8 leg
    screws), 12 mm top and bottom; (b) annular pocket from below, r 108-128, 60 mm deep, six 12 mm ribs (at and between the
    tongues).  The column shelf (r 96-104.2 at z 170) and the socket wall (z 170-230) stay solid."""
    tools = []
    for a in LEG_ANGLES:
        tools.append(place(box(145.0, 233.0, -14.0, 14.0, 133.0, 189.0), PZ.multiply(rot_z(a))))
    ring = tube((0, 0, 99.0), (0, 0, 160.0), 128.0, 108.0)
    for k in range(6):
        ring = ring.cut(place(box(100.0, 140.0, -6.0, 6.0, 90.0, 170.0), rot_z(LEG_ANGLES[0] + 60.0 * k)))
    tools.append(place(ring, PZ))
    return fuse(tools)


def d028_azh_pocket(PZ, z_az1):
    """P4-MASS-4: pocket 40 mm deep in the top of the azimuth rotating housing, r 112-136, only where the cross-beam covers it
    (|y| <= 100 from the pier axis), with solid bosses |x| <= 22 round the two clutch-shoe bores and 10 mm ribs at +/-45 deg."""
    ring = tube((0, 0, z_az1 - 40.0), (0, 0, z_az1 + 1.0), 136.0, 112.0).common(box(-200, 200, -100.0, 100.0, z_az1 - 41.0, z_az1 + 2.0))
    ring = ring.cut(box(-22.0, 22.0, -200, 200, z_az1 - 41.0, z_az1 + 2.0))
    for a in (45.0, 135.0, 225.0, 315.0):
        ring = ring.cut(place(box(100.0, 140.0, -5.0, 5.0, z_az1 - 41.0, z_az1 + 2.0), rot_z(a)))
    return place(ring, PZ)


def knob(r, h, flutes, depth, stem_r=0.0, stem_h=0.0):
    """Fluted knob about the local z axis: body from 0 to h, stem below it."""
    s = cyl((0, 0, 0), (0, 0, h), r)
    if flutes and depth > 0.5:
        rs = max(2.0, 2.2 * depth + 0.9)
        for k in range(flutes):
            a = 2 * math.pi * k / flutes
            s = s.cut(cyl(((r + rs - depth) * math.cos(a), (r + rs - depth) * math.sin(a), -1), ((r + rs - depth) * math.cos(a), (r + rs - depth) * math.sin(a), h + 1), rs))
    if stem_h > 0:
        s = s.fuse(cyl((0, 0, -stem_h), (0, 0, 0), stem_r))
    return s


def build_mount(A, F, G, H=1500.0, xa=235.0, rh=240.0):
    XI = xa + rh + 32.0                  # inner face of the fork arms
    XO = XI + XT
    y0 = -RAKE
    z_xb1 = H - DROP
    z_xb0 = z_xb1 - 90.0
    z_az1 = z_xb0
    z_azm = z_az1 - 60.0
    z_az0 = z_azm - 86.0                 # the fixed base is a bell: the gear cavity below the azimuth bearing is 54 mm high
    z_top0 = z_az0 - 20.0
    G.mount = dict(H=H, XI=XI, RAKE=RAKE, LEG_R=LEG_R, z_azm=z_azm, z_top0=z_top0, Z_COL1=Z_COL1)

    # ------------------------------------------------------------------------------------------------ fork
    A.asm = "Fork"
    r = HEAD_R
    zb, zt, hw = -(DROP + 90.0), -(DROP - FOOT_RISE), BEAM_W / 2
    P1, P2, P2a, P1a = (-RAKE - hw, zb), (-RAKE + hw, zb), (-RAKE + hw, zt), (-RAKE - hw, zt)
    d = math.hypot(*P2a)
    a_t = math.atan2(P2a[1], P2a[0]) + math.acos(r / d)
    T = (r * math.cos(a_t), r * math.sin(a_t))
    W = lambda poly: [(y, z + H) for (y, z) in poly]
    outline = [P1, P2, P2a, T, (-r, 0.0), P1a]
    arm = prism_yz(W(outline), XI, XO, r=[6.0, 6.0, 90.0, 0, 0, 90.0]).fuse(cyl((XI, 0, H), (XO, 0, H), r)).cut(box(XI - 1, XO + 1, -200, 200, H, H + 200))
    try:
        arm = arm.removeSplitter()
    except Exception:
        pass
    # cored casting: ARM_SKIN skins and ARM_WALL walls (D-028: 6 / 8 mm; rev J 8 / 10); solid at the bearing head; foot cored round bosses (D-028)
    fw = ARM_WALL / 10.0                 # D-028: the rev J offsets were drawn for 10 mm walls
    inner = prism_yz(W([(P1[0] + ARM_WALL, zt - 2), (P2[0] - ARM_WALL, zt - 2), (T[0] - 12 * fw, T[1] - 4 * fw), (-r + 12, -8.0)]),
                     XI + ARM_SKIN, XO - ARM_SKIN, r=[20.0, 20.0, 30.0, 30.0])
    inner = inner.cut(cyl((XI, 0, H), (XO, 0, H), r + 18.0))
    c0, c1 = V(0, 0, 0), V(0, -RAKE, -(DROP - FOOT_RISE))
    ax = (c1 - c0)
    L0 = ax.Length
    ax = ax * (1.0 / L0)
    pn = V(0, -ax.z, ax.y)
    # solid bosses in the casting for the four screws of the altitude drive plate (positions in the plate: along the arm, across it)
    G.alt_drive_bosses = ((150.0, -60.0), (150.0, 60.0), (205.0, -60.0), (205.0, 60.0))
    for (u, v) in G.alt_drive_bosses:
        p = V(0, ax.y * u + ax.z * v, H + ax.z * u - ax.y * v)
        inner = inner.cut(cyl((XI, p.y, p.z), (XO, p.y, p.z), 10.0))
    arm = arm.cut(inner)
    if ARM_FOOT_CORE:                    # D-028 P4-MASS-3b
        env = prism_yz(W(outline), XI, XO, r=[6.0, 6.0, 90.0, 0, 0, 90.0])
        arm = arm.cut(d028_arm_foot_core(XI, XO, -RAKE, H - DROP - 90.0, P1, P2, zb + H, zt + H - 2.0, ARM_WALL, env))
    # bearing seat (95 mm, 18 deep plus 2 for the cover spigot) from the outside, shaft clearance right through
    arm = arm.cut(cyl((XO - 20.0, 0, H), (XO + 1, 0, H), 47.5)).cut(cyl((XI - 1, 0, H), (XO, 0, H), 35.0))
    cap = cyl((XI, 0, H), (XO, 0, H), r).cut(box(XI - 1, XO + 1, -200, 200, H - 200, H + 1.5))
    cap = cap.cut(cyl((XO - 20.0, 0, H), (XO + 1, 0, H), 47.5)).cut(cyl((XI - 1, 0, H), (XO, 0, H), 35.0))
    for sx, tg in ((1, "L"), (-1, "R")):
        mm = (lambda s: s) if sx > 0 else mirror_x
        A.add(f"Fork_Arm_{tg}", mm(arm), "az", "alu", look="paint_white",
              note=f"cored A356-T6 casting, {ARM_SKIN:g} mm skins, {ARM_WALL:g} mm walls, solid at the bearing head; foot cored round bosses at the six screws and two dowels "
                   "(D-028); bearing seat line-bored with the cap on")
        A.add(f"Fork_BearingCap_{tg}", mm(cap), "az", "alu", look="paint_white",
              note="upper half of the bearing head; " + ("1.5 mm pinch gap: it clamps the bearing, which locates the tube sideways" if sx > 0 else
                                                         "it stands on two 1.5 mm shims, so the bearing can slide in its seat under its preload spring"))
        A.add(f"Alt_Bearing_{tg}", mm(tube((XO - 20.0, 0, H), (XO - 2.0, 0, H), 47.5, 30.0)), "az", "steel", "bought",
              std="Deep groove ball bearing 6012-2RS, 60 x 95 x 18 mm", mass_g=385.0)
        if sx > 0:
            A.joint("pressed", f"Alt_Bearing_{tg}", f"Fork_Arm_{tg}", "95 mm seat, clamped by the cap: the located bearing")
            A.joint("clamped", f"Alt_Bearing_{tg}", f"Fork_BearingCap_{tg}", "", gap=0.02)
        else:
            # the right bearing floats: seat 3 mm deeper with a wave spring behind the outer ring, cap on shims
            for nm in ("Fork_Arm_R", "Fork_BearingCap_R"):
                A.cut(nm, cyl((-(XO - 19.0), 0, H), (-(XO - 23.0), 0, H), 47.5))
            A.joint("fitted", "Alt_Bearing_R", "Fork_Arm_R", "95 mm H7 seat, sliding fit: the floating bearing", gap=0.02)
            A.joint("fitted", "Alt_Bearing_R", "Fork_BearingCap_R", "", gap=0.02)
            A.add("Alt_PreloadSpring", tube((-(XO - 23.0), 0, H), (-(XO - 20.0), 0, H), 47.3, 41.5), "az", "steel", "bought",
                  std="Wave spring for a 95 mm bore, about 200 N at 3 mm working height", mass_g=14.0,
                  note="pushes the outer ring of the right bearing outward: both altitude bearings run without play; shown at its working height")
            A.joint("seated", "Alt_PreloadSpring", "Fork_Arm_R", "on the floor of the seat")
            A.joint("seated", "Alt_PreloadSpring", "Alt_Bearing_R", "against the outer ring")
        for i, yy in enumerate((-74.0, 74.0)):
            zz = math.sqrt(r * r - yy * yy)
            thr = [f"Fork_BearingCap_{tg}"]
            if sx < 0:
                sg = 1.0 if yy > 0 else -1.0
                A.add(f"Fork_CapShim_R{i + 1}", box(-XO, -XI, min(sg * 49.0, sg * 93.0), max(sg * 49.0, sg * 93.0), H, H + 1.5), "az", "stainless", look="steel",
                      note="1.5 mm shim under the right bearing cap")
                thr.append(f"Fork_CapShim_R{i + 1}")
            F.screw(f"Scr_BearingCap_{tg}{i + 1}", "az", (sx * (XI + XT / 2), yy, H + zz), (0, 0, -1), 10, 60, through=thr,
                    into=f"Fork_Arm_{tg}", sink=zz - 45.0, back=60.0, grade="8.8", gap=1.55,
                    note="closes the bearing head on the bearing: tightened until the 95 mm seat grips, the pinch gap stays open; rev M (P6-CX-2): "
                         "captive: DIN 6799 retaining ring under the head, shank relieved (ring: BOM line, 2 g each in the mass allowance)")
        seal = tube((0, 0, 0), (0, 0, 7.0), 42.5, 34.0)
        A.add(f"Alt_Seal_{tg}", place(seal, frame((sx * (XI - 7.0), 0, H), (sx, 0, 0), (0, 1, 0))), "az", "rubber", "bought",
              std="V-ring seal for a 68 mm shaft (V-70A), nitrile", mass_g=14.0,
              note="sits on the sleeve of the trunnion and comes out of the fork with it; its lip runs on the inner face of the bearing head")
        A.joint("seated", f"Alt_Seal_{tg}", f"Fork_Arm_{tg}", "lip on the inner face of the bearing head", gap=0.02)
        # carbon inlay on the outer face (shorter on the right arm, where the drive sits)
        s0 = 0.27 if sx > 0 else 0.60                 # left: below the tail of the encoder cup; right: below the drive
        a0, a1 = ax * (L0 * s0), ax * (L0 * 0.80)
        poly = [a0 + pn * 58.0, a1 + pn * 66.0, a1 - pn * 66.0, a0 - pn * 58.0]
        pan = prism_yz(W([(p.y, p.z) for p in poly]), XO, XO + 2.2, r=22.0)
        A.add(f"Fork_CarbonInlay_{tg}", mm(pan), "az", "cfrp", look="cf_gloss@inlay", std="Carbon fibre panel 2.2 mm, twill, clear coated")
        A.joint("bonded", f"Fork_CarbonInlay_{tg}", f"Fork_Arm_{tg}", "acrylic foam tape")
    # altitude drive on the right arm, encoder cover on the left arm (gb16_drives.py)
    alt_drive_fork_side(A, F, G, H, XO, ax)
    G.alt_stop_phi = alt_stops(A, F, H, XI, G=G)       # rev J (P3-FW-9): altitude hard stops at -5 / +95 degrees; rev L (D-029, P5-SAF-9)
    A.asm = "Fork"

    # cross-beam: hollow section 216 x 90 x BEAM_T (D-028: 6; rev J 8) with a 20 mm plate welded into each end
    zc = (z_xb0 + z_xb1) / 2
    hb = BEAM_W / 2
    xb = prism_yz(rect(y0 - hb, z_xb0, y0 + hb, z_xb1), -XI, XI, r=10.0).cut(prism_yz(rect(y0 - hb + BEAM_T, z_xb0 + BEAM_T, y0 + hb - BEAM_T, z_xb1 - BEAM_T), -XI + 20, XI - 20, r=3.0))   # D-028 P4-MASS-2
    BEAM_BOLTS = [(95.0 * math.cos(math.radians(22.5 + 45 * k)), 95.0 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    for (bxx, byy) in BEAM_BOLTS:
        xb = xb.cut(cyl((bxx, y0 + byy, z_xb1 - 9), (bxx, y0 + byy, z_xb1 + 1), 11.0))       # access holes in the top wall
    xb = xb.cut(cyl((0, y0, z_xb0 - 1), (0, y0, z_xb0 + 9), 30.0))                             # 60 mm bore: the standpipe comes up here, the encoder seat centres in it
    A.add("Fork_CrossBeam", xb, "az", "alu", look="paint_white",
          note=f"6061-T6 rectangular hollow section 216 x 90 x {BEAM_T:g} mm, 1014 mm long, with a 20 mm plate welded into each end; ends machined square; "
               "108 mm hatch in the top over the azimuth axis, cable port in the floor over the controller box, cable passages through both end plates")
    for sx, tg in ((1, "L"), (-1, "R")):
        k = 0
        for yy in (-70.0, 0.0, 70.0):
            for zz in (22.0, 68.0):
                k += 1
                F.screw(f"Scr_ArmToBeam_{tg}{k}", "az", (sx * XO, y0 + yy, z_xb0 + zz), (-sx, 0, 0), 10, 80, through=[f"Fork_Arm_{tg}"], into="Fork_CrossBeam",
                        washer="ISO 7089", grade="8.8")
        for i, yy in enumerate((-35.0, 35.0)):
            F.dowel(f"Dowel_ArmToBeam_{tg}{i + 1}", "az", (sx * (XI - 16.0), y0 + yy, z_xb0 + 45.0), (sx * (XI + 24.0), y0 + yy, z_xb0 + 45.0), 10,
                    press=["Fork_CrossBeam"], slide=[f"Fork_Arm_{tg}"], note="sets the two bearing heads on one axis")
    # rev M (P6-DEC-3): wired hand controller (pendant) in the cradle on the observer side of the cross-beam (rev L: wireless)
    yc = y0 + hb
    cr = box(-37, 37, 0, 8, -48, 12).fuse(box(-37, 37, 0, 30, -49, -43))
    A.add("Fork_HandsetCradle", place(cr, shift((-300.0, yc, zc))), "az", "alu", look="alu_black", note="machined cradle; the handset is held by a magnet")
    for i, xx in enumerate((-22.0, 22.0)):
        F.screw(f"Scr_HandsetCradle_{i + 1}", "az", (-300.0 + xx, yc + 8.0, zc - 30.0), (0, -1, 0), 4, 16, std="ISO 7380-1", through=["Fork_HandsetCradle"],
                into="Fork_CrossBeam", blind=False)
    Mh = shift((-300.0, yc + 17.0, zc + 21.8)).multiply(rot_x(8.0))          # stands on the shelf and leans back against the plate
    A.add("Fork_Handset", place(prism_xz(rect(-31, -64, 31, 64), -10, 10, r=5.0), Mh), "az", "abs", "bought", look="rubber", unit="Handset", mass_g=250.0,
          std="Industrial WIRED hand controller (pendant) 62 x 20 x 128 mm with display and seven keys (envelope), no radio and no battery, 2.5 m "
              "coiled lead to the handset port (connector per elec README, dvp/stage6/revM/elec/README.md) [HUMAN part, H-P6-2]; red display, all "
              "indicator LEDs red (>= 620 nm) and dimmable, or none (rev K, P4-INT-60) [HUMAN]",
          note="rev M (P6-DEC-3, D-033): wired pendant 0.25 kg [EST] (rev L wireless 0.22 kg); its 2.5 m lead (0.12 kg [EST]) is not drawn: mass in the allowance")
    A.joint("seated", "Fork_Handset", "Fork_HandsetCradle", "rests in the cradle, held by a magnet", gap=3.0)
    A.add("Fork_Handset_Screen", place(box(-22, 22, 10.0, 10.8, 23, 49), Mh), "az", "glass", "bought", look="led_red", unit="Handset", mass_g=0.0,
          std="Display of the handset: red OLED or red filter, brightness floor < 0.1 cd/m2 (dark adaptation, R6.6) [HUMAN]",
          note="rev K (Stage 4 P4-INT-60): red (rev J drawn green)")
    A.joint("bought", "Fork_Handset_Screen", "Fork_Handset", "")
    keys = [cyl((bx_, 10.0, bz_), (bx_, 12.0, bz_), 6.5) for (bx_, bz_) in ((0, 4), (0, -28), (-16, -12), (16, -12))] + \
           [cyl((bx_, 10.0, -48), (bx_, 11.6, -48), 4.5) for bx_ in (-16, 0, 16)]
    A.add("Fork_Handset_Keys", place(compound(keys), Mh), "az", "abs", "bought", look="copper_anod", color=COPPER, unit="Handset", mass_g=0.0)
    A.joint("bought", "Fork_Handset_Keys", "Fork_Handset", "")

    # ------------------------------------------------------------------------------------------------ azimuth
    A.asm = "Azimuth"
    PZ = shift((0, y0, 0))
    up = lathe([(58.5, z_azm + 13.0), (88.0, z_azm + 13.0), (88.0, z_azm + 14.5), (121.5, z_azm + 14.5), (121.5, z_azm + 1.0), (142, z_azm + 1.0),
                (142, z_az1), (63.5, z_az1), (63.5, z_az1 - 6.0), (58.5, z_az1 - 6.0)], r=[0, 0, 0, 0, 0, 6.0, 6.0, 0, 0, 0], M=PZ)
    if AZH_POCKET:                       # D-028 P4-MASS-4
        up = up.cut(d028_azh_pocket(PZ, z_az1))
    A.add("Az_RotatingHousing", up, "az", "alu", look="paint_white",
          note="6061-T6; sits on the inner ring of the azimuth bearing; the cross-beam bolts to its top; 117 mm bore for the bushes of the drive tube; "
               "pocket 40 mm deep r 112-136 under the cross-beam (D-028)")
    z_cav = z_azm - 32.0                 # ceiling of the gear cavity: the worm wheel turns below the bearing
    lo = lathe([(131.5, z_az0), (150, z_az0), (150, z_azm - 1.0), (120.0, z_azm - 1.0), (120.0, z_azm - 15.0), (88.5, z_azm - 15.0),
                (88.5, z_azm - 16.5), (80.0, z_azm - 16.5), (80.0, z_cav), (131.5, z_cav)], r=[0, 6.0, 6.0, 0, 0, 0, 0, 0, 0, 0], M=PZ)
    lo = lo.cut(box(-76, 76, y0 - 160, y0 - 100, z_az0 - 1, z_cav))                                          # window for the worm, 152 mm wide
    A.add("Az_FixedBase", lo, "base", "alu", look="paint_graphite",
          note="6061-T6; the outer ring of the azimuth bearing sits in its pocket; open below, where the pier flange closes the gear cavity; "
               "window at the front for the worm")
    zb0, zb1 = z_azm - 15.0, z_azm + 13.0
    A.add("Az_Bearing_Outer", lathe([(89.0, zb0), (120.0, zb0), (120.0, zb1), (89.0, zb1)], M=PZ), "base", "steel", "bought", unit="Azimuth bearing",
          std="Crossed-roller ring 115 x 240 x 28 mm with mounting holes in both rings (THK RU178 or equal)", mass_g=4100.0)
    A.add("Az_Bearing_Inner", lathe([(57.5, zb0), (87.5, zb0), (87.5, zb1), (57.5, zb1)], M=PZ), "az", "steel", "bought", unit="Azimuth bearing", mass_g=2700.0)
    A.joint("pressed", "Az_Bearing_Outer", "Az_FixedBase", "240 mm H7 pocket")
    A.joint("seated", "Az_Bearing_Inner", "Az_RotatingHousing", "")
    A.joint("bearing", "Az_Bearing_Inner", "Az_Bearing_Outer", "crossed rollers", gap=1.6)
    for k in range(12):
        a = math.radians(15 + 30 * k)
        F.screw(f"Scr_AzOuter_{k + 1:02d}", "base", (108.5 * math.cos(a), y0 + 108.5 * math.sin(a), zb1), (0, 0, -1), 8, 35, through=["Az_Bearing_Outer"],
                into="Az_FixedBase", sink=8.5, grade="8.8", blind=False)
        F.screw(f"Scr_AzInner_{k + 1:02d}", "az", (69.5 * math.cos(a), y0 + 69.5 * math.sin(a), zb0), (0, 0, 1), 8, 45, through=["Az_Bearing_Inner"],
                into="Az_RotatingHousing", grade="8.8")
    for i, (bxx, byy) in enumerate(BEAM_BOLTS):
        F.screw(f"Scr_BeamToAzimuth_{i + 1}", "az", (bxx, y0 + byy, z_xb0 + BEAM_T), (0, 0, -1), 10, 25, through=["Fork_CrossBeam"], into="Az_RotatingHousing",
                washer="ISO 7089", grade="8.8")
        A.add(f"Fork_BeamPlug_{i + 1}", cyl((bxx, y0 + byy, z_xb1 - 6.0), (bxx, y0 + byy, z_xb1 + 1.5), 11.0).fuse(cyl((bxx, y0 + byy, z_xb1), (bxx, y0 + byy, z_xb1 + 1.5), 13.0)),
              "az", "abs", "bought", look="delrin_white", std="Snap-in hole plug for a 22 mm hole, white", mass_g=2.0)
        A.joint("fitted", f"Fork_BeamPlug_{i + 1}", "Fork_CrossBeam", "snapped into the access hole", gap=0.05)
    A.add("Az_ScaleRing", lathe([(142.0, z_azm + 11.0), (143.5, z_azm + 11.0), (143.5, z_azm + 21.0), (142.0, z_azm + 21.0)], M=PZ), "az", "alu", look="alu_natural",
          std="Anodised scale band 10 x 1.5 mm, engraved every 10 degrees")
    A.joint("bonded", "Az_ScaleRing", "Az_RotatingHousing", "")

    # ------------------------------------------------------------------------------------------------ pier
    A.asm = "Pier"
    fl = lathe([(80.0, z_top0), (150, z_top0), (150, z_az0), (80.0, z_az0)], M=PZ).fuse(prism_xy(rect(-98, y0 - AZ_TONGUE, 98, y0 - 100), z_top0, z_az0, r=10.0))
    try:
        fl = fl.removeSplitter()
    except Exception:
        pass
    A.add("Pier_TopFlange", fl, "base", "alu", look="alu_black",
          note="20 mm plate welded to the top of the inner column; its tongue at the front carries the azimuth drive")
    for k, ang in enumerate((0, 45, 90, 135, 180, 225, 315)):                 # none at the front, where the worm window is
        a = math.radians(ang)
        F.screw(f"Scr_PierFlange_{k + 1}", "base", (140.75 * math.cos(a), y0 + 140.75 * math.sin(a), z_top0), (0, 0, 1), 8, 35, through=["Pier_TopFlange"],
                into="Az_FixedBase", washer="ISO 7089", grade="8.8")
    for i, ang in enumerate((22.5, 202.5)):
        a = math.radians(ang)
        F.dowel(f"Dowel_AzBase_{i + 1}", "base", (140.75 * math.cos(a), y0 + 140.75 * math.sin(a), z_az0 - 10.0), (140.75 * math.cos(a), y0 + 140.75 * math.sin(a), z_az0 + 8.0), 8,
                press=["Pier_TopFlange"], slide=["Az_FixedBase"], note="keeps worm and wheel in mesh when the base is taken off and put back")
    # azimuth drive, clutch and encoder (gb16_drives.py)
    az_drive(A, F, G, y0, z_azm, z_az0, z_az1)
    # control system: encoder and slip ring on the azimuth axis, controller box, cable passages and runs (gb16_controls.py)
    CTL.az_axis(A, F, G, y0, z_az0, z_xb0, z_xb1)
    CTL.enclosure(A, F, G, y0, z_xb0)
    CTL.cables(A, F, G, H, y0, z_az0, z_xb0, z_xb1, XI, XO)
    A.asm = "Pier"
    A.add("Pier_LiftColumn_Inner", lathe([(80, Z_COL1 - 40), (88, Z_COL1 - 40), (88, z_top0), (80, z_top0)], M=PZ), "base", "alu", "bought", look="alu_natural",
          unit="Lifting column", mass_g=7000.0,
          std="Electric lifting column, round, 176 / 208 mm, 400 mm stroke (altitude axis 1384-1784 mm, rev L P5-SAF-10c: the flange lands on the collar "
              "at 1384; rev K text 1376), 24 V, thrust 3000 N or more, bending moment 1000 N.m or more, hold-to-run and soft stop (P5-SAF-10b) "
              "(envelope: spindle and motor inside are part of the bought unit)")
    A.joint("welded", "Pier_TopFlange", "Pier_LiftColumn_Inner", "fillet weld all round")
    A.add("Pier_LiftColumn_Outer", lathe([(92, 170), (104, 170), (104, Z_COL1), (92, Z_COL1)], M=PZ), "base", "alu", "bought", look="paint_graphite",
          unit="Lifting column", mass_g=14500.0)
    A.joint("slide", "Pier_LiftColumn_Inner", "Pier_LiftColumn_Outer", "on glide pads", gap=4.1)
    col = lathe([(104.0, Z_COL1 - 14), (109, Z_COL1 - 14), (109, Z_COL1 + 8), (88.6, Z_COL1 + 8), (88.6, Z_COL1), (104.0, Z_COL1)], r=[0, 2.0, 2.0, 0, 0, 0], M=PZ)
    A.add("Pier_ColumnCollar", col, "base", "alu", look="alu_black", note="wiper collar on top of the outer column")
    for k in range(3):
        a = math.radians(60 + 120 * k)
        F.setscrew(f"Scr_ColumnCollar_{k + 1}", "base", (104.0 * math.cos(a), y0 + 104.0 * math.sin(a), Z_COL1 - 7.0), (-math.cos(a), -math.sin(a), 0), 4, 5,
                   into="Pier_ColumnCollar", std="ISO 4027", bears_on="Pier_LiftColumn_Outer")
    zt0 = Z_COL1 - 44.0
    tray = lathe([(109.5, zt0), (212.0, zt0), (212.0, zt0 + 14.0), (208.0, zt0 + 14.0), (208.0, zt0 + 5.0), (109.5, zt0 + 5.0)], r=[0, 1.2, 1.2, 0, 1.2, 0], M=PZ)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        tray = tray.cut(cyl((165.0 * math.cos(a), y0 + 165.0 * math.sin(a), zt0 - 5), (165.0 * math.cos(a), y0 + 165.0 * math.sin(a), zt0 + 20), 16.3 if k % 2 else 25.6))
    A.add("Pier_AccessoryTray", tray, "base", "alu", look="alu_black", note="eyepiece tray: four 1.25 inch and four 2 inch holes")
    # rev M (P6-CX-3): 40 mm bubble level on the tray floor, between two eyepiece holes (at +x, r 165)
    A.add("Pier_TrayLevel", cyl((165.0, y0, zt0 + 5.0), (165.0, y0, zt0 + 15.0), 20.0), "base", "alu", "bought", look="alu_black", mass_g=20.0,
          std="Circular bubble level 40 x 10 mm, 30 arcmin vial, aluminium body, self-adhesive base [HUMAN part]",
          note="rev M (P6-CX-3): reads level only if the tray clamp is square to the column (first-article inspection item) [EST mass]")
    A.joint("bonded", "Pier_TrayLevel", "Pier_AccessoryTray", "its own adhesive base", gap=0.05)
    cl = tube((0, y0, zt0 - 14.0), (0, y0, zt0), 122.0, 104.0).cut(box(-0.75, 0.75, y0 - 125, y0 - 100, zt0 - 15, zt0 + 1))
    cl = cl.cut(cyl((-60.0, y0 - 113.0, zt0 - 7.0), (-9.0, y0 - 113.0, zt0 - 7.0), 5.5)).cut(cyl((-9.5, y0 - 113.0, zt0 - 7.0), (0.9, y0 - 113.0, zt0 - 7.0), 3.3))
    A.add("Pier_TrayClamp", cl, "base", "alu", look="alu_black", note="split clamp ring on the outer column; the tray is screwed to it")
    A.joint("clamped", "Pier_TrayClamp", "Pier_LiftColumn_Outer", "split ring closed by one M6 screw")
    F.screw("Scr_TrayClamp", "base", (-9.0, y0 - 113.0, zt0 - 7.0), (1, 0, 0), 6, 20, into="Pier_TrayClamp")
    for k in range(3):
        a = math.radians(90 + 120 * k)
        F.screw(f"Scr_Tray_{k + 1}", "base", (115.5 * math.cos(a), y0 + 115.5 * math.sin(a), zt0 + 5.0), (0, 0, -1), 4, 12, std="ISO 10642", through=["Pier_AccessoryTray"],
                into="Pier_TrayClamp")
    bxp = prism_xz(rect(-31, 378, 31, 482), y0 + 102.0, y0 + 132.0, r=8.0).cut(cyl((0, y0, 300), (0, y0, 560), 104.0))
    A.add("Pier_LiftControl", bxp, "base", "abs", "bought", look="alu_black", unit="Lift control", mass_g=350.0,
          std="Two-key control box for the lifting column, 62 x 30 x 104 mm (part of the bought column set); status LED red (>= 620 nm), <= 0.1 cd/m2, "
              "or none: to be specified to the column maker [HUMAN] (rev K, Stage 4 P4-INT-60); rev L (P5-SAF-10b): hold-to-run keys (motion only "
              "while a key is held) and a soft stop (speed ramped down over the last 20 mm at both ends), specified to the column maker [HUMAN]")
    for i, zz in enumerate((386.0, 472.0)):
        F.screw(f"Scr_LiftControl_{i + 1}", "base", (-18.0 if i else 0.0, y0 + 132.0, zz), (0, -1, 0), 4, 35, through=["Pier_LiftControl"], into="Pier_LiftColumn_Outer",
                sink=4.5, blind=False)
    for i, zz in enumerate((455.0, 415.0)):                 # rev J (P3-MNT-8): 22 mm keys at 40 mm pitch (were 18 mm at 34 mm)
        A.add(f"Pier_LiftButton_{'Up' if i == 0 else 'Down'}", cyl((0, y0 + 132.0, zz), (0, y0 + 137.0, zz), 11.0), "base", "abs", "bought", look="copper_anod", color=COPPER,
              unit="Lift control", mass_g=0.0, note="rev J (P3-MNT-8): 22 mm key, 40 mm pitch; to be specified to the column maker [HUMAN]")
        A.joint("bought", f"Pier_LiftButton_{'Up' if i == 0 else 'Down'}", "Pier_LiftControl", "")
    A.add("Pier_LiftLED", cyl((18.0, y0 + 132.0, 474.0), (18.0, y0 + 133.6, 474.0), 2.5), "base", "abs", "bought", look="led_red", unit="Lift control", mass_g=0.0,
          note="rev K (Stage 4 P4-INT-60): red status LED (rev J green), or none")
    A.joint("bought", "Pier_LiftLED", "Pier_LiftControl", "")
    HAR.supply(A, F, G, y0, z_top0)                         # the mains adaptor on the outer column, and its 24 V lead to the inlet
    HAR.column_control(A, F, G, y0, z_top0)                 # rev K (P4-INT-48): control box of the lifting column and its leads

    # ------------------------------------------------------------------------------------------------ base
    A.asm = "Base"
    hub = lathe([(96.0, 100), (132, 100), (138, 112), (138, 216), (126, 230), (104.2, 230), (104.2, 170), (96.0, 170)], r=[0, 3.0, 3.0, 3.0, 3.0, 0, 0, 0], M=PZ)
    legs = []
    for i, a in enumerate(LEG_ANGLES):
        Ma = PZ.multiply(rot_z(a))
        hub = hub.fuse(place(box(130.0, 232.0, -40.0, 40.0, 121.0, 201.0), Ma))                # tongue for the leg
    try:
        hub = hub.removeSplitter()
    except Exception:
        pass
    if HUB_CORE:                         # D-028 P4-MASS-1
        hub = hub.cut(d028_hub_core(PZ))
    A.add("Base_Hub", hub, "base", "alu", look="paint_graphite", note="A356-T6 casting: socket for the lifting column and three tongues for the legs; cored (D-028): tongue cores 28 x 56 mm, ring pocket from below r 108-128 x 60 mm with six ribs")
    A.joint("fitted", "Pier_LiftColumn_Outer", "Base_Hub", "column stands 60 mm deep in the socket", gap=0.25)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        F.setscrew(f"Scr_ColumnLock_{k + 1}", "base", (104.0 * math.cos(a), y0 + 104.0 * math.sin(a), 200.0), (-math.cos(a), -math.sin(a), 0), 8, 30,
                   into="Base_Hub", std="ISO 4027", bears_on="Pier_LiftColumn_Outer", grade="45H", note="locks the column in the socket")
    cc = tube((0, y0, 230.0), (0, y0, 238.0), 122.0, 104.5)
    A.add("Base_HubCollar", cc, "base", "alu", look="alu_black", note="trim collar round the column")
    for k in range(6):
        a = math.radians(60 * k)
        F.screw(f"Scr_HubCollar_{k + 1}", "base", (113.0 * math.cos(a), y0 + 113.0 * math.sin(a), 238.0), (0, 0, -1), 6, 20, through=["Base_HubCollar"], into="Base_Hub")
    A.add("Base_BubbleLevel", cyl((0, y0 + 113.0, 238.0), (0, y0 + 113.0, 246.0), 7.5), "base", "alu", "bought", look="alu_natural",
          std="Circular bubble level 15 mm x 8 mm", mass_g=8.0)
    A.joint("bonded", "Base_BubbleLevel", "Base_HubCollar", "epoxy")
    sF, sC, yC = LEG_R - 30.0, 835.0, 210.0              # rev J (P3-MNT-7): swivel axes at r 861 mm (was 740), beside the leg
    X_R0, X_R1, Z_LO, Z_HI = 300.0, 560.0, 113.65, 163.0      # the underside of the leg rises between these, to make room for the 140 mm casters
    ZP = Z_HI - 20.0                                          # mounting face of the caster: 143 mm, so its wheel is 3 mm clear of the floor with the feet down
    zt_ = lambda x: 212.8 + 8.2 * (x - 139.0) / 829.0
    CASTER_STD = ("Swivel caster with total lock (wheel and swivel), wheel 200 x 50 mm with polyurethane tread on an aluminium centre, "
                  "ball bearings, steel fork, top plate 140 x 110 mm with holes on 105 x 75 to 80 mm, total height about 235 mm, 350 kg or more "
                  "(rev J, P3-MNT-7: was 100 mm wheel, 140 mm high; part choice and its height [HUMAN])")
    ZPc = 3.0 + 235.0                                         # mounting face of the 200 mm caster: wheel 3 mm clear of the floor with the feet down
    for i, a in enumerate(LEG_ANGLES):
        n = i + 1
        Ma = PZ.multiply(rot_z(a))
        x0 = 139.0
        leg = prism_xz([(x0, Z_LO), (X_R0, Z_LO), (X_R1, Z_HI), (968, Z_HI), (968, zt_(968)), (x0, zt_(x0))], -46, 46)
        cav = prism_xz([(x0 - 1, Z_LO + 6), (X_R0 + 1.0, Z_LO + 6), (X_R1 + 1.0, Z_HI + 6), (969, Z_HI + 6), (969, zt_(968) - 6), (x0 - 1, zt_(x0) - 6)], -40, 40)
        cav = cav.cut(box(sF - 20, sF + 20, -41, 41, 90, 240))                                  # solid boss for the levelling foot
        leg = leg.cut(cav)
        z_spot = round(zt_(sF) - 1.0, 2)
        leg = leg.cut(cyl((sF, 0, z_spot), (sF, 0, 260), 31.0))                                 # spot face for the lock-wheel: rev M (P6-CX-3) 62 mm for the 60 mm hand lock-wheel (rev J-L: 44 mm, Tr24 nut)
        A.add(f"Base_Leg_{n}", place(leg, Ma), "base", "alu", look="paint_graphite",
              note="welded 6061 box, 6 mm walls, 92 mm wide; its underside rises from the hub to the outer half, where the caster sits under a welded pad; "
                   "solid boss for the levelling foot")
        k = 0
        for sy in (1, -1):
            for dx, dz in ((0, -12), (0, 28), (60, -14), (60, 22)):
                k += 1
                F.screw(f"Scr_Leg_{n}_{k}", "base", Ma.multVec(V(150.0 + dx, sy * 46.0, 150.0 + dz)), Ma.multVec(V(0, -sy, 0)) - Ma.multVec(V(0, 0, 0)), 8, 25,
                        through=[f"Base_Leg_{n}"], into="Base_Hub", washer="ISO 7089", grade="8.8")
        cap = prism_yz(rect(-48, Z_HI - 2, 48, zt_(968) + 2), 968, 974, r=3.0)
        A.add(f"Base_LegEndCap_{n}", place(cap, Ma), "base", "alu", look="alu_black")
        for j, (yy, zz) in enumerate(((-30, Z_HI + 3), (30, Z_HI + 3), (-30, zt_(968) - 3), (30, zt_(968) - 3))):
            F.screw(f"Scr_LegEndCap_{n}_{j + 1}", "base", Ma.multVec(V(974.0, yy, zz)), Ma.multVec(V(-1, 0, 0)) - Ma.multVec(V(0, 0, 0)), 4, 12, std="ISO 7380-1",
                    through=[f"Base_LegEndCap_{n}"], into=f"Base_Leg_{n}")
        # levelling foot M20: bought; rod threaded through the boss of the leg, locked with a thin nut
        Mf = Ma.multiply(shift((sF, 0, 0)))
        rod = cyl((0, 0, 18.0), (0, 0, 418.0), 12.0)                                           # rev J (P3-MNT-6): Tr24 x 3, 400 mm: the stroke lies above the leg
        A.cut(f"Base_Leg_{n}", place(rod, Mf))
        A.add(f"Base_LevellingFoot_Rod_{n}", place(rod, Mf), "base", "steel", "bought", look="steel", unit="Levelling foot", mass_g=1420.0,
              std="Levelling foot Tr24 x 3 x 400 mm, with 104 mm swivel pad, rubber sole, lock nut and 72 mm hand knob; 5000 N "
                  "(rev J, P3-MNT-6: was M20 x 240; the proposal's 250 mm rod left only 18 mm of extension above the 100 mm boss, so the rod is 400 mm "
                  "and stands 190 mm above the leg; range in dvp/stage3/integration/revJ_mech r511 [CALC]; rod mass 1.42 kg [CALC]) [HUMAN part choice]")
        A.joint("thread", f"Base_LevellingFoot_Rod_{n}", f"Base_Leg_{n}", f"Tr24 x 3 through the boss of the leg, {z_spot - Z_HI:.0f} mm engaged", gap=0.02)
        A.add(f"Base_LevellingFoot_Pad_{n}", place(lathe([(0, 3.2), (52, 3.2), (52, 10.0), (30, 20.0), (12.0, 20.0), (12.0, 18.0), (0, 18.0)], r=[0, 2.0, 2.0, 2.0, 0, 0, 0]), Mf),
              "base", "alu", "bought", look="alu_black", unit="Levelling foot", mass_g=380.0)
        A.joint("bought", f"Base_LevellingFoot_Pad_{n}", f"Base_LevellingFoot_Rod_{n}", "ball joint")
        A.add(f"Base_LevellingFoot_Sole_{n}", place(cyl((0, 0, 0), (0, 0, 3.2), 50.0), Mf), "base", "rubber", "bought", unit="Levelling foot", mass_g=30.0)
        A.joint("bonded", f"Base_LevellingFoot_Sole_{n}", f"Base_LevellingFoot_Pad_{n}", "")
        # rev M (P6-CX-3): knurled hand lock-wheel 60 x 12 mm instead of the ISO 4035 M24 thin nut (no spanner for routine setup)
        A.add(f"Base_LevellingFoot_Nut_{n}", place(tube((0, 0, z_spot), (0, 0, z_spot + 12.0), 30.0, 12.0), Mf), "base", "alu", "bought", look="alu_black",
              unit="Levelling foot", mass_g=87.0,
              std="Hand lock-wheel Tr24 x 3, 60 mm knurled, 12 mm thick, 6061-T6 with steel thread insert [HUMAN part] (rev M, P6-CX-3: was ISO 4035 - M24 - 8 thin nut)",
              note="rev M (P6-CX-3): 77 g aluminium by geometry + 10 g steel thread insert [EST]; tightened by hand against the boss of the leg")
        A.joint("thread", f"Base_LevellingFoot_Nut_{n}", f"Base_LevellingFoot_Rod_{n}", "Tr24 x 3 lock-wheel", gap=0.05)
        A.joint("clamped", f"Base_LevellingFoot_Nut_{n}", f"Base_Leg_{n}", "lock-wheel face on the boss of the leg")
        A.add(f"Base_LevellingFoot_Knob_{n}", place(knob(36.0, 24.0, 6, 6.0).cut(cyl((0, 0, -1), (0, 0, 19.0), 12.0)), Mf.multiply(shift((0, 0, 400.0)))), "base", "alu", "bought",
              look="alu_black", unit="Levelling foot", mass_g=130.0)
        A.joint("bought", f"Base_LevellingFoot_Knob_{n}", f"Base_LevellingFoot_Rod_{n}", "pinned to the rod")
        # heavy-duty locking swivel caster on a pad welded under the leg (3 mm clear of the floor when the feet are down)
        Mc_ = Ma.multiply(shift((sC, yC, 0)))
        # rev J (P3-MNT-7): welded outrigger on the side of the leg; the 200 mm wheel cannot sit under the 220 mm leg, and its swivel circle
        # (about 160 mm) must stay clear of the leg
        og = fuse([box(sC - 78, sC + 78, 46.0, 58.0, Z_HI + 4.0, ZPc + 20.0), box(sC - 78, sC + 78, 58.0, yC + 80.0, ZPc, ZPc + 20.0)] +
                  [prism_yz([(58.0, Z_HI + 10.0), (58.0, ZPc), (yC + 30.0, ZPc)], x_, x_ + 8.0) for x_ in (sC - 78, sC + 70)])
        A.add(f"Base_CasterPad_{n}", place(og, Ma), "base", "alu", look="paint_graphite",
              note="rev J (P3-MNT-7): welded 6061 outrigger on the side of the leg: 12 mm web, 20 mm top plate with four M10 threads for the caster, two gussets")
        A.joint("welded", f"Base_CasterPad_{n}", f"Base_Leg_{n}", "fillet weld all round")
        ZP = ZPc
        plate = fuse([box(-55, 55, -70, 70, ZP - 6.0, ZP), cyl((0, 0, ZP - 24.0), (0, 0, ZP - 6.0), 42.0)])
        A.add(f"Base_Caster_Plate_{n}", place(plate, Mc_), "base", "zinc", "bought", look="zinc", unit="Caster", mass_g=800.0, std=CASTER_STD,
              note="top plate and swivel head with two ball races; outline from the maker's data sheet")
        k = 0
        for sx in (-1, 1):
            for sy in (-1, 1):
                k += 1
                F.screw(f"Scr_Caster_{n}_{k}", "base", Mc_.multVec(V(sx * 38.75, sy * 52.5, ZP - 6.0)), (0, 0, 1), 10, 25, through=[f"Base_Caster_Plate_{n}"],
                        into=f"Base_CasterPad_{n}", washer="ISO 7089", grade="8.8", hole=11.0)
        Ms = Mc_.multiply(rot_z(25.0 * (i - 1)))
        zax, off, wr = 103.0, 55.0, 100.0                                                       # axle height, offset behind the swivel axis, wheel radius
        cparts = [box(-32, 70, -32, 32, ZP - 32.0, ZP - 24.0), cyl((off, -32.0, zax), (off, 32.0, zax), 6.0), box(-68, -30, -16, 16, 180, 189)]
        for sy in (-1, 1):
            cparts.append(prism_xz([(-30, ZP - 24.0), (70, ZP - 24.0), (off + 22, zax + 5), (off + 10, zax - 12), (off - 10, zax - 12), (off - 22, zax + 5), (-30, ZP - 70)],
                                   sy * 30.0 - 2.0, sy * 30.0 + 2.0, r=4.0))
        A.add(f"Base_Caster_Fork_{n}", place(compound(cparts), Ms), "base", "zinc", "bought", look="zinc", unit="Caster", mass_g=900.0,
              note="fork, axle and the pedal of the total lock")
        A.joint("bought", f"Base_Caster_Fork_{n}", f"Base_Caster_Plate_{n}", "swivel bearing")
        wh = lathe([(6.0, -25.0), (wr - 6, -25.0), (wr, -19.0), (wr, 19.0), (wr - 6, 25.0), (6.0, 25.0)], r=[0, 3.0, 3.0, 3.0, 3.0, 0], M=frame((off, 0, zax), (0, 1, 0), (1, 0, 0)))
        A.add(f"Base_Caster_Wheel_{n}", place(wh, Ms), "base", "rubber", "bought", unit="Caster", mass_g=700.0)
        A.joint("bought", f"Base_Caster_Wheel_{n}", f"Base_Caster_Fork_{n}", "on its axle, two ball bearings", gap=0.5)
    mount_revL(A, F, G, H, y0, z_top0, z_xb0, XI, PZ)


def mount_revL(A, F, G, H, y0, z_top0, z_xb0, XI, PZ):
    """rev L additions to the mount: column gaiter (P5-SAF-10a), bonding studs (P5-SAF-16, ICD R-ME-05), labels (P5-SAF-18)."""
    from gb16_lib import label_on
    # ---- P5-SAF-10 (a): bellows gaiter over the top of the column, from the floor of the accessory tray to the underside of the pier flange, so that
    # no finger can reach the crush point between the flange and the wiper collar (0 mm at the low end, >= 3000 N).  r 112-130: 3 mm outside the
    # collar, inside the tray screws' clamp and clear of the washers of the flange screws (r >= 132.75).  Soft part: envelope at the drawn height.
    A.asm = "Pier"
    zt0 = Z_COL1 - 44.0 + 5.0                                     # top of the tray floor
    gai = lathe([(112.0, zt0), (130.0, zt0), (130.0, z_top0), (112.0, z_top0)], M=PZ)
    A.add("Pier_ColumnGaiter", gai, "base", "rubber", "soft", look="rubber", mass_g=450.0,
          std="Bellows gaiter, flat-fold, EPDM-coated polyester, bore 224 mm, outside 260 mm, 47 mm closed / 447 mm open (stack 10.5 % of the stroke "
              "+ 47 mm) [HUMAN supplier: closed length], clamp rings top and bottom",
          note="rev L (P5-SAF-10a): closes the crush gap between the pier flange and the column collar (0 mm at the low end, thrust >= 3000 N); drawn "
               "as its envelope at the model height (r 112-130 mm, tray floor to flange underside); mass [EST]")
    A.joint("clamped", "Pier_ColumnGaiter", "Pier_AccessoryTray", "clamp ring on the tray floor", gap=0.05)
    A.joint("clamped", "Pier_ColumnGaiter", "Pier_TopFlange", "clamp ring under the pier flange", gap=0.05)
    # ---- P5-SAF-16: bonding studs (green-yellow bonding leads between them: BOM line).  Pier flange and beam (named in docs/Control_System.md wiring list)
    STUD_STD = ("Bonding stud M5 x 12, stainless A2, self-clinching (pressed 5 mm into the part), with nut, serrated lock washer and ring tag; "
                "paint masked round it [HUMAN part]")
    a = math.radians(190.0)
    ro = 150.0
    pf = V(ro * math.cos(a), y0 + ro * math.sin(a), z_top0 + 10.0)
    nf = V(math.cos(a), math.sin(a), 0)
    A.add("Pier_BondingStud", cyl(pf - nf * 5.0, pf + nf * 12.0, 2.5), "base", "stainless", "bought", look="steel", mass_g=4.0, std=STUD_STD,
          fit=["Pier_TopFlange"], note="rev L (P5-SAF-16): pier flange bonding stud (docs/Control_System.md wiring list)")
    A.joint("pressed", "Pier_BondingStud", "Pier_TopFlange", "self-clinching")
    pb = V(440.0, y0 + 60.0, z_xb0)
    A.add("Fork_BondingStud", cyl(pb + V(0, 0, 5.0), pb - V(0, 0, 12.0), 2.5), "az", "stainless", "bought", look="steel", mass_g=4.0, std=STUD_STD,
          fit=["Fork_CrossBeam"], note="rev L (P5-SAF-16): cross-beam bonding stud (docs/Control_System.md wiring list)")
    A.joint("pressed", "Fork_BondingStud", "Fork_CrossBeam", "self-clinching")
    # ---- P5-SAF-18: labels on the mount (floor frame, model at altitude 38 deg, axis 1500 mm)
    A.asm = "Labels"
    label_on(A, "Lbl_L7_Pier", "Pier_LiftColumn_Outer", "base", V(0.0, -434.0, 400.0), 60.0, 20.0, (0, 0, 1),
             "L7 PIER 28 kg - two people")
    label_on(A, "Lbl_L7_AzBase", "Az_FixedBase", "base", V(156.5, y0 - 42.0, 738.0), 60.0, 20.0, (0, 0, 1),
             "L7 AZIMUTH HEAD 26 kg - two people")
    label_on(A, "Lbl_L8", "Pier_LiftControl", "base", V(20.0, -198.0, 430.0), 15.0, 50.0, (0, 0, 1),
             "L8 CRUSH HAZARD - keep hands clear of the column top and the eyepiece tray while the column moves; hold the key to move; children must "
             "not use the column keys (15 x 50 mm: the 30 x 60 mm of LABELS.md does not fit beside the keys)")
    for sx, tg in ((1, "L"), (-1, "R")):
        aa = math.radians(-125.0)
        label_on(A, f"Lbl_L9_{tg}", f"Fork_Arm_{tg}", "az", V(sx * XI, 115.0 * math.cos(aa), H + 115.0 * math.sin(aa)), 25.0, 25.0, (0, 0, 1),
                 "L9 PINCH POINT - moving parts (pictogram), inner face of the arm next to the stop guard")
    label_on(A, "Lbl_L10", "Ctl_Box", "az", V(350.0, -256.8, 822.0), 60.0, 20.0, (0, 0, 1),
             "L10 Moves without warning when controlled from a phone or computer; a 2 s beep comes before each slew")
    label_on(A, "Lbl_L11", "Ctl_Box", "az", V(300.0, -403.2, 822.0), 60.0, 40.0, (0, 0, 1),
             "L11 Rating plate (LABELS.md section 2) with L15 (WEEE) printed on it")
    ae = getattr(G, "anvil_edge", None)
    if ae:
        label_on(A, "Lbl_L17", "Fork_Arm_R", "az", ae["Me"].multVec(V(95.0, ae["s_c"] + 115.0, XI + 38.0)), 40.0, 15.0, (-1, 0, 0),
                 "L17 Docking anvil fitted? Fit the -5 deg anvil after docking; the telescope will not move in altitude without it (on the front edge "
                 "of the RIGHT arm beside the anvil: D-029 puts the anvil on the right, LABELS.md said the left)")
