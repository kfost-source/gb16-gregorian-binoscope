"""
gb16_structure.py -- the structure of the optical tube assembly: rear housing (shell, bulkhead, front plate), the two
carbon tubes with their flanges and rings, front bridge, baffles, cooling fans, lifting handles and trunnions.

How it is held together (every joint is modelled and registered):
  shell to bulkhead and to front plate   radial M4 button screws through the trim band and the 3 mm shell into the plate edge
  tube rear flange to front plate        18 x M4 per tube; the flange and the front ring are bonded to the carbon tube
  front bridge to the tube front rings   6 x M5 per tube into lugs of the rings; the tube ends sit in the bridge
  primary baffle to bulkhead             6 x M4
  fan and finger guard to bulkhead       4 x M4 through the fan frame
  handle to shell                        3 x M5 per foot through the shell into an 8 mm doubler inside
  trunnion to shell                      8 x M8 through the shell into a 12 mm saddle plate inside
"""
import math

from gb16_lib import (V, box, cyl, tube, cone, torus, prism_xy, prism_xz, rect, obround, lathe, frame, place, pipe, fuse, compound,
                      rot_z, shift, rot_x)

XA, RH, WALL = 235.0, 240.0, 3.0
ZBF, ZBB = -76.0, -88.0
ZH0, ZH1 = -88.0, 440.0
TRI, TRO = 220.0, 224.0
R_PLATE = RH - WALL - 0.2
FAN, FAN_Y, FAN_T = 80.0, 158.0, 25.0
Z_FP0 = ZH1 - 10.0                       # rear face of the front plate
RIM_ANGLES = (-90, -50, -10, 10, 50, 90)  # radial screws round each half circle; clear of the tube-flange screws
RIM_X = (-176.0, -59.0, 59.0, 176.0)      # and along the flat top and bottom


def rz(shape, deg, cx=XA):
    return place(shape, rot_z(deg, (cx, 0, 0)))


# rev J (P3-STR-12): four tuned mass dampers, a pair at the rear of the housing and a pair on the front bridge
TMD_STD = ("Tuned mass damper, 1.0 kg brass mass on stainless leaf flexures, eddy-current damping (copper vane, NdFeB magnets), "
           "housing 50 x 60 x 50 mm with two lugs; {axis}, tuned {f} Hz, damping ratio {z}; tuned on the built telescope (H-2) [HUMAN part design]")
# rev K (Stage 4, D-028): x pair re-tuned to the new first mount mode 5.65 Hz (H 1776, alt 0): Den Hartog f = f1/(1+mu) = 5.53 Hz,
# zeta 0.09 (mu 0.023, 2 x 1.0 kg on 87 kg modal mass) [CALC]; worst tap settling 0.698 s at rev J tuning and 0.698 s at rev K [SIM,
# dvp/stage4/revK/tmd_retune]; the y pair (8.5 Hz / 0.20) stays: the grid optimum (9.0 Hz) gains 0.001 s only.
TMD_UNITS = (("Rear_X", "rear", 27.5, "along x (sideways)", 5.5, 0.09), ("Rear_Y", "rear", -27.5, "along y", 8.5, 0.20),
             ("Front_X", "front", 170.0, "along x (sideways)", 5.5, 0.09), ("Front_Y", "front", -170.0, "along y", 8.5, 0.20))
TMD_FRONT_SCREWS = [(sx * 30.5, sy * 170.0) for sx in (1, -1) for sy in (1, -1)]


def tuned_mass_dampers(A, F, G):
    A.asm = "Dampers"
    for nm, where, pos, axis, f, z in TMD_UNITS:
        if where == "rear":                      # on the rear face of the bulkhead, above the bridge box, either side of the centre line
            x0, x1, y0, y1 = pos - 22.5, pos + 22.5, 140.0, 200.0
            z0, z1, zf0, zf1, n = ZBB - 50.0, ZBB, ZBB - 6.0, ZBB, (0, 0, 1)
            lug_pts = [((x0 + x1) / 2, 133.0), ((x0 + x1) / 2, 207.0)]
            body = fuse([box(x0, x1, y0, y1, z0, z1), box(x0 + 10, x1 - 10, 128.0, 212.0, zf0, zf1)])
            host, zs = "Housing_Bulkhead", zf0
        else:                                    # on the front face of the front bridge, between the two tubes
            x0, x1, y0, y1 = -25.0, 25.0, pos - 30.0, pos + 30.0
            z0, z1, zf0, zf1, n = 1153.0, 1203.0, 1153.0, 1159.0, (0, 0, -1)
            lug_pts = [(-30.5, pos), (30.5, pos)]
            body = fuse([box(x0, x1, y0, y1, z0, z1), box(-36.5, 36.5, pos - 9.0, pos + 9.0, zf0, zf1)])
            host, zs = "Front_Bridge", zf1
        A.add(f"TMD_{nm}", body, "fixed", "brass", "bought", look="alu_black", mass_g=1250.0,
              std=TMD_STD.format(axis=axis, f=f, z=z), note="rev J (P3-STR-12): settling 1.21 -> 0.67 s with P3-STR-11 [SIM]; rev K (D-028 mount, x pair re-tuned 5.3 -> 5.5 Hz): worst tap settling 0.70 s (2 %, 5 ms), 1.26 s (10 ms), 1.11 s (1 %); 0.85 s without TMDs [SIM]; 1.0 kg moving mass + 0.25 kg housing [EST]")
        for k, (px, py) in enumerate(lug_pts):
            F.screw(f"Scr_TMD_{nm}_{k + 1}", "fixed", (px, py, zs), n, 5, 16, through=[f"TMD_{nm}"], into=host, note="rev J (P3-STR-12)")


def build_structure(A, F, G, P):
    ZT1 = P["TUBE_FRONT_Z"]
    A.asm = "Housing"
    # ---------------------------------------------------------------- shell, bulkhead, front plate, trim bands
    slots = []
    for sy in (1, -1):
        for sxv in (1, -1):
            for xv in (58.0, 131.0, 204.0):
                xc = sxv * xv
                for k in range(8):
                    slots.append(prism_xz(rect(xc - 34, 16 + 13 * k, xc + 34, 22 + 13 * k), sy * RH - 12, sy * RH + 12, r=2.9))
    sh = obround(XA, RH, ZH0, ZH1).cut(obround(XA, RH - WALL, ZH0 - 1, ZH1 + 1)).cut(compound(slots))
    A.add("Housing_Shell", sh, "fixed", "alu", look="paint_white|flocking@shell",
          note="3 mm 5052 sheet rolled to an obround, one welded seam on the bottom centre line; 96 ventilation slots; "
               "powder-coated white outside, flocked inside")
    G.vent_slots = len(slots)
    bh = obround(XA, R_PLATE, ZBB, ZBF)
    for sx in (1, -1):
        bh = bh.cut(cyl((sx * XA, 0, ZBB - 1), (sx * XA, 0, ZBF + 1), 32.0))
        for sy in (1, -1):
            bh = bh.cut(cyl((sx * XA, sy * FAN_Y, ZBB - 1), (sx * XA, sy * FAN_Y, ZBF + 1), FAN / 2 - 3.0))
    # rev L (P5-ENV-6): six 5 mm drains in the annulus outside the jet pans (two at the bottom edge, so they serve the horizon and the zenith park),
    # and two 4 mm drains from the low point of each jet-plate plenum; each with a breather / drain plug (BOM line, HUMAN part)
    G.drains = [(sx * 120.0, sy * 228.0, 2.5) for sx in (1, -1) for sy in (1, -1)] + [(457.0, 0.0, 2.5), (-457.0, 0.0, 2.5)]
    G.drains += [(sx * (XA + dx), -178.7, 2.0) for sx in (1, -1) for dx in (-47.9, 47.9)]
    bh = bh.cut(compound([cyl((dx_, dy_, ZBB - 1), (dx_, dy_, ZBF + 1), r_) for (dx_, dy_, r_) in G.drains]))
    if len(bh.Solids) == 1:
        bh = bh.Solids[0]                                         # a flat solid: deep compounds overflow the stack when the part is moved
    A.add("Housing_Bulkhead", bh, "fixed", "alu", look="alu_black",
          note="12 mm 6061-T651 tooling plate, both faces machined; the reference for both primary cells and the fold-optics bridge; rev L (P5-ENV-6): "
               "6 drains 5 mm in the annulus outside the pans and 2 x 2 drains 4 mm from the jet-plate plenums, each with a breather / drain plug")
    fp = obround(XA, R_PLATE, Z_FP0, ZH1)
    for sx in (1, -1):
        fp = fp.cut(cyl((sx * XA, 0, Z_FP0 - 1), (sx * XA, 0, ZH1 + 1), TRI + 0.5))
    A.add("Housing_FrontPlate", fp, "fixed", "alu", look="alu_black", note="10 mm plate; the two tube flanges bolt to it")
    for nm, z0, z1 in (("Housing_TrimRear", ZH0, ZH0 + 9.0), ("Housing_TrimFront", ZH1 - 9.0, ZH1)):
        A.add(nm, obround(XA, RH + 1.25, z0, z1).cut(obround(XA, RH, z0 - 1, z1 + 1)), "fixed", "alu", look="alu_black",
              note="1.25 mm black anodised band; held by the rim screws")
    k = 0
    for nm, plate, band, zc in (("Bulkhead", "Housing_Bulkhead", "Housing_TrimRear", (ZBB + ZBF) / 2),
                                ("FrontPlate", "Housing_FrontPlate", "Housing_TrimFront", ZH1 - 5.0)):
        k = 0
        for sx in (1, -1):
            for a in RIM_ANGLES:
                aa = math.radians(a if sx > 0 else 180 - a)
                k += 1
                F.screw(f"Scr_{nm}_{k:02d}", "fixed", (sx * XA + (RH + 1.25) * math.cos(aa), (RH + 1.25) * math.sin(aa), zc),
                        (-math.cos(aa), -math.sin(aa), 0), 4, 12, std="ISO 7380-1", through=[band, "Housing_Shell"], into=plate, gap=0.25)
        for x in RIM_X:
            for sy in (1, -1):
                k += 1
                F.screw(f"Scr_{nm}_{k:02d}", "fixed", (x, sy * (RH + 1.25), zc), (0, -sy, 0), 4, 12, std="ISO 7380-1",
                        through=[band, "Housing_Shell"], into=plate, gap=0.25)      # the plate is 0.2 mm smaller than the shell: a sliding fit
    for sy, nm in ((1, "Top"), (-1, "Bottom")):
        for sxv, tg in ((1, "L"), (-1, "R")):
            y1 = sy * (RH - WALL)
            ms = box(sxv * 131.0 - 111.0, sxv * 131.0 + 111.0, min(y1, y1 - sy * 1.2), max(y1, y1 - sy * 1.2), 5.5, 123.5)
            A.add(f"Housing_VentMesh_{nm}_{tg}", ms.common(obround(XA, RH - WALL, 0, 130)), "fixed", "alu_perf", look="alu_black_matte", std="Perforated aluminium sheet 1.2 mm, 40 % solid, black anodised, 222 x 118 mm",
                  note="insect mesh behind the slots")
            A.joint("bonded", f"Housing_VentMesh_{nm}_{tg}", "Housing_Shell", "acrylic foam tape all round the slot field")
    # rev J (P3-DET-14): a folded 0.8 mm drip deflector 6 mm under the top slot field of each side, sloping drips off to the side walls
    yi = RH - WALL
    dfl = fuse([box(22.0, 232.0, yi - 6.8, yi - 6.0, 3.0, 126.0), box(22.0, 232.0, yi - 6.0, yi, 3.0, 3.8), box(22.0, 232.0, yi - 6.0, yi, 125.2, 126.0)])
    A.add("Housing_DripDeflector", dfl, "fixedL", "alu", look="flat_black",
          note="rev J (P3-DET-14): folded 0.8 mm 5052 tray under the top ventilation slots, open at both ends toward the side walls; "
               "drips onto M1 from the slot field 61 % -> 0 % [design intent]; some loss of vent area (cool-down re-check open)")
    A.joint("bonded", "Housing_DripDeflector", "Housing_Shell", "acrylic foam tape on its two end flanges")
    # rev L (P5-ENV-6): 0.8 mm external drip lip over each slot field (front edge of the field, z 122-136): a flange bonded on the shell and an
    # 8 mm upstand that sheds run-off at the zenith park to the sides.  The bottom lip has a 4 mm upstand: the tube rests on the 6 mm cart
    # pads with its bottom face 6 mm above the tines, and an 8 mm upstand reached the tines (rev L docking sweep, r72L out_cart.json).
    for sy, nm, hu in ((1, "Top", 8.0), (-1, "Bottom", 4.0)):
        y0_, y1_ = sy * RH, sy * (RH + 0.8)
        up0, up1 = sy * RH, sy * (RH + hu)
        lip = fuse([box(20.0, 235.0, min(y0_, y1_), max(y0_, y1_), 122.0, 136.0), box(20.0, 235.0, min(up0, up1), max(up0, up1), 122.0, 122.8)])
        A.add(f"Housing_DripLip_{nm}", lip, "fixedL", "alu", look="paint_white",
              note=f"rev L (P5-ENV-6): 0.8 mm 5052 angle, 14 x {hu:.0f} mm, over the slot field; edges broken (P5-SAF-14)")
        A.joint("bonded", f"Housing_DripLip_{nm}", "Housing_Shell", "acrylic foam tape")

    # ---------------------------------------------------------------- primary baffle (per side)
    A.asm = "Baffle"
    ZB_, RBI, RB0, zc = P["ZB"], P["RB_IN"], 31.0, 20.0
    prof = [(RB0, ZBF), (48, ZBF), (48, ZBF + 5), (RB0 + 2, ZBF + 5), (RB0 + 2, zc), (RBI + 1.2, ZB_ - 2), (RBI + 1.2, ZB_), (RBI, ZB_), (RB0, zc)]
    A.add("Baffle_Primary", lathe(prof, M=shift((XA, 0, 0))), "fixedL", "alu", look="flat_black",
          note="spun aluminium baffle tube, matt black; flange bolted to the front of the bulkhead")
    for i, a in enumerate(range(30, 360, 60)):
        F.screw(f"Scr_Baffle_{i + 1}", "fixedL", (XA + 40.5 * math.cos(math.radians(a)), 40.5 * math.sin(math.radians(a)), ZBF + 5), (0, 0, -1),
                4, 12, through=["Baffle_Primary"], into="Housing_Bulkhead")
    zF, rf = -P["B"], P["FIELD_DIA"] / 2

    def env(z):
        u = (z - zF) / (P["z2"] - zF)
        return (P["D1"] / 2 * P["p"] / P["f1"]) * u + rf + (rf / P["EFL"] * P["z2"] - rf) * u

    def rwall(z):
        return RB0 + (RBI - RB0) * (z - zc) / (ZB_ - zc)
    for i, z in enumerate((70.0, 150.0, 230.0)):
        A.add(f"Baffle_Stop_{i + 1}", lathe([(env(z) + 0.6, z), (rwall(z - 3.0), z - 3.0), (rwall(z + 0.5), z + 0.5)], M=shift((XA, 0, 0))),
              "fixedL", "alu", look="flat_black", note="knife-edge stop ring")
        A.joint("bonded", f"Baffle_Stop_{i + 1}", "Baffle_Primary", "epoxy; pushed in from the front against a scribed line")

    # ---------------------------------------------------------------- carbon tube with rear flange and front ring (per side)
    A.asm = "Tube"
    A.add("Tube", tube((XA, 0, ZH1), (XA, 0, ZT1), TRO, TRI), "fixedL", "cf_sandwich", look="cf_gloss|flocking@tube",
          std="CFRP / PMI foam sandwich tube, 440 mm inside, 448 mm outside, 710 mm long: 2 x 0.7 mm skins, 2.6 mm core",
          note="clear-coated outside, flocked inside")
    z0 = ZH1
    fl = lathe([(TRO, z0), (TRO + 12, z0), (TRO + 12, z0 + 12), (TRO + 4, z0 + 12), (TRO + 4, z0 + 34), (TRO, z0 + 34)],
               r=[0, 1.5, 1.5, 0, 1.5, 0], M=shift((XA, 0, 0)))
    fl = fl.cut(box(-50, 0.5, -100, 100, z0 - 1, z0 + 40))          # the two flanges would meet on the centre line: a flat leaves 1 mm between them
    A.add("Tube_RearFlange", fl, "fixedL", "alu", look="alu_black", note="bonded to the tube over 34 mm; flat on the side that faces the other tube")
    A.joint("bonded", "Tube_RearFlange", "Tube", "structural epoxy, 34 mm overlap, 0.15 mm bond gap set by glass beads")
    for i, a in enumerate(a_ for a_ in range(0, 360, 20) if a_ != 180):
        F.screw(f"Scr_TubeFlange_{i + 1:02d}", "fixedL", (XA + (TRO + 8) * math.cos(math.radians(a)), (TRO + 8) * math.sin(math.radians(a)), z0 + 12),
                (0, 0, -1), 4, 20, through=["Tube_RearFlange"], into="Housing_FrontPlate")
    ring = lathe([(TRO, 1076), (TRO + 7, 1076), (TRO + 7, 1128), (TRO, 1128)], r=[0, 1.5, 0, 0], M=shift((XA, 0, 0)))
    G.bridge_angles = (30, 90, 150, 210, 270, 330)
    for a in G.bridge_angles:
        ring = ring.fuse(rz(box(XA + TRO + 5, XA + TRO + 13, -8, 8, 1114, 1128), a))
    try:
        ring = ring.removeSplitter()
    except Exception:
        pass
    A.add("Tube_FrontRing", ring, "fixedL", "alu", look="alu_black",
          note="bonded to the tube; takes the spider studs and, on six lugs, the front bridge screws")
    A.joint("bonded", "Tube_FrontRing", "Tube", "structural epoxy, 52 mm overlap")

    # ---------------------------------------------------------------- front bridge
    A.asm = "Front_Bridge"
    R_FB = TRO + 15
    fb = obround(XA, R_FB, 1128.0, 1153.0)
    for sx in (1, -1):
        fb = fb.cut(cyl((sx * XA, 0, 1127), (sx * XA, 0, ZT1 + 0.2), TRO + 0.3)).cut(cyl((sx * XA, 0, ZT1), (sx * XA, 0, 1154), TRI - 0.6))
    # lightening pockets from behind in the two webs between the tubes: 5 mm front skin, 5 mm walls, a centre rib,
    # and a solid boss round every screw
    RS = TRO + 8.0                                               # screw circle of the bridge-to-ring joint
    pk = obround(XA, R_FB - 5.0, 1127.0, 1148.0).common(box(-XA, XA, -400, 400, 1126, 1149)).cut(box(-6, 6, -400, 400, 1126, 1149))
    for sx in (1, -1):
        pk = pk.cut(cyl((sx * XA, 0, 1126), (sx * XA, 0, 1149), TRO + 5.3))
        for a in G.bridge_angles:
            aa = math.radians(a)
            pk = pk.cut(cyl((sx * XA + RS * math.cos(aa), RS * math.sin(aa), 1126), (sx * XA + RS * math.cos(aa), RS * math.sin(aa), 1149), 8.0))
    for (tx, ty) in TMD_FRONT_SCREWS:                                # rev J (P3-STR-12): solid bosses under the damper screws
        pk = pk.cut(cyl((tx, ty, 1126), (tx, ty, 1149), 8.0))
    G.tooling_balls = ((-70.0, 205.0), (70.0, 205.0), (0.0, -220.0))   # rev L (P5-PRD-5): three 6 mm H7 x 8 holes for tooling balls, on bosses
    pk = pk.cut(compound([cyl((tx, ty, 1126), (tx, ty, 1149), 7.0) for (tx, ty) in G.tooling_balls]))
    fb = fb.cut(pk)
    fb = fb.cut(compound([cyl((tx, ty, 1145.0), (tx, ty, 1154.0), 3.0) for (tx, ty) in G.tooling_balls]))
    if len(fb.Solids) == 1:
        fb = fb.Solids[0]
    A.add("Front_Bridge", fb, "fixed", "alu", look="paint_white|flat_black@frontbridge",
          note="25 mm plate, pocketed from behind; slips over both tube ends and ties them together; rev L (P5-PRD-5): three 6 mm H7 x 8 mm holes in "
               "the front face at (-70, 205), (70, 205), (0, -220) for tooling balls (alignment fixture datum), on solid bosses")
    A.joint("fitted", "Front_Bridge", "Tube", "tube end in the bore of the bridge, 0.3 mm radial clearance", gap=0.35)
    for k, a in enumerate(G.bridge_angles):
        aa = math.radians(a)
        F.screw(f"Scr_FrontBridge_{k + 1}", "fixedL", (XA + RS * math.cos(aa), RS * math.sin(aa), 1153.0), (0, 0, -1),
                5, 30, through=["Front_Bridge"], into="Tube_FrontRing", sink=5.5)
    tuned_mass_dampers(A, F, G)

    # ---------------------------------------------------------------- cooling fans on the rear of the bulkhead (per side)
    A.asm = "Fans"
    h, kf = FAN / 2, FAN / 60.0
    for i, sy in enumerate((1, -1)):
        M = frame((XA, sy * FAN_Y, ZBB), (0, 0, -1), (1, 0, 0))                 # local z points to the rear
        hs = h - 4.25
        fr = prism_xy(rect(-h, -h, h, h), 0, FAN_T, r=5 * kf).cut(cyl((0, 0, -1), (0, 0, FAN_T + 1), h - 2.0))
        for qx in (1, -1):
            for qy in (1, -1):
                fr = fr.cut(cyl((qx * hs, qy * hs, -1), (qx * hs, qy * hs, FAN_T + 1), 2.15))
        A.add(f"Fan_Frame_{i + 1}", place(fr, M), "fixedL", "abs", look="delrin_black", unit="Fan",
              std="Axial fan 80 x 80 x 25 mm, 12 V DC, 0.22 A, 5200 rev/min, PWM, 1.46 m3/min, 87.7 Pa, 71.5 mm hole pattern "
                  "(San Ace 9GA0812P4H001 or equal; rev J, P3-STR-31: higher pressure for the jet plate; 2.64 W each at full speed, "
                  "+4.8 W for the four fans; 37 dB(A); PWM: full speed for cool-down, 25 % or off for viewing)", mass_g=62.0)
        rot = cyl((0, 0, 1.5), (0, 0, FAN_T - 2), 12.5 * kf)
        for b in range(7):
            bl = prism_xy([(11.5 * kf, -5 * kf), (26.5 * kf, -11 * kf), (27.3 * kf, 8 * kf), (11.5 * kf, 6 * kf)], -0.6, 0.6, r=2.0)
            bl = place(place(place(bl, rot_x(30.0)), shift((0, 0, FAN_T / 2))), rot_z(360.0 * b / 7))
            rot = rot.fuse(bl)
        A.add(f"Fan_Rotor_{i + 1}", place(rot, M), "fixedL", "abs", look="delrin_black", unit="Fan", mass_g=22.0, note="part of the fan")
        A.joint("bought", f"Fan_Rotor_{i + 1}", f"Fan_Frame_{i + 1}", "rotor on its bearings inside the frame", gap=3.0)
        zg = FAN_T + 1.6 + 0.8
        gd = [torus((0, 0, zg), (0, 0, 1), rg, 0.8) for rg in (9.0 * kf, 17.5 * kf, 26.0 * kf)]
        r_s = hs * math.sqrt(2)
        for q in range(4):
            a = math.pi / 4 + q * math.pi / 2
            gd.append(cyl((6 * kf * math.cos(a), 6 * kf * math.sin(a), zg + 1.6), ((r_s - 5.0) * math.cos(a), (r_s - 5.0) * math.sin(a), zg + 1.6), 0.8))
            gd.append(tube((r_s * math.cos(a), r_s * math.sin(a), FAN_T), (r_s * math.cos(a), r_s * math.sin(a), FAN_T + 1.6), 5.0, 2.2))
        A.add(f"Fan_Guard_{i + 1}", place(compound(gd), M), "fixedL", "steel", look="chrome", std="Wire finger guard for 80 mm fan, chrome plated",
              mass_g=11.0)
        for q, (qx, qy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            F.screw(f"Scr_Fan_{i + 1}_{q + 1}", "fixedL", M.multVec(V(qx * hs, qy * hs, FAN_T + 1.6)), (0, 0, 1), 4, 35,
                    through=[f"Fan_Guard_{i + 1}", f"Fan_Frame_{i + 1}"], into="Housing_Bulkhead")


def add_handles(A, F, G):
    """Two lifting handles, one per side, on the upper flank of the housing, centred on its length."""
    A.asm = "Handles"
    yh, half = 118.0, 158.0
    th = math.asin(yh / RH)
    nrm = V(math.cos(th), math.sin(th), 0)
    zc = (ZH0 + ZH1) / 2
    G.handle_z = [zc - half, zc + half]
    M = frame((XA + RH * math.cos(th), yh, zc), nrm, (0, 0, 1))                 # local x along the tube, local z outward
    outside = obround(XA, RH, ZH0 - 50, ZH1 + 50)
    bar = pipe([(-half, 0, 2.0), (-half, 0, 64), (half, 0, 64), (half, 0, 2.0)], 12.5, corner_r=26.0, wall=3.0)     # rev L (P5-SAF-11): 25 x 3 mm (rev K 22 x 2.5)
    feet = [cyl((sxx, 0, -4.0), (sxx, 0, 5.0), 24.0).fuse(cyl((sxx, 0, 5.0), (sxx, 0, 9.0), 13.0)) for sxx in (-half, half)]
    hd = place(fuse([bar] + feet), M).cut(outside)
    A.add("Lift_Handle", hd, "fixedL", "stainless", look="steel", note="rev L (P5-SAF-11): 25 x 3 mm stainless tube (rev K 22 x 2.5) welded to two turned feet; "
                                                                      "feet milled to the shell radius; rated 185 kg each (4.05 x at 182.7 kg, dvp/stage5/safety)")
    grip = lathe([(12.5, -125), (18.0, -125), (18.5, -118), (18.5, 118), (18.0, 125), (12.5, 125)], r=[0, 1.5, 1.5, 1.5, 1.5, 0])
    A.add("Lift_Handle_Grip", place(grip, frame(M.multVec(V(0, 0, 64)), (0, 0, 1), nrm)), "fixedL", "rubber", look="rubber_grip",
          std="EPDM foam grip sleeve 25 x 37 x 250 mm")
    A.joint("bonded", "Lift_Handle_Grip", "Lift_Handle", "pushed on with adhesive")
    da = math.radians(8.0)
    r1, r0 = RH - WALL, RH - WALL - 8.0
    wedge = prism_xy([(XA, 0.0), (XA + (r1 + 30) * math.cos(th - da), (r1 + 30) * math.sin(th - da)),
                      (XA + (r1 + 30) * math.cos(th + da), (r1 + 30) * math.sin(th + da))], zc - half - 30.0, zc + half + 30.0)
    dbl = obround(XA, r1, ZH0, ZH1).cut(obround(XA, r0, ZH0 - 1, ZH1 + 1)).common(wedge)
    A.add("Lift_Handle_Doubler", dbl, "fixedL", "alu", look="alu_black", note="8 mm doubler strip inside the shell; spreads the lifting load")
    A.joint("bonded", "Lift_Handle_Doubler", "Housing_Shell", "structural epoxy; the handle screws clamp it as well")
    k = 0
    for sxx in (-half, half):
        for a in (90, 210, 330):
            k += 1
            F.screw(f"Scr_Handle_{k}", "fixedL", M.multVec(V(sxx + 18.0 * math.cos(math.radians(a)), 18.0 * math.sin(math.radians(a)), 5.0)), nrm * -1.0,
                    5, 20, std="ISO 7380-1", through=["Lift_Handle", "Housing_Shell"], into="Lift_Handle_Doubler", blind=False)


def add_finder(A, F, G):
    """rev M (P6-CX-1, dvp/stage6/customer/README.md): red-dot finder on a top-centre shoe at the trunnion plane, kept fitted.  Called BEFORE the
    balance is taken (gb16_run.main), so the trunnions move onto the new centre of gravity by themselves (balance option a, D-R11-4).
    Telescope frame: the shoe stands on the flat top of the housing shell (y = RH), centred on x = 0 and on the rev L trunnion plane z = 240.7."""
    A.asm = "Finder"
    z0, z1, zc = 210.7, 270.7, 240.7
    A.add("Finder_Shoe", box(-16.0, 16.0, RH, RH + 10.0, z0, z1), "fixed", "alu", look="alu_black",
          note="rev M (P6-CX-1): 6061-T6 finder shoe 32 x 10 x 60 mm, dovetail top (Vixen-style finder-foot profile, modelled as its envelope); "
               "two M4 counterbored screws into rivet nuts in the 3 mm shell")
    A.joint("seated", "Finder_Shoe", "Housing_Shell", "on the flat top of the shell; the two screws clamp it", gap=0.05)
    for i, zs in enumerate((zc - 20.0, zc + 20.0)):
        A.cut("Housing_Shell", cyl((0.0, RH - WALL - 1.0, zs), (0.0, RH + 1.0, zs), 3.05))                 # 6.1 mm hole for the rivet nut
        A.add(f"Finder_RivetNut_{i + 1}", cyl((0.0, RH - 9.0, zs), (0.0, RH, zs), 3.0), "fixed", "steel", "bought", look="steel", mass_g=1.5,
              std="Blind rivet nut M4, countersunk head, steel zinc-plated, body 6 mm, grip 0.5-3 mm (modelled as its body; head flush in a 90 deg "
                  "countersink of the shell) [HUMAN part]", note="rev M (P6-CX-1)")
        A.joint("pressed", f"Finder_RivetNut_{i + 1}", "Housing_Shell", "set with a rivet-nut tool", gap=0.1)
        F.screw(f"Scr_Finder_{i + 1}", "fixed", (0.0, RH + 10.0, zs), (0, -1, 0), 4, 10, through=["Finder_Shoe"], into=f"Finder_RivetNut_{i + 1}", sink=4.5,
                note="rev M (P6-CX-1): ISO 4762 M4 x 10 A2-70 in a counterbore of the shoe, under the foot of the sight")
    A.add("Finder_Sight", box(-17.0, 17.0, RH + 10.0, RH + 44.0, zc - 35.0, zc + 35.0), "fixed", "alu", "bought", look="alu_black_matte", mass_g=120.0,
          std="Red-dot finder (reflex sight) with dovetail foot, envelope 34 x 34 x 70 mm, <= 0.12 kg, <= 2 MOA dot, >= 620 nm, dimmable, own cell "
              "[ASSUME envelope and mass until H-R11-2; HUMAN product choice]",
          note="rev M (P6-CX-1): kept fitted; alignment budget P99.7 4.46 arcmin vs 8.79 [CALC, dvp/stage6/customer]")
    A.joint("clamped", "Finder_Sight", "Finder_Shoe", "dovetail foot clamped in the shoe by its thumbscrew", gap=0.05)
    A.add("Finder_Cap", cyl((0.0, RH + 27.0, zc + 35.0), (0.0, RH + 27.0, zc + 39.0), 14.0), "fixed", "rubber", "bought", look="rubber", mass_g=5.0,
          std="Tethered cap over the front window of the sight, EPDM [HUMAN part]", note="rev M (P6-CX-1, hazard H03): fitted in daylight")
    A.joint("seated", "Finder_Cap", "Finder_Sight", "pushed on; tether to the foot", gap=0.05)
    from gb16_lib import label_on
    A.asm = "Labels"
    label_on(A, "Lbl_L18", "Finder_Sight", "fixed", V(17.0, RH + 27.0, zc), 50.0, 20.0, (0, 1, 0),
             "L18 NEVER point at the Sun - finder cap ON in daylight (on the left side of the sight; hazard H03)")


def add_trunnions(A, F, G, y_cg, z_cg):
    """Altitude trunnions on the centre of gravity of the tube assembly (so it balances at every altitude)."""
    A.asm = "Trunnions"
    xs = XA + RH
    M = frame((xs, y_cg, z_cg), (1, 0, 0), (0, 1, 0))                           # local z outward along +x
    outside = obround(XA, RH, ZH0 - 50, ZH1 + 50)
    fl = lathe([(0, -15.0), (78, -15.0), (78, 12.0), (46, 12.0), (46, 25.0), (0, 25.0)], r=[0, 0, 2.0, 2.0, 2.0, 0])
    fl = fl.cut(cyl((0, 0, 8.0), (0, 0, 26.0), 30.0))
    A.add("Trunnion_Flange", place(fl, M).cut(outside), "fixedL", "alu", look="alu_black",
          note="6061-T6; inner face milled to the 240 mm radius of the shell; bore 60 H7 for the shaft")
    A.add("Trunnion_Shaft", place(tube((0, 0, 8.0), (0, 0, 100.0), 30.0, 19.0), M), "fixedL", "stainless", look="steel",
          note="60 mm ground stainless journal (h6), 38 mm bore; pressed 17 mm into the flange")
    A.joint("pressed", "Trunnion_Shaft", "Trunnion_Flange", "60 H7 / s6 press fit, 17 mm; three cone-point set screws in dimples")
    for i, a in enumerate((90, 210, 330)):
        aa = math.radians(a)
        tp = M.multVec(V(29.0 * math.cos(aa), 29.0 * math.sin(aa), 18.5))
        dn = M.multVec(V(-math.cos(aa), -math.sin(aa), 0)) - M.multVec(V(0, 0, 0))
        A.cut("Trunnion_Shaft", cyl(tp - dn * 1.05, tp + dn * 0.01, 3.0))                      # dimple
        F.setscrew(f"Scr_TrunnionShaft_{i + 1}", "fixedL", tp, dn, 6, 12, into="Trunnion_Flange", std="ISO 4027",
                   bears_on="Trunnion_Shaft", note="point sits in a 1 mm dimple in the shaft")
    # the inner ring of each altitude bearing is held between a sleeve (against the trunnion flange) and a spacer (under the hub)
    A.add("Trunnion_Sleeve", place(tube((0, 0, 25.0), (0, 0, 72.0), 34.0, 30.0), M), "fixedL", "stainless", look="steel",
          note="distance sleeve on the journal, between the trunnion flange and the inner ring of the altitude bearing; ground to length")
    A.joint("fitted", "Trunnion_Sleeve", "Trunnion_Shaft", "slides on the 60 mm journal", gap=0.02)
    A.joint("seated", "Trunnion_Sleeve", "Trunnion_Flange", "against the face of the flange")
    A.add("Trunnion_Spacer", place(tube((0, 0, 90.0), (0, 0, 100.0), 34.0, 30.0), M), "fixedL", "stainless", look="steel",
          note="between the inner ring of the bearing and the hub on the end of the trunnion: the hub screws clamp sleeve, bearing and spacer")
    A.joint("fitted", "Trunnion_Spacer", "Trunnion_Shaft", "slides on the 60 mm journal", gap=0.02)
    r1 = RH - WALL
    sad = obround(XA, r1, ZH0, ZH1).cut(obround(XA, r1 - 12.0, ZH0 - 1, ZH1 + 1)).common(place(cyl((0, 0, -80), (0, 0, 10), 74.0), M))
    # base_iter (P3-TUB-2): the saddle follows the trunnion axis (on the centre of gravity); keep it 1 mm clear of the lifting-handle
    # doubler above it (the r 74 saddle had 0.1 mm at the rev J centre of gravity and touched it when the cell base got lighter)
    try:
        bb = A.get("Lift_Handle_Doubler").shape.BoundBox
        sad = sad.cut(box(bb.XMin - 50.0, bb.XMax + 50.0, bb.YMin - 1.0, bb.YMax + 50.0, bb.ZMin - 50.0, bb.ZMax + 50.0))
    except Exception:
        pass
    A.add("Trunnion_Saddle", sad, "fixedL", "alu", look="alu_black", note="12 mm saddle plate inside the shell, turned to its radius; tapped M8")
    A.joint("bonded", "Trunnion_Saddle", "Housing_Shell", "structural epoxy; the eight trunnion screws clamp it as well")
    for i, a in enumerate(range(0, 360, 45)):
        aa = math.radians(a + 22.5)
        F.screw(f"Scr_Trunnion_{i + 1}", "fixedL", M.multVec(V(62 * math.cos(aa), 62 * math.sin(aa), 12.0)), (-1, 0, 0), 8, None,
                through=["Trunnion_Flange", "Housing_Shell"], into="Trunnion_Saddle", washer="ISO 7092", blind=False)
    # rev J (P3-DET-6): the two trunnion flanges are bored on a common arbor through both sides of the housing and then pinned:
    # two 8 mm dowels per flange (at +-90 degrees, between the screws), reamed through flange and shell into the saddle
    for i, a in enumerate((90.0, 270.0)):
        aa = math.radians(a)
        F.dowel(f"Dowel_Trunnion_{i + 1}", "fixedL", M.multVec(V(62 * math.cos(aa), 62 * math.sin(aa), 12.0)), M.multVec(V(62 * math.cos(aa), 62 * math.sin(aa), -13.0)), 8,
                press=["Trunnion_Saddle"], slide=["Trunnion_Flange", "Housing_Shell"],
                note="rev J (P3-DET-6): reamed 8 H7 with both flanges on one arbor through the two bearing bores, so the trunnion axes stay coaxial")
    # rev J (P3-FW-9): altitude hard stop.  A steel dog keyed in a 3 mm pocket of the flange face meets a fixed anvil on the inner face of
    # the fork arm (gb16_drives.alt_stops) at -5 and +95 degrees; dog and anvils lie below the axis, clear of the lift-out path.
    b_ = STOP_BETA
    dog = place(box(71.0, 88.0, -8.0, 8.0, 9.0, 28.0), rot_z(b_))                # outside the circle of the flange screws (heads to r 69.5)
    A.add("Trunnion_StopDog", place(dog, M), "fixedL", "steel", look="steel", fit=["Trunnion_Flange"],
          note="rev J (P3-FW-9): hardened steel dog, 17 x 16 x 16 mm proud of the flange (overhangs its rim by 10 mm), keyed 3 mm into it; 3 mm polyurethane 90 Shore A pad bonded "
               "on each contact face; stop rated >= 120 N.m (about 3 x the 38 N.m the altitude clutch can reach)")
    # rev K (P4-INT-1): the 3 mm polyurethane pads on both contact faces of the dog, modelled as soft parts
    for i, (y_a, y_b) in enumerate(((8.0, 11.0), (-11.0, -8.0))):
        A.add(f"Pad_StopDog_{i + 1}", place(place(box(71.0, 88.0, y_a, y_b, 12.0, 28.0), rot_z(b_)), M), "fixedL", "rubber", "soft",
              std="Polyurethane pad 90 Shore A, 3 mm, bonded (contact face of the altitude stop dog)", note="rev K (Stage 4 P4-INT-1): modelled")
        A.joint("bonded", f"Pad_StopDog_{i + 1}", "Trunnion_StopDog", "polyurethane adhesive")
    for i, t_ in enumerate((-4.5, 4.5)):
        q_ = rot_z(b_).multVec(V(74.5, t_, 28.0))
        F.screw(f"Scr_TrunnionStopDog_{i + 1}", "fixedL", M.multVec(q_), (-1, 0, 0), 4, 25,
                through=["Trunnion_StopDog"], into="Trunnion_Flange", sink=4.0, grade="12.9")
    tube_labels(A, y_cg, z_cg)


def tube_labels(A, y_cg, z_cg, alt=38.0, h=1500.0):
    """rev L (P5-SAF-18, P5-SAF-5): the product labels on the tube assembly (dvp/stage5/safety/labels/LABELS.md section 1).  Their places are
    given there in the floor frame of the model (altitude 38 deg, axis at 1500 mm); they are taken back to the telescope frame here.  fixedL:
    each one is drawn on the left and mirrored to the right."""
    from gb16_lib import label_on
    A.asm = "Labels"
    Mp = shift((0, 0, h)).multiply(rot_x(90.0 - alt).multiply(shift((0, -y_cg, -z_cg)))).inverse()
    tel = lambda x, y, z: Mp.multVec(V(x, y, z))
    # L1: LABELS.md gives floor (150, 384.7, 1213), 70 x 35 landscape; there it lies over four back-plate screw heads (rev L build:
    # Scr_BackPlate_15/17/19/21, 0.1 mm3 each).  Moved to the clear field between the screw columns at x 166.5 and 218.5 and turned
    # upright (35 wide x 70 high, centre x 192 in the telescope frame) - a recorded deviation from LABELS.md.
    label_on(A, "Lbl_L1", "Optics_BackPlate", "fixedL", V(192.0, 0.0, -216.5), 35.0, 70.0, (0, 1, 0),
             "L1 DANGER - NEVER look at or near the Sun through this instrument (left and right of the eyepieces)")
    # L2: LABELS.md gives the outer face of each front ring at the top (x +-235, floor y -870, z 2235); on the 25 mm bridge only ~24 mm of
    # face is left above the opening there, and the first placement reached into the aperture (Blender ray trace: 58 rays hit Lbl_L2).
    # Moved to the solid web between the two openings at the bottom edge: 80 x 25, centre (+-52, -220) on the front face (z 1153), below
    # the front damper TMD_Front_Y (y >= -200), beside the tooling-ball hole at (0, -220), openings at |x| >= 189 at that height - a
    # recorded deviation from LABELS.md.
    label_on(A, "Lbl_L2", "Front_Bridge", "fixedL", V(52.0, -220.0, 1153.5), 80.0, 25.0, (0, 1, 0), "L2 DANGER - SUN: cover both apertures in daylight")
    label_on(A, "Lbl_L4", "Lift_Handle_Grip", "fixedL", tel(517.0, 137.0, 1570.0), 120.0, 20.0, (1, 0, 0),
             "L4 LIFT POINT - rated 185 kg each. Tube 91 kg: lift with 4 people, 2 per side, or use the cart")
    label_on(A, "Lbl_L5", "Housing_Shell", "fixedL", V(XA + RH, 60.0, 60.0), 90.0, 30.0, (0, 1, 0),
             "L5 91 kg - TUBE ASSEMBLY. Two or more people. Move on the cart only (on the side of the housing, below the handle and behind the trunnion)")


STOP_BETA = -150.0      # rev K (Stage 4 P4-INT-2: turned -15 deg with the anvils, so the dog clears the -5 deg anvil while the pier lifts at docking; rev J -135); rev J (P3-FW-9): angle of the stop dog in the trunnion frame (from tel +y toward tel +z); floor angle = beta + 90 - altitude
