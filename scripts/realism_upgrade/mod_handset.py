"""Modern hand controller: slim touchscreen handset with a rubber bumper, D-pad and four keys, red night-mode display."""
import sys, math
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gbx import *
FONT = r"C:/Windows/Fonts/segoeuib.ttf"; FONT_R = r"C:/Windows/Fonts/segoeui.ttf"
M = Module("handset")
old = shp("Fork_Handset")
# frame of the old handset: n = front normal, up = long axis, x = global x
fr = [f for f in old.Faces if type(f.Surface).__name__ == "Plane" and f.Area > 7000]
fr.sort(key=lambda f: f.normalAt(0, 0).y)
back, front = fr[0], fr[1]
n = front.normalAt(0, 0); n.normalize()
up = V(0, 0, 1) - n * n.z; up.normalize()
xa = up.cross(n); xa.normalize()
c = old.Solids[0].CenterOfMass
t_old = (front.CenterOfMass - back.CenterOfMass).dot(n)
bottom = min((v.Point - c).dot(up) for v in old.Vertexes)
W, H, T = 66.0, 150.0, 18.0
# back face on the same plane (rests on the cradle), bottom edge where it was (stands on the shelf)
o = c + n * (-t_old / 2) + up * (bottom + H / 2)          # centre of the back face
Mh = App.Matrix(xa.x, up.x, n.x, o.x, xa.y, up.y, n.y, o.y, xa.z, up.z, n.z, o.z, 0, 0, 0, 1)

def rbox(w, h, t, r, z0=0.0, fil=0.0):
    f = Part.Face(rounded_rect_wire(w, h, r)); s = f.extrude(V(0, 0, t)); s.translate(V(0, 0, z0))
    if fil > 0:
        ed = [e for e in s.Edges if abs(e.BoundBox.ZLength) < 1e-6 and abs(e.BoundBox.ZMax - (z0 + t)) < 1e-6]
        s = s.makeFillet(fil, ed)
    return s

def text_faces(line, size, font=FONT):
    ws = Part.makeWireString(line, font, size, 0.0)
    faces = [Part.makeFace(ch, "Part::FaceMakerBullseye") for ch in ws if ch]
    return Part.makeCompound(faces)

def text_at(line, size, x, y, align="c", font=FONT):
    tf = text_faces(line, size, font); bb = tf.BoundBox
    dx = {"c": -bb.Center.x, "l": -bb.XMin, "r": -bb.XMax}[align]
    tf.translate(V(x + dx, y - size * 0.36, 0)); return tf

R = 11.0
def CF(r, ctr):
    return Part.Face(Part.Wire([Part.makeCircle(r, ctr)]))
# ---- body (inner core) and bumper
core = rbox(W - 3.0, H - 3.0, T - 0.6, R - 1.5, 0.0, 1.2)
bumper = rbox(W, H, T, R, 0.0, 2.2).cut(rbox(W - 3.0, H - 3.0, T + 2, R - 1.5, -1))
# grip ribs on the bumper sides
ribs = []
for k in range(14):
    zc = -H / 2 + 30 + k * 4.5
    for sx in (-1, 1):
        b = Part.makeBox(1.0, 1.6, T - 6, V(sx * (W / 2) - (0.6 if sx > 0 else 0.4), zc, 3)); ribs.append(b)
bumper = bumper.fuse(ribs).removeSplitter()
# cable boot at the bottom
boot = Part.makeCone(5.5, 4.0, 10.0, V(0, -H / 2 + 0.5, T / 2), V(0, -1, 0))
bumper = bumper.fuse(boot).removeSplitter()
# ---- screen (glass) in the upper part, keys below
SW, SH = W - 10.0, 84.0
sy = H / 2 - 8.0 - SH / 2
core = core.cut(rbox(SW + 1.0, SH + 1.0, 1.0, 4.5, T - 1.0 - 0.6).translated(V(0, sy, 0)))
glass = rbox(SW, SH, 0.9, 4.0, T - 1.4).translated(V(0, sy, 0))
# ---- display content (red, night mode) on the glass
ztop = T - 0.5
ui = []
ui += [text_at("GB-16", 3.2, -SW / 2 + 4, sy + SH / 2 - 5, "l"), text_at("TRACKING", 2.6, SW / 2 - 4, sy + SH / 2 - 5, "r", FONT_R)]
ui.append(Part.Face(Part.makePolygon([V(-SW / 2 + 3, sy + SH / 2 - 9.2, 0), V(SW / 2 - 3, sy + SH / 2 - 9.2, 0), V(SW / 2 - 3, sy + SH / 2 - 8.8, 0), V(-SW / 2 + 3, sy + SH / 2 - 8.8, 0), V(-SW / 2 + 3, sy + SH / 2 - 9.2, 0)])))
ui.append(text_at("M31", 11.0, 0, sy + SH / 2 - 20, "c"))
ui.append(text_at("Andromeda Galaxy", 3.4, 0, sy + SH / 2 - 29, "c", FONT_R))
# finder reticle
cy = sy - 4.8
for rr_, w_ in ((10.0, 0.45), (5.0, 0.35)):
    ui.append(CF(rr_ + w_ / 2, V(0, cy, 0)).cut(CF(rr_ - w_ / 2, V(0, cy, 0))))
for dx, dy in ((1, 0), (0, 1)):
    for sg in (-1, 1):
        a = V(sg * dx * 6.5, cy + sg * dy * 6.5, 0); b = V(sg * dx * 13.5, cy + sg * dy * 13.5, 0)
        p = V(-dy * 0.2, dx * 0.2, 0)
        ui.append(Part.Face(Part.makePolygon([a + p, b + p, b - p, a - p, a + p])))
ui.append(CF(0.7, V(0, cy, 0)))
ui.append(text_at("Az 047.3\u00b0", 3.0, -SW / 2 + 4, sy - SH / 2 + 20, "l", FONT_R))
ui.append(text_at("Alt 62.8\u00b0", 3.0, SW / 2 - 4, sy - SH / 2 + 20, "r", FONT_R))
# soft keys along the bottom of the screen
for i, lab in enumerate(("GOTO", "ALIGN", "MENU")):
    x = (-1 + i) * (SW / 3)
    ui.append(Part.Face(rounded_rect_wire(SW / 3 - 3, 7.0, 1.5)).translated(V(x, sy - SH / 2 + 7, 0)).cut(
        Part.Face(rounded_rect_wire(SW / 3 - 3.8, 6.2, 1.1)).translated(V(x, sy - SH / 2 + 7, 0))))
    ui.append(text_at(lab, 2.5, x, sy - SH / 2 + 7, "c"))
disp = Part.makeCompound([f.extrude(V(0, 0, 0.04)) for comp in ui for f in (comp.Faces if hasattr(comp, "Faces") else [comp])])
disp.translate(V(0, 0, T - 0.5))
# ---- keys: D-pad (four arrows round an OK key) and four function keys
ky = sy - SH / 2 - 22.0
keys = []
ring_o, ring_i = 15.0, 7.6
for k in range(4):
    a0 = 45 + 90 * k
    wedge = Part.Face(Part.makePolygon([V(0, ky, 0), V(30 * math.cos(math.radians(a0 + 3)), ky + 30 * math.sin(math.radians(a0 + 3)), 0),
                                         V(30 * math.cos(math.radians(a0 + 45)), ky + 30 * math.sin(math.radians(a0 + 45)), 0),
                                         V(30 * math.cos(math.radians(a0 + 87)), ky + 30 * math.sin(math.radians(a0 + 87)), 0), V(0, ky, 0)]))
    s = CF(ring_o, V(0, ky, 0)).common(wedge).cut(CF(ring_i + 0.6, V(0, ky, 0)))
    k3 = s.extrude(V(0, 0, 1.6)).translated(V(0, 0, T - 0.6))
    # raised arrow on each segment
    am = math.radians(a0 + 45); rm = (ring_o + ring_i) / 2
    cx, cyy = rm * math.cos(am), ky + rm * math.sin(am)
    tip = V(cx + 2.2 * math.cos(am), cyy + 2.2 * math.sin(am), 0); bl = V(cx - 1.4 * math.cos(am) + 2.0 * math.sin(am), cyy - 1.4 * math.sin(am) - 2.0 * math.cos(am), 0)
    br = V(cx - 1.4 * math.cos(am) - 2.0 * math.sin(am), cyy - 1.4 * math.sin(am) + 2.0 * math.cos(am), 0)
    arr = Part.Face(Part.makePolygon([tip, bl, br, tip])).extrude(V(0, 0, 0.4)).translated(V(0, 0, T + 1.0))
    keys += [k3, arr]
ok = Part.makeCylinder(ring_i, 1.9, V(0, ky, T - 0.6))
ok = ok.makeFillet(0.6, [e for e in ok.Edges if e.BoundBox.ZMax > T + 1.2])
keys.append(ok)
for i, (dx, dy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
    kx = dx * 24.5; kyy = ky + dy * 12.0
    b = rbox(10.0, 7.0, 1.5, 2.5, T - 0.6, 0.5).translated(V(kx, kyy, 0)); keys.append(b)
keys_s = keys[0].multiFuse(keys[1:]) if len(keys) > 1 else keys[0]
# key wells in the core
core = core.cut(Part.makeCylinder(ring_o + 0.6, 1.0, V(0, ky, T - 1.0)))
for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
    core = core.cut(rbox(10.8, 7.8, 1.0, 2.9, T - 1.0).translated(V(dx * 24.5, ky + dy * 12.0, 0)))
# ---- key legends (printed)
leg = [text_at("STOP", 1.9, -24.5, ky + 12.0 - 6.2, "c"), text_at("SPEED", 1.9, 24.5, ky + 12.0 - 6.2, "c"),
       text_at("FOCUS", 1.9, -24.5, ky - 12.0 - 6.2, "c"), text_at("PARK", 1.9, 24.5, ky - 12.0 - 6.2, "c")]
legend = Part.makeCompound([f.extrude(V(0, 0, 0.03)) for comp in leg for f in comp.Faces]).translated(V(0, 0, T - 0.6))
# magnet steel plate on the back (holds it on the cradle)
plate = rbox(40.0, 30.0, 0.8, 3.0, -0.8).translated(V(0, -H / 2 + 35, 0))

cr = xform(shp("Fork_HandsetCradle"), cont_of("Fork_HandsetCradle"), cont_of("Fork_Handset"))
slot = Part.makeCylinder(6.5, 14.0, V(0, -H / 2 + 1.0, T / 2), V(0, -1, 0)).fuse(Part.makeBox(13.0, 14.0, 30.0, V(-6.5, -H / 2 - 13.0, T / 2)))
cr2 = cr.cut(place(slot, Mh)).removeSplitter()
print("cradle", cr2.isValid(), len(cr2.Solids), "removed", cr.Volume - cr2.Volume)
M.put("Fork_HandsetCradle", xform(cr2, cont_of("Fork_Handset"), cont_of("Fork_HandsetCradle")),
      note=IDX["parts"]["Fork_HandsetCradle"]["props"].get("Note", "") + "; 13 mm open slot in the shelf for the handset's cable boot", lin=0.03)
note0 = IDX["parts"]["Fork_Handset"]["props"]["Note"]
M.put("Fork_Handset", place(core, Mh), mat="plastic_grey", mass=0.24,
      note="hand controller, modern: 66 x 150 x 18 mm glass-fibre PC/ABS housing, 4.3-inch sunlight-readable touchscreen behind "
      "chemically toughened glass with a red night-vision mode, backlit D-pad with OK key and four function keys (STOP, SPEED, FOCUS, PARK), "
      "IP54; " + note0, lin=0.02, ang=8)
M.put("Fork_Handset_Bumper", place(bumper, Mh), like="Fork_Handset", mat="rubber_grip", mass=0.04,
      note="over-moulded TPE bumper round the hand controller, ribbed grip on the sides, strain-relief boot for the coiled lead", lin=0.02, ang=8)
M.put("Fork_Handset_Screen", place(glass, Mh), mat="screen_glass", note="4.3-inch touchscreen, 480 x 800 px IPS, toughened cover glass, anti-glare", lin=0.02)
M.put("Fork_Handset_Display", place(disp, Mh), like="Fork_Handset_Screen", mat="led_red", mass=0.0,
      note="the screen's picture (night mode): object, reticle, Az/Alt readout and soft keys GOTO / ALIGN / MENU", lin=0.005, ang=8)
M.put("Fork_Handset_Keys", place(keys_s, Mh), mat="delrin_black", note="silicone keys: four-way D-pad with raised arrows, OK key, four function keys", lin=0.01, ang=8)
M.put("Fork_Handset_KeyLegends", place(legend, Mh), like="Fork_Handset_Keys", mat="label_ink", mass=0.0, note="printed key legends", lin=0.005, ang=8)
M.put("Fork_Handset_MagnetPlate", place(plate, Mh), like="Fork_Handset", mat="steel", mass=0.008, note="steel plate on the back for the cradle's magnet", lin=0.05)
M.save()
