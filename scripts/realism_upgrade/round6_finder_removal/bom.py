"""BOM rev N from the current model (model/GB16_Binocular_Telescope.FCStd, dumped to cur.json), with rev M kinds/units from manifest_revM.json."""
import json, re, csv, collections, os, sys
D = r"C:/GB16/"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
C = json.load(open("cur.json"))
M = {p["name"]: p for p in json.load(open(D + "cad/out/manifest_revM.json"))["parts"]}
base = lambda n: n.rstrip("0123456789").rstrip("_").rstrip("0123456789").rstrip("_")
REN = {"M1_Primary": "M1_Mirror", "M2_Secondary": "M2_Mirror", "M3_Tertiary": "M3_Mirror", "M4_Quaternary": "M4_Mirror", "M5_Diagonal": "M5_Mirror", "M6_Diagonal": "M6_Mirror"}
PRINT = re.compile(r"(_Text(_[LR])?$|_Mark(_[LR])?$|^Logo_|^LightPath|ScaleTicks|_Scale(_[LR])?$|_Index(_[LR])?$|_Display$|KeyLegends|_Screen$|_Keys$|ButtonLED|RatingText|_IPD_Scale|BF_IPD_Index|Ctl_PCB_(Mask|Copper|Pads|Silk)$|Ctl_Mod_(Buttons|LEDs)$|Power_Display_Text|Power_Panel_Text|Chair_Scale|Focuser_Index|BF_DiopterScale)")
FAST = re.compile(r"^(BF_)?(Scr_|Nut_|Wsh_|Ins_|Rivet|Dowel_|Pin_)|RivetNut|_Washer_|TieScrews")
def frame(n, p):
    par = p.get("parents") or []
    if n.startswith("Chair_") or "Observing_Chair" in par: return "chair"
    if n.startswith("Power_") and not n.startswith("Power_Mains_Plug") or "Power_Station" in par: return "power"
    if n.startswith("BF_") or any(x in par for x in ("Finder_Mount", "Finder_Binocular", "Slide_Left", "Slide_Right", "GB16_Binocular_Finder")): return "telescope"
    if any(x in par for x in ("OTA_Origin",)) or (n in M and M[n]["frame"] == "telescope"): return "telescope"
    if "AZ_Axis" in par or (n in M and M[n]["group"] == "az"): return "az"
    return "base"
rows = {}
skipped = []
NOTPIECE = ("Ctl_WeatherShield", "Ctl_Harness", "Ctl_Lead", "Ctl_Antenna", "IPD_Knob_Extension")
def parent_of(n):
    if n in M or n.startswith(NOTPIECE): return None
    return next((q for q in sorted(M, key=len, reverse=True) if n.startswith(q + "_") and M[q]["kind"] == "bought"), None)
PARENTS = {parent_of(n) for n in C} - {None}
def add(key, name, asm, kind, mat, std, note, g, member, unit_qty=None):
    r = rows.setdefault(key, dict(name=name, asm=asm, kind=kind, mat=mat, std=std, note=note, mass=0.0, n=0, members=set(), mc=collections.Counter(), unit_qty=unit_qty, frames=set()))
    r["mass"] += g; r["n"] += 1; r["members"].add(member); r["mc"][member] += 1; r["std"] = r["std"] or std; r["note"] = r["note"] or note
for n, p in sorted(C.items()):
    g = (p.get("Mass_kg") or 0) * 1000.0
    std, note, mat = (p.get("StandardPart") or ""), (p.get("Note") or ""), (p.get("Material") or "")
    asm = p.get("Assembly") or ""
    b = base(n)
    rb = re.sub(r"_[LR]$", "", n); rk = rb.split("_")[0] + "_" + rb.split("_")[1] if rb.count("_") else rb
    ren = next((REN[k] for k in REN if n.startswith(k)), None)
    fr = frame(n, p)
    m = M.get(n)
    if ren:
        m = M.get(ren + n[-2:]); b = ren
    if m:
        if m["kind"] == "context": skipped.append(n); continue
        bb = m["part"] if m["part"].startswith("Lbl_") else base(m["part"])
        if m["unit"] or n in PARENTS:
            un = m["unit"] or bb
            key = "unit:" + un; add(key, un, m["asm"], "bought unit", m["mat"], std or m["std"], note or m["note"], g, bb)
        else:
            key = bb + "|" + (std or m["std"]) + "|" + m["mat"]
            add(key, bb, m["asm"], m["kind"], m["mat"], std or m["std"], note or m["note"], g, bb)
        rows[key]["frames"].add(fr); continue
    # ------------------------------------------------ plate-solving camera: bought products listed once each
    PSCU = (("PSC_Camera_", "Raspberry Pi Global Shutter Camera", "Raspberry Pi Global Shutter Camera SC0926 (Sony IMX296LQR-C colour, 1456 x 1088, 3.45 um, C/CS mount, with C-CS adapter); open-source libcamera driver"),
            ("PSC_Lens_", "Lens 25 mm f/1.4 C-mount", "Computar M2514-MP2, 25 mm f/1.4, 2/3 inch, C mount, focus and iris lock screws, 71.2 g"),
            ("PSC_Pi_Case", "Raspberry Pi 5 case", "Raspberry Pi Case for Raspberry Pi 5 (official, black/grey, with fan); slot cut for the camera ribbon"),
            ("PSC_Pi_", "Raspberry Pi 5 4 GB", "Raspberry Pi 5, 4 GB; runs ASTAP with the G05 star database"),
            ("PSC_ConvBox_", "Converter box 50 x 35 x 20", "Hammond 1551G, black ABS, 50 x 35 x 20 mm, two holes drilled for the leads"))
    hit = next((u for u in PSCU if n.startswith(u[0])), None)
    if hit:
        key = "unit:" + hit[1]
        add(key, hit[1], "Plate_Solver", "bought unit", "-", hit[2], "", g, b, unit_qty=1); rows[key]["frames"].add(fr); continue
    # ------------------------------------------------ parts that are not in rev M
    if PRINT.search(n) or (g == 0 and not n.startswith(("Lbl_", "Label_", "Chair_Label", "Power_Label", "BF_Label", "TMD_", "Pwr_Supply_Label"))):
        skipped.append(n); continue
    # pieces of a rev M bought part drawn in detail: listed under that part as a bought unit
    parent = parent_of(n)
    if parent:
        mp = M[parent]; un = mp["unit"] or mp["part"]
        key = "unit:" + un
        if key not in rows: add(key, un, mp["asm"], "bought unit", mp["mat"], mp["std"], mp["note"], 0.0, mp["part"]); rows[key]["n"] = 0
        rows[key]["mass"] += g; rows[key]["members"].add(b); rows[key]["frames"].add(fr); continue
    if n.startswith(("Ctl_PCB", "Ctl_Parts_", "Ctl_Mod_", "Ctl_Plug")):
        key = "unit:Controller board"; r = rows.get(key)
        if r is None: add(key, "Controller board", "Controller", "bought unit", "-", "", "", 0.0, "Ctl_PCB"); rows[key]["n"] = 0
        rows[key]["unit_qty"] = 1
        rows[key]["mass"] += g; rows[key]["members"].add(b); rows[key]["frames"].add(fr); continue
    mt = re.match(r"Tray_Eyepiece_(\d+)mm_([AB])_(\w+)", n)
    if mt:
        f, ab, piece = mt.groups()
        if piece == "DustCap":
            key = "Tray_Eyepiece_DustCap|" + f
            add(key, "Eyepiece dust cap %s mm" % f, "Pier", "bought", mat, "Push-on rubber dust cap for the eye cup of the %s mm eyepiece (moulded EPDM, 1.2 mm wall) [HUMAN part: catalogue cap of this size]" % f, note, g, "Tray_Eyepiece_%smm_DustCap" % f)
        else:
            key = "unit:Eyepiece %s mm" % f
            add(key, "Eyepiece %s mm (supplied set, in the tray)" % f, "Eyepieces", "bought unit", "-", "", "", g, "Tray_Eyepiece_%smm_*" % f, unit_qty=2)
            if piece == "Body": rows[key]["std"] = note
        rows[key]["frames"].add(fr); continue
    if fr == "chair":
        key = "unit:Observing chair"
        add(key, "Observing chair", "Accessories", "made unit", "-", "Adjustable observing chair, seat 400-710 mm, folds flat (GB-16 design, drawn in full; supplier to quote) [HUMAN supplier]", "", g, b, unit_qty=1)
        rows[key]["frames"].add(fr); continue
    if fr == "power":
        key = "unit:Portable power station"
        add(key, "Portable power station 2,048 Wh", "Accessories", "bought unit", "-", "Portable power station, 2,048 Wh LiFePO4, 2,400 W pure sine inverter, four 120 V outlets, 12 V and USB outputs, wheels and pull handle, about 22 kg [HUMAN product choice]", "", g, b, unit_qty=1)
        rows[key]["frames"].add(fr); continue
    if n.startswith(("Lbl_", "Label_", "BF_Label", "TMD_", "Pwr_Supply_Label")):
        kind = "bought"; std = std or "Product label, 0.2 mm polyester, printed [HUMAN supplier]"
    elif FAST.search(n) or re.match(r"ISO|DIN", note):
        kind = "fastener"
    elif n.startswith(("Cbl_", "Ctl_Harness", "Ctl_Lead", "Ctl_Antenna")):
        kind = "soft"
    elif re.search(r"Obj(Crown|Flint)|EyeLens|Prism_", n):
        kind = "optic"
    elif n.startswith(("PSC_Relief_Base", "PSC_Relief_Cap", "PSC_Relief_Sleeve", "Alt_Lock_SwitchBlock")): kind = "part"
    elif std or re.search(r"(?i)spring|bush|pivot ball|guide rod|gland|receptacle|plug|contacts|insert, 24|band clamp|cable tie|bumper|knob, 35|rubber armour|Pololu|lens hood|cable clip|cam lever|snap-in|spring-contact|spring contacts|steel balls|camera cable|snap-action|retaining ring|grommet|bend-relief", note + " " + std):
        kind = "bought"
    else:
        kind = "part"
    b = re.sub(r"_[LR]$", "", b)
    key = b + "|" + std + "|" + (mat if kind != "soft" else "")
    if n.startswith("Lbl_"): key = n
    add(key, b if not n.startswith("Lbl_") else n, asm or ("Finder" if n.startswith("BF_") else "Supply" if n.startswith("Power_Mains") else ""), kind, mat, std, note, g, b)
    rows[key]["frames"].add(fr)
# lines without solids carried over from rev M (BOM_EXTRA), less the eyepiece pairs now drawn in the tray
extra = []
for r in csv.DictReader(open(D + "cad/out/BOM_revM.csv", encoding="utf-8")):
    if r["mass total (g)"] in ("0.0",) and r["part"] not in {v["name"] for v in rows.values()}:
        mm = re.match(r"Eyepiece pair (\d+) mm", r["part"])
        if mm and mm.group(1) in ("10", "13", "19", "32", "40"): continue
        if "Red-dot" in r["part"] or "red-dot" in r["standard part or stock"].lower(): continue
        extra.append(r)
hdr = ["assembly", "part", "quantity", "kind", "material", "standard part or stock", "mass each (g)", "mass total (g)", "note"]
def qty(v):
    if v["unit_qty"]: return v["unit_qty"]
    if v["kind"] == "bought unit": return max(1, min(collections.Counter(base(x) for x in [v["name"]]).values()))
    return v["n"]
REVM_UNIT = {r["part"]: r for r in csv.DictReader(open(D + "cad/out/BOM_revM.csv", encoding="utf-8")) if r["kind"] == "bought unit"}
for key, v in rows.items():
    r = REVM_UNIT.get(v["name"])
    if key.startswith("unit:") and r:
        v["std"] = r["standard part or stock"]; v["mat"] = r["material"]
        v["note"] = re.sub(r"\s*\(in the model as: .*\)\s*$", "", r["note"])
lines = []
for key, v in rows.items():
    if v["kind"] in ("bought unit", "made unit"):
        q = v["unit_qty"] or 1
        if key.startswith("unit:") and not v["unit_qty"]:
            q = max(1, v["mc"][sorted(v["members"])[0]])
        note = (v["note"] + " " if v["note"] else "") + "(in the model as: " + ", ".join(sorted(v["members"])) + ")"
        lines.append([v["asm"], v["name"], q, v["kind"], v["mat"], v["std"], round(v["mass"] / q, 1), round(v["mass"], 1), note, v])
    else:
        lines.append([v["asm"], v["name"], v["n"], v["kind"], v["mat"], v["std"], round(v["mass"] / max(v["n"], 1), 1), round(v["mass"], 1), v["note"], v])
acc = [l for l in lines if l[9]["frames"] <= {"chair", "power"}]
ins = [l for l in lines if not (l[9]["frames"] <= {"chair", "power"})]
for fn, L, ex in (("BOM_revN.csv", ins, extra), ("BOM_Accessories_revN.csv", acc, [])):
    with open(os.path.join(OUT, fn), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_MINIMAL); w.writerow(hdr)
        for l in sorted(L, key=lambda l: (l[0], l[3], l[1])): w.writerow(l[:9])
        for r in ex: w.writerow([r[h] for h in hdr])
# fastener totals: rev M totals (designations of the rev M fastener schedule), less what was removed, plus the fasteners added since
tot = collections.Counter({r["designation"]: int(r["quantity for one instrument"]) for r in csv.DictReader(open(D + "cad/out/Fasteners_totals_revM.csv", encoding="utf-8"))})
tot["ISO 4762 - M4 x 20 - A2-70"] -= 34                     # round 11: tube flange screws, now cam clamps
tot["ISO 4762 - M4 x 10 - A2-70"] -= 2                      # red-dot finder screws (Scr_Finder_1/2), finder removed
ADD = {"ISO 10642 - M4 x 10 - A2-70": ("Scr_WeatherShield", None), "ISO 10642 - M5 x 12 - A2-70": ("Scr_HubCap", None),
       "ISO 4762 - M5 x 16 - A2-70": ("Scr_Balance_Rear", None), "ISO 4762 - M5 x 40 - A2-70": ("Scr_Cage_Lug", None), "ISO 10642 - M3 x 10 - A2-70": ("Scr_Cage_Contact", None), "ISO 4762 - M3 x 25 - A2-70": ("Scr_IPD_KnobExtension", None),
       "ISO 4762 - M4 x 12 - A2-70": ("Scr_PSC_Bracket", None), "ISO 4762 - M4 x 8 - A2-70": ("Scr_PSC_Joint_Block", None), "ISO 4762 - M3 x 14 - A2-70": ("Scr_PSC_Joint_Holder", None), "ISO 7380 - M2.5 x 12 - A2-70": (("Scr_PSC_Camera", "Scr_PSC_Pi"), None),
       "ISO 7380 - M2.5 x 8 - A2-70": ("Scr_PSC_ConvBox", None)}      # round 8: bracket on M4, Pi and converter-box screws drawn
for k, (pre, _) in ADD.items():
    tot[k] += sum(1 for n in C if n.startswith(pre))
tot["ISO 1207 - M2 x 8 - A2-70"] += 12; tot["ISO 4766 - M2 x 10 - A2-70"] += 2      # round 12: two per clamp switch, two for the lock switch (one solid pair each in the model)
tot["ISO 4762 - M4 x 18 - A2-70"] += 2; tot["ISO 4762 - M3 x 10 - A2-70"] += 2       # round 12: lock switch block, camera cable clamp
tot["ISO 4028 - M4 x 10 - A2-70"] += 1                      # round 13: guide screw of the red altitude lock
tot["ISO 7380 - M4 x 8 - A2-70 (dew hood handles, not drawn)"] += 4
tot = {k: v for k, v in tot.items() if v}
with open(os.path.join(OUT, "Fasteners_totals_revN.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh); w.writerow(["designation", "quantity for one instrument"])
    for k, v in sorted(tot.items()): w.writerow([k, v])
# mass budget by frame and assembly
fm = collections.defaultdict(float); am = collections.defaultdict(float)
for n, p in C.items():
    fr = frame(n, p); g = (p.get("Mass_kg") or 0)
    fm[fr] += g
    rn = next((REN[k] + n[-2:] for k in REN if n.startswith(k)), None)
    if rn: a = M[rn]["asm"]; am[(fr, a)] += g; continue
    a = (M[n]["asm"] if n in M else (p.get("Assembly") or ("Observing chair" if fr == "chair" else "Power station" if fr == "power" else "?")))
    am[(fr, a)] += g
fM = collections.defaultdict(float); aM = collections.defaultdict(float)
for p in M.values():
    fr = "telescope" if p["frame"] == "telescope" else ("az" if p["group"] == "az" else "base")
    fM[fr] += p["mass_g"] / 1000; aM[(fr, p["asm"])] += p["mass_g"] / 1000
with open(os.path.join(OUT, "Mass_Budget_revN.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh); w.writerow(["group", "assembly", "rev M model (kg)", "rev N model (kg)", "change (kg)"])
    for k in sorted(set(am) | set(aM)):
        w.writerow([k[0], k[1], round(aM.get(k, 0), 3), round(am.get(k, 0), 3), round(am.get(k, 0) - aM.get(k, 0), 3)])
    for k in ("telescope", "az", "base", "chair", "power"):
        w.writerow([k, "TOTAL", round(fM.get(k, 0), 3), round(fm.get(k, 0), 3), round(fm.get(k, 0) - fM.get(k, 0), 3)])
print("BOM lines instrument %d (+%d without solids), accessories %d; skipped prints %d" % (len(ins), len(extra), len(acc), len(skipped)))
for k in ("telescope", "az", "base", "chair", "power"): print("%-10s revM %8.3f  now %8.3f  d %+7.3f" % (k, fM.get(k, 0), fm.get(k, 0), fm.get(k, 0) - fM.get(k, 0)))
print("instrument revM %.3f now %.3f" % (sum(fM.values()), fm["telescope"] + fm["az"] + fm["base"]))
# headline weight (the owner, 2026-12-22): the telescope and the fork mount it rides on, without the base assembly
# (pier with its eyepiece tray, base, casters, feet, supply), the observing chair, the power station or any eyepiece
eyep = am[("telescope", "Eyepieces")]
tray = sum((p.get("Mass_kg") or 0) for n, p in C.items() if n.startswith("Tray_Eyepiece"))
head = fm["telescope"] + fm["az"] - eyep
with open(os.path.join(OUT, "Mass_Budget_revN.csv"), "a", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["headline", "Telescope and fork mount (quoted weight: no base, chair, power station or eyepieces)", "", round(head, 3), ""])
    w.writerow(["left out", "Base assembly: pier, eyepiece tray and its eyepieces, base, casters, feet, supply", "", round(fm["base"], 3), ""])
    w.writerow(["left out", "  of which the eyepieces and dust caps in the tray", "", round(tray, 3), ""])
    w.writerow(["left out", "Eyepieces in the two focusers", "", round(eyep, 3), ""])
    w.writerow(["left out", "Observing chair", "", round(fm["chair"], 3), ""])
    w.writerow(["left out", "Power station (battery)", "", round(fm["power"], 3), ""])
print("headline %.3f kg (base %.3f, focuser eyepieces %.3f, tray eyepieces %.3f)" % (head, fm["base"], eyep, tray))
