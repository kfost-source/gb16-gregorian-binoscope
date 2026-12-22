# The current model: what changed after revision M

22 December 2026. The model pair in `model/` (`GB16_Binocular_Telescope.blend` and `.FCStd`) is revision M with six rounds
of detail and design changes made since, plus the plate-solving camera (round 7). This note lists those changes, gives the new parts list and mass budget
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
| 7 | **Plate-solving camera** on the outer side of the left front ring, aimed with the telescope (section 1.1); bottom balance bar and its two screws removed, top bar thinned from 18.8 to 11.8 mm | +0.58 kg camera package, −0.51 kg balance bars: tube +0.05 kg, now 0.10 N·m out of balance |

The scripts for each round are in `scripts/realism_upgrade/` (round 6: `round6_finder_removal/`; round 7: `round7_plate_solver/`). The model pairs from
before each round are not in this repository.

### 1.1 Plate-solving camera (round 7)

**The camera is in the model and the parts list; its software ([Sky_Camera.md](Sky_Camera.md)) has been tested in
simulation only, never with a real camera.** This is what it is for.

There is no finder for the eye. A small camera fixed to the tube is to photograph the sky where the telescope points. The
open-source solver ASTAP (G05 star database) is to match the stars and give the pointing, so the
observer does not have to find the object by hand. Those solutions are to feed the go-to's own pointing model
(`docs/Star_Alignment.md`). Asking the observer which group of stars is in view stays as the backup when the camera
cannot see enough sky.

| Item | Product | Mass |
|---|---|---|
| Camera | Raspberry Pi Global Shutter Camera (SC0926): Sony IMX296, 1456 × 1088, 3.45 µm, C/CS mount; open-source libcamera driver | 41 g |
| Lens | Computar M2514-MP2, 25 mm f/1.4 C mount, focus and iris lock screws; field 11.5° × 8.6°, 28.5″ per pixel | 71 g |
| Computer | Raspberry Pi 5, 4 GB, in the official case with fan | 112 g |
| Power | Pololu D36V50F5, 24 V to 5 V 5.5 A, in a Hammond 1551G box; 5 V lead 0.2 m to the Pi | 28 g |
| Bracket | one 6061 part, black anodised, two M5 × 20 screws into the front ring; 6 mm camera shelf with a gusset | 268 g |
| Small parts | screw-in rubber lens hood, camera ribbon, 24 V lead with three clips, M12 cable gland in the front plate, screws | 56 g |
| **Total** | | **0.58 kg** |

Why this camera: the ZWO ASI120MM Mini first proposed needs ZWO's closed camera library (libASICamera2); the Raspberry
Pi camera has an open driver, costs less and weighs less. Design points from the star-alignment work: the lens focus and
iris are locked and the camera sits on a 6 mm shelf (calculated tilt under its own weight under 10″, against the 30″ allowed
between 15° and 80° altitude); the ribbon and leads are clipped so nothing pulls on the camera; the hood is clear of the
field; the 5 V lead is short enough that the Pi 5's peak current drops under 0.1 V. The camera package was checked against
the fork from −5° to 95° altitude with no contact. Dimensions of the camera, case and box are from the makers' data sheets;
the hole pattern of the camera board (30 mm square, M2.5) and the inside layout of the case are assumed and should be
checked against the parts before the bracket is made.

Label L18 (the finder's Sun warning) and the red-dot rivet nuts are gone with the finder. The camera points at the sky
only through its own lens and needs no Sun warning beyond the telescope's own.

## 2. Parts list

| File | What it is |
|---|---|
| `cad/out/BOM_revN.csv` | the instrument: 617 lines from the model plus 26 lines with no solid (carried over from rev M), same columns as `BOM_revM.csv` |
| `cad/out/BOM_Accessories_revN.csv` | observing chair (18.4 kg) and portable power station (22.4 kg) |
| `cad/out/Fasteners_totals_revN.csv` | 1,011 fasteners of 108 kinds (rev M: 986 of 103) |
| `cad/out/Mass_Budget_revN.csv` | mass by assembly, rev M model against the current model, then the quoted weight and what it leaves out |

The parts list is built from the masses and properties of the parts in `model/GB16_Binocular_Telescope.FCStd` by
`scripts/realism_upgrade/round6_finder_removal/bom.py`, grouped the same way as the rev M generator. Parts drawn in detail
inside a bought unit (motor stator and end bells, controller modules, the eyepieces in the tray) are listed under that unit.
The fastener schedule with clearance holes and torques (`Fasteners_revM.csv`) and the joints list were not regenerated;
the new fasteners are the weather-shield, hub-cover, balance-bar, knob-extension and camera screws, plus four M4 screws for the
dew-hood handles, four M2.5 screws for the Raspberry Pi and two M3 screws for the converter box that are not drawn.

New bought items to buy (they are in `BOM_revN.csv`): rear-cover hand knobs and studs, 24-contact push-pull connector
pair with gland, eyepiece dust caps (two each of five sizes), worm-drive clamp rings for the column gaiter, weather-probe
radiation shield, hand-controller coiled lead, hook-and-loop ties for the mains lead, and the plate-solving camera package
(section 1.1). Made parts: rear cover, balance bars,
dew hood (two mouldings, two trims, two handles), hub cover, caster wheel rims and leg bumpers as drawn.

## 3. Mass and balance

**Quoted weight: 157.3 kg.** This is the telescope and the fork mount it rides on, including the plate-solving camera. As
the owner asked on 22 December 2026, it leaves out the base assembly, the observing chair, the power station and the
eyepieces:

| | kg |
|---|---|
| Tube with trunnions and the tube side of the altitude drive, with the camera | 98.77 |
| less the two eyepieces in the focusers | −0.51 |
| Azimuth head: fork, azimuth bearing and drive, controller | 59.00 |
| **Quoted weight** | **157.26** |
| *Left out:* base assembly (pier, eyepiece tray, base, casters, feet, supply) | 100.88 |
| *of which* the ten eyepieces and their dust caps in the tray | 2.29 |
| *Left out:* eyepieces in the focusers | 0.51 |
| *Left out:* observing chair | 18.36 |
| *Left out:* power station (battery) | 22.40 |
| Everything together | 299.41 |

All masses are from the drawn parts (volume × density, or the catalogue mass of a bought part). By assembly:

| Group | Rev M model | Current model | Change |
|---|---|---|---|
| Tube with trunnions and the tube side of the altitude drive | 96.9 kg | 98.8 kg | +1.9 kg |
| Azimuth head: fork, azimuth bearing and drive, controller | 57.6 kg | 59.0 kg | +1.4 kg |
| Pier, base, casters, feet, supply | 94.7 kg | 100.9 kg | +6.2 kg |
| Complete instrument with the base | 249.2 kg (249.8 kg with the 0.67 kg allowance for parts not drawn) | 258.6 kg | +9.5 kg |
| Accessories (not in the total) | – | chair 18.4 kg, power station 22.4 kg | |

Where the 9.5 kg comes from:

| Cause | kg |
|---|---|
| Eyepieces stored in the pier tray, now drawn and weighed; dust caps; dew hood | +2.6 |
| Rear cover with posts, knobs and trim; balance bars | +2.1 |
| Levelling feet: swivel pads and soles drawn at full size (947 g and 169 g each, against 380 g and 30 g estimated in rev M) | +2.1 |
| Casters (wheel rims drawn), caster-pad welds, leg bumpers, hub cover | +1.2 |
| Fork carbon inlays | +1.0 |
| Controller box contents, harness, weather-probe shield | +0.4 |
| Cables and leads (mains lead, hand-controller coil, quick-disconnect) | +0.3 |
| Red-dot finder removed | −0.2 |
| Plate-solving camera, less the balance bar it replaces | +0.1 |
| Other small parts | −0.1 |

**The 250 kg limit.** REQ-PD-007 in the rev M records limits the complete instrument with its base, which is now
258.6 kg, 8.6 kg over (rev M met it by 0.16 kg). The owner now quotes the weight without the base, chair, power station
and eyepieces: 157.3 kg. The verification records in `dvp/` have not been changed to match (section 5). Some of the
increase is better accounting rather than new hardware (the tray eyepieces and the full-size foot pads were in rev M only
as estimates or not at all).

**Balance.** The trunnions are at y = 11.1 mm, z = 240.7 mm in the tube frame (rev M position). The camera package sits
at the front of the tube, where the balance bars were, so it does most of their work: the bottom bar (0.33 kg) and its two
screws are removed, and the top bar is thinned from 18.8 mm to 11.8 mm (0.48 to 0.30 kg) with its two screws 7 mm shorter.
The tube (93.86 kg, with the camera) now has its centre of gravity 0.04 mm below and 0.11 mm behind the axis: out of balance
**0.10 N·m**, against 0.36 N·m before the camera and 0.22 N·m in rev M. The camera is 520 mm off the tube's centre line
to the left, which puts the centre of gravity 3 mm to the left; the altitude axis does not feel that (it runs left to
right), and the azimuth axis carries it in its bearing.

## 4. Checks run on the current model (rounds 6 and 7)

- Tube against the mount from −5° to 95° altitude in 5° steps: no contacts other than the two altitude seals that touch the
  trunnion flanges by design (the same as before).
- Every changed part against the rest of the tube: no new overlaps (screws into the trunnion saddles overlap their tapped
  holes by the same amounts as in rev M; the tube lead meets the twist lead at their joint, as before).
- Round 7: the camera package against the mount from −5° to 95°: no contact. Its parts against the rest of the tube: no
  overlaps other than parts that sit on each other by design. Balance from the FreeCAD model: 0.10 N·m.
- The FreeCAD and Blender models hold the same 2,136 parts in the same
  positions; the night field exists only in Blender, and the FreeCAD levelling feet are at their flat-floor setting.

## 5. Not yet updated

- The rev M generator (`cad/gb16_run.py`), its outputs in `cad/out/` other than the rev N files above, the drawings in
  `drawings/`, `design/mass_properties.json`: they still show rev M
  with the red-dot finder. `scripts/run.ps1 -Build` would overwrite the finished model with plain rev M.
- The fastener schedule with holes and torques for the new screws, and the joints list.
- The verification records in `dvp/` (scorecard, claim ledger, hazard log). The mass requirement REQ-PD-007 needs
  re-scoring: 258.6 kg with the base against 250 kg, or reworded to the owner's quoted weight (157.3 kg without base, chair,
  power station and eyepieces); the risk assessment needs an entry for star alignment, because the tube slews while
  the observer's eye is at the eyepiece; label L18 and hazard H03's finder cap no longer apply.
- Drive sizing and the gust and tip-over checks were not re-run for the new masses (+9.5 kg, mostly low on the base,
  which helps tip-over; +1.9 kg on the tube, inertia about 2 % higher).
- The camera's software (ASTAP on the Pi 5, sending solutions to the go-to) is in `firmware/sky_camera/`, described in
  [Sky_Camera.md](Sky_Camera.md). It has been tested in simulation only, not with real pictures, ASTAP or a Raspberry Pi. The camera board's hole pattern and the Pi case's inside layout are assumed.
- The dampers behind the front bridge need re-tuning for their new position (round 2).
- `electronics/out/GB16_Controller_P1_board.json` does not match the routed board in `electronics/kicad/` (use the KiCad file).
- Firmware: the two faults found in the released rev M file `firmware/gb16/gb16_onstepx_glue.cpp` (the stall detector
  stopped the motors when the azimuth reading passed between 360° and 0°, and could miss a blocked first slew after
  power-up) are corrected in the source, with four related faults, a Resume button and a stop when an encoder fails
  (`docs/Control_System.md`, section 9). Tested on a PC only: there is still no loadable firmware, because some hardware
  functions (among them `gb16ReadAxisEncoder`) are not written. Details in `firmware/README.md` and `docs/Star_Alignment.md`.
- Risk entries still missing from the risk assessment: star alignment and go-to slewing while the observer's eye is at
  the eyepiece, and the new Resume and encoder-failure behaviour. The verification records are unchanged.
