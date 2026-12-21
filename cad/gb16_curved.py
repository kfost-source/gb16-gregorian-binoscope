"""
gb16_curved.py -- mounts and adjusters of the two curved mirrors.

M1: 18-point flotation cell (18 pads, 6 triangles, 3 rocker bars).  Each rocker bar hinges on a pin in a
    yoke; each yoke is held by a sprung collimation bolt (the spring pushes the yoke forward, the bolt
    holds it back) and is kept from turning by a guide pin in a bronze bush in the bulkhead.  Four edge
    supports with safety clips locate the mirror sideways.
M2: mirror in a two-piece cell (ring with front lip, back plate held by six countersunk screws), cell on a
    spherical seat with three fine push screws and a sprung pull bolt (tilt), stage on a keyed sleeve in the
    spider hub moved by a ring nut (spacing), welded four-vane spider with tension nuts outside the tube
    (centring).  A carbon shroud tube is bonded to the cell.

Built for the L side (optical axis at x = +235); the R side is the mirror image.

Revision H: the four M1 edge supports bear 4.5 mm lower (z_B + 14 mm) through stop-limited spring plungers instead of rigid set
screws (DC-006); the M2 cell bore is 134.0 mm, 1.0 mm radial gap, with three RTV edge dots drawn (DC-007).  The reasons are in
dvp/stage2/fea_mounts/README.md, section 5.
"""
import math

from gb16_lib import (V, box, cyl, tube, sphere, prism_xy, lathe, fuse, place, rot_z, shift, COPPER, conic_cutter)


D1, R1, BLANK, EDGE_T, HOLE = 406.4, 1625.6, 412.0, 40.0, 76.0
K1 = -1.0                                     # rev K (Stage 4 P4-INT-20): M1 paraboloid (rev J drew a sphere)
R2, Z2, M2_DIA, M2_T, M2_CA, HOLDER_R = 418.616, 1054.309, 132.0, 22.0, 127.0, 69.0
K2 = -0.53778                                 # rev K (Stage 4 P4-INT-20): M2 prolate ellipsoid (rev J drew a sphere)
ZBF, ZBB = -76.0, -88.0                       # bulkhead front / back
BASE_Z0, BASE_TOP = ZBF + 3.0, ZBF + 9.0      # rev J (P3-TUB-2): underside of the cell base (on 3 mm pads) and top of its lugs
TRI_, TRO_, ZT1 = 220.0, 224.0, 1150.0        # tube inner / outer radius, front end
ZS, SHROUD_R_IN = 695.0, 67.5


def build_curved(A, F, G, rev="D"):
    XA = G.XA
    B = rev != "A"

    def rz(shape, deg):
        return place(shape, rot_z(deg, (XA, 0, 0)))

    def rp(p, deg):
        return rot_z(deg, (XA, 0, 0)).multVec(V(*p))

    def rd(d, deg):
        return rot_z(deg).multVec(V(*d))

    # ------------------------------------------------------------------------------------------------
    # M1 and its cell
    # ------------------------------------------------------------------------------------------------
    A.asm = "M1_Cell"
    sag = lambda r: r * r / (2 * R1)
    ZB = sag(BLANK / 2) - EDGE_T                                   # back of the mirror
    z_pad0 = ZB - 4.0
    z_tri0 = z_pad0 - 6.0
    z_piv0 = z_tri0 - 5.0
    z_bar0 = z_piv0 - 12.0
    zy0 = z_bar0 - 9.0
    m1 = cyl((XA, 0, ZB), (XA, 0, sag(BLANK / 2)), BLANK / 2).cut(conic_cutter((XA, 0, 0), (0, 0, 1), R1, K1, BLANK / 2 + 2.0)).cut(cyl((XA, 0, ZB - 1), (XA, 0, 20), HOLE / 2))
    A.add("M1_Mirror", m1, "fixedL", "glass", "optic", note="406.4 mm f/2 primary, 412 mm blank, 40 mm edge, fused silica; paraboloid R 1625.6 mm, K -1 (rev K: true conic face)")

    R_ = D1 / 2
    r_i, r_o = 0.38 * R_, 0.78 * R_
    r_c = (r_i + 2 * r_o * math.cos(math.radians(15))) / 3
    r_bar, half = r_c * math.cos(math.radians(30)), r_c * math.sin(math.radians(30))
    G.m1 = dict(r_bolt=r_bar, lever=1.5 * r_bar)
    bx = XA + r_bar
    zh = (z_bar0 + z_piv0) / 2
    zs0 = ZBB - 0.6                                                # rev J: rear end of the base sleeves (the thrust washers sit on it)
    (cell_base_sym if BASE_LAYOUT == "sym" else cell_base)(A, F, G, rz, rp, r_bar, zy0)
    for bi, b in enumerate((0.0, 120.0, 240.0)):
        n = bi + 1
        # rocker bar, yoke, hinge pin (built at angle 0, then turned to their place)
        bar = box(bx - 11, bx + 11, -half - 13, half + 13, z_bar0, z_piv0)
        yoke = fuse([box(bx - 17, bx + 17, -12, 15, zy0, z_bar0 - 0.8), box(bx - 17, bx - 11.6, -12, 12, zy0, z_piv0 - 2.0),
                     box(bx + 11.6, bx + 17, -12, 12, zy0, z_piv0 - 2.0)])
        A.add(f"Cell_RockerBar_{n}", rz(bar, b), "fixedL", "alu", note="12 x 22 mm bar; rocks on the hinge pin")
        A.add(f"Cell_Yoke_{n}", rz(yoke, b), "fixedL", "alu_black", note="U-shaped block; carries the hinge pin and the threaded bush of the collimation bolt")
        F.dowel(f"Cell_HingePin_{n}", "fixedL", rp((bx - 18, 0, zh), b), rp((bx + 18, 0, zh), b), 5, press=[f"Cell_Yoke_{n}"], slide=[f"Cell_RockerBar_{n}"],
                note="hinge of the rocker bar")
        # guide pin: pressed into the yoke, sliding in a bronze bush in the bulkhead
        # rev J (P3-TUB-2): the guide bush sits in the lug of the cell base (was in the bulkhead): the base is now the reference of the yokes,
        # and the 20 mm bulkhead hole for the base sleeve leaves no room for the old bush seat
        A.add(f"Cell_GuideBush_{n}", rz(tube((bx, 10.0, BASE_Z0), (bx, 10.0, BASE_TOP), 5.0, 3.0), b), "fixedL", "bronze", "bought",
              std="Sintered bronze bush 6 x 10 x 6", fit=["Cell_Base"], fit_tool=rz(cyl((bx, 10.0, BASE_Z0), (bx, 10.0, BASE_TOP), 5.0), b))
        F.dowel(f"Cell_GuidePin_{n}", "fixedL", rp((bx, 10.0, ZBF + 0.5), b), rp((bx, 10.0, ZBF + 21.0), b), 6, press=[f"Cell_Yoke_{n}"],
                note="keeps the yoke from turning; slides in the bronze bush in the cell base")
        A.joint("slide", f"Cell_GuidePin_{n}", f"Cell_GuideBush_{n}", "6 mm pin in a 6 mm bush")
        # collimation bolt: turned part with a collar on the front of the bulkhead; lock nut and knob behind it
        z_end = zy0 + 6.2
        bolt = cyl((bx, -3.0, z_end - 50.0), (bx, -3.0, z_end), 5.0).fuse(cyl((bx, -3.0, BASE_TOP), (bx, -3.0, BASE_TOP + 2.5), 6.8))
        A.cut("Housing_Bulkhead", rz(cyl((bx, -3.0, ZBB - 1), (bx, -3.0, ZBF + 1), 10.0), b), "fixedL")     # rev J: 20 mm, the base sleeve passes
        A.add(f"Cell_CollimationBolt_{n}", rz(bolt, b), "fixedL", "stainless", std="Turned bolt M10 x 1, 50 mm, with a 13.6 mm collar",
              note="the collar and the lock nut clamp it to the cell base (rev J, P3-TUB-2; was the bulkhead); one turn moves the yoke 1 mm")
        A.joint("bearing", f"Cell_CollimationBolt_{n}", "Cell_Base", "collar on the lug of the base, lock nut and thrust washer on the end of its sleeve")
        bush = tube((bx, -3.0, zy0), (bx, -3.0, z_bar0 - 0.8), 7.0, 5.0)
        A.add(f"Cell_BoltBush_{n}", rz(bush, b), "fixedL", "brass", std="Threaded bush M10 x 1, 14 mm outside, 8.2 mm long, lead-free brass CW724R or equal (rev L, P5-SAF-19) [HUMAN: supplier REACH / Prop 65 declaration]",
              fit=[f"Cell_Yoke_{n}"], fit_tool=rz(cyl((bx, -3.0, zy0 - 0.01), (bx, -3.0, z_bar0 - 0.79), 7.0), b), note="pressed and bonded into the yoke")
        A.joint("thread", f"Cell_CollimationBolt_{n}", f"Cell_BoltBush_{n}", "M10 x 1; 6.2 mm engaged at mid travel")
        A.add(f"Cell_Spring_{n}", rz(tube((bx, -3.0, BASE_TOP), (bx, -3.0, zy0), 9.5, 7.2), b), "fixedL", "steel", "bought",
              std="Wave spring, crest-to-crest, 19 mm outside x 14.4 mm inside, about 4 mm at work, 150 N at working height [HUMAN part choice] "
                  "(rev J, P3-TUB-2: the yoke now stands on the cell base, 4 mm above it; was a 19 mm coil spring from the bulkhead)",
              note="pushes the yoke forward against the bolt")
        A.joint("spring", f"Cell_Spring_{n}", "Cell_Base", "", gap=0.05)
        A.joint("spring", f"Cell_Spring_{n}", f"Cell_Yoke_{n}", "", gap=0.05)
        A.add(f"Cell_ThrustWasher_{n}", rz(tube((bx, -3.0, zs0 - 2.0), (bx, -3.0, zs0), 9.0, 5.1), b), "fixedL", "bronze", "bought",
              std="Bronze thrust washer 10 x 18 x 2")
        A.joint("seated", f"Cell_ThrustWasher_{n}", "Cell_Base")
        A.add(f"Cell_LockRing_{n}", rz(tube((bx, -3.0, zs0 - 7.0), (bx, -3.0, zs0 - 2.0), 15.0, 5.0), b), "fixedL", "alu_black",
              std="Knurled lock nut M10 x 1, 30 mm x 5 mm")
        A.joint("thread", f"Cell_LockRing_{n}", f"Cell_CollimationBolt_{n}", "M10 x 1")
        A.joint("seated", f"Cell_LockRing_{n}", f"Cell_ThrustWasher_{n}")
        A.add(f"Cell_Knob_{n}", rz(tube((bx, -3.0, zs0 - 20.0), (bx, -3.0, zs0 - 8.0), 17.0, 5.0), b), "fixedL", "alu", color=COPPER,
              std="Knurled knob 34 mm x 12 mm, 10 mm bore", note="34 mm, not 38: leaves 10 mm of finger room beside the cooling fan")
        F.setscrew(f"Scr_CellKnob_{n}", "fixedL", rp((bx, 2.0, zs0 - 14.0), b), rd((0, -1, 0), b), 4, 10, into=f"Cell_Knob_{n}", std="ISO 4027",
                   bears_on=f"Cell_CollimationBolt_{n}", note="on a flat of the bolt")
        for di, db in enumerate((-30.0, 30.0)):
            k = bi * 2 + di + 1
            a = math.radians(b + db)
            pts = [(XA + r_i * math.cos(a), r_i * math.sin(a))] + \
                  [(XA + r_o * math.cos(a + s * math.radians(15)), r_o * math.sin(a + s * math.radians(15))) for s in (-1, 1)]
            cx, cy = sum(p[0] for p in pts) / 3, sum(p[1] for p in pts) / 3
            # three-arm skeleton, not a full triangle: the cooling air from the fan behind it reaches the glass between the arms
            arms = [cyl((cx, cy, z_tri0), (cx, cy, z_pad0), 13.0)]
            for (px, py) in pts:
                la = math.hypot(px - cx, py - cy)
                nx, ny = -(py - cy) / la * 6.0, (px - cx) / la * 6.0
                arms.append(prism_xy([(cx + nx, cy + ny), (px + nx, py + ny), (px - nx, py - ny), (cx - nx, cy - ny)], z_tri0, z_pad0))
                arms.append(cyl((px, py, z_tri0), (px, py, z_pad0), 10.5))
            tri = fuse(arms)
            A.add(f"Cell_Triangle_{k}", tri, "fixedL", "alu_black",
                  note="6 mm three-arm plate (open between the arms for the cooling air); rocks on a ball; held down by the mirror, kept from turning by a pin")
            for j, (px, py) in enumerate(pts):
                A.add(f"Cell_Pad_{k}_{j + 1}", cyl((px, py, z_pad0), (px, py, ZB), 9.0), "fixedL", "ptfe", std="PTFE pad 18 mm x 4 mm")
                A.joint("bonded", f"Cell_Pad_{k}_{j + 1}", f"Cell_Triangle_{k}", "contact adhesive")
                A.joint("seated", "M1_Mirror", f"Cell_Pad_{k}_{j + 1}", "the mirror rests on its 18 pads")
            A.add(f"Cell_TriangleBall_{k}", sphere((cx, cy, (z_piv0 + z_tri0) / 2), 4.0), "fixedL", "steel", "bought", std="Bearing ball 8 mm, grade 25")
            A.fit(f"Cell_TriangleBall_{k}", f"Cell_Triangle_{k}", "seated", "90 degree cone seat")
            A.fit(f"Cell_TriangleBall_{k}", f"Cell_RockerBar_{n}", "seated", "90 degree cone seat")
            ix, iy = cx + 9.0 * math.cos(a + math.pi), cy + 9.0 * math.sin(a + math.pi)
            F.dowel(f"Cell_TrianglePin_{k}", "fixedL", (ix, iy, z_tri0 + 5.0), (ix, iy, z_tri0 - 11.0), 4, press=[f"Cell_Triangle_{k}"],
                    note="stops the triangle turning; loose in a 5 mm hole in the rocker bar")
            A.cut(f"Cell_RockerBar_{n}", cyl((ix, iy, z_piv0 - 7.0), (ix, iy, z_piv0 + 1.0), 2.5))
            A.joint("fitted", f"Cell_TrianglePin_{k}", f"Cell_RockerBar_{n}", "4 mm pin in a 5 mm hole", gap=0.6)
    for i, b in enumerate((45.0, 135.0, 225.0, 315.0)):
        n = i + 1
        px = XA + 219.0
        z_cg = ZB + 14.0          # rev H (DC-006): edge force 3 mm below the centre-of-gravity plane, where it bends the mirror least (rev G: ZB + 18.5)
        ztop = sag(BLANK / 2)
        post = fuse([cyl((px, 0, ZBF), (px, 0, ztop + 1.6), 7.0), cyl((px, 0, ZBF), (px, 0, ZBF + 5.0), 11.0)])
        post = post.cut(box(px + 6.5, px + 20, -20, 20, z_cg - 8.0, z_cg + 8.0))            # flat for the lock nut
        A.add(f"Cell_EdgePost_{n}", rz(post, b), "fixedL", "alu_black", note="14 mm post on the front of the bulkhead")
        F.screw(f"Scr_EdgePost_{n}", "fixedL", rp((px, 0, ZBB), b), (0, 0, 1), 6, 25, through=["Housing_Bulkhead"], into=f"Cell_EdgePost_{n}")
        F.dowel(f"Dowel_EdgePost_{n}", "fixedL", rp((px - 8.0, 0.0, ZBF - 4.0), b), rp((px - 8.0, 0.0, ZBF + 4.0), b), 3, press=["Housing_Bulkhead"],
                slide=[f"Cell_EdgePost_{n}"], note="sets the direction of the post; rev J (P3-DET-3): on the radial line 8 mm inboard of the post axis "
                "(was 8 mm tangential); the stop is set with a setting ring equal to the measured M1 outside diameter")
        clip = box(XA + 203.8, XA + 227.0, -8, 8, ztop + 1.6, ztop + 4.6)
        A.add(f"Cell_SafetyClip_{n}", rz(clip, b), "fixedL", "alu_black",
              note="overlaps only the uncoated 2.8 mm margin; 0.7 mm felt gap above the glass")
        F.screw(f"Scr_SafetyClip_{n}", "fixedL", rp((px, 0, ztop + 4.6), b), (0, 0, -1), 4, 12, through=[f"Cell_SafetyClip_{n}"], into=f"Cell_EdgePost_{n}")
        F.dowel(f"Dowel_SafetyClip_{n}", "fixedL", rp((px + 4.5, 0, ztop - 1.4), b), rp((px + 4.5, 0, ztop + 4.6), b), 2, press=[f"Cell_EdgePost_{n}"],
                slide=[f"Cell_SafetyClip_{n}"], note="stops the clip turning")
        # rev H (DC-006): stop-limited spring plunger, M8 x 1 body, radial through the post; its nose rests on its internal stop with
        # 80 N preload and the acetal tip is set touching the glass at 20 C, so below 80 N the support is as stiff as the rev G set
        # screw, and on cooling the force rises only along the plunger rate instead of pinching the blank
        r0, r1 = 209.8, 229.8
        A.cut(f"Cell_EdgePost_{n}", rz(cyl((XA + r0 - 0.5, 0, z_cg), (XA + r1 + 0.5, 0, z_cg), 3.4), b))         # M8 x 1 tapped (at the tap drill)
        plg = fuse([cyl((XA + r0, 0, z_cg), (XA + 225.5, 0, z_cg), 3.4), cyl((XA + 225.5, 0, z_cg), (XA + r1, 0, z_cg), 4.0)])     # thread at the tap drill inside the post
        A.add(f"Cell_EdgePlunger_{n}", rz(plg, b), "fixedL", "steel", "bought",
              std="Stop-limited spring plunger, M8 x 1 body 20 mm, flat steel nose; rev H requirement (DC-006): preload 80 N against its "
                  "internal stop, rate about 20 N/mm, at least 0.2 mm of nose travel left to the solid stop at 20 C",
              note="sets the mirror sideways and holds it at the horizon; caps the pinch force when the cell cools")
        A.joint("thread", f"Cell_EdgePlunger_{n}", f"Cell_EdgePost_{n}", "M8 x 1")
        F.nut(f"Nut_Cell_EdgePlunger_{n}", "fixedL", rp((XA + 225.5, 0, z_cg), b), rd((1, 0, 0), b), 8, std="ISO 4035", on=f"Cell_EdgePlunger_{n}",
              against=f"Cell_EdgePost_{n}", note="thin lock nut, M8 x 1 fine thread (ISO 8675)")
        A.add(f"Cell_EdgeTip_{n}", rz(cyl((XA + 206.0, 0, z_cg), (XA + 209.8, 0, z_cg), 4.5), b), "fixedL", "delrin", std="Acetal tip 9 mm x 3.8 mm",
              note="bears on the mirror edge 3 mm below its centre-of-gravity plane")
        A.joint("bonded", f"Cell_EdgeTip_{n}", f"Cell_EdgePlunger_{n}", "bonded to the nose of the plunger")
        A.joint("seated", "M1_Mirror", f"Cell_EdgeTip_{n}", "edge support, 80 N preload", gap=0.05)

    # ------------------------------------------------------------------------------------------------
    # M2: cell, tilt stage, spacing sleeve, spider
    # ------------------------------------------------------------------------------------------------
    A.asm = "M2_Assembly"
    r_g = M2_DIA / 2
    sag2 = lambda r: r * r / (2 * R2)
    z_edge = Z2 - sag2(r_g)
    ZB2 = z_edge + M2_T
    m2 = cyl((XA, 0, z_edge), (XA, 0, ZB2), r_g).cut(conic_cutter((XA, 0, Z2), (0, 0, -1), R2, K2, M2_DIA / 2 + 2.0))
    A.add("M2_Mirror", m2, "fixedL", "glass", "optic", note="132 mm blank, 127 mm clear aperture, 22 mm thick; ellipsoid R 418.616 mm, K -0.53778 (rev K: true conic face)")
    z_lip0 = z_edge - 2.6
    z_cb0, z_cb1 = ZB2 + 2.5, ZB2 + 10.5
    SH = shift((XA, 0, 0))
    r_bore = 67.0                 # rev H (DC-007): 134.0 mm bore, 1.0 mm radial gap round the glass (rev G: 133.2 mm, 0.6 mm)
    # rev J (P3-DET-10): the shroud is bonded on an 8 mm collar in front of the lip (66.0 .. 67.5 mm radius, 1.5 mm wall), not over the
    # glass, so the wall round the mirror is the full 2.0 mm (67.0 .. 69.0) and the 134.0 mm bore of DC-007 and the 138 mm outline stay
    # (built as the rev H ring plus two rings, without merging the faces: one revolved outline here makes the countersinks fail in OCC)
    cell = lathe([(M2_CA / 2, z_lip0), (SHROUD_R_IN, z_lip0), (SHROUD_R_IN, z_lip0 + 8.0), (HOLDER_R, z_lip0 + 8.0), (HOLDER_R, z_cb1),
                  (r_bore, z_cb1), (r_bore, z_lip0 + 1.5), (M2_CA / 2, z_lip0 + 1.5)], M=SH)
    cell = cell.fuse([tube((XA, 0, z_lip0), (XA, 0, z_lip0 + 8.0), HOLDER_R, SHROUD_R_IN), tube((XA, 0, z_lip0 - 8.0), (XA, 0, z_lip0), SHROUD_R_IN, 66.0)])
    A.add("M2_Cell", cell, "fixedL", "alu_black", note="ring with a front lip over a 1.5 mm margin of the mirror; the mirror goes in from behind; "
          "134.0 mm bore (1.0 mm radial gap)")
    A.add("M2_CellBack", cyl((XA, 0, z_cb0), (XA, 0, z_cb1), r_bore), "fixedL", "alu_black",
          note="8 mm back plate; the mirror is bonded to it on three RTV pads")
    for i in range(6):
        a = math.radians(30 + 60 * i)
        F.screw(f"Scr_M2Cell_{i + 1}", "fixedL", (XA + HOLDER_R * math.cos(a), HOLDER_R * math.sin(a), z_cb0 + 4.0), (-math.cos(a), -math.sin(a), 0),
                3, 8, std="ISO 10642", through=["M2_Cell"], into="M2_CellBack", note="flush with the 138 mm outline")
    for i in range(3):
        a = math.radians(90 + 120 * i)
        A.add(f"M2_Pad_{i + 1}", cyl((XA + 40 * math.cos(a), 40 * math.sin(a), ZB2), (XA + 40 * math.cos(a), 40 * math.sin(a), z_cb0), 8.0), "fixedL", "rubber", "soft",
              std="RTV silicone pad 16 mm x 2.5 mm")
        A.joint("bonded", f"M2_Pad_{i + 1}", "M2_CellBack")
    A.joint("bonded", "M2_Mirror", "M2_CellBack", "three RTV pads 16 mm x 2.5 mm, three RTV dots at the edge", gap=2.6)
    # rev H (DC-007): the three RTV edge dots that hold M2 sideways, 5 mm across, filling the 1.0 mm gap at mid-edge height
    for i, a_ in enumerate((30.0, 150.0, 270.0)):
        a = math.radians(a_)
        zd = z_edge + M2_T / 2
        A.add(f"M2_EdgeDot_{i + 1}", cyl((XA + r_g * math.cos(a), r_g * math.sin(a), zd), (XA + r_bore * math.cos(a), r_bore * math.sin(a), zd), 2.5),
              "fixedL", "rubber", "soft", std="RTV silicone dot 5 mm across, 1.0 mm thick (fills the radial gap)")
        A.joint("bonded", f"M2_EdgeDot_{i + 1}", "M2_Cell", gap=0.05)
        A.joint("bonded", f"M2_EdgeDot_{i + 1}", "M2_Mirror", gap=0.05)
    shroud = lathe([(61.0, ZS), (HOLDER_R, ZS), (HOLDER_R, z_lip0), (SHROUD_R_IN, z_lip0), (SHROUD_R_IN, ZS + 1.5), (61.0, ZS + 1.5)], M=SH)
    A.add("M2_Shroud", shroud, "fixedL", "cfrp", look="flat_black", std=f"CFRP tube 135 x 138 mm, {z_lip0 - ZS:.0f} mm long, with a 122 mm front stop ring",
          note="matt black inside and out; slips 8 mm over the front collar of the cell (rev J, P3-DET-10)")
    A.joint("bonded", "M2_Shroud", "M2_Cell", "epoxy on the 8 mm front collar of the cell")
    # rev J (P3-DET-1): low-emissivity cap over the back of the cell and the stage plate
    cap = lathe([(68.2, z_cb1), (HOLDER_R, z_cb1), (HOLDER_R, z_cb1 + 12.0), (44.0, z_cb1 + 12.0), (44.0, z_cb1 + 11.2), (68.2, z_cb1 + 11.2)], M=SH)
    A.add("M2_LowECap", cap, "fixedL", "alu", look="alu_natural", std="Spun cap 0.8 mm 1050 aluminium, 138 x 12 mm, 88 mm centre hole, bright (not anodised)",
          note="rev J (P3-DET-1): low-emissivity radiation shield over the back of the secondary; cuts the dew-heater need to 0.06-0.21 W; inside the 138 mm obstruction")
    A.joint("bonded", "M2_LowECap", "M2_Cell", "three dots of RTV on the rear face of the cell", gap=0.05)
    for i, (z, ri) in enumerate(((800.0, 58.5), (920.0, 61.5))):
        A.add(f"M2_ShroudStop_{i + 1}", lathe([(ri, z), (SHROUD_R_IN, z - 0.3), (SHROUD_R_IN, z + 3.0)], M=SH), "fixedL", "cfrp", look="flat_black",
              note="knife-edge stop ring")
        A.joint("bonded", f"M2_ShroudStop_{i + 1}", "M2_Shroud")

    z_hp0, z_hp1 = z_cb1 + 8.0, z_cb1 + 16.0
    hub0, hub1 = z_hp1 + 5.0, z_hp1 + 35.0
    A.add("M2_StagePlate", cyl((XA, 0, z_hp0), (XA, 0, z_hp1), 42.0), "fixedL", "alu_black",
          note="8 mm plate on the end of the spacing sleeve; carries the three tilt screws")
    A.add("M2_SphericalSeat", tube((XA, 0, z_cb1), (XA, 0, z_hp0), 8.5, 3.3), "fixedL", "steel", "bought",
          std="DIN 6319 - C 6.4 + D 7.1 spherical washer pair with a 3 mm shim washer", note="defines where the cell sits sideways while it tilts")
    A.joint("seated", "M2_SphericalSeat", "M2_CellBack")
    A.joint("seated", "M2_SphericalSeat", "M2_StagePlate")
    A.add("M2_PullSprings", tube((XA, 0, z_hp1), (XA, 0, z_hp1 + 2.0), 6.25, 3.1), "fixedL", "steel", "bought",
          std="DIN 2093 - A 12.5 disc spring (12.5 x 6.2 x 0.7), four in series", note="150 N at working height")
    A.joint("seated", "M2_PullSprings", "M2_StagePlate")
    F.screw("M2_PullBolt", "fixedL", (XA, 0, z_hp1 + 2.0), (0, 0, -1), 6, 25, through=["M2_StagePlate"], into="M2_CellBack", clamp=False, blind=False,
            note="sprung pull bolt of the tilt stage; reached through the hollow sleeve")
    A.joint("seated", "M2_PullBolt", "M2_PullSprings")
    for i in range(3):
        a = math.radians(90 + 120 * i)
        px, py = XA + 32 * math.cos(a), 32 * math.sin(a)
        A.add(f"M2_TiltBush_{i + 1}", tube((px, py, z_hp0), (px, py, z_hp1), 5.0, 3.0), "fixedL", "brass", "bought", unit="M2 tilt adjuster",
              std="Fine adjuster M6 x 0.25 with threaded bush (10 mm), ball tip, 30 mm, 15 mm knob", fit=["M2_StagePlate"],
              fit_tool=cyl((px, py, z_hp0 - 0.01), (px, py, z_hp1 + 0.01), 5.0))
        A.add(f"M2_TiltScrew_{i + 1}", cyl((px, py, z_cb1), (px, py, z_hp1 + 6.0), 3.0), "fixedL", "stainless", "bought", unit="M2 tilt adjuster")
        A.joint("thread", f"M2_TiltScrew_{i + 1}", f"M2_TiltBush_{i + 1}", "M6 x 0.25")
        A.add(f"M2_TiltKnob_{i + 1}", cyl((px, py, z_hp1 + 6.0), (px, py, z_hp1 + 15.0), 7.5), "fixedL", "alu", "bought", unit="M2 tilt adjuster", color=COPPER)
        A.joint("bought", f"M2_TiltKnob_{i + 1}", f"M2_TiltScrew_{i + 1}", "knob on the adjuster screw")
        A.add(f"M2_TiltPad_{i + 1}", cyl((px, py, z_cb1 - 2.0), (px, py, z_cb1), 4.0), "fixedL", "steel", std="Hardened steel pad 8 mm x 2 mm",
              fit=["M2_CellBack"])
        A.joint("seated", f"M2_TiltScrew_{i + 1}", f"M2_TiltPad_{i + 1}", "ball tip on the hardened pad")
    # rev L (P5-ENV-3): M2 transport lock: two captive M3 set screws with polyurethane tips through the stage plate at r 32, +-60 deg from the
    # top tilt screw, bearing on the cell back with no preload; red-tagged, backed off one turn at the first setup and at every re-shipment
    for i, a_ in enumerate((30.0, 150.0)):
        a = math.radians(a_)
        F.setscrew(f"M2_TransportScrew_{i + 1}", "fixedL", (XA + 32 * math.cos(a), 32 * math.sin(a), z_cb1 + 0.05), (0, 0, -1), 3, 16, into="M2_StagePlate",
                   std="ISO 4026", bears_on="M2_CellBack",
                   note="rev L (P5-ENV-3): transport lock, polyurethane tip, captive (thread-locking patch), red tag; backed off one turn at setup [manual]")
    A.add("M2_SpacingSleeve", tube((XA, 0, z_hp1), (XA, 0, hub1 + 14.0), 15.0, 10.0), "fixedL", "stainless",
          note="30 mm sleeve, M30 x 1 thread on its upper half, keyway; slides in the hub")
    for i in range(3):
        a = math.radians(30 + 120 * i)
        F.screw(f"Scr_M2Stage_{i + 1}", "fixedL", (XA + 12.5 * math.cos(a), 12.5 * math.sin(a), z_hp0), (0, 0, 1), 3, 12,
                through=["M2_StagePlate"], into="M2_SpacingSleeve", note="stage plate to the end of the sleeve")
    # split hub: the slit and the pinch screw are turned 22.5 degrees so that they fall between the vane roots
    zp = hub0 + 20.0
    xo = math.sqrt(22.0 ** 2 - 17.0 ** 2)
    PA = -22.5
    hub = tube((XA, 0, hub0), (XA, 0, hub1), 22.0, 15.03).cut(rz(box(XA - 0.5, XA + 0.5, 14.0, 23.0, hub0 - 1, hub1 + 1), PA))
    hub = hub.cut(rz(cyl((XA - xo - 1.0, 17.0, zp), (XA - 9.0, 17.0, zp), 4.0), PA)).cut(rz(cyl((XA - 9.5, 17.0, zp), (XA + 0.6, 17.0, zp), 2.25), PA))
    A.add("M2_Hub", hub, "fixedL", "stainless", look="alu_black", note="spider hub, split, with one M4 pinch screw to lock the sleeve; the four vanes are welded to it")
    A.joint("clamped", "M2_SpacingSleeve", "M2_Hub", "30 mm sleeve in the split hub; the pinch screw locks it", gap=0.05)
    F.screw("M2_PinchScrew", "fixedL", rp((XA - 9.0, 17.0, zp), PA), rd((1, 0, 0), PA), 4, 16, into="M2_Hub", note="closes the split of the hub on the sleeve")
    A.cut("M2_SpacingSleeve", box(XA + 13.9, XA + 15.1, -1.4, 1.4, hub0 - 6.0, hub1 + 1.0))                  # keyway
    F.setscrew("M2_KeyScrew", "fixedL", (XA + 14.2, 0, hub0 + 8.0), (-1, 0, 0), 4, 8, into="M2_Hub", std="ISO 4028",
               note="dog point runs in the sleeve keyway: the sleeve cannot turn")
    A.joint("slide", "M2_KeyScrew", "M2_SpacingSleeve", "dog point in the keyway", gap=0.3)
    p = A.add("M2_SpacingRing", tube((XA, 0, hub1), (XA, 0, hub1 + 8.5), 27.0, 15.0), "fixedL", "alu", std="Ring nut M30 x 1, knurled, 54 mm x 8.5 mm, engraved 100-division scale (0.01 mm per division) against an index on the hub ""(rev J, P3-STR-41: manual temperature refocus of M2, +/-0.5 mm used of the 5 mm travel; locked by the pinch screw of the hub)",
              note="one turn moves the secondary 1 mm; gravity keeps it on the hub at every altitude", color=COPPER)
    A.joint("thread", "M2_SpacingRing", "M2_SpacingSleeve", "M30 x 1")
    A.joint("seated", "M2_SpacingRing", "M2_Hub", "bears on the top of the hub")
    zv0, zv1 = hub0 + 1.0, hub1 - 1.0
    zm = (zv0 + zv1) / 2
    for i in range(4):
        b = 45 + 90 * i
        n = i + 1
        A.add(f"Spider_Vane_{n}", rz(box(XA + 22.0, XA + 210.7, -0.6, 0.6, zv0, zv1), b), "fixedL", "stainless", std="Stainless strip 1.2 x 28 mm, 188.7 mm long")
        A.joint("welded", f"Spider_Vane_{n}", "M2_Hub", "laser welded")
        A.add(f"Spider_Anchor_{n}", rz(box(XA + 210.7, XA + 219.7, -6, 6, zv0, zv1), b), "fixedL", "stainless", look="alu_black", note="vane end block, tapped M5")
        A.joint("welded", f"Spider_Anchor_{n}", f"Spider_Vane_{n}", "laser welded")
        hole = rz(cyl((XA + 219.8, 0, zm), (XA + 232.0, 0, zm), 2.75), b)
        A.cut("Tube", hole)
        A.cut("Tube_FrontRing", hole)
        A.cut("Tube_FrontRing", rz(cyl((XA + 230.8, 0, zm), (XA + 240.0, 0, zm), 9.0), b))        # spot face for the nut
        F.setscrew(f"Spider_Stud_{n}", "fixedL", rp((XA + 213.8, 0, zm), b), rd((-1, 0, 0), b), 5, 25, into=f"Spider_Anchor_{n}", std="ISO 4026",
                   note="used as a stud: bonded into the anchor with thread locker")
        nut = tube((XA + 230.8, 0, zm), (XA + 238.8, 0, zm), 8.0, 2.5)
        A.add(f"Spider_Nut_{n}", rz(nut, b), "fixedL", "alu", std="Knurled nut M5, 16 mm x 8 mm", note="tension and centring", color=COPPER)
        A.joint("thread", f"Spider_Nut_{n}", f"Spider_Stud_{n}", "M5")
        A.joint("clamped", f"Spider_Nut_{n}", "Tube_FrontRing", "on a spot face of the front ring")
    G.m2 = dict(r_tilt=32.0, lever=48.0, z_seat=(z_cb1 + z_hp0) / 2, z_vertex=Z2, hub=(hub0, hub1), gap_travel=hub0 - z_hp1)


# ------------------------------------------------------------------------------------------------------------------------------
# rev J, P3-TUB-2: stiff iso-deflection base under each M1 cell; P3-STR-33: jet plate (plenum) over it
# ------------------------------------------------------------------------------------------------------------------------------
PAD_R_IN, PAD_A_IN = 185.0, 120.0          # inboard pads: radius and +/- angle (dvp/stage3/tube_redesign, C2)


def _bar(p0, p1, w, z0, z1):
    """A straight member of half-width w from p0 to p1 (plan points), z0..z1."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L * w, dx / L * w
    return prism_xy([(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)], z0, z1)


def _pol(r, a):
    return (XA + r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


PAD_OUT_RI, PAD_OUT_RO, PAD_OUT_RS = 13.5, 22.0, 17.75   # rev J close-out: outboard ring pad (inner / outer radius) and its screw circle
PAD_IN_R = 15.0                            # rev J close-out: inboard pads 30 mm across = the rigid 30 mm pad footprint of the verified FE
ZBAR = ZBF + 20.0                          # top of a member where it passes under a rocker bar (bar underside ZBF + 22.05)
# rev J close-out (dvp/stage3/integration/revJ_close/base_fe): the base layout and depths.  ZTOP 2 mm under the triangles
# (underside ZBF + 39.05) outside the rocker-bar footprints; inner ring r 52..92 inside the yokes; outer ring beyond the yokes
# and bars; the lugs under the yokes bridge the two rings.
BASE_P = dict(                             # design study: revJ_close/base_fe/variants.sh (v1..v11); drawn = v10
    ztop=ZBF + 37.0, zin=ZBF + 37.0, r_in=(52.0, 92.0), r_out=(132.0, 150.0), spokes=(), spoke_w=20.0, cheek_t=30.0, block_w=20.0, cbore=True, out_arcs=((106.0, 254.0),))


def base_shape(XA_, r_bar, grow=0.0, rz=None, p=None):
    """Plan and depth of the cell base (also used by dvp/stage3/integration/revJ_close/base_fe for the solid FE of the base).
    rev J close-out (task 1): an inner ring inside the yokes and an outer ring beyond the yokes and rocker bars, both deep
    (to 2 mm under the triangles); the 6 mm lug under each yoke bridges the two rings and has deep cheeks either side of the
    yoke (17 mm where they pass under the rocker bar); a deep block at each inboard pad.  The rev J forked legs (17 mm deep,
    under the bars) were 13x too soft (revJ_close/base_fe)."""
    global XA
    XA = XA_
    q = dict(BASE_P, **(p or {}))
    if rz is None:
        rz = lambda shape, deg: place(shape, rot_z(deg, (XA, 0, 0)))
    z0 = BASE_Z0
    bx = XA + r_bar
    zl = BASE_TOP                                            # top of the lugs (the yokes stand 4 mm above, on wave springs)
    ztop, zin, zbar = q["ztop"], q["zin"], ZBAR
    ri0, ri1 = q["r_in"]
    ro0, ro1 = q["r_out"]
    if grow:                                                 # the notch in the jet plate: the plan outline, through its whole depth
        z0, zl, ztop, zin, zbar = ZBF - 1.0, ZBF + 38.0, ZBF + 38.0, ZBF + 38.0, ZBF + 38.0
    sh = [tube((XA, 0, z0), (XA, 0, zin), ri1 + grow, ri0 - grow)]
    ring = tube((XA, 0, z0), (XA, 0, ztop), ro1 + grow, ro0 - grow)
    if q["out_arcs"] is None:
        sh.append(ring)
    else:                                                    # outer ring only on these arcs (deg): clear of the fan holes
        for (a0, a1) in q["out_arcs"]:
            n_ = max(2, int((a1 - a0) / 20.0) + 1)
            pts = [(XA, 0)] + [_pol(300.0, a0 + (a1 - a0) * k / n_) for k in range(n_ + 1)]
            sh.append(ring.common(prism_xy(pts, z0 - 1, ztop + 1)))
    ct = q["cheek_t"]
    for b in (0.0, 120.0, 240.0):
        if b == 0.0:                                         # lug 1 sits on the outboard ring pad (r 22 round the bolt point)
            sh.append(rz(box(XA + ri1 - 4.0 - grow, XA + ro0 + 4.0 + grow, -(PAD_OUT_RO + 2.0) - grow, PAD_OUT_RO + 2.0 + grow, z0, zl), b))
        else:
            sh.append(rz(box(XA + ri1 - 4.0 - grow, XA + ro0 + 4.0 + grow, -ct - grow, ct + grow, z0, zl), b))
        # cheeks beside the yoke (yoke y -12..15, spring r 9.5 at y -3); cut to ZBAR under the bar below
        for (t0, t1) in ((17.5, ct), (-ct, -15.5)):
            if b == 0.0 and t0 > 0:
                t0 = PAD_OUT_RO + 2.0 - 0.5                  # lug 1: clear of the pad screws on the 35.5 mm circle
            if b == 0.0 and t0 < 0:
                t1 = -(PAD_OUT_RO + 2.0 - 0.5)
            sh.append(rz(box(XA + ri1 - 4.0 - grow, XA + ro0 + 4.0 + grow, t0 - grow, t1 + grow, z0, ztop), b))
    for a in q["spokes"]:
        sh.append(_bar(_pol(ri1 - 4.0, a), _pol(ro0 + 4.0, a), q["spoke_w"] / 2 + grow, z0, ztop))
    bw = q["block_w"]
    for sgn in (1, -1):
        a = sgn * PAD_A_IN
        sh.append(rz(box(XA + ro0 + 2.0 - grow, XA + 210.0 + grow, -bw - grow, bw + grow, z0, ztop), a))
    base = fuse(sh)
    if grow:
        return base
    # nothing above ZBF + 20 under the rocker bars (bar footprint + 2 mm)
    for b in (0.0, 120.0, 240.0):
        base = base.cut(rz(box(XA + 99.7 - 2.0, XA + 121.7 + 2.0, -78.9, 78.9, zbar, ztop + 1.0), b))
    # nothing above the lug top under the yokes (yoke footprint + 2 mm: x bx +/- 19, y -14 .. 17)
    for b in (0.0, 120.0, 240.0):
        base = base.cut(rz(box(bx - 19.0, bx + 19.0, -14.0, 17.0, zl, ztop + 1.0), b))
    # lug 1: room for the heads of the outboard pad screws
    for ang in (0.0, 120.0, 240.0):
        sx, sy = bx + PAD_OUT_RS * math.cos(math.radians(ang)), PAD_OUT_RS * math.sin(math.radians(ang))
        base = base.cut(cyl((sx, sy, zl), (sx, sy, ztop + 1.0), 6.0))
    # counterbored radial slot of the inboard pad screws (M8 + ISO 7089 washer, 17 mm wide, floor 8 mm at ZBF + 11)
    for sgn in ((1, -1) if q["cbore"] else ()):
        a = math.radians(sgn * PAD_A_IN)
        px, py = _pol(PAD_R_IN, sgn * PAD_A_IN)
        ux, uy = math.cos(a), math.sin(a)
        base = base.cut(_bar((px - 15 * ux, py - 15 * uy), (px + 15 * ux, py + 15 * uy), 8.5, ZBF + 11.0, ztop + 1.0))
        base = base.cut(cyl((px - 15 * ux, py - 15 * uy, ZBF + 11.0), (px - 15 * ux, py - 15 * uy, ztop + 1.0), 8.5))
        base = base.cut(cyl((px + 15 * ux, py + 15 * uy, ZBF + 11.0), (px + 15 * ux, py + 15 * uy, ztop + 1.0), 8.5))
    for b in (0.0, 120.0, 240.0):
        base = base.fuse(rz(tube((bx, -3.0, ZBB - 0.6), (bx, -3.0, z0 + 0.01), 9.0, 5.1), b))      # sleeve through the bulkhead
        base = base.cut(rz(cyl((bx, -3.0, ZBB - 1.0), (bx, -3.0, zl + 0.01), 5.1), b))             # bolt clearance
    return base


def cell_base(A, F, G, rz, rp, r_bar, zy0):
    """The three collimation yokes of the cell stand on a 6061 base instead of on the bulkhead; the base stands on the bulkhead on
    THREE pads, as the verified FE (dvp/stage3/tube_redesign, C2): the outboard pad at (XA + 110.7, 0) and the inboard pair at
    r 185, +/-120 deg in radial slots +/-15 mm.  rev J close-out (dvp/stage3/integration/revJ_close, task 1): the outboard pad is
    one ground ring pad centred on the FE pad point round the bolt sleeve (rev J had two pads either side of the yoke, four in
    all, over-constrained), and the members are 26 mm deep wherever the cell leaves room (stiffness and FE in revJ_close/fea)."""
    global XA
    XA = G.XA
    z0 = BASE_Z0
    bx = XA + r_bar
    base = base_shape(XA, r_bar, rz=rz)
    A.add("Cell_Base", base, "fixedL", "alu_black",
          note="rev J (P3-TUB-2, close-out): 6061-T651 base of the M1 cell on three pads: 26 mm ring r 52..92, 26 mm legs (17 mm under "
               "the rocker bars) and arc to the two inboard pads (r 185 mm, +/-120 deg, counterbored radial slots +/-15 mm for tuning "
               "the null), 6 mm lugs under the three yokes with 26 mm cheeks beside yokes 2 and 3 and sleeves through the bulkhead "
               "for the collimation bolts; lug 1 on the outboard ring pad")
    # outboard pad: one ring pad centred on the x axis at r 110.7 (clears the 20 mm bulkhead hole of the sleeve and the guide pin);
    # three M5 screws on a 35.5 mm circle at 0 / 120 / 240 deg (symmetric about the x axis)
    A.add("Cell_BasePad_Out", tube((bx, 0.0, ZBF), (bx, 0.0, z0), PAD_OUT_RO, PAD_OUT_RI), "fixedL", "stainless",
          std="Ground stainless ring pad 44 x 27 x 3 mm (selected thickness, matched set with the inboard pads)",
          note="rev J close-out (P3-TUB-2): the single outboard pad, centred on the FE pad point (XA + 110.7, 0)")
    A.joint("seated", "Cell_BasePad_Out", "Housing_Bulkhead")
    A.joint("seated", "Cell_Base", "Cell_BasePad_Out")
    for k, ang in enumerate((0.0, 120.0, 240.0)):
        sx, sy = bx + PAD_OUT_RS * math.cos(math.radians(ang)), PAD_OUT_RS * math.sin(math.radians(ang))
        F.screw(f"Scr_CellBase_Out{k + 1}", "fixedL", (sx, sy, BASE_TOP), (0, 0, -1), 5, 20, std="ISO 7380-1", through=["Cell_Base", "Cell_BasePad_Out"],
                into="Housing_Bulkhead", note="rev J close-out (P3-TUB-2): outboard ring pad of the cell base")
    pads = [("Out", (bx, 0.0))]
    for k, sg in enumerate((1, -1)):
        nm = f"In{k + 1}"
        px, py = _pol(PAD_R_IN, sg * PAD_A_IN)
        pads.append((nm, (px, py)))
        A.add(f"Cell_BasePad_{nm}", tube((px, py, ZBF), (px, py, z0), PAD_IN_R, 4.3), "fixedL", "stainless",
              std="Ground stainless pad 30 x 3 mm (selected thickness, matched set)",
              note="rev J close-out (P3-TUB-2): inboard base pad on the bulkhead, 30 mm across (the 30 mm rigid pad footprint of the FE; was 15 mm)")
        A.joint("seated", f"Cell_BasePad_{nm}", "Housing_Bulkhead")
        A.joint("seated", "Cell_Base", f"Cell_BasePad_{nm}")
        a = math.atan2(py, px - XA)
        ux, uy = math.cos(a), math.sin(a)
        A.cut("Cell_Base", _bar((px - 15 * ux, py - 15 * uy), (px + 15 * ux, py + 15 * uy), 4.5, z0 - 1.0, ZBF + 12.0))     # radial slot +/-15 mm
        # rev J close-out: the matching radial slot in the bulkhead and a nut behind it, so that the pad can really be moved to tune the
        # null (rev J screwed into a fixed tapped hole of the bulkhead, so only the base was slotted)
        A.cut("Housing_Bulkhead", _bar((px - 15 * ux, py - 15 * uy), (px + 15 * ux, py + 15 * uy), 4.5, ZBB - 1.0, ZBF + 1.0))
        F.screw(f"Scr_CellBase_{nm}", "fixedL", (px, py, ZBF + 11.0), (0, 0, -1), 8, 35, washer="ISO 7089",
                through=["Cell_Base", f"Cell_BasePad_{nm}", "Housing_Bulkhead"], hole=9.0,
                note="rev J close-out (P3-TUB-2): inboard pad, in matching radial slots +/-15 mm of the base and the bulkhead (tuning of the gravity null); nut behind the bulkhead")
        F.nut(f"Nut_CellBase_{nm}", "fixedL", (px, py, ZBB), (0, 0, -1), 8, on=f"Scr_CellBase_{nm}", against="Housing_Bulkhead", washer="ISO 7089",
              note="rev J close-out (P3-TUB-2)")
    G.cell_base = dict(pads=[p[1] for p in pads])
    jet_plate(A, F, G, rz, base_shape(XA, r_bar, grow=1.0, rz=rz))


# ------------------------------------------------------------------------------------------------------------------------------
# P3-TUB-2 iteration (dvp/stage3/integration/revJ_close/base_iter): 3-fold symmetric, deliberately compliant base.  The pads sit
# between the yokes (+/-60 deg at radius PAD_SYM_A, 180 deg at PAD_SYM_B); the base is a hexagonal ring yoke-pad-yoke-... of
# flat 6061 members.  The gravity null is set by the base compliance and tuned by the radius of the +/-60 deg pair (radial slots).
# The layout of the verified FE (p42: one pad at the outboard bolt, two at r 185) needs a base about 10x the 12 mm grillage, which
# the cell leaves no room for in aluminium; a steel or AlBeMet base fixed to the aluminium bulkhead fails thermally (base_iter).
# ------------------------------------------------------------------------------------------------------------------------------
BASE_LAYOUT = "sym"
PAD_SYM_A, PAD_SYM_B, PAD_SYM_ECC = 70.0, 110.7, 4.0        # pad radii (+/-60 deg pair, 180 deg pad) and the eccentricity of the pair
SYM_P = dict(w=20.0, ztop=ZBF + 13.0, boss=20.0)              # member half-width, member top (10 mm deep), pad boss radius (base_iter s_d10)


def base_shape_sym(XA_, r_bar, grow=0.0, rz=None, p=None):
    """Plan and depth of the symmetric cell base (also exported by base_iter/base_fe for its solid FE)."""
    global XA
    XA = XA_
    q = dict(SYM_P, **(p or {}))
    pa, pb = q.get("pa", PAD_SYM_A), q.get("pb", PAD_SYM_B)
    if rz is None:
        rz = lambda shape, deg: place(shape, rot_z(deg, (XA, 0, 0)))
    z0, zl, zt = BASE_Z0, BASE_TOP, q["ztop"]
    if grow:
        z0, zl, zt = ZBF - 1.0, ZBF + 38.0, ZBF + 38.0
    bx = XA + r_bar
    w = q["w"] + grow
    bolts = [_pol(r_bar, a) for a in (0.0, 120.0, 240.0)]
    pads = [_pol(pa, 60.0), _pol(pb, 180.0), _pol(pa, -60.0)]
    ring = [bolts[0], pads[0], bolts[1], pads[1], bolts[2], pads[2]]
    sh = []
    for i in range(6):
        sh.append(_bar(ring[i], ring[(i + 1) % 6], w, z0, zt))
    for c in ring:
        sh.append(cyl((c[0], c[1], z0), (c[0], c[1], zt), w))           # round joints
    for c in pads:
        sh.append(cyl((c[0], c[1], z0), (c[0], c[1], zt), q["boss"] + grow))
    for b in (0.0, 120.0, 240.0):                                       # lug under each yoke (spring, collar, guide bush)
        sh.append(rz(box(bx - 22.0 - grow, bx + 20.0 + grow, -24.0 - grow, 24.0 + grow, z0, zl), b))
    base = fuse(sh)
    if grow:
        return base
    for b in (0.0, 120.0, 240.0):
        if zt > ZBAR:
            base = base.cut(rz(box(XA + 99.7 - 2.0, XA + 121.7 + 2.0, -78.9, 78.9, ZBAR, zt + 1.0), b))   # under the rocker bars
        base = base.cut(rz(box(bx - 19.0, bx + 19.0, -14.0, 17.0, zl, zt + 1.0), b))                  # under the yokes
    base = base.cut(cyl((XA, 0, z0 - 1.0), (XA, 0, zt + 1.0), 50.0))                                    # baffle flange r 48 and its screws
    for b in (0.0, 120.0, 240.0):
        base = base.fuse(rz(tube((bx, -3.0, ZBB - 0.6), (bx, -3.0, z0 + 0.01), 9.0, 5.1), b))      # sleeve through the bulkhead
        base = base.cut(rz(cyl((bx, -3.0, ZBB - 1.0), (bx, -3.0, zl + 0.01), 5.1), b))             # bolt clearance
    return base


def cell_base_sym(A, F, G, rz, rp, r_bar, zy0):
    """Symmetric base on three pads between the yokes (see BASE_LAYOUT).  Each pad: ground stainless disc 30 x 3 mm under a boss of
    the base, held by one M8 screw from the top into a wire-thread insert in the bulkhead (the bridge box behind the bulkhead leaves
    no room for nuts).  Tuning of the gravity null: the +/-60 deg pads are ECCENTRIC - the screw hole is PAD_SYM_ECC off the pad
    centre, so turning the pad on its screw moves the contact radially by up to +/-PAD_SYM_ECC (about 4-7 arcmin of H vergence per
    mm at 528x, base_iter); drawn at the nominal setting (offset tangential).  The base has a clearance hole only."""
    global XA
    XA = G.XA
    z0 = BASE_Z0
    base = base_shape_sym(XA, r_bar, rz=rz)
    A.add("Cell_Base", base, "fixedL", "alu_black",
          note=f"P3-TUB-2 (base_iter): 6061-T651 symmetric base of the M1 cell: hexagonal ring of {2 * SYM_P['w']:g} mm wide, "
               f"{SYM_P['ztop'] - BASE_Z0:g} mm deep members yoke - pad - yoke, 6 mm lugs under the yokes, three pads between the yokes "
               f"(r {PAD_SYM_A:g} at +/-60 deg, eccentric +/-{PAD_SYM_ECC:g} mm for tuning; r {PAD_SYM_B:g} at 180 deg); sleeves through the "
               "bulkhead for the collimation bolts.  Deliberately compliant (equivalent bk 0.67): the gravity null is set by its stiffness "
               "(solid FE base_iter/base_fe) and trimmed with the eccentric pads")
    pads = []
    for nm, (pr_, pa_), ecc in (("A1", (PAD_SYM_A, 60.0), PAD_SYM_ECC), ("B", (PAD_SYM_B, 180.0), 0.0), ("A2", (PAD_SYM_A, -60.0), PAD_SYM_ECC)):
        px, py = _pol(pr_, pa_)
        pads.append((px, py))
        tx, ty = -math.sin(math.radians(pa_)), math.cos(math.radians(pa_))           # tangential: the nominal setting of the eccentric
        cx, cy = px + ecc * tx, py + ecc * ty
        A.add(f"Cell_BasePad_{nm}", tube((cx, cy, ZBF), (cx, cy, z0), 15.0, 0.01).cut(cyl((px, py, ZBF - 1.0), (px, py, z0 + 1.0), 4.3)),
              "fixedL", "stainless",
              std="Ground stainless pad 30 x 3 mm (selected thickness, matched set of three)" + (f", bore {ecc:g} mm off centre (eccentric)" if ecc else ""),
              note="P3-TUB-2 (base_iter): base pad on the bulkhead between two yokes; 30 mm = the rigid pad footprint of the FE"
                   + ("; eccentric: turned on its screw to trim the gravity null (pad radius 70 +/- 4 mm)" if ecc else ""))
        A.joint("seated", f"Cell_BasePad_{nm}", "Housing_Bulkhead")
        A.joint("seated", "Cell_Base", f"Cell_BasePad_{nm}")
        F.screw(f"Scr_CellBase_{nm}", "fixedL", (px, py, SYM_P["ztop"]), (0, 0, -1), 8, None, washer="ISO 7089", insert=True,
                through=["Cell_Base", f"Cell_BasePad_{nm}"], into="Housing_Bulkhead", hole=9.0,
                note="P3-TUB-2 (base_iter): base pad screw into a wire-thread insert in the bulkhead")
    G.cell_base = dict(pads=pads, layout="sym")
    jet_plate(A, F, G, rz, base_shape_sym(XA, r_bar, grow=1.0, rz=rz))


def jet_plate(A, F, G, rz, notch):
    """P3-STR-33: 2 mm pan over the bulkhead, the two fans blow into it; 13 mm jets toward the back of the mirror.  Cut clear of
    the cell base (1 mm all round; foam seal strip on the cut edges) - the deep base of P3-TUB-2 crosses the pan."""
    zp0, zp1 = ZBF + 8.0, ZBF + 10.0
    pan = fuse([tube((XA, 0, zp0), (XA, 0, zp1), 198.0, 94.0), tube((XA, 0, ZBF), (XA, 0, zp1), 198.0, 196.0),
                tube((XA, 0, ZBF), (XA, 0, ZBF + 1.5), 207.0, 196.0)])
    pan = pan.cut(notch.fuse(cyl((XA, 0, ZBF - 1), (XA, 0, zp1 + 1), 94.0)))
    # yokes, springs and guide pins of the cell (24 mm and 8 mm holes, as in the cool-down study)
    sx, sy = XA + 70.0, -140.0                                       # mirror temperature sensor lead
    pan = pan.cut(cyl((sx, sy, zp0 - 1), (sx, sy, zp1 + 1), 3.5))
    holes, n_ok = [], 0
    for r, k0 in ((140.0, 0.0), (175.0, 0.5)):
        for k in range(16):
            a = (k + k0) * 22.5
            hx, hy = _pol(r, a)
            h = cyl((hx, hy, zp0 - 1), (hx, hy, zp1 + 1), 6.5)
            if h.common(notch).Volume > 0.01 or math.hypot(hx - sx, hy - sy) < 12.0:
                continue
            holes.append(h)
    pan = pan.cut(fuse(holes))
    A.add("JetPlate", pan, "fixedL", "alu_black",          # rev J close-out: was Fan_JetPlate (picked up by the "Fan_" fan checks)
          note=f"rev J (P3-STR-33): 2 mm 6061 pan, 400 mm, black anodised; {len(holes)} jets of 13 mm aimed at the back of the mirror from 39 mm; "
               "cut clear of the cell base with 1 mm gap and a foam seal strip; the fans blow in through the bulkhead holes; rev L (P5-ENV-6): "
               "plenum drains 2 x 4 mm in the bulkhead at its low (-y) point")
    G.jets = len(holes)
    for i in range(8):
        a = 22.5 + 45.0 * i
        px, py = _pol(202.2, a)
        F.screw(f"Scr_JetPlate_{i + 1}", "fixedL", (px, py, ZBF + 1.5), (0, 0, -1), 4, 8, std="ISO 7380-1", through=["JetPlate"],
                into="Housing_Bulkhead", note="rev J (P3-STR-33)")
