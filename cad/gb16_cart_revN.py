"""
gb16_cart_revN.py -- rev N of gb16_cart.py (27 December 2026): rev N tube weight; two more pads under the back of the housing, so that the tube also
stays put without its carbon cage (OI-126); texts of the labels.  gb16_cart.py is the released rev M.

rev L (rev J P3-TUB-4, D-012; rev K Stage 4 P4-INT-3: tines 80 mm higher; rev L P5-SAF-10c: low axis 1384 mm, labels L6/L7,
end caps P5-SAF-14, ramps OI-066): transfer cart for the one-piece tube assembly.

ROUND 19 (28 December 2026, housing-lift study): the cart carries the MIRROR HOUSING WITHOUT ITS CAGE, 40 mm higher than before.
  Off: cage off, tube level, altitude lock in; column up 200 mm; cart in until the V-block touches the column, casters locked; column down 20 mm, the
  housing rests on the four pads; open the two red levers; column right down (180 mm); strap; roll out.  On: the same backwards.
  With the cage and the camera on, the camera case hits the left cradle on the way in.
What follows is the text of the older revisions, for the one-piece tube with bearing caps.

The tube stays one piece (D-012).  It lives on this cart, lying at altitude 0 (optical axes horizontal, front toward -Y), held under
the flat bottom of the M1 housing by two tines.  Docking and lifting method:
  1. lower the pier fully (altitude axis 1384 mm [CALC, CAD: the pier flange lands on the column collar; rev K text 1376 mm, dvp/stage5/safety
     calcs C_column]), turn the fork across the path of the cart and
     take off the two bearing caps; rev L (D-029): the -5 deg docking anvil is NOT fitted while docking (fitted after, docking checklist);
  2. roll the cart in from the observer's side (+Y) until its V-block meets the outer lifting column: the V centres it across and
     stops it along; the trunnion axis is then over the bearing seats, 140 mm above them (rev K, P4-INT-3: the trunnions and the
     altitude drive hub clear the drive plate on the right arm during the roll-in, 9.0 mm [SIM, Stage 4 R7.2]; rev J 60 mm clashed);
  3. raise the pier with its own lifting column (400 mm stroke, 3000 N or more): the bearings take the trunnions after 140 mm and lift
     the tube 20 mm clear (160 mm of the 400 mm stroke); put the caps on; roll the cart out.  The cart has no lift of its own.
Floor frame of the mount: Z up, pier axis at (0, -330), altitude axis along X.  Run with freecadcmd; writes cad/out/*Cart_rev<REV>*.
"""
import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
from gb16_lib import V, box, cyl, fuse, density, prism_yz, com  # noqa: E402

REV = "N"
OUT = os.path.join(HERE, "out")
Y_PIER = -330.0
H_LOW = 1384.0                     # lowest altitude-axis height of the pier: the pier flange lands on the column collar (rev L, P5-SAF-10c; rev K 1376 [mount_ergo r54])
H_CART = H_LOW + 180.0             # round 19 (28 December 2026, was + 140): the side lugs of the housing clear the open red levers and the latch shafts of the quick release
RHS = "Steel hollow section EN 10219 S355J2H"


def rhs_x(x0, x1, yc, zc, b, h, t):
    """Rectangular hollow section along x, width b (y), height h (z), wall t."""
    return box(x0, x1, yc - b / 2, yc + b / 2, zc - h / 2, zc + h / 2).cut(box(x0 - 1, x1 + 1, yc - b / 2 + t, yc + b / 2 - t, zc - h / 2 + t, zc + h / 2 - t))


def rhs_y(xc, y0, y1, zc, b, h, t):
    return box(xc - b / 2, xc + b / 2, y0, y1, zc - h / 2, zc + h / 2).cut(box(xc - b / 2 + t, xc + b / 2 - t, y0 - 1, y1 + 1, zc - h / 2 + t, zc + h / 2 - t))


def rhs_z(xc, yc, z0, z1, b, h, t):
    return box(xc - b / 2, xc + b / 2, yc - h / 2, yc + h / 2, z0, z1).cut(box(xc - b / 2 + t, xc + b / 2 - t, yc - h / 2 + t, yc + h / 2 - t, z0 - 1, z1 + 1))


def main():
    # masses and centres of gravity of the current model (kg, mm), taken from the internal calculation records
    m_ota = 97.379                                     # tube assembly without the drive and encoder parts that stay on the fork
    y_cg_t, z_cg_t = 11.1, 240.7                       # altitude axis in the telescope's frame
    # at altitude 0: telescope (x, y, z) -> floor (x, -(z - z_cg), y - y_cg + H)
    z_bottom = H_CART + (-240.0 - y_cg_t)              # flat bottom of the M1 housing (tel y = -240)
    zt = z_bottom - 6.0                                # top of the tines (under 6 mm pads)
    parts = []

    def add(name, shape, mat, kind="made", std="", mass_g=None, note=""):
        m = mass_g if mass_g is not None else shape.Volume * density(mat) / 1000.0
        parts.append(dict(name=name, shape=shape, mat=mat, kind=kind, std=std, mass_g=m, note=note))

    zf = 175.0                                         # centre line of the base frame (80 x 40 sections, lying)
    YF, YR = -60.0, 1000.0                              # front and rear of the base frame
    XH = 320.0
    add("Cart_Frame_Side_L", rhs_y(XH - 20, YF, YR, zf, 40, 80, 3), "steel", std=f"{RHS} 80 x 40 x 3, welded frame")
    add("Cart_Frame_Side_R", rhs_y(-XH + 20, YF, YR, zf, 40, 80, 3), "steel", std=f"{RHS} 80 x 40 x 3")
    add("Cart_Frame_Front", rhs_x(-XH + 40, XH - 40, YF + 20, zf, 40, 80, 3), "steel", std=f"{RHS} 80 x 40 x 3")
    add("Cart_Frame_Rear", rhs_x(-XH + 40, XH - 40, YR - 20, zf, 40, 80, 3), "steel", std=f"{RHS} 80 x 40 x 3")
    add("Cart_Frame_Cross", rhs_x(-XH + 40, XH - 40, 630.0, zf, 40, 80, 3), "steel", std=f"{RHS} 80 x 40 x 3")
    # mast: two uprights 80 x 80 x 4 at Y 630, carrying the two tines; diagonal braces to the rear corners
    ym = 630.0
    for sx, tg in ((1, "L"), (-1, "R")):
        add(f"Cart_Mast_{tg}", rhs_z(sx * 150.0, ym, zf + 40, zt, 80, 80, 4), "steel", std=f"{RHS} 80 x 80 x 4")
        add(f"Cart_Tine_{tg}", rhs_y(sx * 150.0, -130.0, ym - 40, zt - 50, 60, 100, 4), "steel", std=f"{RHS} 100 x 60 x 4, cantilever tine")
        add(f"Cart_Pad_{tg}", box(sx * 150.0 - 30, sx * 150.0 + 30, -80.0, 80.0, zt, zt + 6.0), "delrin", std="UHMW-PE pad 160 x 60 x 6 mm, bonded")
        # rev N (OI-126): second pad, telescope z -56 .. +8, clear of the strap. Without the cage the centre of gravity is 213 mm behind the trunnions, past the first pad
        add(f"Cart_PadRear_{tg}", box(sx * 150.0 - 30, sx * 150.0 + 30, z_cg_t - 8.0, z_cg_t + 56.0, zt, zt + 6.0), "delrin", std="UHMW-PE pad 64 x 60 x 6 mm, bonded",
            note="rev N (OI-126): carries the back of the housing when the carbon cage is off; same height as Cart_Pad within 0.5 mm")
        brace = prism_yz([(ym + 40, zt - 300), (ym + 40, zt - 260), (YR - 40, zf + 40), (YR - 40, zf)], sx * 150.0 - 20, sx * 150.0 + 20)
        add(f"Cart_Brace_{tg}", brace, "steel", std="Steel flat 40 x 40 (drawn solid; tube 40 x 40 x 3 in the drawing)",
            mass_g=None)
        # retaining strap posts at the rear end of the housing
    add("Cart_Strap", box(-200, 200, 300.0, 340.0, zt, zt + 2.0), "rubber", kind="bought", std="Ratchet strap 25 mm with padded saddle, 2 off", mass_g=600.0,
        note="holds the tube on the tines while rolling; removed before the pier is raised")
    # docking arm and V-block against the outer lifting column (r 104 mm) at Z 280 .. 320, under the lift control box
    add("Cart_DockArm", box(-15, 15, -205.0, YF, 280.0, 320.0).fuse(box(-15, 15, YF, YF + 40, zf - 40, 320.0)), "steel", std="Steel flat 30 x 40, welded")
    vb = box(-95, 95, -265.0, -205.0, 280.0, 320.0).cut(cyl((0, Y_PIER, 270), (0, Y_PIER, 330), 104.5))
    add("Cart_DockV", vb, "delrin", std="PA6 V-block, 90 degree faces on the 208 mm column", note="centres the cart across and stops it along")
    # four swivel casters 125 mm with brakes
    for k, (cx, cy) in enumerate(((270, -20), (-270, -20), (270, 960), (-270, 960))):
        add(f"Cart_Caster_{k + 1}", fuse([box(cx - 40, cx + 40, cy - 35, cy + 35, 135.0, 141.0), cyl((cx, cy, 62.5), (cx, cy, 135.0), 22.0),
                                          cyl((cx - 20, cy, 62.5), (cx + 20, cy, 62.5), 62.5)]),
            "rubber", kind="bought", mass_g=1500.0, std="Swivel caster with total brake, wheel 125 x 40 mm, 150 kg, height 165 mm [HUMAN part choice]")
    add("Cart_PushHandle", fuse([rhs_z(sx * 250.0, YR - 20, zf + 40, 1050.0, 30, 30, 2) for sx in (1, -1)] + [cyl((-265, YR - 20, 1050), (265, YR - 20, 1050), 15.0)]),
        "steel", std="Steel tube 30 x 30 x 2 and 30 mm bar")
    # rev L (P5-SAF-14): plastic end caps on the open tube ends (frame sides front and rear, tine tips)
    for sx in (1, -1):
        add(f"Cart_EndCap_Side{'L' if sx > 0 else 'R'}_F", box(sx * (XH - 20) - 20, sx * (XH - 20) + 20, YF - 2.0, YF, zf - 40, zf + 40), "delrin", kind="bought",
            std="PE end cap for RHS 80 x 40, 2 mm head", note="rev L (P5-SAF-14)")
        add(f"Cart_EndCap_Side{'L' if sx > 0 else 'R'}_R", box(sx * (XH - 20) - 20, sx * (XH - 20) + 20, YR, YR + 2.0, zf - 40, zf + 40), "delrin", kind="bought",
            std="PE end cap for RHS 80 x 40, 2 mm head", note="rev L (P5-SAF-14)")
        add(f"Cart_EndCap_Tine{'L' if sx > 0 else 'R'}", box(sx * 150.0 - 30, sx * 150.0 + 30, -132.0, -130.0, zt - 100, zt), "delrin", kind="bought",
            std="PE end cap for RHS 100 x 60, 2 mm head", note="rev L (P5-SAF-14)")
    # rev L (P5-SAF-18): labels L6 and L7 (cart) on the outer faces of the frame
    add("Lbl_L6", box(XH + 0.05, XH + 0.25, 470.0 - 60.0, 470.0 + 60.0, zf - 20.0, zf + 20.0), "delrin", kind="bought", mass_g=1.4,
        std="Product label, 0.2 mm polyester, 120 x 40 mm [HUMAN supplier]", note="rev L (P5-SAF-18): L6 CART + HOUSING 149 kg. Cage off. Two people. Housing strapped. "
        "Max. slope 5 deg [ASSUME]. Lock casters before docking")
    add("Lbl_L7_Cart", box(-XH - 0.25, -XH - 0.05, 470.0 - 30.0, 470.0 + 30.0, zf - 10.0, zf + 10.0), "delrin", kind="bought", mass_g=0.4,
        std="Product label, 0.2 mm polyester, 60 x 20 mm [HUMAN supplier]", note="rev L (P5-SAF-18): L7 CART 78 kg - two people")
    # rev L (OI-066, D-026): three caster ramps for the mount (a 10 mm step; drawn 12 mm high, 1:6, 72 mm run, 80 mm wide), shipped in carton C,
    # drawn here beside the cart (not in use)
    for k in range(3):
        x0 = 420.0 + 100.0 * k
        add(f"Acc_Ramp_{k + 1}", prism_yz([(0.0, 0.0), (90.0, 0.0), (90.0, 12.0), (72.0, 12.0)], x0, x0 + 80.0),
            "delrin", kind="bought", std="Caster ramp, HDPE, 80 x 90 x 12 mm, 1:6 slope over 72 mm, 18 mm landing, anti-slip base [HUMAN part]",
            note="rev L (OI-066, D-026): for a 10 mm step; one per caster of the mount; push per wheel about W/6 + 0.02 W (dvp/stage3/mount_ergo r56 method)")

    m_cart = sum(p["mass_g"] for p in parts) / 1000.0
    mom = V(0, 0, 0)
    for p in parts:
        mom += com(p["shape"]) * (p["mass_g"] / 1000.0) if p["shape"].Volume > 0 else V(0, 0, 0)
    cg_cart = mom * (1.0 / m_cart)
    cg_ota = V(0.0, 0.0, H_CART)                      # the trunnion axis is through the tube's centre of gravity (gb16_run)
    m_tot = m_ota + m_cart
    cg_tot = (cg_cart * m_cart + cg_ota * m_ota) * (1.0 / m_tot)
    # static tip-over angles about the caster contact lines (wheel contact = caster axis, conservative: swivel offset ignored)
    xs, yf, yr = 270.0, -20.0, 960.0
    tip = dict(forward=math.degrees(math.atan2(cg_tot.y - yf, cg_tot.z)), rearward=math.degrees(math.atan2(yr - cg_tot.y, cg_tot.z)),
               sideways=math.degrees(math.atan2(xs - abs(cg_tot.x), cg_tot.z)))
    # rev N: bare tube (cage off), mass and centre of gravity relative to the altitude axis, from the same records
    bt = {'kg': 73.29, 'dy_mm': 2.94, 'dz_mm': -213.3, 'moment_Nm': 153.32}
    mb, yb = bt["kg"], -bt["dz_mm"]
    ct = (cg_cart * m_cart + V(0, yb, H_CART + bt["dy_mm"]) * mb) * (1.0 / (m_cart + mb))
    y0, y1 = -80.0, z_cg_t + 56.0                       # outer edges of the front and rear pads
    f2 = mb * 9.81 * (yb + 0.0) / (z_cg_t + 24.0)       # rear pads together, load at pad centres
    M2 = max(mb * 9.81 * (ym - 40 - yb), 0) / 2 / 1000.0
    bare = dict(m_tube_kg=mb, cg_behind_trunnions_mm=yb, support_from_to_mm=[y0, round(y1, 1)], margin_to_rear_edge_mm=round(y1 - yb, 1),
                margin_with_rev_M_pads_mm=round(80.0 - yb, 1), push_down_at_rear_cover_to_tip_N=round(mb * 9.81 * (y1 - yb) / (511.0 - y1), 0),
                rear_pads_total_N=round(f2, 0), pad_pressure_MPa=round(f2 / (2 * 60 * 64), 3), tine_moment_Nm=round(M2, 1), cg_total_mm=[round(c, 1) for c in ct],
                tip_deg=dict(forward=round(math.degrees(math.atan2(ct.y - yf, ct.z)), 2), rearward=round(math.degrees(math.atan2(yr - ct.y, ct.z)), 2),
                             sideways=round(math.degrees(math.atan2(xs - abs(ct.x), ct.z)), 2)))
    # tine bending at the mast (two tines share the tube; its weight acts at Y = 0, 670 mm from the mast face)
    arm = (ym - 40) - 0.0
    M_tine = m_ota * 9.81 / 2 * arm / 1000.0                    # N.m
    b, h, t = 60.0, 100.0, 4.0
    I = (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12.0
    sigma = M_tine * 1000.0 * (h / 2) / I
    defl = (m_ota * 9.81 / 2) * arm ** 3 / (3 * 210000.0 * I)
    res = dict(rev=REV, method="pier lifting column raises the fork bearings into the trunnions (cart has no lift)", h_low_mm=H_LOW, h_cart_mm=H_CART,
               bearing_clearance_mm=round(H_CART - 47.6 - (H_LOW + 1.5), 1), m_ota_kg=round(m_ota, 2), m_cart_kg=round(m_cart, 2),
               m_total_kg=round(m_tot, 2), cg_cart_mm=[round(c, 1) for c in cg_cart], cg_total_mm=[round(c, 1) for c in cg_tot],
               tip_deg={k: round(v, 2) for k, v in tip.items()}, tine_moment_Nm=round(M_tine, 1), tine_stress_MPa=round(sigma, 1),
               tine_tip_deflection_mm=round(defl, 2), z_tine_top=round(zt, 1), tube_without_cage=bare,
               evidence=dict(masses="[CALC] geometry x density; casters and strap [EST]", tip="[CALC] rigid-body statics", tine="[CALC] beam formula"))
    json.dump(res, open(os.path.join(OUT, f"Cart_rev{REV}.json"), "w"), indent=1)
    with open(os.path.join(OUT, f"BOM_Cart_rev{REV}.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["name", "material", "kind", "mass_g", "standard", "note"])
        for p in parts:
            w.writerow([p["name"], p["mat"], p["kind"], round(p["mass_g"], 1), p["std"], p["note"]])
    doc = App.newDocument(f"GB16_Cart_rev{REV}")
    objs = []
    for p in parts:
        o = doc.addObject("Part::Feature", p["name"])
        o.Shape = p["shape"]
        objs.append(o)
    doc.recompute()
    doc.saveAs(os.path.join(OUT, f"GB16_Cart_rev{REV}.FCStd"))
    Part.export(objs, os.path.join(OUT, f"GB16_Cart_rev{REV}.step"))
    print(json.dumps(res, indent=1))


main()
