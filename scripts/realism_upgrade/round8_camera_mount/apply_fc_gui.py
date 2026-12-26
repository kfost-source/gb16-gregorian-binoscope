# GUI pass (freecad.exe, offscreen): put the upgraded parts into the FreeCAD model, colour them, save.
import FreeCAD as App, FreeCADGui as Gui, Part, os, json, traceback
W = os.environ["GBW"]
ARGS = dict(a.split("=", 1) for a in os.environ.get("GB_ARGS", "").split() if "=" in a)
SRC, DST, MODS = ARGS["in"], ARGS["out"], ARGS["mods"].split(",")
log = open(os.path.join(W, "apply_fc.log"), "w")
def P(*a): log.write(" ".join(str(x) for x in a) + "\n"); log.flush()
exec(open(os.path.join(W, "fc_mat.py")).read())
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
            o.Shape = sh
            for p in ("Material", "Assembly", "Note", "StandardPart"):
                if p=="StandardPart" and p in pr and not hasattr(o,p): o.addProperty("App::PropertyString",p,"GB16",p)
                if p in pr and hasattr(o, p): setattr(o, p, str(pr[p]))
            if "Mass_kg" in pr:
                if not hasattr(o, "Mass_kg"): o.addProperty("App::PropertyFloat", "Mass_kg", "GB16", "mass in kg")
                o.Mass_kg = float(pr["Mass_kg"])
            if m.get("same_mat"): continue
            mat = pr["Material"].split(",")[0].strip()
            vo = o.ViewObject
            vo.ShapeAppearance = [material(mat)]
            rgb = MAT[mat][0]; k = 0.35 if max(rgb) > 0.25 else 2.2
            lc = tuple(min(1.0, max(0.02, c * k + (0.0 if k < 1 else 0.06))) for c in rgb)
            vo.LineColor = lc; vo.PointColor = lc; vo.LineWidth = 1.0; vo.PointSize = 1.0
        P("module", mname, len(meta["parts"]))
    doc.recompute()
    P("replaced", n_rep, "new", n_new, "objects", len(doc.Objects))
    doc.saveAs(DST)
    P("saved", DST)
except Exception:
    P("ERR", traceback.format_exc())
log.close()
os._exit(0)
