"""Parts, screw, joint and mass lists for round 22 (two threads and plugs in the cross-beam). usage: lists.py   Truck and bar are accessories and not in the lists, like the housing cart."""
import csv, os
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "cad", "out") + "/"; S = "ISO 4026 - M12 x 12 - A4-70"; T = "two M12 x 25 threads in the top of the solid ends, for the lifting bar of the pier unit (round 22)"
def rd(f): raw = open(O + f, "rb").read(); return list(csv.reader(open(O + f, encoding="utf-8-sig", newline=""))), "\r\n" if b"\r\n" in raw else "\n", "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
def wr(f, rows, nl, enc, quote=()):
    with open(O + f, "w", encoding=enc, newline="") as h:
        if not quote: csv.writer(h, lineterminator=nl).writerows(rows)
        else: h.writelines(",".join(v if i == 0 or k not in quote else '"%s"' % v for k, v in enumerate(r)) + nl for i, r in enumerate(rows))
R, nl, enc = rd("BOM_revN.csv"); i = next(k for k, r in enumerate(R) if r[1] == "Fork_CrossBeam"); r = R[i]; assert "round 22" not in r[8]; dk = 11497.4 - float(r[7]) + 18.4; r[6] = r[7] = "11497.4"; r[8] += "; " + T
k = next(k for k, r in enumerate(R) if r[1] == "Fork_ArmLatch_Ledge"); R.insert(k + 1, ["Fork", "Fork_LiftPlug", "2", "fastener", "stainless", S, "9.2", "18.4", "closes the thread for the lifting bar"]); wr("BOM_revN.csv", R, nl, enc); print("BOM", len(R) - 1, round(dk, 1), "g")
R, nl, enc = rd("Mass_Budget_revN.csv")
for r in R:
    if r[:2] in (["az", "Fork"], ["az", "TOTAL"]): r[3] = "%.3f" % (float(r[3]) + dk / 1000); r[4] = "%.3f" % (float(r[4]) + dk / 1000); print(r)
    if r[0] == "headline": r[3] = "%.3f" % (float(r[3]) + dk / 1000); print(r)
wr("Mass_Budget_revN.csv", R, nl, enc)
f = "Fasteners_revN.csv"; L = open(O + f, encoding="utf-8-sig", newline="").read(); nl = "\r\n" if "\r\n" in L else "\n"; L = L.split(nl); i = next(k for k, l in enumerate(L) if l.startswith('"ISO 4026 - M10 x 75'))
L.insert(i + 1, '"%s","set screw, flat point",2,"","Fork_CrossBeam","tapped blind",,10.2,0.0,12.0,"",,"Fork_LiftPlug_L, Fork_LiftPlug_R","round 22: only closes the thread for the lifting bar"' % S); open(O + f, "w", encoding="utf-8", newline="").write(nl.join(L))
f = "Fasteners_totals_revN.csv"; L = open(O + f, encoding="utf-8-sig", newline="").read(); nl = "\r\n" if "\r\n" in L else "\n"; L = L.split(nl); i = next(k for k, l in enumerate(L) if l.startswith("ISO 4026 - M10 x 75")); L.insert(i + 1, S + ",2"); open(O + f, "w", encoding="utf-8", newline="").write(nl.join(L))
N = ["Fork_LiftPlug_L", "Fork_LiftPlug_R"]
R, nl, enc = rd("Joints_revN.csv"); i = max(k for k, r in enumerate(R) if r[1].startswith("Fork_ArmLatch_Ledge")); R[i + 1:i + 1] = [["thread", n, "Fork_CrossBeam", S] for n in N]; wr("Joints_revN.csv", R, nl, enc, (1, 2, 3)); print("joints", len(R) - 1)
R, nl, enc = rd("Joints_gaps_revN.csv"); i = max(k for k, r in enumerate(R) if r[0].startswith("Fork_ArmLatch_Ledge")); R[i + 1:i + 1] = [[n, "Fork_CrossBeam", "0.0", "exact", "thread"] for n in N]; wr("Joints_gaps_revN.csv", R, nl, enc)
