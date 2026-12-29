"""Parts lists for round 19 (Glenair connectors with a floating plate, lifting lugs, stronger altitude worm wheel): only the changed and new rows are written.
usage: lists.py <folder with a/ and b/ made by round6 bom.py from the model before and after>      OLD_LISTS=<folder with the lists before>"""
import csv, os, sys
W = sys.argv[1]; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "cad", "out") + "/"; OLD = os.environ.get("OLD_LISTS", O).rstrip("/") + "/"
rd = lambda p: list(csv.reader(open(p, encoding="utf-8-sig", newline="")))
def wr(f, rows, quote=None):
    raw = open(OLD + f, "rb").read(); nl = "\r\n" if b"\r\n" in raw else "\n"
    with open(O + f, "w", encoding="utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8", newline="") as fh:
        if quote is None: csv.writer(fh, lineterminator=nl).writerows(rows)
        else:
            for i, r in enumerate(rows): fh.write(",".join(v if i == 0 or k not in quote else '"%s"' % v for k, v in enumerate(map(str, r))) + nl)
# ---- parts. A row is known by assembly, name and standard; if only the standard changed (NorComp to Glenair, CuSn12 to CuSn12Ni2) it is found by assembly and name
a, b, o = (rd(p) for p in (W + "/a/BOM_revN.csv", W + "/b/BOM_revN.csv", OLD + "BOM_revN.csv")); key = lambda r: (r[0], r[1], r[5]); kk = lambda r: (r[0], r[1])
A, B = {key(r): r for r in a}, {key(r): r for r in b}; A2, B2 = {}, {}
for r in a: A2.setdefault(kk(r), []).append(r)
for r in b: B2.setdefault(kk(r), []).append(r)
out, used = [], set()
for r in o:
    n = B.get(key(r))
    if n is None and len(A2.get(kk(r), [])) == 1 == len(B2.get(kk(r), [])) and A2[kk(r)][0] != B2[kk(r)][0]: n = B2[kk(r)][0]
    elif n is not None and A.get(key(r)) == n: n = None
    if n is None and key(r) in A and key(r) not in B: print("gone", r[1]); continue
    if n is not None: used.add(key(n)); print("changed", r[1], r[7], "->", n[7]); out.append(n)
    else: out.append(r)
H = {key(r) for r in o}
for r in b:
    if key(r) in A or key(r) in H or key(r) in used: continue
    i = max((j for j, q in enumerate(out) if q[0] == r[0] and (q[3], q[1]) < (r[3], r[1])), default=len(out) - 1); out.insert(i + 1, r); print("new", r[:4], r[7])
sub = {"Dew covers for the open connectors, 26-way": "Glenair 289-003 or 289-019 dust cover, 26-way HiPer-D [to be confirmed by the maker]", "Dew covers for the open connectors, 44-way": "Glenair 289-003 or 289-019 dust cover, 44-way HiPer-D [to be confirmed by the maker: must fit over the guide hardware]"}
fin = []
for r in out:
    if r[1] in sub: r = r[:5] + [sub[r[1]]] + r[6:]
    if r[1].startswith("Float mounting for the self-mating"): continue            # drawn now: the maker's float bushings at the arms, our own plate at the tube
    if r[1] == "Alt_ClutchStopShim": r = r[:5] + ["Shim disc 27 mm, stainless, from a set 0.05-0.65 mm in 0.025 mm steps, selected at EOL-06 for 37.0 to 38.4 N.m (drawn 0.40 mm, nominal)"] + r[6:]
    if r[1] in ("Cbl_Tube_Trunk", "Cbl_Tube_Twist"): r = [v.replace("24 single ETFE wires 0.25 mm2", "26 single 24 AWG ETFE wires").replace("24 single wires 0.25 mm2 with ETFE insulation", "26 single 24 AWG wires with ETFE insulation (round 19: two more for the camera's 24 V)") for v in r]
    fin.append(r)
fin.append(["Tube_Wiring", "Inline fuse 2 A for the camera's 24 V", 1, "bought", "-", "Sealed inline fuse holder with a 2 A slow blade or 5 x 20 mm fuse, at the controller end (J1) of the two new wires of the tube lead [HUMAN part choice]", 0, 0.0, "not drawn; protects the 24 AWG pair to the camera computer"])
wr("BOM_revN.csv", fin); wr("Mass_Budget_revN.csv", rd(W + "/b/Mass_Budget_revN.csv")); print("BOM", len(o) - 1, "->", len(fin) - 1, "kg", round(sum(float(r[7] or 0) for r in fin[1:]) / 1000, 3))
# ---- fasteners
F = rd(OLD + "Fasteners_revN.csv"); h, F = F[0], F[1:]; R = "round 19: "; A25, A254, C25, U4, M5 = "ISO 4762 - M2.5 x 6 - A2-70", "ISO 4762 - M2.5 x 4 - A2-70", "ISO 10642 - M2.5 x 8 - A2-70", "4-40 UNC x 3/8 in - stainless", "ISO 7380-1 - M5 x 25 - A4-80"
for r in F:
    if r[12].startswith("Scr_Spindle_1"): r[2] = 11; r[13] += "; round 19: Scr_Spindle_4_L left out, the tube lead passes there"
F += [[A25, "socket head cap screw", 2, "Tube_QD_Shell", "Tube_Lug_L", "tapped blind", 3.05, 2.05, 1.2, 4.8, "", 0.4, "Scr_TubeQD_1 ... Scr_TubeQD_2", R + "ESTIMATE, confirm; thread lock"],
      [A254, "socket head cap screw", 2, "Alt_QD_Receptacle", "Alt_QD_Plate", "tapped through", 3.05, 2.05, 1.2, 2.8, "", 0.3, "Scr_AltQD_1 ... Scr_AltQD_2", R + "ESTIMATE, confirm; thread lock, only 3 mm of thread in the floating plate"],
      [C25, "countersunk screw", 2, "Alt_QD_Keeper", "Alt_Receiver_L", "tapped blind", 2.8, 2.05, 1.5, 6.5, "", 0.4, "Scr_QDKeeper_1 ... Scr_QDKeeper_2", R + "ESTIMATE, confirm"],
      [U4, "pan head screw with float bushing", 4, "Fork_ArmPlug_Shell", "Fork_Arm", "tapped blind", 3.05, 2.26, 2.4, 6.0, "", 0.5, "Scr_ArmPlug_L1 ... Scr_ArmPlug_R2", R + "ESTIMATE, confirm with the maker; the bushing stands on the metal, so the connector stays loose by about 0.5 mm each way"],
      [U4, "pan head screw with float bushing", 4, "Fork_ArmSocket_Shell", "Fork_CrossBeam", "tapped blind", 3.05, 2.26, 2.4, 6.0, "", 0.5, "Scr_ArmSocket_L1 ... Scr_ArmSocket_R2", R + "ESTIMATE, confirm with the maker; the bushing stands on the metal, so the connector stays loose by about 0.5 mm each way"],
      [M5, "button head screw", 4, "Lift_Lug_Rear", "Housing_Bulkhead", "tapped blind", 5.5, 4.2, "", "", "", 6.0, "Scr_LiftLug_Rear_1 ... Scr_LiftLug_Rear_2", R + "into the edge of the bulkhead, through the shell; thread lock"],
      [M5, "button head screw", 4, "Lift_Lug_Front", "Housing_FrontPlate", "tapped blind", 5.5, 4.2, "", "", "", 6.0, "Scr_LiftLug_Front_1 ... Scr_LiftLug_Front_2", R + "into the edge of the front plate, through the shell; thread lock"]]
F.sort(key=lambda r: r[0]); wr("Fasteners_revN.csv", [h] + F, quote=(0, 1, 3, 4, 5, 10, 12, 13))
T = {r[0]: int(r[1]) for r in rd(OLD + "Fasteners_totals_revN.csv")[1:]}; t0 = sum(T.values())
for k, n in ((A25, 2), (A254, 2), (C25, 2), (U4, 8), (M5, 8), ("ISO 10642 - M6 x 12 - 10.9", -1)): T[k] = T.get(k, 0) + n
wr("Fasteners_totals_revN.csv", [["designation", "quantity for one instrument"]] + [[k, v] for k, v in sorted(T.items())]); print("fasteners", t0, "->", sum(T.values()), len(T))
# ---- joints
J = rd(OLD + "Joints_revN.csv"); n0 = len(J); ad = lambda *v: J.append(list(v)); drop = {("Fork_ArmPlug_Shell_" + s, "Fork_Arm_" + s) for s in "LR"} | {("Fork_ArmSocket_Shell_" + s, "Fork_CrossBeam") for s in "LR"} | {("Alt_QD_Receptacle", x) for x in ("Alt_Receiver_L", "Alt_Receiver")}
new = []
for r in J:
    if (r[1], r[2]) in drop or len(r) > 2 and r[1] == "Tube_QD_Shell" and r[2].startswith("Tube_Lug"): continue
    if r[1] == "Scr_Spindle_4": new += [[r[0], "Scr_Spindle_4_R", r[2] + "_R", r[3]]]; continue
    new.append([v.replace("wires in the solder cups", "wires in the crimp contacts").replace("wires soldered", "wires crimped") for v in r])
J = new
ad("screwed", "Tube_QD_Shell", "Tube_Lug_L", A25); ad("screwed", "Alt_QD_Receptacle", "Alt_QD_Plate", A254); ad("slide", "Alt_QD_Plate", "Alt_Receiver_L", "stepped ends in a slot of the cradle, 1.2 mm of travel each way"); ad("fitted", "Alt_QD_Keeper", "Alt_Receiver_L", "closes the slot"); ad("screwed", "Alt_QD_Keeper", "Alt_Receiver_L", C25)
for i in "12":
    ad("screwed", "Scr_TubeQD_" + i, "Tube_QD_Shell", "head seat"); ad("thread", "Scr_TubeQD_" + i, "Tube_Lug_L", A25); ad("screwed", "Scr_AltQD_" + i, "Alt_QD_Receptacle", "head seat"); ad("thread", "Scr_AltQD_" + i, "Alt_QD_Plate", A254); ad("screwed", "Scr_QDKeeper_" + i, "Alt_QD_Keeper", "head seat"); ad("thread", "Scr_QDKeeper_" + i, "Alt_Receiver_L", C25)
    ad("pressed", "Alt_QD_GuidePin_" + i, "Alt_QD_Plate", "4 mm pin"); ad("fitted", "Alt_QD_GuidePin_" + i, "Tube_Lug_L", "finds its hole in the lug 1.2 mm off centre")
    for s in "LR": ad("bonded", "Alt_ReceiverPad_%s_%s" % (i, s), "Alt_Receiver_" + s, "acetal pad, 1.5 mm")
for s in "LR":
    ad("screwed", "Fork_ArmPlug_Shell_" + s, "Fork_Arm_" + s, U4 + ", floating"); ad("screwed", "Fork_ArmSocket_Shell_" + s, "Fork_CrossBeam", U4 + ", floating")
    for i in "12": ad("screwed", "Scr_ArmPlug_" + s + i, "Fork_ArmPlug_Shell_" + s, "float bushing"); ad("thread", "Scr_ArmPlug_" + s + i, "Fork_Arm_" + s, U4); ad("screwed", "Scr_ArmSocket_" + s + i, "Fork_ArmSocket_Shell_" + s, "float bushing"); ad("thread", "Scr_ArmSocket_" + s + i, "Fork_CrossBeam", U4)
for e, q in (("Rear", "Housing_Bulkhead"), ("Front", "Housing_FrontPlate")):
    ad("seated", "Lift_Lug_" + e, "Housing_Shell", "on the top of the shell"); ad("screwed", "Lift_Lug_" + e, q, M5)
    for i in "12": ad("screwed", "Scr_LiftLug_%s_%s" % (e, i), "Lift_Lug_" + e, "head seat"); ad("thread", "Scr_LiftLug_%s_%s" % (e, i), q, M5)
wr("Joints_revN.csv", J, quote=(1, 2, 3)); print("joints", n0 - 1, "->", len(J) - 1)
