# GB-16 optics mounts and adjusters: mechanical verification

The parts that hold and adjust the optics are now modelled 1:1 in FreeCAD, built from common purchased
parts plus machined plates, and the final revision passes every check: no two solids interfere, nothing
mechanical sits in the light path at any eye spacing, every adjuster is fine enough for its job, and the
focusers have the travel they need.

A concern raised about the eye-spacing mechanism was right. The earlier Blender model had a sliding plate that
was not held in its guides, a pinion shaft with no bearings, no travel stops and no scale. That mechanism
has been redesigned in CAD and the Blender model now imports the CAD parts, so the two agree.

Checking the first complete CAD revision (A) turned up six real problems. All six are fixed in revision B,
and one of them changed the optical layout slightly: the two legs of the eyepiece diagonal are now 56 and
70 mm instead of 62 and 64 mm. Their sum is unchanged, so the image is unchanged.

Revision C then adds what was missing between the bridge box and the telescope: a flange, sixteen
screws and two dowels that join the box to the rear bulkhead (section 8). Sections 2 to 7 describe
revisions A and B; nothing in them changed in revision C.

**Revision H is the current model** (design changes DC-001 to DC-009; `Backup Files/CAD revisions/rev H/checks_revH.txt`,
`Backup Files/CAD revisions/rev H/analysis_revH.json`). In short: the user's image merge moves from M5 to M3 (DC-001); M5 becomes a
factory setting with lock nuts and caps; the eye-spacing stop moves from 55.5 to 54.0 mm and the focuser sits
0.5 mm deeper, for 10.0 mm inward and 10.5 mm outward travel (DC-004); the focuser is located by two dowels and
carries a V-seat with a top clamp, and the focuser, rails and eyepiece pairs get rev H requirement values
(DC-002, DC-003, DC-005); the M1 edge supports move to 14 mm above the back face on preloaded spring plungers
(DC-006); the M2 cell bore opens to 134.0 mm with three RTV edge dots (DC-007); the M4 to M6 bond pads are
1.0 mm (DC-008); and the back plate gets two 14 × 6 mm ribs, 22 more M4 screws on the rim and medium-preload
guide blocks (DC-009). The full run finds 0 interferences, 0 parts in the light path, 0 fastener and 0 joint
findings. Where the sections below give revision B values, section 4 notes the rev H value.

**Revision F** Revision E added the altitude and azimuth drives, their clutches and the
eyepieces to revision D (`docs/Drives_and_Clutches.md`); nothing in the mounts of the optics changed, and
the adjuster analysis was run again on it and on revisions F and G (`Backup Files/CAD revisions/rev G/analysis_revG.json`): every adjuster passes.
Revision F adds the control system and new casters (`docs/Control_System.md`); in the tube assembly it adds
only sleeves and spacers on the trunnions and the rotor of the altitude encoder.

**Revision D** covers the whole instrument, with every fastener a standard
part in its own holes, and it is what the Blender model imports. It is described in
`docs/Assembly_Model.md`. Making every fastener real changed some details of the mounts described
below: screw sizes and positions, a pin-and-slot travel stop in place of the stop block, a two-piece M2
cell, and the knobs of the merge adjusters 3.5 mm further out. The table in section 3 of that document
lists them. The principles, the adjuster kinematics and the results of sections 2 to 8 below are
unchanged, and the adjuster analysis was run again on revision D (`Backup Files/CAD revisions/rev D/analysis_revD.json`): every
adjuster passes.

## 1. What is in the CAD model

| File | What it is |
|---|---|
| `Backup Files/CAD revisions/rev G/GB16_revG.FCStd`, `GB16_TubeAssembly_revG.FCStd` | FreeCAD documents of the current revision: the whole instrument (1,446 solids) and the tube assembly alone with its light path |
| `Backup Files/CAD revisions/rev G/GB16_revG.step`, `GB16_TubeAssembly_revG.step` | The same as STEP, for any other CAD system |
| `Backup Files/CAD revisions/rev G/BOM_revG.csv`, `Fasteners_revG.csv` | Parts list and fastener schedule |
| `Backup Files/CAD revisions/rev A/checks_revA.txt` to `checks_revG.txt` | Results of the solid-model checks for each revision |
| `Backup Files/CAD revisions/rev A/analysis_revA.json` to `analysis_revG.json` | Adjuster resolution, range, focus travel, preload and (from revision C) the bridge joint |
| `cad/out/views/*.png` | Pictures of revision G |
| `cad/gb16_fold.py`, `gb16_curved.py` | The model itself, as parametric scripts (fold-optics module; M1 and M2 mounts) |
| `cad/gb16_run.py`, `gb16_mech_analysis.py` | The checks |

The model is nominal geometry. Gears are modelled as their pitch surfaces and springs as envelopes.

### The fold-optics module

![Fold-optics module from the rear](../cad/out/views/01_fold_module_rear.png)

One 8 mm **optics back plate** closes the rear of the bridge box. It carries both M3 tilt stages, two
miniature linear guide rails and the pinion bearing, so everything that defines where the two beams go
sits on one machined part. The complete module is built and aligned on a bench and then slides into the
bridge box from the rear.

![The slide with the carriage plates removed](../cad/out/views/03_slide_without_carriage_plates.png)

Each eye has a **carriage**: a plate on four guide blocks (two per rail) outside the back plate, and a
one-piece body that reaches through a window in the back plate. The body carries M4 on a bracket, M5 on
its merge stage, M6 behind a removable cover, the focuser and the eyepiece.

![Drive from below](../cad/out/views/05_drive_from_below.png)

A **pinion between two racks** moves the two carriages by equal and opposite amounts. The left rack runs
behind the pinion and the right rack in front of it. The shaft turns in two bronze bushings; a wave washer
gives the friction that holds the setting. Because the slide runs across the instrument, gravity never
acts along it at any altitude, so friction is all that is needed.

![Left carriage with the light path](../cad/out/views/06_left_carriage_light_path.png)

### Purchased parts

| Part | Standard part | Quantity |
|---|---|---|
| Guide rails | Miniature linear guide rail, size 9 (MGN9R), 195 mm; rev H: accuracy class H, seat flat within 0.005 mm (DC-005) | 2 |
| Guide blocks | Size 9 block (MGN9C); rev H: class H, medium preload Z2 (DC-009; DC-005 said Z1). Current model: HIWIN MGN9C class P, Z1 (accepted deviation, `Current_Model_Changes.md`, section 1.6) | 8 |
| Pinion and racks | Module 0.5: 24-tooth spur gear, 5 mm bore; 5 × 6 mm rack, 44 mm | 1 + 2 |
| Pinion shaft and bushings | 5 mm ground shaft; sintered bronze bushings 5 × 8 | 1 + 2 |
| M3 and M2 tilt adjusters | Fine adjuster screw M6 × 0.25 with threaded bushing, ball tip; rev H (DC-001): M3 has a ball-ended pivot screw M6 × 0.5 with lock nut and two differential merge adjusters (0.05 mm per turn, 36 mm lever) instead | 6 + 6 → 2 pivot + 4 merge, 6 |
| M5 adjusters | Differential adjuster, M8 × 0.75 outside and M5 × 0.8 inside, 0.05 mm per turn; rev H: factory setting, M6 thin lock nut and pressed-on cap (DC-001) | 4 |
| M4 and M6 adjusters | M3 set screws with lock nuts; M3 pull screw with disc springs | 6 + 6, 2 + 2 |
| M2 pivot | DIN 6319 spherical washer pair | 2 |
| M1 collimation | M10 × 1 fine-thread bolt, 150 N compression spring, bronze thrust washer, lock nut | 6 sets |
| Pivots | Bearing balls 5 mm (M5) and 8 mm (cell triangles) in cone seats | 2 + 12 |
| Focusers | 1.25 inch non-rotating helical focuser, flange mount, 20.5 mm travel, 4 mm per turn; rev H requirements (DC-002/003/005): preloaded drawtube guide, wander ≤ 0.005 mm and tilt ≤ 0.5 arcmin per axis, axis square to the carriage datum within 2 arcmin, two 3 mm dowels, V-seat with top clamp; rev M (OI-034, REQ-ME-011): the clamp plunger is worked by a 22 mm T-lever on a 3.5 mm shank, 46 mm from the eyepiece axis, 20 mm radially clear of the focus ring (gloved hand) | 2 |
| Fasteners | ISO 4762 cap screws M2 to M6, ISO 10642 countersunk screws, ISO 4026 to 4028 set screws, ISO 8734 dowel pins | see `Backup Files/CAD revisions/rev H/Fasteners_revH.csv` |

The carriage body, back plate, carriage plates, brackets, cells, yokes and hubs are machined aluminium.

## 2. What was wrong before

This is the audit of the earlier Blender model, system by system.

| System | Finding |
|---|---|
| Eye-spacing slide | The carriage plate sat between two sloped strips that did not hold it: it could lift straight off. No bearing surfaces, no preload. |
| Eye-spacing drive | Pinion shaft had no bearings and nothing to keep it in place. Racks were not fixed to anything definite. No travel stops, no scale, nothing to hold the setting. |
| M4 mount | A pivot ball and two 70 mm screws pushing at 45° on the cell, with no spring or pull screw. Nothing held the cell against the screws. |
| M5 merge mount | Pivot ball, two screws and a compression spring that pushed the same way as the screws. Again nothing pulled the cell onto its three points. |
| M3 stage | Three push screws and a pull bolt, but nothing stopped the holder turning about its own axis, which swings the beam sideways. |
| M2 tilt stage | The cell was located sideways only by a bolt in a clearance hole. A 0.1 mm sideways shift of M2 costs 46 nm of coma, so this would not hold collimation. The spacing ring had no defined mechanism. |
| M1 cell | Rocker bars sat on ball-ended bolts and could spin or roll over; triangles could spin on their pivots. |
| Focusers | Drawn with about 6 mm of travel each way. |

## 3. How each mirror is held and adjusted (revision B)

| Mirror | Held by | Adjusted by | Kept in place by |
|---|---|---|---|
| M1 | 18 PTFE pads on 6 triangles on 3 rocker bars; 4 edge supports at the centre-of-gravity plane; 4 safety clips | 3 collimation bolts M10 × 1 at 111 mm radius: 21 arcmin per turn | Each rocker bar hinges on a pin in a yoke; a 150 N spring holds the yoke against its bolt; a guide pin stops the yoke turning; lock nuts |
| M2 | Cell with front lip and 3 silicone pads | Tilt: 3 fine screws at 32 mm radius, 18 arcmin per turn. Spacing: ring nut, 1 mm per turn, ±5 mm. Centring: 4 spider nuts | Spherical washer seat fixes the cell sideways; sprung pull bolt; keyed sleeve cannot turn; pinch screw locks the spacing |
| M3 | Bonded to a 45° stalk on 3 silicone pads | 3 fine screws at 18 mm radius, 32 arcmin per turn | Cone, vee and flat seats fix position and stop rotation; sprung M6 pull bolt |
| M4 | Bonded to a cell on a bracket on the carriage floor | 3 push screws and a pull screw (set once on the bench) | Disc springs under the pull screw; lock nuts |
| M5 | Bonded to a cell on the carriage body | 2 differential adjusters at right angles: vertical merge 8.6 arcmin per turn, horizontal 7.2 | Pivot ball in cone seats; one tension spring at the centroid of the three points |
| M6 | Bonded to a cell behind the turret cover | 3 push screws and a pull screw (set once on the bench) | Disc springs; lock nuts |
| Eyepiece | Helical focuser on the turret | 20.5 mm of travel, 4 mm per turn | Brass compression ring |
| Eye spacing | Two carriages on preloaded guide blocks | One knob under the bridge: 95° of turn for the full 56 to 76 mm | Wave-washer friction; stops at 55.5 and 76.5 mm |

## 4. Checks and results

### Solid-model checks (FreeCAD, at 56, 65 and 76 mm eye spacing)

| Check | Revision A | Revision B |
|---|---|---|
| Interference between any two solids | none in 477 solids | none in 482 solids |
| Mechanical parts inside the light path (27 mm field plus 1 mm) | none | none |
| Mirrors intruding into a beam they do not belong to | none | none |
| Closest part to the beam | focuser drawtube, 1.25 mm (set by the 1.25 inch format) | 1.28 mm |
| Carriage body to the beam | 3.7 mm | 3.7 mm |
| Closest hardware to the sideways (M3 to M4) beam | 4.6 mm, carriage body | 3.5 mm, an M6 cover screw (M6 now sits lower) |
| Left rack to the right carriage | **0.00 mm: rubbing** | 1.00 mm |
| Two carriage plates at 56 mm | 2.0 mm | 2.0 mm |
| Two M4 cells at 56 mm | 2.7 mm | 2.7 mm |
| Vertical merge screw to the lower rail | 2.0 mm | 2.0 mm |
| Travel stops | 55.5 and 76.5 mm | 55.5 and 76.5 mm |
| Rack still in mesh beyond the pinion at the ends of travel | 10 mm | 10 mm |
| M2 tilt and spacing hardware outside the 138 mm obstruction | none | none |
| M1 safety clips | start at 203.8 mm radius; clear aperture ends at 203.2 mm | same |

**Revision H (DC-004, DC-009), at 54, 65 and 76 mm.** Stops at 54.0 and 76.5 mm. At 54 mm: guide blocks L/R
1.10 mm (the smallest), carriage plates 2.0, M4 cells 3.0, left rack to the right carriage 1.0, carriage
bodies 4.0 mm. Closest part to the beam: focuser drawtube 1.25 mm (unchanged). The new back-plate ribs clear
every moving part by 0.5 mm or more (shutter 0.5, carriage plates, guide blocks, pointer and lower bearing
plate 1.0, turret 1.04 mm). The M3 merge hardware is 13 mm or more from the beam. Focus at 54 mm: an eyepiece
up to 4.5 mm inside the image position is reachable (rev G at 56 mm: 5 mm).

### Focus travel against the eyepiece barrel

The eye-spacing travel moves the image 4.5 mm inward at 56 mm and 5.5 mm outward at 76 mm. On top of
that an eyepiece needs about 5 mm either way for eyepieces that are not parfocal and for the observer's
eyesight.

| Case | Revision A | Revision B |
|---|---|---|
| Travel available, inward / outward | 6.5 / 9.0 mm | 9.5 / 11.0 mm |
| Travel needed, inward / outward | 9.5 / 10.5 mm | 9.5 / 10.5 mm |
| 56 mm eye spacing, eyepiece 5 mm inside the image position: barrel to M6 | about 1 mm, and the focuser could not reach it | 5.9 mm, reachable |
| 56 mm eye spacing, eyepiece 8 mm inside | **contact with M6** | 3.0 mm, beyond the focuser's travel |

In revision A an eyepiece with an ordinary 29 mm barrel would have run into M6. Moving M6 6 mm closer to
M5, and the focal plane 6 mm further from M6, removes the conflict without touching the curved mirrors.

### Is each adjuster fine enough?

The test is how many degrees of knob rotation equal the step the adjustment must resolve. Under 3° is
called too coarse. The steps come from the ray-traced sensitivities.

| Adjustment | Step it must resolve | Revision A | Revision B |
|---|---|---|---|
| M1 collimation bolts | 0.5 arcmin of tilt (coarse; M2 does the fine work) | 8.7° | 8.7° |
| M2 tilt screws | 0.25 arcmin (keeps axial coma under 8 nm) | 5.0° | 5.0° |
| M2 spacing ring | 0.024 mm (focus within 1 mm) | 8.5° | 8.5° |
| M2 centring nuts | 0.05 mm | 22° | 22° |
| M3 tilt | 1.4 arcmin (image within 0.3 mm of the eyepiece axis) | 16° | 16° |
| M4 and M6 push screws | 1 arcmin (bench setting) | 4.4° and 5.9° | 4.4° and 5.9° |
| M5 merge, vertical | 0.12 arcmin (3 arcmin at the eye at 528×) | **1.0°: too coarse** | 5.0° |
| M5 merge, horizontal | 0.24 arcmin (5 arcmin at the eye at 528×) | **2.4°: too coarse** | 12° |
| Eye-spacing knob | 0.5 mm | 4.8° | 4.8° |
| Helical focuser | 0.05 mm (a quarter of the depth of focus) | **1.5°: too coarse** | 4.5° |

With plain fine-thread screws, one turn of a merge screw would have moved the image 18° at the eye at
528×. The differential adjusters bring that to 3.6°.

### Preload against weight

| Spring | Preload | Weight it must beat | Factor |
|---|---|---|---|
| M1 collimation springs, each of 3 | 150 N (revision A: 100 N, factor 2.9, **too low**) | 35 N | 4.3 |
| M2 pull-bolt disc springs | 150 N | 10 N | 15 |
| M3 pull-bolt spring | 48 N | 3.2 N | 15 |
| M5 tension spring | 6 N | 0.26 N | 23 |
| M4 and M6 disc springs | 40 N | 0.44 N | 90 |

### The guide blocks must be preloaded

If the guide blocks had 5 µm of clearance, a carriage could rock by 22 arcsec, which moves the image
18 µm: 6 arcmin at the eye at 528×, and it would not repeat. The rails and blocks are therefore specified
in a light-preload class, with two blocks per rail under each carriage. The back plate and both carriage
plates must be the same aluminium alloy so the rail spacing and the block spacing grow together with
temperature.

## 5. Second pass: what else was looked at

| System | Result |
|---|---|
| Light sealing of the moving turrets | A flap on each turret slides over the bridge top (0.6 mm gap); a pleated seal sits between the turrets. Adequate; modelled. |
| Eye-spacing scale | **Missing.** An observer could not return to a known setting. Added in revision B. |
| Spider stiffness (M2 sag between horizon and zenith) | Estimated by hand: 0.2 arcmin of tilt and under 0.01 mm of shift, about 6 nm of coma, the same in both telescopes. Acceptable. |
| Carriage flexure under the eyepiece's weight | The M4 bracket's floor has a rib for this. Both carriages see the same gravity, so the two images move together. Estimated by hand; not yet by finite elements. |
| Access to the adjusters | M1, M3, merge and eye-spacing from the rear; M2 from the tube mouth; M4 and M6 only on the bench, by design. |
| Fan to collimation knob clearance | The Blender check caught the new 38 mm knobs 8.0 mm from the fans. Changed to 34 mm knobs: 10.0 mm. |
| Eyepiece body width | Two 46 mm eyepiece bodies are 10 mm apart at 56 mm eye spacing. Eyepieces wider than 54 mm cannot be used as a pair at the smallest spacing. This is a limit of the format, noted here. |
| M2 spacing range | ±5 mm available; about ±4 mm is needed to follow the tolerance on the primary's radius. |

## 6. Recommendations, and what was done about each

Every recommendation below has been carried out in revision B and checked again.

| # | Recommendation | Done | Verified by |
|---|---|---|---|
| 1 | Re-proportion the eyepiece diagonal: M5 to M6 56 mm (was 62), M6 to focal plane 70 mm (was 64) | `optics_design.py`, `rt_gb16.py`, CAD and Blender model all use 56 / 70 | Barrel to M6 5.9 mm at the worst case; M6 stays out of the M4 to M5 beam; optical design re-run: still upright, M6 needs 31.2 × 58.6 mm of its 35 × 62 mm; ray-trace verification re-run with identical image quality |
| 2 | Longer-travel, finer focuser: 9.5 mm in, 11.0 mm out, 4 mm per turn, mounting face 35 mm below the shoulder | Focuser re-drawn in CAD | Travel table above; 4.5° per focus step |
| 3 | Differential merge adjusters, 0.05 mm per turn | In the CAD parts list | 5.0° and 12° per merge step |
| 4 | Separate 1 mm spacer under each rack, instead of a seat on both carriage bodies | Two spacer parts added, seats removed from the body | Rack to opposite carriage 1.00 mm |
| 5 | Stronger M1 collimation springs, 150 N | Parts list changed | Factor 4.3 |
| 6 | Add an eye-spacing scale and pointers | Scale strip on the back plate, pointer on each carriage plate | In the interference check |
| 7 | Specify preloaded guides and one alloy for the three plates | Written into the parts list and section 4 | By specification |
| 8 | Smaller M1 collimation knobs, 34 mm | CAD changed | Blender check: 10.0 mm to the fans |
| 9 | Make the Blender model match the CAD | The Blender build now imports the CAD parts (494 in revision C) and builds only the optics, structure and mount itself | Ray cast through the Blender model: no unexpected obstruction; mechanical checks: all pass |

### What changed in the rest of the design

| Item | Before | Now (revision C, with the bridge joint) |
|---|---|---|
| Optical tube assembly mass | 73.2 kg | 75.0 kg |
| Complete instrument | 208 kg | 210.3 kg |
| Centre of gravity (trunnion position) | 262 mm in front of the primary vertices | 251 mm |
| Tip-over angle, azimuth bearing moment | 18.6°, 290 N·m | 18.5°, 296 N·m |
| Eyepiece focal point (telescope frame, mm) | (±32.5, 102.5, −208.5) | (±32.5, 101.2, −215.1) |
| Rear face of the fold-optics module | 14 mm behind the bridge box | 26 mm behind the bridge box |
| Image quality, magnification, field | | unchanged |

Revision D, in which every mass comes from a CAD solid or a catalogue, moved these figures again:
tube assembly 81.2 kg, complete instrument 220.8 kg, trunnion axis 233 mm in front of the primary
vertices, tip-over angle 17.5°, azimuth bearing moment 323 N·m. `docs/Assembly_Model.md`, section 5,
says where the difference comes from.

Revision E, with the drives designed: tube assembly 81.2 kg (unchanged), complete instrument
228.0 kg, tip-over angle 16.9°, azimuth bearing moment 345 N·m.

Revision F, with the control system and the new casters: tube assembly 81.9 kg, complete instrument
238.4 kg, tip-over angle 17.6°, azimuth bearing moment 348 N·m.

Revision G, with the wiring of the tube and the mains adaptor on the pier: tube assembly 82.2 kg, complete
instrument 240.8 kg, tip-over angle 17.7°, azimuth bearing moment 349 N·m. In the tube it adds a junction box
on the rear of the bulkhead, a temperature sensor on the back of each primary, a film heater on the back of
each secondary and their leads; none is in the light path, and nothing in the mounts of the optics changed
except a 3 mm hole for the heater lead in the back plate of each secondary cell.

## 7. Assembly and alignment sequence

1. Bond each flat to its cell on three 1 mm silicone pads. Bond M3 to its stalk.
2. On a bench, screw both rails to the back plate against a ground straight edge, parallel within 0.02 mm. Fit the blocks, carriage plates and stops. The carriages must run freely with no shake.
3. Dowel and screw the carriage bodies to the plates. Fit the M4 brackets and the M6 covers.
4. Set M4 and M6 square within 1 arcmin with an autocollimator or a laser jig, then tighten the lock nuts.
5. Fit the pinion block and the racks. Put both carriages at 65 mm on the scale before meshing the racks. Set the friction.
6. Fit the M3 stages. Slide the module into the bridge box and screw the back plate down. Fit the lower bearing plate and the knob from below.
7. On the telescope: aim each primary at its secondary with the three collimation bolts, to within 1 arcmin per axis of the optical-axis reference, measured about the M1 optical axis (not its edge), before the M2 steps; record the value (P4-OPT-1, D-013; tolerance set dvp/stage2/tolerances_revC.json). Centre and tilt each secondary on a star until the image is free of coma. Set the spacing ring so focus falls at mid travel.
8. With the M5 adjusters, bring each star image to the centre of its eyepiece; lock the thin nuts and press on the caps (rev H, DC-001: M5 is a factory setting). Set the M3 pivot screw so both merge adjusters are mid-travel and lock its nut. The user then merges the two images with the two M3 merge knobs on the back plate.
9. Run the eye spacing from 54 to 76 mm (rev H, DC-004) and confirm the images stay merged at high power.

### 7a. Revision J additions to the sequence (`dvp/stage3/integration/revJ_mech/README.md`)

- **Step 2 (P3-DET-8, P3-STR-21).**
  - Rails and blocks are class P.
  - After the straight-edge setting, line-ream the rail screw holes through rail and back plate together, and fit the fitted screws `Scr_RailFitted_*` (ISO 7379 M3, 4 mm shank).
  - The fitted screws are not clamping: the 8 mm plate leaves about 3 mm of thread, and the bolt-line screws do the clamping.
- **Step 3 (P3-TUB-3).**
  - The carriage plate is a monolithic flexure stage. Wire-EDM the 0.6 mm slots before anodising; the blade detail and its FE are an open item.
  - **Left carriage:** screw on the two lock plates across the slots before the carriage body is doweled.
  - **Right carriage:** fit the push lugs, the two actuator brackets, the two captive steppers (DRV3 x, DRV4 y) and the two home switches.
  - Run the stage to home and set the actuator tips 0.35 mm off the lugs; the blades preload the platform onto the tips.
- **Step 6 (P3-DET-7).** Eyepiece pairs are matched: barrel diameters within 0.004 mm (was 0.01).
- **Step 7 (P3-TUB-2).**
  - Each primary cell now stands on its own base, a 26 mm ring with three forked legs and four pads on the bulkhead.
  - Bolt the base down on its pads before the yokes. The inboard pads sit in ±15 mm radial slots: match-drill and pin at assembly once the mirror is centred (open item).
  - Fit the jet plate after the base. Its notches clear the legs by 1 mm, and a foam strip seals them.
- **Step 7 (P3-DET-10, P3-DET-1).**
  - The M2 shroud now ends at a bonded front collar.
  - The low-emissivity cap (0.8 mm, natural aluminium) is bonded over the rear of the M2 cell. The heater and sensor lead passes through its grommet.
- **New step 10 (P3-TUB-3).** Calibrate the fine stage with the firmware procedure: altitude × temperature table, factory record (`firmware/README.md`).

## 8. The joint between the bridge box and the bulkhead (revision C)

In the earlier models the bridge box only touched the back of the telescope: there was no flange, no
fastener and nothing to locate it. It carries both M3 mirrors, the eye-spacing slide and both eyepieces,
7.4 kg in all with two 0.4 kg eyepieces, so it needs a proper joint.

![Bridge box on the bulkhead](../cad/out/views/12_bridge_joint.png)

### What the joint has to do

The bridge was moved as one rigid body in the ray trace (`scripts/rt_bridge_joint.py`) to see which
movements matter.

| Movement of the whole bridge | The two images move apart (at the eye, 528×) | Both images move together |
|---|---|---|
| Roll about the tube axis, 1 arcmin | **47 arcmin, vertically** | none |
| Pitch or yaw, 1 arcmin | none | 124 µm (yaw also puts 0.14 mm of focus difference between the eyes) |
| Shift across or up, 0.1 mm | none | 100 µm |
| Shift along the tube, 0.1 mm | none | none |

Only roll separates the images, because the two M3 mirrors sit 235 mm either side of the centre and move
in opposite directions. One arcsecond of roll is 0.78 arcmin at the eye at 528×, so the 15 arcmin
vertical limit is reached at 19 arcsec and a comfortable 3 arcmin at 3.8 arcsec. Everything else only
re-points the instrument slightly.

### The joint

| Element | What it is | What it fixes |
|---|---|---|
| Flange | 8 mm thick, 18 mm wide, all round the front of the box; welded to the box from the inside only, so the outside corner stays clear for the screw heads; its face machined flat within 0.05 mm after welding and stress relief | Pitch, yaw and position along the tube: the flange face sits on the machined rear face of the bulkhead |
| Two dowels | 8 mm (ISO 8734, m6), pressed 10 mm into the bulkhead at the two ends, 618 mm apart; one in a reamed hole in the flange, one in a slot that points at the first | Position across and up, and roll. The slot lets the box and bulkhead expand without strain |
| Sixteen screws | ISO 4762 M6 × 20 on small-series washers (ISO 7092), into thread inserts in the bulkhead, 6 N·m: seven along the top, seven along the bottom, one at each end | Clamp the flange down so that friction carries every load |

Both dowels sit 30 mm above the centre line, so the box cannot be fitted upside down. The box and the
bulkhead must be the same aluminium alloy. The bridge can be taken off for service and put back on its
dowels.

![The joint from one end](../cad/out/views/13_bridge_joint_end.png)

### Checks

| Check | Result |
|---|---|
| Solid model, revision C: interference / parts in the light path | none / none, 516 solids, at 56, 65 and 76 mm eye spacing |
| Flange seated on the bulkhead (Blender model) | gap 0.00 mm; all 16 screws and both dowels end 10.0 to 10.4 mm deep in the 12 mm plate |
| Flange to the M1 collimation knobs | 9.4 mm at the closest knob (finger room needs 8 mm); screws and washers at least 14 mm |
| Flange to the cooling fans | 50 mm |
| Load with the tube horizontal | 72 N of shear and 6.6 N·m of moment (centre of gravity 92 mm behind the bulkhead) |
| Clamp force and slip | 16 × 5 kN = 80 kN; friction holds 12 kN: 166 times the weight, 55 times at 3 g |
| Extra screw load from the moment | 8 N per screw, 0.16 % of the preload: the joint never opens |
| Pressure of each washer on the flange | 82 MPa, well under the yield of 6061-T6 (about 275 MPa) |
| Putting the bridge back on its dowels | 10 µm of play over 618 mm is 3.3 arcsec of roll: 2.6 arcmin at the eye at 528×, inside the limit before any re-merging |
| A 5 N sideways push on one eyepiece | twists the box about 0.2 arcsec: 0.1 arcmin at the eye (hand estimate, with the box's torsional stiffness taken at a tenth of its closed-section value) |
| Bending of the 12 mm bulkhead under the bridge's weight | the bridge nods about 1.3 arcsec between zenith and horizon; both images move together by 3 µm and not apart (hand estimate: plate strips above and below the flange as clamped beams) |
| Ray cast through the Blender model | no unexpected obstruction |

The joint adds 0.7 kg. The centre of gravity moves 3.6 mm further rearward and the trunnions follow it.

## 9. What this does not yet prove

- **The bulkhead itself.** The joint is as good as the plate it bolts to. The hand estimate above says the 12 mm bulkhead is stiff enough by a wide margin, but the bulkhead and housing, with their fan and beam openings, have not had a finite-element check.
- **The weld.** Welding distorts. The order matters: weld, stress-relieve, then machine the flange face and ream the dowel hole and slot in one setting. The first boxes should be measured before the process is fixed.
- **Stiffness under load.** Deflections are hand estimates. The carriage body and back plate want a finite-element check with an observer leaning on an eyepiece.
- **Tolerances.** The CAD model is nominal. There are no toleranced drawings yet, and hole positions and thread engagement have not been detailed.
- **Feel.** Whether merging at 528× is comfortable with 0.05 mm per turn, and whether the differential adjusters are free of backlash, needs a prototype.
- **Sourcing.** A catalogue helical focuser with 20.5 mm of travel and a 4 mm lead in a body only 21 mm tall may not exist; it may have to be made.
- **Bonding.** Pad sizes for the silicone bonds are conventional values, not calculated for thermal stress.
- **Gears.** The rack and pinion are modelled as pitch surfaces; tooth strength is not an issue at these loads but backlash has not been set.
