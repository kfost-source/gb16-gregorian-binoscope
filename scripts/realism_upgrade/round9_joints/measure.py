"""freecadcmd: gap between the two parts of every joint of Joints_revN.csv in a COPY of the model. env DOC, CSV, OUT, K, OF (shard), SKIP (json of joints not to repeat).
Light pairs: exact shape distance. Heavy pairs (many faces): distance from up to 400 mesh points of each part near the other, an upper bound."""
import FreeCAD as A, csv, json, os, time
E = os.environ; K, OF = int(E["K"]), int(E["OF"]); d = A.openDocument(E["DOC"], True); import Part
P = {o.Label: o for o in d.Objects if o.isDerivedFrom("Part::Feature") and not o.Shape.isNull()}; G = {}
def g(n):
    if n not in G: s = P[n].Shape.copy(); s.Placement = P[n].getGlobalPlacement(); G[n] = s
    return G[n]
inst = lambda n: [n] if n in P else [n + s for s in ("_L", "_R") if n + s in P]
def near(a, b):
    """upper bound of the distance: mesh points of a that lie near b, against b's faces near the point"""
    q = b.BoundBox; best = 99.; v, _ = a.tessellate(.2); L = [p for p in v if q.XMin - .5 < p.x < q.XMax + .5 and q.YMin - .5 < p.y < q.YMax + .5 and q.ZMin - .5 < p.z < q.ZMax + .5]
    t = time.time(); fb = [(f, f.BoundBox) for f in b.Faces]
    for p in L[::max(1, len(L) // 400)]:
        c = [f for f, x in fb if x.XMin - .3 < p.x < x.XMax + .3 and x.YMin - .3 < p.y < x.YMax + .3 and x.ZMin - .3 < p.z < x.ZMax + .3]
        for f in c:
            best = min(best, Part.Vertex(p).distToShape(f)[0])
            if best < .005: return best
        if time.time() - t > 40: break
    return best
J = list(csv.DictReader(open(E["CSV"], encoding="utf-8"))); skip = set(json.load(open(E["SKIP"]))) if E.get("SKIP") else set(); jobs = {}
for i, j in enumerate(J):
    if i in skip: continue
    a, b = inst(j["part"]), inst(j["held to"])
    for x, y in (zip(a, b) if len(a) == len(b) == 2 else [(x, y) for x in a for y in b]): jobs.setdefault((x, y), []).append(i)
jobs = sorted(jobs, key=lambda q: len(P[q[0]].Shape.Faces) * len(P[q[1]].Shape.Faces))[K::OF]; out = []; t0 = time.time(); print("pairs", len(jobs), flush=True)
for x, y in jobs:
    a, b = g(x), g(y); p, q = a.BoundBox, b.BoundBox; w = len(a.Faces) * len(b.Faces)
    sep = max(p.XMin - q.XMax, q.XMin - p.XMax, p.YMin - q.YMax, q.YMin - p.YMax, p.ZMin - q.ZMax, q.ZMin - p.ZMax)
    try: r = (round(sep, 3), "box") if sep > 3 else (round(a.distToShape(b)[0], 3), "exact") if w < 6000 else (round(min(near(a, b), near(b, a)), 3), "mesh")
    except Exception as e: r = (-1, "error")
    out.append([x, y, *r]); json.dump(out, open(E["OUT"] + "_%d.json" % K, "w"))
print("DONE", round(time.time() - t0), flush=True)
