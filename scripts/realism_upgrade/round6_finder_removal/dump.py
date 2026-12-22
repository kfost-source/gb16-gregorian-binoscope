import FreeCAD as App, json, sys, os
out = os.environ["DUMP_OUT"]; files = os.environ["DUMP_IN"].split(";")
res = {}
for f in files:
    d = App.openDocument(f)
    for o in d.Objects:
        if not hasattr(o, "Shape") or o.TypeId not in ("Part::Feature", "Part::FeaturePython") : continue
        if o.Shape.isNull() or (not o.Shape.Solids and "Mass_kg" not in o.PropertiesList and not o.Shape.Faces): continue
        p = {k: getattr(o, k) for k in ("Material", "Assembly", "Mass_kg", "StandardPart", "Note", "MaterialSpec", "Kind", "Unit") if k in o.PropertiesList}
        p["vol"] = o.Shape.Volume if o.Shape.Solids else 0.0; p["solid"] = bool(o.Shape.Solids); p["file"] = os.path.basename(f); p["parents"] = [x.Label for x in o.InList if x.TypeId in ("App::Part", "App::DocumentObjectGroup", "App::LinkGroup")]; p["vis"] = bool(getattr(o, "Visibility", True))
        res[o.Label] = p
    App.closeDocument(d.Name)
json.dump(res, open(out, "w"), indent=0)
print("parts", len(res))
