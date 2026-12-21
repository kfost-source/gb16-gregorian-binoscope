"""
gb16_harness.py -- the wiring of the tube, and the mains supply on the pier.

Tube (telescope frame, z along the optical axes, the two tubes side by side along x):

  tube_internal   a junction box on the rear of the bulkhead, below the bridge box, and from it the leads to the four
                  fans, to a temperature sensor on the back of each primary mirror, and to a film heater on the back of
                  each secondary mirror.  A heater lead runs along the wall of housing and tube, clear of the light,
                  and reaches the secondary as two thin wires on the rear edge of one spider vane, in its shadow.
  tube_trunk      the lead from the mount.  It comes along the altitude axis, through the encoder hub and the hollow
                  left trunnion, so nothing hangs between fork and tube.  Where it crosses the axis it is 24 (rev K; rev J 22, rev H 8) single
                  wires laid loose in a sleeve: they twist 45 degrees either way over about 150 mm as the tube tilts.
                  A slanting hole takes it through trunnion flange, shell and saddle; inside it lies in a duct on the wall.

  bridge_branches rev K: fine-stage and eyepiece-strap leads from the junction box, strap jacks, six structure temperature sensors.

Pier (floor frame):

  supply          the 24 V mains adaptor on a bracket on the fixed part of the lifting column, its 24 V lead up to the
                  inlet under the pier flange, its mains lead down to the floor.
  column_control  rev K: the control box of the lifting column, its motor and hand-switch leads; rev M (P6-DEC-2): its 24 V lead from the
                  load-priority switch at the adaptor bracket and the COLUMN_INHIBIT lead (rev K-L: its own mains lead).

The leads are soft parts: they show the route and the room they need.  They are left out of the interference check of
the solid parts and measured on their own (the lead check of gb16_run.py): none may pass through a solid part.  The junction
box, the duct, the sensors, the heaters, the plugs, the adaptor and its bracket are solid parts and are checked.
"""
import math

from gb16_lib import V, box, cyl, fuse, place, rot_z, tube
from gb16_controls import cable, INLET_U, INLET_V
from gb16_structure import XA, RH, WALL, ZBB, ZBF, ZH1, FAN, FAN_Y, FAN_T
from gb16_curved import R1, BLANK, EDGE_T, R2, Z2, M2_DIA, M2_T
import gb16_encoders as ENC

JB = (-56.0, 56.0, -200.0, -140.0)            # the junction box on the rear of the bulkhead: x0, x1, y0, y1
ZR = ZBB - 6.0                                # where the leads lie on the rear of the bulkhead
HEATER_ANGLE, VANE_ANGLE = -60.0, -45.0       # the heater lead runs along the wall at -60 degrees and crosses on the vane at -45
SUPPLY_STD = ("Industrial-grade mains adaptor 24 V 8.3 A (199 W) min., 100 to 264 V AC, potted, sealed to IP67, no fan, class II, -40 to +70 C, UL 62368-1, "
              "with published FIT data (rev M, P6-DEC-3 / D-033: industrial adaptor, 500 FIT [EST]) [HUMAN part choice, H-034 / H-P6-2]; envelope and mass of the "
              "rev L basis kept (Mean Well OWA-200U-24 / OWA-200E-24, 195 x 68 x 39.5 mm) [ASSUME]")


def _soft(A, name, shape, grp, std, to, gaps, note=""):
    A.add(name, shape, grp, "cable", "soft", std=std, note=note)          # rev K (Stage 4 P4-INT-70): copper-cored cable density
    for other, g in zip(to, gaps):
        A.joint("clamped", name, other, "", gap=g)


def _polar(r, a, z):
    return (XA + r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)


# ---------------------------------------------------------------------------------------------------------------- inside the tube
def tube_internal(A, F, G):
    A.asm = "Tube_Wiring"
    x0, x1, y0, y1 = JB
    A.add("Tube_JunctionBox", box(x0, x1, y0, y1, ZBB - 31.0, ZBB), "fixed", "alu", "bought", look="alu_black", mass_g=190.0,
          std="Die-cast aluminium box 112 x 60 x 31 mm, black (Hammond 1590BBK), with a terminal board for 8 + 20 wires and sealed cable entries",
          note="on the rear of the bulkhead under the bridge box: the lead from the mount ends here, and the leads to fans, sensors and heaters start")
    for i, x in enumerate((-40.0, 40.0)):
        F.screw(f"Scr_TubeJunction_{i + 1}", "fixed", (x, (y0 + y1) / 2, ZBB - 31.0), (0, 0, 1), 4, 40, through=["Tube_JunctionBox"], into="Housing_Bulkhead",
                note="through the floor of the box")

    # ---- fans (two on each side): the lower one direct, the upper one round the end of the bridge box.  Each lead enters its fan through the side of
    # the frame, 14 mm from a corner: the corners themselves hold the fan screws
    fy, fh = FAN_Y, FAN / 2
    _soft(A, "Cbl_Fan_Lower", cable([(x1, -182.0, ZBB - 16.0), (100.0, -206.0, ZR), (188.0, -206.0, ZR), (XA - fh - 3.0, -fy - fh + 14.0, ZR),
                                    (XA - fh + 2.5, -fy - fh + 14.0, ZBB - 12.0)], 1.5), "fixedL",
          "Fan lead 2 x 0.25 mm2; rev M (P6-CX-5): ends at the fan frame in a keyed 4-pin inline plug pair (IP67) to the fan's own lead, so the user can "
          "swap a fan (plug pair not drawn: BOM line, mass in the allowance)", ["Tube_JunctionBox", "Fan_Frame_2"], [1.0, 3.0])
    ring = [_polar(209.0, a, ZR) for a in (-62.0, -45.0, -25.0, 0.0, 25.0, 45.0, 62.0)]
    _soft(A, "Cbl_Fan_Upper", cable([(x1, -190.0, ZBB - 16.0), (100.0, -214.0, ZR), (290.0, -214.0, ZR)] + ring +
                                    [(300.0, 204.0, ZR), (XA + 26.0, fy + fh + 3.0, ZR), (XA + 26.0, fy + fh - 2.5, ZBB - 12.0)], 1.5), "fixedL",
          "Fan lead 2 x 0.25 mm2, clipped to the rear of the bulkhead round the end of the bridge box; rev M (P6-CX-5): ends at the fan frame in a keyed "
          "4-pin inline plug pair (IP67) to the fan's own lead (plug pair not drawn: BOM line, mass in the allowance)", ["Tube_JunctionBox", "Fan_Frame_1"], [1.0, 3.0])

    # ---- a temperature sensor on the back of each primary mirror
    ZB = (BLANK / 2) ** 2 / (2 * R1) - EDGE_T                            # back of the primary
    sx, sy = 305.0, -140.0
    A.add("Tube_MirrorSensor", box(sx - 5.0, sx + 5.0, sy - 6.0, sy + 6.0, ZB - 5.0, ZB), "fixedL", "abs", "bought", look="delrin_black", mass_g=3.0,
          std="Digital temperature sensor DS18B20 in a flat potted housing 10 x 12 x 5 mm with 0.5 m lead (one-wire bus)",
          note="bonded to the back of the primary with thermal adhesive, between the support pads: tells the firmware the mirror temperature for the fans")
    A.joint("bonded", "Tube_MirrorSensor", "M1_Mirror", "thermally conductive silicone")
    A.cut("Housing_Bulkhead", cyl((sx, sy, ZBB - 1.0), (sx, sy, ZBF + 1.0), 2.5), "fixedL")
    _soft(A, "Cbl_MirrorSensor", cable([(sx, sy, ZB - 5.0), (sx, sy, ZR), (300.0, -210.0, ZR), (100.0, -210.0, ZR), (x1, -186.0, ZBB - 16.0)], 1.5), "fixedL",
          "Sensor lead 3 x 0.14 mm2, through a 5 mm hole with a grommet in the bulkhead", ["Tube_MirrorSensor", "Tube_JunctionBox"], [0.5, 1.0])

    # ---- a film heater on the back of each secondary mirror
    r_g = M2_DIA / 2
    ZB2 = Z2 - r_g * r_g / (2 * R2) + M2_T                               # back of the secondary
    z_cb0, z_cb1 = ZB2 + 2.5, ZB2 + 10.5
    zv0 = z_cb1 + 16.0 + 5.0 + 1.0                                       # rear edge of the spider vanes
    A.add("M2_Heater", tube((XA, 0, ZB2), (XA, 0, ZB2 + 0.25), 25.0, 6.0), "fixedL", "abs", "bought", color=(0.75, 0.45, 0.1), mass_g=2.0,
          std="Polyimide film heater, annular 50 / 12 mm, self-adhesive, 72 ohm (2 W at 12 V; rev J, P3-DET-2 / P3-ELE-1, was 28.8 ohm 5 W, round), "
              "with 0.3 m leads: made to order [EST resistance, HUMAN part choice]",
          note="on the back of the secondary, inside the ring of its three pads; switched by the firmware against dew")
    A.joint("bonded", "M2_Heater", "M2_Mirror", "its own adhesive")
    # rev J (P3-ELE-1): closed-loop dew control needs the temperature of the secondary itself: a DS18B20 in its 3 x 3 mm package (MSOP-8) on a
    # 0.1 mm polyimide tail, bonded to the glass in the 12 mm hole of the heater, on the one-wire bus (J11 pin 7) with the heater lead
    A.add("M2_Sensor", box(XA - 1.5, XA + 1.5, -1.5, 1.5, ZB2, ZB2 + 1.1), "fixedL", "abs", "bought", look="delrin_black", mass_g=0.5,
          std="Digital temperature sensor DS18B20 (Analog Devices / Maxim), 8-pin uSOP 3 x 3 x 1.1 mm, on a 0.1 mm polyimide tail with 3 leads "
              "[HUMAN part choice: package; the electronics workstream specifies the DS18B20 on the bus]",
          note="rev J (P3-ELE-1): in the hole of the annular heater, bonded to the back of the secondary with thermally conductive silicone; "
               "the tail runs over the heater to the lead; 1.4 mm clear of the back plate of the cell")
    A.joint("bonded", "M2_Sensor", "M2_Mirror", "thermally conductive silicone")
    hx, hy, _ = _polar(50.0, VANE_ANGLE, 0)
    A.cut("M2_CellBack", cyl((hx, hy, z_cb0 - 1.0), (hx, hy, z_cb1 + 1.0), 2.0))           # rev J: 4 mm, heater and sensor leads
    ha = HEATER_ANGLE
    bh = _polar(226.0, ha, 0)
    A.cut("Housing_Bulkhead", cyl((bh[0], bh[1], ZBB - 1.0), (bh[0], bh[1], ZBF + 1.0), 2.0), "fixedL")
    rw, rt = RH - WALL - 2.5, 220.0 - 1.7                                # on the wall of the housing, and on the wall of the carbon tube
    pts = [(x1, -170.0, ZBB - 16.0), (100.0, -218.0, ZR), (300.0, -218.0, ZR), (bh[0], bh[1], ZR), (bh[0], bh[1], ZBF + 6.0), _polar(rw, ha, ZBF + 16.0),
           _polar(rw, ha, ZH1 - 34.0), _polar(rt, ha, ZH1 - 18.0), _polar(rt, ha, zv0 - 5.0), _polar(rt, ha + 6.0, zv0 - 5.0), _polar(rt, VANE_ANGLE - 3.0, zv0 - 5.0),
           _polar(rt, VANE_ANGLE - 2.2, zv0 - 1.4), _polar(208.5, VANE_ANGLE, zv0 - 1.4)]
    # it comes in from the wall of the housing to the radius of the tube 8 mm before the front plate, whose opening is 441 mm, and stays behind the
    # rear edge of the vanes and of their end blocks all the way
    # rev K (Stage 4 P4-INT-43e): the sheath ends at vertex 10, before the last turns onto the vane; from there on five enamelled wires (as on the vane)
    _soft(A, "Cbl_Heater_Wall", cable(pts[:10], 1.2), "fixedL",
          "Heater and M2 sensor lead, 2 x 0.25 + 3 x 0.14 mm2 (rev J): through a 4 mm hole with a grommet in the bulkhead, then on the wall of housing and tube "
          "under adhesive clips; rev K (P4-INT-43e): the sheath ends 5 mm behind the vanes, the last turns are the bare enamelled wires",
          ["Tube_JunctionBox", "Housing_Shell"], [1.0, 3.0], note="outside the light: the mirror is 203 mm in radius, the lead lies at 218 mm and more")
    _soft(A, "Cbl_Heater_Wires", cable(pts[9:], 0.65), "fixedL",
          "Five enamelled copper wires 0.45 mm (heater pair, sensor 3.3 V, data and 0 V) from the end of the sheath to the rear edge of the vane, bonded to the tube wall "
          "(rev K, P4-INT-43e: bend radius needed 2.7 mm, was 14.4 mm for the sheathed lead)", ["Cbl_Heater_Wall"], [0.5])
    # on the vane the lead is two enamelled wires side by side on the rear edge (the edge toward the primary): 0.9 mm wide on a 1.2 mm vane,
    # so they lie in its shadow and add nothing to the obstruction.  (A strip on the face of the vane was tried first: the ray check of the
    # Blender model showed it stopping light.)
    # rev J (P3-ELE-1): five wires now (heater pair and the three of the M2 sensor), laid two wide and three deep: still 0.9 mm wide
    strip = place(box(XA + 46.0, XA + 208.5, -0.45, 0.45, zv0 - 1.35, zv0), rot_z(VANE_ANGLE, (XA, 0, 0)))
    _soft(A, "Cbl_Heater_Vane", strip, "fixedL", "Five enamelled copper wires 0.45 mm (heater pair, sensor 3.3 V, data and 0 V), bonded two wide and three deep "
          "to the rear edge of one spider vane", ["Spider_Vane_4", "Cbl_Heater_Wires"], [0.1, 2.5],
          note="0.9 mm wide on the 1.2 mm vane and behind it as the light comes: no added obstruction (rev J: 1.35 mm deep, was 0.5)")
    p46 = _polar(46.0, VANE_ANGLE, 0)
    p25 = _polar(25.0, VANE_ANGLE, 0)
    A.cut("M2_LowECap", cyl((p46[0], p46[1], z_cb1 + 8.0), (p46[0], p46[1], z_cb1 + 14.0), 2.0))     # rev J: lead through the cap (grommet)
    _soft(A, "Cbl_Heater_M2", cable([(p46[0], p46[1], zv0 - 0.3), (p46[0], p46[1], z_cb1 + 3.0), (hx, hy, z_cb1 + 1.0), (hx, hy, ZB2 + 1.2), (p25[0], p25[1], ZB2 + 1.2)], 1.0),
          "fixedL", "Heater and sensor lead 5 x 0.14 mm2 (rev J): down past the tilt stage and through a 4 mm hole in the back plate of the cell",
          ["Cbl_Heater_Vane", "M2_Heater"],
          [2.5, 1.5])


def tube_trunk(A, F, G, y_cg, z_cg, XO):
    """The lead from the mount: along the altitude axis through hub and trunnion, then inside to the junction box."""
    A.asm = "Tube_Wiring"
    from gb16_drives import ALT_ENC_SEAT
    xs = XA + RH                                             # outside of the shell at the trunnion
    w_end = ALT_ENC_SEAT + ENC.STACK + 8.0                   # where the lead leaves the axis inside the encoder cup, measured from the face of the arm
    # the way through: hub of the encoder rotor, bore of the trunnion, then a hole slanting rearward through flange, shell and saddle
    A.cut("Alt_EncoderHub", cyl((XO - 5.0, y_cg, z_cg), (XO + 22.0, y_cg, z_cg), 7.0))
    p0, p1 = V(xs + 9.0, y_cg, z_cg), V(xs - 18.0, y_cg, z_cg - 27.0)
    dh = p0 - p1
    dh.normalize()
    hole = cyl(p0 + dh * 5.0, p1, 5.5)                      # rev J: 11 mm (was 10); begun 5 mm early, so that the lead has room to turn into it from the axis
    hole = hole.fuse(cyl(p1, p1 - dh * 2.0, 5.5))            # rev L: 2 mm longer inside (the trunk touched the saddle by 0.6 mm3 after the trunnion moved)
    for nm in ("Trunnion_Flange", "Housing_Shell", "Trunnion_Saddle"):
        A.cut(nm, hole)
    _soft(A, "Cbl_Tube_Twist", cable([(XO + w_end, y_cg, z_cg), (xs + 14.0, y_cg, z_cg), p0, p1], 3.5), "fixed",
          "Lead of the tube where it crosses the altitude axis: 24 single wires 0.25 mm2 with ETFE insulation (rev K, P4-INT-49: 24, one per contact of the "
          "tube connector, no shared returns; rev L one 24-contact pair, P5-ENV-7, rev K three M8 pairs; rev J 22, rev H 8), laid loose in a 7 mm braided sleeve (bundle 5.7 mm), held by a grommet in the trunnion "
          "flange and by the clip Alt_TwistClip in the encoder cup (rev K, P4-INT-41)", ["Trunnion_Flange"], [2.5],
          note=f"between grommet and clip the wires run {XO + w_end - xs - 9.0:.0f} mm straight along the axis and twist 45 degrees either way as the tube goes "
               "from the horizon to the zenith; single wires in a loose sleeve take this without strain")
    xw = xs - WALL - 12.0 - 4.6                              # 4.6 mm inside the saddle (rev J: was 4, for the 7 mm trunk)
    xd = XA + math.sqrt((RH - WALL) ** 2 - (abs(y_cg) + 6.0) ** 2) - 0.4          # the duct lies against the shell
    z_d1, z_d0 = z_cg - 80.0, ZBF + 12.0
    duct = box(xd - 8.8, xd, y_cg - 6.0, y_cg + 6.0, z_d0, z_d1).cut(box(xd - 10.0, xd - 1.2, y_cg - 4.8, y_cg + 4.8, z_d0 - 1.0, z_d1 + 1.0))
    A.add("Tube_CableDuct", duct, "fixed", "abs", look="flat_black", std="Cable duct 12 x 9 mm, black ABS, self-adhesive, 216 mm long",
          note="on the wall of the housing from the trunnion saddle to the bulkhead; matt black, outside the light")
    A.joint("bonded", "Tube_CableDuct", "Housing_Shell", "acrylic foam tape", gap=0.8)
    xh = XA + 226.0                                          # the hole in the bulkhead, 11 mm inside its edge
    A.cut("Housing_Bulkhead", cyl((xh, y_cg, ZBB - 1.0), (xh, y_cg, ZBF + 1.0), 5.5))       # rev J: 11 mm (was 9) for the larger trunk
    rear = [_polar(231.0, a, ZR) for a in (-3.0, -25.0, -45.0, -62.0)]
    pts = [p1, V(xw, y_cg, z_cg - 37.0), V(xw, y_cg, z_cg - 76.0), V(xd - 5.0, y_cg, z_cg - 90.0), V(xd - 5.0, y_cg, ZBF + 16.0), V(xh, y_cg, ZBF + 4.0),
           V(xh, y_cg, ZR)] + rear + [(300.0, -222.0, ZR), (66.0, -222.0, ZR), (JB[1] - 6.0, JB[2], ZBB - 16.0)]
    _soft(A, "Cbl_Tube_Trunk", cable(pts, 3.5), "fixed",
          "Lead of the tube (rev K, Stage 4 P4-INT-43a): the 24 single ETFE wires 0.25 mm2 of the twist continued in the 7 mm braided sleeve to the junction box, "
          "no splice at the trunnion grommet (rev J: 25 x 0.14 mm2 screened PUR joined at the grommet; bend radius needed 42 -> 6 mm); unscreened from here: "
          "fine-stage phases beside the one-wire bus, EMC check open (R10); in the duct along the wall, through an 11 mm hole with a grommet in the bulkhead, "
          "round its rear to the junction box, from which the fine-stage and eyepiece-strap leads continue (rev K: drawn, bridge_branches)",
          ["Tube_CableDuct", "Tube_JunctionBox", "Cbl_Tube_Twist"], [4.5, 1.5, 0.5])


# ---------------------------------------------------------------------------------------------------------------- mains supply on the pier
def supply(A, F, G, y0, z_top0, phi=-30.0):
    """Floor frame.  phi: where on the outer column the adaptor sits, as an angle from +x (the legs are at -90, 30 and 150)."""
    A.asm = "Supply"
    M = rot_z(phi, (0, y0, 0))
    pl = lambda s: place(s, M)
    P = lambda x, y, z: M.multVec(V(x, y0 + y, z))
    D = lambda x, y, z: M.multVec(V(x, y, z)) - M.multVec(V(0, 0, 0))
    RC = 104.0                                               # outer column
    z0, z1 = 250.0, 461.0
    br = box(RC + 3.0, RC + 9.0, y0 - 38.0, y0 + 38.0, z0, z1)
    for zb in (z0 + 12.0, z1 - 36.0):
        br = br.fuse(box(RC - 10.0, RC + 3.0, y0 - 30.0, y0 + 30.0, zb, zb + 24.0))
    br = br.cut(cyl((0, y0, z0 - 1.0), (0, y0, z1 + 1.0), RC + 0.01))
    A.add("Pwr_SupplyBracket", pl(br), "base", "alu", look="alu_black",
          note="6 mm plate with two saddle blocks milled to the 208 mm column; carries the mains adaptor on the fixed part of the lifting column")
    for i, zb in enumerate((z0 + 24.0, z1 - 24.0)):
        F.screw(f"Scr_SupplyBracket_{i + 1}", "base", P(RC + 9.0, 0.0, zb), D(-1, 0, 0), 5, 20, std="ISO 10642", through=["Pwr_SupplyBracket"],
                into="Pier_LiftColumn_Outer", note="flush, under the adaptor; into the wall of the outer column")
    xa = RC + 9.0
    zs0, zs1 = z0 + 8.0, z0 + 203.0                         # the adaptor is 195 mm long
    body = fuse([box(xa, xa + 39.5, y0 - 34.0, y0 + 34.0, zs0 + 12.0, zs1 - 12.0), box(xa, xa + 3.0, y0 - 34.0, y0 + 34.0, zs0, zs1)])
    A.add("Pwr_Supply", pl(body), "base", "abs", "bought", look="alu_black_matte", mass_g=1320.0, std=SUPPLY_STD,
          note="a finished, safety-approved unit: everything on the telescope side of it is 24 V; envelope from the maker's data sheet, "
               "with its two 3 mm lugs (holes 4.5 mm, 185 x 58 mm apart, on opposite corners); rev M (R11 box finding, D-R11-5): fitted at the factory "
               "to the column bracket, not packed in carton C; rev M (D-036): the only mains cord of the instrument, its 24 V output feeds the column too, "
               "through Pwr_ColumnPriority")
    for i, (yy, zz) in enumerate(((-29.0, zs0 + 5.0), (29.0, zs1 - 5.0))):
        F.screw(f"Scr_Supply_{i + 1}", "base", P(xa + 3.0, yy, zz), D(-1, 0, 0), 4, 10, std="ISO 7380-1", through=["Pwr_Supply"], into="Pwr_SupplyBracket",
                blind=False, note="through the two lugs of the adaptor")
    # the 24 V lead: up outside the accessory tray to the inlet under the pier flange, with a loop for the travel of the column
    xi, yi = INLET_V, y0 - INLET_U
    plug = fuse([cyl((xi, yi, z_top0 - 17.5), (xi, yi, z_top0 - 31.5), 7.5), cyl((xi, yi, z_top0 - 31.5), (xi, yi, z_top0 - 71.5), 9.5)])
    A.add("Pwr_Plug", plug, "base", "brass", "bought", look="alu_black_matte", mass_g=45.0,
          std="M12 power connector, T-coded, 4 poles, female, straight, screw terminals, for cable 6 to 8 mm, 63 V 12 A "
              "(Phoenix Contact SACC-M12FST-4CON-PG 9-M, order no. 1418052), fitted to the lead of the adaptor in place of its own plug",
          note="pins 1 and 4 +24 V, pins 2 and 3 0 V")
    A.joint("thread", "Pwr_Plug", "Pwr_Inlet", "M12 screw lock", gap=0.6)
    top = P(xa + 20.0, 0.0, zs1 - 12.0)
    pts24 = [top, top + V(0, 0, 40.0),                     # rev K (Stage 4 P4-INT-43c): 40 (rev J 22): exit bend radius 45 mm
             P(RC + 85.0, -60.0, z1 + 30.0), V(xi + 34.0, yi + 26.0, z_top0 - 190.0), V(xi + 10.0, yi + 4.0, z_top0 - 120.0),
             V(xi, yi, z_top0 - 71.5)]
    # rev J (P3-FW-10): the lead is cut to 0.75 m and run as a coiled (spiral) PUR lead between the adaptor and the inlet, so its service loop is
    # defined.  The model is drawn at the axis height H = 1500 mm, 116 mm above the lowest column (axis 1384 .. 1784 mm, 400 mm stroke; rev L, P5-SAF-10c: was 124 / 1376):
    # the run is also worked out at the lowest and the highest column, where it must span and how far it hangs
    plen = lambda q: sum((q[i + 1] - q[i]).Length for i in range(len(q) - 1))

    def at(dz):
        q2 = [V(q.x, q.y, q.z) for q in pts24]
        for q in q2[3:]:
            q.z += dz
        return q2
    lo, hi = at(-116.0), at(284.0)                     # rev L (P5-SAF-10c): the flange lands on the collar at dz -116
    G.supply_lead = dict(length_m=0.75, path_drawn_mm=round(plen(pts24), 1), path_low_mm=round(plen(lo), 1), path_high_mm=round(plen(hi), 1),
                         straight_low_mm=round((lo[-1] - lo[0]).Length, 1), straight_high_mm=round((hi[-1] - hi[0]).Length, 1), bend_r_min_mm=72.0)
    _soft(A, "Cbl_Supply24V", cable(pts24, 3.6), "base",
          "24 V lead of the adaptor, 4 x 1.3 mm2, cut to 0.75 m (rev J, P3-FW-10; was 1 m loose): coiled PUR spiral section between the adaptor and the inlet, "
          "bend radius 72 mm or more; takes the 400 mm travel of the column (checked at both column heights)",
          ["Pwr_Supply", "Pwr_Plug"], [1.0, 1.0])
    bot = P(xa + 20.0, 0.0, zs0 + 12.0)
    _soft(A, "Cbl_Mains", cable([bot, bot + V(0, 0, -20.0), P(RC + 75.0, 0.0, 150.0), P(RC + 150.0, 0.0, 40.0), P(RC + 260.0, 0.0, 6.0), P(RC + 1310.0, 0.0, 6.0)], 3.6), "base",
          "Mains lead of the adaptor, 1.5 m, with moulded plug (plug not drawn): down to the floor and away between two legs; rev K (Stage 4 P4-INT-71): drawn "
          "over its whole 1.5 m length (rev J drew a 0.6 m stub); rev L (P5-SAF-19): PVC-free cord (TPE or PUR sheath) [HUMAN: supplier declaration]", ["Pwr_Supply"], [1.0])


# ---------------------------------------------------------------------------------------------------------------- rev K: the branches of the junction box
def bridge_branches(A, F, G):
    """rev K (Stage 4 P4-INT-22, P4-INT-48 / OI-043, P4-FW-3).  Telescope frame, nominal eye spacing (the car / foc groups are drawn where they are at
    65 mm).  Called after tube_internal and before the balance is taken.
      * the fine-stage lead: J17 + J18 (two motors, two home switches, 12 wires) from the junction box past the rear of the bridge box to a clip on the
        lower rib of the optics back plate, then (moving with the right carriage) to the two actuators; the home-switch pairs run with the motor leads
        (60 mm tails, not drawn);
      * the eyepiece heater-strap leads: a 3.5 mm panel jack on the top wall of the bridge box beside each eyepiece and a lead from the strap to it
        with a loop for the 11 mm half travel of the eye spacing and the 10.5 mm of focus (wiring jack -> junction box inside the bridge box: not drawn);
      * six structure temperature sensors on the one-wire bus: bulkhead, front ring, left shell, right shell (P3-TUB-3) and the top and bottom of the
        left shell (P4-FW-3, T_Y for the D-027 gradient terms).  Positions [ASSUME] until the structure workstream fixes them [HUMAN]; their leads
        (about 4 m of 3 x 0.14 mm2) are not drawn: their mass is carried by Tube_HarnessAllowance [EST]."""
    A.asm = "Tube_Wiring"
    x0, x1, y0, y1 = JB
    # ---- fine stage (right carriage only)
    clip = box(-46.0, -34.0, -59.5, -56.0, -232.0, -224.0)
    A.add("Tube_StageLeadClip", clip, "fixed", "abs", "bought", look="delrin_black", mass_g=2.0,
          std="Adhesive cable-tie mount 12 x 8 mm with a 2.5 mm tie, PA66 black", note="rev K (P4-INT-48): strain relief of the fine-stage lead where it leaves the fixed structure")
    A.joint("bonded", "Tube_StageLeadClip", "Optics_BackPlate_Rib_Bottom", "its own acrylic foam pad", gap=0.1)
    _soft(A, "Cbl_FineStage", cable([(-40.0, y1, ZBB - 16.0), (-40.0, y1 + 22.0, ZBB - 16.0), (-40.0, -78.0, -140.0), (-40.0, -76.0, -212.0),
                                     (-40.0, -62.0, -228.0)], 2.5), "fixed",
          "Fine-stage lead (rev K, P4-INT-48): 12 single wires 0.25 mm2 ETFE in a 5 mm braided sleeve (J17 + J18 via plugs B and C: two bipolar motors, two "
          "2-wire home switches) from the junction box past the rear of the bridge box to the clip on the lower rib of the back plate",
          ["Tube_JunctionBox", "Tube_StageLeadClip"], [1.0, 1.0])
    _soft(A, "Cbl_FineStage_Y", cable([(-40.0, -62.0, -228.0), (-40.0, -84.0, -228.0), (-31.0, -86.0, -245.0), (-31.0, -77.5, -245.0)], 2.5), "carR",
          "Fine-stage lead, moving part (rev K, P4-INT-48): from the clip to the y actuator and its home switch, with a 40 mm loop for the 11 mm travel "
          "of the carriage (the loop is drawn at the nominal eye spacing)", ["Cbl_FineStage", "Stage_Actuator_Y_R"], [1.0, 1.0])
    _soft(A, "Cbl_FineStage_X", cable([(-31.0, -86.0, -245.0), (-31.0, -88.0, -264.0), (-104.0, -88.0, -264.0), (-104.0, 7.0, -264.0), (-104.0, 7.0, -245.0),
                                       (-99.0, 7.0, -245.0)], 1.8), "carR",
          "Fine-stage lead to the x actuator and its home switch (rev K, P4-INT-48): 6 wires in a 3.6 mm sleeve, branching from the y lead, round under "
          "the two actuators", ["Cbl_FineStage_Y", "Stage_Actuator_X_R"], [1.0, 1.0])
    # ---- eyepiece heater straps (left drawn; the right is the mirror image)
    xj, zj = 110.0, -190.0                                   # clear of the shutter leaf (x <= 96 mm at 76 mm eye spacing)
    jack = fuse([cyl((xj, 40.0, zj), (xj, 50.0, zj), 4.0), cyl((xj, 50.0, zj), (xj, 54.0, zj), 6.0)])      # the top wall of the box is at y = 50 here
    A.cut("Bridge_Box", cyl((xj, 36.0, zj), (xj, 51.0, zj), 4.05), "fixedL")
    A.add("Tube_StrapJack", jack, "fixedL", "steel", "bought", look="steel", mass_g=5.0,
          std="3.5 mm panel jack, 2 poles, metal, IP54 or better, M8 nut [HUMAN part choice]: eyepiece heater strap (J16 pins 1-2 left, 3-4 right)",
          note="rev K (Stage 4 P4-INT-22): on the top wall of the bridge box beside the eyepiece; wired to the junction box inside the bridge box (not drawn)")
    A.joint("clamped", "Tube_StrapJack", "Bridge_Box", "its nut", gap=0.1)
    _soft(A, "Cbl_EyepieceStrap", cable([(57.5, 126.0, -240.0), (66.0, 126.0, -240.0), (85.0, 105.0, -215.0), (xj, 88.0, -195.0), (xj, 64.0, zj),
                                         (xj, 54.0, zj)], 1.5), "foc",
          "Lead of the eyepiece heater strap (rev K, P4-INT-22): 2 x 0.25 mm2, PVC, 3 mm, 0.3 m, with a 3.5 mm plug; loop of >= 43 mm for the eye-spacing "
          "and focus travel (drawn at the nominal eye spacing and focus)", ["Eyepiece_HeaterStrap", "Tube_StrapJack"], [1.0, 1.0])
    # ---- structure temperature sensors (DS18B20 in the flat 10 x 12 x 5 mm housing of Tube_MirrorSensor)
    sstd = "Digital temperature sensor DS18B20 in a flat potted housing 10 x 12 x 5 mm with lead (one-wire bus), bonded with thermally conductive silicone"
    sens = (("Bulkhead", box(20.0, 30.0, -135.0, -123.0, ZBB - 5.0, ZBB), "Housing_Bulkhead", "on the rear of the bulkhead above the junction box (P3-TUB-3)"),
            ("FrontRing", box(229.0, 241.0, 237.2, 242.2, 1110.0, 1120.0), "Tube_FrontRing", "on top of the left front ring, on its 237 mm land (P3-TUB-3)"),
            ("ShellLeft", box(466.6, 471.6, -6.0, 6.0, 380.0, 390.0), "Housing_Shell", "inside the left shell, outer side (P3-TUB-3, T_X)"),
            ("ShellRight", box(-471.6, -466.6, -6.0, 6.0, 380.0, 390.0), "Housing_Shell", "inside the right shell, outer side (P3-TUB-3, T_X)"),
            ("ShellTop", box(229.0, 241.0, 231.5, 236.5, 250.0, 260.0), "Housing_Shell", "inside the top of the left shell (P4-FW-3, T_Y)"),
            ("ShellBottom", box(229.0, 241.0, -236.5, -231.5, 250.0, 260.0), "Housing_Shell", "inside the bottom of the left shell (P4-FW-3, T_Y)"))
    for nm, sh, host, where in sens:
        A.add(f"Tube_StructSensor_{nm}", sh, "fixed", "abs", "bought", look="delrin_black", mass_g=3.0, std=sstd,
              note=f"rev K (P4-INT-48 / P4-FW-3): {where}; position [ASSUME] until the structure workstream fixes it [HUMAN]")
        A.joint("bonded", f"Tube_StructSensor_{nm}", host if A.has(host) else host + "_L", "thermally conductive silicone", gap=0.6)
    A.add("Tube_HarnessAllowance", box(-5.0, 5.0, -205.0, -195.0, 245.0, 255.0), "fixed", "none", "soft", mass_g=50.0,
          note="rev K (P4-INT-71): mass of the six structure-sensor leads, about 4 m of 3 x 0.14 mm2 at 12 g/m [EST], not drawn; placed near their mean position")
    A.joint("seated", "Tube_HarnessAllowance", "Housing_Shell", "stands for leads clipped to the shell", gap=25.0)


# ---------------------------------------------------------------------------------------------------------------- rev K: the control box of the lifting column
def column_control(A, F, G, y0, z_top0, phi=-150.0):
    """rev K (Stage 4 P4-INT-48 / P4-INT-71).  Floor frame.  The control box of the bought lifting column, its 24 V lead from the mains adaptor through the
    load-priority switch (rev M, D-036 / P6-DEC-2: one mains cord; rev K-L: its own mains lead, a second mains plug), its motor lead to the column and the
    lead of the hand switch (Pier_LiftControl).  The box sits on the outer column opposite the mains adaptor (the legs are at -90, 30 and 150 degrees).
    Envelope and mass [HUMAN: column maker's data].
    rev M (P6-DEC-2, dvp/stage6/revM/INTERFACE_revM.md item 3): Pwr_ColumnPriority, the fixed-side load-priority switch, on an ear of the adaptor bracket
    beside the adaptor; Cbl_Column24V from it round the column to the box; Cbl_ColumnInhibit (COLUMN_INHIBIT on slip-ring 2 A ring no. 9, the first
    spare ring, with 0 V from 10 A ring no. 2 at the terminal strip) from the terminal strip under the azimuth drive cover, through a grommeted 5.2 mm
    hole in the flange tongue, clipped along the coiled 24 V lead of the adaptor, to the switch."""
    A.asm = "Supply"
    M = rot_z(phi, (0, y0, 0))
    P = lambda x, y, z: M.multVec(V(x, y0 + y, z))
    RC = 104.0
    A.add("Pier_ColumnControlBox", place(box(RC + 1.0, RC + 61.0, y0 - 55.0, y0 + 55.0, 270.0, 470.0), M), "base", "abs", "bought", look="alu_black_matte",
          unit="Lift control", mass_g=1200.0,
          std="Control box of the lifting column, 200 x 110 x 60 mm, 24 V in (24 V controller of the column maker, current limit <= 5.0 A, hold-to-run, "
              "inhibit input), motor and hand-switch out (part of the bought column set) [HUMAN H-037 / H-P6-1: envelope, mass; ASSUME 1.2 kg as rev L]",
          note="rev K (P4-INT-48): was not modelled; strapped to the outer column with two stainless band clamps (not drawn); rev M (P6-DEC-2, D-036): "
               "24 V controller fed from the instrument's adaptor through Pwr_ColumnPriority (was a mains controller with its own cord)")
    A.joint("screwed", "Pier_ColumnControlBox", "Pier_LiftColumn_Outer", "two band clamps round the column", gap=1.5)
    # ---- rev M (P6-DEC-2): load-priority switch on an ear of the adaptor bracket (adaptor at phi -30, gb16_harness.supply)
    Ms = rot_z(-30.0, (0, y0, 0))
    Ps = lambda x, y, z: Ms.multVec(V(x, y0 + y, z))
    ear = box(RC + 3.0, RC + 9.0, y0 + 38.0, y0 + 84.0, 300.0, 400.0)
    A.add("Pwr_SupplyBracketEar", place(ear, Ms), "base", "alu", look="alu_black",
          note="rev M (P6-DEC-2): 6 mm ear welded to the side of Pwr_SupplyBracket (beside the adaptor); carries the load-priority switch")
    A.joint("welded", "Pwr_SupplyBracketEar", "Pwr_SupplyBracket", "fillet weld along the edge of the bracket plate")
    A.add("Pwr_ColumnPriority", place(box(RC + 9.0, RC + 34.0, y0 + 41.0, y0 + 81.0, 310.0, 370.0), Ms), "base", "abs", "bought", look="alu_black_matte",
          mass_g=80.0,
          std="Load-priority switch 24 V, 60 x 40 x 25 mm, IP65: current sense on the instrument branch, MOSFET in the column branch; the column branch closes "
              "only while the instrument draws <= 2.5 A and COLUMN_INHIBIT is released; adaptor <= 2.5 + 5.0 A (9.5 % margin) [EST size, mass, USD 20-60; HUMAN part]",
          note="rev M (P6-DEC-2, D-036; INTERFACE_revM item 3): the adaptor's 24 V output passes through it (short tails inside, not drawn); "
               "Cbl_Column24V to the column box, Cbl_ColumnInhibit from the slip-ring stator lead")
    A.joint("screwed", "Pwr_ColumnPriority", "Pwr_SupplyBracketEar", "two M4 screws through its lugs (not drawn)", gap=0.05)
    sw_bot = Ps(RC + 21.0, 60.0, 310.0)
    pts = [sw_bot + V(0, 0, 0.5), Ps(RC + 21.0, 60.0, 262.0)]
    a0 = math.degrees(math.atan2((Ms.multVec(V(RC + 21.0, y0 + 60.0, 0)) - V(0, y0, 0)).y, (Ms.multVec(V(RC + 21.0, y0 + 60.0, 0)) - V(0, y0, 0)).x))
    a1 = 360.0 + phi                                           # round the +y side (clear of the adaptor), past the legs at 30 and 150 deg, below the box
    for k in range(1, 12):
        a_ = math.radians(a0 + (a1 - a0) * k / 12.0)
        pts.append(V(136.0 * math.cos(a_), y0 + 136.0 * math.sin(a_), 262.0))
    pts += [P(RC + 30.0, 0.0, 262.0), P(RC + 30.0, 0.0, 270.5)]
    _soft(A, "Cbl_Column24V", cable(pts, 2.0), "base",
          "24 V lead of the column controller, 2 x 1.0 mm2, TPE, about 0.6 m (rev M, P6-DEC-2): from the load-priority switch round the column, between the hub "
          "collar and the control box, clipped to the column", ["Pwr_ColumnPriority", "Pier_ColumnControlBox"], [1.0, 1.0])
    # COLUMN_INHIBIT: terminal strip -> hole in the flange tongue -> along the coiled 24 V lead -> switch
    z_az0 = z_top0 + 20.0
    xh, yh = 88.0, y0 - 212.0                                  # inside the azimuth drive cover, between the terminal strip and the 24 V inlet
    A.cut("Pier_TopFlange", cyl((xh, yh, z_top0 - 1.0), (xh, yh, z_az0 + 1.0), 2.6))
    xi, yi = INLET_V, y0 - INLET_U
    ipts = [V(89.0, y0 - 198.5, z_az0 + 8.0), V(xh, yh, z_az0 + 8.0), V(xh, yh, z_top0 - 12.0), V(xh, yi + 12.0, z_top0 - 60.0),
            V(xi + 18.0, yi + 8.0, z_top0 - 120.0), V(xi + 42.0, yi + 30.0, z_top0 - 190.0), Ps(RC + 93.0, -56.0, 461.0 + 30.0),
            Ps(RC + 71.0, 0.0, 470.0), Ps(RC + 71.0, 60.0, 420.0), Ps(RC + 21.0, 60.0, 375.0), Ps(RC + 21.0, 60.0, 370.5)]
    # drawn as two solids of one lead: the part carried by the pier flange (moves with the column) and the coiled part along the 24 V lead
    # down to the switch on the fixed column bracket (the docking/azimuth sweep moves the first with the pier, as the flange)
    _soft(A, "Cbl_ColumnInhibit", cable(ipts[:4], 1.6), "base",
          "COLUMN_INHIBIT lead, 2 x 0.14 mm2 PUR, 3.2 mm (rev M, P6-DEC-2): slip-ring 2 A ring no. 9 (first spare ring; INTERFACE_revM item 3) and 0 V from the "
          "terminal strip, through a 5.2 mm grommeted hole in the flange tongue, clipped along the coiled 24 V lead (same service loop for the 400 mm column "
          "travel) to the load-priority switch; board pin none at rev M (GB16_COLUMN_INHIBIT_PIN -1, OI-072). Drawn in two pieces: this one goes with the "
          "pier flange; Cbl_ColumnInhibit_Coil is the coiled rest (one lead, one BOM item)",
          ["Az_JunctionBlock", "Pier_TopFlange"], [1.5, 3.0])
    _soft(A, "Cbl_ColumnInhibit_Coil", cable(ipts[3:], 1.6), "base",
          "COLUMN_INHIBIT lead, coiled section beside the coiled 24 V lead down to the load-priority switch (same lead as Cbl_ColumnInhibit; rev M, P6-DEC-2)",
          ["Cbl_ColumnInhibit", "Pwr_ColumnPriority"], [0.5, 1.0])
    top = P(RC + 30.0, 0.0, 470.0)
    _soft(A, "Cbl_ColumnMotor", cable([top, top + V(0, 0, 10.0), P(RC, 0.0, 490.0)], 2.8), "base",
          "Motor lead of the lifting column, from the control box to the column (part of the column set; cable exit on the outer column [ASSUME])",
          ["Pier_ColumnControlBox", "Pier_LiftColumn_Outer"], [1.0, 1.0])
    arc = []
    for a in range(90, 180, 15):
        ra = math.radians(a)
        arc.append(V(117.0 * math.cos(ra), y0 + 117.0 * math.sin(ra), 360.0))
    _soft(A, "Cbl_LiftHandSwitch", cable([V(0.0, y0 + 117.0, 378.0), V(0.0, y0 + 117.0, 360.0)] + arc[1:] + [P(RC + 30.0, -70.0, 360.0), P(RC + 30.0, -70.0, 380.0),
                                          P(RC + 30.0, -55.0, 380.0)], 2.0), "base",
          "Lead of the column hand switch (Pier_LiftControl) to the control box, 4 cores, 4 mm (part of the column set), clipped round the outer column",
          ["Pier_LiftControl", "Pier_ColumnControlBox"], [1.0, 1.0])
