"""Labels as real stickers: white vinyl with rounded corners, laid on (and following) the surface they are stuck to,
with black text in one style throughout (Segoe UI Bold, thin black border inset 1.2 mm)."""
import sys, math, time, os
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gbx import *
FONT = r"C:/Windows/Fonts/segoeuib.ttf"
T_VINYL, T_INK = 0.12, 0.03
T0 = time.time()
TEXT = {
    "Lbl_L1_L": "Sun Warning", "Lbl_L1_R": "Sun Warning",
    "Lbl_L2_L": "Cover Apertures", "Lbl_L2_R": "Cover Apertures",
    "Lbl_L4_L": "Lift Point", "Lbl_L4_R": "Lift Point",
    "Lbl_L5_L": "Tube Assembly", "Lbl_L5_R": "Tube Assembly",
    "Lbl_L7_Pier": "Pier", "Lbl_L7_AzBase": "Azimuth Head",
    "Lbl_L8": "Crush Hazard",
    "Lbl_L9_L": "Pinch Point", "Lbl_L9_R": "Pinch Point",
    "Lbl_L10": "Remote Slew", "Lbl_L11": "Rating Plate",
    "Lbl_L17": "Docking Anvil", "Lbl_L18": "Sun Warning",
    "Pwr_Supply_Label": "Power Supply",
}
HOSTS = {k: v[1] for k, v in IDX["hosts"].items()}
HOSTS["Pwr_Supply_Label"] = "Pwr_Supply"
ONLY = os.environ.get("GB_ARGS", "").split()

def label_frame(lab):
    """centre on the back face, outward normal n (away from the host), long axis u, short axis v, sizes"""
    fs = sorted(lab.Faces, key=lambda f: -f.Area)[:2]
    f = fs[0]
    n = f.normalAt(*f.Surface.parameter(f.CenterOfMass)); n.normalize()
    # edges of the big face: longest gives u
    es = sorted(f.Edges, key=lambda e: -e.Length)
    u = es[0].Vertexes[-1].Point - es[0].Vertexes[0].Point; L = u.Length; u.normalize()
    v = n.cross(u); v.normalize()
    W = max(e.Length for e in f.Edges); Hh = min(e.Length for e in f.Edges)
    c = lab.BoundBox.Center
    c = sum((ff.CenterOfMass for ff in fs), V()) * 0.5
    return c, n, u, v, W, Hh

def text_faces(lines, size, font=FONT):
    """faces of centred multi-line text in the XY plane (z=0), line spacing 1.35 x size"""
    out = []
    nl = len(lines)
    for i, ln in enumerate(lines):
        ws = Part.makeWireString(ln, font, size, 0.0)
        faces = []
        for ch in ws:
            if not ch: continue
            try:
                faces.append(Part.makeFace(ch, "Part::FaceMakerBullseye"))
            except Exception as e:
                print("char", e)
        comp = Part.makeCompound(faces)
        bb = comp.BoundBox
        y = (nl - 1) / 2.0 * 1.35 * size - i * 1.35 * size
        comp.translate(V(-bb.Center.x, y - size * 0.36, 0))
        out.append(comp)
    return Part.makeCompound(out)

def fit_text(txt, W, H):
    """choose 1 or 2 lines and the cap size that fits W x H with margins"""
    best = None
    words = txt.split()
    options = [[txt]] + ([[" ".join(words[:k]), " ".join(words[k:])] for k in range(1, len(words))] if len(words) > 1 else [])
    for lines in options:
        # measure at size 10
        tf = text_faces(lines, 10.0)
        bb = tf.BoundBox
        s = min((W - 2 * 3.2) / bb.XLength, (H - 2 * 3.0) / bb.YLength) * 10.0
        s = min(s, 0.42 * H / len(lines) * 1.6)
        if best is None or s > best[0] * 1.08:
            best = (s, lines)
    return best

def shell_between(face, t0, t1):
    """solid between the offsets t0 and t1 of a host face (t0 may be 0)"""
    a = face.makeOffsetShape(t1, 1e-4, fill=True)
    if t0 > 0:
        b = face.makeOffsetShape(t0, 1e-4, fill=True)
        a = a.cut(b)
    return a

def make_sticker(name):
    lab = shp(name)
    hn = HOSTS[name]
    host = xform(shp(hn), cont_of(hn), cont_of(name))
    c, n, u, v, W, H = label_frame(lab)
    # n must point away from the host
    if host.isInside(c + n * 0.5, 1e-3, True) or (host.distToShape(Part.Vertex(c + n * 1.0))[0] < host.distToShape(Part.Vertex(c - n * 1.0))[0]):
        n = n * -1; v = n.cross(u); v.normalize()
    # readable: text "up" (v) toward global +Z where possible
    gl = G(cont_of(name)); o0 = gl.multVec(V(0, 0, 0))
    vg = gl.multVec(v) - o0
    if vg.z < -0.15 or (abs(vg.z) <= 0.15 and (gl.multVec(u) - o0).x < 0):
        u = u * -1; v = v * -1
    # read horizontally when the long side stands (nearly) upright and the text still fits large enough
    ug = gl.multVec(u) - o0; vg0 = gl.multVec(v) - o0
    if abs(ug.z) > abs(vg0.z) + 0.2:
        s_long = fit_text(TEXT[name], W - 5, H - 5)[0]; s_short = fit_text(TEXT[name], H - 5, W - 5)[0]
        if s_short > 0.5 * s_long:
            u, v = v * -1, u
            W, H = H, W
            vg = gl.multVec(v) - o0
            if vg.z < 0: u = u * -1; v = v * -1
    # host face under the label centre
    d, pts, info = host.distToShape(Part.Vertex(c))
    p_on = pts[0][0]
    hf = None
    best = 1e9
    for f in host.Faces:
        dd = f.distToShape(Part.Vertex(p_on))[0]
        if dd < best: best, hf = dd, f
    uv = hf.Surface.parameter(p_on); fn = hf.normalAt(*uv)
    sign = 1.0 if fn.dot(n) > 0 else -1.0
    slab = hf.makeOffsetShape(sign * T_VINYL, 1e-4, fill=True)
    ink_slab = hf.makeOffsetShape(sign * (T_VINYL + T_INK), 1e-4, fill=True).cut(slab)
    rr = min(3.0, 0.2 * min(W, H))
    def frame_at(du, dv):
        q = p_on + u * du + v * dv
        dd, pp, _ = hf.distToShape(Part.Vertex(q))
        q = pp[0][0]
        return App.Matrix(u.x, v.x, n.x, q.x, u.y, v.y, n.y, q.y, u.z, v.z, n.z, q.z, 0, 0, 0, 1)
    def sticker_at(du, dv, w, h):
        Mf = frame_at(du, dv)
        fp = Part.Face(rounded_rect_wire(w, h, rr))
        prism = place(fp.extrude(V(0, 0, 16.0)).translated(V(0, 0, -8.0)), Mf)
        return slab.common(prism), Mf, fp.Area * T_VINYL
    # keep the whole sticker on the face: search the nearest position (then a smaller size) where nothing is cut off
    found = None
    for scale in (1.0, 0.9, 0.8, 0.7, 0.6):
        w, h = W * scale, H * scale
        cands = sorted(((du, dv) for du in [k * 2.5 for k in range(-12, 13)] for dv in [k * 2.5 for k in range(-12, 13)]), key=lambda t: t[0] ** 2 + t[1] ** 2)
        for du, dv in cands:
            st, Mf, full = sticker_at(du, dv, w, h)
            if st.Volume > 0.985 * full:
                found = (st, Mf, w, h, du, dv); break
        if found: break
    if not found:
        st, Mf, full = sticker_at(0, 0, W, H); found = (st, Mf, W, H, 0, 0)
        print("   WARNING: %s does not fit on one face of %s" % (name, hn))
    sticker, Mf, W, H, du, dv = found
    if du or dv or W != found[2]:
        pass
    if abs(du) + abs(dv) > 0: print("   moved %s by (%.1f, %.1f) mm to stay on the face; size %.0f x %.0f" % (name, du, dv, W, H))
    # ink: border + text, a 0.03 mm layer on the vinyl
    inset, bw = 1.2, 0.55
    if min(W, H) < 22: inset, bw = 0.9, 0.45
    ring = Part.Face(rounded_rect_wire(W - 2 * inset, H - 2 * inset, max(0.5, rr - inset))).cut(Part.Face(rounded_rect_wire(W - 2 * inset - 2 * bw, H - 2 * inset - 2 * bw, max(0.3, rr - inset - bw))))
    txt = TEXT[name]
    s, lines = fit_text(txt, W - 2 * (inset + bw), H - 2 * (inset + bw))
    tf = text_faces(lines, s)
    flat = Part.makeCompound([ring] + tf.Faces)
    ink_prism = place(Part.makeCompound([f.extrude(V(0, 0, 16.0)) for f in flat.Faces]).translated(V(0, 0, -8.0)), Mf)
    ink = ink_slab.common(ink_prism)
    print("%-18s host %-24s %5.1f x %4.1f  text %r size %.2f  vinyl %.1f mm3  %.0fs" % (name, hn, W, H, lines, s, sticker.Volume, time.time() - T0))
    return sticker, ink, lines, s, hn

M = Module("labels")
for name in TEXT:
    if ONLY and name not in ONLY: continue
    sticker, ink, lines, size, hn = make_sticker(name)
    old_note = IDX["parts"][name]["props"].get("Note", "")
    M.put(name, sticker, mat="label_white", note="sticker \"%s\": white polyester vinyl with clear laminate, 0.12 mm, rounded corners, stuck "
          "to %s and following its surface; %s" % (" ".join(lines), hn, old_note), lin=0.01, ang=6)
    M.put(name + "_Text", ink, like=name, mat="label_ink", mass=0.0, note="printed black text \"%s\" (Segoe UI Bold %.1f mm) and border of %s" % (" ".join(lines), size, name),
          lin=0.005, ang=6)
M.save()
print("done %.0fs" % (time.time() - T0))
