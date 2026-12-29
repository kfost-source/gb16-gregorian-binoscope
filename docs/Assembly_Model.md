# GB-16: the complete CAD model (revision J)

Parts, fasteners and joints of the whole instrument, and the proof that the FreeCAD model and the
Blender model are the same thing.

## Summary

> **Current model:** the model pair in `model/` is revision M plus the changes listed in `docs/Current_Model_Changes.md`
> (rear cover, eyepiece tray and dew hood, detailed electronics, accessories, **no finder**, and since 28 December 2026 the **quick release**: no bearing caps, 9 steps to take apart, the housing onto its cart; sections 1.8 and 1.10 there). Its parts list is
> `cad/out/BOM_revN.csv`. This document describes revision M.

- **One model.** The FreeCAD model holds the whole instrument: tube assembly, mount, pier and base,
  1,446 solids. The Blender model imports every one of them and builds nothing mechanical of its own.
  A check compares the two part by part. The 1,434 imported solids agree in shape within 0.001 mm and
  in mass exactly. The 12 mirrors, whose optical surfaces Blender builds from the prescription, agree
  in size and place within 1 mm.
- **Every fastener is a bought part with its own holes.** 850 screws, nuts, washers, pins and thread
  inserts of 87 kinds, each named by its standard, size, length and grade, each drawn with the head and
  thread dimensions of that standard. Each screw has a clearance hole in the parts it passes through
  and a tap-drill hole in the part it screws into.
- **No exemption for fasteners in the interference check.** A screw may overlap the thread of the part
  it screws into and nothing else. Result: no interference anywhere, at 56, 65 and 76 mm eye spacing
  and with the tube at 0, 38 and 90 degrees.
- **Every screw is measured.** Head seated, shank free in its holes, enough thread engaged for the
  material, standard length: 487 kinds of screw joint, none with a finding.
- **Nothing floats.** 2,156 joints are registered (screwed, pressed, bonded, welded, seated and so on).
  The two parts of each joint are measured to be in contact, and the joints tie all parts into one
  connected assembly.
- **New in revision E: the drives, the clutches and the eyepieces.** The altitude and azimuth drives
  and their clutches are designed part by part, with an encoder on each axis
  (`docs/Drives_and_Clutches.md`). The eyepieces are parts of the CAD model. Nothing in the mount is
  an outline of something still to be designed; section 6 lists the bought units that are drawn by
  their outside shape.
- **New in revision F: the control system and the casters.** The two axis encoders are a chosen part,
  modelled 1 : 1. The azimuth encoder and a slip ring sit on the axis inside the cross-beam, on a fixed
  standpipe. The controller hangs in a sealed box under the beam, with its board, and the cables are
  routed through beam and arms. The stand has 100 mm heavy-duty casters under reshaped legs
  (`docs/Control_System.md`).
- **New in revision G: the wiring of the tube, the mains supply, and the encoders as their maker draws them.**
  The lead to the tube crosses the altitude axis inside the hollow left trunnion and ends in a junction
  box on the rear of the bulkhead; fan, sensor and heater leads run from there. The 24 V mains adaptor
  sits on a bracket on the lifting column. The hole pattern and the cable outlet of the two encoders
  follow the maker's drawing, and both encoder mounts were made deeper for leads that leave the
  outlet along the axis (`docs/Control_System.md`, sections 2, 6 and 7).
- **New in revision H: design changes DC-001 to DC-009 in the fold optics and the mirror mounts** (section 3).
  The model now has 1,497 solids, 887 fasteners of 88 kinds and 2,279 joints. The checks at 54, 65 and
  76 mm eye spacing find 0 interferences, 0 parts in the light path, 0 fastener findings and 0 joint
  findings, and the instrument is one connected assembly. The files below exist as `*_revH.*` beside
  the revision G files (`checks_revH.txt`, `BOM_revH.csv`, `Fasteners_revH.csv`, `Joints_revH.csv`,
  `manifest_revH.json`, `GB16_revH.obj`, `GB16_revH.FCStd/.step`, `GB16_TubeAssembly_revH.FCStd/.step`).
- **New in revision J: the accepted Stage 3 proposals** (section 3, "Revision J"; record in
  `dvp/stage3/integration/revJ_mech/README.md`).
  - Iso-deflection base under each primary cell; the trunnion axis moves with the new centre of gravity.
  - Two-axis flexure fine stage on the right carriage; transfer cart (`cad/gb16_cart.py`).
  - Enlarged M4/M5/M6; tuned mass dampers; cooling jet plates.
  - 35 N·m altitude clutch; sprung worm carriers; opposed azimuth shoe; altitude hard stops at −5°/+95°; azimuth guard deck.
  - 200 mm casters on outriggers; Tr24 levelling feet; detail changes; a 22-conductor tube lead.
  - The model now has 1,636 solids, 965 fasteners of 99 kinds and 2,500 joints. At 54 / 65 / 76 mm eye spacing, against the mount at 0 / 38 / 90°, and over the 260 mm lift-out, the checks find:
    - 0 interferences and 0 parts in the light path;
    - 0 lead, 0 fastener (570 definitions) and 0 joint findings;
    - one connected assembly.
  - Files: `*_revJ.*` beside the revision H files, plus `Cart_revJ.json`, `BOM_Cart_revJ.csv`, `GB16_Cart_revJ.FCStd/.step`.
- **New in revision M: the accepted Stage 6 proposals** (section 3, "Revision M"; record in `dvp/stage6/revM/cad/README.md`):
  finder, captive bearing-cap screws and docked storage, hand lock-wheels, one mains cord with a 24 V column, wired handset, stop-zone
  pad, standard tie-down kit, eyepiece-clamp lever clear of the focus ring. Files: `*_revM.*` beside the rev L files.
- **The stricter check keeps finding real faults.** Twenty-nine design corrections came out of
  revision D (section 3) and ten more out of the drive design.
- **Mass:** tube assembly 92.8 kg, complete instrument 260.1 kg (revision H: 82.5 and 241.1 kg; revision G: 82.2 and 240.8 kg; section 5).

![The whole instrument in FreeCAD](../cad/out/views/20_instrument.png)

## 1. Files

| File | What it is |
|---|---|
| `Backup Files/CAD revisions/rev G/GB16_revG.FCStd`, `.step` | The whole instrument, 1,446 solids, standing on the floor with the tube at 38 degrees. Open the `.FCStd` in FreeCAD or the `.step` in any CAD system |
| `Backup Files/CAD revisions/rev G/GB16_TubeAssembly_revG.FCStd`, `.step` | The tube assembly alone in its own axes (z along the tubes), with the light path as a group that can be shown or hidden. It includes the hub, wheel and clutch on the right trunnion and the encoder rotor on the left |
| `Backup Files/CAD revisions/rev G/BOM_revG.csv` | Parts list, 379 lines: made parts with material and note, bought parts with a specification |
| `Backup Files/CAD revisions/rev G/Fasteners_revG.csv` | Fastener schedule, 196 lines: designation, what it passes through, what it screws into, hole sizes, grip, thread engaged, washer, tightening torque |
| `Backup Files/CAD revisions/rev G/Fasteners_totals_revG.csv` | Shopping list: quantity of each of the 87 kinds for one instrument |
| `Backup Files/CAD revisions/rev G/Joints_revG.csv` | All 2,156 joints: what holds each part to its neighbour |
| `Backup Files/CAD revisions/rev G/checks_revG.txt`, `.json` | Results of the checks below |
| `Backup Files/CAD revisions/rev G/drive_sizing_revG.txt`, `.json` | Sizing of the drives and clutches |
| `Backup Files/CAD revisions/rev G/manifest_revG.json`, `GB16_revG.obj` | What the Blender model imports: every solid with its size, mass, material and note |
| `cad/out/views/*.png` | Forty-seven pictures |
| `design/cad_match.txt` | Result of the part-for-part comparison of the Blender model with the CAD model |

The scripts are `cad/gb16_structure.py` (housing, tubes, front bridge, fans, handles, trunnions),
`cad/gb16_curved.py` (M1 cell, M2 assembly), `cad/gb16_fold.py` (bridge, eye-spacing slide, carriages),
`cad/gb16_mountcad.py` (fork, azimuth, pier, base), `cad/gb16_drives.py` (drives, clutches),
`cad/gb16_encoders.py` (the axis encoder), `cad/gb16_controls.py` (azimuth encoder, slip ring, controller
box, cables),
`cad/gb16_fasteners.py` (standard fasteners and their audit), `cad/gb16_run.py` (build, check, export)
and `cad/gb16_drive_sizing.py` (the drive calculation).

## 2. How the model is checked

| Check | What it does | Result |
|---|---|---|
| Interference | Common volume of every pair of solids whose boxes touch. Tube assembly at 56, 65 and 76 mm eye spacing; mount; tube against mount at 0, 38 and 90 degrees. A screw may share only its thread with the part it screws into | none |
| Light path | Nothing mechanical inside the beam for the full 27 mm field plus 1 mm | nothing; closest part 1.28 mm (a focuser drawtube) |
| Fastener audit | For each screw: head or washer on its seat, no metal in the clearance holes, thread engaged at least 1.5 diameters in aluminium, 0.9 in steel, 1.0 in brass or in a wire insert (1.0 for a screw that only carries a spring), standard length, plain shank not longer than the grip, nothing else touched | 487 kinds measured, no findings |
| Joints | The two parts of each joint are measured to touch (or to be within the stated fit). All joints together must connect every part | 2,156 joints, no findings, one assembly, no loose part |
| Drives | Worm-gear centre distances; drive plate fully on the arm; the fork turned through 360 degrees against the fixed azimuth drive, and against the fixed parts on the axis | 97.500 and 142.500 mm; no overhang; 17.4 mm at closest; on the axis 1.17 mm (the encoder's own air gap) |
| Lift-out (rev M) | Bearing caps, encoder cup, drive cover and clutch knob off; the tube raised 260 mm in twelve steps | no interference |
| Blender against CAD | Every CAD solid present in Blender with the same shape, place, volume and mass | 1,446 of 1,446 |
| Ray cast through the Blender model | 1,200 rays per bundle, five field points, both tubes | no unexpected obstruction |
| Mechanical checks on the Blender model | clearances, eye-spacing travel, altitude sweep, head room | all pass |

Thread engagement is measured, not assumed: the volume a screw shares with its tapped hole, divided by
the cross-section of the thread, gives the engaged length.

### The joints, by kind

| Kind | Count | Meaning |
|---|---|---|
| screwed | 983 | clamped by a screw (each screw links the parts it passes through and the part it screws into) |
| thread | 536 | a screw, nut or adjuster in its thread |
| clamped | 171 | under a washer, a nut, a pinch screw or a compression ring; a panel part in its hole; a cable in its clips |
| seated | 127 | resting on a seat: mirror on its pads, adjuster tip on its pad, ball in its cone, spring on spring |
| pressed | 112 | press fit: dowel pins, bushes, bearings, thread inserts, the bronze rim on its wheel centre |
| fitted | 61 | sliding fit of a pin or a spigot |
| bonded | 63 | glued: mirrors on RTV pads, carbon tube in its flanges, pads, friction rings, labels |
| bought | 39 | two parts of one bought unit |
| bearing | 21 | rotating: altitude journals, azimuth ring, worm shafts, wheel on its hub, drive tube in its bushes, pinion shaft, collimation bolts, the two encoder air gaps |
| spring | 16 | held by a spring |
| welded | 12 | spider vanes to hub and anchors, pier flange to column, caster pads to the legs |
| slide | 11 | linear guide, drawtube, key in keyway |
| gear | 4 | rack and pinion; worm and wheel |

### The fasteners, by standard

| Standard | What | Sizes | Quantity |
|---|---|---|---|
| ISO 4762 | socket head cap screw | M2 to M10, lengths 5 to 80 mm; A2-70 stainless, 8.8 steel in the mount | 407 |
| ISO 7380-1 | button head screw | M3 to M6 | 89 |
| ISO 10642 | countersunk screw | M3 to M6 | 62 |
| ISO 4026, 4027, 4028 | set screws: flat, cone and dog point | M3 to M8 | 55 |
| ISO 4032 | hexagon nut | M5 | 8 |
| ISO 4035 | thin nut | M3, M6, M20 | 23 |
| ISO 7089, 7092, 7093-1 | washers: normal, small and large series | 3 to 10 | 111 |
| ISO 8734 | hardened dowel pin | 2 to 10 mm | 79 |
| DIN 8140 | wire thread insert | M6 × 9 | 16 |
| | | **Total** | **850** |

Tightening torques in the schedule: M2 0.2, M2.5 0.4, M3 0.8, M4 1.9, M5 3.8, M6 6, M8 15, M10 30 N·m.

Fine-pitch adjusters, knobs, springs, balls, bushes, bearings, linear guides, racks, the pinion, motors,
belts, pulleys, encoders, the slip ring, the controller box and its board, the mains adaptor, the junction
box of the tube and the connectors are bought parts, listed in the parts list with a specification.

## 3. What the check found, and what was changed

Each of these was wrong in the earlier models and was hidden, either because fasteners were exempt
from the interference check or because the part existed only in Blender, where overlaps do not show.

### Optics mechanics

| # | Found | Now |
|---|---|---|
| 1 | Back-plate screws were tapped into the end of the 4 mm wall of the bridge box | Fourteen tapped blocks welded inside the rear rim; twelve M4 × 16 screws and two 4 mm dowels |
| 2 | Rack screws: their heads lay inside solid metal of the carriage body | Two M2.5 × 12 from below through rack and spacer into the carriage floor, placed clear of the pinion block over the whole travel |
| 3 | Focuser screws sat under the rotating focus ring | Four M3 × 10 from inside the turret into the focuser flange, reached with the M6 cover off |
| 4 | M6 cover screws were M3 in a 3.5 mm wall | Four M2 × 8 |
| 5 | Merge knobs dug 2.7 mm into the carriage plate (the adjusters lean 34 degrees) | Knobs 3.5 mm further out; 0.7 mm clear |
| 6 | One M4 push screw ran down the middle of the bracket's web and could not be reached | Moved 6 mm; lever arm 15 mm instead of 21; 1 arcmin is still 3.1 degrees of screw |
| 7 | M4 and M6 pull screws had 2.6 mm of thread in their cells | M3 × 12 on two disc springs: 3.6 and 3.1 mm engaged |
| 8 | Travel stop: a 6.6 × 5 mm block "with two M3 screws" | A 5 mm pin in each carriage plate running in a slot of the back plate; stops at 55.5 and 76.5 mm |
| 9 | Pinion block, lower bearing plate, stop, shutter and M4 bracket dowels were described but had no fasteners | Countersunk M3 under the rail, countersunk M3 into the back-plate edge, M2 screws, 2 mm dowels |
| 10 | M1 cell: the yoke's guide pin overlapped the collimation spring by 0.5 mm | Pin moved 1 mm, yoke widened 3 mm |
| 11 | M1 cell: no bush for the guide pin, no thread for the collimation bolt, nothing holding the bolt to the bulkhead, nothing fixing the knob, the edge posts or the clips | Bronze bush, brass threaded bush, collar on the bolt, set screw in the knob, M6 × 25 and a 3 mm dowel per post, 2 mm dowel per clip, 4 mm anti-rotation pin per triangle |
| 12 | M2 cell was one piece with a lip in front and a wall behind: the mirror could not be put in | Ring with front lip plus a back plate held by six countersunk M3 × 8, flush with the 138 mm outline |
| 13 | M2 stage plate was not fixed to the spacing sleeve | Three M3 × 12 |
| 14 | The pinch screw of the split spider hub came out exactly where a vane is welded | Split and screw turned 22.5 degrees |
| 15 | Spider nuts sat inside the tube's front ring | On spot faces outside the ring; spider (hub, vanes, anchors) is one welded stainless part |
| 16 | The shroud tube in front of M2 was not attached to anything | Carbon tube bonded on an 8 mm rebate of the cell |

### Optics mechanics (revision H)

| DC | Change | Model |
|---|---|---|
| DC-001 | The user's image merge moves from M5 to M3 | M3 stalk on a pivot screw (cone), a horizontal adjuster (vee) and a vertical adjuster (flat), 36 mm from the pivot; two differential adjusters, 0.05 mm per turn, knobs on the outer face of the back plate; sprung pull bolt kept. M5 adjusters shortened under the carriage plate, M6 thin lock nuts and pressed-on caps (factory setting) |
| DC-002 | Focuser axis square to the carriage datum within 2 arcmin | Note on the focuser and on the focuser seat face of the carriage body |
| DC-003 | V-seat eyepiece holder, matched eyepiece pairs | 90° V in the top 10 mm of the drawtube, M3 clamp plunger from the top; eyepiece pair requirement: centring 0.005 mm, barrel diameters 0.01 mm, focal lengths 0.2 % |
| DC-004 | Eye-spacing stop at 54 mm, focus option (b) | Stop slot, carriage plate inner edge (c − 26), rack spacers and shutter trimmed as prepared in `dvp/stage2/ipd`; focuser 0.5 mm deeper: 10.0 mm in, 10.5 mm out |
| DC-005 | Focuser and rail requirements | Focuser located by two 3 mm dowels; rails class H, seat flat within 0.005 mm |
| DC-006 | M1 edge supports lower and sprung | Edge tips at 14 mm above the back face (was 18.5); M8 × 1 stop-limited spring plungers, 80 N preload, about 20 N/mm, 0.2 mm left to the stop at 20 °C, lock nut |
| DC-007 | M2 cell bore 134.0 mm | 1.0 mm radial gap; three RTV edge dots at 30°, 150° and 270° |
| DC-008 | M4 to M6 bond pads 1.0 mm | Bond gap 1.0 mm |
| DC-009 | Stiffer back plate | Two 14 × 6 mm ribs over \|x\| ≤ 120 mm with countersunk M4 screws; 22 more M4 screws on the rim (34 in all, 6 of them from inside the box) on 22 more tapped blocks; guide blocks medium preload (Z2); current model: light preload Z1, deviation accepted on 27 December 2026 (`Current_Model_Changes.md`, section 1.6) |

### Structure of the tube assembly

| # | Found | Now |
|---|---|---|
| 17 | The two tube rear flanges overlapped each other on the centre line by 1 mm each, and so did their innermost screws | A flat on each flange; seventeen M4 × 20 per tube |
| 18 | The front bridge passed through the ends of the carbon tubes, and its screws had no metal to go into | Stepped bore over the tube ends; six lugs on each front ring; six M5 × 30 per tube in counterbores |
| 19 | Shell to bulkhead and to front plate: "tapped lugs" that did not exist | Twenty radial M4 × 12 button screws at each end, through the trim band and the shell into the edge of the plate; front plate 10 mm instead of 8 |
| 20 | Trunnion screws went into the 3 mm shell; nothing joined shaft and flange | 12 mm saddle plate inside the shell, eight M8 on washers; shaft pressed 17 mm into the flange with three cone-point set screws in dimples |
| 21 | Handle screws had 4 mm of thread | Doubler 8 mm thick; M5 × 20 |
| 22 | Bulkhead mass assumed 62 % of a solid plate and front bridge 50 %, with no lightening drawn | Bulkhead is a solid 12 mm plate (12.1 kg); front bridge is really pocketed from behind (3.4 kg) |
| 23 | Fans were single lumps with dummy screws | Frame, rotor, wire guard, four M4 × 35 through guard and frame into the bulkhead |

### Mount

| # | Found | Now |
|---|---|---|
| 24 | Fork arms and cross-beam were solid blocks with masses typed in; no bearings; the trunnion shaft passed through solid metal | Cored arm castings (12.1 kg each, from the geometry), hollow cross-beam with end plates (14.0 kg), 6012-2RS bearings in line-bored seats, caps with two M10 × 60 each, covers with six M5 |
| 25 | Arm to beam, beam to azimuth: screws drawn, nothing to screw into | Six M10 × 80 and two 10 mm dowels per arm into the beam's end plates; eight M10 × 25 through the beam floor into the azimuth housing, reached through plugged access holes |
| 26 | No azimuth bearing; the scale ring was buried inside the base | Crossed-roller ring 115 × 240 × 28 mm, twelve M8 in each ring; scale band on the rotating housing |
| 27 | Legs ran 20 mm into the hub and their bolts pointed at nothing | Hub with three tongues; hollow legs slide over them, eight M8 × 25 each; boss for the M20 levelling foot, doubler for the caster |
| 28 | Bubble level overlapped the hub collar; the handset stood 3 mm inside its shelf and 8 mm inside the cradle plate | Level on the collar; handset stands on the shelf and leans back |
| 29 | Caster screws would have hit the wheels | Button-head screws; the wheel passes 2.6 mm below them (revision F: larger casters on welded pads, four M10 each) |

### Drives (revision E)

Ten more faults were found and designed out while the drives were drawn, among them motor screws that
ran into their own bracket, a drive plate that overhung the bearing head, read-head screws in the
path of the azimuth knob, and trunnion seals (from revision D) that would have stopped the tube being
lifted out of the fork. They are listed in `docs/Drives_and_Clutches.md`, section 4.

### Control system (revision F)

Found while the encoders, the box and the cables were drawn:

| Found by | Fault | Now |
|---|---|---|
| Going through the assembly order | The right altitude bearing was held endways by nothing but the drive plate 2 mm away, and both bearings had play | Left bearing located by its cap; right bearing free to slide in a deeper seat against a wave spring; sleeves and spacers clamp the inner rings |
| Drawing the encoder 1 : 1 | The cable outlet of the altitude encoder pointed up and forward, into a 4 mm gap between the encoder and the wall of its cup | Stator turned so the outlet points down the arm; a pocket in the cup leads the cable into the tail |
| Interference check | The tail of the encoder cup and its screw ran into the carbon inlay of the left arm | Inlay starts lower |
| Looking up the motor's data sheet | The 3.0 N·m motor with an encoder is 135 mm long, not the 113 mm drawn | Plain 113 mm motor: the axis encoders do the motor encoder's job |
| Laying out the box | Side-entry plugs on the board had no room to be pushed in, and the board's edge met a lid-screw boss of the box | Top-entry headers; board centred between the bosses; low parts only where the panel sockets reach over it |
| Drive sizing on 24 V | "1.5 N·m usable up to 400 rev/min" was an assumption; at 340 rev/min the supply limits the current | Torque computed from the motor's resistance and inductance: 0.65 N·m usable there, 4.7 times what slips the clutch |

### Wiring, supply and encoders (revision G)

| Found by | Fault | Now |
|---|---|---|
| Reading the maker's drawing again | The encoder's screw holes were drawn 45° from its zero position and its dowels 30° either side; the drawing has the screws at 30° and the dowels on the zero position and opposite | As the drawing. Its one open point, the hand of the rotor's pattern, is covered by tapping every seat for both hands |
| Reading the maker's drawing again | The leads leave the cable outlet along the axis, and the stator lay flat on its seat with 0.5 mm over the outlet: the leads had nowhere to go | Azimuth: seat 18 mm thick with a slot 15 mm deep. Altitude: cup 11 mm deeper, stator on a slotted boss |
| Laying the new hole pattern over the hub | A dowel of the altitude rotor fell on one of the four screws that hold its hub to the trunnion | Rotor turned a quarter turn: the hub screws lie midway between its holes |
| Ray check of the Blender model | A flat heater lead on the face of a spider vane stopped light | Two 0.45 mm wires on the rear edge of the vane, in its shadow |
| Fastener audit | The screws of the supply bracket had 7.0 mm of thread in the column wall where 7.5 is needed, and those of the adaptor 5.0 mm where 6.0 is needed | M5 × 20 and M4 × 10 |
| Checking order numbers | The 470 µF capacitors are 12.5 mm in diameter, not 10; the power switch is 33.5 mm deep behind the wall, not 23.5 | Board footprint and switch model corrected; both still fit |
| KiCad's design-rule check | The reservoir capacitors of the two drivers overlapped the outline of the driver sockets by 0.2 mm | Moved |
| A new check of the leads | The leads were left out of the interference check, and eight of them cut through solid parts: a heater lead through the front plate of the housing and through the end block of a spider vane, both fan leads through a fan screw, the slip-ring lead through the rim of the encoder seat, the altitude encoder's lead through the plug of the tube lead inside the arm, the tube lead through the edge of the cable port and through a wall of the encoder cup, the handset lead over the washer of a beam screw | Routes changed. Every lead is now measured against every solid part in each full run: none shares volume with a part other than the one it ends in |

![Bearing head: arm, cap, bearing, journal](../cad/out/views/24_bearing_head.png)

![Rear of the housing with fans, collimation knobs and the fold-optics bridge](../cad/out/views/14_rear_of_housing.png)

### Revision J (Stage 3 accepted proposals)

| Area | Change (file) |
|---|---|
| Primary cells, P3-TUB-2 | `Cell_Base_L/R` (base_iter, dvp/stage3/integration/revJ_close/base_iter): 3-fold symmetric 6061 base, a hexagonal ring of 40 × 10 mm members yoke – pad – yoke with 6 mm lugs under the three yokes; 0.64 kg each. Three pads between the yokes: `Cell_BasePad_A1/A2` at r 70, ±60° (eccentric, bore 4 mm off centre: turned to trim the gravity null) and `Cell_BasePad_B` at r 110.7, 180°; each held by one M8 into a wire-thread insert in the bulkhead. The base is deliberately compliant (equivalent stiffness 0.67 × the 12 mm grillage of the tube FE, solid C3D10): the gravity null comes from its compliance, not from a lever. (The 3-pad lever layout of the close-out needs about 10 ×, which an aluminium base cannot reach in the cell, and a steel or AlBeMet base on the aluminium bulkhead fails thermally.) The bolt bushes, guide bushes and wave springs sit in the base; the bulkhead holes are 20 mm. The trunnion axis follows the centre of gravity; `Trunnion_Saddle` is trimmed 1 mm clear of the handle doubler (`gb16_curved.py`, `gb16_structure.py`). |
| Cooling, P3-STR-33 | `JetPlate_L/R` (renamed from `Fan_JetPlate` in the rev J close-out, so that the fan rules no longer catch it; own rules in `check_mechanics.py`): plenum plate with jets of 13 mm, notched 1 mm round the cell base (`gb16_curved.py`). |
| Fine stage, P3-TUB-3 | `IPD_CarriagePlate`: monolithic flexure, 0.6 mm EDM slots. Left: lock plates. Right: two NEMA-8 captive steppers, brackets, push lugs, home switches (`gb16_fold.py`). |
| Optics, P3-OPT-6 | M4 58 × 41, M5 47 × 40, M6 64 × 37 mm (`gb16_fold.py`, `scripts/rt_gb16.py`, `optics_design.py`, `rt_report.py`). |
| Structure | P3-STR-12: four 1.25 kg tuned mass dampers (bulkhead and front bridge). P3-STR-21: fitted rail screws. P3-STR-31: San Ace fans. P3-STR-41: M2 spacing ring scale and lock. P3-DET-6: trunnion dowels. P3-DET-14: drip deflector (`gb16_structure.py`, `gb16_curved.py`). |
| Drives | See `docs/Drives_and_Clutches.md`, section 7. |
| Base, P3-MNT-6 and P3-MNT-7 | Tr24 × 3 × 400 levelling feet. 200 mm locking casters on welded outriggers at r 861 mm (`gb16_mountcad.py`). |
| Details | DET-1 low-e cap on M2; DET-2 heaters (M2 72 Ω, eyepiece straps 96 Ω); DET-3 edge post; DET-7 matched barrels 0.004 mm; DET-8 class P rails; DET-10 M2 shroud collar; DET-13 dowel class. |
| Wiring, P3-FW-10, P3-TUB-3, P3-ELE-1 | 24 V column lead 0.75 m. The tube lead has 22 wires across the altitude axis and three M8 pairs in the left arm (the arm hole is 20 mm). An M2 DS18B20 sits in the annular heater (`gb16_harness.py`, `gb16_controls.py`). |
| Controls | P3-FW-4 Program button; P3-MNT-8 22 mm lift keys and 24 mm merge knobs; P3-ELE-2 red-ring switch EAO 82-6151.2114 (`gb16_controls.py`, `gb16_mountcad.py`, `gb16_fold.py`). |

### Revision L (Stage 5; `dvp/stage5/revL/cad/README.md`)

Changes, before → after and the checks are in `dvp/stage5/revL/cad/README.md` and `results.json`. The ones that change how the
instrument is put together and used:

- **Docking anvil (D-029).** The −5° altitude stop is one steel anvil on the **right** fork arm, fitted **after** docking
  (`Fork_DockAnvil_R`): a key in a radial keyway open to the front edge of the arm, a saddle on that edge and two captive M6 screws
  into wire thread inserts. A normally-open switch on the arm edge (`Sw_AnvilPresent`, signal ANVIL_OK) is closed by the saddle;
  without it the controller does not move the altitude axis. The left −5° anvil of rev K is gone; the +95° anvils stay on both arms.
- **Stop-slot guards (P5-SAF-9)** on both arms close the slot between the trunnion flange and the arm in the lower half, with a port
  for the docking anvil on the right. **Column gaiter (P5-SAF-10)** from the accessory tray to the underside of the pier flange.
- **Lowest altitude axis 1384 mm** (the pier flange lands on the column collar; rev K said 1376), highest 1784 mm.

**Replaced for the current model (28 December 2026).** The tube now drops into cradles and is held by one red lever per side; the docking anvil is fixed, and no bearing cap, cup, cover or plug has to come off. The steps are in
`docs/Current_Model_Changes.md`, section 1.10. The cart is 40 mm higher for it and takes the housing without its cage (`cad/gb16_cart_revN.py`; calculated only, never built). **The checklist below is for revisions L and M only.**

**Docking checklist (rev L; rev M additions in steps 4a and 6a).** Docking with the transfer cart (`cad/gb16_cart.py`):

1. Park (altitude 1° from rev M; rev L 0°). Lower the pier fully (axis 1384 mm) with the hold-to-run key. Turn the fork across the path of the cart and
   take off the two bearing caps. Clutch knob set and drive cover (right) and encoder cup (left) come off before the caps; the caps' way out is in
   `docs/Current_Model_Changes.md`, section 1.7.
2. **Check that the −5° docking anvil is NOT fitted** on the right arm (the port in the right stop guard is open; the controller
   shows the anvil missing). The cart sweep is only clear without it.
3. Roll the cart in from the observer's side until its V-block meets the outer column; then lock its casters.
4. Raise the pier (hold the key) until the bearings take the trunnions and lift the tube 20 mm off the tines. Fit and screw down
   the bearing caps. Unlock and roll the cart out.
4a. (rev M, P6-CX-2) To plug the tube lead: take off the left encoder cup (6 × M5 × 60, 4 mm key from the tool roll) to reach the
   tube connector, plug it, and refit the cup with its six screws (it carries the altitude-encoder stator: check the encoder reading
   after the refit [TEST]). Current model: the socket goes into the cup's collar from inside, its M20 × 1 nut on the outside (6.5 N·m), then the plug pushes on from outside.
5. **Fit the docking anvil:** slide its key into the keyway of the right arm, seat the saddle on the arm edge and tighten its two
   captive screws (torque on the drawing [HUMAN]). The anvil switch closes (ANVIL_OK); only now does the controller move the
   altitude axis.
6. Undocking is the reverse: park (altitude 1°), drives off, **take the docking anvil off**, then lower the pier onto the cart.
6a. (rev M, P6-CX-2) Before lowering: take off the left encoder cup (6 × M5 × 60), unplug the tube lead, refit the cup.

**First setup and every re-shipment (P5-ENV-3).** Two red-tagged M3 transport screws (`M2_TransportScrew_1/2`, PU tips) lock the
M2 tilt stage for shipping. At the first setup back each one off one full turn and remove the red tag; before re-shipping turn them in
until they just touch the cell back (no preload). While they bear, the M2 tilt adjustment is blocked.

**Park (P5-ENV-5, one definition with the controller; rev M INTERFACE item 2):** parked just above the horizon (1°): altitude 1°
(rev L 0°), azimuth toward the celestial pole, by day the tube front away from the Sun; front caps and tube cover on. Whenever you leave
the instrument parked outdoors, fit the three tie-down straps (supplied) (rev M, P6-DEC-4; `docs/User_Manual_Wind_Warning.md`).

**Sun safety (P5-SAF-4, -5, -6).** No solar filter is supplied with the GB-16. If a filter is ever offered it must be a full-aperture
ISO 12312-2 filter on both apertures, keyed and locked with a screw [HUMAN: certified product]. Sun warnings L1 (beside the eyepieces), L2
(front bridge) and L3 (on the front caps) are on the product (`Lbl_L1_*`, `Lbl_L2_*`; L3 is a BOM line); the eyepiece caps are tethered and
the front caps clip to the lifting handles with a lanyard (BOM).

**Product labels (P5-SAF-18).** The labels of `dvp/stage5/safety/labels/LABELS.md` are drawn as 0.2 mm films where they sit on the
instrument or the cart (`Lbl_*`) and are BOM lines where they do not (L3, L12, L13, L14, L16). Places that differ from LABELS.md: L1 moved
clear of four back-plate screw heads (upright 35 × 70 mm), L2 moved off the aperture to the bottom web of the front bridge, L8 is 15 × 50 mm
(the lift control has no 30 × 60 mm flat face), L17 is on the right arm (the docking anvil is on the right, D-029).

**Drawing note (P5-SAF-14), on every sheet-metal and tube part drawing:** "Break all edges 0.5 mm min; no burrs. Exposed edges of the
guard deck, drive covers and vent meshes hemmed or rolled. Tube ends of the cart capped." The CAD does not draw the edge breaks.

### Revision M (Stage 6; `dvp/stage6/revM/cad/README.md`)

Changes, before → after and the checks are in `dvp/stage6/revM/cad/README.md` and `results.json`; the interface is
`dvp/stage6/revM/INTERFACE_revM.md`. The ones that change how the instrument is put together and used:

- **Finder (P6-CX-1)** (removed from the current model, December 2026: `docs/Current_Model_Changes.md`). A unit-power red-dot finder (`Finder_Sight`, 120 g [ASSUME], product [HUMAN]) clamps in a dovetail shoe
  (`Finder_Shoe`) on the top centre of the housing shell, with two M4 screws into rivet nuts. It is added
  before the balance is taken, so the trunnion axis follows the new centre of gravity (option a, about +0.5 mm); there is no
  counterweight. Label L18 ("never point at the Sun, finder cap on in daylight", hazard H03) is on its side; the finder has a rubber cap (`Finder_Cap`).
- **Docked storage is the standard (P6-CX-2).** The instrument is stored and moved docked on its cart; undocking is for shipping and
  service. The M10 bearing-cap screws are captive (DIN 6799 ring under the head, relieved shank); a tool roll with the 8, 5, 4 and
  1.5 mm keys is supplied (carton C). Docking checklist steps 4a and 6a above.
- **Levelling (P6-CX-3).** The four M24 lock nuts of the levelling feet are 60 mm knurled hand lock-wheels (Tr24 × 3) in 62 mm spot
  faces; a 40 mm bubble level sits on the accessory tray (`Pier_TrayLevel`).
- **Fans on keyed inline plugs (P6-CX-5)** and **home floor cups (P6-CX-4, optional)**: BOM lines, not drawn.
- **Stop-zone pad (P6-DEC-1).** `Fork_DogPathPad_L`, 1.5 mm 5052 bonded to the inner face of the left arm under the stop-dog path.
  Slew is capped at 2°/s in firmware (D-031).
- **One mains cord (P6-DEC-2, D-036).** The adaptor is fitted at the factory to the column bracket and is the only mains cord. Its 24 V
  feeds the instrument and, through the load-priority switch `Pwr_ColumnPriority` on a new bracket ear, the 24 V lifting-column
  controller (≤ 5.0 A) by `Cbl_Column24V`. `Cbl_ColumnInhibit` carries COLUMN_INHIBIT from the slip ring (2 A ring no. 9) to the switch.
  The column's own mains lead is gone.
- **Wired handset (P6-DEC-3).** Industrial wired pendant on a 2.5 m coiled lead to the handset port (connector per
  `dvp/stage6/revM/elec/README.md`); no radio, no battery. The adaptor is an industrial-grade unit [HUMAN H-034].
- **Tie-down kit standard (P6-DEC-4)**, straps and anchors each ≥ 500 N, in carton C with the folded observing chair and the tool roll.
- **Eyepiece clamp (OI-034, REQ-ME-011).** The clamp is a T-lever (`Focuser_ClampLever_L/R`) on a 3.5 mm shank, 46 mm from the
  eyepiece axis instead of on the focuser wall: 20 mm radially clear of the focus ring for a gloved hand.

## 4. How the Blender model follows the CAD model

- `scripts/gb16_ota.py` and `scripts/gb16_mount.py` import `Backup Files/CAD revisions/rev G/GB16_revG.obj` and give each part
  its material, mass and place in the scene from `manifest_revG.json`.
- Built in Blender only, because they are not parts of the CAD model:
  - the optical surfaces of the twelve mirrors, from the optical prescription (the CAD model holds the
    same mirrors as blanks; the check compares their size and place within 1 mm);
  - twelve printed logos and labels and the engraved scale marks;
  - the light path.
- The eyepieces were built in Blender up to revision D. They are now imported from the CAD model like
  every other part.
- For the renders, Blender rounds the edges of fifteen kinds of large part: 5 mm on the cast fork arms, 0.4
  to 4 mm on the others (housing shell, front bridge, bridge box, bearing caps, cross-beam, legs, the
  altitude drive cover, the eyepiece bodies and the bought boxes). Everything else keeps the sharp
  edges of the CAD solids. The comparison is made before that step; after it, no part is more than
  0.3 mm from its CAD box.
- `scripts/check_cad_match.py` writes `design/cad_match.txt`. It fails if a CAD solid is missing in
  Blender, if a shape, volume or mass differs, or if Blender holds any mechanical part the CAD model
  does not.

## 5. Mass, balance and stability

All masses are now volume times density from the CAD solids, or the catalogue mass of a bought part.

| | Before | Now | Why |
|---|---|---|---|
| Tube assembly | 75.0 kg | 81.2 kg | bulkhead solid (+4.6 kg), saddle plates, doublers and solid trunnion flanges (+1.5 kg), thicker front plate (+0.5 kg) |
| Mount, turning part | 53.2 kg | 60.4 kg | arm castings 12.1 kg each instead of an assumed 10.5, bearings, the inner ring of the azimuth bearing, screws |
| Mount, fixed part | 82.1 kg | 79.2 kg | hollow legs lighter than assumed; the outer ring of the azimuth bearing and screws added |
| Complete instrument | 210.3 kg | 220.8 kg | |
| Trunnion axis in front of the primary vertices | 250.5 mm | 232.8 mm | the heavier rear housing |
| Centre of gravity above the floor | 0.94 m | 0.98 m | |
| Worst horizontal offset of the centre of gravity | 145 mm | 151 mm | |
| Tip-over angle | 18.5° | 17.5° | |
| Moment on the azimuth bearing | 296 N·m | 323 N·m | |

The lifting handles are rated 80 kg each and there are two. The tube assembly is still a four-person
lift.

Revision D to revision E:

| | Revision D | Revision E | Why |
|---|---|---|---|
| Tube assembly | 81.2 kg | 81.2 kg | unchanged; the eyepieces are the same 0.48 kg, now as CAD parts |
| Mount, turning part | 60.4 kg | 68.7 kg | altitude drive with hub, wheel and clutch 9.6 kg in place of a 4.3 kg outline; azimuth wheel, drive tube and clutch 3.7 kg; encoder cup and hub 1.0 kg |
| Mount, fixed part | 79.2 kg | 78.0 kg | fixed base hollowed into a bell (3.2 kg lighter); tongue on the pier flange (1.5 kg); drive unit 3.3 kg in place of a 2.6 kg outline |
| Complete instrument | 220.8 kg | 228.0 kg | |
| Centre of gravity above the floor | 0.98 m | 0.99 m | |
| Worst horizontal offset of the centre of gravity | 151 mm | 158 mm | |
| Tip-over angle | 17.5° | 16.9° | |
| Moment on the azimuth bearing | 323 N·m | 345 N·m | |
| Altitude axis above the floor | 1360 to 1760 mm | 1376 to 1776 mm (rev L: 1384 to 1784 mm, see below) | the fixed base is 16 mm taller, to take the worm and its pulley below the azimuth bearing; rev L (P5-SAF-10c): the CAD shows the pier flange landing on the 8 mm column collar at 1384 mm, not 1376 |

Revision E to revision F:

| | Revision E | Revision F | Why |
|---|---|---|---|
| Tube assembly | 81.2 kg | 81.9 kg | sleeves and spacers on the trunnions, hub and rotor of the altitude encoder |
| Mount, turning part | 68.7 kg | 70.5 kg | controller box with board 1.4 kg; seat, stator and hatch of the azimuth encoder 0.5 kg; cables 0.1 kg; openings and passages cut in beam and arms take 0.2 kg away |
| Mount, fixed part | 78.0 kg | 86.0 kg | casters 7.2 kg in place of 3.3 kg, their pads 3.1 kg and screws 0.3 kg, while the reshaped legs are 1.4 kg lighter; longer levelling feet 0.4 kg; standpipe, pot, hub, slip ring and terminal strip 1.8 kg |
| Complete instrument | 228.0 kg | 238.4 kg | |
| Centre of gravity above the floor | 0.99 m | 0.97 m | the added mass is low |
| Worst horizontal offset of the centre of gravity | 158 mm | 152 mm | |
| Tip-over angle | 16.9° | 17.6° | |
| Moment on the azimuth bearing | 345 N·m | 348 N·m | |

Revision F to revision G:

| | Revision F | Revision G | Why |
|---|---|---|---|
| Tube assembly | 81.9 kg | 82.2 kg | junction box 0.19 kg; leads, duct, sensors and heaters 0.10 kg |
| Mount, turning part | 70.5 kg | 70.9 kg | deeper encoder cup, thicker seat of the azimuth encoder, the plug and socket of the tube lead, leads |
| Mount, fixed part | 86.0 kg | 87.7 kg | mains adaptor 1.32 kg, its bracket 0.29 kg, plug and leads 0.10 kg; the standpipe is 10 mm longer |
| Complete instrument | 238.4 kg | 240.8 kg | |
| Centre of gravity above the floor | 0.97 m | 0.97 m | |
| Worst horizontal offset of the centre of gravity | 152 mm | 152 mm | |
| Tip-over angle | 17.6° | 17.7° | the adaptor sits low and near the axis |
| Moment on the azimuth bearing | 348 N·m | 349 N·m | |
| Residual imbalance of the tube about the altitude axis | 0.01 N·m | 0.09 N·m | the lead in the trunnion is added after the balance is taken; the drive is sized for 4.6 N·m |

Revision G to revision H (design changes DC-001 to DC-009):

| | Revision G | Revision H | Why |
|---|---|---|---|
| Tube assembly | 82.19 kg | 82.46 kg | back-plate ribs and their screws +181 g, rim screws and tapped blocks +129 g (DC-009, +309 g with the trimmed shutter); M1 edge plungers +23 g (DC-006); M2 cell −23 g (DC-007); M3/M5 adjusters −13 g (DC-001); trims for the 54 mm stop and the carriage-plate counterbores −21 g (DC-004, DC-001) |
| Complete instrument | 240.8 kg | 241.1 kg | the mount is unchanged |
| Trunnion axis (z) | 231.9 mm | 230.0 mm | placed at the new centre of gravity |
| Tip-over angle | 17.7° | 17.7° | |
| Moment on the azimuth bearing | 349 N·m | 350 N·m | |
| Residual imbalance of the tube about the altitude axis | 0.09 N·m | 0.10 N·m | |

If the mass matters, the first place to take it back is the bulkhead: pockets on its front face could
save about 3 kg. That needs a stiffness check first, because the bulkhead carries both mirror cells and
the fold-optics bridge.

## 6. Bought units drawn by their outside shape

Nothing in the mount is an outline of something still to be designed. These bought units are in the
model with their outside shape, their fixing screws and a specification; their insides are the
supplier's.

| Item | State |
|---|---|
| Lifting column | Specified by size, stroke, thrust and bending moment. A make and model has to be chosen and its fixing pattern confirmed |
| Drive motors, worm bearings, belts and pulleys | Standard sizes (NEMA 23 of 113 mm, 7001 and 6001 bearings, GT2 belt); a motor type is named, the other makes are to be chosen |
| Axis encoders | Celera Motion IncOder Midi Ultra, 100 mm: stator and rotor drawn 1 : 1 from the maker's drawing, with their screws, pins and cable outlet as that drawing gives them. The maker publishes no CAD model of this format; the hand of the rotor's hole pattern is to be confirmed on the first part, and the seats fit either |
| Mains adaptor | Mean Well OWA-200U-24: body and its two lugs from the maker's data sheet |
| Junction box of the tube, plug and socket of the tube lead | Hammond 1590BBK; Phoenix Contact M8 connectors 1404178 and 1404187: outside sizes from the makers' pages |
| Slip ring | Moog SRA-73587-A: outline from the maker's drawing |
| Controller box | Hammond 1550Z124F: outside and inside sizes, flange holes and lid screws from the maker's drawing; inner bosses simplified |
| Controller board | Outline, holes and the height of every part from the board's own description; panel switch, sockets, antenna and vent as envelopes |
| Casters | Blickle LH-ALTH 100K-3-FI: plate, hole pattern, wheel, offset and total height from the maker's data sheet; fork and lock pedal simplified |
| Eyepieces | A 24 mm wide-field eyepiece drawn with barrel, body, grip, eyecup and its two outer lenses; the lens design inside is the maker's |
| Levelling feet, fans, linear guides, focusers, fine adjusters | Specified by size; makes and models to be chosen |
| Handset, lift control | Housings only |

The drive electronics, the cabling and the cable routes through both axes are designed
(`docs/Control_System.md`). The cables are in the model as soft parts that show their route. They are left
out of the interference check of the solid parts and measured on their own: no lead may share volume with a
solid part other than the plug, gland or box it ends in. Each is tied to the parts it runs between. Where two
leads cross on the floor of the beam they are drawn through each other; in the cable port they lie side by
side. Since revision G this includes
the lead to the tube, the wiring inside it and the leads of the mains adaptor.

Details that pass the checks but are tight, to go over with whoever makes the parts:

- the front of the M2 cell is turned down to a 0.9 mm wall where the shroud is bonded on;
- the M6 cover screws are M2 in the edge of a 3.5 mm wall (0.95 mm of metal each side);
- the guide-rail screws have 4.5 mm of thread in the 8 mm back plate, exactly 1.5 diameters;
- the fork arms are drawn as closed cored castings; a foundry will want core openings;
- one M4 push screw gives 3.1 degrees of screw per arcminute, just above the 3 degree limit used in
  the adjuster analysis (it is a bench adjustment, made once);
- in the drives: the clutch sleeve passes the cover hole with 1.0 mm all round, the azimuth wheel disc
  runs 1.5 mm above the worm block, and the worm pulley 2.1 mm under the ceiling of the gear cavity.

Also not done: stress or stiffness analysis by finite elements, tolerance drawings, and any test on
hardware. Threads are drawn as plain cylinders at their nominal diameter. Welds and bonds are named in
the joint list but not drawn. The limits listed in `docs/Mechanical_Verification.md` and
`docs/Engineering_Summary.md` still apply.

## 7. How to reproduce

```powershell
$env:GB16_STEPS = 'check,export'; & "$env:LOCALAPPDATA\Programs\FreeCAD 26.3\bin\freecadcmd.exe" cad\gb16_run.py
```

```powershell
& "$env:LOCALAPPDATA\Programs\FreeCAD 26.3\bin\freecad.exe" cad\gb16_views.py
```

```powershell
.\scripts\run.ps1 -Build
```

```powershell
.\scripts\run.ps1 -Verify
```

The first builds and checks the CAD model (about eleven minutes) and writes the files of section 1. The
second colours the two FreeCAD documents and saves the pictures. The third rebuilds the Blender model
from the CAD export. The fourth runs the ray cast, the mechanical checks and the part-for-part
comparison. `cad/gb16_drive_sizing.py` is plain Python and reads the results of the first.

Setting `$env:GB16_ONLY = 'mount'` before the first command checks the mount alone in one minute, which
is enough while working on the fork, the drives or the base.
