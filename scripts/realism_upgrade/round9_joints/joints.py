"""Joints list for the current model (rev N): cad/out/Joints_revM.csv with renamed, removed and changed parts put right, plus the joints of the parts
added since. Rows where only one side of a pair touches name that side (from the measured gaps). Names without _L/_R stand for both sides, as in rev M. usage: joints.py <cur.json from round6 dump.py> <out.csv> [Joints_gaps_revN.csv]"""
import csv, json, os, re, sys
R = "C:/GB16"; C = json.load(open(sys.argv[1]))
J = [[r[k] for k in ("kind", "part", "held to", "how")] for r in csv.DictReader(open(R + "/cad/out/Joints_revM.csv", encoding="utf-8"))]
REN = dict(M1_Mirror="M1_Primary", M2_Mirror="M2_Secondary", M3_Mirror="M3_Tertiary", M4_Mirror="M4_Quaternary", M5_Mirror="M5_Diagonal", M6_Mirror="M6_Diagonal")
DROP = re.compile(r"^(Finder_|Scr_Finder|Lbl_L18|Cbl_Tube_Tail|Tube_Conn_|Ctl_Modules|Ctl_Connectors|Ctl_Components|Tube_HarnessAllowance|Scr_TubeFlange_)")
GONE = {("Focuser_ClampPlunger", "Focuser_Drawtube"), ("Focuser_ClampLever", "Focuser_ClampPlunger"), ("Scr_Alt_Drive_PulleyMotor", "Alt_Drive_Motor"),
        ("Alt_Drive_Pulley_Motor", "Alt_Drive_Motor"), ("Scr_Az_Drive_PulleyMotor", "Az_Drive_Motor"), ("Az_Drive_Pulley_Motor", "Az_Drive_Motor"),
        ("Cbl_AltMotor", "Alt_Drive_Motor"), ("Cbl_AzMotor", "Az_Drive_Motor"), ("Ctl_WeatherProbe", "Fork_CrossBeam"), ("Alt_TwistClip", "Cbl_Tube_Tail"), ("Tube_RearFlange", "Housing_FrontPlate"), ("Cbl_Heater_Wires", "Cbl_Heater_Wall")} | {
        (f"Base_Caster_Wheel_{i}", f"Base_Caster_Fork_{i}") for i in "123"}
out = []; old = 0
for k, a, b, h in J:
    a, b = REN.get(a, a), REN.get(b, b)
    if DROP.match(a) or DROP.match(b) or (a, b) in GONE: old += 1; continue
    out.append([k, a, b, h])
def add(k, a, b, h=""): out.append([k, a, b, h])
def scr(s, head, into, spec, how="screwed"):                     # as in rev M: the clamped pair, the head seat, the thread
    add("screwed", head, into, spec); add("screwed", s, head, "head seat"); add("thread", s, into, spec)
PART = "part of the "
for x in ("Alt", "Az"):
    m = x + "_Drive_Motor"
    add("clamped", m + "_Stator", m, "stator between the end bells, held by four tie screws (motor NEMA 23, bought complete)")
    for q, h in (("RearBell", "clamped on the stator by the tie screws"), ("Shaft", "in the motor's own ball bearings")): add("bought", m + "_" + q, m + "_Stator", h)
    add("bought", m + "_TieScrews", m + "_RearBell", "four M4 through screws, part of the motor"); add("bought", m + "_LeadBush", m + "_RearBell", "strain-relief bush")
    add("bonded", m + "_RatingLabel", m + "_Stator", "maker's label"); add("bought", m + "_RatingText", m + "_RatingLabel", "print")
    add("bearing", x + "_Drive_Pulley_Motor", m + "_Shaft", "on the 8 mm motor shaft"); add("seated", f"Scr_{x}_Drive_PulleyMotor", m + "_Shaft", "point of the set screw")
    add("clamped", f"Cbl_{x}Motor", m + "_LeadBush", "lead of the motor")
# quick-disconnect on the altitude axis
add("fitted", "Alt_QD_Receptacle", "Alt_BearingCover_L", "in the encoder cup"); add("thread", "Alt_QD_LockRing", "Alt_QD_Receptacle", "hand tight, holds the receptacle in the cup")
add("seated", "Alt_QD_LockRing", "Alt_BearingCover_L"); add("bought", "Alt_QD_Insert", "Alt_QD_Receptacle", "contact insert, keyed"); add("pressed", "Alt_QD_Contacts", "Alt_QD_Insert", "24 contacts")
add("fitted", "Alt_QD_Plug", "Alt_QD_Receptacle", "push-pull latch; pull the release ring to part it"); add("slide", "Alt_QD_ReleaseRing", "Alt_QD_Plug", "pull ring"); add("clamped", "Alt_QD_PlugCollet", "Alt_QD_Plug", "cable collet")
add("clamped", "Cbl_Tube_Fork", "Alt_QD_PlugCollet", "strain relief"); add("clamped", "Cbl_Tube_Twist", "Alt_QD_Receptacle", "wires crimped into the contacts"); add("fitted", "Alt_QD_Gland", "Alt_BearingCover_L", "M16 cable gland"); add("clamped", "Cbl_Tube_Fork", "Alt_QD_Gland")
# focusers
add("clamped", "Focuser_ClampRing", "Focuser_Drawtube", "twist-lock ring, turns on the drawtube"); add("thread", "Focuser_ClampRetainer", "Focuser_Drawtube", "retaining nut under the clamp ring")
add("fitted", "Focuser_ClampPlunger", "Focuser_Drawtube", "slides in the wall of the drawtube"); add("seated", "Focuser_ClampPlunger", "Focuser_ClampRing", "pushed in by the ring's cam")
add("bought", "Focuser_ClampLever", "Focuser_ClampRing", "lever of the clamp ring"); add("bonded", "Focuser_ClampLever_Tip", "Focuser_ClampLever", "soft tip")
for a, b in (("Focuser_ClampRing_Text", "Focuser_ClampRing"), ("Focuser_Ring_Scale", "Focuser_Ring"), ("Focuser_Index", "Focuser_Base"), ("Eyepiece_Mark", "Eyepiece_Body")): add("bought", a, b, "engraving, painted")
add("fitted", "Focuser_RetainingRing", "Focuser_Base", "snap ring in its groove"); add("seated", "Focuser_RetainingRing", "Focuser_Ring", "holds the focus ring")
add("fitted", "Focuser_Key", "Focuser_Base", "guide key"); add("slide", "Focuser_Drawtube", "Focuser_Key", "the drawtube's slot runs on the key")
# eye-spacing knob
add("fitted", "IPD_Knob_Extension", "IPD_Knob", "slipped over the knob"); scr("Scr_IPD_KnobExtension", "IPD_Knob_Extension", "IPD_Shaft", "ISO 4762 - M3 x 25 - A2-70")
# front
# quick-release joint of the carbon cage (round 11)
for i, l in (("1", "Cage_Lug"), ("2", "Cage_Lug_Top"), ("3", "Cage_Lug_Bottom")):
    c = "Cage_Clamp_"; add("bonded", "Cage_Pad_" + i, "Tube_RearFlange", "pressed and bonded into the ear"); add("seated", "Cage_Pad_" + i, l, "metal to metal, held by the clamp; faces lapped flat")
    add("clamped", c + "Bolt_" + i, l, "T-head behind the lug, about 1.3 kN; a quarter turn frees it"); add("thread", c + "Lever_" + i, c + "Bolt_" + i, "M6, sets the clamp force; secured with thread locker")
    add("seated", c + "Lever_" + i, c + "Plate_" + i, "cam on the contact plate"); add("seated", c + "Plate_" + i, c + "Spring_" + i, "on the disc springs"); add("seated", c + "Spring_" + i, "Tube_RearFlange", "in the ear")
for q, ns in (("", "123"), ("_Top", "12"), ("_Bottom", "12")):
    add("bonded", "Cage_Lug" + q, "Housing_Shell", "structural epoxy, with the screws")
    for i in ns: scr("Scr_Cage_Lug" + q + "_" + i, "Cage_Lug" + q, "Housing_FrontPlate", "ISO 4762 - M5 x 40 - A2-70, into the edge of the plate")
add("pressed", "Cage_LocatorPin", "Cage_Lug", "hardened 10 mm pin"); add("pressed", "Cage_Seat", "Tube_RearFlange", "pressed and bonded into the ear"); add("seated", "Cage_Seat", "Cage_LocatorPin", "notch on the left, flat on the right; carries the weight of the cage while clamping")
add("bonded", "Cage_Seal", "Tube_RearFlange", "foam ring"); add("seated", "Cage_Seal", "Housing_FrontPlate", "foam, squeezed to 0.5 mm")
for i in "12": scr("Scr_Cage_Contact_" + i, "Cage_Contact_Housing", "Housing_FrontPlate", "ISO 10642 - M3 x 10 - A2-70")
add("bought", "Cage_Contact_Pins", "Cage_Contact_Housing", "spring contacts"); add("bonded", "Cage_Contact_Cage", "Tube", "inside the tube, outside the light"); add("seated", "Cage_Contact_Pins", "Cage_Contact_Cage", "touch when the cage is seated")
add("clamped", "Cbl_Heater_Wall", "Cage_Contact_Housing", "wires soldered to the pins"); add("clamped", "Cbl_Heater_Tube", "Cage_Contact_Cage", "soldered"); add("clamped", "Cbl_Heater_Wires", "Cbl_Heater_Tube")
add("slide", "Alt_ServiceLock", "Fork_Arm_L", "12 mm hole; L-shaped slot, locked by a quarter turn")
# safety loop (round 12)
for i, l in (("1", "Cage_Lug"), ("2", "Cage_Lug_Top"), ("3", "Cage_Lug_Bottom")):
    S = "Cage_Switch_"; add("slide", S + "Ring_" + i, l, "floating ring in the lug's pocket, 0.6 mm of travel; the T-head of the bolt pulls on it"); add("seated", S + "Spring_" + i, S + "Ring_" + i, "wave spring, pushes the ring onto the switch"); add("fitted", S + "Clip_" + i, l, "retaining ring in its groove")
    add("seated", "Sw_CageClamp_" + i, l, "set with a shim"); scr("Scr_CageSwitch_" + i, "Sw_CageClamp_" + i, l, "2 x ISO 1207 - M2 x 8 - A2-70"); add("clamped", "Cbl_Loop", "Sw_CageClamp_" + i, "soldered to the switch's leads, sleeved")
add("clamped", "Cbl_Loop", "Tube_JunctionBox"); add("clamped", "Cbl_Loop_L", "Cbl_Loop_R", "joined at the top, sleeved")
add("seated", "Alt_Lock_SwitchBlock", "Fork_Arm_L"); add("slide", "Alt_ServiceLock", "Alt_Lock_SwitchBlock", "through the block")
add("thread", "Scr_AltLock_Guide", "Alt_Lock_SwitchBlock", "ISO 4028 - M4 x 10 - A2-70, thread locker"); add("slide", "Scr_AltLock_Guide", "Alt_ServiceLock", "dog point in the L-shaped slot: keeps the pin in, locked and open")
add("thread", "Alt_Lock_SpringBall", "Alt_Lock_SwitchBlock", "M4 spring plunger, thread locker"); add("seated", "Alt_Lock_SpringBall", "Alt_ServiceLock", "ball in a dimple: the click in both positions")
add("bonded", "Alt_ServiceLock_Mark", "Alt_ServiceLock", "paint filled")
for i in "12": scr("Scr_AltLock_" + i, "Alt_Lock_SwitchBlock", "Fork_Arm_L", "ISO 4762 - M4 x 18 - A2-70")
add("seated", "Sw_AltLock", "Alt_Lock_SwitchBlock"); scr("Scr_AltLockSwitch", "Alt_Lock_SwitchBlock", "Sw_AltLock", "2 x ISO 4766 - M2 x 10 - A2-70 set screws")
add("clamped", "Cbl_LockSwitch", "Sw_AltLock", "moulded leads"); add("fitted", "Cbl_LockSwitch", "Fork_LockLeadGrommet"); add("fitted", "Fork_LockLeadGrommet", "Fork_Arm_L", "rubber grommet in a 7 mm hole")
add("seated", "Balance_Weight_Rear", "Housing_Bulkhead")
for i in "12": scr("Scr_Balance_Rear_" + i, "Balance_Weight_Rear", "Housing_Bulkhead", "ISO 4762 - M5 x 16 - A2-70")
for x in ("Front_X", "Front_Y", "Rear_X", "Rear_Y"): add("bonded", f"TMD_{x}_Plate", "TMD_" + x, "rating plate")
# rear cover
for i in "123456":
    p, s, k = f"Rear_Cover_Post_{i}", f"Rear_Cover_KnobStud_{i}", f"Rear_Cover_Knob_{i}"
    add("thread", p, "Housing_Bulkhead", "M6, blind, 9 mm"); add("thread", s, p, "M6, hand tight"); add("pressed", s, k, "moulded into the knob"); add("seated", "Rear_Cover", p, "on the shoulder of the post"); add("clamped", k, "Rear_Cover", "captive hand knob")
add("bonded", "Rear_Cover_Gasket", "Rear_Cover", "foam strip on the edge"); add("fitted", "Rear_Cover_Trim_Finger", "Rear_Cover", "push-on edge trim"); add("fitted", "Rear_Cover_Trim_Window", "Rear_Cover", "push-on edge trim")
# fork
for q in ("Front", "Inner", "Rear"): add("bonded", "Fork_CarbonInlay_" + q, "Fork_Arm", "carbon inlay")
add("bonded", "Fork_Handset_Bumper", "Fork_Handset", "over-moulded"); add("bonded", "Fork_Handset_MagnetPlate", "Fork_Handset", "steel plate for the cradle's magnet")
add("bought", "Fork_Handset_KeyLegends", "Fork_Handset", "print"); add("bought", "Fork_Handset_Display", "Fork_Handset_Screen", "picture on the screen")
add("bonded", "Cbl_HandsetCoil", "Fork_Handset_Bumper", "moulded into the boot of the hand controller"); add("bonded", "Cbl_HandsetCoil", "Cbl_HandsetCoil_Plug", "plug moulded on the lead")
add("thread", "Cbl_HandsetCoil_Plug", "Fork_HandsetPort", "M12 plug, hand tight"); add("fitted", "Fork_HandsetPort", "Fork_CrossBeam", "M12 panel socket in a 12.2 mm hole, nut inside the beam")
add("clamped", "Cbl_Handset", "Fork_HandsetPort", "wires on the back of the socket")
# controller
B = "part of the controller board"
for n in sorted(C):
    if n.startswith("Ctl_PCB_"): add("bought", n, "Ctl_PCB", "layer of the board")
for n in ("Metal", "Black", "Headers"): add("bought", "Ctl_Parts_" + n, "Ctl_PCB", "soldered")
for a, b in (("Black", "Ctl_Parts_Metal"), ("Ceramic", "Ctl_Parts_Metal"), ("Gold", "Ctl_Parts_Black"), ("CapSleeves", "Ctl_Parts_CapTops"), ("CapTops", "Ctl_Parts_Metal"), ("ModulePCB", "Ctl_Parts_Metal")): add("bought", "Ctl_Parts_" + a, b, B)
add("bought", "Ctl_Mod_Sockets", "Ctl_PCB", "socket strips, soldered")
for q in ("Boards_Green", "Board_ESP32"): add("bought", "Ctl_Mod_" + q, "Ctl_Mod_Sockets", "plugged in")
for a, b in (("Buttons", "Boards_Green"), ("Chips", "Boards_Green"), ("Heatsinks", "Boards_Green"), ("LEDs", "Boards_Green"), ("Metal", "Boards_Green")): add("bought", "Ctl_Mod_" + a, "Ctl_Mod_" + b, "part of the module")
add("bought", "Ctl_Plugs", "Ctl_Parts_Headers", "screw-terminal plugs in their headers"); add("bought", "Ctl_Plug_Screws", "Ctl_Plugs", "clamping screws"); add("bought", "Ctl_Plug_J9", "Ctl_Parts_Black", "crimp housing on J9")
for i in "1234": add("clamped", f"Ctl_Lead_Cores_{i}", "Ctl_Plugs", "in the screw terminals"); add("clamped", f"Ctl_Lead_Cores_{i}", "Ctl_Leads", "end of the jacket")
for a, b in (("Ctl_Leads", "Ctl_Harness"), ("Ctl_Leads", "Ctl_PowerSwitch"), ("Ctl_Leads", "Ctl_ProgramButton"), ("Ctl_Leads", "Ctl_Conn_Aux"), ("Ctl_Leads", "Ctl_Gland_Weather"), ("Ctl_Leads", "Ctl_Plug_J9"), ("Ctl_Harness_Ties", "Ctl_Harness")): add("clamped", a, b)
add("fitted", "Ctl_Antenna_Coax", "Ctl_Conn_Antenna", "RP-SMA lead"); add("fitted", "Ctl_Antenna_Coax", "Ctl_Mod_Metal", "U.FL plug on the ESP32 module")
W = "Ctl_WeatherShield_"
for i in "12": scr("Scr_WeatherShield_" + i, W + "Mount", "Fork_CrossBeam", "ISO 10642 - M4 x 10 - A2-70, into a rivet nut (rivet nut and hole not drawn, OI-121)")
add("thread", W + "Rods", W + "Mount", "three M4 rods with cap nuts")
for q in ("Cap", "Plates", "Spacers", "Base"): add("clamped", W + q, W + "Rods", "stacked on the rods")
add("seated", W + "Spacers", W + "Mount"); add("seated", W + "Cap", W + "Spacers"); add("clamped", "Ctl_WeatherProbe", W + "Base", "in the hub"); add("thread", W + "ClampScrew", W + "Base", "thumb screw"); add("seated", W + "ClampScrew", "Ctl_WeatherProbe", "point of the thumb screw"); add("bonded", "Ctl_WeatherProbe_Membrane", "Ctl_WeatherProbe")
# base and pier
for i in "123":
    add("welded", "Base_CasterPad_Weld_" + i, "Base_CasterPad_" + i, "the fillet weld itself"); add("welded", "Base_CasterPad_Weld_" + i, "Base_Leg_" + i, "the fillet weld itself")
    add("bought", "Base_Caster_WheelRim_" + i, "Base_Caster_Fork_" + i, "on its axle, two ball bearings"); add("bought", "Base_Caster_Wheel_" + i, "Base_Caster_WheelRim_" + i, "tyre between the flanges of the rim"); add("bonded", "Base_LegBumper_" + i, "Base_LegEndCap_" + i, "rubber bumper")
add("seated", "Base_HubCap", "Base_Hub")
for i in "123456": scr("Scr_HubCap_" + i, "Base_HubCap", "Base_Hub", "ISO 10642 - M5 x 12 - A2-70")
add("clamped", "Pier_GaiterClamp_Top", "Pier_ColumnGaiter", "worm-drive band clamp"); add("clamped", "Pier_GaiterClamp_Bottom", "Pier_ColumnGaiter", "worm-drive band clamp")
for q in "AB":
    h = "Pier_DewHood_" + q; add("seated", h, "Pier_AccessoryTray", "lifts off"); add("bonded", h + "_Trim", h, "trim band"); add("screwed", h + "_Handle", h, "two M4 x 8 screws from inside (not drawn)")
add("bonded", "Pwr_Supply_Label", "Pwr_Supply", "maker's label"); add("clamped", "Cbl_Mains", "Power_Mains_Plug", "mains plug, in the power station")
for i in "12": add("clamped", "Cbl_Mains_Tie_" + i, "Cbl_Mains", "loose hook-and-loop loop round the coiled lead")
for n in sorted(C):
    m = re.match(r"Tray_Eyepiece_(\d+)mm_([AB])_(\w+)", n)
    if m: b = n[:-len(m[3])]; add("seated", n, "Pier_AccessoryTray", "stands in its seat") if m[3] == "Body" else add("fitted", n, b + "EyeCup", "rubber dust cap, pushed on") if m[3] == "DustCap" else add("bought", n, b + "Body", "part of the eyepiece")
    if re.match(r"Lbl_Tray_\d+$", n): add("bonded", n, "Pier_AccessoryTray", "self-adhesive label")
    if n.endswith("_Text") and n.startswith(("Lbl_", "Pwr_")): add("bought", n, n[:-5], "print")
for a, b in (("Lbl_Cover_Sun_Warning_L", "Rear_Cover"), ("Lbl_Cover_Sun_Warning_R", "Rear_Cover"), ("Lbl_Rear_Cover", "Rear_Cover"), ("Lbl_Tube_Quick_Disconnect", "Alt_BearingCover_L")): add("bonded", a, b, "self-adhesive label")
for a, b in (("Label_Height", "Pier_LiftControl"), ("Label_IPD", "Bridge_Box"), ("Label_Lift_L", "Housing_Shell"), ("Label_Lift_R", "Housing_Shell"), ("Label_M3_R", "Optics_BackPlate"), ("Label_Merge_L", "Optics_BackPlate"),
             ("Logo_Fork", "Fork_CrossBeam"), ("Logo_Front", "Front_Bridge"), ("Logo_Top", "Housing_Shell"), ("Logo_Top_Sub", "Housing_Shell"), ("Az_ScaleTicks", "Az_ScaleRing")): add("bought", a, b, "engraving or print")
# plate-solving camera
P = "PSC_"
add("seated", P + "Shoe", "Tube_FrontRing_L", "saddle on the ring")
for i in "12": scr("Scr_PSC_Bracket_" + i, P + "Shoe", "Tube_FrontRing_L", "ISO 4762 - M4 x 12 - A2-70")
add("bonded", P + "Shoe_Balls", P + "Shoe", "three 8 mm balls"); add("seated", P + "Bracket", P + "Shoe_Balls", "three grooves on three balls: comes back to the same direction"); add("thread", P + "Knob", P + "Shoe", "captive hand knob M6"); add("seated", P + "Knob", P + "Bracket")
for i in "1234":
    s = P + "Standoff_" + i; add("seated", s, P + "Bracket", "6 mm spacer"); add("seated", P + "Camera_Board", s); add("screwed", "Scr_PSC_Camera_" + i, P + "Camera_Board", "head seat"); add("thread", "Scr_PSC_Camera_" + i, P + "Bracket", "ISO 7380 - M2.5 x 12 - A2-70, through the spacer")
    add("seated", P + "Pi_Board", P + "Pi_CaseBase"); add("screwed", "Scr_PSC_Pi_" + i, P + "Pi_Board", "head seat"); add("thread", "Scr_PSC_Pi_" + i, P + "Bracket", "ISO 7380 - M2.5 x 12 - A2-70, through the case base")
add("seated", P + "Pi_CaseBase", P + "Bracket"); add("bought", P + "Pi_CaseLid", P + "Pi_CaseBase", "clips on"); add("bought", P + "Pi_Ports", P + "Pi_Board", "soldered")
for a, b, h in (("Camera_Connector", "Camera_Board", "soldered"), ("Camera_Mount", "Camera_Board", PART + "camera"), ("Camera_Filter", "Camera_Mount", PART + "camera"), ("Camera_FocusRing", "Camera_Mount", "back-focus ring, locked by its screw"),
                ("Lens_Glass", "Lens_Body", PART + "lens"), ("Lens_FocusRing", "Lens_Body", "locked"), ("Lens_IrisRing", "Lens_Body", "locked"), ("Lens_LockScrews", "Lens_FocusRing", PART + "lens")): add("bought", P + a, P + b, h)
add("thread", P + "Camera_CSC", P + "Camera_Mount", "C-CS adapter ring"); add("thread", P + "Lens_Body", P + "Camera_CSC", "C mount"); add("thread", P + "LensHood", P + "Lens_Body", "30.5 mm filter thread")
for i in "12": scr("Scr_PSC_ConvBox_" + i, P + "ConvBox_Base", P + "Bracket", "ISO 7380 - M2.5 x 8 - A2-70")
add("bought", P + "ConvBox_Lid", P + "ConvBox_Base", "the box's own lid screws (not drawn)"); add("bonded", P + "Converter", P + "ConvBox_Base", "thermal pad")
add("clamped", P + "QD_Camera_Socket", P + "ConvBox_Base", "panel socket, wires soldered to the converter"); add("fitted", P + "QD_Camera_Plug", P + "QD_Camera_Socket", "M8 snap-in, pulls off"); add("clamped", P + "Cbl_24V_Cam", P + "QD_Camera_Plug"); add("clamped", P + "Cbl_24V_Cam", P + "QD_Joint_Plug")
add("fitted", P + "QD_Joint_Plug", P + "QD_Joint_Socket", "M8 snap-in, goes together and pulls apart with the cage"); add("clamped", P + "Cbl_24V", P + "QD_Joint_Socket"); add("clamped", P + "Cbl_24V", "Tube_JunctionBox"); add("clamped", P + "Cbl_24V", "Housing_Bulkhead", "through a 6 mm hole, sealed")
add("seated", P + "Joint_Block", "Housing_Shell", "over the 12.2 mm hole of the lead, sealed")
for i in "12":
    scr("Scr_PSC_Joint_Block_" + i, "Housing_Shell", P + "Joint_Block", "ISO 4762 - M4 x 8 - A2-70, from inside the housing"); scr("Scr_PSC_Joint_Holder_" + i, P + "Joint_Holder", "Tube_RearFlange_L", "ISO 4762 - M3 x 14 - A2-70")
add("seated", P + "Joint_Holder", "Tube_RearFlange_L"); add("fitted", P + "Joint_Bush", P + "Joint_Holder", "rubber bush"); add("fitted", P + "QD_Joint_Plug", P + "Joint_Bush", "held with 0.5 mm of give"); add("fitted", P + "QD_Joint_Socket", P + "Joint_Block", "screwed into the front of the block")
add("bonded", P + "Relief_Base", "Tube_L", "3M VHB tape"); add("clamped", P + "Relief_Sleeve", P + "Relief_Base", "rubber sleeve"); add("clamped", P + "Cbl_24V_Cam", P + "Relief_Sleeve", "a pull on the cable ends here")
for i in "12": scr("Scr_PSC_Relief_" + i, P + "Relief_Cap", P + "Relief_Base", "ISO 4762 - M3 x 10 - A2-70")
add("clamped", P + "Relief_Cap", P + "Relief_Sleeve"); add("bonded", P + "Relief_Boot", P + "QD_Camera_Plug", "moulded on"); add("fitted", P + "Cbl_24V_Cam", P + "Relief_Boot"); add("bonded", P + "Relief_Ribbon", P + "Pi_CaseLid", "adhesive foam pad, 0.7 mm"); add("clamped", P + "Cbl_Ribbon", P + "Relief_Ribbon", "held flat")
for i in "123": add("bonded", P + "CableClip_" + i, "Tube_L", "adhesive pad"); add("clamped", P + "Cbl_24V_Cam", P + "CableClip_" + i)
add("clamped", P + "Cbl_5V", P + "Converter", "soldered"); add("clamped", P + "Cbl_5V", P + "Cbl_5V_Plug", "moulded on"); add("fitted", P + "Cbl_5V_Plug", P + "Pi_Ports", "USB-C plug in its socket")
add("fitted", P + "Cbl_Ribbon", P + "Camera_Connector", "in its latch"); add("fitted", P + "Cbl_Ribbon", P + "Pi_Ports", "in the CAM connector's latch")
seen = set(); res = []
for r in out:
    k = tuple(r)
    if r[0] == "seated" and r[1] == P + "Pi_Board" and k in seen: continue
    seen.add(k); res.append(r)
inst = lambda n: [n] if n in C else [n + s for s in ("_L", "_R") if n + s in C]
if len(sys.argv) > 3:                                         # a part with one copy held to a pair of parts: name the copy it touches
    GAP = {(g["part"], g["held to"]): float(g["gap in the model (mm)"]) for g in csv.DictReader(open(sys.argv[3], encoding="utf-8"))}; n = 0
    for r in res:
        for i, one in ((2, r[1]), (1, r[2])):
            a, b = inst(one), inst(r[i])
            if len(a) == 1 and len(b) == 2 and r[i] not in C:
                v = [GAP.get((a[0], x) if i == 2 else (x, a[0]), 99) for x in b]
                if min(v) < 5 < max(v): r[i] = b[v.index(min(v))]; n += 1
    print("one side named in", n, "rows")
miss = [r for r in res if not inst(r[1]) or not inst(r[2])]; print("carried", len(J) - old, "left out", old, "added", len(res) - len(J) + old, "total", len(res), "| names not in the model:", miss)
par = {n: n for n in C}
def f(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for r in res:
    a, b = inst(r[1]), inst(r[2])
    if r[3].startswith("OPEN"): continue
    for x, y in (zip(a, b) if len(a) == len(b) == 2 else [(x, y) for x in a for y in b]): par[f(x)] = f(y)
ACC = lambda n: (n.startswith(("Chair_", "Power_", "LightPath")) or "Observing_Chair" in C[n]["parents"] or "Power_Station" in C[n]["parents"])
main = f("Fork_CrossBeam"); print("not tied in:", sorted(n for n in C if not ACC(n) and f(n) != main)); print("accessories left out:", sum(map(ACC, C)))
with open(sys.argv[2], "w", encoding="utf-8", newline="") as fh:
    fh.write("kind,part,held to,how\n")
    for r in res: fh.write(r[0] + "," + ",".join('"' + v.replace('"', '""') + '"' for v in r[1:]) + "\n")
