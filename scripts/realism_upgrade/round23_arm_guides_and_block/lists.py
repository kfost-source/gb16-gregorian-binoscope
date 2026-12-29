"""Parts, screw, joint and mass lists for round 23 (arm connectors on a floating plate with guide pins and dowels, tube springs and shims, new Glenair numbers).
usage: lists.py <json with {part: [mass, assembly, note, standard, volume, material]} from the new model>"""
import csv, os, sys, json, re
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "cad", "out") + "/"; F = json.load(open(sys.argv[1]))
def rd(f): raw = open(O + f, "rb").read(); return list(csv.reader(open(O + f, encoding="utf-8-sig", newline=""))), "\r\n" if b"\r\n" in raw else "\n", "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
def wr(f, rows, nl, enc, quote=()):
    with open(O + f, "w", encoding=enc, newline="") as h:
        if not quote: csv.writer(h, lineterminator=nl).writerows(rows)
        else: h.writelines(",".join(v if i == 0 or k not in quote else '"%s"' % v for k, v in enumerate(map(str, r))) + nl for i, r in enumerate(rows))
R, nl, enc = rd("BOM_revN.csv"); g0 = sum(float(r[7] or 0) for r in R[1:]); ix = {r[1]: r for r in R}
base = lambda n: re.sub(r"_[LR]$|_\d$", "", re.sub(r"_([LR])\d$", "", n))
def upd(row, *parts):                                           # mass, note and standard of a row from the model
    r = ix[row]; m = [F[p][0] * 1000 for p in parts]; r[2] = str(len(parts)); r[6], r[7] = "%.1f" % (sum(m) / len(m)), "%.1f" % sum(m); r[8] = F[parts[0]][2]
    if F[parts[0]][3]: r[5] = F[parts[0]][3]
for b in ("Fork_ArmPlug_Shell", "Fork_ArmSocket_Shell", "Fork_ArmPlug_Insert", "Fork_ArmSocket_Insert"): upd(b, b + "_L", b + "_R")
for b in ("Scr_ArmPlug", "Scr_ArmSocket"): upd(b, *[b + "_" + s for s in ("L1", "L2", "R1", "R2")])
upd("Alt_QD_Receptacle", "Alt_QD_Receptacle"); upd("Tube_QD_Shell", "Tube_QD_Shell"); upd("Alt_QD_Plate", "Alt_QD_Plate"); upd("Alt_Receiver", "Alt_Receiver_L", "Alt_Receiver_R"); upd("Tube_Lug", "Tube_Lug_L", "Tube_Lug_R")
ix["Fork_CrossBeam"][6] = ix["Fork_CrossBeam"][7] = "%.1f" % (F["Fork_CrossBeam"][0] * 1000); ix["Fork_CrossBeam"][8] += "; slot for the floating plate and two guide dowels at each end (round 23)"
for s in "LR":
    q = ix.get("Fork_Arm_" + s) or ix.get("Fork_Arm")
    if "Fork_Arm_" + s in ix: q[6] = q[7] = "%.1f" % (F["Fork_Arm_" + s][0] * 1000)
if "Fork_Arm" in ix: m = [F["Fork_Arm_" + s][0] * 1000 for s in "LR"]; ix["Fork_Arm"][6], ix["Fork_Arm"][7] = "%.1f" % (sum(m) / 2), "%.1f" % sum(m)
ix["Dew covers for the open connectors, 26-way"][5:9] = ["Glenair 289-003 (pins) and 289-019 (sockets) cover, 26-way, no screws (option N), finish MT, with lanyard and strap", "0", "0.0", "not drawn; one for each half, pushed on when the tube is off; try the fit on the first pair"]
ix["Dew covers for the open connectors, 44-way"][5:9] = ["Glenair 289-003 (pins) and 289-019 (sockets) cover, 44-way, no screws (option N), finish MT, with lanyard and strap", "0", "0.0", "not drawn; one for each half, pushed on when an arm is off; try the fit on the first pair"]
S4 = ("L1", "L2", "R1", "R2")
def new(after, asm, name, kind, mat, parts):
    m = [F[p][0] * 1000 for p in parts]; i = R.index(ix[after]) + 1; r = [asm, name, str(len(parts)), kind, mat, F[parts[0]][3], "%.1f" % (sum(m) / len(m)), "%.1f" % sum(m), F[parts[0]][2]]; assert name not in ix; R.insert(i, r); ix[name] = r
new("Fork_ArmSocket_Shell", "Fork", "Fork_ArmFloat_Plate", "part", "steel", ["Fork_ArmFloat_Plate_L", "Fork_ArmFloat_Plate_R"])
new("Fork_ArmFloat_Plate", "Fork", "Fork_ArmFloat_Pin", "part", "steel", ["Fork_ArmFloat_Pin_" + s for s in S4]); new("Fork_ArmFloat_Pin", "Fork", "Fork_ArmFloat_Bush", "part", "steel", ["Fork_ArmFloat_Bush_" + s for s in S4])
new("Fork_ArmFloat_Bush", "Fork", "Scr_ArmFloat", "fastener", "steel", ["Scr_ArmFloat_" + s for s in S4]); new("Scr_ArmFloat", "Fork", "Fork_ArmPlug_Shim", "part", "steel", ["Fork_ArmPlug_Shim_" + s for s in S4])
new("Fork_ArmPlug_Shim", "Fork", "Fork_ArmDowel", "part", "steel", ["Fork_ArmDowel_" + s for s in S4]); new("Alt_QD_Plate", ix["Alt_QD_Plate"][0], "Alt_QD_Spring", "part", "steel", ["Alt_QD_Spring_1", "Alt_QD_Spring_2"])
new("Tube_QD_Shell", ix["Tube_QD_Shell"][0], "Tube_QD_Shim", "part", "steel", ["Tube_QD_Shim_1", "Tube_QD_Shim_2"])
wr("BOM_revN.csv", R, nl, enc); print("BOM", len(R) - 1, "change g", round(sum(float(r[7] or 0) for r in R[1:]) - g0, 1))
# ---- mass budget: totals of the model per group
R, nl, enc = rd("Mass_Budget_revN.csv"); OLD = json.load(open(sys.argv[2])); d = {}
for n, v in F.items():
    if n in OLD or not n.startswith("Pier_Block"):
        k = ("telescope" if v[1] in ("Alt_Encoder_T", "Tube_Wiring", "Trunnions") or n.startswith(("Tube_", "Cbl_Tube_Trunk", "Cbl_Mirror", "Cbl_Fan")) else "az", v[1]); d[k] = d.get(k, 0) + v[0] - (OLD.get(n) or [0])[0]
t = {"telescope": 0, "az": 0}
for k, v in d.items(): t[k[0]] += v
for r in R:
    x = d.get((r[0], r[1])) if r[1] != "TOTAL" else t.get(r[0])
    if x: r[3] = "%.3f" % (float(r[3]) + x); r[4] = "%.3f" % (float(r[4]) + x); print(r) if abs(x) > 4e-4 else 0
    if r[0] == "headline": r[3] = "%.3f" % (float(r[3]) + sum(t.values())); print(r)
wr("Mass_Budget_revN.csv", R, nl, enc)
# ---- screws
P8, P4, B10 = "ISO 4762 - M2.5 x 8 - A2-70", "ISO 4762 - M2.5 x 4 - A2-70", "ISO 7380-1 - M2.5 x 10 - A2-70"
f = "Fasteners_revN.csv"; L = open(O + f, encoding="utf-8-sig", newline="").read(); nl = "\r\n" if "\r\n" in L else "\n"; L = [l for l in L.split(nl) if not l.startswith('"4-40 UNC')]
def ins(row):
    i = next((k for k, l in enumerate(L) if k and l and l > row), len(L)); L.insert(i, row)
ins('"%s","socket head cap screw",4,"Fork_ArmPlug_Shell, Fork_ArmPlug_Shim","Fork_Arm","tapped blind",3.05,2.05,2.4,5.6,"",0.4,"Scr_ArmPlug_L1 ... Scr_ArmPlug_R2","round 23: ESTIMATE, confirm; thread lock"' % P8)
ins('"%s","socket head cap screw",4,"Fork_ArmSocket_Shell","Fork_ArmFloat_Plate","tapped through",3.05,2.05,1.2,2.8,"",0.3,"Scr_ArmSocket_L1 ... Scr_ArmSocket_R2","round 23: ESTIMATE, confirm; thread lock, only 3 mm of thread in the floating plate"' % P4)
ins('"%s","button head screw",4,"Fork_ArmFloat_Bush","Fork_CrossBeam","tapped blind",2.6,2.05,3.7,6.3,"",0.4,"Scr_ArmFloat_L1 ... Scr_ArmFloat_R2","round 23: ESTIMATE, confirm; thread lock; clamps the stepped bush, the plate under its rim stays loose"' % B10)
open(O + f, "w", encoding="utf-8", newline="").write(nl.join(L))
f = "Fasteners_totals_revN.csv"; R, nl, enc = rd(f); T = {r[0]: int(r[1]) for r in R[1:]}; n0 = sum(T.values()); T.pop("4-40 UNC x 3/8 in - stainless")
for k in (P8, P4, B10): T[k] = T.get(k, 0) + 4
wr(f, [R[0]] + [[k, v] for k, v in sorted(T.items())], nl, enc); print("fasteners", n0, "->", sum(T.values()))
# ---- joints and gaps
J, nl, enc = rd("Joints_revN.csv"); n0 = len(J); old = lambda r: len(r) > 2 and (r[1].startswith(("Scr_ArmPlug_", "Scr_ArmSocket_")) or "4-40" in r[3]); at = next(i for i, r in enumerate(J) if old(r)); J = [r for r in J if not old(r)]; N = []
for s in "LR":
    a, b, pl = "Fork_Arm_" + s, "Fork_CrossBeam", "Fork_ArmFloat_Plate_" + s
    N += [["screwed", "Fork_ArmPlug_Shell_" + s, a, P8], ["screwed", "Fork_ArmSocket_Shell_" + s, pl, P4], ["slide", pl, b, "1.3 mm of travel each way under two stepped bushes"]]
    for k in "12":
        q = s + k; N += [["clamped", "Fork_ArmPlug_Shim_" + q, "Fork_ArmPlug_Shell_" + s, "between the connector and the foot"], ["screwed", "Scr_ArmPlug_" + q, "Fork_ArmPlug_Shell_" + s, "head seat"], ["thread", "Scr_ArmPlug_" + q, a, P8],
            ["screwed", "Scr_ArmSocket_" + q, "Fork_ArmSocket_Shell_" + s, "head seat"], ["thread", "Scr_ArmSocket_" + q, pl, P4], ["screwed", "Fork_ArmFloat_Bush_" + q, b, B10], ["screwed", "Scr_ArmFloat_" + q, "Fork_ArmFloat_Bush_" + q, "head seat"], ["thread", "Scr_ArmFloat_" + q, b, B10],
            ["pressed", "Fork_ArmFloat_Pin_" + q, pl, "4 mm pin"], ["fitted", "Fork_ArmFloat_Pin_" + q, a, "finds its hole in the foot up to 3.3 mm off centre"], ["pressed", "Fork_ArmDowel_" + q, b, "8 mm, 15 deep, with retaining compound"], ["fitted", "Fork_ArmDowel_" + q, a, "leads the arm, 0.5 mm of play each way"]]
for k in "12": N += [["fitted", "Alt_QD_Spring_" + k, "Alt_Receiver_L", "in a notch of the slot, held by the cover"], ["clamped", "Tube_QD_Shim_" + k, "Tube_QD_Shell", "between the connector and the lug"]]
J[at:at] = N; wr("Joints_revN.csv", J, nl, enc, (1, 2, 3)); print("joints", n0 - 1, "->", len(J) - 1)
G, nl, enc = rd("Joints_gaps_revN.csv"); names = {(r[1], r[2]) for r in J if len(r) > 2}; drop = lambda r: r[0].startswith(("Scr_ArmPlug_", "Scr_ArmSocket_")) or (r[0].startswith(("Fork_ArmPlug_Shell", "Fork_ArmSocket_Shell")) and r[1].startswith(("Fork_Arm_", "Fork_CrossBeam"))); G = [r for r in G if not drop(r)]
gap = {"screwed": "0.0", "thread": "0.0", "pressed": "0.0", "slide": "0.06", "clamped": "0.01", "fitted": "0.12"}
G += [[r[1], r[2], "0.5" if "Dowel" in r[1] and r[0] == "fitted" else "0.02" if "Shim" in r[1] and "Shell" in r[1] else gap[r[0]], "exact", r[0]] for r in N]; wr("Joints_gaps_revN.csv", G, nl, enc)
