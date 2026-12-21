# GB-16 binocular finder and its adjustable (tip-tilt) mount, built as exact B-rep solids in FreeCAD.
#
# Run:  freecadcmd.exe build_finder_fc.py      (writes ../GB16_Binocular_Finder.FCStd, ../out/*.brep|npz, ../out/parts.json)
#
# Every coordinate is in the telescope frame of the main model (the OTA_Origin part of model/GB16_Binocular_Telescope.FCStd):
#   x across the tubes (+x = observer's LEFT at the eyepieces), y up from the tube centre plane (top of the housing shell y = 240),
#   z along the tubes (+z = towards the sky; the altitude trunnion plane is z = 240.7, the trunnion axis at y = 11.1).
# The finder stands on the flat top of the housing shell, centred on x = 0 and on the trunnion plane, where the rev M red-dot
# finder stood. To place it in the main assembly, put the Binocular_Finder part into OTA_Origin with an identity placement and
# remove the rev M Finder_* parts (the two M4 rivet nuts in the shell are kept and reused).
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gb16lib import *            # FreeCAD, Part, V, knurled_ring, revolve, coil_spring, tessellate, frame_from_axis, place ...

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------------------------------------ key dimensions (mm)
YS = 240.0            # top of the housing shell
ZT = 240.7            # trunnion plane (and centre of the old finder shoe)
A = 312.0             # height of the finder optical axes
# eye spacing: the same range, nominal value and stops as the main binoscope (cad/gb16_fold.py: IPD_MIN, IPD_NOM, IPD_MAX, IPD_STOPS)
IPD, IPD_MIN, IPD_MAX, STOP_MIN, STOP_MAX = 65.0, 54.0, 76.0, 54.0, 76.5
Y_PIN, R_PIN, Y_ROD, Z_RODS = 279.0, 4.0, 272.5, (209.0, 257.0)   # pinion axis height, pinion pitch radius, guide rods
CXS = {"L": +IPD / 2, "R": -IPD / 2}
D45 = V(0, math.sqrt(0.5), -math.sqrt(0.5))   # eyepiece axis: 45 deg up and back towards the observer
ZP = 152.0            # where the eyepiece axis leaves the prism (on the tube axis)
BALL = V(0, 252.0, 182.0)                      # pivot ball centre of the tip-tilt mount
Z_ELEV, Z_STUD, X_STUD, Z_AZ = 294.0, 282.0, 17.0, 313.0

DENS = {"alu": 2.70, "body": 2.70, "rubber": 1.25, "glass": 2.52, "flint": 3.60, "steel": 7.90, "pom": 1.41, "label": 1.4, "brass": 8.5}

parts = []            # (name, shape, group, material, density key, description)
shapes_now = {}
def add(name, shape, group, mat, dens, desc):
    if shape.isNull():
        raise ValueError(name + " is null")
    try:
        if name.startswith("BF_Body"):
            raise RuntimeError("keep")
        s2 = shape.removeSplitter()
        if s2.isValid() and abs(s2.Volume - shape.Volume) < 1e-3 * max(1.0, shape.Volume):
            shape = s2
    except Exception:
        pass
    if not shape.isValid():
        print("WARNING invalid", name)
    parts.append((name, shape, group, mat, dens, desc))
    shapes_now[name] = shape
    return shape

# ------------------------------------------------------------------------------------------------ helpers
def zc(r, z0, z1, x=0.0, y=A):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))
def yc(r, y0, y1, x=0.0, z=0.0):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))
def xc(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))
def bx(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def rbx(x0, x1, y0, y1, z0, z1, r, axis=None):
    b = bx(x0, x1, y0, y1, z0, z1)
    if axis is None:
        es = b.Edges
    else:
        i = "xyz".index(axis)
        es = [e for e in b.Edges if abs(e.tangentAt(e.FirstParameter)[i]) > 0.99]
    return b.makeFillet(r, es)
def to(shape, M):
    """shape built about the local origin (axis +Z) -> world via placement M."""
    return place(shape, M)
def M_y(x, y, z):     # local Z -> world +y at (x, y, z)
    return App.Placement(V(x, y, z), App.Rotation(V(1, 0, 0), -90))
def M_x(x, y, z, sign=1):   # local Z -> world +x (sign 1) or -x
    return App.Placement(V(x, y, z), App.Rotation(V(0, 1, 0), 90 * sign))
def M_z(x, y, z):
    return App.Placement(V(x, y, z), App.Rotation())
def hex_socket(af, depth, z_top):
    """Hexagon socket prism (across flats af), from z_top down by depth (local frame)."""
    r = af / math.sqrt(3)
    pts = [V(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k)), z_top - depth) for k in range(6)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, depth + 0.5))
def shcs(d, L, k=None, dk=None, s=None):
    """ISO 4762 socket head cap screw, local: head on top of z = 0 (head z 0..k), shank z -L..0."""
    k = k or d; dk = dk or 1.5 * d + 0.5; s = s or {3: 2.5, 4: 3.0, 5: 4.0, 6: 5.0}.get(d, 0.6 * d)
    head = revolve([(0, 0), (dk / 2, 0), (dk / 2, k - 0.3), (dk / 2 - 0.3, k), (0, k)])
    head = head.cut(hex_socket(s, 0.6 * k, k))
    sh = revolve([(0, -L + 0.3), (d / 2 - 0.3, -L + 0.3), (d / 2, -L + 0.6), (d / 2, 0.01), (0, 0.01)])
    return head.fuse(sh)
def button(d, L):
    """ISO 7380-1 button head screw, local: bearing face z = 0."""
    dk, k, s = {4: (7.6, 2.2, 2.5), 5: (9.5, 2.75, 3.0), 6: (10.5, 3.3, 4.0)}[d]
    pr = [(0, 0), (dk / 2, 0), (dk / 2, 0.4)]
    for i in range(1, 9):
        a = math.radians(90 * i / 8)
        pr.append(((dk / 2) * math.cos(a) * 0.98 + 0.0, 0.4 + (k - 0.4) * math.sin(a)))
    pr[-1] = (0, k)
    head = revolve(pr).cut(hex_socket(s, 0.55 * k, k))
    sh = revolve([(0, -L + 0.3), (d / 2 - 0.3, -L + 0.3), (d / 2, -L + 0.6), (d / 2, 0.01), (0, 0.01)])
    return head.fuse(sh)
def cheese_slot(d, k, L):
    """Small slotted cheese-head screw (cover plates), local: bearing face z = 0."""
    head = revolve([(0, 0), (d, 0), (d, k - 0.2), (d - 0.2, k), (0, k)])
    head = head.cut(Part.makeBox(2 * d + 1, 0.35 * d, 0.5 * k, V(-d - 0.5, -0.175 * d, 0.5 * k + 0.01)))
    return head.fuse(Part.makeCylinder(d * 0.55, L, V(0, 0, -L), V(0, 0, 1)))
def lens(r, z_front, z_back, R_front, R_back):
    """Lens between two spherical (R > 0 convex) surfaces along +Z; z_front > z_back are the vertex positions."""
    c = Part.makeCylinder(r, z_front - z_back + 2, V(0, 0, z_back - 1), V(0, 0, 1))
    if R_front:
        if R_front > 0: c = c.common(Part.makeSphere(R_front, V(0, 0, z_front - R_front)))
        else: c = c.cut(Part.makeSphere(-R_front, V(0, 0, z_front - R_front)))
    else:
        c = c.common(Part.makeBox(4 * r, 4 * r, z_front - z_back + 2, V(-2 * r, -2 * r, z_back - 1))).cut(Part.makeBox(4 * r, 4 * r, 5, V(-2 * r, -2 * r, z_front)))
    if R_back:
        if R_back > 0: c = c.common(Part.makeSphere(R_back, V(0, 0, z_back + R_back)))
        else: c = c.cut(Part.makeSphere(-R_back, V(0, 0, z_back + R_back)))
    else:
        c = c.cut(Part.makeBox(4 * r, 4 * r, 5, V(-2 * r, -2 * r, z_back - 5)))
    return c

GM, GB = "Finder_Mount", "Finder_Binocular"

# ================================================================================================ the tip-tilt mount
# ---- base plate on the shell: 6061-T6, black anodised, 64 x 8 x 157 mm, six screws (2 existing M4 rivet nuts + 4 new M5)
base = rbx(-32, 32, YS, YS + 8, 165, 320, 6.0, "y")
try:
    top_edges = [e for e in base.Edges if abs(e.BoundBox.YMin - (YS + 8)) < 1e-6 and abs(e.BoundBox.YMax - (YS + 8)) < 1e-6]
    base = base.makeChamfer(0.8, top_edges)
except Exception as e:
    print("base chamfer skipped", e)
seat = Part.makeCone(0.0, 6.0, 6.0, V(BALL.x, BALL.y - 6.0 * math.sqrt(2) + 0.0, BALL.z), V(0, 1, 0))      # 90 deg cone seat for the ball
base = base.cut(seat)
SCR_M5 = [(-24.0, 175.0), (24.0, 175.0), (-24.0, 297.0), (24.0, 297.0)]
SCR_M4 = [(0.0, 220.7), (0.0, 260.7)]                       # the rev M rivet nuts in the shell, reused
for (x, z) in SCR_M5:
    base = base.cut(yc(2.75, YS - 1, YS + 9, x, z))
for (x, z) in SCR_M4:
    base = base.cut(yc(2.25, YS - 1, YS + 9, x, z)).cut(yc(3.6, YS + 3.8, YS + 9, x, z))   # counterbore for the M4 head
for sx in (-X_STUD, X_STUD):
    base = base.cut(yc(2.5, YS + 0.8, YS + 9, sx, Z_STUD))                                   # tapped M5 for the hold-down studs
base = base.cut(yc(4.05, YS + 6.0, YS + 9, 0.0, Z_ELEV))                                     # recess for the hardened pad
for sx in (-18.0, 18.0):
    base = base.cut(yc(1.25, YS + 2.0, YS + 9, sx, 307.5))                                   # tapped M3 for the yoke
add("BF_Base", base, GM, "alu_black", "alu",
    "Finder base plate, 6061-T6 black anodised, 64 x 8 x 157 mm; ball seat, hardened pad, tapped holes for studs and yoke; "
    "2 x M4 into the existing rev M rivet nuts + 4 x M5 into new rivet nuts in the 3 mm shell")

for i, (x, z) in enumerate(SCR_M5):
    add("BF_RivetNut_M5_%d" % (i + 1), yc(3.5, YS - 9.5, YS, x, z).cut(yc(2.5, YS - 10, YS + 1, x, z)),
        GM, "steel", "steel", "Blind rivet nut M5, countersunk head, zinc-plated steel, body 7 mm, grip 0.5-3 mm (head flush in the shell)")
    add("BF_Scr_Base_M5_%d" % (i + 1), to(button(5, 12), M_y(x, YS + 8, z)), GM, "stainless", "steel", "ISO 7380-1 M5 x 12 A2-70 button head")
for i, (x, z) in enumerate(SCR_M4):
    add("BF_Scr_Base_M4_%d" % (i + 1), to(shcs(4, 12, k=4.0, dk=7.0), M_y(x, YS + 3.8, z)), GM, "stainless", "steel",
        "ISO 4762 M4 x 12 A2-70 in a counterbore, into the existing rev M rivet nut")

pad = Part.makeCylinder(4.0, 2.0, V(0, YS + 6.0, Z_ELEV), V(0, 1, 0))
add("BF_ElevPad", pad, GM, "steel_bright", "steel", "Hardened pad 8 x 2 mm (1.3505, 60 HRC) pressed into the base, under the elevation screw")
add("BF_PivotBall", Part.makeSphere(6.0, BALL), GM, "chrome", "steel", "Pivot ball 12 mm, 100Cr6 grade G10, in 90 deg cone seats of base and cradle")

# ---- cradle: tilts about the ball (rear) on the elevation screw (front), its tongue steered sideways by the azimuth screws
CR0, CR1 = 256.0, 264.0
cradle = rbx(-26, 26, CR0, CR1, 170, 302, 5.0, "y")
tongue = rbx(-8, 8, 252.0, CR1, 300.0, 320.0, 1.5, "z")
cradle = cradle.fuse(tongue)
cradle = cradle.cut(Part.makeCone(0.0, 6.0, 6.0, V(BALL.x, BALL.y + 6.0 * math.sqrt(2), BALL.z), V(0, -1, 0)))
for sx in (-X_STUD, X_STUD):
    cradle = cradle.cut(yc(4.0, CR0 - 1, CR1 + 1, sx, Z_STUD))           # clearance: lets the cradle swing +-1.5 mm in azimuth
cradle = cradle.cut(yc(3.0, CR0 - 1, CR1 + 1, 0.0, Z_ELEV))            # M6 x 0.75 fine thread for the elevation screw
for z in (219.0, 247.0):
    cradle = cradle.cut(yc(2.75, CR0 - 1, CR1 + 1, 0.0, z)).cut(yc(4.6, CR0 - 1, CR0 + 5.2, 0.0, z))   # M5 counterbored from below
for sgn in (-1, 1):                                                     # light pockets in the underside
    cradle = cradle.cut(rbx(sgn * 9.0 if sgn > 0 else -22.0, 22.0 if sgn > 0 else -9.0, CR0 - 1, CR0 + 4.0, 196.0, 270.0, 3.0, "y"))
add("BF_Cradle", cradle, GM, "alu_black", "alu",
    "Tilting cradle 52 x 8 x 132 mm with the azimuth tongue, 6061-T6 black anodised; 90 deg cone seat for the ball, M6 x 0.75 thread "
    "for the elevation screw, 8 mm clearances for the hold-down studs")

# ---- azimuth yoke: two uprights in front of the cradle, the tongue between them
yoke = bx(-24, 24, YS + 8, YS + 11, 304, 319).fuse(bx(-24, -12, YS + 11, YS + 26, 304, 319)).fuse(bx(12, 24, YS + 11, YS + 26, 304, 319))
try:
    yoke = yoke.removeSplitter()
    es = [e for e in yoke.Edges if abs(e.tangentAt(e.FirstParameter).x) > 0.99 and e.BoundBox.YMin > YS + 25.9]
    yoke = yoke.makeFillet(1.5, es)
except Exception as e:
    print("yoke fillet skipped", e)
YAZ = 258.0
yoke = yoke.cut(xc(2.5, -25, 25, YAZ, Z_AZ))                            # M5 tapped through both uprights
for sx in (-18.0, 18.0):
    yoke = yoke.cut(yc(1.6, YS + 7, YS + 27, sx, 307.5)).cut(yc(2.8, YS + 23.0, YS + 27, sx, 307.5))
add("BF_AzYoke", yoke, GM, "alu_black", "alu", "Azimuth yoke, 6061-T6 black anodised, 48 x 18 x 16 mm, two M5 push screws oppose each other on the cradle tongue")
for i, sx in enumerate((-18.0, 18.0)):
    add("BF_Scr_Yoke_%d" % (i + 1), to(shcs(3, 10, k=3.0, dk=5.5), M_y(sx, YS + 23.0, 307.5)), GM, "stainless", "steel", "ISO 4762 M3 x 10 A2-70")

def knob(r, h, bore=0.0, pitch=1.0):
    return knurled_ring(r, h, 0.0, pitch=pitch, r_in=bore)
for i, sg in enumerate((-1, 1)):                     # i = 0 -> the screw on the observer's right (-x)
    tag = ("R", "L")[i]
    x_tip = sg * 8.0
    shank = Part.makeCylinder(2.5, 20.5, V(0, 0, 0), V(0, 0, 1)).fuse(Part.makeSphere(2.5, V(0, 0, 0)))
    hd = knob(7.0, 8.0, pitch=1.1).translated(V(0, 0, 20.0))
    hd = hd.cut(Part.makeCylinder(2.2, 0.6, V(0, 0, 27.6), V(0, 0, 1)))
    scr = shank.fuse(hd)
    # local +Z -> world +x*sg starting at the tip (|x| = 8 + 2.5 ball radius -> tip touches the tongue)
    M = M_x(sg * (8.0 + 2.5), YAZ, Z_AZ, sg)
    add("BF_AzScrew_%s" % tag, to(scr, M), GM, "alu_black_knurl", "steel",
        "Azimuth push screw M5 x 0.5 fine, stainless, ball tip, 14 mm knurled head (black anodised aluminium)")
    jam = knob(5.5, 3.0, bore=2.5, pitch=0.9)
    add("BF_AzLockNut_%s" % tag, to(jam, M_x(sg * 24.3, YAZ, Z_AZ, sg)), GM, "alu_black_knurl", "alu", "Knurled jam nut M5 x 0.5, locks the azimuth setting")

# ---- elevation screw: M6 x 0.75, knurled knob on top of the cradle, ball tip on the hardened pad, knurled lock ring
el = Part.makeCylinder(3.0, CR1 + 2.5 - (YS + 8.0 + 3.0), V(0, 0, 3.0), V(0, 0, 1)).fuse(Part.makeSphere(3.0, V(0, 0, 3.0)))
kn = knob(8.0, 9.0, pitch=1.15).translated(V(0, 0, CR1 + 2.5 - (YS + 8.0)))
kn = kn.cut(revolve([(0, CR1 + 2.5 - (YS + 8.0) + 8.4), (4.0, CR1 + 2.5 - (YS + 8.0) + 8.4), (4.0, 40), (0, 40)]))
el = el.fuse(kn)
add("BF_ElevScrew", to(el, M_y(0.0, YS + 8.0, Z_ELEV)), GM, "alu_black_knurl", "steel",
    "Elevation screw M6 x 0.75 fine, stainless, ball tip on the hardened pad, 16 mm knurled knob; 0.75 mm per turn = about 23 arcmin per turn on the sky")
add("BF_ElevLockRing", to(knob(6.5, 2.5, bore=3.0, pitch=0.9), M_y(0.0, CR1, Z_ELEV)), GM, "alu_natural_knurl", "alu",
    "Knurled lock ring M6 x 0.75 on the elevation screw (natural aluminium so it is found in the dark by touch and torch)")

# ---- hold-down studs: springs pull the cradle onto the ball and the elevation screw
for i, sx in enumerate((-X_STUD, X_STUD)):
    tag = ("R", "L")[i]
    add("BF_Stud_%s" % tag, yc(2.5, YS + 1.0, 281.0, sx, Z_STUD).fuse(Part.makeSphere(2.5, V(sx, 281.0, Z_STUD)).common(yc(2.5, 281.0, 282.0, sx, Z_STUD))),
        GM, "stainless", "steel", "Hold-down stud M5, A2-70, threaded into the base and secured with Loctite 243")
    spr = coil_spring(4.6, 0.7, 12.0, 4.0, closed=True)
    add("BF_Spring_%s" % tag, to(spr, M_y(sx, CR1, Z_STUD)), GM, "spring_steel", "steel",
        "Compression spring 10.6 OD x 1.4 wire x 12 mm (installed), stainless 1.4310; about 25 N each at the set height")
    add("BF_Washer_%s" % tag, yc(6.0, 276.0, 277.0, sx, Z_STUD).cut(yc(2.7, 275, 278, sx, Z_STUD)), GM, "stainless", "steel", "Washer ISO 7089 M5 A2")
    add("BF_StudNut_%s" % tag, to(knob(6.5, 5.0, bore=2.5, pitch=1.0), M_y(sx, 277.0, Z_STUD)), GM, "alu_black_knurl", "alu",
        "Knurled thumb nut M5: sets the spring preload and clamps the cradle once aligned")

# ---- eye-spacing slide: both tubes ride on two cross rods; one pinion between two racks moves them equally and oppositely, so the
#      finder stays centred on x = 0 and the two axes stay parallel (the same principle as the main binoscope's eye-spacing slide)
XW = STOP_MAX / 2 + 10.0                                     # inner face of the end walls = outer stop
sb_ = bx(-XW - 5, XW + 5, CR1, 267.0, 192.0, 266.0)
for sg in (-1, 1):
    sb_ = sb_.fuse(bx(min(sg * XW, sg * (XW + 5)), max(sg * XW, sg * (XW + 5)), 267.0, 283.0, 200.0, 266.0))
XB = STOP_MIN / 2 - 10.0                                     # half width of the bearing blocks = inner stop
for z0, z1 in ((214.0, 224.0), (242.0, 252.0)):
    sb_ = sb_.fuse(bx(-XB, XB, 267.0, 285.0, z0, z1))
sb_ = sb_.removeSplitter()
sb_ = sb_.makeFillet(4.0, [e for e in sb_.Edges if abs(e.BoundBox.YLength - 3.0) < 1e-3 and e.BoundBox.ZMax < 193 and e.BoundBox.XLength < 1e-3])
for z in Z_RODS:
    sb_ = sb_.cut(xc(3.0, -XW - 6, XW + 6, Y_ROD, z))
sb_ = sb_.cut(zc(2.5, 210.0, 253.0, 0.0, Y_PIN))
for z in (219.0, 247.0):
    sb_ = sb_.cut(yc(2.5, CR1 - 1, 271.5, 0.0, z))
idx = bx(-0.15, 0.15, 284.8, 285.02, 217.0, 223.8)                # index line on the rear bearing block, on the centre line
sb_ = sb_.cut(idx)
add("BF_IPD_Index", idx, GM, "mark_white", "label", "Index line of the eye-spacing scale, engraved and filled white")
add("BF_SlideBase", sb_, GM, "alu_black", "alu", "Eye-spacing slide base, 6061-T6 black anodised; guide rod seats, pinion bearings, stops at 54.0 and 76.5 mm")
for i, z in enumerate((219.0, 247.0)):
    add("BF_Scr_Slide_%d" % (i + 1), to(shcs(5, 10, k=5.0, dk=8.5), App.Placement(V(0, CR0 + 5.2, z), App.Rotation(V(1, 0, 0), 90))),
        GM, "stainless", "steel", "ISO 4762 M5 x 10 A2-70, from under the cradle into the slide base")
for i, z in enumerate(Z_RODS):
    add("BF_GuideRod_%d" % (i + 1), xc(3.0, -XW - 5, XW + 5, Y_ROD, z), GM, "chrome", "steel", "Guide rod 6 h6, hardened and ground, retained in the end walls")

P_T, BL = math.pi * 0.5, 0.10                                # module 0.5 rack pitch, backlash
T20 = math.tan(math.radians(20))
def rack(x0, x1, y_pitch, up):
    """Rack along x, z 226..240; up = +1 teeth point to +y.  A gap is centred on x = 0 at nominal eye spacing."""
    r = bx(x0, x1, min(y_pitch - up * 0.625, y_pitch - up * 4.0), max(y_pitch - up * 0.625, y_pitch - up * 4.0), 226.0, 240.0)
    w = P_T / 4 - BL / 2
    k = math.ceil((x0 + 0.8) / P_T - 0.5)
    teeth = []
    while (k + 0.5) * P_T <= x1 - 0.8:
        c = (k + 0.5) * P_T
        a, b = w + 0.63 * T20, w - 0.5 * T20
        pts = [V(c - a, y_pitch - up * 0.63, 226), V(c + a, y_pitch - up * 0.63, 226), V(c + b, y_pitch + up * 0.5, 226), V(c - b, y_pitch + up * 0.5, 226)]
        teeth.append(Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, 14.0))); k += 1
    return r.fuse(teeth)
pts = []
for k in range(16):                                          # 16-tooth pinion, a tooth at the top and at the bottom at nominal spacing
    c = math.pi / 2 + k * 2 * math.pi / 16
    for r_, h_ in ((3.375, -0.46), (R_PIN, -(P_T / 4 - BL / 2)), (4.5, -(P_T / 4 - BL / 2 - 0.26)), (4.5, P_T / 4 - BL / 2 - 0.26), (R_PIN, P_T / 4 - BL / 2), (3.375, 0.46)):
        a = c + h_ / r_
        pts.append(V(r_ * math.cos(a), r_ * math.sin(a), 224.0))
gear = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, 18.0))
shaft = gear.fuse(Part.makeCylinder(2.5, 72.0, V(0, 0, 180.0), V(0, 0, 1))).translated(V(0, Y_PIN, 0))
add("BF_IPD_Pinion", shaft, GM, "steel_bright", "steel", "Eye-spacing pinion, module 0.5, 16 teeth, in one piece with its 5 mm shaft, stainless")
add("BF_IPD_Knob", knob(9.5, 11.0, bore=2.5, pitch=1.2).translated(V(0, Y_PIN, 179.5)), GM, "alu_black_knurl", "alu",
    "Eye-spacing knob, 19 mm knurled, facing the observer; 54 to 76 mm in 0.44 turn")
add("BF_IPD_Spacer", zc(3.4, 199.0, 214.0, 0.0, Y_PIN).cut(zc(2.5, 198.0, 215.0, 0.0, Y_PIN)), GM, "brass", "brass", "Clamp sleeve on the pinion shaft")
add("BF_IPD_LockNut", knob(8.0, 6.0, bore=2.5, pitch=1.0).translated(V(0, Y_PIN, 193.0)), GM, "alu_natural_knurl", "alu",
    "Knurled lock nut on the pinion shaft: clamps the bearing block between pinion and sleeve and so holds the eye spacing")

# ================================================================================================ the binocular (6 x 30, 45 deg, erect image)
def body(tag):
    cx = CXS[tag]; sg = 1 if cx > 0 else -1
    tube_ = revolve([(16.5, 176.0), (20.0, 176.0), (20.0, 292.0), (16.5, 292.0)]).translated(V(cx, A, 0))
    hous = rbx(cx - 19, cx + 19, A - 21, A + 19, 128.0, 184.0, 5.0)
    # 45 deg face on the top rear where the eyepiece leaves the prism
    P0 = V(cx, A, ZP)
    cutter = Part.makeBox(200, 200, 200, V(-100, -100, 14.0))
    cutter = to(cutter, frame_from_axis(P0, D45, V(1, 0, 0)))
    hous = hous.cut(cutter)
    boss = to(Part.makeCylinder(14.0, 12.0, V(0, 0, 8.0), V(0, 0, 1)), frame_from_axis(P0, D45, V(1, 0, 0)))
    b = tube_.fuse(hous).fuse(boss)
    # foot under the tube, cast with the body, that stands on the slide carriage
    b = b.fuse(bx(cx - 9, cx + 9, 287.0, A - 12.0, 206.0, 260.0))
    # internal cavities
    b = b.cut(zc(16.5, 170.0, 294.0, cx, A))
    cav = bx(cx - 14, cx + 14, A - 16, A + 14, 134.0, 178.0)
    b = b.cut(cav.cut(to(Part.makeBox(200, 200, 200, V(-100, -100, 11.0)), frame_from_axis(P0, D45, V(1, 0, 0)))))   # leaves a 3 mm wall at the 45 deg face
    b = b.cut(to(Part.makeCylinder(10.8, 30.0, V(0, 0, 0.0), V(0, 0, 1)), frame_from_axis(P0, D45, V(1, 0, 0))))
    b = b.cut(to(Part.makeCylinder(12.75, 6.1, V(0, 0, 14.0), V(0, 0, 1)), frame_from_axis(P0, D45, V(1, 0, 0))))   # socket for the eyepiece barrel
    for z in (218.0, 248.0):
        b = b.cut(yc(2.0, 286.0, 292.5, cx, z))                                                                       # M4 tapped, from the carriage
    # cover-plate recess on the outer side of the prism housing
    xo = cx + sg * 19
    b = b.cut(rbx(min(xo, xo - sg * 0.6), max(xo, xo - sg * 0.6), A - 15.0, A + 13.0, 136.0, 176.0, 4.0, "x"))
    for (yy, zz) in ((A - 11.0, 140.0), (A + 9.0, 140.0), (A - 11.0, 172.0), (A + 9.0, 172.0)):
        b = b.cut(xc(0.62, min(xo, xo - sg * 4.0), max(xo, xo - sg * 4.0), yy, zz))         # M1.6 tapped holes of the cover
    return b

for tag in ("L", "R"):
    cx = CXS[tag]; sg = 1 if cx > 0 else -1
    P0 = V(cx, A, ZP); ME = frame_from_axis(P0, D45, V(1, 0, 0))
    add("BF_Body_%s" % tag, body(tag), GB, "body_black", "body",
        "Binocular body %s, die-cast aluminium, black satin powder coat; prism housing, objective tube and mounting foot in one casting" % tag)
    # slide carriage under the tube, with its rack in one piece (left: teeth down onto the pinion, right: teeth up from below)
    car = bx(cx - 10, cx + 10, 267.4, 287.0, 202.0, 264.0)
    car = car.makeFillet(1.5, [e for e in car.Edges if abs(e.tangentAt(e.FirstParameter).y) > 0.99])
    xi = cx - sg * 11.0
    xe = -sg * 8.5
    car = car.fuse(rack(min(xi, xe), max(xi, xe), Y_PIN + sg * R_PIN, -sg))
    for z in Z_RODS:
        car = car.cut(xc(4.2, cx - 11, cx + 11, Y_ROD, z))
    for z in (218.0, 248.0):
        car = car.cut(yc(2.2, 266.0, 288.0, cx, z)).cut(yc(3.7, 266.0, 272.0, cx, z))
    if tag == "L":                                           # scale on top of the left rack, read against the index line in the gap between the tubes
        marks = [bx(-(i_ - IPD) / 2 - 0.09, -(i_ - IPD) / 2 + 0.09, 286.8, 287.02, 226.3, 230.5 if i_ in (54, 64, 76) else 228.8) for i_ in range(54, 77, 2)]
        marks = Part.makeCompound(marks)
        car = car.cut(marks)
        add("BF_IPD_Scale_L", marks, GB, "mark_white", "label", "Eye-spacing scale 54 to 76 mm, one line per 2 mm, engraved and filled white")
    add("BF_Carriage_%s" % tag, car, GB, "alu_black", "alu", "Eye-spacing carriage %s with its rack (module 0.5), 6061-T6 black anodised" % tag)
    for i, z in enumerate(Z_RODS):
        add("BF_Bush_%s_%d" % (tag, i + 1), xc(4.2, cx - 10, cx + 10, Y_ROD, z).cut(xc(3.0, cx - 11, cx + 11, Y_ROD, z)), GB, "brass", "brass", "Plain bearing bush 6 x 8.4 x 20, sintered bronze")
    for i, z in enumerate((218.0, 248.0)):
        add("BF_Scr_Foot_%s_%d" % (tag, i + 1), to(shcs(4, 20, k=4.0, dk=7.0), App.Placement(V(cx, 272.0, z), App.Rotation(V(1, 0, 0), 90))), GB, "stainless", "steel", "ISO 4762 M4 x 20 A2-70, carriage to body foot")
    # rubber armour with longitudinal grip ribs
    arm = knurled_ring(21.8, 84.0, 0.0, pitch=3.4, depth=0.75, chamfer=1.2, r_in=20.0).translated(V(cx, A, 182.0))
    arm = arm.cut(shapes_now["BF_Body_%s" % tag]).cut(bx(cx - 9, cx + 9, 286.0, A - 12.0, 206.0, 260.0))      # moulded round the foot
    add("BF_Armour_%s" % tag, arm, GB, "rubber_armour", "rubber", "Rubber armour on the objective tube, ribbed, NBR/PVC black")
    # sliding dew shield
    dew = revolve([(20.1, 276.0), (21.9, 276.0), (22.2, 278.0), (22.2, 334.5), (21.6, 336.0), (19.4, 336.0), (19.4, 335.0), (20.1, 334.0)]).translated(V(cx, A, 0))
    add("BF_DewShield_%s" % tag, dew, GB, "body_black", "alu", "Sliding dew shield 44 mm OD, aluminium, black outside, flocked inside")
    add("BF_DewFlock_%s" % tag, revolve([(19.95, 304.5), (20.1, 304.5), (20.1, 333.8), (19.95, 333.8)]).translated(V(cx, A, 0)), GB, "flocking", "label",
        "Flocking film inside the dew shield (light trap)")
    # objective cell, cemented doublet, retaining ring
    cell = revolve([(14.2, 292.0), (20.0, 292.0), (20.0, 304.0), (16.8, 304.0), (16.8, 303.0), (15.25, 303.0), (15.25, 296.0), (14.2, 296.0)]).translated(V(cx, A, 0))
    add("BF_ObjCell_%s" % tag, cell, GB, "body_black", "alu", "Objective cell, aluminium, black; screws into the tube, collimation by the cell")
    l1 = lens(15.2, 301.66, 297.94, 110.0, 110.0).common(Part.makeCylinder(15.2, 10, V(0, 0, 295), V(0, 0, 1)))
    l2 = lens(15.2, 299.0, 296.0, -110.0, 0).cut(Part.makeSphere(110.0, V(0, 0, 297.94 + 110.0)))
    add("BF_ObjCrown_%s" % tag, l1.translated(V(cx, A, 0)), GB, "glass_objective", "glass", "Objective front element, biconvex, crown glass, multi-coated, 30.4 mm")
    add("BF_ObjFlint_%s" % tag, l2.translated(V(cx, A, 0)), GB, "glass_clear", "flint", "Objective rear element, plano-concave, flint glass, cemented (achromat f = 120 mm)")
    ring = revolve([(14.0, 300.85), (15.2, 300.85), (15.2, 303.6), (14.0, 303.6)])
    for a in (0, 180):
        ring = ring.cut(Part.makeBox(1.2, 4.0, 1.2, V(-0.6, 12.6, 302.5)).rotated(V(0, 0, 0), V(0, 0, 1), a + 90))
    add("BF_ObjRing_%s" % tag, ring.translated(V(cx, A, 0)), GB, "flat_black", "alu", "Retaining ring of the objective, spanner slots, matt black")
    # prism (Schmidt-Pechan + 45 deg deviation, erect image), modelled as its glass envelope inside the housing
    pr = bx(cx - 12.5, cx + 12.5, A - 14.5, A + 12.5, 137.0, 175.0)
    pr = pr.cut(to(Part.makeBox(100, 100, 100, V(-50, -50, 10.0)), ME))
    add("BF_Prism_%s" % tag, pr, GB, "glass_clear", "glass", "Erecting prism set (BaK4), 45 deg deviation; modelled as its envelope")
    # prism cover plate + four slotted screws
    xo = cx + sg * 19
    cov = rbx(min(xo, xo - sg * 0.6), max(xo, xo - sg * 0.6), A - 14.6, A + 12.6, 136.4, 175.6, 3.6, "x")
    for yy, zz in ((A - 11.0, 140.0), (A + 9.0, 140.0), (A - 11.0, 172.0), (A + 9.0, 172.0)):
        cov = cov.cut(xc(0.65, xo - 2, xo + 2, yy, zz))
    add("BF_PrismCover_%s" % tag, cov, GB, "body_black", "alu", "Prism cover plate, aluminium 0.6 mm, black satin")
    for k, (yy, zz) in enumerate(((A - 11.0, 140.0), (A + 9.0, 140.0), (A - 11.0, 172.0), (A + 9.0, 172.0))):
        add("BF_Scr_Cover_%s_%d" % (tag, k + 1), to(cheese_slot(1.1, 0.9, 3.0), M_x(xo, yy, zz, sg)), GB, "black_oxide", "steel", "Slotted cheese head M1.6 x 3, blackened")
    # eyepiece: barrel, helical focusing ring with diopter scale, fold-down rubber eyecup, eye lens
    barrel = revolve([(10.0, 14.0), (12.7, 14.0), (12.7, 34.0), (13.2, 34.0), (13.2, 44.0), (14.2, 46.0), (14.2, 50.5), (11.2, 50.5), (11.2, 49.0), (10.0, 49.0)])
    add("BF_EyeBarrel_%s" % tag, to(barrel, ME), GB, "body_black", "alu", "Eyepiece barrel (Erfle type, f = 20 mm, 6x), helical focuser")
    fr = knurled_ring(15.6, 13.0, 20.5, pitch=2.0, depth=0.7, chamfer=1.0, r_in=12.75)
    add("BF_FocusRing_%s" % tag, to(fr, ME), GB, "rubber_grip", "rubber", "Diopter focusing ring, rubber-gripped, -5..+3 dpt")
    sc = revolve([(13.2, 34.0), (14.4, 34.0), (14.4, 35.8), (13.2, 35.8)])
    for k in range(-5, 4):
        a = math.radians(90 + 14 * k)
        t = Part.makeBox(0.35, 1.6 if k % 5 else 2.4, 1.0, V(-0.175, 0, 0)); t.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(a) - 90)
        t.translate(V(13.95 * math.cos(a), 13.95 * math.sin(a), 34.6)); t = t.translated(V(0, 0, 0))
        sc = sc.cut(t)
    add("BF_DiopterScale_%s" % tag, to(sc, ME), GB, "alu_natural", "alu", "Diopter scale ring, engraved -5 .. 0 .. +3")
    cup = revolve([(10.6, 50.5), (14.6, 50.5), (15.6, 53.0), (15.6, 61.0), (15.0, 62.5), (13.8, 63.0), (12.0, 63.0), (11.0, 62.0), (11.0, 52.0), (10.6, 51.5)])
    add("BF_Eyecup_%s" % tag, to(cup, ME), GB, "rubber_soft", "rubber", "Fold-down rubber eyecup; eye relief 15 mm")
    el_ = lens(10.0, 49.6, 47.6, 0, 26.0)
    add("BF_EyeLens_%s" % tag, to(el_, ME), GB, "glass_objective", "glass", "Eye lens, multi-coated")

# illuminated reticle module on the right prism housing (cross-hair in the right eyepiece), rheostat knob with red window
xo = CXS["R"] - 19.0
illum = xc(6.0, xo - 9.0, xo - 0.6, A - 1.0, 158.0)
add("BF_ReticleIllum", illum, GB, "body_black", "alu", "Reticle illuminator housing (CR2032 inside), red LED >= 620 nm, illuminates the cross-hair in the right eyepiece")
rk = knurled_ring(6.8, 6.0, 0.0, pitch=1.0).cut(Part.makeCylinder(2.0, 1.0, V(0, 0, 5.5), V(0, 0, 1)))
add("BF_ReticleKnob", to(rk, M_x(xo - 9.0, A - 1.0, 158.0, -1)), GB, "alu_black_knurl", "alu", "Rheostat knob: off + 10 brightness steps")
add("BF_ReticleWindow", to(Part.makeCylinder(2.0, 0.45, V(0, 0, 5.5), V(0, 0, 1)), M_x(xo - 9.0, A - 1.0, 158.0, -1)), GB, "led_red", "glass", "Red indicator window")

# labels on the flat top of the prism housings (text is added in Blender)
for tag, txt in (("L", "L18 NEVER point at the Sun - caps ON in daylight"), ("R", "6 x 30  7.5 deg  GB-16 finder")):
    cx = CXS[tag]
    lab = bx(cx - 12.5, cx + 12.5, A + 19.02, A + 19.22, 157.5, 175.0)
    add("BF_Label_%s" % tag, lab, GB, "label_black" if tag == "L" else "label_black", "label", "Label: " + txt)

# objective caps (tethered EPDM, ON in daylight, hazard H03) are a loose accessory and are not modelled fitted.

# ================================================================================================ checks, mass, output
shapes = {n: s for n, s, *_ in parts}
for n, s, *_ in parts:
    if not s.isValid():
        print("INVALID", n)
print("parts", len(parts))

SIDE = {n: ("P" if n in ("BF_IPD_Pinion", "BF_IPD_Knob", "BF_IPD_LockNut") else "L" if g == GB and "_L" in n[-4:] else "R" if g == GB else "") for n, s, g, *_ in parts}
for n in ("BF_ReticleIllum", "BF_ReticleKnob", "BF_ReticleWindow"):
    SIDE[n] = "R"
def at_ipd(n, ipd):
    s, dx = shapes[n], (ipd - IPD) / 2
    if SIDE[n] in ("L", "R"):
        return s.translated(V(dx if SIDE[n] == "L" else -dx, 0, 0))
    if SIDE[n] == "P":
        return s.copy().rotate(V(0, Y_PIN, 0), V(0, 0, 1), math.degrees(-dx / R_PIN))
    return s
print("sides", {k: sum(1 for v in SIDE.values() if v == k) for k in ("", "L", "R", "P")})
# interference between parts (allow touching): report overlaps > 1 mm3
names = [p[0] for p in parts]
def overlaps(ipd):
    sh = {n: at_ipd(n, ipd) for n in names}
    bb_ = {n: sh[n].BoundBox for n in names}
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if not bb_[a].intersect(bb_[b]) or (ipd != IPD and SIDE[a] == SIDE[b]):
                continue                                      # parts that move together are checked once, at nominal
            v = sh[a].common(sh[b]).Volume
            if v > (0.05 if "Pinion" in a + b else 0.5):
                out.append((a, b, round(v, 2)))
    return out
clash = {}
for ipd in (STOP_MIN, 60.0, IPD, 70.0, IPD_MAX, STOP_MAX):
    clash[str(ipd)] = overlaps(ipd)
    d_dew = at_ipd("BF_DewShield_L", ipd).distToShape(at_ipd("BF_DewShield_R", ipd))[0]
    d_eye = at_ipd("BF_Eyecup_L", ipd).distToShape(at_ipd("BF_Eyecup_R", ipd))[0]
    ex = [at_ipd("BF_EyeLens_" + t, ipd).BoundBox.Center.x for t in "LR"]
    print("IPD %.1f: eye lenses %.2f apart, centre %.3f, dew shields %.1f apart, eyecups %.1f apart, overlaps %s" % (ipd, ex[0] - ex[1], sum(ex) / 2, d_dew, d_eye, clash[str(ipd)]))
# beyond the stops the carriages must hit the base
print("stops hold:", [round(at_ipd("BF_Carriage_L", i).common(shapes["BF_SlideBase"]).Volume, 1) for i in (STOP_MIN - 0.4, STOP_MAX + 0.4)])

# against the telescope: every solid of OTA_Origin in the main model
MAIN = os.path.join(os.path.dirname(ROOT), "Backup Files","Superseded models","Before binocular finder","GB16_Binocular_Telescope.FCStd")
ext = []
OLD = set()
if os.path.exists(MAIN):
    d = App.openDocument(MAIN)
    ota = d.getObject("OTA_Origin")
    swept = {n: [at_ipd(n, i) for i in ((IPD,) if SIDE[n] in ("", "P") else (STOP_MIN, IPD, STOP_MAX))] for n in names}
    bbs = {}
    for n in names:
        bbs[n] = App.BoundBox()
        for q in swept[n]:
            bbs[n].add(q.BoundBox)
    env = App.BoundBox()
    for n in names:
        env.add(bbs[n])
    for o in d.Objects:
        if not o.TypeId.startswith("Part::") or ota not in o.InListRecursive or o.Shape.isNull():
            continue
        if o.Label.startswith("Finder_") or o.Label.startswith("Scr_Finder") or o.Label.startswith("Lbl_L18"):
            OLD.add(o.Label); continue
        bb = o.Shape.BoundBox
        if not bb.intersect(env):
            continue
        for n in names:
            if n.startswith("BF_RivetNut") or not bb.intersect(bbs[n]):
                continue
            try:
                v = max(o.Shape.common(q).Volume for q in swept[n])
            except Exception:
                v = -1
            if v > 0.5:
                ext.append((n, o.Label, round(v, 1)))
    App.closeDocument(d.Name)
print("clashes with the telescope (rivet nuts excluded, they pass through their holes):", ext)
print("rev M finder parts replaced:", sorted(OLD))

def com(s):
    if hasattr(s, "CenterOfMass"):
        return s.CenterOfMass
    m, t = 0.0, V(0, 0, 0)
    for so in s.Solids:
        m += so.Volume; t += so.CenterOfMass * so.Volume
    return t * (1.0 / m) if m else V(0, 0, 0)
# mass properties
tot_m, mom = 0.0, V(0, 0, 0)
rows = []
for n, s, g, mat, dens, desc in parts:
    m = s.Volume * DENS[dens] / 1000.0          # g
    c = com(s)
    tot_m += m; mom += c * m
    bb = s.BoundBox
    rows.append(dict(name=n, side=SIDE[n], group=g, material=mat, density=DENS[dens], mass_g=round(m, 2), volume_mm3=round(s.Volume, 1), cg=[round(c.x, 1), round(c.y, 1), round(c.z, 1)],
                     bbox=[round(v, 2) for v in (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)], description=desc))
cg = mom * (1.0 / tot_m)
print("total mass %.0f g, CG (%.1f, %.1f, %.1f)" % (tot_m, cg.x, cg.y, cg.z))

# write the FreeCAD document
doc = App.newDocument("GB16_Binocular_Finder")
top = doc.addObject("App::Part", "Binocular_Finder")
top.Label = "Binocular_Finder"
grp = {}
for g in (GM,):
    grp[g] = doc.addObject("App::DocumentObjectGroup", g)
    top.addObject(grp[g])
SET = doc.addObject("App::VarSet", "Finder_Settings")
SET.addProperty("App::PropertyFloatConstraint", "IPD_mm", "Eye spacing", "Eye spacing in mm, 54 to 76 as on the main binoscope")
SET.IPD_mm = (IPD, IPD_MIN, IPD_MAX, 0.5)
mover = {}
for k, nm in (("L", "Slide_Left"), ("R", "Slide_Right"), ("P", "IPD_Drive")):
    mover[k] = doc.addObject("App::Part", nm); top.addObject(mover[k])
mover["L"].setExpression(".Placement.Base.x", "(Finder_Settings.IPD_mm - %g) / 2 * 1 mm" % IPD)
mover["R"].setExpression(".Placement.Base.x", "-(Finder_Settings.IPD_mm - %g) / 2 * 1 mm" % IPD)
mover["P"].Placement = App.Placement(V(0, Y_PIN, 0), App.Rotation(V(0, 0, 1), 0))
mover["P"].setExpression(".Placement.Rotation.Angle", "-(Finder_Settings.IPD_mm - %g) / 2 / %g * 180 / pi * 1 deg" % (IPD, R_PIN))
for n, s, g, mat, dens, desc in parts:
    if SIDE[n] == "P":
        s = s.translated(V(0, -Y_PIN, 0))
    o = doc.addObject("Part::Feature", n)
    o.Shape = s
    for k, v in (("material", mat), ("description", desc)):
        o.addProperty("App::PropertyString", k, "GB16")
        setattr(o, k, v)
    o.addProperty("App::PropertyFloat", "mass_g", "GB16"); o.mass_g = next(r["mass_g"] for r in rows if r["name"] == n)
    (mover[SIDE[n]] if SIDE[n] else grp[g]).addObject(o)
ref = doc.addObject("Part::Feature", "REF_Housing_Shell_Top")
ref.Shape = bx(-140, 140, YS - 3.0, YS, 90.0, 400.0)
ref.addProperty("App::PropertyString", "material", "GB16"); ref.material = "reference"
ref.addProperty("App::PropertyString", "description", "GB16"); ref.description = "Reference only (not a part): the top of the housing shell under the finder, 3 mm wall"
doc.recompute()
for i in (54.0, 76.0, IPD):                                   # prove that the setting drives the model
    SET.IPD_mm = i; doc.recompute()
    x = [doc.getObject("BF_EyeLens_" + t).getGlobalPlacement().Base.x - doc.getObject("BF_EyeLens_" + t).Placement.Base.x for t in "LR"]
    print("FreeCAD IPD_mm = %g -> sides moved %.2f / %.2f mm, drive %.1f deg" % (i, x[0], x[1], math.degrees(mover["P"].Placement.Rotation.Angle) * mover["P"].Placement.Rotation.Axis.z))
fc = os.path.join(ROOT, "GB16_Binocular_Finder.FCStd")
doc.saveAs(fc)
import Import
Import.export([top], os.path.join(ROOT, "GB16_Binocular_Finder.step"))

# meshes for Blender
for n, s, *_ in parts:
    v, t = tessellate(s, lin=0.03 if s.BoundBox.DiagonalLength < 40 else 0.06, ang=10.0)
    np.savez(os.path.join(OUT, n + ".npz"), v=v, t=t)
json.dump(dict(ipd=dict(nominal=IPD, min=IPD_MIN, max=IPD_MAX, stop_min=STOP_MIN, stop_max=STOP_MAX, pinion_r=R_PIN, pinion_y=Y_PIN), frame="OTA_Origin of model/GB16_Binocular_Telescope (telescope frame, mm)", total_mass_g=tot_m, cg=[cg.x, cg.y, cg.z],
               overlaps=clash, clashes_with_telescope=ext, replaces=sorted(OLD), parts=rows), open(os.path.join(OUT, "parts.json"), "w"), indent=1)
print("saved", fc)
