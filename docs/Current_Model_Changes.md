# The current model: what changed after revision M

22 December 2026, last changed 27 December 2026. The model pair in `model/` (`GB16_Binocular_Telescope.blend` and `.FCStd`) is revision M with six rounds
of detail and design changes made since, plus the plate-solving camera (rounds 7 and 8), the hand controller's lead (round 10), the quick-release carbon cage (round 11), the safety loop with the camera's cable relief (round 12), the catch of the red lock (round 13), small corrections (round 14) and the parts chosen on 27 December 2026 (round 15). This note lists those changes, gives the new parts list and mass budget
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
| 7 | **Plate-solving camera** on the outer side of the left front ring, aimed with the telescope (section 1.1); bottom balance bar and its two screws removed, top bar thinned from 18.8 to 11.8 mm | +0.58 kg camera package, −0.51 kg balance bars: tube +0.05 kg, then 0.10 N·m out of balance |
| 8 | **Camera bracket and leads corrected** (26 December 2026): the camera package moved in 19 mm so that the bracket sits on the left front ring, with two M4 × 16 screws in tapped holes; the 24 V lead runs through a gland in the side of the housing shell and a 6 mm hole in the bulkhead to the junction box at the back; the plugs seat in their sockets; the Raspberry Pi and converter-box screws are drawn | +0.02 kg; 0.16 N·m out of balance; 6 more parts |
| 10 | **Hand controller's lead connected** (26 December 2026; round 9 was the joints list and changed no part): the coiled lead runs from the boot of the hand controller to a right-angle plug in a new M12 panel socket on the front of the fork's beam, 68 mm outboard of the cradle's centre; the lead inside the beam ends on the back of that socket; the beam's 7 mm hole behind the cradle, where nothing could be plugged in, is replaced by a 12.2 mm hole at the socket. Socket and plug are estimates until the hand controller is chosen: they need 6 contacts (J13 pins 1 to 6) | +0.014 kg on the fork, nothing on the tube; 2 more parts |
| 11 | **Quick-release carbon cage and camera** (26 December 2026, section 1.2): the 34 screws between the carbon tubes and the white housing are replaced by six cam levers and two locating pins; the secondary heaters' leads and the camera's power lead connect by themselves; the camera also lifts off alone with one hand knob; red altitude service lock in the left fork arm; front balance bar replaced by a bar on the back of the bulkhead | tube +1.5 kg, fork +0.1 kg; 0.31 N·m out of balance; 2,193 parts (was 2,144) |
| 12 | **Safety loop and camera cable relief** (26 December 2026, section 1.3): a switch at each of the six cage clamps and one on the red altitude lock, in one closed loop that switches both motors off; bend-relief boot and cable clamp on the camera's lead | tube +0.06 kg, fork +0.04 kg; 0.36 N·m out of balance; 2,239 parts (was 2,193) |
| 13 | **Catch for the red lock** (26 December 2026, section 1.4): the pin locks with a quarter turn and cannot be pulled out; two faults of the old pin corrected; strength of the stop calculated | +0.003 kg; balance unchanged; 2,242 parts (was 2,239) |
| 14 | **Small corrections** (26 December 2026, section 1.5): room for the glue between carbon tubes and their rings, missing tapped holes, foot knobs, old label text | −0.09 kg; 0.60 N·m out of balance (was 0.36); 2,244 parts |
| 15 | **Chosen parts** (27 December 2026, section 1.6): ODU tube connector on a collar of the encoder cup, HIWIN guide blocks with light preload, five chosen eyepiece pairs instead of six generic ones | tube −0.01 kg, fork +0.04 kg, base −1.04 kg; 0.57 N·m out of balance; 2,223 parts (was 2,244) |

The scripts for each round are in `scripts/realism_upgrade/` (round 6: `round6_finder_removal/`; round 7: `round7_plate_solver/`; round 8: `round8_camera_mount/`; round 10: `round10_handset_lead/`; round 11: `round11_cage_quick_release/`; round 12: `round12_safety_loop/`; round 13: `round13_lock_catch/`; round 14: `round14_small_corrections/`; round 15: `round15_chosen_parts/`). The model pairs from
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
| Bracket and shoe | 6061, black anodised: the shoe stays on the front ring (two M4 × 12 screws), the bracket with the 6 mm camera shelf sits on its three balls under one hand knob (round 11) | 392 g |
| Small parts | screw-in rubber lens hood, camera ribbon, 24 V lead (1.5 m in two parts) with three clips, two M8 snap-in connectors, connector block and holder at the cage joint, screws | the rest |
| **Total** | | **0.84 kg** (0.60 kg before round 11) |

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

### 1.2 Quick-release carbon cage (round 11)

The cage is the two carbon tubes, the front bridge, both secondary mirrors and the camera: about 22 kg, a two-person lift. It
comes off the white housing in one piece, without tools and with no loose parts.

**What holds it.** Three cam levers per tube (`Cage_Clamp_*`, 63 mm lever, M6 T-head bolt, disc springs, about 1.3 kN each [CALC]) on lugs
outside the housing wall. Six lapped stainless pads touch metal to metal; a foam ring seals the 0.5 mm gap around them. Two 10 mm
hardened pins (`Cage_LocatorPin_*`), 980 mm apart, sit in a 90° notch on the left and against a flat on the right. They carry the weight
while the levers are closed and bring the cage back to the same place.

**What connects by itself.** The secondary heater and sensor leads, through five spring contacts per tube, and the camera's 24 V lead, through
an M8 connector mounted on both sides: the socket in a block screwed to the white housing (`PSC_Joint_Block`), the plug in a holder on the
cage flange (`PSC_Joint_Holder`) with a rubber bush that lets it find its centre. It goes in over the last 7 mm, after the pins have caught.
The block takes the place of the former cable gland.

**Camera alone.** Pull its plug at the converter box, undo the hand knob (`PSC_Knob`, five turns), lift it off. Three grooves on three
8 mm balls bring it back to the same direction.

**Taking the cage off.** 1. Switch the power off. Tube level; push the red altitude lock (`Alt_ServiceLock`) in and turn it a quarter clockwise until it clicks; then turn the tube nose-up by hand until it rests on the pin. 2. Two people hold the cage. 3. Open the six levers, bottom ones
first, and turn each bolt a quarter. 4. Lift 0.4 mm and pull straight forward. **Putting it back:** the reverse, top levers first; turn
the lock back and pull it out before slewing.

**Why the lock.** Without the cage the tube is 153 N·m heavy at the back, against 36 N·m of clutch: unlocked, it would swing. Since round 12
the motors are off while the lock is in or a clamp is open (section 1.3), but **the motors never hold the bare tube**: only the cage or the lock does.

| Check | Result |
|---|---|
| Sag at the horizon (finite elements of the whole cage, 26 December) | 32 to 36 µm and 7 to 8″ (16 µm and 3″ with the 34 screws); limit for the secondary's centring 50 µm. Both sides sag alike |
| Settling with the real stiffness of the joint | 0.722 s instead of 0.720 s |
| Cage back 10 µm off (ray trace) | both images move together by 2.9″, none apart; image quality unchanged (Strehl 0.997) |
| Cage back turned by 2.6″ (12 µm across the pins) | images 15′ apart at the eye at 528×, the limit |
| Repeat of the pins | 1 to 2 µm expected. **An estimate: measure it on the first article** |
| Pulling the cage off, 0 to 80 mm forward | clear of everything that stays |
| Clamp force against the load | about 12 times at the top levers |

### 1.3 Safety loop, and the camera's cable relief (round 12)

**Untested on real hardware.** Everything in this section is a design. The program ran on a PC only, no switch, board or clamp has been
built. The functions that switch the real motor drivers are written, but have only met simulated chips. Do not rely on it for safety: see [STATUS.md](STATUS.md#safety-read-this-before-using-the-design).

**What it does.** Both motors switch off when any of the six cage clamps is open, not hooked or gone, when the red lock is pushed in, and when
the loop's wire is broken, shorted to the frame or unplugged. They stay off until everything is closed and Resume is pressed; pressing it moves
nothing. If the tube is more than 3° from level, or its angle is not known, the buzzer sounds without a pause and the message is
"CAGE LOOSE: close the clamps, do not lift it off", because the lock can only be pushed in with the tube level.

**How.** One 12 V wire runs through seven normally-closed switches (Omron D2HW class, sealed) and holds an input on the control board. When the
current stops, the board takes the enable signal away from both motor drivers with its own logic, without the program; the program sees it as well, latches it
and tells the user (`docs/Control_System.md`, section 9).

- **Clamp switches** (`Sw_CageClamp_*`, in the lugs on the housing, so no wire crosses the joint). The clamp's bolt pulls on a floating ring in the
  lug. Only a closed, hooked clamp lifts the ring 0.6 mm and frees the switch; a 60 N wave spring pushes it back as soon as the clamp lets go.
- **Lock switch** (`Sw_AltLock` in `Alt_Lock_SwitchBlock`, on the outside of the left arm). Its plunger stands in a groove of the pin only when the lock is
  pulled right out; the first 1 to 2 mm of pushing it in opens the contact.

**Why stopping is enough, and what it does not do.** The worm drives lock themselves, so switching the motors off does not let the tube go. What would slip
without the cage is the altitude clutch (36 N·m against about 150 N·m), with the motors on or off. The motors therefore stop at the first open clamp, while
the other five still hold. The loop does not catch a tube whose cage has been taken off without the red lock.

**It is one channel, not a certified safety function**: a contact that sticks closed is not noticed. Check it at every assembly: open each clamp and push the lock in, and see that the motors go off.

**Camera cable relief.** A ribbed 34 mm rubber boot on the camera's plug and a cable clamp with a rubber sleeve (`PSC_Relief_*`), bonded to the carbon tube
125 mm below the plug: a pull on the cable ends at the clamp, and the cable cannot fold at the plug. The loop between them leaves enough slack to pull the plug. A small clip holds the camera's flat cable
at the Raspberry Pi case. The camera still comes off with its one plug and the hand knob.

### 1.4 Catch for the red lock (round 13)

**Calculated only, never built or tested**: see [STATUS.md](STATUS.md#safety-read-this-before-using-the-design).

**Why.** The parts list called the pin captive with a ball detent, but none was modelled: it could have worked its way out. Two more faults came up. Pushed right in, its tip ran 1 mm into the tube's
flange, and with the tube exactly level the stop's rubber pad was in its way. The pin now sits 4° further round the same 80 mm circle, is 3 mm shorter, and goes in with the tube level (−5° to +2°).

**How it works.** Push the pin in 22 mm and turn it a quarter clockwise until it clicks. A guide screw (`Scr_AltLock_Guide`) in the block on the arm runs in an L-shaped slot in the pin: turned, the pin cannot slide back;
open, it cannot be pulled right out. A spring ball (`Alt_Lock_SpringBall`) gives the click in both positions but does not carry the lock. The white line on the knob points up when open and towards the eyepieces when locked.
The motors go off in the first 1 to 2 mm of the push and stay off in every position but fully open.

**Then let the tube rest on the pin**: turn it nose-up by hand until it stops, before any cage clamp is opened. Otherwise it drops through about 2°. That knock is roughly estimated at 480 N·m, more than the 400 N·m the stop has been
calculated for.

**Strength of the stop.** The dog on the tube's flange carries 400 N·m in calculation, against 153 N·m for the bare tube, also with loose screws. That is for a tube that rests on the pin, not one that falls onto it. No change was needed. Not tested.

### 1.5 Small corrections (round 14)

**Calculated and drawn only, nothing built or tested.** The glue, the glue joint and the cart are untried.

| What was wrong | Now |
|---|---|
| Carbon tube and the bores of its flange and front ring had the same diameter: no room for glue; the tube's end touched the housing | bores 448.6 mm, 0.3 mm glue line drawn (`Tube_Glue_*`), tube end 1 mm clear. 33 mm of glue length is enough with a soft toughened epoxy, −25 to +55 °C; the epoxy on the buying list is stiffer and needs a test ring first |
| Screw of the eye-spacing knob's extension held on 1.5 mm | 6.9 mm into a tapped hole in the shaft |
| Weather shield's screws had no holes in the beam | two M4 holes tapped in the 6 mm floor, no rivet nuts |
| Hub cover's holes 5.1 mm; legs 2 and 3 without end-cap holes; cable clamp's base without tapped holes | 4.2 mm for M5; 3.3 mm for M4; 2.5 mm for M3 |
| Rear cover's posts and studs without threads; foot knobs 2 and 3 loose on their rods | threads drawn; knobs fit the rod, spring pin noted |
| "LIFT POINT 80 kg" still beside the handles | removed (the handles are rated 185 kg) |
| Damper notes with the old settings | new starting values: 5.0 Hz / 0.15 sideways, 11.0 Hz / 0.15 up and down |
| Front plate with hair-thin remains of the 34 old screw holes | same plate, drawn cleanly |

**Cart for a tube without its cage.** Two more pads under the back of the housing make it stable: `cad/out/GB16_Cart_revN.*`, made by `cad/gb16_cart_revN.py`. The released cart
(`cad/gb16_cart.py`) is unchanged and must not carry a tube without its cage. With the new pads the tube's centre of gravity lies 83 mm inside their rear edge. Calculated only.

**Kept as it is:** the dew hood's handle screws hold on 5.5 mm (rule 6.0); a longer screw would come through the handle.

### 1.6 Chosen parts (round 15)

The owner chose these on 27 December 2026. **Nothing has been bought, built or measured.** Sizes are from the makers' data sheets unless marked.

**Tube connector** (`Alt_QD_*`). ODU MINI-SNAP series F size 3, 24 contacts, watertight: panel receptacle G83F1C-P24LFG0-0000 and right-angle plug W43F1C-P24MFG0-700S.
The receptacle is about 20 mm longer behind its panel than the generic one drawn before, and the clip behind it may not move, because it sets how far the tube's wires twist. So the encoder
cup (`Alt_BearingCover_L`) got a 35 mm collar that carries the connector 18.5 mm further out, on a 4 mm panel; its bore is 27 mm (was 24), so the cup still slides off over the receptacle, and the twist clip is 26.9 mm.
The plug sticks out 33 mm further. Its orange ring is gone: **pull the grooved sleeve straight out**; the label says so. The plug needs a separately ordered bend relief (703.023.208.965.060). The nut takes 6.5 N·m.
By calculation the collar carries a 500 N knock on the plug at about a ninth of the metal's strength, but the maker gives no side load for the plug itself: do not lift or push the telescope by it.

**Guide blocks** (`IPD_GuideBlock_*`). HIWIN MGN9C, class P, light preload Z1: no maker sells medium preload in this size. Same size and mass. 94.4 % of units then meet every alignment limit at every corner, against
the project's 95 %. **This is a deviation the owner accepted, not a pass.** It is a calculation; no block has been measured.

**Eyepieces**, a pair of each:

| Pair | Body | Seat in the tray | Magnification, field | Note |
|---|---|---|---|---|
| Celestron Omni 40 mm | not published, drawn 44 mm | 45.2 mm, **PROVISIONAL** | 132×, 17.6′ | measure a sample before the tray is machined |
| Tele Vue Plössl 32 mm | 40.6 mm | 41.8 mm (was 38.2) | 165×, 17.6′ | height estimated |
| Tele Vue Panoptic 24 mm | 48.3 mm | 49.5 mm (was 47.2) | 220×, 17.6′ | drawn in the focusers; height estimated |
| Celestron Ultima Edge 15 mm | 45 mm | 46.2 mm, new, in the old 19 mm place | 352×, 12.8′ | |
| Celestron Ultima Edge 10 mm | 36.5 mm | 37.7 mm, in the old 13 mm place, hole 32.4 mm | 528×, 9.6′ | the published 14.7 mm field stop and 60° field do not agree: 60° would give about 7′ |

The old 10 mm place in the tray stays plain. Dust caps and stickers follow. The 24 mm pair misses two limits of `docs/Eyepiece_Purchase_Spec.md` by a little (eye relief 15 mm against 17, body 0.3 mm too wide), and no maker sells
any of them as matched pairs, so they have to be measured and paired. The heater strap has to close on bodies from 36.5 to 48.3 mm.

## 2. Parts list

| File | What it is |
|---|---|
| `cad/out/BOM_revN.csv` | the instrument: 694 lines from the model plus 26 lines with no solid (carried over from rev M), same columns as `BOM_revM.csv` |
| `cad/out/BOM_Accessories_revN.csv` | observing chair (18.4 kg) and portable power station (22.4 kg) |
| `cad/out/Fasteners_totals_revN.csv` | 1,018 fasteners of 111 kinds (rev M: 986 of 103) |
| `cad/out/Joints_revN.csv` | 3,067 joints: what holds each part (rev M: 2,608) |
| `cad/out/Joints_gaps_revN.csv` | the gap measured in the model between the two parts of each joint |
| `cad/out/Mass_Budget_revN.csv` | mass by assembly, rev M model against the current model, then the quoted weight and what it leaves out |

The parts list is built from the masses and properties of the parts in `model/GB16_Binocular_Telescope.FCStd` by
`scripts/realism_upgrade/round6_finder_removal/bom.py`, grouped the same way as the rev M generator. Parts drawn in detail
inside a bought unit (motor stator and end bells, controller modules, the eyepieces in the tray) are listed under that unit.
The fastener schedule with clearance holes and torques is `Fasteners_revN.csv` and the joints list `Joints_revN.csv` (section 2.1). The
new fasteners are the weather-shield, hub-cover, balance-bar, knob-extension, cage-lug and camera screws, plus four M4 screws for the
dew-hood handles that are not drawn.

### 2.1 Joints list

`Joints_revN.csv` has the columns of the rev M list; a name without `_L` or `_R` stands for both sides. 2,437 joints are carried over (matched by the two part names), 171 are
left out (finder, old connector, block-model controller, changed focuser clamp, motors, weather probe and the tube flange screws) and 630 are new. The chair and power
station are accessories and are not in it. Every joint was measured in the model. Of 3,880 pairs, 3,380 touch within 0.02 mm; most of the rest have
a running clearance, a glue line or a spring between them by design. Every screw has a joint that says what it is threaded into.
Every part is tied in. The list had turned up one that was not, the hand controller's coiled lead, which round 10 connected.

New bought items to buy (they are in `BOM_revN.csv`): rear-cover hand knobs and studs, ODU 24-contact push-pull connector
pair with bend relief and gland, eyepiece dust caps (two each of four sizes), worm-drive clamp rings for the column gaiter, weather-probe
radiation shield, hand-controller coiled lead, hook-and-loop ties for the mains lead, and the plate-solving camera package
(section 1.1). Made parts: rear cover, balance bars,
dew hood (two mouldings, two trims, two handles), hub cover, caster wheel rims and leg bumpers as drawn.

## 3. Mass and balance

**Quoted weight: 158.95 kg** (158.91 kg before round 15). This is the telescope and the fork mount it rides on, including the plate-solving camera. As
the owner asked on 22 December 2026, it leaves out the base assembly, the observing chair, the power station and the
eyepieces:

| | kg |
|---|---|
| Tube with trunnions and the tube side of the altitude drive, with the camera | 100.26 |
| less the two eyepieces in the focusers | −0.50 |
| Azimuth head: fork, azimuth bearing and drive, controller | 59.19 |
| **Quoted weight** | **158.95** |
| *Left out:* base assembly (pier, eyepiece tray, base, casters, feet, supply) | 99.86 |
| *of which* the eight eyepieces and their dust caps in the tray | 1.21 |
| *Left out:* eyepieces in the focusers | 0.50 |
| *Left out:* observing chair | 18.36 |
| *Left out:* power station (battery) | 22.40 |
| Everything together | 300.07 |

All masses are from the drawn parts (volume × density, or the catalogue mass of a bought part). By assembly:

| Group | Rev M model | Current model | Change |
|---|---|---|---|
| Tube with trunnions and the tube side of the altitude drive | 96.9 kg | 100.3 kg | +3.4 kg |
| Azimuth head: fork, azimuth bearing and drive, controller | 57.6 kg | 59.2 kg | +1.6 kg |
| Pier, base, casters, feet, supply | 94.7 kg | 99.9 kg | +5.2 kg |
| Complete instrument with the base | 249.2 kg (249.8 kg with the 0.67 kg allowance for parts not drawn) | 259.3 kg | +10.1 kg |
| Accessories (not in the total) | – | chair 18.4 kg, power station 22.4 kg | |

Where the 10.1 kg comes from:

| Cause | kg |
|---|---|
| Eyepieces stored in the pier tray, now drawn and weighed; dust caps; dew hood | +1.6 |
| Rear cover with posts, knobs and trim; balance bars | +2.1 |
| Levelling feet: swivel pads and soles drawn at full size (947 g and 169 g each, against 380 g and 30 g estimated in rev M) | +2.1 |
| Casters (wheel rims drawn), caster-pad welds, leg bumpers, hub cover | +1.2 |
| Fork carbon inlays | +1.0 |
| Controller box contents, harness, weather-probe shield | +0.4 |
| Cables and leads (mains lead, hand-controller coil, quick-disconnect) | +0.3 |
| Red-dot finder removed | −0.2 |
| Plate-solving camera, less the balance bar it replaces | +0.1 |
| Quick-release cage joint, camera shoe and connectors, altitude lock, balance bars exchanged | +1.6 |
| Other small parts | −0.1 |

**The 250 kg limit.** REQ-PD-007 in the rev M records limits the complete instrument with its base, which is now
259.3 kg, 9.3 kg over (rev M met it by 0.16 kg). The owner now quotes the weight without the base, chair, power station
and eyepieces: 158.95 kg. Some of the
increase is better accounting rather than new hardware (the tray eyepieces and the full-size foot pads were in rev M only
as estimates or not at all).

**Balance.** The trunnions are at y = 11.1 mm, z = 240.7 mm in the tube frame (rev M position). The camera package sits
at the front of the tube, where the balance bars were, and the clamps of the carbon cage add weight in front of the axis too. Both
front bars are therefore gone, and one 0.32 kg bar (`Balance_Weight_Rear`) sits at the top of the bulkhead's back, under the rear cover.
The tube (95.35 kg, with the camera) now has its centre of gravity 0.33 mm below and 0.51 mm behind the axis: out of balance
**0.57 N·m** (23 N·m allowed), against 0.60 N·m before round 15, 0.36 N·m before round 14, 0.31 N·m before round 12, 0.16 N·m before round 11, 0.36 N·m before the camera and 0.22 N·m in rev M. The camera is 500 mm off the tube's centre line
to the left, which puts the centre of gravity 3 mm to the left; the altitude axis does not feel that (it runs left to
right), and the azimuth axis carries it in its bearing.

## 4. Checks run on the current model (rounds 6 to 15)

- Tube against the mount from −5° to 95° altitude in 5° steps: no contacts other than the two altitude seals that touch the
  trunnion flanges by design (the same as before).
- Every changed part against the rest of the tube: no new overlaps (screws into the trunnion saddles overlap their tapped
  holes by the same amounts as in rev M; the tube lead meets the twist lead at their joint, as before).
- Round 7: the camera package against the mount from −5° to 95°: no contact. Its parts against the rest of the tube: no
  overlaps other than parts that sit on each other by design. Balance from the FreeCAD model: 0.10 N·m.
- Round 8 (26 December): the same tilt sweep, no new contact; the camera's lead clears its neighbours by 2 mm or more and bends no tighter than
  14 mm radius; balance 0.16 N·m. The bracket's stiffness was not recalculated.
- Round 10 (26 December): the new socket, plug and leads touch nothing from −5° to 95° or all the way round in azimuth; the hanging lead stays where
  it was in height (lowest point 718 mm). At the clamp bar of the controller box the fork's leads cross through each other, as they were drawn before.
- Round 11 (26 December): the tilt sweep from −5° to 95° gives the same 11 contacts as before; every changed part against the whole model
  overlaps only where screws sit in their threads; the two models agree within 0.3 mm; the new joints were measured in the model.
- Round 12 (26 December): the same 11 contacts in the tilt sweep; the new parts overlap others only where screws sit in their threads and leads enter their
  grommets and boxes; the cage still pulls off freely; 139 joints measured. The loop's C code and the mount's program pass the PC tests in
  `firmware/test/test_safety_loop.py`, and the board's cut-off is checked in its netlist.
- Round 13 (26 December): the tilt sweep from −5° to 95° gives the same contacts as before; the new parts overlap others only where screws sit in their threads; the pin was moved step by step
  through its push and turn and clears everything (2.0 mm to the tube's flange when locked).
- Round 14 (26 December): tilt sweep as before; the changed parts overlap others only where screws sit in their threads; both files hold the same names.
- Round 15 (27 December): tilt sweep as before, no new contact; the new parts overlap nothing but the straps' own leads; the lead at the connector bends no tighter than 45 mm radius (41 allowed) and clears the red lock by 65 mm.
  Positions, modifiers, materials, texture maps and face colors of every part compared before and after, in both files: only the 109 re-made parts changed.
- The FreeCAD and Blender models hold the same 2,223 parts in the same
  positions; the night field exists only in Blender, and the FreeCAD levelling feet are at their flat-floor setting.

## 5. Not yet updated

**Round 15 (27 December 2026), still open:** measure one Omni 40 mm before the tray is machined; check the heater strap on the 10 and 24 mm pairs; how the eyepieces are matched into pairs; a quote for the
plug and its bend relief. The encoder cup and the tray have no drawing yet.

**Round 14 (26 December 2026), still open:** choose the glue and pull a test ring.

**Round 13 (26 December 2026), still open:** the catch and the stop are calculated, not built. Try the catch on the bench, and proof-test the stop with 240 N·m, before the cage comes off a real telescope. The spring ball is a typical product
with an estimated size.

**Round 12 (26 December 2026), still open:**
- Nothing has been built or powered. The firmware ran on a PC only. It now includes the functions that switch the motor drivers, and builds for the Teensy.
- The size of the switches, the wave spring (60 N) and the ring's 0.6 mm of travel are estimates. Try one clamp with its switch on the bench first: it must open before
  the clamp loses its hold, and stay closed over temperature.
- The control board is laid out again with the new parts (13 more, 191 in all) and passes KiCad's rule check with 0 errors and 0 unconnected; no board has been made. The board inside the model's
  control box still shows the old one without the small added parts.
- The changed lugs, lock pin and switch block are drawn (GB16-MEC-114, -115, -119, -120). The bonded cable clamp on the carbon tube is GB16-MEC-125.

**Round 11 (26 December 2026), still open:**
- The new made parts are drawn since the evening of 26 December (GB16-MEC-114 to -121), and the bulkhead, front ring, left fork arm and camera
  bracket are updated (-101, -107, -108, -111). Front plate, shell, trim bands and the camera's cable clamp followed in round 14 (-122 to -125), with the
  corrected flange (-116).
- The cam levers, spring contacts and M8 connectors are typical products with estimated sizes and masses. No product has been
  chosen. The connector's pull-out force must be checked against the pins and the two-person lift.
- The repeat of the locating pins, the sag and the clamp force are calculated, not measured. Balance, wind, settling and
  tip-over were calculated again with the new masses; the stiffness of the joint itself was calculated in round 14 and changes them very little. The lifting points and the altitude clutch
  in a wet gust fall short: [STATUS.md](STATUS.md#safety-read-this-before-using-the-design).
- On the transfer cart, the housing without its cage has its centre of gravity about 215 mm behind the axis, outside the pads of the released cart: two more pads are designed for it (section 1.5).
- Taking the cage off is described in sections 1.2 and 1.4. Nobody has tried it.

- The rev M generator (`cad/gb16_run.py`), its outputs in `cad/out/` other than the rev N files above, the drawings in
  `drawings/` outside `drawings/revN/`, `design/mass_properties.json`: they still show rev M
  with the red-dot finder. `scripts/run.ps1 -Build` would overwrite the finished model with plain rev M.
- The camera bracket ([drawing 111](../drawings/revN/GB16-MEC-111.pdf)) is **preliminary, not for manufacture**: the hole patterns of the camera
  board and the Raspberry Pi are assumed.
- The verification records and risk entries are internal, no person has reviewed them, and they are not in this repository. Do not rely on the
  revision M figures for the current model. The 250 kg limit (REQ-PD-007) is not met with the base: 259.3 kg.
- The camera's software (ASTAP on the Pi 5, sending solutions to the go-to) is in `firmware/sky_camera/`, described in
  [Sky_Camera.md](Sky_Camera.md). It has been tested in simulation only, not with real pictures, ASTAP or a Raspberry Pi. The camera
  board's hole pattern and the Pi case's inside layout are assumed.
- The dampers behind the front bridge need re-tuning for their new position (round 2).
- `electronics/out/GB16_Controller_P1_board.json` does not match the routed board in `electronics/kicad/` (use the KiCad file).
- Firmware: the two faults found in the released rev M file `firmware/gb16/gb16_onstepx_glue.cpp` (the stall detector
  stopped the motors when the azimuth reading passed between 360° and 0°, and could miss a blocked first slew after
  power-up) are corrected in the source, with four related faults, a Resume button and a stop when an encoder fails
  (`docs/Control_System.md`, section 9). Tested on a PC only. The missing hardware functions are now
  written and the program builds for the Teensy. Details in `firmware/README.md` and `docs/Star_Alignment.md`.
