import FreeCAD as App, Part, json, os
W = os.path.dirname(os.path.abspath(__file__))
names = []
for m in "gears,belts,guard,base_wheels,base_welds,base_feet,base_cap,labels,handset".split(","):
    names += list(json.load(open(os.path.join(W, "mods", m, "meta.json")))["parts"])
out = open(os.path.join(W, "clash.txt"), "w")
for tag, path in (("new", W + "/out/GB16_Binocular_Telescope.FCStd"),):
    d = App.openDocument(path)
    G = {}
    for o in d.Objects:
        if o.TypeId == "Part::Feature":
            s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); G[o.Name] = s
    bad = []
    for n in names:
        if n not in G: continue
        s = G[n]
        if tag == "new" and not s.isValid(): out.write("INVALID %s\n" % n)
        for k, t in G.items():
            if k == n or (k in names and k < n): continue
            if not s.BoundBox.intersect(t.BoundBox): continue
            try:
                v = s.common(t).Volume
            except Exception as e:
                v = -1
            if abs(v) > 0.5:
                bad.append((n, k, round(v, 1)))
    out.write("== %s: %d parts, clashes > 0.5 mm3: %d\n" % (tag, len(G), len(bad)))
    for b in bad: out.write("  %s %s %s\n" % b)
    out.flush()
    App.closeDocument(d.Name)
