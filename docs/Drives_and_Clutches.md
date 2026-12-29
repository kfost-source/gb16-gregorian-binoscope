# GB-16: altitude and azimuth drives, clutches and encoders (CAD revision G)

The two drive units and the two clutches were outlines up to revision D. They are now designed part
by part in the FreeCAD model, with every screw, and checked like the rest of the instrument.

Revision F adds the control system (`docs/Control_System.md`). What changed here: the motors are plain
steppers without their own encoder, the two axis encoders are a chosen part modelled 1 : 1, the azimuth
encoder moved from the skirt of the housing to the axis, and the sizing is done for the 24 V supply and
the drive current of the controller board.

> **Current model (28 December 2026).** The drives and ratios below are unchanged; the altitude worm wheel is a stronger bronze and its clutch is set tighter. What the quick release changed around them: the altitude wheel, clutch and encoder now sit on a spindle that stays in the
> fork arm with the cradle of the tube, closed all round, on two bearings per arm. Nothing of the drive or the encoder comes off to take the tube out (`docs/Current_Model_Changes.md`, section 1.8). Sizing with the new
> masses: 97.4 kg and 19.5 kg·m² about the altitude axis, 162.2 kg and 46.8 kg·m² about the pier axis; loads 16.5 and 19.1 N·m against clutches of 37 and 31 N·m (2.2 and 1.6 times).
> **Altitude clutch, changed the same night (section 1.10 there):** wheel in CuSn12Ni2 (centrifugally cast, proof stress 180 instead of 150 N/mm²), clutch set to **37.0 to 38.4 N·m** instead of 34.8 to 36.2, outer end of the drive hub 0.15 mm shorter, stop shims 0.05 to 0.65 mm.
> In a wet 8 m/s gust it holds 1.52 times the load with the rear cover off and 1.59 times with it on, at the lowest setting (1.43 and 1.49 before; rule 1.5). Teeth 1.70, motor from standstill 2.06. The wet friction (0.23) and the wind drag (1.2) are assumptions still to be measured.
> Numbers of 35 N·m, 34.8–36.2 N·m and CuSn12 for the altitude drive further down are the state before this change.

## Summary

- **One drive unit, used on both axes.** A hardened single-start worm on three ball bearings in an
  aluminium block, a toothed belt (3 : 1, no backlash) and a NEMA 23 stepper motor of
  3.0 N·m. The block, the motor wall and the belt stage are one unit that slides toward the wheel to set
  the mesh.
- **Altitude:** a 110-tooth bronze wheel (165 mm) on the right trunnion, 330 : 1 overall. A disc clutch
  with a 92 mm knob on the axis connects the wheel to the tube.
- **Azimuth:** a 170-tooth bronze wheel (255 mm) inside the fixed base, 510 : 1 overall. A 70 mm knob on
  the rotating housing clamps the fork to the wheel.
- **Both clutches were set to slip at 25 N·m** (revision E; now altitude 35 N·m since revision J and azimuth 31 N·m since
  revision L, section 8), which is 1.5 times the worst altitude load and 1.3 times
  the worst azimuth load assumed (10 m/s gust, 1 kg of extra accessories, base 1° out of level). The
  tube can always be pushed by hand.
- **The motors have room to spare:** they need 0.32 N·m (altitude) and 0.20 N·m (azimuth) to slip the
  clutch from rest, against 1.0 N·m usable at the 2.0 A the controller sets. That is a factor of 3.2
  and 4.9. At the slewing speed of 4°/s the factor on slipping the clutch is 4.7 on both axes.
- **An absolute encoder sits on each axis itself**, on the far side of the clutch from the motor, so
  the pointing is kept when a clutch slips or the tube is pushed. Both are the same 100 mm inductive
  encoder (Celera Motion IncOder, 20 bit).
- **Cost of the drives (revision E):** the instrument became 7.2 kg heavier (228.0 kg), the tip-over
  angle 16.9° instead of 17.5°, and the altitude axis sits 16 mm higher at the bottom of the pier
  travel (1376 to 1776 mm; revision L: 1384 to 1784 mm, the flange lands on the column collar). Revision F, with the control system and new casters, is 238.4 kg and tips
  at 17.6°; revision G, with the wiring of the tube and the mains adaptor, 240.8 kg and 17.7°.

![Altitude drive on the right fork arm, cover off](../cad/out/views/28_altitude_drive_open.png)

## 1. The drive unit

| Part | What it is |
|---|---|
| Worm | Module 1.5, single start, 30 mm pitch diameter, 40 mm of thread on a 12 mm shaft, case-hardened and ground. Lead angle 2.86° |
| Bearings | Two 7001 angular-contact bearings back to back at the pulley end, preloaded by the end cap; one 6001-2RS at the free end |
| Block | Aluminium, one piece: bearing bore right through, opening toward the wheel, an 8 mm wall for the motor and a lug at the far end. Three M6 screws in 7 mm holes hold it down, which gives 0.5 mm either way to set the mesh |
| Belt stage | GT2 belt 9 mm wide, 260 mm long; 24 teeth on the motor, 72 on the worm; centre distance 80.5 mm. The motor sits in slots (1.5 mm either way) to tension the belt |
| Motor | NEMA 23 two-phase stepper, 3.0 N·m holding torque, 4.2 A, 57 × 57 × 113 mm, 1.8 kg, no encoder of its own. Four M5 × 20 with nuts behind its flange |

The earlier outline motors were 54 and 50 mm round and 92 and 80 mm long. The sizing in section 5 shows
that torque was never the limit; the larger motor buys stiffness against missed steps and a standard
flange. The loop is closed by the encoders on the axes, not at the motor.

The worm and wheels are drawn as their pitch cylinders, which touch. Tooth forms are not modelled.

## 2. Altitude drive and clutch

On the outer face of the right fork arm, under a black cover:

- **Drive plate**, 10 mm aluminium. Its spigot holds the altitude bearing in its seat (this was the job
  of the bearing cover). Five M5 × 16 into the bearing head and four flush M6 × 25 into solid bosses of
  the arm casting. A 68 mm slot opens the plate upward, so the trunnion can still be lifted out
  (section 4).
- **Hub** of hardened stainless steel on the end of the trunnion: a 38 mm spigot in the trunnion bore,
  four M5 × 25 into its end face. The hub carries a 38 mm journal for the wheel and an M28 × 1.5 thread
  for the knob.
- **Wheel**: a tin-bronze rim shrunk on a hard-anodised aluminium centre and secured by six 4 mm pins.
  It runs free on the hub in a bronze bush. The rim-on-centre build saves 1.4 kg against a solid
  bronze wheel.
- **Clutch**: the wheel centre sits between two friction rings (80 / 132 mm). A pressure plate, keyed
  to the hub by a pin, is pushed by a sleeve, four disc springs in series (DIN 2093, 56 × 28.5 × 1.5),
  a needle thrust bearing and the knob.
- **Knob**: 92 mm, a cap nut. About 0.6 of a turn takes it from free to 25 N·m, at 2.1 N·m of hand
  torque. After 1.5 mm it bottoms on the end of the hub, which limits the clutch to 38 N·m; the wheel
  teeth carry that with a factor of 1.4. Revision L (P5-PRD-4): it bottoms on a selected stop shim on the end of the hub
  (free travel 1.90 mm less the shim), at 37.0–38.4 N·m set at EOL-06 (section 8); until 28 December 2026 1.75 mm and 34.8–36.2 N·m.
- **Hand knob** of 60 mm on the end of the worm shaft: one turn moves the tube 3.27° with the motor
  unpowered.
- **Cover**: stays inside the 95 mm bearing head. It lifts off after the knob and springs; a slot lets
  it pass the worm shaft.

![Altitude clutch: hub, wheel, pressure plate and knob](../cad/out/views/30_altitude_clutch.png)

On the left fork arm the bearing cover is a cup 66 mm in radius and 55 mm deep. It holds the bearing
and houses the altitude encoder: the rotor on a small hub bolted to the end of the left trunnion, the
stator screwed and pinned to a slotted boss inside the cup, with 16 mm of room behind it. The leads of the
encoder come out of its outlet along the axis, turn in that room, and drop through a pocket into the cup's
tail and on into the hollow arm. The lead of the tube comes out of the hollow trunnion along the axis and
leaves through the slot of the boss by the same way (`docs/Control_System.md`, section 7).
The altitude clutch knob moved from the left arm to the right, onto the drive.

The altitude bearings: the left one is clamped in its seat and locates the tube sideways. The right one
slides in a seat 3 mm deeper, pushed outward by a wave spring of about 200 N, so both run without play
and the tube can grow and shrink with temperature. Sleeves and spacers on the trunnions clamp the inner
rings, and V-ring seals ride on the sleeves.

## 3. Azimuth drive and clutch

- **Fixed base**: now a bell, 85 mm high instead of 69. The gear cavity is below the crossed-roller
  bearing and is closed underneath by the pier flange. A 152 mm window at the front lets the worm in.
- **Pier flange**: the 20 mm plate on top of the lifting column gained a tongue 196 mm wide reaching
  282 mm forward. The drive unit stands on it. Two 8 mm dowels between flange and base keep worm and
  wheel in mesh when the base is taken off and put back.
- **Wheel**: a bronze ring on an aluminium disc, six flush M5 each way, at the foot of a tube.
- **Drive tube**: aluminium, 110 × 10 mm, hard anodised. It hangs from a flange in the rotating
  housing, passes down through the bore of the azimuth bearing and turns in two bronze bushes. A
  fixed standpipe of 40 mm stands inside it and carries the azimuth encoder and the slip ring.
- **Clutch**: a 70 mm knob on the rotating housing, facing the observer, drives an M10 stud through a
  brass bush. Its ball end pushes a bronze shoe against the tube. For 25 N·m it needs 1.6 N·m at the
  knob (revision L, D-030: 31 N·m, set at end of line with a torque sensor of uncertainty ≤ 0.5 %; section 8).
- **Encoder**: on the axis, inside the cross-beam. The rotor stands still on a hub on top of the
  standpipe; the stator lies on a seat on the floor of the beam and turns with the fork. See
  `docs/Control_System.md`, section 2.
- **Cover**: black, over worm, belt and motor; it also closes the window.

![Azimuth drive on the tongue of the pier flange, cover off](../cad/out/views/33_azimuth_drive_open.png)

![Azimuth wheel, drive tube and clutch, housings removed](../cad/out/views/35_azimuth_clutch.png)

## 4. Checks on the CAD model

| Check | Result |
|---|---|
| Interference, mount alone and tube against mount at 0, 38 and 90° | none |
| Worm gear centre distances | 97.500 mm and 142.500 mm, as designed |
| Drive plate on the face of the right arm | 420 cm² in contact, nothing overhanging |
| Fork turned through 360°: closest a turning part passes a fixed one | 17.4 mm (clutch knob past the fixed base); on the axis 1.17 mm, which is the encoder's own air gap over its screw heads |
| Lowest point of the tube assembly, any altitude | 994 mm above the floor; the fixed parts of the azimuth reach 803 mm |
| Screws of the instrument | 850 fasteners, 487 kinds of screw joint; seat, clearance and thread length measured, no findings |
| Lifting the tube out of the fork (up to round 16; since round 17 two levers and nothing else) | With the bearing caps, the left encoder cup, the drive cover and the clutch knob with its springs off (round 16: the two drive-plate screws in the right cap no longer exist; no key could reach them behind the hub), the tube rises 260 mm with hub, wheel and pressure plate still on the trunnion: no interference |
| Tightest running clearances inside the drives | clutch sleeve in the cover hole 1.0 mm; wheel disc to worm block 1.5 mm; worm pulley to the base 2.1 mm; both encoder air gaps 1.10 mm |

Ten faults were found and designed out on the way:

| Found by | Fault | Now |
|---|---|---|
| Interference check | Motor screws ran into the foot of a separate motor bracket; bearing-cap screws sat under the worm pulley | Block, motor wall and lug are one piece; the pulleys sit 2 mm further out |
| Fastener check | A first azimuth bracket was bolted obliquely onto the curved wall of the base | The drive stands on a flat tongue of the pier flange |
| Overhang check | With a 120-tooth wheel the drive plate and cover stood 5 to 7 mm proud of the bearing head | 110-tooth wheel; plate and cover inside the head |
| Swept-clearance check | The read-head screws of the azimuth encoder stood at the height of the clutch knob | Screws from below (revision E); in revision F the encoder is on the axis and the knob passes nothing |
| Sizing | The first azimuth knob (45 mm) needed 81 N at its rim | 70 mm knob on a ball-ended stud: 44 N |
| Going through the assembly order | The worm pulley would have undercut the seat of the azimuth bearing; the altitude cover could not come off over the worm shaft | Base 16 mm taller; slot in the cover |
| Going through the assembly order | The drive plate closed round the end of the trunnion and the trunnion seals were bonded to the arms, so the tube could not be lifted out of the fork | Plate slotted upward; V-ring seals that ride on the journals. A lift-out test is now part of the check |

## 5. Sizing (`cad/gb16_drive_sizing.py`, results in `Backup Files/CAD revisions/rev G/drive_sizing_revG.txt`)

Inputs from the CAD model: tube assembly 82.2 kg and 15.7 kg·m² about the altitude axis; 152 kg and
42.3 kg·m² turning about the pier axis, centre of gravity 232 mm from it. Inputs from the controller:
24 V supply, 2.0 A r.m.s. in each motor phase.

| Load (N·m) | Friction | Imbalance | Wind, 10 m/s gust | Acceleration to 4°/s in 1 s | Total |
|---|---|---|---|---|---|
| Altitude | 0.5 | 4.6 | 10.6 | 1.1 | 16.8 |
| Azimuth | 1.7 | 6.1 | 8.8 | 3.0 | 19.5 |

Imbalance in altitude is 1 kg of extra load at the eyepieces. In azimuth it is the off-centre turning
mass on a base 1° out of level.

| | Altitude | Azimuth |
|---|---|---|
| Overall ratio | 330 : 1 | 510 : 1 |
| Tooth load at 25 N·m, and what one bronze tooth may carry | 303 N of 659 N | 196 N of 672 N |
| Motor torque to slip the clutch from rest | 0.32 N·m | 0.20 N·m |
| Usable motor torque from rest, and the factor on that | 1.00 N·m: 3.2 | 1.00 N·m: 4.9 |
| Motor speed at 4°/s | 220 rev/min | 340 rev/min |
| Usable motor torque at that speed, and the factor on slipping the clutch | 1.00 N·m: 4.7 | 0.65 N·m: 4.7 |
| Fastest slewing with twice the torque that slips the clutch | 6.7°/s (370 rev/min) | 4.7°/s (400 rev/min) |
| One microstep (1/256 of a full step) at the axis | 0.077″ | 0.050″ |
| Belt pull at the clutch limit | 40 N | 26 N |

- The worm is self-locking (lead angle 2.86°, friction angle 4.9° running), so each axis holds with
  the motor off. Efficiency with the worm driving is 0.37 running and 0.25 breaking away.
- Axis encoders: 20 bit, 1.24″ per count.
- The usable motor torque is computed from the motor's holding torque, resistance (0.82 Ω) and
  inductance (3.6 mH): the current the 24 V supply can push against back-EMF and inductance, up to the
  set 2.0 A, with 70 % of the ideal torque counted on. Up to about 250 rev/min the full current flows;
  above that the supply limits it, and by 600 rev/min nothing is left.
- The tooth check uses the Lewis formula with one tooth carrying everything; in a worm gear two or
  three share the load.

## 6. Assumptions and what is not done

These numbers rest on assumed values, listed in the output file: friction of 0.08 running and 0.14 at
rest for worm on wheel, 0.3 for the clutch facing, 0.18 for the bronze shoe on the anodised tube; the
motor's torque from its holding torque, resistance and inductance, with 70 % of the ideal value counted
on; 60 MPa allowed in the bronze; 160 N working pull for the belt. They need confirming against the
suppliers' data and on a prototype.

Not designed:

- **Tooth geometry, backlash and periodic error** of the worm gears, and lubrication and sealing.
- **Wear and feel of the clutches**, which only a prototype shows.
- **Limit switches.** With absolute encoders the firmware knows the altitude at power-on and limits it
  in software; the board has three spare inputs if hard limits are wanted.
- The azimuth clutch presses the drive tube against its bushes. That takes up their clearance, which
  is wanted, but it puts a side load of about 1.4 kN on a 10 mm wall; a stress check belongs with the
  finite-element work already listed in `docs/Engineering_Summary.md`.

The electronics, the encoders and the cabling, which this list used to carry, are now designed:
`docs/Control_System.md`.

## 7. Revision J (Stage 3 accepted proposals; `dvp/stage3/integration/revJ_mech/README.md`)

| Proposal | Change in the CAD model (`cad/gb16_drives.py`, `cad/gb16_drive_sizing.py`) |
|---|---|
| P3-STR-13 | Altitude clutch working torque 35 N·m (was 25). The disc-spring stack still bottoms at about 38 N·m, so the gear teeth carry no more than before. |
| P3-MNT-5 | The clutch facing ring now has a specification: kinetic/static friction ratio μk/μs ≥ 0.95, and wet (dew) friction μ ≥ 0.23. The maker's data or a test is needed [HUMAN]. **Conflict with P3-STR-13:** at μ 0.23 wet, the same clamp force gives about 26.8 N·m, not 35 [CALC]. Open item. |
| P3-MNT-4 | The worm block becomes a sprung worm carrier. It slides ±0.5 mm on three ISO 7379 shoulder screws (6 mm). A 200 N spring plunger (M12 × 1.5) on a bracket behind the block keeps the worm in the wheel. The proposal asked for a *pivoted* carrier; a sliding one does the same job in the existing envelope (recorded deviation). |
| P3-STR-11 | Worm bearings: 7001 matched pair with heavy preload. Worm block top wall 12 mm over the bore (was 6.5). Azimuth clutch: a second bronze shoe opposite the first, set once in the factory by a locked M10 set screw. The knob now clamps the drive tube between two shoes, not between one shoe and the bushes. Stiffness target ≥ 180 N/µm [ASSUME until tested]. |
| P3-MNT-9 | Azimuth slow-motion knob, 60 mm, on the end of the worm shaft outside the cover. The shaft now runs 126.5 mm out (was 38), and the cover has a slot for it. |
| P3-DET-11 | Drive covers: folded and TIG-welded 1.5 mm 5052, not deep-drawn. |
| P3-FW-8(a) | Fixed guard deck, 2 mm 5052, over the fixed azimuth base and the drive cover. Every part that turns with the fork passes 3 mm or more above it (the build reports the azimuth sweep). Only the guard of P3-FW-8 was accepted; the 2°/s slew cap was not. |
| P3-FW-9 | Altitude hard stops at −5° and +95°: <br>• a hardened steel dog on each trunnion flange, outside the circle of the flange screws (r 71–88 mm), with two M4 × 25 12.9 screws, keyed 3 mm; <br>• two steel anvils on the inner face of each fork arm (r 72–92 mm, 2 × M6 × 30 each); <br>• 3 mm polyurethane pads on every contact face. <br>Stop rated ≥ 120 N·m, about 3 × the 38 N·m the clutch can reach [ASSUME rating, by design; not yet calculated in FE]. The firmware keeps its 0/90° soft limits inside the stops. |

The sizing (`python cad/gb16_drive_sizing.py J`, results in `Backup Files/CAD revisions/rev J/drive_sizing_revJ.txt`) uses the rev J masses and
the 35 N·m clutch.

## 8. Revision L (Stage 5; `dvp/stage5/revL/cad/README.md`)

| Change | In the CAD model | Result (same method as rev K) |
|---|---|---|
| D-030: azimuth clutch 25 → 31 N·m | `cad/gb16_drive_sizing.py` `CLUTCH_AZ = 31.0`; `Az_ClutchKnob` note: set at end of line with a torque sensor of uncertainty ≤ 0.5 % | clutch / azimuth load 1.24 → 1.53 (need 1.5); shoe force 1263 → 1566 N; knob torque 1.43 → 1.77 N·m; worm factor 3.4 → 2.8; motor factor at the clutch limit 4.9 → 3.9 [CALC] |
| P5-PRD-4: altitude knob stop on a selected shim | `Alt_ClutchStopShim` (Ø 27 stainless disc on the hub end, hub end 0.25 mm shorter); shim chosen from 0.05–0.60 mm in 0.025 mm steps at EOL-06 | stop torque 37.8 N·m (unshimmed now 42.7) → 35.7 N·m nominal, window 34.8–36.2 N·m; worm factor at the stop 1.44 → 1.52 [CALC] |
| D-029: one −5° docking anvil, right arm only, fitted after docking | `alt_stops()`: `Fork_DockAnvil_R` keyed in the arm, two captive M6 × 20 12.9 into thread inserts (P5-ENV-8), switch `Sw_AnvilPresent` (signal ANVIL_OK); left −5° anvil removed | see the docking sweep in `dvp/stage5/revL/cad/r72L` |
| P5-SAF-9: stop-slot guards | `Fork_StopGuard_L/R`, lower half, port for the docking anvil on the right | pinch sweep in `dvp/stage5/revL/cad/pinch` |
| OI-065: drive plate bore | plate bore and slot r 34 → 36 mm (72 mm slot); since round 16 the plate ends at the altitude axis, without the two upper prongs | see the docking sweep |

Gust hold at 8 m/s (REQ-ME-003 Rev D), Stage 4 gust method (`dvp/stage5/revL/cad/drive/drive_compare_L.py`) [CALC on ASSUME Cd]:
altitude 1.98 (Cd 1.2) / 1.33 (Cd 2.0) dry, 1.51 / 1.02 wet at μ 0.23; azimuth 2.79 / 2.19 (rev K 2.25 / 1.77). Need 1.5.
The altitude clutch at Cd 2.0 and the wet altitude clutch stay below 1.5 (unchanged by rev L; OI-037 facing data [HUMAN]).

## 9. Revision M (Stage 6; `dvp/stage6/revM/cad/README.md`)

| Change | In the CAD model | Result (same method as rev L) |
|---|---|---|
| D-031 / P6-DEC-1: slew capped at 2°/s (firmware `GB16_SLEW_RATE_MAX_DEGS 2.0`; the user can no longer select 4°/s) | `cad/gb16_drive_sizing.py` `SLEW = 2.0` (was 4.0): design slewing speed and the acceleration load | clutch / azimuth load 1.53 → **1.66**; altitude 2.04 → 2.12; acceleration load az 3.10 → 1.55 N·m, alt 1.33 → 0.66 N·m; motor factor at the azimuth slew 3.80 → **5.82**; altitude stop torque 35.71 N·m, worm factor at the stop 1.52, worm factors alt / az 1.55 / 2.77: unchanged [CALC `dvp/stage6/revM/cad/drive/drive_compare_M.py`] |
| P6-DEC-1: stop-zone pad | `Fork_DogPathPad_L`, 1.5 mm 5052 bonded to the inner face of the left arm under the stop-dog path | dog-to-arm shear gap 4.0 → 2.5 mm (pinch and docking sweeps in `dvp/stage6/revM/cad`) |
| Finder (P6-CX-1) | trunnion axis follows the new centre of gravity (y 10.6 → 11.1 mm) | residual imbalance 0.22 N·m (unchanged) |

Gust hold at 8 m/s (REQ-ME-003 Rev D), same gust method [CALC on ASSUME Cd]: altitude 1.98 (Cd 1.2) / 1.33 (Cd 2.0) dry,
1.51 / 1.02 wet; azimuth 2.78 / 2.19. Need 1.5. The wet altitude hold at Cd 1.2 stays at 1.51 (≥ 1.5); altitude at Cd 2.0 and wet
at Cd 2.0 stay below 1.5, unchanged by rev M (D-039: Cd 1.2 kept as the basis, drag and facing friction to be measured, H-038).
After revision M the finder was removed again and the tube gained 1.8 kg; the trunnion axis is at y 11.1 mm and the residual
imbalance is 0.57 N·m (`docs/Current_Model_Changes.md`, section 3). The sizing below was not re-run for that.

The gust model does not add the finder's own wind area (about 34 × 70 mm, small against the tube) [EST].
