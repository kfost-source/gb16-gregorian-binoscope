"""
gb16_drives.py -- the altitude and azimuth drives, their clutches and the axis encoders.

One drive unit is used on both axes:
  worm        hardened and ground steel, module 1.5, single start, 30 mm pitch diameter, on a 12 mm shaft
  bearings    two 7001 angular-contact bearings (fixed end, preloaded by the end cap) and one 6001 (free end)
  block       aluminium, bolted to the drive plate through 7 mm holes, which give the adjustment of the mesh
  belt        GT2, 9 mm wide, 24 : 72 teeth (3 : 1), 260 mm long, centre distance 80.5 mm: no backlash
  motor       NEMA 23 stepper, 3.0 N.m holding torque, 4.2 A, 57 x 57 x 113 mm; no encoder on the motor: the axis encoders,
              on the far side of worm and clutch, are what the controller steers by
The worm is drawn as its pitch cylinder, tangent to the pitch cylinder of the wheel.

Altitude (observer's right): 110-tooth bronze wheel (165 mm) free on a hub bolted to the end of the right trunnion.
  A disc clutch clamps the wheel to the hub: two friction rings, a keyed pressure plate, four disc springs in series,
  a needle thrust bearing and a cap-nut knob on an M28 x 1.5 thread on the axis.  With the knob slack the tube swings
  free; tightened, the wheel drives the tube and slips above the set torque, so the tube can always be pushed by hand.
  The knob bottoms on the end of the hub after 1.5 mm, which limits the clutch torque.  Rev L (P5-PRD-4): the hub end is 0.25 mm shorter
  (free stop travel 1.75 mm) and a selective stop shim on it (0.05-0.60 mm, chosen at EOL-06) makes the knob bottom at 34.8-36.2 N.m.
Azimuth: 170-tooth bronze ring (255 mm) inside the fixed base, on a disc at the foot of a hollow tube that comes up
  through the bore of the azimuth bearing into the rotating housing.  The tube turns in two bushes in that housing;
  a knob on the housing pushes a bronze shoe against the tube and so clamps wheel and fork together.  Rev L (D-030): working torque
  31 N.m (rev K 25), set at end of line with a torque sensor of uncertainty <= 0.5 %.
Each axis has an absolute inductive encoder (gb16_encoders.py) between the two parts the axis joins, beyond worm and
clutch, so the pointing is known after the tube has been pushed by hand.  The altitude encoder is at the left trunnion
(here); the azimuth encoder is on the axis inside the cross-beam (gb16_controls.py).

Local frame of a drive unit (u, v, w): w along the wheel axis away from the drive plate, whose top is at w = 10;
u from the wheel axis toward the worm; v along the worm.  The mid-plane of wheel and worm is at w = WM.
"""
import math

from gb16_lib import (V, box, cyl, tube, prism_xy, prism_yz, rect, lathe, frame, place, fuse, compound, mirror_x, rot_z, COPPER)
import gb16_encoders as ENC

WM = 37.0                     # mid-plane of wheel and worm above the back of the drive plate
PT = 10.0                     # thickness of the drive plate
WORM_R, MODULE = 15.0, 1.5    # pitch radius of the worm; module
BELT_C = 80.5                 # centre distance of the belt stage
RP_BIG, RP_SMALL = 22.92, 7.64  # pitch radii of the 72- and 24-tooth GT2 pulleys
ALT_TEETH, AZ_TEETH = 110, 170
A_ALT = ALT_TEETH * MODULE / 2 + WORM_R          # centre distance, altitude: 97.5 mm
A_AZ = AZ_TEETH * MODULE / 2 + WORM_R            # azimuth: 142.5 mm
ALT_ENC_SEAT = 18.0           # the rotor of the altitude encoder sits this far outside the face of the left arm
ENC_TURN = 90.0               # the altitude rotor is turned so that the four hub screws fall midway between its screw holes and well clear of its dowels
AZ_SHAFT_MINUS = 126.5       # rev J (P3-MNT-9): the azimuth worm shaft runs out through the cover to the slow-motion knob (was 38)
AZ_TONGUE = 282.0             # how far the tongue of the pier flange reaches forward from the pier axis
BT = 63.0                     # top of the worm block above the back of the drive plate (rev J, P3-STR-11: was 57.5)
BRG_PAIR_STD = ("Angular contact ball bearing 7001, 12 x 28 x 8 mm, matched pair, back to back, HEAVY preload (rev J, P3-STR-11): "
                "axial stiffness of the mounted pair at least 60 N/um, maker to confirm [HUMAN]; if it cannot be reached, a preloaded "
                "thrust-needle pair or a 7202 pair with a 15 mm journal and re-bored block (open item)")
MOTOR_STD = ("Stepper motor NEMA 23, two-phase, 1.8 degrees, 3.0 N.m holding torque, 4.2 A, 0.8 ohm, 3.6 mH, 8 mm shaft, 57 x 57 x 113 mm, "
             "without encoder (StepperOnline 23HS45-4204S or equal)")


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


def _hull(c1, r1, c2, r2, v0, v1):
    """Belt-shaped solid round two circles in the u-w plane (centres c = (u, w)), from v0 to v1."""
    du, dw = c2[0] - c1[0], c2[1] - c1[1]
    C = math.hypot(du, dw)
    d = (du / C, dw / C)
    p = (-d[1], d[0])
    k = (r1 - r2) / C
    s = math.sqrt(1 - k * k)
    pts = []
    for sg in (1, -1):
        n = (k * d[0] + sg * s * p[0], k * d[1] + sg * s * p[1])
        pts.append(((c1[0] + r1 * n[0], c1[1] + r1 * n[1]), (c2[0] + r2 * n[0], c2[1] + r2 * n[1])))
    quad = [pts[0][0], pts[0][1], pts[1][1], pts[1][0]]
    from gb16_lib import prism_xz
    return fuse([cyl((c1[0], v0, c1[1]), (c1[0], v1, c1[1]), r1), cyl((c2[0], v0, c2[1]), (c2[0], v1, c2[1]), r2), prism_xz(quad, v0, v1)])


def drive_unit(A, F, pre, grp, M, a, plate, shaft_minus=38.0, win0=WM - 10.0):
    """Worm, bearings, block, belt stage and motor of one axis, standing on the part called 'plate'.
    a: centre distance from the wheel axis to the worm.  shaft_minus: how far the worm shaft runs on the -v side.
    win0: lower edge of the opening in the block toward the wheel."""
    P = lambda u, v, w: M.multVec(V(u, v, w))
    D = lambda u, v, w: M.multVec(V(u, v, w)) - M.multVec(V(0, 0, 0))
    pl = lambda s: place(s, M)
    um, wm = a + math.sqrt(BELT_C ** 2 - 9.0), 40.0          # motor axis
    V0, V1 = 52.0, 64.0                                      # the pulleys along the worm
    # worm on its shaft
    worm = fuse([cyl((a, -20, WM), (a, 20, WM), WORM_R), cyl((a, -shaft_minus, WM), (a, V1 + 2.0, WM), 6.0)])
    A.add(f"{pre}_Worm", pl(worm), grp, "steel", std="Worm, module 1.5, single start, 30 mm pitch diameter, 40 mm thread on a 12 mm shaft, "
          "case-hardened and ground", note="drawn as its pitch cylinder; lead angle 2.9 degrees, self-locking")
    for i, (v0, v1, typ) in enumerate(((-36, -28, "Deep groove ball bearing 6001-2RS, 12 x 28 x 8 mm"),
                                       (28, 36, BRG_PAIR_STD),
                                       (36, 44, BRG_PAIR_STD))):
        A.add(f"{pre}_Bearing_{i + 1}", pl(tube((a, v0, WM), (a, v1, WM), 14.0, 6.0)), grp, "steel", "bought", std=typ, mass_g=22.0)
        A.joint("bearing", f"{pre}_Worm", f"{pre}_Bearing_{i + 1}", "12 mm journal")
    A.joint("seated", f"{pre}_Bearing_2", f"{pre}_Bearing_3", "preloaded pair")
    # block: bearing block, motor wall and end lug in one piece, so that worm, belt and motor move together when the mesh is set
    blk = fuse([box(a - 17, a + 34, -36, 44, PT, BT), box(a + 33, um + 32, 40, 48, PT, wm + 32), box(um + 31, um + 48, 28, 48, PT, 20)])
    try:
        blk = blk.removeSplitter()
    except Exception:
        pass
    blk = blk.cut(cyl((a, -37, WM), (a, 45, WM), 14.0)).cut(cyl((a, -28, WM), (a, 28, WM), 18.0))
    blk = blk.cut(cyl((0, 0, win0), (0, 0, WM + 10), a - WORM_R + 4.5))                    # opening toward the wheel

    def slot(cu, cw, r, e=1.5):                                                           # the motor slides 1.5 mm either way to tension the belt
        return fuse([cyl((cu - e, 39, cw), (cu - e, 49, cw), r), cyl((cu + e, 39, cw), (cu + e, 49, cw), r), box(cu - e, cu + e, 39, 49, cw - r, cw + r)])
    blk = blk.cut(slot(um, wm, 19.6))
    corners = [(um + su * 23.57, wm + sw * 23.57) for su in (1, -1) for sw in (1, -1)]
    for (cu, cw) in corners:
        blk = blk.cut(slot(cu, cw, 2.75))
    A.add(f"{pre}_WormBlock", pl(blk), grp, "alu", note="machined from one piece: 28 mm bore right through for the three bearings, opening toward the wheel, "
          "wall for the motor with slots to tension the belt; rev J (P3-STR-11): top wall 12 mm over the bore (was 6.5), block stiffness target >= 100 N/um "
          "[ASSUME until measured]; rev J (P3-MNT-4): the block floats on three shoulder screws and is pushed toward the wheel by a 200 N spring")
    for i in (1, 2, 3):
        A.joint("pressed", f"{pre}_Bearing_{i}", f"{pre}_WormBlock", "28 mm H7 seat")
    # rev J (P3-MNT-4): the block is a sprung worm carrier.  Three ISO 7379 shoulder screws (6 mm shoulder) stand on the plate in the
    # 7 mm holes of the block: the block slides 0.5 mm either way toward the wheel and a 200 N spring plunger behind it keeps the worm in
    # the wheel with no backlash; a tooth load above about 45 N.m (altitude) lifts the worm out against the spring, so the clutch slips first.
    # (Proposal text: pivoted carrier; a sliding carrier gives the same function in the existing envelope -- recorded as a deviation.)
    for i, (u, v, top) in enumerate(((a + 27, -26.0, BT), (a + 27, 34.0, BT), (um + 40, 38.0, 20.0))):
        sk = 2.5 if top > 50 else 0.0
        F.screw(f"Scr_{pre}_Block_{i + 1}", grp, P(u, v, top), D(0, 0, -1), 5, 10, std="ISO 7379", shoulder=top - sk - PT, through=[f"{pre}_WormBlock"],
                into=plate, sink=sk, hole=7.0, clamp=False,
                note="shoulder screw: the shoulder stands on the plate, the block slides under the head on a PTFE washer (sprung worm carrier, rev J P3-MNT-4)")
    A.add(f"{pre}_PreloadBracket", pl(box(a + 36.0, a + 50.0, -16.0, 24.0, PT, 44.0)), grp, "alu",
          note="rev J (P3-MNT-4): bracket behind the worm block, carries the 200 N spring plunger that pushes the block toward the wheel")
    for i, v in enumerate((-9.0, 17.0)):
        F.screw(f"Scr_{pre}_PreloadBracket_{i + 1}", grp, P(a + 43.0, v, 44.0), D(0, 0, -1), 5, 40, through=[f"{pre}_PreloadBracket"], into=plate, blind=False, insert=True)
    plg = fuse([cyl((a + 34.0, 4.0, 30.0), (a + 50.0, 4.0, 30.0), 6.0)])
    A.add(f"{pre}_PreloadPlunger", pl(plg), grp, "steel", "bought", fit=[f"{pre}_PreloadBracket"],
          std="Spring plunger M12 x 1.5, 16 mm, steel, ball/flat end, end force 200 N at working stroke, with lock nut (e.g. KIPP K0314 heavy series or equal) "
              "(rev J, P3-MNT-4)", mass_g=12.0)
    A.joint("thread", f"{pre}_PreloadPlunger", f"{pre}_PreloadBracket", "M12 x 1.5 tapped")
    A.joint("spring", f"{pre}_PreloadPlunger", f"{pre}_WormBlock", "pushes the block toward the wheel, 200 N", gap=0.5)
    for i, (v0, v1, sg) in enumerate(((-40, -36, 1), (44, 48, -1))):
        cap = box(a - 17, a + 17, v0, v1, 20, 54).cut(cyl((a, v0 - 1, WM), (a, v1 + 1, WM), 7.0))
        A.add(f"{pre}_BearingCap_{i + 1}", pl(cap), grp, "alu", note="holds the bearings in the block" + ("" if i == 0 else "; shimmed to preload the pair"))
        for j, (du, dw) in enumerate(((-12.5, 12.5), (12.5, -12.5))):
            F.screw(f"Scr_{pre}_Cap_{i + 1}{j + 1}", grp, P(a + du, v0 if sg > 0 else v1, WM + dw), D(0, sg, 0), 3, 10, through=[f"{pre}_BearingCap_{i + 1}"],
                    into=f"{pre}_WormBlock", bottom=1.0)
        A.joint("seated", f"{pre}_BearingCap_{i + 1}", f"{pre}_Bearing_{1 if i == 0 else 3}", "")

    # belt stage
    def pulley(c, rp, bore):
        s = fuse([cyl((c[0], V0, c[1]), (c[0], V1, c[1]), rp), cyl((c[0], V0, c[1]), (c[0], V0 + 1.5, c[1]), rp + 2.0), cyl((c[0], V1 - 1.5, c[1]), (c[0], V1, c[1]), rp + 2.0)])
        return s.cut(cyl((c[0], V0 - 1, c[1]), (c[0], V1 + 1, c[1]), bore))
    A.add(f"{pre}_Pulley_Worm", pl(pulley((a, WM), RP_BIG, 6.0)), grp, "alu", "bought", std="GT2 timing pulley, 72 teeth, for 9 mm belt, 12 mm bore, with flanges",
          mass_g=58.0)
    F.setscrew(f"Scr_{pre}_PulleyWorm", grp, P(a, (V0 + V1) / 2, WM + 6.0), D(0, 0, -1), 4, 6, into=f"{pre}_Pulley_Worm", std="ISO 4027", bears_on=f"{pre}_Worm")
    A.add(f"{pre}_Pulley_Motor", pl(pulley((um, wm), RP_SMALL, 4.0)), grp, "alu", "bought", std="GT2 timing pulley, 24 teeth, for 9 mm belt, 8 mm bore, with flanges",
          mass_g=12.0)
    F.setscrew(f"Scr_{pre}_PulleyMotor", grp, P(um, (V0 + V1) / 2, wm + 4.0), D(0, 0, -1), 3, 3, into=f"{pre}_Pulley_Motor", std="ISO 4027", bears_on=f"{pre}_Motor")
    belt = _hull((a, WM), RP_BIG + 1.4, (um, wm), RP_SMALL + 1.4, V0 + 1.5, V1 - 1.5).cut(_hull((a, WM), RP_BIG, (um, wm), RP_SMALL, V0 + 1.4, V1 - 1.4))
    A.add(f"{pre}_Belt", pl(belt), grp, "rubber", "bought", std="GT2 timing belt, 9 mm wide, 260 mm long (130 teeth), glass-fibre cords", mass_g=9.0)
    A.joint("seated", f"{pre}_Belt", f"{pre}_Pulley_Worm", "")
    A.joint("seated", f"{pre}_Belt", f"{pre}_Pulley_Motor", "")
    mot = fuse([box(um - 28.6, um + 28.6, 35, 40, wm - 28.6, wm + 28.6), box(um - 28, um + 28, -73, 35, wm - 28, wm + 28),
                cyl((um, 40, wm), (um, 41.6, wm), 19.05), cyl((um, 40, wm), (um, V1 - 2.0, wm), 4.0)])
    for (cu, cw) in corners:
        mot = mot.cut(cyl((cu, 21, cw), (cu, 35, cw), 6.5))                                # the corners of the body are relieved for the nuts
    A.add(f"{pre}_Motor", pl(mot), grp, "steel", "bought", look="alu_black_matte", std=MOTOR_STD, mass_g=1800.0)
    for k, (cu, cw) in enumerate(corners):
        F.screw(f"Scr_{pre}_Motor_{k + 1}", grp, P(cu, 48, cw), D(0, -1, 0), 5, 20, through=[f"{pre}_WormBlock", f"{pre}_Motor"], washer="ISO 7089")
        F.nut(f"Nut_{pre}_Motor_{k + 1}", grp, P(cu, 35, cw), D(0, -1, 0), 5, on=f"Scr_{pre}_Motor_{k + 1}", against=f"{pre}_Motor")
    A.joint("bearing", f"{pre}_Pulley_Motor", f"{pre}_Motor", "on the 8 mm motor shaft", gap=0.02)
    return dict(um=um, wm=wm)


# ------------------------------------------------------------------------------------------------------------
def alt_drive_tube_side(A, F, G, y_cg, z_cg, xo):
    """What turns with the tube: on the right trunnion the hub, the worm wheel and the clutch; on the left the encoder ring.
    Telescope frame.  xo: distance of the outer faces of the fork arms from the centre."""
    A.asm = "Alt_Drive"
    M = frame((-xo, y_cg, z_cg), (-1, 0, 0), (0, 1, 0))
    P = lambda u, v, w: M.multVec(V(u, v, w))
    pl = lambda s: place(s, M)
    RW, RC = ALT_TEETH * MODULE / 2, 70.0          # pitch radius of the wheel; joint between its aluminium centre and the bronze rim
    HUB_END = 108.25                               # rev L (P5-PRD-4): end face the knob bottoms on, 0.25 mm toward the trunnion (rev K 108.5): free stop travel 1.75 mm
    hub = lathe([(0, -4), (19, -4), (19, 8), (32, 8), (32, 19), (68, 19), (68, 27), (19, 27), (19, 53), (14, 53), (14, HUB_END), (0, HUB_END)])
    A.add("Alt_DriveHub", pl(hub), "fixed", "stainless", note="hardened stainless steel; spigot in the bore of the trunnion; 38 mm journal for the wheel, "
          "M28 x 1.5 thread for the clutch knob")
    A.joint("fitted", "Alt_DriveHub", "Trunnion_Shaft", "38 mm spigot in the bore of the right trunnion", gap=0.02)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        F.screw(f"Scr_AltHub_{i + 1}", "fixed", P(24.5 * math.cos(a), 24.5 * math.sin(a), 27.0), (1, 0, 0), 5, 25, through=["Alt_DriveHub"], into="Trunnion_Shaft",
                sink=5.5, note="into the end face of the trunnion")
    for i, w0 in enumerate((27.0, 45.0)):
        A.add(f"Alt_ClutchRing_{i + 1}", pl(tube((0, 0, w0), (0, 0, w0 + 2.0), 66.0, 40.0)), "fixed", "delrin", "bought", look="flat_black",
              std="Clutch facing ring 132 x 80 x 2 mm, woven organic friction material, friction coefficient about 0.3; rev J (P3-MNT-5): "
                  "kinetic/static ratio mu_k/mu_s >= 0.95 and wet (dew) mu >= 0.23, maker's data or test [HUMAN]", mass_g=20.0)
    A.add("Alt_WheelCentre", pl(tube((0, 0, 29.0), (0, 0, 45.0), RC, 22.0)), "fixed", "alu",
          note="7075-T6, hard anodised; its two faces are the friction faces of the clutch")
    A.add("Alt_WheelBush", pl(tube((0, 0, 29.0), (0, 0, 45.0), 22.0, 19.0)), "fixed", "bronze", "bought", std="Bronze bush 38 x 44 x 16 mm, CuSn8, turned or wrapped")
    A.joint("pressed", "Alt_WheelBush", "Alt_WheelCentre", "44 mm H7 bore")
    A.joint("bearing", "Alt_WheelBush", "Alt_DriveHub", "38 mm running fit: the wheel is free on the hub until the clutch is tightened", gap=0.02)
    A.add("Alt_WormWheel", pl(tube((0, 0, 29.0), (0, 0, 45.0), RW, RC)), "fixed", "bronze",
          std=f"Worm wheel rim, module 1.5, {ALT_TEETH} teeth, {2 * RW:g} mm pitch diameter, 16 mm face, tin bronze CuSn12, {2 * RC:g} mm bore",
          note="drawn as its pitch cylinder; shrunk on the aluminium centre and pinned")
    A.joint("pressed", "Alt_WormWheel", "Alt_WheelCentre", f"shrink fit {2 * RC:g} mm H7 / s6")
    for i in range(6):
        aa = math.radians(60 * i)
        F.dowel(f"Dowel_AltWheel_{i + 1}", "fixed", P(RC * math.cos(aa), RC * math.sin(aa), 29.0), P(RC * math.cos(aa), RC * math.sin(aa), 45.0), 4,
                press=["Alt_WheelCentre", "Alt_WormWheel"], note="axial pin on the joint between rim and centre; drilled and reamed after shrinking")
    plate = tube((0, 0, 47.0), (0, 0, 53.0), 66.0, 19.3).cut(box(17, 26, -2.1, 2.1, 46.9, 53.1))
    A.add("Alt_ClutchPlate", pl(plate), "fixed", "steel", note="pressure plate; a pin in the hub keeps it from turning")
    A.joint("fitted", "Alt_ClutchPlate", "Alt_DriveHub", "slides on the 38 mm journal", gap=0.35)
    F.dowel("Dowel_AltClutch", "fixed", P(12, 0, 50.0), P(24, 0, 50.0), 4, press=["Alt_DriveHub"], note="key of the pressure plate")
    A.joint("fitted", "Dowel_AltClutch", "Alt_ClutchPlate", "4 mm pin in a 4.2 mm slot", gap=0.15)
    A.joint("bonded", "Alt_ClutchRing_1", "Alt_DriveHub", "to the flange of the hub")
    A.joint("bonded", "Alt_ClutchRing_2", "Alt_ClutchPlate", "")
    A.joint("seated", "Alt_WheelCentre", "Alt_ClutchRing_1", "friction face")
    A.joint("seated", "Alt_WheelCentre", "Alt_ClutchRing_2", "friction face")
    # from the pressure plate outward: sleeve through the cover, four disc springs in series, support washer, needle thrust bearing, knob
    W_S = 80.0
    A.add("Alt_ClutchSleeve", pl(tube((0, 0, 53.0), (0, 0, W_S), 24.0, 14.2)), "fixed", "stainless", note="thrust sleeve through the cover")
    A.joint("seated", "Alt_ClutchSleeve", "Alt_ClutchPlate", "")
    prev = "Alt_ClutchSleeve"
    for i in range(4):
        z0 = W_S + 3.45 * i
        prof = [(14.25, z0), (28.0, z0 + 1.95), (28.0, z0 + 3.45), (14.25, z0 + 1.5)] if i % 2 == 0 else \
               [(14.25, z0 + 1.95), (28.0, z0), (28.0, z0 + 1.5), (14.25, z0 + 3.45)]
        A.add(f"Alt_ClutchSpring_{i + 1}", pl(lathe(prof)), "fixed", "steel", "bought", std="DIN 2093 - C 56 disc spring (56 x 28.5 x 1.5 mm)",
              note="four in series; shown unloaded", mass_g=21.5)
        A.joint("seated", f"Alt_ClutchSpring_{i + 1}", prev, "", gap=0.03)
        prev = f"Alt_ClutchSpring_{i + 1}"
    w1 = W_S + 13.8
    A.add("Alt_ClutchWasher", pl(tube((0, 0, w1), (0, 0, w1 + 2.0), 20.0, 14.0)), "fixed", "steel", "bought", std="DIN 988 - S 28 x 40 x 2 support washer")
    A.joint("seated", "Alt_ClutchWasher", prev, "", gap=0.03)
    A.add("Alt_ClutchThrustBearing", pl(tube((0, 0, w1 + 2.0), (0, 0, w1 + 6.0), 23.5, 15.0)), "fixed", "steel", "bought",
          std="Needle roller thrust bearing AXK 3047 with two washers AS 3047, 30 x 47 x 4 mm", mass_g=28.0)
    A.joint("seated", "Alt_ClutchThrustBearing", "Alt_ClutchWasher", "")
    kn = knob(46.0, 34.0, 7, 6.0).cut(cyl((0, 0, -1), (0, 0, w1 + 6.0 - W_S), 29.0)).cut(cyl((0, 0, 0), (0, 0, 30.0), 14.0))
    A.add("Alt_ClutchKnob", place(kn, frame(P(0, 0, W_S), (-1, 0, 0), (0, 1, 0))), "fixed", "alu", color=COPPER, look="copper_anod",
          note="92 mm cap-nut knob, M28 x 1.5; two thirds of a turn from free to the working torque; rev L (P5-PRD-4): it bottoms on the selected stop shim "
               "on the end of the hub (free travel 1.75 mm less the shim); working torque 34.8-36.2 N.m set at EOL-06 (rev K: bottomed on the hub after 1.5 mm, 37.8 N.m)")
    # rev L (P5-PRD-4): selective stop shim on the end face of the hub; the knob bottoms on it.  Drawn at the nominal 0.36 mm (window centre 35.47 N.m,
    # dvp/stage5/production prod_calcs.py); the proposal's ring 28.2 x 38 mm does not fit the drawn stop face (the knob bottoms on the 28 mm end of the
    # hub inside its thread), so it is a 27 mm disc
    A.add("Alt_ClutchStopShim", pl(cyl((0, 0, HUB_END), (0, 0, HUB_END + 0.36), 13.5)), "fixed", "stainless", "bought", look="steel",
          std="Shim disc 27 mm, stainless, from a set 0.05-0.60 mm in 0.025 mm steps, selected at EOL-06 (drawn 0.36 mm, nominal)",
          note="rev L (P5-PRD-4): sets where the clutch knob bottoms: 1.75 mm free travel less the shim; 0.05-0.57 mm covers facing friction +-15 % [EST]")
    A.joint("seated", "Alt_ClutchStopShim", "Alt_DriveHub", "lies on the end face of the hub, held by a dab of grease; the knob bottoms on it")
    A.joint("thread", "Alt_ClutchKnob", "Alt_DriveHub", "M28 x 1.5", gap=0.02)
    A.joint("seated", "Alt_ClutchKnob", "Alt_ClutchThrustBearing", "")
    A.joint("seated", "Alt_DriveHub", "Trunnion_Spacer", "the hub screws clamp spacer, bearing and sleeve against the trunnion flange")
    # the rotor of the altitude encoder on the left trunnion
    A.asm = "Alt_Encoder"
    Ml = frame((xo, y_cg, z_cg), (1, 0, 0), (0, 1, 0))
    Pl = lambda u, v, w: Ml.multVec(V(u, v, w))
    ws = ALT_ENC_SEAT
    ehub = lathe([(0, -4), (19, -4), (19, 8), (31, 8), (31, ws), (25, ws), (25, ws + 2.8), (0, ws + 2.8)])
    A.add("Alt_EncoderHub", place(ehub, Ml), "fixed", "alu", note="on the end of the left trunnion; carries the rotor of the altitude encoder on a 50 mm spigot")
    A.joint("fitted", "Alt_EncoderHub", "Trunnion_Shaft", "38 mm spigot in the bore of the left trunnion", gap=0.02)
    A.joint("seated", "Alt_EncoderHub", "Trunnion_Spacer", "the hub screws clamp spacer, bearing and sleeve against the trunnion flange")
    for i in range(4):
        a = math.radians(45 + 90 * i)
        F.screw(f"Scr_AltEncoderHub_{i + 1}", "fixed", Pl(24.5 * math.cos(a), 24.5 * math.sin(a), ws + 2.8), (-1, 0, 0), 5, 16, through=["Alt_EncoderHub"],
                into="Trunnion_Shaft", sink=8.3, predrilled=(4.5, 11.5))
    c, s = math.cos(math.radians(ENC_TURN)), math.sin(math.radians(ENC_TURN))
    Mr = frame(Pl(0, 0, ws + ENC.STACK), (-1, 0, 0), (0, c, s))                   # encoder frame: its axis points back toward the arm
    ENC.add_rotor(A, F, "Alt_Enc", Mr, "fixed", "Alt_EncoderHub", note="turns with the tube")


def alt_drive_fork_side(A, F, G, H, xo, ax, arm_cap_split=1.5):
    """What stays with the fork: on the right arm the drive plate with worm, belt and motor under a cover; on the left
    arm the bearing cover with the encoder read head.  Floor frame."""
    A.asm = "Alt_Drive"
    M = frame((-xo, 0, H), (-1, 0, 0), (0, ax.y, ax.z))
    P = lambda u, v, w: M.multVec(V(u, v, w))
    D = lambda u, v, w: M.multVec(V(u, v, w)) - M.multVec(V(0, 0, 0))
    pl = lambda s: place(s, M)
    UE = 234.0                                                    # end of the plate, down the arm
    VP = 76.0                                                     # edge of the plate on the pulley side: the arm is narrower there
    RD = 89.8                                                     # radius of the round part of the plate: plate and cover stay inside the 95 mm bearing head
    plate = fuse([cyl((0, 0, 0), (0, 0, PT), RD), prism_xy(rect(0, -82, UE, VP), 0, PT, r=12.0)])
    PLATE_R = 36.0                                                # rev L (OI-065): 72 mm bore and slot (rev K 68 = the 68 mm trunnion spacer: touched at docking)
    plate = plate.cut(cyl((0, 0, -3), (0, 0, PT + 1), PLATE_R))
    a_up = math.degrees(math.atan2(D(0, 1, 0).z, D(1, 0, 0).z))              # the direction in the plate that points straight up
    plate = plate.cut(place(box(0, 120, -PLATE_R, PLATE_R, -3, PT + 1), rot_z(a_up, (0, 0, 0))))       # open upward: the trunnion with its hub lifts out
    A.add("Alt_DrivePlate", pl(plate), "az", "alu", look="alu_black",
          note="10 mm plate on the outer face of the right arm: closes the bearing seat (the bearing floats 2 mm behind it) and carries worm block and motor; "
               "a 72 mm slot opens it upward, so that the trunnion with hub, wheel and clutch lifts out of the fork when the bearing cap is off "
               "(rev L, OI-065: 72 mm, was 68 mm = the trunnion spacer, which touched it at docking)")
    a_split = math.degrees(math.atan2(-D(1, 0, 0).z, D(0, 1, 0).z))          # direction in the plate that lies along the split of the bearing head
    k = 0
    for i in range(6):
        aa = math.radians(a_split + 30 + 60 * i)
        if abs((a_split + 30 + 60 * i - a_up + 180.0) % 360.0 - 180.0) < 20.0:
            continue                                                          # this one would sit in the slot
        k += 1
        p = P(56 * math.cos(aa), 56 * math.sin(aa), PT)
        host = "Fork_BearingCap_R" if p.z > H + arm_cap_split else "Fork_Arm_R"
        F.screw(f"Scr_AltDrivePlate_{k}", "az", p, (1, 0, 0), 5, 16, through=["Alt_DrivePlate"], into=host, sink=5.5)
    for i, (u, v) in enumerate(G.alt_drive_bosses):
        F.screw(f"Scr_AltDrivePlate_{i + 6}", "az", P(u, v, PT), (1, 0, 0), 6, 25, std="ISO 10642", through=["Alt_DrivePlate"], into="Fork_Arm_R",
                note="flush, under the motor and the belt; into a solid boss of the arm casting")
    drive_unit(A, F, "Alt_Drive", "az", M, A_ALT, "Alt_DrivePlate", shaft_minus=109.0)
    # the motor cable comes out of the hollow arm through skin and plate, inside the cover
    A.cut("Alt_DrivePlate", pl(cyl((222.0, -20.0, -1.0), (222.0, -20.0, PT + 1.0), 6.0)))
    A.cut("Fork_Arm_R", pl(cyl((222.0, -20.0, 1.0), (222.0, -20.0, -9.0), 6.0)))
    G.alt_drive_frame = M
    A.joint("gear", "Alt_WormWheel", "Alt_Drive_Worm", f"module 1.5 worm and wheel, {ALT_TEETH} : 1", gap=0.05)
    outer = fuse([cyl((0, 0, 0.5), (0, 0, 77.0), RD + 2.4), prism_xy(rect(0, -84.2, UE + 2.2, VP + 2.2), 0.5, 77.0, r=14.0)])
    inner = fuse([cyl((0, 0, -1), (0, 0, 74.0), RD + 0.2), prism_xy(rect(0, -82.2, UE + 0.2, VP + 0.2), -1, 74.0, r=12.0)])
    cov = outer.cut(inner).cut(cyl((0, 0, 70), (0, 0, 80), 25.0)).cut(cyl((A_ALT, -90, WM), (A_ALT, -80, WM), 7.5))
    cov = cov.cut(box(A_ALT - 7.5, A_ALT + 7.5, -90, -80, 0.0, WM))                     # open to the rim: the cover lifts off over the worm shaft
    A.add("Alt_DriveCover", pl(cov), "az", "alu", look="alu_black", note="folded and welded 1.5 mm 5052 aluminium cover, corners TIG-welded and dressed, black anodised (rev J, P3-DET-11: was deep-drawn); "
               "six screws into the edge of the drive plate; slot for the worm shaft; comes off after the clutch knob and springs")
    for i, (u, v, d) in enumerate(((110, VP + 2.2, (0, -1, 0)), (200, VP + 2.2, (0, -1, 0)), (110, -84.2, (0, 1, 0)), (200, -84.2, (0, 1, 0)),
                                   (UE + 2.2, 40, (-1, 0, 0)), (UE + 2.2, -40, (-1, 0, 0)))):
        F.screw(f"Scr_AltDriveCover_{i + 1}", "az", P(u, v, 5.0), D(*d), 3, 8, std="ISO 7380-1", through=["Alt_DriveCover"], into="Alt_DrivePlate", gap=0.25)
    hk = knob(30.0, 24.0, 9, 2.0).cut(cyl((0, 0, -1), (0, 0, 24.5), 6.0))
    A.add("Alt_SlowMotionHandwheel", place(hk, frame(P(A_ALT, -85.0, WM), D(0, -1, 0), D(1, 0, 0))), "az", "alu", color=COPPER, look="copper_anod",
          note=f"60 mm hand knob on the end of the worm shaft: one turn moves the tube {360.0 / ALT_TEETH:.2f} degrees (with the motor unpowered)")
    F.setscrew("Scr_AltHandwheel", "az", P(A_ALT, -97.0, WM + 6.0), D(0, 0, -1), 4, 10, into="Alt_SlowMotionHandwheel", std="ISO 4027", bears_on="Alt_Drive_Worm")
    # left arm: cup that holds the bearing in its seat and carries the stator of the altitude encoder
    A.asm = "Alt_Encoder"
    Ml = frame((xo, 0, H), (1, 0, 0), (0, 1, 0))
    Pl = lambda u, v, w: Ml.multVec(V(u, v, w))
    w_back = ALT_ENC_SEAT + ENC.STACK                      # back of the stator: 34.5
    w_in, w_out = w_back + 16.0, w_back + 20.0             # inside and outside of the end wall: 16 mm behind the stator for its cable block,
                                                           # for its leads to turn in, and for the lead of the tube, which comes out along the axis
    a_arm = math.degrees(math.atan2(ax.z, ax.y))           # the direction down the arm, as an angle in this frame
    Mt = Ml.multiply(rot_z(a_arm, (0, 0, 0)))              # tail frame: x down the arm
    cup = lathe([(0, 0), (66, 0), (66, w_out - 4.0), (62, w_out), (0, w_out)], r=[0, 0, 1.5, 1.5, 0])
    cup = fuse([cup, tube((0, 0, -2.0), (0, 0, 0), 47.4, 36.0)]).cut(cyl((0, 0, 4.0), (0, 0, w_in), 54.0)).cut(cyl((0, 0, -3), (0, 0, 4.5), 36.0))
    cup = cup.fuse(tube((0, 0, w_back), (0, 0, w_in + 0.5), 31.0, 12.0))                          # boss for the stator
    try:
        cup = cup.removeSplitter()
    except Exception:
        pass
    cup = place(cup, Ml).fuse(place(box(40.0, 146.0, -14.0, 14.0, 0.0, 12.0), Mt)).cut(place(cyl((0, 0, 4.0), (0, 0, w_in), 54.0), Ml))
    cup = cup.cut(place(cyl((0, 0, -3), (0, 0, 4.5), 36.0), Ml)).cut(place(box(53.0, 134.0, -8.0, 8.0, -0.1, 8.5), Mt))      # cable channel in the tail
    cup = cup.fuse(place(tube((0, 0, w_back), (0, 0, w_in + 0.5), 31.0, 12.0), Ml))
    cup = cup.cut(place(box(50.0, 62.0, -8.0, 8.0, 4.0, w_in), Mt))                             # pocket beside the encoder: the leads drop here into the tail
    cup = cup.cut(place(box(8.0, 33.0, -6.0, 6.0, w_back - 0.01, w_in), Mt))                    # slot through the boss: the lead of the tube comes out of the axis here
    try:
        cup = cup.removeSplitter()
    except Exception:
        pass
    A.add("Alt_BearingCover_L", cup, "az", "alu", look="alu_black",
          note="cup over the end of the left trunnion: its spigot holds the bearing in its seat, its slotted boss carries the stator of the altitude encoder, "
               "and its tail covers the encoder leads and the tube lead down to where they enter the arm")
    A.joint("clamped", "Alt_Bearing_L", "Alt_BearingCover_L", "", gap=0.02)
    for i, a in enumerate(range(30, 360, 60)):
        p = Pl(60 * math.cos(math.radians(a)), 60 * math.sin(math.radians(a)), w_out)
        host = "Fork_BearingCap_L" if p.z > H + arm_cap_split else "Fork_Arm_L"
        F.screw(f"Scr_AltCover_L{i + 1}", "az", p, (-1, 0, 0), 5, 60, through=["Alt_BearingCover_L"], into=host, sink=5.5)
    F.screw("Scr_AltCupTail", "az", Mt.multVec(V(140.0, 0, 12.0)), (-1, 0, 0), 4, 16, through=["Alt_BearingCover_L"], into="Fork_Arm_L", sink=4.5, blind=False)
    A.cut("Fork_Arm_L", place(cyl((124.0, 0, 1.0), (124.0, 0, -9.0), 13.0), Mt))  # the encoder leads and the tube lead enter the hollow arm here; rev J: 20 mm (was 16); rev L (P5-ENV-7): 26 mm, so the 20 mm 24-contact connector pair passes it
    dn = Mt.multVec(V(1, 0, 0)) - Mt.multVec(V(0, 0, 0))                                        # down the arm
    Ms = frame(Pl(0, 0, w_back), (-1, 0, 0), dn)                                                # the stator is turned so that its cable block lies down the arm, at the slot
    ENC.add_stator(A, F, "Alt_Enc", Ms, "az", "Alt_BearingCover_L", note="on the fork; its cable runs down the tail of the cup into the left arm")
    ENC.gap_joint(A, "Alt_Enc")
    # rev K (Stage 4 P4-INT-41): the clip that ends the free (twisting) length of the tube lead is a part: a split nylon bush in the bore of the
    # stator boss, 8 mm long, 7.2 mm bore for the 7 mm sleeve, slotted toward the tail so that the lead turns out of the axis through it
    clip = tube((0, 0, w_back + 4.0), (0, 0, w_back + 12.0), 11.95, 3.6).cut(box(0.0, 13.0, -3.6, 3.6, w_back + 3.0, w_back + 13.0))
    A.add("Alt_TwistClip", place(clip, Mt), "az", "delrin", look="delrin_black", mass_g=3.0,
          std="Split bush PA6, 23.9 / 7.2 mm x 8 mm, slotted, pressed into the 24 mm bore of the encoder boss (machined or a cable P-clip of the same size)",
          note="rev K (P4-INT-41): ends the free length of the tube lead; grommet in the trunnion flange to this clip = 125.5 mm is a controlled "
               "dimension on the drawing (twist rate at the stops follows from it, R7.3)")
    A.joint("fitted", "Alt_TwistClip", "Alt_BearingCover_L", "pressed into the bore of the stator boss", gap=0.1)
    A.joint("clamped", "Alt_TwistClip", "Cbl_Tube_Twist", "holds the sleeve; the wires twist between here and the grommet", gap=0.5)
    A.joint("clamped", "Alt_TwistClip", "Cbl_Tube_Tail", "", gap=0.5)
    G.alt_cable_entry = dict(L=Mt.multVec(V(126.0, 0, -4.0)), R=P(222.0, -20.0, -4.0))
    G.alt_tail, G.alt_wback, G.alt_win = Mt, w_back, w_in


def az_drive(A, F, G, y0, z_azm, z_az0, z_az1):
    """Azimuth drive: wheel, disc and tube turn with the fork when the clutch is tight ('az'); worm, belt and motor stand on
    the tongue of the pier flange ('base').  Floor frame.  The housings themselves are made in gb16_mountcad."""
    A.asm = "Az_Drive"
    zp = z_az0 - PT                                          # the drive stands on the tongue of the pier flange, whose top is at z_az0
    zw = zp + WM
    M = frame((0, y0, zp), (0, 0, 1), (0, -1, 0))            # u toward the front (-y), v along +x, w up
    P = lambda u, v, w: M.multVec(V(u, v, w))
    D = lambda u, v, w: M.multVec(V(u, v, w)) - M.multVec(V(0, 0, 0))
    pl = lambda s: place(s, M)
    R_P = AZ_TEETH * MODULE / 2
    # tube through the bearing, disc and wheel
    zt0, zt1 = zw - 8.0, z_az1 - 0.3
    tb = lathe([(45, zt0), (55, zt0), (55, z_az1 - 5.0), (63, z_az1 - 5.0), (63, zt1), (45, zt1)], M=frame((0, y0, 0), (0, 0, 1)))
    A.add("Az_DriveTube", tb, "az", "alu", note="hard-anodised tube 110 x 10 mm through the bore of the azimuth bearing; the cables run up inside it")
    A.add("Az_TubeThrustWasher", tube((0, y0, z_az1 - 6.0), (0, y0, z_az1 - 5.0), 63.0, 55.2), "az", "ptfe", "bought", std="PTFE thrust washer 126 x 110.4 x 1 mm")
    A.joint("seated", "Az_DriveTube", "Az_TubeThrustWasher", "the tube hangs on its top flange")
    A.joint("seated", "Az_TubeThrustWasher", "Az_RotatingHousing", "")
    for i, (z0, z1) in enumerate(((z_azm + 15.0, z_azm + 25.0), (z_azm + 46.0, z_azm + 54.0))):
        A.add(f"Az_TubeBush_{i + 1}", tube((0, y0, z0), (0, y0, z1), 58.5, 55.0), "az", "bronze", "bought",
              std=f"Bronze bush 110 x 117 x {z1 - z0:g} mm, CuSn8, turned or wrapped")
        A.joint("pressed", f"Az_TubeBush_{i + 1}", "Az_RotatingHousing", "117 mm bore")
        A.joint("bearing", "Az_DriveTube", f"Az_TubeBush_{i + 1}", "110 mm journal")
    A.add("Az_WheelDisc", tube((0, y0, zt0 - 6.0), (0, y0, zt0), 126.0, 45.0), "az", "alu", note="6 mm disc that carries the worm wheel at the foot of the tube")
    for i in range(6):
        a = math.radians(60 * i)
        F.screw(f"Scr_AzDisc_{i + 1}", "az", (50.0 * math.cos(a), y0 + 50.0 * math.sin(a), zt0 - 6.0), (0, 0, 1), 5, 16, std="ISO 10642", through=["Az_WheelDisc"],
                into="Az_DriveTube")
    A.add("Az_WormWheel", tube((0, y0, zt0), (0, y0, zt0 + 16.0), R_P, 116.0), "az", "bronze",
          std="Worm wheel ring, module 1.5, 170 teeth, 255 mm pitch diameter, 16 mm face, tin bronze CuSn12, 232 mm bore", note="drawn as its pitch cylinder")
    for i in range(6):
        a = math.radians(30 + 60 * i)
        F.screw(f"Scr_AzWheel_{i + 1}", "az", (121.75 * math.cos(a), y0 + 121.75 * math.sin(a), zt0 - 6.0), (0, 0, 1), 5, 16, std="ISO 10642", through=["Az_WheelDisc"],
                into="Az_WormWheel")
    # clutch: a knob on the rotating housing pushes a bronze shoe against the tube
    zc = z_azm + 36.0
    A.cut("Az_RotatingHousing", cyl((0, y0 + 50, zc), (0, y0 + 119, zc), 9.0))
    shoe = cyl((0, y0 + 53, zc), (0, y0 + 67, zc), 8.9).cut(cyl((0, y0, zc - 20), (0, y0, zc + 20), 55.0))
    A.add("Az_ClutchShoe", shoe, "az", "bronze", note="tin bronze; its face is turned to the 110 mm of the tube; the ball end of the stud sits in a cone in its back")
    A.joint("seated", "Az_ClutchShoe", "Az_DriveTube", "friction face")
    A.joint("fitted", "Az_ClutchShoe", "Az_RotatingHousing", "slides in an 18 mm bore", gap=0.12)
    A.add("Az_ClutchNut", tube((0, y0 + 119, zc), (0, y0 + 142, zc), 8.0, 5.0), "az", "brass", std="Threaded bush M10, 16 mm outside, 23 mm long, lead-free brass CW724R or equal (rev L, P5-SAF-19) [HUMAN: supplier REACH / Prop 65 declaration]",
          fit=["Az_RotatingHousing"], fit_tool=cyl((0, y0 + 119, zc), (0, y0 + 143, zc), 8.0), note="pressed and bonded into the housing: the knob does not wear the aluminium")
    kn = fuse([cyl((0, 0, -99.0), (0, 0, 0), 5.0), place(knob(35.0, 24.0, 7, 4.0, 9.0, 23.5), frame((0, 0, 0), (0, 0, 1)))])
    A.add("Az_ClutchKnob", place(kn, frame((0, y0 + 166.0, zc), (0, 1, 0), (1, 0, 0))), "az", "alu", "bought", color=COPPER, look="copper_anod",
          std="Star knob 70 mm on an M10 x 100 stainless stud with a ball end", mass_g=290.0,
          note="stands 24 mm off the housing; rev L (D-030): working torque 31 N.m (rev K 25 N.m), set at end of line with a torque sensor U <= 0.5 % "
               "(production EOL); knob torque about 2.0 N.m [CALC drive sizing L]")
    A.joint("thread", "Az_ClutchKnob", "Az_ClutchNut", "M10", gap=0.02)
    A.joint("seated", "Az_ClutchKnob", "Az_ClutchShoe", "the stud pushes the shoe")
    # rev J (P3-STR-11): a second bronze shoe diametrically opposite, set once in the factory by a locked M10 set screw: the knob now clamps
    # the tube between two shoes (target >= 180 N/um, [ASSUME] until tested) instead of between one shoe and the two bushes
    A.cut("Az_RotatingHousing", cyl((0, y0 - 50, zc), (0, y0 - 119, zc), 9.0))
    shoe2 = cyl((0, y0 - 53, zc), (0, y0 - 67, zc), 8.9).cut(cyl((0, y0, zc - 20), (0, y0, zc + 20), 55.0))
    A.add("Az_ClutchShoe_2", shoe2, "az", "bronze", note="rev J (P3-STR-11): opposed fixed shoe, tin bronze, face turned to the 110 mm of the tube")
    A.joint("seated", "Az_ClutchShoe_2", "Az_DriveTube", "friction face")
    A.joint("fitted", "Az_ClutchShoe_2", "Az_RotatingHousing", "slides in an 18 mm bore", gap=0.12)
    A.add("Az_ClutchNut_2", cyl((0, y0 - 119, zc), (0, y0 - 142, zc), 8.0), "az", "brass", std="Threaded bush M10, 16 mm outside, 23 mm long, lead-free brass CW724R or equal (rev L, P5-SAF-19) [HUMAN: supplier REACH / Prop 65 declaration]",
          fit=["Az_RotatingHousing"], fit_tool=cyl((0, y0 - 119, zc), (0, y0 - 143, zc), 8.0), note="rev J (P3-STR-11): pressed and bonded into the housing")
    F.setscrew("Scr_AzClutchShoe_2", "az", (0, y0 - 67.0, zc), (0, 1, 0), 10, 75, into="Az_ClutchNut_2", std="ISO 4026", bears_on="Az_ClutchShoe_2",
               note="rev J (P3-STR-11): sets the opposed shoe in the factory; secured with thread-locking compound")
    # the drive unit on the tongue of the pier flange
    drive_unit(A, F, "Az_Drive", "base", M, A_AZ, "Pier_TopFlange", shaft_minus=AZ_SHAFT_MINUS, win0=WM - 15.5)
    A.joint("gear", "Az_WormWheel", "Az_Drive_Worm", "module 1.5 worm and wheel, 170 : 1", gap=0.05)
    outer = prism_xy(rect(100, -100.2, AZ_TONGUE + 2.2, 100.2), 0.5, 77.0, r=12.0)
    inner = prism_xy(rect(99, -98.2, AZ_TONGUE + 0.2, 98.2), -1, 74.0, r=10.0)
    cov = pl(outer.cut(inner)).cut(cyl((0, y0, zp - 20), (0, y0, zp + 100), 150.3))
    # rev J (P3-MNT-9): slot for the slow-motion shaft in the -v wall, open to the rim, so that the cover still lifts off
    cov = cov.cut(pl(cyl((A_AZ, -104, WM), (A_AZ, -94, WM), 7.5))).cut(pl(box(A_AZ - 7.5, A_AZ + 7.5, -104, -94, 0.0, WM)))
    A.add("Az_DriveCover", cov, "base", "alu", look="alu_black", note="folded and welded 1.5 mm 5052 aluminium cover, black anodised (rev J, P3-DET-11: was deep-drawn); "
          "its open side fits the fixed base and closes the window of the gear cavity; slot for the slow-motion shaft (rev J, P3-MNT-9)")
    for i, (u, v, d) in enumerate(((AZ_TONGUE + 2.2, 50, (-1, 0, 0)), (AZ_TONGUE + 2.2, -50, (-1, 0, 0)), (200, 100.2, (0, -1, 0)), (250, 100.2, (0, -1, 0)),
                                   (200, -100.2, (0, 1, 0)), (250, -100.2, (0, 1, 0)))):
        F.screw(f"Scr_AzDriveCover_{i + 1}", "base", P(u, v, 5.0), D(*d), 3, 8, std="ISO 7380-1", through=["Az_DriveCover"], into="Pier_TopFlange", gap=0.25)
    # rev J (P3-MNT-9): 60 mm azimuth slow-motion knob on the -v end of the worm shaft, outside the cover (as Alt_SlowMotionHandwheel)
    hk = knob(30.0, 24.0, 9, 2.0).cut(cyl((0, 0, -1), (0, 0, 24.5), 6.0))
    A.add("Az_SlowMotionHandwheel", place(hk, frame(P(A_AZ, -AZ_SHAFT_MINUS + 24.0, WM), D(0, -1, 0), D(1, 0, 0))), "base", "alu", color=COPPER, look="copper_anod",
          note=f"rev J (P3-MNT-9): 60 mm hand knob on the end of the azimuth worm shaft: one turn moves the fork {360.0 / AZ_TEETH:.2f} degrees "
               "(motor unpowered, clutch tight)")
    F.setscrew("Scr_AzHandwheel", "base", P(A_AZ, -AZ_SHAFT_MINUS + 12.0, WM + 6.0), D(0, 0, -1), 4, 10, into="Az_SlowMotionHandwheel", std="ISO 4027",
               bears_on="Az_Drive_Worm")
    # rev J (P3-FW-8a): fixed guard deck over the fixed base and the drive cover.  Everything that turns with the fork (housing, clutch knob,
    # controller box) has its underside at z_azm + 1; the deck top is at z_azm - 2, so no finger-size gap (< 4 mm) is left between the turning
    # parts and the fixed parts below them, wherever the fork stands.  2 mm 5052 sheet: a ring round the fixed base plus a tongue over the cover.
    T_DECK = 1.5                                           # rev M (INTERFACE_revM item 7, decisions P6-DEC-3 offset): 2.0 -> 1.5 mm sheet, top kept at zd1
    T_HEAD = 1.0                                           # recess of the flush stud head (rev J-L 1.5 in 2 mm sheet)
    R_COL = 150.0 + T_DECK                                 # collar outer radius (rev J-L 152.5: 2.5 mm wall)
    zd1 = z_azm - 2.0
    zd0 = zd1 - T_DECK
    zc0 = zp + 78.0                                        # foot of the collar: 1 mm above the top of the drive cover
    deck = fuse([cyl((0, y0, zd0), (0, y0, zd1), 176.0), box(-106.2, 106.2, y0 - 292.0, y0 - 95.0, zd0, zd1)])
    deck = deck.cut(cyl((0, y0, zd0 - 1), (0, y0, zd1 + 1), 150.0))
    deck = fuse([deck, tube((0, y0, zc0), (0, y0, zd1), R_COL, 150.0)])
    A.add("Az_GuardDeck", deck, "base", "alu", look="alu_black",
          note="rev J (P3-FW-8a): pinch guard, 5052 sheet with a collar round the fixed base (rev M: 1.5 mm sheet and 1.5 mm collar wall, was 2.0 / 2.5, "
               "mass offset of INTERFACE_revM item 7; top unchanged); its top is 3 mm under every turning part, "
               "so the azimuth pinch points (17-24 mm before) are closed to < 4 mm; comes off with the drive cover for service; rev L (P5-SAF-14): "
               "all exposed edges broken 0.5 mm min., outer edge of the deck hemmed")
    for k in range(6):
        aa = math.radians(30.0 + 60.0 * k)
        F.screw(f"Scr_AzGuardDeck_{k + 1}", "base", (R_COL * math.cos(aa), y0 + R_COL * math.sin(aa), (zc0 + zd0) / 2), (-math.cos(aa), -math.sin(aa), 0), 4, 10,
                std="ISO 7380-1", through=["Az_GuardDeck"], into="Az_FixedBase")
    for k, xx in enumerate((-70.0, 70.0)):
        A.add(f"Az_GuardDeckPost_{k + 1}", cyl((xx, y0 - 250.0, zp + 77.0), (xx, y0 - 250.0, zd0), 6.0), "base", "alu",
              note="rev J (P3-FW-8a): spacer under the tongue of the guard deck, standing on the drive cover")
        A.joint("seated", f"Az_GuardDeckPost_{k + 1}", "Az_DriveCover", "rests on the top of the cover")
        # flush self-clinching stud in the deck (nothing proud of its top, which turning parts pass 3 mm above); the post is a tapped spacer
        # turned onto it from below
        A.cut("Az_GuardDeck", fuse([cyl((xx, y0 - 250.0, zd1 - T_HEAD), (xx, y0 - 250.0, zd1 + 0.1), 3.6), cyl((xx, y0 - 250.0, zd0 - 0.1), (xx, y0 - 250.0, zd1), 2.0)]))
        A.cut(f"Az_GuardDeckPost_{k + 1}", cyl((xx, y0 - 250.0, zd0 - 10.0), (xx, y0 - 250.0, zd0 + 0.1), 2.0))
        stud = fuse([cyl((xx, y0 - 250.0, zd1 - T_HEAD), (xx, y0 - 250.0, zd1), 3.6), cyl((xx, y0 - 250.0, zd0 - 10.0), (xx, y0 - 250.0, zd1 - T_HEAD), 2.0)])
        A.add(f"Az_GuardDeckStud_{k + 1}", stud, "base", "stainless", "bought", look="steel", mass_g=2.0,
              std="Self-clinching flush-head stud M4 x 12, stainless, for 1.5 mm aluminium sheet (rev M; PEM FHS type or equal, min. sheet 1.5 mm to be confirmed) [HUMAN order code]",
              note="rev J (P3-FW-8a): flush with the top of the guard deck, so the turning parts keep their 3 mm over it (a button-head screw left 0.7 mm)")
        A.joint("pressed", f"Az_GuardDeckStud_{k + 1}", "Az_GuardDeck", "clinched into the sheet")
        A.joint("thread", f"Az_GuardDeckStud_{k + 1}", f"Az_GuardDeckPost_{k + 1}", "M4: the tapped spacer is turned onto the stud", gap=0.02)


# ------------------------------------------------------------------------------------------------------------
STOP_ALT = (-5.0, 95.0)       # rev J (P3-FW-9): altitude hard stops, degrees


def alt_stops(A, F, H, XI, beta=-150.0, r0=72.0, r1=92.0, half_dog=8.0, half_anvil=8.0, pad=3.0, G=None):
    """rev J (P3-FW-9): the fixed anvils of the altitude hard stops, on the inner face of each fork arm, below the axis.
    The dog on the trunnion flange (gb16_structure.add_trunnions) sits at floor angle beta + 90 - altitude; each anvil is placed so that
    the two meet at -5 and +95 degrees.  Floor frame, azimuth 0.
    rev L (D-029): ONE -5 deg anvil, on the right arm only, fitted after docking (Fork_DockAnvil_R): keyed in a radial keyway open to the
    front edge of the arm, a saddle on that edge, two captive M6 screws radially into wire thread inserts in the arm (P5-ENV-8); a
    normally-open microswitch Sw_AnvilPresent on the edge beside the saddle is closed by it (ANVIL_OK, dvp/stage5/revL/INTERFACE_revL.md).
    The left -5 deg anvil of rev K is deleted.  The +95 deg anvils stay on both arms.
    rev L (P5-SAF-9): a lower half-ring guard on each arm (Fork_StopGuard_L/R) closes the stop slot outside the dog path, with a port
    for the docking anvil on the right."""
    A.asm = "Fork"
    rm = (r0 + r1) / 2 + 1.0
    # angular half widths of dog (at its mid radius 79.5) and anvil; rev K (Stage 4 P4-INT-1): + 6.2 deg so that the contact WITH the two
    # 3 mm pads (dog and anvil) is at -5 / +95 deg: +1.39 deg corner contact, +4.80 deg the two pads (dvp/stage4/integration_checks R7.2)
    da = math.degrees(half_dog / 79.5 + half_anvil / rm) + 6.2
    out = {}
    # the front (+y) edge of the arm below the bearing head: the straight edge tangent to the 95 mm head (gb16_mountcad.build_mount)
    from gb16_mountcad import RAKE, DROP, FOOT_RISE, BEAM_W, HEAD_R
    P2a = (-RAKE + BEAM_W / 2, -(DROP - FOOT_RISE))
    a_t = math.atan2(P2a[1], P2a[0]) + math.acos(HEAD_R / math.hypot(*P2a))       # floor angle of the tangent point (-32.2 deg)
    ne = (math.cos(a_t), math.sin(a_t))                                             # outward normal of the edge; the edge is n.p = HEAD_R
    for k, alt in enumerate(STOP_ALT):
        phi_dog = beta + 90.0 - alt
        phi = phi_dog + (da if alt < 45 else -da)                    # the anvil lies just beyond the dog at the limit
        c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
        out[alt] = phi
        for sx, tg in ((1, "L"), (-1, "R")):
            Mf = frame((0, 0, H), (sx, 0, 0), (0, c, s))
            if k == 0 and tg == "L":
                continue                                             # rev L (D-029): no -5 deg anvil on the left arm
            if k == 0:
                # rev L (D-029): the docking anvil on the right arm.  Local frame Me: x along the edge normal (n.p), y down the edge (from the
                # tangent point), z along the axis into the arm.
                Me = frame((0, 0, H), (sx, 0, 0), (0, ne[0], ne[1]))
                s_c = HEAD_R * math.tan(a_t - math.radians(phi))      # where the centre line of the anvil crosses the edge (6.9 mm below the tangent point)
                nm = "Fork_DockAnvil_R"
                blk = place(box(r0, 97.5, -half_anvil, half_anvil, XI - 16.0, XI), Mf)                  # contact block in the slot, up to the saddle
                key = place(box(r0, 96.0, -4.0, 4.0, XI, XI + 3.0), Mf)                                  # 8 mm key in a radial keyway open to the edge
                sad = place(box(HEAD_R, HEAD_R + 8.0, s_c - 12.0, s_c + 14.0, XI - 16.0, XI + 28.0), Me)    # saddle on the edge of the arm
                A.add(nm, fuse([blk, key, sad]), "az", "steel", look="steel", fit=["Fork_Arm_R"],
                      note="rev L (D-029): the -5 deg altitude hard stop, fitted AFTER docking (docking checklist): keyed 3 mm into a radial keyway in the "
                           "inner face of the arm, open to its front edge; the saddle on the edge carries two captive M6 screws into wire thread inserts; "
                           "it closes the switch Sw_AnvilPresent (no altitude drive without it); 3 mm polyurethane 90 Shore A pad on its contact face; "
                           "rated >= 120 N.m on the axis (1.8 kN at 68 mm; dvp/stage5/safety OI-041 calc per anvil)")
                A.add("Pad_AltStop_R1", place(box(r0, r1, half_anvil, half_anvil + pad, XI - 16.0, XI), Mf), "az", "rubber", "soft",
                      std="Polyurethane pad 90 Shore A, 3 mm, bonded (contact face of the altitude stop anvil)", note="rev K (Stage 4 P4-INT-1): modelled")
                A.joint("bonded", "Pad_AltStop_R1", nm, "polyurethane adhesive")
                ins = V(0, -ne[0], -ne[1])
                for j, ax_ in enumerate((10.0, 22.0)):
                    at = Me.multVec(V(HEAD_R + 8.0, s_c, XI + ax_))
                    F.screw(f"Scr_DockAnvil_R{j + 1}", "az", at, ins, 6, 20, std="ISO 4762", through=[nm], into="Fork_Arm_R", insert=True, grade="12.9",
                            note="rev L (D-029, P5-ENV-8): captive in the saddle (retaining ring under the head); wire thread insert DIN 8140 in the arm")
                # the switch: normally open, closed by the end of the saddle (1.5 mm before the saddle seats)
                sw = place(box(HEAD_R, HEAD_R + 6.0, s_c + 15.5, s_c + 35.5, XI + 8.0, XI + 18.0), Me)
                A.add("Sw_AnvilPresent", sw, "az", "abs", "bought", look="delrin_black", mass_g=4.0,
                      std="Sealed subminiature snap-action switch, roller lever, 1 NO contact, IP67, 20 x 10 x 6 mm body [HUMAN part choice]",
                      note="rev L (D-029, INTERFACE_revL 1): ANVIL_OK; closed by the saddle of Fork_DockAnvil_R when it is fitted; two M2 screws "
                           "into the arm edge (not drawn)")
                A.joint("screwed", "Sw_AnvilPresent", "Fork_Arm_R", "two M2 screws, thread-locked (not drawn)", gap=0.05)
                A.joint("seated", "Sw_AnvilPresent", nm, "the saddle presses the roller lever (lever not drawn)", gap=1.6)
                # groove in the edge for the switch lead, and the hole into the hollow arm (grommet)
                A.cut("Fork_Arm_R", place(box(HEAD_R - 4.0, HEAD_R + 1.0, s_c + 30.0, s_c + 76.0, XI + 10.5, XI + 15.5), Me))
                A.cut("Fork_Arm_R", place(cyl((HEAD_R + 1.0, s_c + 73.0, XI + 13.0), (HEAD_R - 14.0, s_c + 73.0, XI + 13.0), 2.6), Me))
                if G is not None:
                    G.anvil_lead = [Me.multVec(V(HEAD_R + 3.0, s_c + 33.0, XI + 13.0)), Me.multVec(V(HEAD_R - 2.1, s_c + 38.0, XI + 13.0)),
                                    Me.multVec(V(HEAD_R - 2.1, s_c + 73.0, XI + 13.0)), Me.multVec(V(HEAD_R - 16.0, s_c + 73.0, XI + 13.0)),
                                    Me.multVec(V(HEAD_R - 16.0, 500.0, XI + 13.0))]
                    G.anvil_edge = dict(Me=Me, s_c=s_c, ne=ne)
                continue
            nm = f"Fork_AltStop_{tg}{k + 1}"
            A.add(nm, place(box(r0, r1, -half_anvil, half_anvil, XI - 16.0, XI + 3.0), Mf), "az", "steel", look="steel", fit=[f"Fork_Arm_{tg}"],
                  note=f"rev J (P3-FW-9): altitude hard stop at {alt:+.0f} deg: steel anvil keyed 3 mm into the inner face of the arm, 3 mm polyurethane "
                       f"90 Shore A pad on its contact face; rated >= 120 N.m on the axis (1.8 kN at 68 mm)")
            # rev K (P4-INT-1): the 3 mm polyurethane pad on the contact face (the face toward the dog), modelled as a soft part
            yp = (-half_anvil - pad, -half_anvil) if (alt < 45) == (sx > 0) else (half_anvil, half_anvil + pad)
            A.add(f"Pad_AltStop_{tg}{k + 1}", place(box(r0, r1, yp[0], yp[1], XI - 16.0, XI), Mf), "az", "rubber", "soft",
                  std="Polyurethane pad 90 Shore A, 3 mm, bonded (contact face of the altitude stop anvil)", note="rev K (Stage 4 P4-INT-1): modelled")
            A.joint("bonded", f"Pad_AltStop_{tg}{k + 1}", nm, "polyurethane adhesive")
            for j, r_ in enumerate((77.0, 87.0)):
                F.screw(f"Scr_AltStop_{tg}{k + 1}{j + 1}", "az", (sx * (XI - 16.0), r_ * c, H + r_ * s), (sx, 0, 0), 6, 30, through=[nm], into=f"Fork_Arm_{tg}",
                        sink=6.0, grade="12.9")
    # rev L (P5-SAF-9): lower half-ring guard on each arm.  A 2 mm band r 94-96 across the slot (x from XI - 27 to the arm face), a 2 mm lip
    # at its open end reaching in to r 80 (2 mm outside the 78 mm flange rim; 2 mm beside the dog face at XI - 23), three tabs screwed to the
    # face of the arm.  Lower half only (floor angles -25 to -185 deg), so the trunnion lifts out upward.  On the right a port with 1 mm all round
    # the docking anvil.  Own geometry: the proposal's flat annulus r 110-125 on the arm face would not close the slot (the slot opens radially
    # at r 78-95), see dvp/stage5/revL/cad/README.md.
    a0, a1 = -185.0, -25.0
    sector = lambda r_out, x0, x1: prism_yz([(0.0, H)] + [(r_out * math.cos(math.radians(a)), H + r_out * math.sin(math.radians(a)))
                                                          for a in [a0 + (a1 - a0) * i / 32 for i in range(33)]], x0, x1)
    for sx, tg in ((1, "L"), (-1, "R")):
        xin = XI - 27.0
        band = sector(96.0, xin, XI).cut(sector(94.0, xin - 1, XI + 1))
        lip = sector(94.5, xin, xin + 2.0).cut(sector(80.0, xin - 1, xin + 3.0))
        tabs = []
        for at in (-60.0, -105.0, -150.0):
            tabs.append(prism_yz([(0.0, H)] + [(104.0 * math.cos(math.radians(a)), H + 104.0 * math.sin(math.radians(a))) for a in (at - 6.0, at - 2.0, at + 2.0, at + 6.0)],
                                 XI - 2.0, XI).cut(cyl((XI - 3, 0, H), (XI + 1, 0, H), 95.5)))
        g = fuse([band, lip] + tabs)
        if sx < 0:
            g = mirror_x(g)
            g = g.cut(_grown(A.get("Fork_DockAnvil_R").shape, 1.0))                   # the port: 1 mm all round the docking anvil
        A.add(f"Fork_StopGuard_{tg}", g, "az", "alu", look="alu_black",
              note="rev L (P5-SAF-9): lower half-ring guard of the altitude stop slot, 2 mm 5052, edges broken; band r 94-96 across the slot, lip to r 80; "
                   "2 mm from the flange rim and from the dog; lower half only (lift-out is upward)" + ("; port for the docking anvil" if sx < 0 else ""))
        for j, at in enumerate((-60.0, -105.0, -150.0)):
            r_ = 100.0
            F.screw(f"Scr_StopGuard_{tg}{j + 1}", "az", (sx * (XI - 2.0), r_ * math.cos(math.radians(at)), H + r_ * math.sin(math.radians(at))), (sx, 0, 0), 4, 10,
                    std="ISO 7380-1", through=[f"Fork_StopGuard_{tg}"], into=f"Fork_Arm_{tg}", insert=True)
    # rev M (P6-DEC-1): 1.5 mm pad on the bare inner face of the LEFT arm under the stop-dog path (where the rev K -5 deg anvil was):
    # dog-to-arm shear gap 4.0 -> 2.5 mm; r 68-92, floor angles -160..-35 (clear of the +95 deg anvil and the guard tabs)
    # (code from dvp/stage6/decisions/pinch/guard_variants.py, variant padL)
    po = [(92.0 * math.cos(math.radians(a)), H + 92.0 * math.sin(math.radians(a))) for a in [-160.0 + 125.0 * i / 24 for i in range(25)]]
    pi_ = [(68.0 * math.cos(math.radians(a)), H + 68.0 * math.sin(math.radians(a))) for a in [-35.0 - 125.0 * i / 24 for i in range(25)]]
    A.add("Fork_DogPathPad_L", prism_yz(po + pi_, XI - 1.5, XI), "az", "alu", look="alu_black",
          note="rev M (P6-DEC-1): 1.5 mm 5052 pad bonded to the inner face of the left arm under the stop-dog path; dog gap 4.0 -> 2.5 mm")
    A.joint("bonded", "Fork_DogPathPad_L", "Fork_Arm_L", "structural adhesive")
    return out


def _grown(shape, d):
    """The shape grown by about d mm all round (its bounding solids moved by +-d along the three axes and fused): a clearance tool."""
    parts = [shape]
    for v in ((d, 0, 0), (-d, 0, 0), (0, d, 0), (0, -d, 0), (0, 0, d), (0, 0, -d)):
        q = shape.copy()
        q.translate(V(*v))
        parts.append(q)
    return fuse(parts)
