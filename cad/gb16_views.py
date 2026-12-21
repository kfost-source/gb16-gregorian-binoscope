"""
gb16_views.py -- colour the parts of the exported FreeCAD documents and save a set of pictures.
Needs the FreeCAD window (it sets view properties), so run it with freecad.exe, not freecadcmd:

    freecad.exe cad/gb16_views.py

It opens cad/out/GB16_TubeAssembly_rev<REV>.FCStd (the tube assembly in its own frame, with the light path) and
cad/out/GB16_rev<REV>.FCStd (the whole instrument), applies the colours in the manifest, writes PNG files to
cad/out/views, saves both documents and closes FreeCAD again.
"""
import json
import os
import traceback

import FreeCAD as App
import FreeCADGui as Gui

HERE = os.path.dirname(os.path.abspath(__file__))
REV = "M"
OUT = os.path.join(HERE, "out")
VIEWS = os.path.join(OUT, "views")
os.makedirs(VIEWS, exist_ok=True)
LOG = open(os.path.join(OUT, f"views_rev{REV}.txt"), "w")


def log(*a):
    LOG.write(" ".join(str(x) for x in a) + "\n")
    LOG.flush()


def camera(view, d, up=(0, 1, 0)):
    d = App.Vector(*d)
    d.normalize()
    u = App.Vector(*up)
    r = d.cross(u)
    r.normalize()
    u = r.cross(d)
    m = App.Matrix()
    m.A11, m.A21, m.A31 = r.x, r.y, r.z
    m.A12, m.A22, m.A32 = u.x, u.y, u.z
    m.A13, m.A23, m.A33 = -d.x, -d.y, -d.z
    view.setCameraType("Orthographic")
    view.setCameraOrientation(App.Rotation(m))


def colour(doc, man):
    objs = [o for o in doc.Objects if o.isDerivedFrom("Part::Feature")]
    for o in objs:
        m = man.get(o.Name, {})
        vo = o.ViewObject
        beam = o.Name.startswith("Beam_")
        try:
            vo.ShapeColor = (1.0, 0.85, 0.2) if beam else tuple(m.get("color", (0.7, 0.7, 0.7)))
            vo.LineWidth = 1.0
            vo.LineColor = (0.15, 0.15, 0.15)
            vo.Transparency = 75 if beam else (80 if m.get("kind") == "context" else (25 if m.get("mat") == "glass" else 0))
        except Exception:
            pass
    return objs


def shoot(doc, objs, shots, up):
    view = Gui.getDocument(doc.Name).ActiveView
    for name, sel, d in shots:
        n = 0
        for o in objs:
            vis = bool(sel(o))
            o.ViewObject.Visibility = vis
            n += vis
        camera(view, d, up)
        view.fitAll()
        Gui.updateGui()
        p = os.path.join(VIEWS, f"{name}.png")
        view.saveImage(p, 1800, 1200, "White")
        log("saved", name, n, "objects", os.path.exists(p))


def main():
    man = {m["name"]: m for m in json.load(open(os.path.join(OUT, f"manifest_rev{REV}.json")))["parts"]}
    asm = lambda o: man.get(o.Name, {}).get("asm", "")
    rig = lambda o: man.get(o.Name, {}).get("group", "")
    N = lambda o: o.Name
    FOLD = ("Bridge", "IPD_Slide", "M3_Stage", "Carriage")
    JOINT = ("Scr_BridgeJoint", "Wsh_Scr_BridgeJoint", "Ins_Scr_BridgeJoint", "Dowel_BridgeJoint")
    fold = lambda o: asm(o) in FOLD and N(o) != "Bridge_Box" and not N(o).startswith(JOINT)
    carL = lambda o: rig(o) in ("carL", "focL")

    # ---- the tube assembly in its own frame
    doc = App.openDocument(os.path.join(OUT, f"GB16_TubeAssembly_rev{REV}.FCStd"))
    objs = colour(doc, man)
    shots = [
        ("01_fold_module_rear", fold, (0.42, -0.38, 0.82)),
        ("02_fold_module_rear_face", fold, (0.0, 0.0, 1.0)),
        ("03_slide_without_carriage_plates",
         lambda o: fold(o) and not N(o).startswith(("IPD_CarriagePlate", "Scr_GuideBlock", "Scr_Body", "Dowel_Body", "M5_AdjCap", "Nut_M5_Adj", "IPD_StopPin", "IPD_Pointer")),
         (0.25, -0.25, 0.93)),
        ("04_fold_module_from_inside", lambda o: fold(o) and N(o) != "Optics_BackPlate" and not N(o).startswith(("Scr_BackPlate", "Dowel_BackPlate")),
         (-0.30, -0.42, -0.86)),
        ("05_drive_from_below", lambda o: fold(o) and not N(o).startswith(("M3_", "Scr_BackPlate", "Wsh_M3", "Dowel_BackPlate")), (0.15, 0.85, -0.50)),
        ("06_left_carriage_light_path", lambda o: (carL(o) or (asm(o) == "M3_Stage" and N(o).endswith("_L")) or (N(o).startswith("Beam_") and N(o).endswith("_L")))
         and N(o) not in ("Carriage_Body_L", "IPD_Shutter_L") and not N(o).startswith(("Eyepiece_Body", "Scr_Shutter")), (-0.92, -0.25, 0.30)),
        ("07_left_carriage_body", lambda o: carL(o) and not N(o).startswith("Eyepiece_Body"), (-0.80, -0.35, 0.48)),
        ("08_m3_stage", lambda o: (asm(o) == "M3_Stage" and N(o).endswith("_L")) or N(o) == "Optics_BackPlate", (-0.55, -0.40, 0.73)),
        ("09_m2_assembly", lambda o: asm(o) == "M2_Assembly" and N(o).endswith("_L") and not N(o).startswith(("M2_Shroud",)), (0.45, -0.50, -0.74)),
        ("10_m1_cell_from_front", lambda o: (asm(o) == "M1_Cell" and N(o).endswith("_L") and N(o) != "M1_Mirror_L") or N(o) == "Housing_Bulkhead", (-0.35, -0.45, -0.82)),
        ("11_m1_cell_from_rear", lambda o: asm(o) == "M1_Cell" and N(o).endswith("_L"), (0.40, -0.35, 0.85)),
        ("12_bridge_joint", lambda o: N(o) in ("Bridge_Box", "Housing_Bulkhead") or N(o).startswith(JOINT + ("Cell_Knob", "Cell_LockRing", "Scr_CellKnob")), (0.40, -0.45, 0.80)),
        ("13_bridge_joint_end", lambda o: N(o) in ("Bridge_Box", "Housing_Bulkhead") or N(o).startswith(JOINT) or
         (N(o).startswith(("Cell_Knob", "Cell_LockRing")) and N(o).endswith("_L")), (-0.75, -0.30, 0.59)),
        ("14_rear_of_housing", lambda o: N(o).startswith(("Housing_Bulkhead", "Housing_TrimRear", "Scr_Bulkhead", "Fan_", "Scr_Fan", "Cell_Knob", "Cell_LockRing",
                                                          "Cell_ThrustWasher", "Scr_EdgePost", "Scr_CellKnob")) or asm(o) in FOLD, (0.35, -0.40, 0.85)),
        ("15_trunnion_and_handle", lambda o: N(o).endswith("_L") and N(o).startswith(("Trunnion", "Scr_Trunnion", "Wsh_Scr_Trunnion", "Lift_Handle", "Scr_Handle")),
         (-0.55, -0.50, 0.67)),
        ("16_front_end", lambda o: N(o).startswith(("Front_Bridge", "Tube_FrontRing", "Scr_FrontBridge", "Spider_", "M2_")) and not N(o).startswith("M2_Shroud"),
         (0.40, -0.45, -0.80)),
        ("17_structure", lambda o: asm(o) in ("Housing", "Tube", "Front_Bridge", "Handles", "Trunnions", "Fans", "Bridge") and not N(o).startswith("Housing_VentMesh"),
         (0.55, -0.45, 0.70)),
        ("18_tube_assembly", lambda o: not N(o).startswith("Beam_"), (0.55, -0.45, 0.70)),
        ("19_eyepiece_and_focuser", lambda o: N(o).endswith("_L") and N(o).startswith(("Eyepiece_", "Focuser_", "Scr_Focuser")), (-0.80, -0.35, 0.48)),
        ("43_tube_wiring_rear", lambda o: asm(o) == "Tube_Wiring" and not N(o).startswith(("Cbl_Heater_Vane", "Cbl_Heater_M2", "M2_Heater", "Tube_MirrorSensor")) or N(o).startswith(("Housing_Bulkhead", "Fan_Frame", "Bridge_Box", "Optics_BackPlate", "Cell_Knob",
                                                                                      "Cell_LockRing", "Trunnion_Flange_L", "Trunnion_Shaft_L")), (0.20, -0.35, 0.92)),
        ("44_tube_wiring_inside", lambda o: asm(o) == "Tube_Wiring" and not N(o).endswith("_R") or N(o) in ("Housing_Bulkhead", "Trunnion_Flange_L", "Trunnion_Shaft_L", "Trunnion_Saddle_L",
                                                                                 "M1_Mirror_L", "M2_Mirror_L", "M2_CellBack_L", "M2_Hub_L", "Fan_Frame_1_L",
                                                                                 "Fan_Frame_2_L") or N(o).startswith("Spider_Vane") and N(o).endswith("_L"),
         (-0.62, 0.45, -0.64)),
        # rev J
        ("48_fine_stage_right", lambda o: N(o).startswith(("Stage_", "Scr_Stage", "IPD_CarriagePlate_R", "IPD_GuideBlock")) and not N(o).endswith("_L"),
         (0.30, -0.35, -0.89)),
        ("49_m1_cell_base_and_jet_plate", lambda o: (N(o).startswith(("Cell_Base", "JetPlate", "Scr_CellBase", "Wsh_Scr_CellBase", "Scr_JetPlate", "Cell_Yoke",
                                                                      "Cell_Spring", "Cell_GuideBush", "Cell_GuidePin")) and N(o).endswith("_L")), (-0.35, -0.45, -0.82)),
        ("50_tuned_mass_dampers", lambda o: N(o).startswith(("TMD_", "Scr_TMD", "Housing_Bulkhead", "Front_Bridge", "Bridge_Box")), (0.55, -0.45, 0.70)),
    ]
    shoot(doc, objs, shots, (0, 1, 0))
    for o in objs:
        o.ViewObject.Visibility = not o.Name.startswith("Beam_")
    doc.save()
    App.closeDocument(doc.Name)

    # ---- the whole instrument in the floor frame
    doc = App.openDocument(os.path.join(OUT, f"GB16_rev{REV}.FCStd"))
    objs = colour(doc, man)
    shots = [
        ("20_instrument", lambda o: True, (0.62, 0.68, -0.40)),
        ("21_instrument_rear", lambda o: True, (-0.45, -0.80, -0.40)),
        ("22_fork", lambda o: asm(o) in ("Fork", "Azimuth"), (0.55, -0.72, -0.42)),
        ("23_azimuth_bearing", lambda o: N(o).startswith(("Az_FixedBase", "Az_Bearing", "Scr_AzOuter", "Scr_AzInner", "Pier_TopFlange", "Scr_PierFlange", "Wsh_Scr_PierFlange",
                                                         "Dowel_AzBase")), (0.45, -0.55, -0.70)),
        ("24_bearing_head", lambda o: N(o).startswith(("Fork_Arm_L", "Fork_BearingCap_L", "Alt_Bearing_L", "Scr_BearingCap_L", "Trunnion_Shaft_L", "Trunnion_Flange_L",
                                                       "Scr_Trunnion", "Alt_Seal_L", "Scr_ArmToBeam_L", "Wsh_Scr_ArmToBeam_L", "Dowel_ArmToBeam_L")) and "_R" not in N(o),
         (-0.85, -0.45, -0.28)),
        ("25_pier_and_base", lambda o: asm(o) in ("Pier", "Base"), (0.50, -0.70, -0.50)),
        ("26_leg_joint", lambda o: N(o).startswith(("Base_Hub", "Base_Leg_2", "Scr_Leg_2", "Wsh_Scr_Leg_2", "Base_LevellingFoot", "Base_Caster", "Scr_Caster_2",
                                                    "Base_LegEndCap_2", "Scr_LegEndCap_2", "Scr_ColumnLock")) and not N(o).endswith(("_1", "_3")), (0.20, -0.85, -0.50)),
    ]
    ALTD = ("Alt_Drive", "Alt_Encoder")
    COVER = ("Alt_DriveCover", "Scr_AltDriveCover", "Az_DriveCover", "Scr_AzDriveCover")
    altR = lambda o: asm(o) == "Alt_Drive" or N(o) in ("Fork_Arm_R", "Fork_BearingCap_R", "Alt_Bearing_R", "Trunnion_Shaft_R")
    azd = lambda o: asm(o) == "Az_Drive" or N(o).startswith(("Pier_TopFlange", "Scr_PierFlange", "Wsh_Scr_PierFlange", "Dowel_AzBase"))
    shots += [
        ("27_altitude_drive", altR, (0.80, 0.42, -0.42)),
        ("28_altitude_drive_open", lambda o: altR(o) and not N(o).startswith(COVER), (0.80, 0.42, -0.42)),
        ("29_altitude_drive_face", lambda o: altR(o) and not N(o).startswith(COVER + ("Alt_ClutchKnob", "Alt_SlowMotion")), (1.0, 0.0, 0.0)),
        ("30_altitude_clutch", lambda o: asm(o) == "Alt_Drive" and rig(o) in ("fixed", "fixedL") or N(o) in ("Alt_Drive_Worm", "Trunnion_Shaft_R"), (0.25, 0.85, -0.45)),
        ("31_altitude_encoder", lambda o: asm(o) == "Alt_Encoder" and N(o) != "Alt_BearingCover_L" or N(o) in ("Trunnion_Shaft_L", "Alt_Bearing_L", "Fork_Arm_L",
                                                                                                            "Fork_BearingCap_L"), (-0.80, 0.42, -0.42)),
        ("32_azimuth_drive", lambda o: azd(o) or N(o).startswith(("Az_FixedBase", "Az_Bearing_Outer", "Az_Enc", "Az_Standpipe", "Az_CablePot", "Az_SlipRing", "Az_Junction", "Pwr_Inlet")), (0.40, 0.72, -0.56)),
        ("33_azimuth_drive_open", lambda o: (azd(o) or N(o).startswith("Az_FixedBase")) and not N(o).startswith(COVER), (0.40, 0.72, -0.56)),
        ("34_azimuth_drive_gear", lambda o: azd(o) and not N(o).startswith(COVER + ("Az_Clutch",)), (0.30, 0.55, -0.78)),
        ("35_azimuth_clutch", lambda o: asm(o) == "Az_Drive" and rig(o) == "az" or N(o) in ("Az_Drive_Worm", "Az_Bearing_Inner"), (0.75, -0.50, -0.43)),
        ("36_mount_drives", lambda o: rig(o) in ("az", "base") or asm(o) in ALTD, (-0.55, 0.70, -0.45)),
    ]
    LEG2 = ("Base_Leg_2", "Base_CasterPad_2", "Base_Caster_Plate_2", "Base_Caster_Fork_2", "Base_Caster_Wheel_2", "Scr_Caster_2_", "Wsh_Scr_Caster_2_", "Base_LegEndCap_2",
            "Scr_LegEndCap_2_", "Base_LevellingFoot_Rod_2", "Base_LevellingFoot_Pad_2", "Base_LevellingFoot_Sole_2", "Base_LevellingFoot_Nut_2", "Base_LevellingFoot_Knob_2")
    shots += [
        ("37_azimuth_axis", lambda o: (asm(o) == "Az_Axis" and not N(o).startswith(("Az_Hatch", "Scr_AzHatch"))) or N(o) in ("Pier_TopFlange", "Cbl_SlipRing_Pier",
                                                                                                                         "Cbl_PowerInlet"), (0.40, 0.72, -0.56)),
        ("38_azimuth_encoder_and_slip_ring", lambda o: N(o).startswith(("Az_Enc", "Scr_Az_Enc", "Dowel_Az_Enc", "Scr_AzEnc", "Az_HubShim", "Az_SlipRing", "Scr_AzSlipRing",
                                                                        "Az_Standpipe")), (0.45, 0.60, -0.66)),
        ("39_controller_under_beam", lambda o: asm(o) == "Controller" or N(o) in ("Fork_CrossBeam", "Az_RotatingHousing", "Az_Hatch"), (-0.35, -0.70, 0.62)),
        ("40_controller_open", lambda o: asm(o) == "Controller" and not N(o).startswith(("Ctl_Lid", "Scr_CtlLid", "Ctl_Gasket")), (-0.25, -0.40, 0.88)),
        ("41_cable_route", lambda o: asm(o) in ("Cables", "Az_Axis", "Controller") or N(o).startswith(("Alt_Enc", "Alt_Drive_Motor", "Az_Drive_Motor", "Pier_TopFlange",
                                                                                                      "Alt_BearingCover_L", "Alt_DrivePlate")), (-0.45, -0.70, -0.55)),
        ("42_caster_and_foot", lambda o: N(o).startswith(LEG2), (0.30, -0.90, -0.30)),
        ("45_tube_lead_at_the_altitude_axis", lambda o: N(o).startswith(("Alt_Enc", "Scr_Alt_Enc", "Dowel_Alt_Enc", "Trunnion_Shaft_L", "Trunnion_Flange_L", "Cbl_Tube_Tail",
                                                                         "Cbl_Tube_Twist", "Tube_Conn", "Alt_Bearing_L", "Trunnion_Saddle_L")),
         (-0.62, 0.62, -0.48)),
        ("46_encoder_cup", lambda o: N(o).startswith(("Alt_BearingCover_L", "Scr_AltCover_L", "Scr_AltCupTail", "Fork_Arm_L", "Fork_BearingCap_L", "Cbl_Tube_Tail",
                                                      "Cbl_AltEncoder", "Tube_Conn")), (0.80, 0.42, -0.42)),
        ("51_altitude_hard_stop", lambda o: N(o).startswith(("Trunnion_StopDog", "Scr_TrunnionStopDog", "Fork_AltStop", "Scr_AltStop", "Fork_DockAnvil", "Scr_DockAnvil", "Sw_AnvilPresent", "Fork_StopGuard", "Trunnion_Flange_L",
                                                             "Fork_Arm_L")), (-0.85, -0.45, -0.28)),
        ("52_azimuth_guard_deck", lambda o: N(o).startswith(("Az_GuardDeck", "Scr_AzGuardDeck", "Az_FixedBase", "Az_DriveCover", "Az_SlowMotion", "Pier_TopFlange")),
         (0.45, -0.55, -0.70)),
        ("53_caster_outrigger_and_foot", lambda o: N(o).startswith(("Base_Leg_1", "Base_CasterPad_1", "Base_Caster_", "Scr_Caster", "Base_LevellingFoot_")) and
         not any(N(o).endswith(f"_{k}") for k in (2, 3)), (0.50, -0.70, -0.50)),
        ("47_supply_on_the_pier", lambda o: asm(o) in ("Supply", "Pier", "Base") or N(o) in ("Pier_TopFlange", "Pwr_Inlet", "Az_FixedBase", "Az_DriveCover"),
         (-0.72, 0.55, -0.42)),
    ]
    shoot(doc, objs, shots, (0, 0, 1))
    for o in objs:
        o.ViewObject.Visibility = True
    view = Gui.getDocument(doc.Name).ActiveView
    camera(view, (0.62, 0.68, -0.40), (0, 0, 1))
    view.fitAll()
    doc.save()
    log("documents saved with colours")


try:
    main()
except Exception:
    log("ERROR\n" + traceback.format_exc())
LOG.close()
try:
    for d in list(App.listDocuments().values()):
        App.closeDocument(d.Name)
except Exception:
    pass
from PySide import QtCore
QtCore.QTimer.singleShot(500, lambda: Gui.getMainWindow().close())
