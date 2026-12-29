"""Parts lists for round 18 (eyepiece tray 9 mm further out, mains inlet in its own box): only the changed and new rows are written, all others stay as they were.
usage: lists.py <folder with a/ and b/ made by round6 bom.py from the model before and after>"""
import csv, os, re, sys
W = sys.argv[1]; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "cad", "out") + "/"; OLD = os.environ.get("OLD_LISTS", O)
rd = lambda p: list(csv.reader(open(p, encoding="utf-8-sig", newline="")))
def wr(f, rows, quote=None):
    raw = open(OLD + f, "rb").read(); nl = "\r\n" if b"\r\n" in raw else "\n"
    with open(O + f, "w", encoding="utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8", newline="") as fh:
        if quote is None: csv.writer(fh, lineterminator=nl).writerows(rows)
        else:
            for i, r in enumerate(rows): fh.write(",".join(v if i == 0 or k not in quote else '"%s"' % v for k, v in enumerate(map(str, r))) + nl)
a, b, o = (rd(p) for p in (W + "/a/BOM_revN.csv", W + "/b/BOM_revN.csv", OLD + "BOM_revN.csv")); key = lambda r: (r[0], r[1], r[5]); A, B = {key(r): r for r in a}, {key(r): r for r in b}; H = {key(r) for r in o}; out = []
for r in o:
    n = B.get(key(r)); out.append(n if n and key(r) in A and A[key(r)] != n else r)
    if out[-1] is not r: print("changed", r[1], r[7], "->", n[7])
for r in b:
    if key(r) in A or key(r) in H: continue
    i = max((j for j, q in enumerate(out) if q[0] == r[0] and (q[3], q[1]) < (r[3], r[1])), default=len(out) - 1); out.insert(i + 1, r); print("new", r[:4], r[7])
wr("BOM_revN.csv", out); wr("Mass_Budget_revN.csv", rd(W + "/b/Mass_Budget_revN.csv"))
print("BOM", len(o) - 1, "->", len(out) - 1, "kg", round(sum(float(r[7] or 0) for r in out[1:]) / 1000, 3))
# fasteners
M5, M3, R = "ISO 4762 - M5 x 16 - A2-70", "ISO 7380-1 - M3 x 8 - A2-70", "round 18: "; F = rd(OLD + "Fasteners_revN.csv"); h, F = F[0], F[1:]
F += [[M5, "socket head cap screw", 2, "Pwr_InletBox", "Pier_LiftColumn_Outer", "tapped through", 5.5, 4.2, 9.0, 7.0, "", 3.8, "Scr_InletBox_1 ... Scr_InletBox_2", R + "from inside the box, into the wall of the outer column"],
      [M3, "button head screw", 4, "Pwr_InletBox_Lid", "Pwr_InletBox", "tapped blind", 3.4, 2.5, 3.0, 5.0, "", 0.6, "Scr_InletBoxLid_1 ... Scr_InletBoxLid_4", R + "ESTIMATE, confirm; into the four corner bosses, gasket under the lid"],
      [M3, "button head screw", 2, "Pwr_MainsInlet", "Pwr_InletBox", "tapped through", 3.4, 2.5, 2.0, 3.0, "", 0.6, "Scr_MainsInlet_1 ... Scr_MainsInlet_2", R + "ESTIMATE, confirm; only 3 mm of thread in the floor of the box, a nut inside is better"]]
F.sort(key=lambda r: r[0]); wr("Fasteners_revN.csv", [h] + F, quote=(0, 1, 3, 4, 5, 10, 12, 13))
T = {r[0]: int(r[1]) for r in rd(OLD + "Fasteners_totals_revN.csv")[1:]}; t0 = sum(T.values())
for k, n in ((M5, 2), (M3, 6)): T[k] = T.get(k, 0) + n
wr("Fasteners_totals_revN.csv", [["designation", "quantity for one instrument"]] + [[k, v] for k, v in sorted(T.items())]); print("fasteners", t0, "->", sum(T.values()), len(T))
# joints
J = rd(OLD + "Joints_revN.csv"); n0 = len(J); J = [r for r in J if (r[1], r[2]) != ("Pwr_MainsInlet", "Pwr_Supply")]; ad = lambda *v: J.append(list(v))
for i in "12": ad("screwed", "Pwr_InletBox", "Pier_LiftColumn_Outer", M5); ad("screwed", "Scr_InletBox_" + i, "Pwr_InletBox", "head seat"); ad("thread", "Scr_InletBox_" + i, "Pier_LiftColumn_Outer", M5)
for i in "1234": ad("screwed", "Pwr_InletBox_Lid", "Pwr_InletBox", M3); ad("screwed", "Scr_InletBoxLid_" + i, "Pwr_InletBox_Lid", "head seat"); ad("thread", "Scr_InletBoxLid_" + i, "Pwr_InletBox", M3)
for i in "12": ad("screwed", "Pwr_MainsInlet", "Pwr_InletBox", M3); ad("screwed", "Scr_MainsInlet_" + i, "Pwr_MainsInlet", "head seat"); ad("thread", "Scr_MainsInlet_" + i, "Pwr_InletBox", M3)
ad("fitted", "Pwr_InletBox_Gland", "Pwr_InletBox", "M12 x 1.5 with its nut inside"); ad("clamped", "Cbl_SupplyMains", "Pwr_InletBox_Gland", "sealing insert of the gland"); ad("bought", "Cbl_SupplyMains", "Pwr_Supply", "the supply's own lead, moulded in")
wr("Joints_revN.csv", J, quote=(1, 2, 3)); print("joints", n0 - 1, "->", len(J) - 1)
