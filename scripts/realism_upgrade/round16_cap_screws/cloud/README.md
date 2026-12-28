# Trapped bearing cap screws: result from the cloud (28 December 2026)

**Calculated from the 3D model only. Nothing here has been built or tested.** Model: public repository, commit 22a4815 (same parts as 0be5be4).
Nothing was published and no working model was changed. Picture: `bearing_cap_fix.png`.

## Answer
1. **Leave out `Scr_AltDrivePlate_1` and `_2` for good.** The plate holds with the other 7 screws.
2. **Also cut off the two upper prongs of `Alt_DrivePlate`** (everything above the altitude axis, Z > 1500 in the world). Without the two screws the prongs hold nothing, but they stand in the way of the right cap:

| Right cap, tube level, drive cover off | Best clearance along the way out |
|---|---|
| two screws out, prongs left on | 0.3 mm (0.4 mm: no path), top tipped out about 16 deg |
| two screws out, prongs cut off | 3 mm (4 mm: no path), top tipped out 7 deg |

Point 2 is new, not in your proposal. If it is not wanted, point 1 alone works on paper, but a 1.8 kg painted cap will scrape.

## Changes for the working models
- Delete `Scr_AltDrivePlate_1`, `_2`: fastener list 5 -> 3 pieces M5 x 16, two joints and two thread joints fewer, 2,221 parts, -8.8 g.
- `Alt_DrivePlate` -> `parts/Alt_DrivePlate_new.brep/.step`: -169 g (the two counterbored holes go with the prongs). Break the new edges 0.5.
- `Fork_BearingCap_R` -> `parts/Fork_BearingCap_R_new.brep/.step`: the two tapped holes dia 4.2 filled, +1 g.
- Frame of both: AZ_Axis, placement zero, like the shapes in the .FCStd (altitude axis at Y 330, Z 710).
- Right-hand mass -177 g in all, all on the fork, so tube balance is unchanged. The note of `Alt_DrivePlate` ("slot opens it upward") needs new wording.
- Docs that name "the two drive-plate screws in the right cap" as a lift-out step: `Drives_and_Clutches.md` section 4, `Engineering_Summary.md` section 7, `cad/gb16_run.py` and `gb16_drives.py`.
- Side effect: above the axis the drive cover's lower edge has a 0.5 mm slit to the arm and cap with no plate behind it. A thin foam strip closes it if wanted. The bearing is still held 2 mm behind the plate in its lower half.

## Options compared
| Option | Verdict |
|---|---|
| Shorter screws | no: 9.4 mm free behind the heads, but no key can reach them |
| Access holes through hub flange, clutch rings and wheel | no: holes through both friction faces and the worm wheel, and the wheel must be turned to line up |
| Take the hub off first | no: sets the bearing preload, workshop job |
| Two screws out, prongs stay | holds, but 0.3 mm clearance for the cap |
| **Two screws out, prongs off** | **recommended** |

## Strength (scripts/fe.py, second-order tetrahedra, linear)
Plate held only at the screws; support from the arm behind it is not counted, which is on the safe side. Weight of motor and block included in the worm cases.

| Load | Worm block moves, 9 screws | 7 screws, prongs off | Stress, 7 screws |
|---|---|---|---|
| clutch at the top of its window, 36.2 N.m, worm force + / - | 4.64 / 4.97 um | 4.66 / 5.00 um | 5.0 / 4.5 MPa |
| no stop shim and 15 % grippier facing, 49 N.m, + / - | 6.27 / 6.75 um | 6.29 / 6.79 um | 6.7 / 6.2 MPa |
| 300 N pull outwards on the hand knob | 9.91 um | 9.92 um | 8.4 MPa |
| 300 N along the worm on the hand knob | 1.83 um | 1.83 um | 2.6 MPa |
| 600 N down on the motor | 6.00 um | 6.08 um | 6.7 MPa |

- Your 4.38 -> 4.40 um is confirmed by a separate program. 6061-T6 yields at about 240 MPa. (Stress = 99.95 % value.)
- Heaviest screw at 49 N.m: no. 6 (M6), 324 N sideways and 279 N along. Preload at 6.0 N.m is about 5,000 N (nut factor 0.2, assumed), 4,000 N after 20 % loss: at friction 0.12 it needs about 2,980 N, factor 1.3 for that screw alone. All seven together grip about 3,000 N
  against about 620 N of worm force: factor about 4.8. Largest pull along a screw is 396 N, a tenth of the preload.
- If the prongs stay on, a 200 N pull on one gives 33 MPa and 452 N on screw 5: also fine.
- **Lock stop and dropping tube do not load this plate.** The red lock and its dog are on the LEFT arm; the hard stops are screwed to the arms. The only way into the plate is through the clutch, which slips: 49 N.m is the most taken here, whatever the tube does.
- **Right cap without the plate behind it:** 2 x M10 8.8 at 30 N.m clamp with about 30 kN; the rough 480 N.m knock at about 80 mm radius is about 6 kN. Factor about 5. The two M5 never carried this load.
- Assumed: worm side forces 0.37 and 0.35 of the tooth force (yours), 0.37 agrees with 155/424 N in `drive_sizing_revM.txt`.

## Taking the caps off (for the manual)
Do this only with the tube level (0 to 2 deg) and its weight on the transfer cart. Each cap weighs 1.8 kg.
Turned up to 75 deg or more the caps would lift straight up, but the cart cannot hold the tube there.

**Right cap.** 1. Take off the clutch knob with its springs, washers, thrust bearing and shim (keep the shim), then the drive cover. The clutch is now free, so the tube must rest on the cart. 2. Undo the two M10 screws with a straight 8 mm key from above; they stay in the cap.
3. Lift the cap straight up 22 mm. 4. Tip its top 7 deg outwards while drawing it 6 mm out and 7 mm up. 5. Go on up and outwards, past the hub, until it is 76 mm above its seat and 31 mm out. 6. Draw it out over the worm wheel at 80 mm.
**Left cap.** 1. Unplug the tube lead; take off the encoder cup (6 x M5, 1 x M4), with the stator left in it. 2. Undo the two M10 screws. 3. Lift straight up 23 mm. 4. Tip the top 7 to 8 deg outwards, drawing it 7 mm out and 9 mm up. 5. Draw it straight out 25 mm, then up and out over the encoder ring.
**Refit** in reverse; the same path holds because it was checked with the screws in the cap. Right cap: put both 1.5 mm shims back first. M10 at 30 N.m.

Smallest clearances (exact solids, 0.5 mm / 0.5 deg steps, tube at 0, 1 and 2 deg, `scripts/verify.py`):
right 3.45 mm to the hub flange, 3.48 mm to the handle grip, 3.6 mm to the Lift Point label, 3.85 mm to the worm wheel. Left 3.1 mm to the handle grip, 3.9 mm to the label, 5.1 mm to the encoder ring.
Parts the cap touches anyway (bearing, seal, arm, shims, spring) are left out of these numbers; largest overlap with one of them 0.14 mm3 on the left bearing (faces modelled with no gap).

**Your path tipped the left cap towards the tube; this one tips it outwards.** Both can exist; this one was checked end to end.

## Tube lift-out with the new plate (scripts/lift.py)
Caps, encoder cup, drive cover, clutch knob set and docking anvil off; tube raised 260 mm in twelve steps with hub, wheel, bearings and seals on it: nothing in the way at 1 deg (park). At 0 deg only the worm teeth touch in the first 2 mm (37 mm3): park at 1 deg, as the checklist says.
Cables at the left axis were left out of this check.

## Drawings (`deliver_drawings/`)
- `GB16-MEC-126.pdf` encoder cup, `GB16-MEC-127.pdf` eyepiece tray. Tray status **HOLD**: 45.2 mm seats for the 40 mm pair are provisional.
- Frames against model: 7 of 7 and 6 of 6 OK. Second reading: 51 of 51 holes and 31 of 31 dimensions agree (`verify_126_127.json`).
- `changed_scripts/`: `sheets_revN.py` and `sheet_frames.py` have the two new sheets and nothing else changed. There is no FreeCAD here, so `add_126_127_oc.py` read the two parts with Open CASCADE. On the PC `fc_revN.py`, then `make_revN.py` should give the same sheets. The set is now 23 sheets, so
  "Sheet x of 21" changes on all others when it is made again. `verify_probe.py` was not extended; use `verify_126_127_oc.py`.
- To settle: spigot fit, anodise masking, material and the marked tolerances are `[REV N CHOICE]`. Four of the cup's eight M2.5 holes have no screw in the model.

## Not done
Left cap: the connector socket and its lead, which stay on the tube when the cup slides off, were left out of the path check; hold them down and out of the way.
Tilt about the vertical axis or shift along the plate for the caps, eyepiece figures in the documents (yours), any test on real parts.
Scripts use /root/work paths and the unzipped .FCStd in `fc/`; run order: parse, mk, cutplate, verify, lift; fe.py `9|7|cut` plate.step 8.
