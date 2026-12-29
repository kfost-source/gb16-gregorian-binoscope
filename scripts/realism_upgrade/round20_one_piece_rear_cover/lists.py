"""Parts, joint and mass lists for round 20 (rear cover in one piece again). usage: lists.py <meta.json written by q20.py>      Only rows of the cover change."""
import csv, json, os, sys
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "cad", "out") + "/"; M = json.load(open(sys.argv[1])); P = M["parts"]; GONE = set(M["remove"])
def rd(f): raw = open(O + f, "rb").read(); return list(csv.reader(open(O + f, encoding="utf-8-sig", newline=""))), "\r\n" if b"\r\n" in raw else "\n", "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
def wr(f, rows, nl, enc, quote=()):
    with open(O + f, "w", encoding=enc, newline="") as h:
        if not quote: csv.writer(h, lineterminator=nl).writerows(rows)
        else: h.writelines(",".join(v if i == 0 or k not in quote else '"%s"' % v for k, v in enumerate(r)) + nl for i, r in enumerate(rows))
R, nl, enc = rd("BOM_revN.csv"); old = sum(float(r[7]) for r in R[1:] if r[1] in P or r[1] in GONE); out = [r for r in R if r[1] not in GONE]
for r in out:
    if r[1] in P: g = round(P[r[1]]["props"]["Mass_kg"] * 1000, 1); r[6] = r[7] = str(g); r[8] = P[r[1]]["props"]["Note"]
new = sum(float(r[7]) for r in out[1:] if r[1] in P); dkg = (new - old) / 1000; wr("BOM_revN.csv", out, nl, enc); print("BOM", len(R) - 1, "->", len(out) - 1, "kg", round(dkg, 4))
R, nl, enc = rd("Mass_Budget_revN.csv"); 
for r in R:
    if r[:2] in (["telescope", "Housing"], ["telescope", "TOTAL"]): r[3] = "%.3f" % (float(r[3]) + dkg); r[4] = "%.3f" % (float(r[4]) + dkg)
    if r[0] == "headline": r[3] = "%.3f" % (float(r[3]) + dkg); print(r)
wr("Mass_Budget_revN.csv", R, nl, enc)
sw = lambda r: ["Rear_Cover" if v == "Rear_Cover_Upper" else v for v in r]; bad = lambda r: r[a] in ("Rear_Cover_Gasket_Upper", "Rear_Cover_Trim_Window_Upper") or r[a] == "Rear_Cover_Upper" and r[a + 1] == "Rear_Cover"
for f, a, q in (("Joints_revN.csv", 1, (1, 2, 3)), ("Joints_gaps_revN.csv", 0, ())):
    R, nl, enc = rd(f); S = [sw(r) for r in R if not bad(r)]; wr(f, S, nl, enc, q); print(f, len(R) - 1, "->", len(S) - 1)
