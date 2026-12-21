"""
gb16_controls.py -- what the control system adds to the mount.

On the azimuth axis (az_axis):
  A standpipe, fixed to the pier flange, comes up through the drive tube into the cross-beam.  On its top sits the rotor
  of the azimuth encoder; the stator, with its cable, is on the floor of the beam, so no encoder signal has to cross the
  axis.  A slip-ring capsule hangs in the standpipe: its flanged body is fixed (pier side), its rotating stub is turned by
  a pin under the hatch of the beam (fork side).  The fixed leads go down the standpipe into a pot in the pier flange and
  forward through a bore in the flange to the space under the azimuth drive cover, where the azimuth motor and the 24 V
  inlet are.  So only the supply and the four leads of the azimuth motor cross the axis, and the fork can be pushed
  round by hand without limit.

Under the cross-beam (enclosure):
  The controller: a flanged die-cast aluminium box (Hammond 1550Z124F, IP68), lid down, on a gasket; the cables pass
  from the box straight up into the beam through a port inside the gasket.  The board comes from the board description
  written by electronics/gb16_controller.py.

Cable passages and the main cable runs (cables).  The runs are drawn as soft parts: they show the route and the room
they need.  They are left out of the interference check of the solid parts, and measured on their own: no lead may share
volume with a solid part except the part it ends in (the lead check of gb16_run.py).
"""
import json
import math
import FreeCAD as App
import os

from gb16_lib import (V, box, cyl, tube, sphere, prism_xy, rect, lathe, frame, place, fuse, compound, mirror_x, shift)
import gb16_encoders as ENC

AZ_TONGUE = 282.0
BORE_X = 62.0                 # the cable bore in the pier flange runs forward at this distance to the side of the axis
EXIT_U = 266.0                # where it comes up inside the azimuth drive cover, measured forward from the axis
INLET_U, INLET_V = 235.0, 80.0
BOX_X = 290.0                 # middle of the controller box along the cross-beam
PORT = -92.0                  # the cable port, measured from the middle of the box
SEAT_T = 18.0                 # thickness of the seat under the azimuth stator: its slot takes the cable block (4 mm) and the turn of the leads (11 mm)
SLIP_STD = ("Slip-ring capsule Moog SRA-73587-A: 4 circuits of 10 A and 24 of 2 A, gold contacts, 22.1 mm body, 44.5 mm flange, "
            "610 mm leads at both ends")
BOARD_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "electronics", "out", "GB16_Controller_P1_board.json")


def cable(pts, r):
    """A cable as a string of cylinders with round joints."""
    pts = [p if isinstance(p, V) else V(float(p[0]), float(p[1]), float(p[2])) for p in pts]
    parts = [cyl(a, b, r) for a, b in zip(pts, pts[1:])] + [sphere(p, r) for p in pts[1:-1]]
    return fuse(parts)


def ring_xy(r, n, y0, start=0.0):
    return [(r * math.cos(math.radians(start + 360.0 * k / n)), y0 + r * math.sin(math.radians(start + 360.0 * k / n))) for k in range(n)]


# ---------------------------------------------------------------------------------------------------------------- azimuth axis
def az_axis(A, F, G, y0, z_az0, z_xb0, z_xb1):
    A.asm = "Az_Axis"
    PZ = shift((0, y0, 0))
    z_top0 = z_az0 - 20.0
    from gb16_mountcad import BEAM_T                         # rev K: D-028 beam wall 6 mm (rev J 8)
    zf = z_xb0 + BEAM_T                                      # floor of the beam, inside
    zr = zf + SEAT_T + ENC.STACK                             # back of the encoder rotor: seat face of the hub
    z_sh, zt = zr + 3.5, zr + 9.5                            # inner shoulder and top of the hub
    z_sp1 = z_sh - 0.5                                       # top of the standpipe; a 0.5 mm shim above it
    zb = z_az0 - 10.0                                        # cable bore: in the middle of the 20 mm flange

    # ---- fixed side: bore in the pier flange, pot, standpipe
    bore = cyl((BORE_X, y0 - AZ_TONGUE - 1.0, zb), (BORE_X, y0 - 25.0, zb), 6.0)
    A.cut("Pier_TopFlange", bore)
    A.cut("Pier_TopFlange", cyl((BORE_X, y0 - EXIT_U, zb), (BORE_X, y0 - EXIT_U, z_az0 + 1.0), 6.0))
    A.add("Pier_BorePlug", cyl((BORE_X, y0 - AZ_TONGUE, zb), (BORE_X, y0 - AZ_TONGUE + 10.0, zb), 7.0), "base", "steel", "bought", look="steel",
          std="Socket pipe plug DIN 906 - M14 x 1.5, with thread sealant", mass_g=10.0, fit=["Pier_TopFlange"],
          note="closes the front end of the cable bore, which is drilled from the end of the tongue")
    pot = lathe([(0, z_top0 + 2.0), (79.7, z_top0 + 2.0), (79.7, z_az0), (108.0, z_az0), (108.0, z_az0 + 3.0), (74.0, z_az0 + 3.0), (74.0, z_top0 + 6.0),
                 (0, z_top0 + 6.0)], M=PZ).cut(bore)
    A.add("Az_CablePot", pot, "base", "alu", note="turned pot in the 160 mm bore of the pier flange: the leads of the slip ring turn here from the "
          "standpipe into the bore of the flange; it closes the top of the lifting column and keeps the grease of the gear away from the cables")
    A.joint("seated", "Az_CablePot", "Pier_TopFlange", "its rim lies on the flange")
    sp = lathe([(13.0, z_az0 + 3.0), (108.0, z_az0 + 3.0), (108.0, z_az0 + 8.0), (20.0, z_az0 + 8.0), (20.0, z_sp1), (13.0, z_sp1)], M=PZ)
    A.add("Az_Standpipe", sp, "base", "alu", note="6061 tube 40 x 7 mm welded into a 5 mm disc, then turned: it stands still inside the drive tube and "
          "carries the rotor of the azimuth encoder and the slip ring; 26 mm bore for the leads")
    for i, (x, y) in enumerate(ring_xy(100.0, 4, y0)):
        F.screw(f"Scr_AzStandpipe_{i + 1}", "base", (x, y, z_az0 + 8.0), (0, 0, -1), 5, 16, std="ISO 10642", through=["Az_Standpipe", "Az_CablePot"],
                into="Pier_TopFlange")

    # ---- fork side: seat and stator of the encoder on the floor of the beam
    A.cut("Fork_CrossBeam", cyl((0, y0, z_xb1 - 9.0), (0, y0, z_xb1 + 1.0), 54.0))                      # hatch in the top wall
    seat = lathe([(23.0, zf - 4.0), (29.9, zf - 4.0), (29.9, zf), (52.0, zf), (52.0, zf + SEAT_T), (23.0, zf + SEAT_T)], M=PZ)
    seat = seat.cut(box(33.5, 53.0, y0 - 12.5, y0 + 12.5, zf + 1.5, zf + SEAT_T + 0.1))                 # for the cable block of the stator and its leads; rev K (P4-INT-44): floor 1.5 (was 3) for the 10 mm turn
    A.add("Az_Enc_Seat", seat, "az", "alu", note="turned ring on the floor of the beam, centred by its spigot in the 60 mm bore of the floor; "
          "both faces turned in one setting, so the stator lies square to the axis; a slot 15 mm deep takes the cable block of the stator, "
          "whose leads leave it downward and turn outward in the slot at their 10 mm bending radius")
    A.joint("fitted", "Az_Enc_Seat", "Fork_CrossBeam", "spigot in the 60 mm H8 bore", gap=0.12)
    for i, (x, y) in enumerate(ring_xy(40.0, 6, y0, 60.0)):
        if i in (2, 5):
            continue                                                                                   # 180 and 0 degrees: the cable slot
        F.screw(f"Scr_AzEncSeat_{i + 1}", "az", (x, y, zf + SEAT_T), (0, 0, -1), 4, 25, std="ISO 10642", through=["Az_Enc_Seat"], into="Fork_CrossBeam",
                blind=False, note="flush: the stator lies over them")
    Me = frame((0, y0, zf + SEAT_T), (0, 0, 1), (1, 0, 0))                                              # the cable block lies on the +x side, toward the port
    ENC.add_stator(A, F, "Az_Enc", Me, "az", "Az_Enc_Seat", note="on the fork: its cable runs along the floor of the beam to the controller")

    # ---- fixed side: hub with the rotor on top of the standpipe
    hub = lathe([(36.0, zr), (36.0, zt), (12.0, zt), (12.0, z_sh), (20.03, z_sh), (20.03, zr - 2.9), (24.98, zr - 2.9), (24.98, zr)], M=PZ)
    A.add("Az_EncoderHub", hub, "base", "stainless", look="steel",
          note="turned cap on the standpipe: spigot for the 50 mm bore of the rotor, seat for the slip ring on top")
    A.joint("fitted", "Az_EncoderHub", "Az_Standpipe", "40 mm H7 on the turned end of the standpipe", gap=0.05)
    A.add("Az_HubShim", tube((0, y0, z_sp1), (0, y0, z_sh), 20.0, 13.0), "base", "stainless", "bought", look="steel",
          std="Shim ring 26 x 40 mm, set of 0.1 to 0.5 mm", mass_g=3.0, note="chosen at assembly, so that the air gap of the encoder is 1.10 mm")
    for i, (x, y) in enumerate(ring_xy(16.5, 3, y0, 60.0)):
        F.screw(f"Scr_AzEncHub_{i + 1}", "base", (x, y, zt), (0, 0, -1), 3, 12, through=["Az_EncoderHub", "Az_HubShim"], into="Az_Standpipe", sink=3.2)
    ENC.add_rotor(A, F, "Az_Enc", Me, "base", "Az_EncoderHub", note="stands still on the standpipe; the stator turns round it with the fork")
    ENC.gap_joint(A, "Az_Enc")

    # ---- slip ring: body fixed in the hub, stub turned by a pin under the hatch
    body = lathe([(0, zt - 55.88), (11.05, zt - 55.88), (11.05, zt), (22.225, zt), (22.225, zt + 2.36), (6.5, zt + 2.36), (6.5, zt + 5.08), (0, zt + 5.08)], M=PZ)
    A.add("Az_SlipRing_Body", body, "base", "alu", "bought", look="alu_black_matte", std=SLIP_STD, unit="Slip ring", mass_g=85.0,
          note="outline from the maker's drawing; the flanged body stands still")
    for i, (x, y) in enumerate(ring_xy(17.4625, 3, y0)):
        F.screw(f"Scr_AzSlipRing_{i + 1}", "base", (x, y, zt + 2.36), (0, 0, -1), 4, 8, std="ISO 7380-1", through=["Az_SlipRing_Body"], into="Az_EncoderHub",
                hole=5.46, blind=False)
    A.add("Az_SlipRing_Rotor", cyl((0, y0, zt + 5.08), (0, y0, zt + 17.78), 3.96), "az", "steel", "bought", look="steel", unit="Slip ring", mass_g=5.0,
          std="rotating stub of the slip ring, 7.92 mm")
    A.joint("bearing", "Az_SlipRing_Rotor", "Az_SlipRing_Body", "on the capsule's own ball bearings")
    dog = fuse([cyl((0, y0, zt + 8.0), (0, y0, zt + 15.0), 9.0), box(-30.0, -7.0, y0 - 6.5, y0 + 6.5, zt + 9.0, zt + 14.0)])
    dog = dog.cut(cyl((0, y0, zt + 7.0), (0, y0, zt + 16.0), 3.96)).cut(box(-31.0, -16.0, y0 - 3.65, y0 + 3.65, zt + 8.0, zt + 15.0))
    A.add("Az_SlipRing_Dog", dog, "az", "alu", look="alu_black", note="clamped on the stub of the slip ring; its fork takes the pin of the hatch, "
          "so the fork of the mount turns the stub without loading the leads")
    A.joint("clamped", "Az_SlipRing_Dog", "Az_SlipRing_Rotor", "")
    F.setscrew("Scr_AzSlipRingDog", "az", (3.96, y0, zt + 11.5), (-1, 0, 0), 3, 4, into="Az_SlipRing_Dog", std="ISO 4027", bears_on="Az_SlipRing_Rotor")
    A.add("Az_HatchGasket", tube((0, y0, z_xb1), (0, y0, z_xb1 + 1.0), 70.0, 54.0), "az", "rubber", "soft", std="EPDM gasket ring 108 x 140 x 1 mm")
    A.add("Az_Hatch", cyl((0, y0, z_xb1 + 1.0), (0, y0, z_xb1 + 4.0), 70.0), "az", "alu", look="paint_white",
          note="3 mm cover over the 108 mm opening in the top of the beam: encoder and slip ring go in and come out here")
    A.joint("seated", "Az_HatchGasket", "Fork_CrossBeam", "")
    for i, (x, y) in enumerate(ring_xy(62.5, 6, y0, 30.0)):
        F.screw(f"Scr_AzHatch_{i + 1}", "az", (x, y, z_xb1 + 4.0), (0, 0, -1), 4, 12, std="ISO 10642", through=["Az_Hatch", "Az_HatchGasket"], into="Fork_CrossBeam",
                blind=False)
    A.add("Az_SlipRing_Pin", cyl((-24.0, y0, zt + 6.0), (-24.0, y0, z_xb1 + 1.0), 3.5), "az", "stainless", "bought", look="steel",
          std=f"Hexagon standoff M4, 7 mm across flats, 35 mm, stainless, shortened to {z_xb1 + 1.0 - zt - 6.0:.0f} mm", mass_g=10.0,
          note="hangs from the hatch into the fork of the dog")
    F.screw("Scr_AzSlipRingPin", "az", (-24.0, y0, z_xb1 + 4.0), (0, 0, -1), 4, 10, std="ISO 10642", through=["Az_Hatch"], into="Az_SlipRing_Pin")
    A.joint("fitted", "Az_SlipRing_Dog", "Az_SlipRing_Pin", "7 mm pin in the 7.3 mm fork of the dog", gap=0.2)

    # ---- under the azimuth drive cover: terminal strip and the 24 V inlet
    A.add("Az_JunctionBlock", box(70.0, 92.0, y0 - 200.0, y0 - 150.0, z_az0, z_az0 + 20.0), "base", "abs", "bought", look="delrin_black",
          std="Terminal strip, 8 poles, 2.5 mm2, 50 x 22 x 20 mm, with cover", mass_g=35.0,
          note="joins the fixed leads of the slip ring to the 24 V inlet and to the azimuth motor")
    for i, yy in enumerate((-160.0, -190.0)):
        F.screw(f"Scr_AzJunction_{i + 1}", "base", (81.0, y0 + yy, z_az0 + 20.0), (0, 0, -1), 3, 25, through=["Az_JunctionBlock"], into="Pier_TopFlange")
    xi, yi = INLET_V, y0 - INLET_U
    A.cut("Pier_TopFlange", cyl((xi, yi, z_top0 - 1.0), (xi, yi, z_az0 + 1.0), 7.25))
    inlet = fuse([cyl((xi, yi, z_top0), (xi, yi, z_top0 + 9.0), 8.0), cyl((xi, yi, z_top0 - 6.0), (xi, yi, z_top0), 10.0),
                  cyl((xi, yi, z_top0 - 17.5), (xi, yi, z_top0 - 6.0), 6.0)])
    A.add("Pwr_Inlet", inlet, "base", "brass", "bought", look="alu_black_matte", mass_g=30.0,
          std="M12 power connector, T-coded, 4 pins, male, rear mounting, M16 x 1.5, with 0.5 m leads of 1.3 mm2, 63 V 12 A "
              "(Phoenix Contact SACC-DSI-M12MST-4CON-M16/0,5, order no. 1424136): 24 V inlet; pins 1 and 4 +24 V, pins 2 and 3 0 V",
          note="screwed into the underside of the tongue, out of the rain; envelope")
    A.fit("Pwr_Inlet", "Pier_TopFlange", "thread", "M16 x 1.5, sealed by its O-ring")
    G.az_axis = dict(zt=zt, zf=zf, zb=zb)


# ---------------------------------------------------------------------------------------------------------------- controller box
def enclosure(A, F, G, y0, z_xb0):
    A.asm = "Controller"
    GT = 1.5                                                  # gasket between the flange of the box and the beam
    Mb = frame((BOX_X, y0, z_xb0 - GT), (0, 0, -1), (1, 0, 0))          # local z down into the box, x along the beam, y toward the front
    P = lambda x, y, z: Mb.multVec(V(x, y, z))
    D = lambda x, y, z: Mb.multVec(V(x, y, z)) - Mb.multVec(V(0, 0, 0))
    pl = lambda s: place(s, Mb)
    hl, hw, hf = 111.25, 73.25, 124.46                        # half length and width of the body, half length over the flanges
    il, iw = 107.245, 69.245                                  # inside
    z_fl, z_floor, z_rim, z_lid = 2.59, 5.58, 52.59, 57.59
    body = fuse([prism_xy(rect(-hf, -hw, hf, hw), 0, z_fl, r=6.0), prism_xy(rect(-hl, -hw, hl, hw), z_fl, z_rim, r=8.0)])
    body = body.cut(prism_xy(rect(-il, -iw, il, iw), z_floor, z_rim + 1.0, r=5.0))
    bosses = [(sx * 105.0, sy * 67.0) for sx in (-1, 1) for sy in (-1, 1)] + [(0.0, -67.0), (0.0, 67.0)]
    body = fuse([body] + [cyl((bx, by, z_floor), (bx, by, z_rim), 5.0) for bx, by in bosses])
    try:
        body = body.removeSplitter()
    except Exception:
        pass
    body = body.cut(cyl((PORT, 0, -1.0), (PORT, 0, z_floor + 1.0), 11.0))
    A.add("Ctl_Box", pl(body), "az", "alu", "bought", look="alu_black", unit="Controller box", mass_g=760.0,
          std="Die-cast aluminium enclosure with mounting flanges, IP68, 222.5 x 146.5 x 55 mm, 249 mm over the flanges (Hammond 1550Z124F), "
              "with lid, seal and six M4 screws; finished black; rev L (P5-SAF-16): paint masked on the lid and flange mating faces, conductive "
              "(EMI) lid gasket in a groove of the lid, box bonded to 0 V at the port (bonding stud), 360 deg bonding of the panel connector shells",
          note="hangs under the cross-beam, lid down; drilled for the port, the board and the panel parts")
    lid = prism_xy(rect(-hl, -hw, hl, hw), z_rim, z_lid, r=8.0).cut(prism_xy(rect(-98.0, -60.0, 98.0, 60.0), z_rim - 0.01, z_rim + 2.5, r=5.0))
    # rev L (P5-SAF-16): 2 x 1 mm groove in the underside of the lid over the middle of the wall, for a conductive gasket
    groove = prism_xy(rect(-110.25, -72.25, 110.25, 72.25), z_rim - 0.01, z_rim + 1.0, r=7.0).cut(prism_xy(rect(-108.25, -70.25, 108.25, 70.25), z_rim - 1.0, z_rim + 2.0, r=6.0))
    lid = lid.cut(groove)
    A.add("Ctl_Lid", pl(lid), "az", "alu", "bought", look="alu_black", unit="Controller box", mass_g=200.0,
          std="lid of the enclosure; rev L (P5-SAF-16): 2 x 1 mm gasket groove milled in its underside over the wall, mating face masked")
    A.add("Ctl_LidGasket", pl(groove), "az", "rubber", "soft", look="rubber", mass_g=3.0,
          std="Conductive EMI gasket, Ni/C-filled silicone cord 2 x 1.2 mm (compressed to 1 mm), in the lid groove [HUMAN part; IP rating with it: TEST]",
          note="rev L (P5-SAF-16): contact all round the lid seam (seam slot 105-134 mm -> <= 10 mm contact spacing, dvp/stage5/safety)")
    A.joint("seated", "Ctl_LidGasket", "Ctl_Lid", "in the groove")
    A.joint("seated", "Ctl_LidGasket", "Ctl_Box", "on the rim of the box")
    # rev L (P5-SAF-16, ICD R-ME-05): bonding stud inside the box next to the port, to 0 V of the board (lead not drawn: BOM line)
    pstud, nstud = P(-100.0, 45.0, z_floor), D(0, 0, 1)
    A.add("Ctl_BoxBondingStud", cyl(pstud - nstud * 2.5, pstud + nstud * 12.0, 2.5), "az", "stainless", "bought", look="steel", mass_g=4.0,
          std="Bonding stud M5 x 12, stainless A2, self-clinching, with nut, serrated lock washer and ring tag [HUMAN part]", fit=["Ctl_Box"],
          note="rev L (P5-SAF-16): box bonded to 0 V at the port (bonding lead to the 0 V terminal of the board, 1.5 mm2 green-yellow, BOM line)")
    A.joint("pressed", "Ctl_BoxBondingStud", "Ctl_Box", "self-clinching")
    for k, (bx, by) in enumerate(bosses):
        F.screw(f"Scr_CtlLid_{k + 1}", "az", P(bx, by, z_lid), D(0, 0, -1), 4, 20, std="ISO 10642", through=["Ctl_Lid"], into="Ctl_Box",
                note="supplied with the enclosure")
    gk = prism_xy(rect(-hf, -hw, hf, hw), -GT, 0, r=6.0).cut(cyl((PORT, 0, -GT - 1.0), (PORT, 0, 1.0), 11.0))
    A.add("Ctl_Gasket", pl(gk), "az", "rubber", "soft", std="EPDM sheet 1.5 mm, cut to the outline of the flange, with its holes",
          note="seals the box to the beam all round the cable port and over the heads of the four board screws")
    A.joint("seated", "Ctl_Gasket", "Ctl_Box", "")
    A.joint("seated", "Ctl_Gasket", "Fork_CrossBeam", "")
    k = 0
    for X in (-118.82, 118.82):
        for Y, d in ((0.0, 4), (-58.545, 3), (58.545, 3)):
            k += 1
            F.screw(f"Scr_CtlBox_{k}", "az", P(X, Y, z_fl), D(0, 0, -1), d, 12, std="ISO 7380-1" if d == 4 else "ISO 4762", through=["Ctl_Box", "Ctl_Gasket"],
                    into="Fork_CrossBeam", washer="ISO 7089", blind=False, hole=4.76 if d == 4 else 3.96,
                    note="through the holes and slots of the flange into the floor of the beam")

    # ---- the board, on four standoffs under the floor of the box
    bd = json.load(open(BOARD_JSON))
    bw, bh = bd["size"]
    bx0, by0, bz0 = -il + 30.0, -iw + 9.5, z_floor + 10.0     # 9.5 mm to the rear wall, 9 mm to the front: clear of the lid-screw bosses in the middle of both walls
    Mp = Mb.multiply(shift((bx0, by0, bz0)))                   # board frame: x along the beam, y toward the front, z from the solder side to the parts
    Pp = lambda x, y, z: Mp.multVec(V(x, y, z))
    A.add("Ctl_PCB", place(box(0, bw, 0, bh, 0, bd["thickness"]), Mp), "az", "abs", "bought", color=(0.05, 0.28, 0.16), unit="Controller board", mass_g=57.0,
          std=f"Controller board {bd['name']}, {bw:g} x {bh:g} x {bd['thickness']:g} mm, {bd['layers']} layers (see the electronics folder)")
    for k, (hx, hy, *_) in enumerate(bd["holes"]):
        A.add(f"Ctl_Standoff_{k + 1}", place(cyl((hx, hy, -10.0), (hx, hy, 0.0), 2.75), Mp), "az", "stainless", "bought",
              std="Hexagon standoff M3 x 10 mm, female-female, 5.5 mm across flats, stainless A2 (rev L, P5-SAF-19: was brass)", mass_g=1.5)
        F.screw(f"Scr_CtlStandoff_{k + 1}", "az", Pp(hx, hy, -bz0), D(0, 0, 1), 3, 10, std="ISO 10642", through=["Ctl_Box"], into=f"Ctl_Standoff_{k + 1}",
                note="from outside, flush in the flange; the gasket seals it")
        F.screw(f"Scr_CtlPCB_{k + 1}", "az", Pp(hx, hy, bd["thickness"]), D(0, 0, -1), 3, 6, std="ISO 7380-1", through=["Ctl_PCB"], into=f"Ctl_Standoff_{k + 1}")
    groups = {"Ctl_Modules": [], "Ctl_Connectors": [], "Ctl_Components": []}
    for q in bd["parts"]:
        x0, y0_, x1, y1 = q["box"]
        if q["height"] < 0.5 or x1 - x0 < 0.2 or y1 - y0_ < 0.2:
            continue
        key = "Ctl_Modules" if q["ref"].startswith(("MOD", "DRV")) else ("Ctl_Connectors" if q["ref"].startswith("J") else "Ctl_Components")
        groups[key].append(box(x0, x1, y0_, y1, bd["thickness"], bd["thickness"] + q["height"]))
    for key, std, m in (("Ctl_Modules", "Plug-in modules of the board: MOD1 GB16-MCU1 (industrial RT1062 module, Teensy 4.1 outline and pin-out; Stage 4 D-014, P4-ELE-1; "
                                        "the first prototype carries a Teensy 4.1), ESP32-DevKitC-32UE, two SilentStepStick TMC5160 with heat sinks (envelopes)", 75.0),
                        ("Ctl_Connectors", "Pluggable terminal blocks of the board, with their plugs (envelopes)", 90.0),
                        ("Ctl_Components", "Soldered parts of the board (envelopes)", 60.0)):
        A.add(key, place(compound(groups[key]), Mp), "az", "abs", "bought", look="delrin_black", unit="Controller board", mass_g=m, std=std)
        A.joint("bought", key, "Ctl_PCB", "")

    # ---- panel parts: switch and two sockets on the observer's side, antenna outboard, vent inboard
    def panel(name, wall, pos, zc, r_hole, outside, inside, std, mass, look="alu_black_matte", mat="steel"):
        if wall == "rear":
            o, n, t = V(pos, -hw, zc), V(0, -1, 0), hw - iw
        elif wall == "in":
            o, n, t = V(-hl, pos, zc), V(-1, 0, 0), hl - il
        else:
            o, n, t = V(hl, pos, zc), V(1, 0, 0), hl - il
        parts = [cyl(o - n * t, o, r_hole)]
        s = 0.0
        for r_, l_ in outside:
            parts.append(cyl(o + n * s, o + n * (s + l_), r_))
            s += l_
        s = t
        for r_, l_ in inside:
            parts.append(cyl(o - n * s, o - n * (s + l_), r_))
            s += l_
        A.add(name, pl(fuse(parts)), "az", mat, "bought", look=look, std=std, mass_g=mass)
        A.fit(name, "Ctl_Box", "clamped", "in its hole in the wall of the box, held by its nut and sealed by its O-ring")
        return o, n
    zc = 27.6
    panel("Ctl_PowerSwitch", "rear", PORT, zc, 11.0, [(12.5, 2.0)], [(13.5, 3.0), (9.5, 30.5)], look="steel", mass=35.0,
          std="Latching push-button switch, 22 mm, stainless steel, IP65/IP67, with a red ring light for 24 V, 33.5 mm deep behind the panel "
              "(EAO 82-6151.2114, rev J P3-ELE-2, was .2154 white; second source E-Switch ULV7 series): it switches the power transistors of the board, "
              "not the supply current; its ring is the status light, dimmed by the firmware and dark while MOD1 (GB16-MCU1) is in reset; rev K (Stage 4 P4-INT-61, R6.6): "
              "the ring is visible from the left eyepiece at the zenith, so its night brightness must go down to <= 0.1 cd/m2 and it must be switchable off "
              "(firmware setting: open item for the OI-045 fork) [TEST luminance at the eyepiece]")
    panel("Ctl_Conn_USB", "rear", -46.0, zc,                    # rev K (Stage 4 P4-INT-45): -46 (rev J -50): 3 mm behind the panel to the Program button
          8.05, [(10.0, 3.0), (6.0, 10.0)], [(11.0, 4.0), (5.0, 11.0)], mass=25.0,
          std="M12 panel socket, A-coded, 5 contacts, solder, IP68, M16 x 1.5 (binder 86 0232 0002 00005), with protective cap 08 2769 000 000: "
              "service port, wired as USB to MOD1 (GB16-MCU1)")
    # rev J (P3-FW-4): recessed Program push-button for cable-only recovery of MOD1, beside the service socket; rev K (P4-INT-45): at -67.75 (rev J -69.75), 3 mm to the switch
    panel("Ctl_ProgramButton", "rear", -67.75, zc, 6.0, [(7.0, 1.5)], [(7.75, 3.0), (6.0, 12.0)], mass=8.0,
          std="Push-button, momentary, 12 mm mounting hole, recessed (flush) actuator, IP67, 1 NO, wired to the Program pin of MOD1 (GB16-MCU1, Teensy 4.1 pin-out) and GND "
              "with an ESD path (P3-ELE-3) [HUMAN part choice]")
    panel("Ctl_Conn_Aux", "rear", -10.0, zc, 8.05, [(10.0, 3.0), (6.0, 10.0)], [(11.0, 4.0), (5.0, 11.0)], mass=25.0,
          std="M12 panel socket, A-coded, 8 contacts of 2 A, solder, IP68, M16 x 1.5 (binder 86 0232 0002 00008), with protective cap 08 2769 000 000: "
              "accessory port (the 12 V accessory output J12 on its own regulator, rev J P3-ELE-7; the CAN bus J7 is removed in rev J, P3-ELE-6); "
              "the lead of the tube does not use it, it leaves the box through the cable port with the others")
    panel("Ctl_Vent", "in", 35.0, zc, 6.0, [(8.5, 6.5)], [(8.5, 4.0), (6.0, 5.0)], look="delrin_black", mat="abs", mass=5.0,
          std="Pressure-equalising vent M12 x 1.5, IP68 (Gore PolyVent PMF100320, with counter nut M10510-009): no condensation pumped in as "
              "the box warms and cools")
    o, n = panel("Ctl_Conn_Antenna", "out", -40.0, zc, 3.25, [(4.6, 2.0), (3.1, 9.0)], [(4.6, 3.0), (3.0, 8.0)], look="steel", mat="brass", mass=8.0,
                 std="RP-SMA bulkhead jack, long thread for panels up to 6 mm, with 150 mm U.FL lead to the ESP32 module")
    ant = fuse([tube(o + n * 4.0, o + n * 11.0, 5.0, 3.1), cyl(o + n * 11.0, o + n * 54.0, 4.0)])
    A.add("Ctl_Antenna", pl(ant), "az", "abs", "bought", look="delrin_black", std="2.4 GHz stub antenna, RP-SMA plug, 50 mm, straight", mass_g=8.0)
    A.joint("thread", "Ctl_Antenna", "Ctl_Conn_Antenna", "RP-SMA")
    # rev K (Stage 4 P4-INT-48): the weather probe (BME280 on J9, outside the box from rev J P3-ELE-1) and its lead through a gland in the end wall
    og, ng = panel("Ctl_Gland_Weather", "out", 40.0, zc, 4.05, [(6.5, 3.0), (5.0, 10.0)], [(6.5, 3.0)], look="delrin_black", mat="abs", mass=6.0,
                   std="Cable gland M8 x 1.25, IP68, for 3 to 4 mm cable, with locknut")
    xp0 = BOX_X + hl + 44.0                                    # the probe hangs under the beam 44 mm beyond the end wall of the box
    zgl = P(0, 0, zc).z
    A.add("Ctl_WeatherProbe", box(xp0, xp0 + 20.0, y0 - 50.0, y0 - 30.0, z_xb0 - 44.0, z_xb0), "az", "abs", "bought", look="delrin_black", mass_g=25.0,
          std="Weather probe: BME280 (I2C 0x76) in a vented housing with PTFE membrane, 20 x 20 x 44 mm, flange with two M3 screws [HUMAN part choice]",
          note="rev K (P4-INT-48): under the cross-beam, outside the controller box and its warm air (rev J P3-ELE-1 put it outside; not modelled until rev K)")
    A.joint("screwed", "Ctl_WeatherProbe", "Fork_CrossBeam", "two M3 screws into the beam (not drawn)", gap=0.1)
    A.add("Cbl_WeatherProbe", cable([P(hl + 13.0, 40.0, zc), V(xp0, y0 - 40.0, zgl)], 1.75), "az", "cable", "soft",
          std="Lead of the weather probe, 4 x 0.14 mm2, PUR, 3.5 mm (rev K, P4-INT-48; 0.3 m with the loop inside the box)")
    A.joint("clamped", "Cbl_WeatherProbe", "Ctl_Gland_Weather", "", gap=1.0)
    A.joint("clamped", "Cbl_WeatherProbe", "Ctl_WeatherProbe", "", gap=1.0)
    G.ctl = dict(port=P(PORT, 0, 0), inside=P(PORT, 0, 15.0), box_bottom=P(0, 0, z_lid).z)


# ---------------------------------------------------------------------------------------------------------------- passages and cable runs
def cables(A, F, G, H, y0, z_az0, z_xb0, z_xb1, XI, XO):
    A.asm = "Cables"
    from gb16_mountcad import BEAM_T
    zf = z_xb0 + BEAM_T                                      # rev K: floor of the beam, inside (D-028 6 mm wall)
    zt = G.az_axis["zt"]
    zb = G.az_axis["zb"]
    px = BOX_X + PORT
    zbox = z_xb0 - 16.0                                       # where the cables end inside the box
    # passages
    A.cut("Fork_CrossBeam", cyl((px, y0, z_xb0 - 1.0), (px, y0, zf + 1.0), 11.0))                      # port into the controller box
    yq, zq, xe = y0 + 35.0, z_xb0 + 68.0, XI + 30.0
    tool = fuse([cyl((XI - 21.0, yq, zq), (xe, yq, zq), 9.0), cyl((xe, yq, zq), (xe, yq, H - 525.0), 9.0), sphere((xe, yq, zq), 9.0)])
    A.cut("Fork_CrossBeam", tool)
    A.cut("Fork_CrossBeam", mirror_x(tool))
    A.cut("Fork_Arm_L", tool)                                                                           # cored in the casting: from the foot up into the hollow arm
    A.cut("Fork_Arm_R", mirror_x(tool))
    zc = (z_xb0 + z_xb1) / 2
    A.cut("Fork_CrossBeam", cyl((-300.0, y0 + 99.0, zc - 10.0), (-300.0, y0 + 109.0, zc - 10.0), 3.5))  # to the charging contacts of the handset cradle
    k = zf + 4.5                                                                                        # height of the cables that lie on the floor of the beam

    lead_pts = {}

    def run(name, pts, r, grp, std, to, gap, note=""):
        A.add(name, cable(pts, r), grp, "cable", "soft", std=std, note=note)          # rev K (P4-INT-70): copper-cored cable density
        lead_pts[name] = ([V(*q) if not isinstance(q, App.Vector) else q for q in pts], r, grp)
        for other, g_ in zip(to, gap):
            A.joint("clamped", name, other, "", gap=g_)

    # fork side.  Six leads pass the 22 mm port side by side: slip ring at (-5, -3) from its middle, altitude motor (-3.5, 5.5), azimuth encoder (1, 0),
    # handset (2.5, -7), altitude encoder (7.5, 0), tube (4.5, 6).  On the floor of the beam they keep clear of the encoder seat and of the washers of
    # the eight M10 screws that hold the beam; where two leads cross there, they are drawn through each other.
    # the leads rise from the stub into the opening of the hatch, turn there, and come down again before they pass under the wall of the beam
    run("Cbl_SlipRing_Fork", [(0, y0, zt + 17.8), (0, y0, zt + 28.0), (0, y0 - 38.0, zt + 28.0), (0, y0 - 62.0, zt + 20.0), (0, y0 - 70.0, zt + 8.0), (0, y0 - 70.0, k),
                              (40.0, y0 - 60.0, k), (88.0, y0 - 8.0, k),
                              (px - 5.0, y0 - 3.0, k), (px - 5.0, y0 - 3.0, zbox)], 4.0, "az",
        "Leads of the slip ring on the fork side, in a braided sleeve: 4 x 0.82 mm2 (supply, return, bonding lead, spare) and 8 x 0.13 mm2 in pairs (the two phases of "
        "the azimuth motor), to J1 and J3 of the board", ["Az_SlipRing_Rotor"], [0.5])
    rb = ENC.OD / 2 - 11.0                                    # the cable block of an encoder: 39 mm from its axis
    # rev K (Stage 4 P4-INT-44): the turn out of the cable block is a 10 mm arc (15 degree points), the encoder maker's bending radius
    az_arc = [(rb + 10.0 - 10.0 * math.cos(math.radians(t)), y0, zf + 14.0 - 10.0 * math.sin(math.radians(t))) for t in range(0, 91, 15)]
    run("Cbl_AzEncoder", az_arc + [(rb + 15.0, y0, zf + 4.0),
                          (62.0, y0 + 4.0, zf + 4.0), (px + 1.0, y0, zf + 4.0), (px + 1.0, y0, zbox)], 2.0, "az",
        "Leads of the azimuth encoder (part of the encoder: six PTFE-covered wires in three twisted pairs, in a braided sleeve): they leave the cable block "
        "downward, turn outward in the slot of the seat and run along the floor of the beam to J5 of the board", ["Az_Enc_CableBlock"], [1.5])
    Mt, wb = G.alt_tail, G.alt_wback
    T = lambda u, v, w: Mt.multVec(V(u, v, w))
    eL = G.alt_cable_entry["L"]
    alt_arc = [T(rb + 10.0 - 10.0 * math.cos(math.radians(t)), 2.0 * t / 90.0, wb + 3.5 + 10.0 * math.sin(math.radians(t))) for t in range(0, 91, 15)]   # rev K (P4-INT-44)
    run("Cbl_AltEncoder", alt_arc + [T(56.0, 5.5, wb + 12.0), T(56.0, 5.5, 4.5),
                           T(120.0, 5.5, 4.5),
                           T(126.0, 4.0, 0.0), T(128.0, 5.0, -13.0), T(136.0, 9.0, -32.0), V(xe, yq - 4.0, H - 512.0), V(xe, yq - 4.0, zq),
                           V(XI - 26.0, yq - 4.0, zq), V(XI - 44.0, yq - 4.0, k), V(px + 40.0, yq - 4.0, k), V(px + 7.5, y0, k), V(px + 7.5, y0, zbox)], 2.0, "az",
        "Leads of the altitude encoder (part of the encoder, in a braided sleeve): they leave the cable block outward, turn in the 16 mm behind the stator, "
        "drop into the tail of the cup, then down the left arm, through its foot and along the beam, to J6 of the board",
        ["Alt_Enc_CableBlock"], [1.5])
    # the lead of the tube: from J11 with the others to the left arm, to a plug in the tail of the cup, and from there to the altitude axis
    # rev L (P5-ENV-7, P5-PRD-1): the three M8 pairs A, B, C (rated > 100 matings) are replaced by ONE 24-contact circular connector pair rated
    # >= 5,000 matings, IP67, >= 1.5 A a contact: part [HUMAN] (no connector data in the package meets the rating); envelopes [ASSUME] 20 mm x 34 / 39 mm.
    # Pin-out unchanged (24 conductors).  With a single pair the keyed carrier of P5-PRD-1 is not needed (no wrong mating possible: 6 -> 0 wrong mates).
    WC, VC = -21.5, -6.0                                                                                # centre of the pair: 21.5 mm inside the face of the arm, 6 mm off the tail centre line (clear of the encoder lead)
    #                                                                                         # centre of the pair, 21.5 mm inside the face of the arm
    run("Cbl_Tube_Fork", [V(px + 4.5, y0 + 6.0, zbox), V(px + 4.5, y0 + 6.0, k + 1.0), V(px + 40.0, yq + 3.5, k + 1.0), V(XI - 44.0, yq + 3.5, k + 1.0),
                          V(XI - 26.0, yq + 3.5, zq), V(xe, yq + 3.5, zq), V(xe, yq + 3.5, H - 512.0), T(240.0, VC, WC), T(207.1, VC, WC)], 3.4, "az",
        "Lead of the tube on the fork (rev J): 24 x 0.14 mm2, screened, PUR, about 6.8 mm [HUMAN part choice; EST diameter]: from J11, J16, J17 and J18 of "
        "the board along the beam and up inside the left arm, where it ends in the 24-contact tube connector socket (rev L, P5-ENV-7; rev K three M8 sockets A, B, C); "
        "rev K (Stage 4 P4-INT-43b): fixed installation, bending radius for fixed laying <= 3.5 x OD (<= 24 mm) required of the chosen "
        "cable [HUMAN datasheet]; rev K (P4-INT-47): 150 mm of extra length as a service loop in the hollow arm, so that the socket reaches 100 mm outside the "
        "arm hole (loop not drawn: length in the BOM), grommet Fork_ArmGrommet in the hole", ["Tube_Conn_Socket"], [1.0],
        note="was 8 x 0.14 mm2, 5.1 mm, moulded to socket A (Phoenix Contact 1404187)")
    A.add("Tube_Conn_Socket", cable([T(207.1, VC, WC), T(172.8, VC, WC)], 10.0), "az", "abs", "bought", look="delrin_black", mass_g=45.0,
          std="Circular connector, 24 contacts, female, cable mount, on the fork lead: >= 5,000 matings, IP67 mated, >= 1.5 A a contact, >= 30 V, "
              "coded, push-pull or bayonet lock [HUMAN part choice and order code: no connector in the package data meets >= 5,000 matings]; "
              "envelope 20 x 34 mm [ASSUME]",
          note="rev L (P5-ENV-7): replaces the three M8 sockets A, B, C (> 100 matings, about 100 setups); pin-out unchanged (24 conductors, J11, J16, J17, J18); "
               "lies inside the hollow arm below the cable hole, on a loop of the lead long enough to pull it out through the hole")
    A.joint("seated", "Tube_Conn_Socket", "Fork_Arm_L", "loose inside the arm, held by a clip on the inner skin", gap=6.5)
    A.add("Tube_Conn_Plug", cable([T(172.8, VC, WC), T(134.0, VC, WC)], 10.0), "az", "abs", "bought", look="delrin_black", mass_g=40.0,
          std="Circular connector, 24 contacts, male, cable mount, mate of the fork socket (same series) [HUMAN part choice]; envelope 20 x 39 mm [ASSUME]",
          note="rev L (P5-ENV-7): the one joint to undo before the tube is lifted out of the fork: with the cup off, the pair is pulled out through the "
               "26 mm hole of the arm and unplugged; the plug stays with the tube")
    A.joint("thread", "Tube_Conn_Plug", "Tube_Conn_Socket", "connector lock", gap=0.05)
    run("Cbl_Tube_Tail", [T(133.6, VC, WC), T(128.5, VC, WC), T(127.5, -4.0, -12.0), T(126.0, -3.0, 0.0), T(121.0, -3.0, 4.6), T(58.0, -3.0, 4.6), T(55.5, -3.0, 9.0), T(55.5, -3.0, wb + 9.0),
                          T(33.0, 0.0, wb + 9.0), T(10.0, 0.0, wb + 9.0), T(0.0, 0.0, wb + 8.0)], 3.5, "az",
        "The 24 single wires of the tube lead (rev K, P4-INT-49; rev J 22, rev H 8) between the tube connector plug (rev L: one 24-contact plug) and the altitude "
        "axis, in a 7 mm braided sleeve: out of the arm, up the channel of the tail, through the pocket of the cup and in through the slot of its boss",
        ["Tube_Conn_Plug", "Cbl_Tube_Twist"], [1.0, 1.0],
        note="clipped in the slot of the boss; from there to the grommet in the trunnion flange the wires are free to twist")
    # rev K (Stage 4 P4-INT-47): grommet in the hole of the arm where the tube lead and the encoder leads enter it; rev L: 26 mm hole (20 mm),
    # so that the 20 mm connector pair passes it (gb16_drives.alt_drive_fork_side)
    A.add("Fork_ArmGrommet", place(tube((124.0, 0, -9.0), (124.0, 0, 1.0), 13.0, 11.0), Mt), "az", "rubber", "soft", look="rubber",
          std="Grommet, EPDM, for a 26 mm hole in 10 mm wall, 22 mm bore, slit", note="rev K (P4-INT-47): protects the leads entering the left arm; rev L 26 mm")
    A.joint("seated", "Fork_ArmGrommet", "Fork_Arm_L", "in the hole", gap=0.1)
    # rev K (Stage 4 P4-INT-40): strain relief of the six leads at the cable port, inside the controller box: a two-piece clamp bar, rubber-lined,
    # drilled for the leads, screwed to the inside of the box top (screws not drawn)
    zt_ = z_xb0 - 1.5 - 5.58                                  # inside face of the top of the box (the face toward the beam)
    cb = box(px - 14.5, px + 25.5, y0 - 12.0, y0 + 12.0, zt_ - 6.0, zt_)        # 0.25 mm clear of the end wall of the box
    for dx_, dy_, r_ in ((-5.0, -3.0, 4.0), (-3.5, 5.5, 3.5), (1.0, 0.0, 2.0), (2.5, -7.0, 2.0), (7.5, 0.0, 2.0), (4.5, 6.0, 3.4)):
        cb = cb.cut(cyl((px + dx_, y0 + dy_, zt_ - 7.0), (px + dx_, y0 + dy_, zt_ + 1.0), r_ + 0.1))
    A.add("Ctl_CableClamp", cb, "az", "alu", "bought", look="alu_black", mass_g=15.0,
          std="Cable clamp bar, two-piece, 40 x 24 x 6 mm, aluminium with rubber lining, drilled for the six leads, two M3 screws [HUMAN part choice]",
          note="rev K (P4-INT-40): strain relief of the leads at the port; was none")
    A.joint("screwed", "Ctl_CableClamp", "Ctl_Box", "two M3 screws (not drawn)", gap=0.1)
    for ld in ("Cbl_SlipRing_Fork", "Cbl_AzEncoder", "Cbl_AltEncoder", "Cbl_Tube_Fork", "Cbl_AltMotor", "Cbl_Handset"):
        A.joint("clamped", ld, "Ctl_CableClamp", "rubber-lined bore of the clamp bar", gap=1.0)
    eR = G.alt_cable_entry["R"]
    Mr = G.alt_drive_frame
    R = lambda u, v, w: Mr.multVec(V(u, v, w))
    run("Cbl_AltMotor", [V(px - 3.5, y0 + 5.5, zbox), V(px - 3.5, y0 + 5.5, k), V(88.0, y0 + 14.0, k), V(62.0, y0 + 33.0, k), V(30.0, y0 + 63.0, k), V(-30.0, y0 + 63.0, k),
                         V(-62.0, y0 + 33.0, k), V(-100.0, y0 + 14.0, k), V(-(XI - 44.0), yq, k), V(-(XI - 26.0), yq, zq), V(-xe, yq, zq), V(-xe, yq, H - 512.0),
                         V(-(XO - 14.0), eR.y, eR.z), R(222.0, -20.0, 20.0), R(222.0, -64.0, 24.0), R(206.5, -66.0, 34.0)], 3.5, "az",
        "Motor cable, 4 x 0.75 mm2, screened, PUR: from J4 of the board round the encoder, along the beam, through the foot of the right arm and up to the "
        "altitude motor; rev K (Stage 4 P4-INT-43b): fixed installation, bending radius for fixed laying <= 2.5 x OD (<= 17.8 mm) required of the chosen "
        "cable [HUMAN datasheet]; otherwise two twisted pairs in a braided sleeve", ["Alt_Drive_Motor"], [1.5])
    # rev L (D-029, INTERFACE_revL 1): lead of the docking-anvil switch: from Sw_AnvilPresent along a groove in the front edge of the right arm, in
    # through a grommeted hole, down the hollow arm and then tied inside the sleeve of the altitude motor lead (same route) to the controller box
    if getattr(G, "anvil_lead", None):
        run("Cbl_AnvilSwitch", list(G.anvil_lead) + [V(-xe, yq, H - 512.0), V(-xe, yq, zq), V(-(XI - 26.0), yq, zq), V(-(XI - 44.0), yq, k), V(-100.0, y0 + 14.0, k),
                                                  V(-62.0, y0 + 33.0, k), V(-30.0, y0 + 63.0, k), V(30.0, y0 + 63.0, k), V(62.0, y0 + 33.0, k), V(88.0, y0 + 14.0, k),
                                                  V(px - 3.5, y0 + 5.5, k), V(px - 3.5, y0 + 5.5, zbox)], 1.6, "az",
            "Lead of the docking-anvil switch, 2 x 0.25 mm2, PUR, about 3.2 mm [HUMAN part choice; EST diameter]: from Sw_AnvilPresent (NO contact, ANVIL_OK) "
            "in a groove of the front edge of the right arm, through a 5.2 mm grommeted hole into the hollow arm, then inside the sleeve of the altitude "
            "motor lead to the controller box; lead end: controller box, connector per elec README (dvp/stage5/revL/elec/README.md)",
            ["Sw_AnvilPresent", "Fork_Arm_R", "Cbl_AltMotor", "Ctl_CableClamp"], [0.5, 1.5, 3.5, 2.1],
            note="rev L (D-029): new")
    run("Cbl_Handset", [V(px + 2.5, y0 - 7.0, zbox), V(px + 2.5, y0 - 7.0, zf + 3.0), V(112.0, y0 + 10.0, zf + 3.0), V(74.0, y0 + 24.0, zf + 3.0), V(62.0, y0 + 48.0, zf + 3.0),
                        V(33.0, y0 + 71.0, zf + 3.0),
                        V(-33.0, y0 + 71.0, zf + 3.0), V(-110.0, y0 + 60.0, zf + 3.0), V(-300.0, y0 + 92.0, zf + 3.0), V(-300.0, y0 + 92.0, zc - 10.0),
                        V(-300.0, y0 + 107.0, zc - 10.0)], 2.0, "az",
        "Handset lead in a braided sleeve (rev K, Stage 4 P4-INT-43d; rev J a sheathed 2 x 0.5 mm2 lead) from the board to the handset cradle; rev M (P6-DEC-3, "
        "D-033): ends in the handset port at the cradle, into which the 2.5 m coiled lead of the wired pendant plugs (rev L: charging contacts of the wireless "
        "handset); board end: J13 (Phoenix MC 1,5/6-G-3,81, 6 cores: +3V3_EXT, GND, ST4 W/S/N/E; dvp/stage6/revM/elec/README.md); far end: handset port; J14 cradle contacts unused at rev M", ["Fork_CrossBeam"], [2.5])
    # pier side
    zp = z_az0 - 10.0
    U = lambda u, v, w: V(v, y0 - u, zp + w)                  # the frame of the azimuth drive: u forward, v along +x, w up from the foot of the tongue
    run("Cbl_SlipRing_Pier", [(0, y0, zt - 56.0), (0, y0, zb + 2.0), (40.0, y0 - 20.0, zb + 2.0), (BORE_X, y0 - 45.0, zb), (BORE_X, y0 - EXIT_U, zb),
                              (BORE_X, y0 - EXIT_U, z_az0 + 16.0), (81.0, y0 - 202.0, z_az0 + 14.0)], 4.0, "base",
        "Leads of the slip ring on the pier side, in a braided sleeve: down the standpipe, through the pot and the bore of the flange to the terminal strip",
        ["Az_SlipRing_Body", "Az_JunctionBlock"], [0.5, 2.5])
    run("Cbl_AzMotor", [U(200.0, 88.0, 24.0), U(276.0, 88.0, 24.0), U(276.0, -66.0, 24.0), U(254.0, -66.0, 30.0)], 3.0, "base",
        "Leads of the azimuth motor to the terminal strip", ["Az_JunctionBlock", "Az_Drive_Motor"], [1.0, 4.0])
    run("Cbl_PowerInlet", [(INLET_V, y0 - INLET_U, z_az0 - 11.0), (INLET_V, y0 - INLET_U, z_az0 + 10.0), (84.0, y0 - 201.0, z_az0 + 10.0)], 3.0, "base",
        "Leads of the 24 V inlet to the terminal strip", ["Pwr_Inlet", "Az_JunctionBlock"], [0.5, 2.0])
    # rev L (P5-SAF-15): clip-on common-mode ferrites on the tube trunk lead and on the slip-ring leads of the fork, as near the controller box as
    # there is room for a 28 mm sleeve on a straight run: placed by search along the lead, clear of every hard part and of the other leads
    G.ferrites = {}
    for lead in ("Cbl_Tube_Fork", "Cbl_SlipRing_Fork"):
        G.ferrites[lead] = place_ferrite(A, lead, lead_pts[lead])


def place_ferrite(A, lead, spec, length=28.0, wall=5.0):
    """rev L (P5-SAF-15): put a clip-on ferrite sleeve on a straight run of 'lead' (polyline 'pts', radius r): the first place from the box end
    where the sleeve touches no hard part of the same group and no other lead.  Returns its centre, or None (then it is a BOM line only)."""
    pts, r, grp = spec
    others = [p for p in A.parts if p.group == grp and p.name != lead and p.kind != "context" and (p.kind != "soft" or p.name.startswith("Cbl_"))]
    segs = list(zip(pts[:-1], pts[1:]))[::-1]                                  # from the box end
    if pts[0].z < pts[-1].z and lead == "Cbl_Tube_Fork":
        segs = list(zip(pts[:-1], pts[1:]))                                     # the tube lead starts at the box
    for a, b in segs:
        d = b - a
        L = d.Length
        if L < length + 10.0:
            continue
        d.normalize()
        for t in [5.0 + length / 2 + k * 6.0 for k in range(int((L - length - 10.0) / 6.0) + 1)]:
            c = a + d * t
            sh = tube(c - d * (length / 2), c + d * (length / 2), r + 0.2 + wall, r + 0.2)
            bb = sh.BoundBox
            ok = True
            for o in others:
                if not bb.intersect(o.shape.BoundBox):
                    continue
                try:
                    if sh.distToShape(o.shape)[0] < 0.3:
                        ok = False
                        break
                except Exception:
                    ok = False
                    break
            if ok:
                nm = "Cbl_Ferrite_" + lead[4:]
                A.add("Ferrite_" + lead[4:], sh, grp, "ferrite", "bought", look="delrin_black",
                      std=f"Clip-on common-mode ferrite for {2 * r:.1f} mm cable, {2 * (r + 0.2 + wall):.0f} x {length:.0f} mm, in a plastic case "
                          "(about 100-300 ohm at 100 MHz) [HUMAN part]", note="rev L (P5-SAF-15): on " + lead)
                A.joint("clamped", "Ferrite_" + lead[4:], lead, "snapped round the lead", gap=0.3)
                return [round(c.x, 1), round(c.y, 1), round(c.z, 1)]
    return None
