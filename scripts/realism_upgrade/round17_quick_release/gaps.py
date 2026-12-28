"""Gaps of the joints that round 17 touched, measured by round9 measure.py in three parts (jg_0..2.json), written into Joints_gaps_revN.csv.
usage: gaps.py <folder with jg_*.json> <round6 dump of the model> <meta.json of the changed parts>"""
import csv, json, sys, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "cad", "out") + "/"; S, P, ch = sys.argv[1] + "/", set(json.load(open(sys.argv[2]))), set(json.load(open(sys.argv[3]))["parts"]); O = os.environ.get("OLD_LISTS", R)
J = list(csv.DictReader(open(R + "Joints_revN.csv", encoding="utf-8"))); M = [r for k in range(3) for r in json.load(open(S + "jg_%d.json" % k))]; G = {(r[0], r[1]): r for r in M}
raw = open(O + "Joints_gaps_revN.csv", encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in raw else "\n"; old = list(csv.reader(raw.splitlines()))
inst = lambda n: [n] if n in P else [n + s for s in ("_L", "_R") if n + s in P]; KD = {}
for j in J:
    for a in inst(j["part"]):
        for b in inst(j["held to"]): KD.setdefault((a, b), j["kind"])
out, done, nn = [old[0]], set(), 0
for r in old[1:]:
    k = (r[0], r[1])
    if r[0] not in P or r[1] not in P or k not in KD: continue
    if k in G: done.add(k); r = [r[0], r[1], G[k][2], G[k][3], KD[k]]
    out.append(r)
for k, q in G.items():
    if k not in done and k in KD: out.append([k[0], k[1], q[2], q[3], KD[k]]); nn += 1
csv.writer(open(R + "Joints_gaps_revN.csv", "w", encoding="utf-8", newline=""), lineterminator=nl).writerows(out)
print(len(old) - 1, "->", len(out) - 1, "new", nn, "new joints not measured", [k for k in KD if k[0] in ch and k not in {(r[0], r[1]) for r in out}]); print("changed and over 0.3:"); [print(r) for r in out[1:] if (r[0], r[1]) in G and float(r[2]) > .3]
