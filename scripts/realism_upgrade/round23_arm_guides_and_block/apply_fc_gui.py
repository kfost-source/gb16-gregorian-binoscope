# GUI pass (freecad.exe, offscreen): put the upgraded parts into the FreeCAD model, colour them, save.
import FreeCAD as App, FreeCADGui as Gui, Part, os, json, traceback
W = os.environ["GBW"]
ARGS = dict(a.split("=", 1) for a in os.environ.get("GB_ARGS", "").split() if "=" in a)
SRC, DST, MODS = ARGS["in"], ARGS["out"], ARGS["mods"].split(",")
log = open(os.path.join(W, "apply_fc.log"), "w")
def P(*a): log.write(" ".join(str(x) for x in a) + "\n"); log.flush()
exec(open(os.path.join(W, "fc_mat.py")).read())
def carry_look(old, app, new):
    """Colours per face for a re-made part: each new face takes the colour of the nearest old face that looks the same way (see apply_bl.py)."""
    def nrm(f, p):
        u, v = f.Surface.parameter(p); return f.normalAt(u, v)
    out = []
    for f in new.Faces:
        a, b, c, d = f.ParameterRange; pts = [f.valueAt(a + (b - a) * i, c + (d - c) * j) for i in (.5, .37, .63) for j in (.5, .21, .79)]
        p = next((q for q in pts if f.isInside(q, 1e-3, True)), pts[0]); n = nrm(f, p); v = Part.Vertex(p); best = None
        for i, g in enumerate(old.Faces):
            t, pq, _ = g.distToShape(v); s = t + (0 if nrm(g, pq[0][0]).dot(n) > .8 else 50)
            if best is None or s < best[0]: best = (s, i)
        out.append(app[best[1]])
    return out
try:
    doc = App.openDocument(SRC)
    n_new = n_rep = 0
    for mname in MODS:
        d = os.path.join(W, "mods", mname)
        meta = json.load(open(os.path.join(d, "meta.json")))
        for cn, m16 in meta.get("containers", {}).items():
            if doc.getObject(cn): continue
            c = doc.addObject("App::Part", cn); c.Label = cn; c.Placement = App.Placement(App.Matrix(*m16)); P("container", cn)
        for n in meta["remove"]:
            if doc.getObject(n): doc.removeObject(n); P("removed", n)
        for name, m in meta["parts"].items():
            sh = Part.Shape(); sh.importBrep(os.path.join(d, name + ".brep"))
            o = doc.getObject(name)
            pr = m["props"]
            if o is None:
                o = doc.addObject("Part::Feature", name); o.Label = name
                if o.Name != name: P("WARNING name", name, o.Name)
                doc.getObject(m["group"]).addObject(o)
                for p, typ in (("Material", "App::PropertyString"), ("Assembly", "App::PropertyString"), ("Note", "App::PropertyString")):
                    o.addProperty(typ, p, "GB16", p)
                o.addProperty("App::PropertyFloat", "Mass_kg", "GB16", "mass in kg")
                n_new += 1
            else:
                n_rep += 1
            look = None
            if name != 'Housing_Shell' and name in {q.Name for q in doc.Objects} and o.TypeId == 'Part::Feature' and not o.Shape.isNull():
                app = list(o.ViewObject.ShapeAppearance)
                if name != 'Rear_Cover' and len(app) == len(o.Shape.Faces) and len({tuple(round(c, 3) for c in q.DiffuseColor) for q in app}) > 1: look = carry_look(o.Shape, app, sh)
            o.Shape = sh; P('put', name)
            for p in ("Material", "Assembly", "Note", "StandardPart"):
                if p=="StandardPart" and p in pr and not hasattr(o,p): o.addProperty("App::PropertyString",p,"GB16",p)
                if p in pr and hasattr(o, p): setattr(o, p, str(pr[p]))
            if "Mass_kg" in pr:
                if not hasattr(o, "Mass_kg"): o.addProperty("App::PropertyFloat", "Mass_kg", "GB16", "mass in kg")
                o.Mass_kg = float(pr["Mass_kg"])
            if m.get("same_mat"): continue
            mat = pr["Material"].split(",")[0].strip()
            vo = o.ViewObject
            if mat not in MAT: P('keeps its colour', name, mat); continue
            vo.ShapeAppearance = look or [material(mat)]
            if look: P('look kept', name, len(look), 'faces')
            rgb = MAT[mat][0]; k = 0.35 if max(rgb) > 0.25 else 2.2
            lc = tuple(min(1.0, max(0.02, c * k + (0.0 if k < 1 else 0.06))) for c in rgb)
            vo.LineColor = lc; vo.PointColor = lc; vo.LineWidth = 1.0; vo.PointSize = 1.0
        for n, t in meta.get("notes", {}).items():
            for p, x in t.items(): assert hasattr(doc.getObject(n), p), (n, p); setattr(doc.getObject(n), p, x)
        P("module", mname, len(meta["parts"]))
    # black interior: faces that look inwards on the mirror housing and the rear cover
    fl = material("flocking")
    for n in [x for x in ("Housing_Shell", "Rear_Cover", "Rear_Cover_Upper") if doc.getObject(x)]:
        o = doc.getObject(n); app = list(o.ViewObject.ShapeAppearance); k = rs = 0; white = material('paint_white')
        if len(app) != len(o.Shape.Faces): app = [app[0]] * len(o.Shape.Faces)
        for i, f in enumerate(o.Shape.Faces):
            a, b, c, d = f.ParameterRange; p = f.valueAt((a + b) / 2, (c + d) / 2); nn = f.normalAt((a + b) / 2, (c + d) / 2)
            cx = max(-235, min(235, p.x)); r = App.Vector(p.x - cx, p.y, 0)
            if f.Area > 400 and (r.Length > 200 and nn.dot(r) < -.3 * r.Length or n != "Housing_Shell" and nn.z > .3): app[i] = fl; k += 1
            elif max(app[i].DiffuseColor[:3]) < .2: app[i] = white; rs += 1        # black carried over from the old shape's cut edges
        o.ViewObject.ShapeAppearance = app; P("black inside", n, rs, "back to white", k, "of", len(app))
    for cn in ('Housing_Cart','Lifting_Frame','Pier_Truck','Pier_LiftingBar','Pier_HubBlock'):      # hidden container: accessories
        if doc.getObject(cn):
            doc.getObject(cn).ViewObject.Visibility = False
            for o in doc.getObject(cn).Group: o.ViewObject.Visibility = False
    doc.recompute()
    P("replaced", n_rep, "new", n_new, "objects", len(doc.Objects))
    doc.saveAs(DST)
    P("saved", DST)
except Exception:
    P("ERR", traceback.format_exc())
log.close()
os._exit(0)
