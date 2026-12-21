"""
gb16_encoders.py -- the axis encoders, drawn 1 : 1 from the maker's dimension drawing.

Chosen part, the same on both axes:

    Celera Motion (Zettlex) IncOder Midi Ultra, INC-3H-100-201001-BIS3-AFL42.1.6-5-S
    inductive absolute angle encoder, 100 mm, screw-mount stator and screw-mount rotor, 20 bit, BiSS-C,
    5 V supply, low-profile sealed outlet (AFL42) with 1.6 m of leads; IP67, rated for condensing humidity

Dimensions from the IncOder Midi Ultra product guide, section 4.1 (format INC-3H), size 100:

    stator and rotor outside diameter   100.00 h7
    stator bore 50.80 H7, rotor bore 50.00 H7
    stator 9.80 thick, rotor 5.60 thick, air gap 1.10 +- 0.10, 16.5 over all
    mounting lip round the bore, out to 60.80 diameter: the body is recessed from the sensing face by 4.80 (stator)
    and 2.50 (rotor), so the lip is 5.00 and 3.10 thick and the screw heads lie inside the recess
    4 holes 2.80 for M2.5 cap screws, equally spaced on a 55.50 pitch circle, the first one 30 degrees from the zero
    position (dimension E of the drawing): seen on the back of the stator, toward the cable outlet for the stator and
    away from it for the rotor (the rotor is drawn in hidden lines, as seen through the stator)
    2 holes 3.20 for 3 mm dowels on the same circle: one on the zero position, one opposite
    cable outlet on the back of the stator, a quarter turn from the zero position: a block 22 x 8 x 4 with its middle
    11 mm in from the outside diameter; the leads (AFL42: single PTFE-covered wires, no sheath) leave it along the axis,
    away from the rotor, and may be bent to a radius of 10 mm

The maker publishes no CAD model of this format in the 100 mm size (its download list holds the plain rotor and the
external-mount stator only), and the drawing in the guide is not to scale.  The one thing the drawing leaves open is the
hand of the rotor's hole pattern.  The seats here are therefore tapped for both hands (eight M2.5 holes, four used),
so the part fits whichever it is; it is to be confirmed on the first article or from a model asked of the maker.

Local frame of one encoder: z along the axis; the stator's back (its mounting face) at z = 0, its sensing face at
z = 9.80; the rotor's sensing face at z = 10.90 and its back (mounting face) at z = 16.50.
"""
import math

from gb16_lib import V, box, cyl, tube, place, rot_z

OD, BORE_S, BORE_R, LIP_D, PCD = 100.0, 50.80, 50.00, 60.80, 55.50
T_S, T_R, GAP = 9.80, 5.60, 1.10
LIP_S, LIP_R = 5.00, 3.10
STACK = T_S + GAP + T_R                         # 16.5
# angles in the encoder frame (seen from the rotor side); the zero position is at 90 degrees, the cable outlet at 0
SCREW_ANGLES = (60.0, 150.0, 240.0, 330.0)      # stator: 30 degrees from the zero position, toward the outlet
ROTOR_SCREW_ANGLES = (30.0, 120.0, 210.0, 300.0)   # rotor: 30 degrees from the zero position, the other way
DOWEL_ANGLES = (90.0, 270.0)                    # on the zero position and opposite
CABLE_ANGLE = 0.0                               # the cable block, a quarter turn from the zero position
LEAD_BEND = 10.0                                # smallest bending radius of the leads, fixed
ORDER_CODE = "INC-3H-100-201001-BIS3-AFL42.1.6-5-S"
STD = ("Celera Motion (Zettlex) IncOder Midi Ultra " + ORDER_CODE + ": inductive absolute angle encoder, 100 mm, 20 bit, BiSS-C, 5 V, "
       "sealed low-profile outlet with 1.6 m of leads, IP67")


def _holes(shape, z0, z1, angles):
    for a in angles:
        x, y = PCD / 2 * math.cos(math.radians(a)), PCD / 2 * math.sin(math.radians(a))
        shape = shape.cut(cyl((x, y, z0 - 1), (x, y, z1 + 1), 1.40))
    for a in DOWEL_ANGLES:
        x, y = PCD / 2 * math.cos(math.radians(a)), PCD / 2 * math.sin(math.radians(a))
        shape = shape.cut(cyl((x, y, z0 - 1), (x, y, z1 + 1), 1.60))
    return shape


def stator_shape():
    """Stator in the encoder frame: back at z = 0, sensing face at z = 9.80; cable block on the back."""
    s = tube((0, 0, 0), (0, 0, T_S), OD / 2, LIP_D / 2).fuse(tube((0, 0, 0), (0, 0, LIP_S), LIP_D / 2 + 0.01, BORE_S / 2))
    try:
        s = s.removeSplitter()
    except Exception:
        pass
    s = _holes(s, 0.0, LIP_S, SCREW_ANGLES)
    blk = place(box(OD / 2 - 11.0 - 4.0, OD / 2 - 11.0 + 4.0, -11.0, 11.0, -4.0, 0.0), rot_z(CABLE_ANGLE))
    return s, blk


def rotor_shape():
    """Rotor in the encoder frame: sensing face at z = 10.90, back at z = 16.50."""
    z0, z1 = T_S + GAP, STACK
    r = tube((0, 0, z0), (0, 0, z1), OD / 2, LIP_D / 2).fuse(tube((0, 0, z1 - LIP_R), (0, 0, z1), LIP_D / 2 + 0.01, BORE_R / 2))
    try:
        r = r.removeSplitter()
    except Exception:
        pass
    return _holes(r, z1 - LIP_R, z1, ROTOR_SCREW_ANGLES)


def hole_points(M, z, angles):
    """Points on the 55.5 mm pitch circle at height z of the encoder frame, placed by M."""
    return [M.multVec(V(PCD / 2 * math.cos(math.radians(a)), PCD / 2 * math.sin(math.radians(a)), z)) for a in angles]


def add_stator(A, F, pre, M, grp, seat, note=""):
    """Add the stator of one encoder.  M places the encoder frame; seat is the part it is screwed to.
    The screws go in from the sensing side, as the maker shows: their heads lie inside the recess of the lip."""
    s, blk = stator_shape()
    A.add(f"{pre}_Stator", place(s, M), grp, "alu", "bought", look="alu_black_matte", std=STD, unit=f"{pre} encoder", mass_g=117.0, note=note)
    A.add(f"{pre}_CableBlock", place(blk, M), grp, "abs", "bought", look="delrin_black", unit=f"{pre} encoder", mass_g=6.0,
          std="sealed cable outlet of the encoder (part of it)")
    A.joint("bought", f"{pre}_CableBlock", f"{pre}_Stator", "")
    zdir = M.multVec(V(0, 0, 1)) - M.multVec(V(0, 0, 0))
    for i, p in enumerate(hole_points(M, LIP_S, SCREW_ANGLES)):
        F.screw(f"Scr_{pre}_Stator_{i + 1}", grp, p, zdir * -1.0, 2.5, 10, through=[f"{pre}_Stator"], into=seat, hole=2.8)
    for p in hole_points(M, 0.0, ROTOR_SCREW_ANGLES):                     # tapped for the other hand of the pattern as well
        A.cut(seat, cyl(p + zdir * -6.0, p + zdir * 0.1, 1.025))
    for i, p in enumerate(hole_points(M, 0.0, DOWEL_ANGLES)):
        F.dowel(f"Dowel_{pre}_Stator_{i + 1}", grp, p + zdir * -5.0, p + zdir * 5.0, 3, press=[seat], note="sets the zero position of the stator")
        A.joint("fitted", f"Dowel_{pre}_Stator_{i + 1}", f"{pre}_Stator", "3 mm pin in the 3.2 mm hole of the encoder, as its maker specifies", gap=0.12)


def add_rotor(A, F, pre, M, grp, seat, note=""):
    """Add the rotor of one encoder (same encoder frame as its stator)."""
    A.add(f"{pre}_Rotor", place(rotor_shape(), M), grp, "alu", "bought", look="alu_black_matte", unit=f"{pre} encoder", mass_g=70.0,
          std="rotor of the encoder (passive: no cable)", note=note)
    zdir = M.multVec(V(0, 0, 1)) - M.multVec(V(0, 0, 0))
    for i, p in enumerate(hole_points(M, STACK - LIP_R, ROTOR_SCREW_ANGLES)):
        F.screw(f"Scr_{pre}_Rotor_{i + 1}", grp, p, zdir, 2.5, 8, through=[f"{pre}_Rotor"], into=seat, hole=2.8)
    for p in hole_points(M, STACK, SCREW_ANGLES):                         # tapped for the other hand of the pattern as well
        A.cut(seat, cyl(p + zdir * -0.1, p + zdir * 6.0, 1.025))
    for i, p in enumerate(hole_points(M, STACK, DOWEL_ANGLES)):
        F.dowel(f"Dowel_{pre}_Rotor_{i + 1}", grp, p + zdir * -3.0, p + zdir * 5.0, 3, press=[seat], note="sets the zero position of the rotor")
        A.joint("fitted", f"Dowel_{pre}_Rotor_{i + 1}", f"{pre}_Rotor", "3 mm pin in the 3.2 mm hole of the encoder, as its maker specifies", gap=0.12)


def gap_joint(A, pre):
    A.joint("bearing", f"{pre}_Rotor", f"{pre}_Stator", "air gap 1.10 mm, to be held within 0.10 mm; no contact", gap=GAP + 0.02)
