"""Parts, joint and mass lists for round 21 (clip in the left spindle, lead, clutch shim note). usage: lists.py <meta.json>   Cart and frame are not in the lists."""
import csv, json, os, sys
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "cad", "out") + "/"; P = json.load(open(sys.argv[1]))["parts"]; C = "Alt_TwistClip_Inner"
def rd(f): raw = open(O + f, "rb").read(); return list(csv.reader(open(O + f, encoding="utf-8-sig", newline=""))), "\r\n" if b"\r\n" in raw else "\n", "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
def wr(f, rows, nl, enc, quote=()):
    with open(O + f, "w", encoding=enc, newline="") as h:
        if not quote: csv.writer(h, lineterminator=nl).writerows(rows)
        else: h.writelines(",".join(v if i == 0 or k not in quote else '"%s"' % v for k, v in enumerate(r)) + nl for i, r in enumerate(rows))
R, nl, enc = rd("BOM_revN.csv"); assert not any(r[1] == C for r in R); i = next(k for k, r in enumerate(R) if r[1] == "Alt_TwistClip"); old = {r[1]: float(r[7]) for r in R[1:] if r[1] in P}
R.insert(i + 1, ["Alt_Encoder", C, "1", "part", "delrin", P[C]["props"]["StandardPart"], "", "", ""]); d = {}
for r in R:
    if r[1] in P:
        q = P[r[1]]["props"]; g = round(q["Mass_kg"] * 1000, 1); d[r[1]] = g - old.get(r[1], 0); r[6] = r[7] = str(g); r[8] = q["Note"]
        if r[1] == "Cbl_Tube_Twist": r[5] = "Lead of the tube where it crosses the altitude axis: 26 single 24 AWG wires with ETFE insulation, one per contact of the tube connector, no shared returns; laid loose in a 7 mm braided plastic sleeve (bundle 5.7 mm), held by the clip Alt_TwistClip_Inner in the spindle and by the clip Alt_TwistClip in the encoder cup, 84 mm apart"
wr("BOM_revN.csv", R, nl, enc); print("BOM", len(R) - 1, d)
R, nl, enc = rd("Mass_Budget_revN.csv"); dA = d[C] / 1000; dW = d["Cbl_Tube_Twist"] / 1000
for r in R:
    x = {"Alt_Encoder": dA, "Tube_Wiring": dW, "TOTAL": dA + dW}.get(r[1], 0) if r[0] == "telescope" else dA + dW if r[0] == "headline" else 0
    if x: r[3] = "%.3f" % (float(r[3]) + x); print(r)
    if x and r[4]: r[4] = "%.3f" % (float(r[4]) + x)
wr("Mass_Budget_revN.csv", R, nl, enc)
R, nl, enc = rd("Joints_revN.csv"); i = next(k for k, r in enumerate(R) if r[1:3] == ["Alt_TwistClip", "Cbl_Tube_Twist"]); R[i][3] = "holds the sleeve; the wires twist between here and the clip in the spindle"
R[i + 1:i + 1] = [["fitted", C, "Trunnion_Shaft_L", "pressed into the 38 mm bore of the spindle"], ["clamped", C, "Cbl_Tube_Twist", "holds the wires at the cradle end; the slot closes when it is pressed in"]]; wr("Joints_revN.csv", R, nl, enc, (1, 2, 3)); print("joints", len(R) - 1)
R, nl, enc = rd("Joints_gaps_revN.csv"); i = next(k for k, r in enumerate(R) if r[:2] == ["Alt_TwistClip", "Cbl_Tube_Twist"]); R[i + 1:i + 1] = [[C, "Trunnion_Shaft_L", "0.0", "exact", "fitted"], [C, "Cbl_Tube_Twist", "0.0", "exact", "clamped"]]; wr("Joints_gaps_revN.csv", R, nl, enc)
