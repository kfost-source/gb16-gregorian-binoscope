"""Parts lists for the quick-release design (round 17): BOM, fasteners, totals, joints and mass budget of rev N.
Rows of parts that did not change are kept exactly as they were; only the difference between the model before and after is written.
usage: lists.py <folder with a/ and b/ made by round6 bom.py from the model before and after> <new.json, round6 dump of the new model>"""
import csv, json, os, re, sys, collections
W, C = sys.argv[1], json.load(open(sys.argv[2])); R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."); O = os.path.join(R, "cad", "out") + "/"
OLD = os.environ.get("OLD_LISTS", O)
rd = lambda p: list(csv.reader(open(p, encoding="utf-8-sig", newline="")))
def fmt(p):
    raw = open(p, "rb").read(); return ("\r\n" if b"\r\n" in raw else "\n"), raw.startswith(b"\xef\xbb\xbf")
def wr(f, rows, quote=None):
    nl, bom = fmt(OLD + f)
    with open(O + f, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as fh:
        if quote is None: csv.writer(fh, lineterminator=nl).writerows(rows)
        else:
            for i, r in enumerate(rows): fh.write(",".join(v if i == 0 or k not in quote else '"%s"' % v for k, v in enumerate(map(str, r))) + nl)
# ------------------------------------------------------------------ BOM
a, b, o = rd(W + "/a/BOM_revN.csv"), rd(W + "/b/BOM_revN.csv"), rd(OLD + "BOM_revN.csv")
GRP = lambda r: re.sub(r"_\d$", "", r[1]) if re.match(r"Scr_(Spindle|TubeLug)_\d$", r[1]) else "Scr_TrunnionStopDog" if r[1] == "Scr_TrunnionStopDog_3" else r[1]
def merge(rows):                                   # screws of one kind on one line, as in the older lists
    out, at = [], {}
    for r in rows:
        r = list(r); r[1] = GRP(r); k = (r[0], r[1], r[5]) if r[3] == "fastener" else None
        if k and k in at:
            q = at[k]; q[2] = str(int(q[2]) + int(r[2])); q[7] = str(round(float(q[7]) + float(r[7]), 1)); q[6] = str(round(float(q[7]) / int(q[2]), 1)); continue
        if k: at[k] = r
        out.append(r)
    return out
b = merge(b); k3 = lambda r: (r[0], r[1], r[5]); A = {k3(r): r for r in a}; B = {k3(r): r for r in b}
DROP = {("Fork", "Fork_BearingCap_R")}; KIND = re.compile(r"_(Insert|Pins|Contacts|Grip)(_|$)"); out = [o[0]]; log = []
sig = lambda r: (r[2], r[3], r[4], r[6], r[7], r[8])
NOTE = {"Fork_ArmLatch_Ledge": "two per arm: one under each cam", "Alt_Bearing2": "with the bearings already listed there are two per arm; outer rings of the right arm float"}
for r in o[1:]:
    k = k3(r); hit = next((x for x in A if x[:2] == k[:2] and (x == k or sum(y[:2] == k[:2] for y in A) == 1)), None)
    if (r[0], r[1]) in DROP: log.append(("del", r[:3])); continue
    if hit and hit not in B and not any(y[:2] == hit[:2] for y in B): log.append(("del", r[:3])); continue
    if r[1] == "Scr_Trunnion" or r[1].startswith("Retaining ring DIN 6799 for the captive bearing-cap"): log.append(("del", r[:3], r[5])); continue
    if r[1] == "Tool roll": r = list(r); r[5] = "Tool roll with ball-end hex keys 5, 4 and 1.5 mm, for service only (encoder cover M5, stop guards M4, set screws); setting up and taking apart needs no tool [HUMAN part]"
    if hit:
        n = B.get(hit) or next(y for x, y in B.items() if x[:2] == hit[:2])
        if sig(A[hit]) != sig(n) or hit not in B: log.append(("chg", r[1], r[2], r[6], "->", n[2], n[6])); out.append(n); continue
    out.append(r)
hv = {(r[0], r[1]) for r in out}
for r in b[1:]:
    if (r[0], r[1]) in hv : continue
    if k3(r) in A: continue
    r = list(r)
    if KIND.search(r[1]) and r[3] == "part": r[3] = "bought"
    r[8] = NOTE.get(r[1], r[8]); i = max((j for j, q in enumerate(out) if q[0] == r[0] and (q[3], q[1]) < (r[3], r[1])), default=len(out) - 1); out.insert(i + 1, r); log.append(("NEW", r[:4]))
X = lambda *v: out.append([str(q) for q in v])     # bought items without a solid in the model
X("Fork", "Dew covers for the open connectors, 26-way", 2, "bought", "-", "NorComp 967-015-CAP, IP67 sealing cap with lanyard, shell size of the 26-way connector (DA)", 0, 0.0, "not drawn; one for each half, fitted when the tube is off; fit on both genders to be confirmed with the maker")
X("Fork", "Dew covers for the open connectors, 44-way", 4, "bought", "-", "NorComp 967-025-CAP, IP67 sealing cap with lanyard, shell size of the 44-way connector (DB)", 0, 0.0, "not drawn; one for each half, fitted when an arm is off; fit on both genders to be confirmed with the maker")
X("Fork", "Float mounting for the self-mating connectors", 3, "bought", "-", "one floating half per pair, about 1 mm each way, with its own guide or the taper of the joint [OPEN: no float hardware found for the chosen IP67 series; ask NorComp, or change to a float-mount series]", 0, 0.0, "not drawn as separate parts")
X("Az_Axis", "Sealing cover of the mains inlet", 1, "bought", "-", "Neutrik SCNAC-MPX, for NAC3MPX-TOP; the inlet is IP65 only with it", 0, 0.0, "not drawn")
wr("BOM_revN.csv", out); print(*log, sep="\n"); print("BOM", len(o) - 1, "->", len(out) - 1, "lines; kg", round(sum(float(r[7] or 0) for r in out[1:]) / 1000, 3), "regenerated", round(sum(float(r[7] or 0) for r in b[1:]) / 1000, 3))
left = {(r[0], r[1]) for r in b[1:]} - {(r[0], r[1]) for r in out[1:]}; print("in the model but not in the list:", left)
# ------------------------------------------------------------------ fasteners
F = rd(OLD + "Fasteners_revN.csv"); h, F = F[0], F[1:]; I = {n: i for i, n in enumerate(("des", "what", "q", "thr", "into", "kind", "clr", "drill", "grip", "eng", "wash", "tq", "names", "note"))}
gone = re.compile(r"Scr_(TrunnionShaft|BearingCap|ArmToBeam|Leg_\d_)|Dowel_ArmToBeam"); F = [r for r in F if not gone.match(r[I["names"]])]
R17 = "round 17: "
for r in F:
    n = r[I["names"]]
    if n.startswith("Scr_Trunnion_"):
        r[0] = r[0].replace("ISO 4762", "ISO 10642"); r[1] = "countersunk screw"; r[10] = ""; r[13] = R17 + "countersunk, head flush with the flange, so that the lug face is flat; no washer"
    if n.startswith("Scr_TrunnionStopDog"): r[2] = "5"; r[4] = "Alt_Receiver"; r[12] = "Scr_TrunnionStopDog_1 ... Scr_TrunnionStopDog_3"; r[13] = R17 + "two on the right dog, three on the left, which also takes the red lock"
    if n.startswith("Scr_AltDrivePlate_3"): r[2] = "5"; r[12] = "Scr_AltDrivePlate_1 ... Scr_AltDrivePlate_5"; r[13] = R17 + "the plate is a full ring again; the bearing head is one casting"
    if "Scr_AltCover_L1" in n: r[4] = "Fork_Arm_L"
    if n.startswith("Scr_CageSwitch"): r[2] = "8"; r[3] = "Sw_CageClamp_2 ... Sw_CageClamp_3"; r[4] = "Cage_Lug_Top, Cage_Lug_Bottom"; r[12] = "Scr_CageSwitch_2 ... Scr_CageSwitch_3"
    if n.startswith("Scr_DockAnvil"): r[13] = R17 + "stays fitted for good: the stop dog no longer leaves the fork"
N = lambda *v: F.append([str(x) for x in v]); EST = R17 + "ESTIMATE, confirm: "
N("ISO 4762 - M8 x 25 - 12.9", "socket head cap screw", 8, "Tube_Lug", "Trunnion_Flange", "tapped through", 8.6, 6.8, "10.2", "13.0", "", 15.0, "Scr_TubeLug_1 ... Scr_TubeLug_4", EST + "shortened to 23 mm; class 12.9 for shear when a tube drops; thread locker; wire thread inserts advised in the aluminium flange (not drawn)")
N("ISO 10642 - M6 x 12 - 10.9", "countersunk screw", 12, "Trunnion_Shaft", "Alt_Receiver", "tapped through", 6.6, 5.0, "3.0", "9.7", "", 6.0, "Scr_Spindle_1 ... Scr_Spindle_6", EST + "spindle flange to cradle, thread locker")
N("ISO 10642 - M4 x 10 - A2-70", "countersunk screw", 10, "Fork_ArmLinkPlate", "Fork_Arm", "tapped blind", 4.2, 3.3, "2.0", "7.4", "", 1.9, "Scr_ArmLatchPlate_L1 ... Scr_ArmLatchPlate_R5", R17 + "cover of the latch link")
F.sort(key=lambda r: r[0]); wr("Fasteners_revN.csv", [h] + F, quote=(0, 1, 3, 4, 5, 10, 12, 13)); print("fastener rows", len(F), "pieces", sum(int(r[2]) for r in F))
T = {r[0]: int(r[1]) for r in rd(OLD + "Fasteners_totals_revN.csv")[1:]}; T0 = dict(T)
def add(k, n): T[k] = T.get(k, 0) + n; assert T[k] >= 0, k
for L, n in ((30, 4), (35, 8), (40, 4)): add("ISO 4762 - M8 x %d - A2-70" % L, -n); add("ISO 10642 - M8 x %d - A2-70" % L, n)
for k, n in {"ISO 7092 - 8 - A2": -16, "ISO 4762 - M8 x 25 - 8.8": -24, "ISO 7089 - 8 - 200 HV": -24, "ISO 4762 - M10 x 80 - 8.8": -12, "ISO 7089 - 10 - 200 HV": -12, "ISO 4762 - M10 x 60 - 8.8": -4, "ISO 8734 - 10 x 40 - A - C1": -4, "ISO 4027 - M6 x 12 - A2-70": -6,
             "ISO 1207 - M2 x 8 - A2-70": -4, "ISO 4762 - M4 x 25 - 12.9": 1, "ISO 4762 - M5 x 16 - A2-70": 2, "ISO 4762 - M8 x 25 - 12.9": 8, "ISO 10642 - M6 x 12 - 10.9": 12, "ISO 10642 - M4 x 10 - A2-70": 10}.items(): add(k, n)
T = {k: v for k, v in T.items() if v}; wr("Fasteners_totals_revN.csv", [["designation", "quantity for one instrument"]] + [[k, v] for k, v in sorted(T.items())])
s = collections.Counter()
for r in F: s[r[0]] += int(r[2])
print("totals", sum(T0.values()), len(T0), "->", sum(T.values()), len(T), "; schedule differs:", {k: (s[k], T.get(k)) for k in s if s[k] != T.get(k)})
# ------------------------------------------------------------------ mass budget
M0, M1 = rd(W + "/a/Mass_Budget_revN.csv"), rd(W + "/b/Mass_Budget_revN.csv"); wr("Mass_Budget_revN.csv", M1); wr("BOM_Accessories_revN.csv", rd(W + "/b/BOM_Accessories_revN.csv"))
# ------------------------------------------------------------------ joints
J = rd(OLD + "Joints_revN.csv"); jh, J = J[0], J[1:]; P = set(C); inst = lambda n: [n] if n in P else [n + x for x in ("_L", "_R") if n + x in P]
LOST = {("Trunnion_Shaft", "Trunnion_Flange"), ("Trunnion_StopDog", "Trunnion_Flange"), ("Cbl_Tube_Twist", "Trunnion_Flange_L"), ("Cbl_Tube_Trunk", "Cbl_Tube_Twist"), ("Alt_Bearing_L", "Fork_Arm_L"), ("Cbl_AltEncoder", "Ctl_CableClamp"), ("Cbl_Tube_Fork", "Ctl_CableClamp"), ("Cbl_AltMotor", "Ctl_CableClamp"),
        ("Alt_QD_Receptacle", "Alt_BearingCover_L"), ("Alt_QD_Insert", "Alt_QD_Receptacle"), ("Alt_QD_Contacts", "Alt_QD_Insert"), ("Cbl_Tube_Twist", "Alt_QD_Contacts"), ("Cbl_Mains", "Pwr_Supply"), ("Rear_Cover", "Rear_Cover_Post_1"), ("Alt_Seal_L", "Fork_Arm_L"), ("Alt_Seal_R", "Fork_Arm_R"), ("Cage_Pad_1", "Cage_Lug")}
seen0 = {tuple(r) for r in J}; K = []; nd = 0
for r in J:
    k, x, y, how = r
    if not inst(x) or not inst(y):
        if x == "Alt_BearingCover_L" and y == "Fork_BearingCap_L" or x.startswith("Scr_AltCover_L") and y == "Fork_BearingCap_L": K.append([k, x, "Fork_Arm_L", how]); continue
        nd += 1; continue
    if (x, y) in LOST or x.startswith("Scr_TrunnionStopDog") and y == "Trunnion_Flange": nd += 1; continue
    if "Scr_Trunnion_" in x or x == "Trunnion_Flange" and "M8" in how: how = how.replace("ISO 4762", "ISO 10642")
    K.append([k, x, y, how])
def add(k, x, y, how=""):
    for n in (x, y): assert inst(n), n
    K.append([k, x, y, how])
def scr(s, head, into, spec): add("screwed", head, into, spec); add("screwed", s, head, "head seat"); add("thread", s, into, spec)
# tube to arms
add("pressed", "Tube_Lug", "Trunnion_Flange", "60 mm spigot"); 
for i in "1234": scr("Scr_TubeLug_" + i, "Tube_Lug", "Trunnion_Flange", "ISO 4762 - M8 x 25 - 12.9, shortened to 23 mm")
add("seated", "Tube_Lug", "Alt_Receiver", "tapered dovetail, 8.2 degrees a side, 15 degrees undercut: drops in from above and centres itself"); add("clamped", "Alt_TubeLatch_Shaft", "Tube_Lug", "hardened lobe in the notch of the lug, pulls it down with about 2.5 kN [design value]")
add("bearing", "Alt_TubeLatch_Shaft", "Alt_Receiver", "11 mm shaft in its bore")
for x, y, h in (("Lever", "Shaft", "keyed on the shaft end"), ("Grip", "Lever", "moulded on"), ("Catch", "Lever", "sprung catch, keeps the lever shut")): add("fitted" if x != "Catch" else "slide", "Alt_TubeLatch_" + x, "Alt_TubeLatch_" + y, h)
add("fitted", "Trunnion_Shaft", "Alt_Receiver", "flange of the spindle let into the cradle")
for i in "123456": scr("Scr_Spindle_" + i, "Trunnion_Shaft", "Alt_Receiver", "ISO 10642 - M6 x 12 - 10.9")
add("pressed", "Trunnion_StopDog", "Alt_Receiver", "keyed 3 mm")
for i in "12": scr("Scr_TrunnionStopDog_" + i, "Trunnion_StopDog", "Alt_Receiver", "ISO 4762 - M4 x 25 - 12.9")
scr("Scr_TrunnionStopDog_3_L", "Trunnion_StopDog_L", "Alt_Receiver_L", "ISO 4762 - M4 x 25 - 12.9")
# bearings
for q in "LR":
    how = "95 mm seat: the located pair" if q == "L" else "95 mm H7 seat, sliding fit: the floating pair"
    for n in ("Alt_Bearing_", "Alt_Bearing2_") if q == "L" else ("Alt_Bearing2_",): add("pressed" if q == "L" else "fitted", n + q, "Fork_Arm_" + q, how)
    add("bearing", "Trunnion_Shaft_" + q, "Alt_Bearing2_" + q, "60 mm journal"); add("seated", "Alt_BearingSpacer_" + q, "Alt_Bearing_" + q, "between the inner rings"); add("seated", "Alt_BearingSpacer_" + q, "Alt_Bearing2_" + q, "between the inner rings"); add("fitted", "Alt_BearingSpacer_" + q, "Trunnion_Shaft_" + q, "on the 60 mm journal")
    add("fitted", "Alt_Seal_" + q, "Alt_Receiver_" + q, "stretched on the 68 mm hub"); add("seated", "Alt_Seal_" + q, "Fork_Arm_" + q, "lip on the inner shoulder of the bearing head")
add("seated", "Alt_BearingRing_L", "Alt_Bearing_L", "between the outer rings"); add("seated", "Alt_BearingRing_L", "Alt_Bearing2_L", "between the outer rings")
for i in "12": scr("Scr_AltDrivePlate_" + i, "Alt_DrivePlate", "Fork_Arm_R", "ISO 4762 - M5 x 16 - A2-70")
# arms to cross-beam
for q in "LR":
    A_ = "Fork_ArmLatch_"; add("seated", "Fork_Arm_" + q, "Fork_CrossBeam", "tapered dovetail foot, drops in from above; no screws and no dowels")
    for s, i in ((A_ + "Shaft_" + q, "1"), ("Fork_ArmRearLatch_Shaft_" + q, "2")):
        add("bearing", s, "Fork_Arm_" + q, "in its bore through the foot"); add("clamped", s, A_ + "Ledge_" + q + i, "cam under the hardened ledge: pulls the foot down with about 2.5 kN [design value]"); add("bonded", A_ + "Ledge_" + q + i, "Fork_CrossBeam", "pressed and bonded into the end of the beam"); add("bearing", "Fork_ArmLink_" + q, s, "crank pin of the shaft")
    add("fitted", A_ + "Lever_" + q, A_ + "Shaft_" + q, "keyed on the shaft end"); add("fitted", A_ + "Grip_" + q, A_ + "Lever_" + q, "moulded on"); add("slide", A_ + "Catch_" + q, A_ + "Lever_" + q, "sprung catch, keeps the lever shut")
    add("seated", "Fork_ArmLinkPlate_" + q, "Fork_Arm_" + q, "flush in its recess")
    for i in "12345": scr("Scr_ArmLatchPlate_" + q + i, "Fork_ArmLinkPlate_" + q, "Fork_Arm_" + q, "ISO 10642 - M4 x 10 - A2-70")
    for s, into, ct in (("Fork_ArmPlug_", "Fork_Arm_" + q, "Pins_"), ("Fork_ArmSocket_", "Fork_CrossBeam", "Contacts_")):
        add("fitted", s + "Shell_" + q, into, "float mounted [float hardware open, not drawn]" if "Socket" in s else "in the foot of the arm"); add("bought", s + "Insert_" + q, s + "Shell_" + q, "part of the connector"); add("pressed", s + ct + q, s + "Insert_" + q, "44 contacts")
    add("fitted", "Fork_ArmPlug_Shell_" + q, "Fork_ArmSocket_Shell_" + q, "mates by itself when the arm drops in")
    add("clamped", "Cbl_Beam_" + q, "Fork_ArmSocket_Contacts_" + q, "wires in the solder cups; the last millimetres are not drawn")
# legs
for i in "123":
    L_ = "Base_LegLatch_"; add("fitted", "Base_Leg_" + i, "Base_Hub", "slides 95 mm over the tongue of the hub"); add("bearing", L_ + "Shaft_" + i, "Base_Leg_" + i, "14 mm shaft across the leg"); add("clamped", L_ + "Shaft_" + i, "Base_Hub", "cam in the pocket of the tongue, draws the leg on")
    add("fitted", L_ + "Lever_" + i, L_ + "Shaft_" + i, "keyed on the shaft end"); add("fitted", L_ + "Grip_" + i, L_ + "Lever_" + i, "moulded on"); add("slide", L_ + "Catch_" + i, L_ + "Lever_" + i, "sprung catch, keeps the lever shut")
# connectors and leads
add("fitted", "Tube_QD_Shell", "Tube_Lug_L", "in the front flank of the left lug"); add("bought", "Tube_QD_Insert", "Tube_QD_Shell", "part of the connector"); add("pressed", "Tube_QD_Pins", "Tube_QD_Insert", "26 pins")
add("fitted", "Alt_QD_Receptacle", "Alt_Receiver_L", "in the floor of the cradle, float mounted [float hardware open, not drawn]"); add("bought", "Alt_QD_Insert", "Alt_QD_Receptacle", "part of the connector"); add("pressed", "Alt_QD_Contacts", "Alt_QD_Insert", "26 sockets"); add("fitted", "Tube_QD_Shell", "Alt_QD_Receptacle", "mates by itself when the tube drops in")
add("bonded", "Cbl_Tube_Pigtail", "Tube_QD_Pins", "wires soldered"); add("clamped", "Cbl_Tube_Pigtail", "Cbl_Tube_Trunk", "end of the trunk lead"); add("bonded", "Cbl_Tube_Twist", "Alt_QD_Contacts", "26 wires soldered")
add("clamped", "Cbl_ArmLoom_L", "Fork_ArmPlug_Pins_L", "wires soldered"); add("clamped", "Cbl_Tube_Fork", "Cbl_ArmLoom_L", "in one sleeve"); add("clamped", "Cbl_AltEncoder", "Cbl_ArmLoom_L", "in one sleeve"); add("clamped", "Cbl_LockSwitch", "Cbl_Tube_Fork", "runs with the tube lead in the arm"); add("clamped", "Cbl_AltMotor", "Fork_ArmPlug_Pins_R", "wires soldered")
for q in "LR": add("fitted", "Sw_TubeLatch_" + q, "Tube_Lug_" + q, "potted in its bore")
for q in "LR": add("clamped", "Cbl_Beam_" + q, "Ctl_CableClamp", "rubber-lined bore of the clamp bar")
# mains
add("fitted", "Pwr_MainsInlet", "Pwr_Supply", "inlet under the power supply, two screws not drawn"); add("fitted", "Pwr_MainsPlug", "Pwr_MainsInlet", "locking plug: release it, then turn and pull"); add("bought", "Pwr_MainsPlug_Tab", "Pwr_MainsPlug", "release tab"); add("clamped", "Cbl_Mains", "Pwr_MainsPlug", "chuck of the plug"); add("bought", "Power_Mains_Plug_EarthPin", "Power_Mains_Plug", "moulded in")
# rear cover, dust caps
add("seated", "Rear_Cover_Upper", "Rear_Cover", "overlaps the lower half"); add("bonded", "Rear_Cover_Gasket_Upper", "Rear_Cover_Upper", "foam strip on the edge"); add("fitted", "Rear_Cover_Trim_Window_Upper", "Rear_Cover_Upper", "push-on edge trim")
for q in "AB": add("seated", "Tray_Eyepiece_24mm_%s_DustCap" % q, "Pier_AccessoryTray", "rests in the empty seat while the pair is in the focusers")
KN = {i: ("Rear_Cover_Upper" if C.get("Rear_Cover_Knob_" + i) and i in os.environ.get("UPPER_KNOBS", "") else "Rear_Cover") for i in "123456"}
for r in K:
    m = re.match(r"Rear_Cover_(?:Knob|Post)_(\d)$", r[1] if r[1] != "Rear_Cover" else r[2])
    if m and "Rear_Cover" in (r[1], r[2]): r[1 if r[1] == "Rear_Cover" else 2] = KN[m[1]]
if not any(r[1:3] == [KN["1"], "Rear_Cover_Post_1"] for r in K): add("seated", KN["1"], "Rear_Cover_Post_1", "on the shoulder of the post")
D = []; seen = set()
for r in K:
    if tuple(r) in seen and tuple(r) not in seen0: continue
    seen.add(tuple(r)); D.append(r)
wr("Joints_revN.csv", [jh] + D, quote=(1, 2, 3)); tied = {n for r in D for x in r[1:3] for n in inst(x)}
print("joints", len(J), "->", len(D), "left out", nd, "| parts without a joint:", sorted(n for n in P - tied if not n.startswith(("Chair_", "Power_", "LightPath"))))
json.dump([r for r in D if tuple(r) not in seen0], open(W + "/newjoints.json", "w"))
