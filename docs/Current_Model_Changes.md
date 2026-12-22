# The current model: what changed after revision M

22 December 2026. The model pair in `model/` (`GB16_Binocular_Telescope.blend` and `.FCStd`) is revision M with six rounds
of detail and design changes made since. This note lists those changes, gives the new parts list and mass budget
(called **rev N** in the file names: rev M plus these changes), and says what the rest of the documents do not yet cover.
The other documents in `docs/` still describe revision M unless they point here.

## 1. What changed

| Round | Change | Effect on the design |
|---|---|---|
| 1 | Binocular finder in place of the red-dot finder, trunnions raised 4.3 mm | **Undone in round 6**: the telescope now has no finder |
| 2 | Removable rear cover (1.5 mm ASA, six captive hand knobs on posts in the bulkhead); matching carbon inlays on both fork arms; NEMA 23 motors drawn in detail; front tuned-mass dampers moved behind the front bridge; push-pull 24-contact quick-disconnect on the altitude axis (`Alt_QD_*`) | +1.0 kg cover, +1.0 kg inlays; the cover made the tube tail-heavy (fixed in round 3) |
| 3 | Twist-lock helical focusers; eyepiece tray on the pier with paired seats for the 40, 32, 19, 13 and 10 mm eyepieces (the 24 mm pair is in the focusers); observing chair and 2,048 Wh power station as separate accessories with a 4.5 m mains lead; rounded exposed edges, rubber bumpers on the leg ends; two steel balance bars behind the front bridge (0.48 kg top, 0.33 kg bottom) | The tray eyepieces are now drawn and weighed (2.2 kg) |
| 4 | Controller board in the "Remote Slew" box built from the routed KiCad board, with its plug-in modules, terminal plugs and harness; weather probe in a 76 mm louvred radiation shield | +0.4 kg |
| 5 | Rubber dust caps on the ten tray eyepieces; two-piece black ABS dew hood over the tray (`Pier_DewHood_A/B`), open on the column side so the lowering pier top clears it (1.55 mm closest); in Blender, a night field with the levelling feet set to a 3.2° rough slope | +0.4 kg |
| 6 | **Finder removed** (all 97 parts); trunnions moved back down 4.3 mm to y = 11.1 mm; the finder's six screw holes in the top of the housing filled; tube lead and its bulkhead hole moved with the axis | −1.63 kg; see section 3 |

The scripts for each round are in `scripts/realism_upgrade/` (round 6: `round6_finder_removal/`). The model pairs from before each round
are not in this repository.

### Finder

There is no finder on the telescope. The go-to is aligned by asking the observer which group of stars is in view, then
refining with stars in the main eyepiece (in development, not published here yet). That process is designed, programmed and tested in
simulation only; it is not yet compiled for the controllers. No hardware part replaces the finder. Label L18 (the finder's
Sun warning) and the red-dot rivet nuts are gone with it.

## 2. Parts list

| File | What it is |
|---|---|
| `cad/out/BOM_revN.csv` | the instrument: 602 lines from the model plus 26 lines with no solid (carried over from rev M), same columns as `BOM_revM.csv` |
| `cad/out/BOM_Accessories_revN.csv` | observing chair (18.4 kg) and portable power station (22.4 kg) |
| `cad/out/Fasteners_totals_revN.csv` | 1,001 fasteners of 105 kinds (rev M: 986 of 103) |
| `cad/out/Mass_Budget_revN.csv` | mass by assembly, rev M model against the current model |

The parts list is built from the masses and properties of the parts in `model/GB16_Binocular_Telescope.FCStd` by
`scripts/realism_upgrade/round6_finder_removal/bom.py`, grouped the same way as the rev M generator. Parts drawn in detail
inside a bought unit (motor stator and end bells, controller modules, the eyepieces in the tray) are listed under that unit.
The fastener schedule with clearance holes and torques (`Fasteners_revM.csv`) and the joints list were not regenerated;
the new fasteners are the weather-shield, hub-cover, balance-bar and knob-extension screws, plus four M4 screws for the
dew-hood handles that are not drawn.

New bought items to buy (they are in `BOM_revN.csv`): rear-cover hand knobs and studs, 24-contact push-pull connector
pair with gland, eyepiece dust caps (two each of five sizes), worm-drive clamp rings for the column gaiter, weather-probe
radiation shield, hand-controller coiled lead, hook-and-loop ties for the mains lead. Made parts: rear cover, balance bars,
dew hood (two mouldings, two trims, two handles), hub cover, caster wheel rims and leg bumpers as drawn.

## 3. Mass and balance

From the drawn parts (volume × density, or the catalogue mass of a bought part):

| Group | Rev M model | Current model | Change |
|---|---|---|---|
| Tube with trunnions and the tube side of the altitude drive | 96.9 kg | 98.7 kg | +1.8 kg |
| Azimuth head: fork, azimuth bearing and drive, controller | 57.6 kg | 59.0 kg | +1.4 kg |
| Pier, base, casters, feet, supply | 94.7 kg | 100.9 kg | +6.2 kg |
| **Complete instrument** | **249.2 kg** (249.8 kg with the 0.67 kg allowance for parts not drawn) | **258.6 kg** | **+9.4 kg** |
| Accessories (not in the total) | – | chair 18.4 kg, power station 22.4 kg | |

Where the 9.4 kg comes from:

| Cause | kg |
|---|---|
| Eyepieces stored in the pier tray, now drawn and weighed; dust caps; dew hood | +2.6 |
| Rear cover with posts, knobs and trim; balance bars | +2.1 |
| Levelling feet: swivel pads and soles drawn at full size (947 g and 169 g each, against 380 g and 30 g estimated in rev M) | +2.1 |
| Casters (wheel rims drawn), caster-pad welds, leg bumpers, hub cover | +1.2 |
| Fork carbon inlays | +1.0 |
| Controller box contents, harness, weather-probe shield | +0.4 |
| Cables and leads (mains lead, hand-controller coil, quick-disconnect) | +0.3 |
| Red-dot finder removed (nothing added in its place) | −0.2 |
| Other small parts | −0.1 |

**The complete instrument is now 8.6 kg over the 250 kg limit of REQ-PD-007** (rev M met it by 0.16 kg). Some of the
increase is better accounting rather than new hardware (the tray eyepieces and the full-size foot pads were in rev M
only as estimates or not at all), but the requirement is now not met. Nothing has been changed to recover the mass;
the largest single options are the foot pads (aluminium pads would save about 1.8 kg) and carrying the six tray
eyepieces separately (2.2 kg). This is a decision for the owner.

**Balance.** Without the finder the trunnions are back at y = 11.1 mm, z = 240.7 mm in the tube frame (rev M position).
The tube's centre of gravity is 0.34 mm below and 0.21 mm behind the axis (towards the primaries): out of balance **0.36 N·m**, against 0.57 N·m
with the binocular finder and 0.22 N·m in rev M. The balance bars were not changed. With the finder removed and the axis left
4.3 mm high, it would have been 4.0 N·m.

## 4. Checks run on the current model (round 6)

- Tube against the mount from −5° to 95° altitude in 5° steps: no contacts other than the two altitude seals that touch the
  trunnion flanges by design (the same as before).
- Every changed part against the rest of the tube: no new overlaps (screws into the trunnion saddles overlap their tapped
  holes by the same amounts as in rev M; the tube lead meets the twist lead at their joint, as before).
- The FreeCAD and Blender models hold the same 2,101 parts (Blender has 2,104 meshes: three helper objects) in the same
  positions; the night field exists only in Blender, and the FreeCAD levelling feet are at their flat-floor setting.

## 5. Not yet updated

- The rev M generator (`cad/gb16_run.py`), its outputs in `cad/out/` other than the rev N files above, the drawings in
  `drawings/`, `design/mass_properties.json`: they still show rev M with the red-dot finder. `scripts/run.ps1 -Build` would overwrite the finished model with plain rev M.
- The fastener schedule with holes and torques for the new screws, and the joints list.
- The verification records in `dvp/` (scorecard, claim ledger, hazard log). The mass requirement REQ-PD-007 should be
  re-scored as failed at 258.6 kg; the risk assessment needs an entry for star alignment, because the tube slews while
  the observer's eye is at the eyepiece; label L18 and hazard H03's finder cap no longer apply.
- Drive sizing and the gust and tip-over checks were not re-run for the new masses (+9.4 kg, mostly low on the base,
  which helps tip-over; +1.8 kg on the tube, inertia about 2 % higher).
- The dampers behind the front bridge need re-tuning for their new position (round 2).
- `electronics/out/GB16_Controller_P1_board.json` does not match the routed board in `electronics/kicad/` (use the KiCad file).
