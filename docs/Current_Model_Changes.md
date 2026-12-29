# The current model: what changed after revision M

22 December 2026, last changed 29 December 2026. The model pair in `model/` (`GB16_Binocular_Telescope.blend` and `.FCStd`) is revision M with six rounds
of detail and design changes made since, plus the plate-solving camera (rounds 7 and 8), the hand controller's lead (round 10), the quick-release carbon cage (round 11), the safety loop with the camera's cable relief (round 12), the catch of the red lock (round 13), small corrections (round 14), the parts chosen on 27 December 2026 (round 15), the bearing cap screws (round 16) and the **quick release of the whole telescope** (28 December 2026, round 17, section 1.8), with the eyepiece tray and the mains inlet corrected the same evening (round 18, section 1.9), connectors, lifting points and altitude clutch changed after it (round 19, section 1.10) and the rear cover in one piece again (round 20, section 1.11). This note lists those changes, gives the new parts list and mass budget
(called **rev N** in the file names: rev M plus these changes), and says what the rest of the documents do not yet cover.
The other documents in `docs/` still describe revision M unless they point here.

## 1. What changed

| Round | Change | Effect on the design |
|---|---|---|
| 1 | Binocular finder in place of the red-dot finder, trunnions raised 4.3 mm | **Undone in round 6**: the telescope now has no finder |
| 2 | Removable rear cover (1.5 mm ASA, six captive hand knobs on posts in the bulkhead); matching carbon inlays on both fork arms; NEMA 23 motors drawn in detail; front tuned-mass dampers moved behind the front bridge; push-pull 24-contact quick-disconnect on the altitude axis (`Alt_QD_*`) | +1.0 kg cover, +1.0 kg inlays; the cover made the tube tail-heavy (fixed in round 3) |
| 3 | Twist-lock helical focusers; eyepiece tray on the pier with paired seats for the 40, 32, 19, 13 and 10 mm eyepieces (the 24 mm pair is in the focusers); observing chair and 2,048 Wh power station as separate accessories with a 4.5 m mains lead; rounded exposed edges, rubber bumpers on the leg ends; two steel balance bars behind the front bridge (0.48 kg top, 0.33 kg bottom) | The tray eyepieces are now drawn and weighed (2.2 kg) |
| 4 | Controller board in the "Remote Slew" box built from the routed KiCad board, with its plug-in modules, terminal plugs and harness; weather probe in a 76 mm louvred radiation shield | +0.4 kg |
| 5 | Rubber dust caps on the ten tray eyepieces; two-piece black ABS dew hood over the tray (`Pier_DewHood_A/B`), open on the column side so the lowering pier top clears it (1.55 mm closest; 11 mm since round 18); in Blender, a night field with the levelling feet set to a 3.2° rough slope | +0.4 kg |
| 6 | **Finder removed** (all 97 parts); trunnions moved back down 4.3 mm to y = 11.1 mm; the finder's six screw holes in the top of the housing filled; tube lead and its bulkhead hole moved with the axis | −1.63 kg; see section 3 |
| 7 | **Plate-solving camera** on the outer side of the left front ring, aimed with the telescope (section 1.1); bottom balance bar and its two screws removed, top bar thinned from 18.8 to 11.8 mm | +0.58 kg camera package, −0.51 kg balance bars: tube +0.05 kg, then 0.10 N·m out of balance |
| 8 | **Camera bracket and leads corrected** (26 December 2026): the camera package moved in 19 mm so that the bracket sits on the left front ring, with two M4 × 16 screws in tapped holes; the 24 V lead runs through a gland in the side of the housing shell and a 6 mm hole in the bulkhead to the junction box at the back; the plugs seat in their sockets; the Raspberry Pi and converter-box screws are drawn | +0.02 kg; 0.16 N·m out of balance; 6 more parts |
| 10 | **Hand controller's lead connected** (26 December 2026; round 9 was the joints list and changed no part): the coiled lead runs from the boot of the hand controller to a right-angle plug in a new M12 panel socket on the front of the fork's beam, 68 mm outboard of the cradle's centre; the lead inside the beam ends on the back of that socket; the beam's 7 mm hole behind the cradle, where nothing could be plugged in, is replaced by a 12.2 mm hole at the socket. Socket and plug are estimates until the hand controller is chosen: they need 6 contacts (J13 pins 1 to 6) | +0.014 kg on the fork, nothing on the tube; 2 more parts |
| 11 | **Quick-release carbon cage and camera** (26 December 2026, section 1.2): the 34 screws between the carbon tubes and the white housing are replaced by six cam levers and two locating pins; the secondary heaters' leads and the camera's power lead connect by themselves; the camera also lifts off alone with one hand knob; red altitude service lock in the left fork arm; front balance bar replaced by a bar on the back of the bulkhead | tube +1.5 kg, fork +0.1 kg; 0.31 N·m out of balance; 2,193 parts (was 2,144) |
| 12 | **Safety loop and camera cable relief** (26 December 2026, section 1.3): a switch at each of the six cage clamps and one on the red altitude lock, in one closed loop that switches both motors off; bend-relief boot and cable clamp on the camera's lead | tube +0.06 kg, fork +0.04 kg; 0.36 N·m out of balance; 2,239 parts (was 2,193) |
| 13 | **Catch for the red lock** (26 December 2026, section 1.4): the pin locks with a quarter turn and cannot be pulled out; two faults of the old pin corrected; strength of the stop calculated | +0.003 kg; balance unchanged; 2,242 parts (was 2,239) |
| 14 | **Small corrections** (26 December 2026, section 1.5): room for the glue between carbon tubes and their rings, missing tapped holes, foot knobs, old label text | −0.09 kg; 0.60 N·m out of balance (was 0.36); 2,244 parts |
| 15 | **Chosen parts** (27 December 2026, section 1.6): ODU tube connector on a collar of the encoder cup, HIWIN guide blocks with light preload, five chosen eyepiece pairs instead of six generic ones | tube −0.01 kg, fork +0.04 kg, base −1.04 kg; 0.57 N·m out of balance; 2,223 parts (was 2,244) |
| 16 | **Bearing cap screws** (28 December 2026, section 1.7): the two drive-plate screws behind the altitude hub and the plate's two upper prongs left out, so that the right bearing cap comes off | fork −0.18 kg; balance unchanged; 2,221 parts |
| 17 | **Quick release of the whole telescope** (28 December 2026, section 1.8): 9 steps instead of 17, 11 hand levers, no tools and no loose fasteners; the tube drops into cradles in the arms, altitude drive and encoder stay closed in the arms, connectors join by themselves, arms and legs held by one lever each, four cage clamps instead of six, rear cover in two halves, control board drawn as routed | tube +2.06 kg, fork +0.83 kg, base +0.21 kg; 0.83 N·m out of balance; 2,195 parts (was 2,221) |
| 18 | **Eyepiece tray and mains inlet** (28 December 2026, evening, section 1.9): tray seats, rim and dew covers 9 mm further out, 11 mm clear of the lowered pier top; the mains inlet has its own box on the column | +0.45 kg in the base; 2,207 parts |
| 19 | **Connectors, housing lift and altitude clutch** (28 December 2026, night, section 1.10): Glenair HiPer-D connectors that float; four lifting lugs, a lifting frame and a cart 40 mm higher, so that the telescope sets its housing down on the cart by itself; stronger bronze for the altitude worm wheel and a tighter clutch | +0.24 kg on the tube; 1.00 N·m out of balance; 2,240 parts |
| 20 | **Rear cover in one piece again** (28 December 2026, night, section 1.11), with a higher eyepiece window, so that it comes straight back over the eyepieces | −0.03 kg; 0.90 N·m; 2,237 parts |
| 21 | **Lifting frame with weld sizes, second clip on the tube lead** (29 December 2026, section 1.12) | +0.01 kg; balance unchanged; 2,238 parts |
| 22 | **Truck and lifting bar for the pier unit** (29 December 2026, section 1.13); two M12 threads with plugs in the cross-beam | +5 g; balance unchanged; 2,240 parts |
| 23 | **Guides for the arm connectors, block under the hub, leads** (29 December 2026, section 1.14): dowels and a floating plate at each arm, new connector numbers, eleven leads laid clear, notes corrected | +0.03 kg; balance unchanged; 2,266 parts |

The scripts for each round are in `scripts/realism_upgrade/` (round 6: `round6_finder_removal/`; round 7: `round7_plate_solver/`; round 8: `round8_camera_mount/`; round 10: `round10_handset_lead/`; round 11: `round11_cage_quick_release/`; round 12: `round12_safety_loop/`; round 13: `round13_lock_catch/`; round 14: `round14_small_corrections/`; round 15: `round15_chosen_parts/`; round 16: `round16_cap_screws/`; round 17: `round17_quick_release/`; round 18: `round18_tray_and_mains/`; round 19: `round19_connectors_cart_clutch/`; round 20: `round20_one_piece_rear_cover/`; round 21: `round21_frame_welds_and_lead_clip/`; round 22: `round22_pier_truck_and_bar/`; round 23: `round23_arm_guides_and_block/`). The model pairs from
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
**Since round 17 there are four levers, not six** (section 1.8): the two at the sides are gone, the pins stay. The figures in the table below are for six levers;
with four the sag is 34 to 38 µm of the 50 µm allowed, if the cage sits on both locating pins (section 1.10).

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

**Since round 17** the loop runs through four cage clamps, both tube latches, the lock and the connectors of tube and arms (section 1.8). What follows describes round 12.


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

**Tube connector** (`Alt_QD_*`), **replaced in round 17** (section 1.8). ODU MINI-SNAP series F size 3, 24 contacts, watertight: panel receptacle G83F1C-P24LFG0-0000 and right-angle plug W43F1C-P24MFG0-700S.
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
| Celestron Ultima Edge 10 mm | 36.5 mm | 37.7 mm, in the old 13 mm place, hole 32.4 mm | 528×, 6.8′ | field from 60° apparent; Celestron's 14.7 mm field stop does not agree, see `docs/Eyepiece_Purchase_Spec.md` |

The old 10 mm place in the tray stays plain. Dust caps and stickers follow. The 24 mm pair misses two limits of `docs/Eyepiece_Purchase_Spec.md` by a little (eye relief 15 mm against 17, body 0.3 mm too wide), and no maker sells
any of them as matched pairs, so they have to be measured and paired. The heater strap has to close on bodies from 36.5 to 48.3 mm.

### 1.7 Bearing cap screws (28 December 2026, round 16)

**Replaced on the same day by round 17** (section 1.8): there are no bearing caps any more, and the drive cover, clutch knob and encoder stay on when the tube comes out. Kept as a record.

**The fault.** `Scr_AltDrivePlate_1` and `_2` held the altitude drive plate to the right bearing cap. The flange of the altitude hub, the clutch rings and the worm wheel stand in front of both heads and have no holes. With the tube in the fork no
key reaches them, and they have 9.5 mm to come out where they need 11.5 mm. The cap, and so the tube, could only be taken out after the hub, which sets the bearing preload.

**The fix.** Both screws are gone, their holes in the cap too, and `Alt_DrivePlate` ends at the altitude axis: its two upper prongs held nothing any more and left the cap only 0.3 mm to pass. The plate stays on the arm with 3 × M5 and 4 × M6.
Shorter screws would not have helped, because no key reaches them.

**Checked by calculation** (elastic, 28 December; nothing built or tested): at the clutch's working torque the worm block moves 5.00 µm at most instead of 4.97; largest stress case 8.4 MPa; heaviest-loaded screw keeps a factor 1.3 against slipping, all seven together 4.8;
the cap's two M10 at 30 N·m keep about 5 against a 480 N·m knock. The tube lifts out 260 mm with nothing in the way at 1° altitude.

**Taking the caps off**, tube level (0 to 2°) and resting on the transfer cart, because the clutch is open:

- *Right:* clutch knob set off (keep its shim), drive cover off, two M10 loosened from above. Cap 22 mm straight up; tip its top 7° outwards while drawing it 6 mm out and 7 mm up; go on up and outwards past the hub to 76 mm up and 31 mm out; draw it out over
  the worm wheel at 80 mm.
- *Left:* tube lead unplugged, encoder cup off (6 × M5, 1 × M4) with the stator left in it, two M10 loosened. Cap 23 mm straight up; tip the top 7 to 8° outwards, drawing it 7 mm out and 9 mm up; 25 mm straight out; then up and out over the encoder ring.
- Smallest gaps: right 3.45 mm (hub flange), left 3.1 mm (handle grip). The connector socket, which stays on the tube when the cup comes off, was not in the left check. Refit in reverse, the 1.5 mm shims first.

**Side effect:** above the axis the drive cover's edge has a 0.5 mm slit to the arm and cap with no plate behind it.

### 1.8 Quick release of the whole telescope (28 December 2026, round 17)

Asked for and approved by the owner on 28 December 2026. **Everything here is calculated and checked in the 3D models only. Nothing has been built or tested.**

**Taking it apart.** Putting it together is the same list backwards. **Since round 19 the order is different: the mains cable comes off after the housing, and the cart takes the housing. The list to follow is in section 1.10.**

| Step | What | Weight | How |
|---|---|---|---|
| 1 | Eyepieces into the tray on the pier | 0.5 kg | they stay there; covers on, then the pier goes down (section 1.9) |
| 2 | Red altitude lock in, tube level | | push, a quarter turn until it clicks |
| 3 | Mains cable off at the pier | | locking plug; the cable stays with the battery |
| 4 | Carbon cage | 22 kg | tube nose-up by hand until it rests on the lock; 4 hand levers; straight forward, two people |
| 5 | Mirror housing | 71 kg | 2 red levers, straight up; **a lift, with the back held up as well** (see below) |
| 6 | Left arm | 16 kg | 1 red lever, up |
| 7 | Right arm with the altitude drive | 25 kg | 1 red lever, up |
| 8 | Three legs | 13 kg each | a block under the hub first; 1 red lever each, then outwards |
| 9 | Pier unit | 87 kg | one piece; a lift |

Before, it took 17 steps with bearing caps, clutch knob, drive cover, encoder cup, a hand-pulled plug, twelve arm bolts and 24 leg bolts.

**Tube to arms.** A tapered steel lug on each side of the housing (`Tube_Lug_*`, 17-4PH, 8.2° a side with a 15° undercut) drops from above into a cradle (`Alt_Receiver_*`) in the head of the arm. The cradle turns with altitude on two
6012 bearings per arm (one before) and stays in the arm, so the head is closed: the encoder on the left and the worm drive with its clutch on the right are covered all round and nothing of them comes off with the tube. One red lever per side
(`Alt_TubeLatch_*`) pulls the lug down with about 2.5 kN and stands over a ledge, so the tube cannot rise even if the preload is lost. The bearing caps are gone; each arm is one casting.

**Arms to cross-beam.** The six bolts and two dowels per arm are replaced by a tapered dovetail foot. One red lever (`Fork_ArmLatch_*`) turns two latch shafts, front and back, joined by a link behind a flush plate. Each cam sits under its own hardened ledge in the beam.

**Legs to hub.** One lever and a cam per leg (`Base_LegLatch_*`) instead of eight bolts.

**Cage.** Four levers instead of six, the locating pins stay. The lugs at the sides now only carry the pins; their old slot and switch pocket stay empty.

**Rear cover** (one piece again since round 20, section 1.11). Two halves (`Rear_Cover_Upper`, `Rear_Cover`) with the same six captive knobs. Both come off with the eyepieces and the focus clamp levers in place.

**Connectors.** Three pairs join by themselves as the parts drop in: 26 contacts at the tube (`Tube_QD_*`, `Alt_QD_*`) and 44 at the foot of each arm (`Fork_ArmPlug_*`, `Fork_ArmSocket_*`). They replace the ODU plug. The left arm carries the tube lead,
the altitude encoder, and the lock switch; the right arm the altitude motor. Chosen class: high-density D-sub, IP67, NorComp 780 series. The mains cable has a locking powerCON TRUE1 TOP inlet at the pier (Neutrik NAC3MPX-TOP), which the maker allows to be parted under load.

**Safety loop.** One 12 V wire now runs through the four cage clamp switches, a switch at each tube latch (`Sw_TubeLatch_*`), the red lock's switch, and the tube and arm connectors, whose loop contacts are shorter than the others: they open first and close last.
The board and the program are unchanged: they see one closed or open loop.

**Altitude stop at −5°.** The docking anvil (`Fork_DockAnvil_R`) used to be fitted by hand after docking, with a switch that told the controller it was there. The stop dog now stays in the fork with the cradle, so the anvil is fixed and its switch is gone. The controller still wants
its signal ANVIL_OK (J20 pins 1 and 2), otherwise it will not move the altitude axis: a link between two contacts in the right arm's plug gives it, so altitude only moves with the right arm in place.

**Control board.** The box in both models holds the board as routed on 26 December: 191 parts, with the 13 of the safety loop, its copper, solder mask and lettering. No board has been made.

**Strength, by hand calculation** for a tube without its cage that drops onto the stop (480 N·m at one arm):

| | Result |
|---|---|
| Flank of the lug | 11 MPa |
| Screws of the lug, of the spindle | factor 6.0; 4.9 |
| Arm latches, needed to keep the foot seated against preload | 1.1 kN of 2.5 kN each: factor 2.3 |
| One arm latch failed or its preload lost | the other cam holds under its ledge: 80 MPa in the shaft, 16 MPa in the casting |
| Lever force by hand | about 50 N tube, 80 N legs, 100 N arms |

**What the redesign did to the two old short margins:**

| Margin | Rule | Before | Now |
|---|---|---|---|
| Lifting points, tube with its cage (93.2 kg) | 4 | 3.88 | **3.97, still just under** |
| Lifting points, mirror housing without its cage (71.3 kg), the normal step 5 | 4 | not a normal lift | **5.19, meets the rule** |
| Altitude clutch in a wet 8 m/s gust, rear cover off | 1.5 | 1.44 | **1.44, unchanged and still short** |
| The same with the rear cover on | 1.5 | 1.50 | 1.50, unchanged |

**Still open when round 17 was finished** (points marked "done" were settled in round 19, section 1.10):

- (done) **The bare housing does not hang level on its handles.** They sit where the complete tube balances; without the cage the housing's centre of gravity is about 155 mm behind the middle of the handles and 30 mm behind the end of their grips. On the handles alone it tips back.
  Solved by the cart and the lifting frame.
- (done) The transfer cart was not checked with the new lugs and cradles. Its docking steps in `docs/Assembly_Model.md` are for the old bearing caps.
- (done) Float mountings for the three connector pairs: the IP67 series has none in the maker's list. Ask the maker, or choose a series with float and seal it another way. How often the contacts may be joined is not known either.
- Open connectors need covers against dew when apart: Glenair 289-003 or 289-019 since round 19; whether they fit both halves is not confirmed.
- (done) The camera computer's 24 V supply has no conductors in the tube lead yet (found on 28 December; it was missing before round 17 too). Two contacts are free at the tube connector, but the lead has 24 cores and needs 26.
- The tube lead now twists about 100° over 100 mm (45° over 126 mm before). Estimate of its life: section 1.12.
- The latch preloads are design values. They have to be set and measured on real parts, and the arm latch proof-tested.
- (done) The cage joint with four clamps: sag, stiffness and repeat not calculated again.
- The new made parts are drawn (GB16-MEC-128 to -135; -108, -112, -117 and -126 reissued) as a prototype issue; no supplier has looked at them.


### 1.9 Eyepiece tray, pier top and mains inlet (28 December 2026, evening, round 18)

The owner watched the disassembly in the demo and found four faults. Two were in the design, two only in the demo.

**Pier top and eyepiece tray.** When the pier went down, its top flange (150 mm radius) passed the dew covers with 2.3 mm and the dust caps with 3.1 mm to spare, and the head hit the covers when they were opened with the pier low. The seats, rim and covers are now 9 mm further out:
seats on a circle of 186 mm radius (177 before), tray 442 mm across (424 before). The pier top passes the covers with 11 mm. The tray weighs 1.53 kg (1.36 kg before).
**Order of work:** eyepieces in the tray and covers on *before* the pier goes down. The covers slide off sideways after lifting them 10 mm; with the pier within 56 mm of its bottom the head stands in their way in some directions, so raise it first.
The earlier check had missed this: it began after the pier had gone down and took the pier as one solid piece.

**Mains inlet.** The inlet used to hang from the power supply, and the cable ended 15 mm short of the plug. The supply's own lead (cut to 0.3 m) now goes through a gland into a small box on the column beside the supply (`Pwr_InletBox`, 58 x 52 x 62 mm, two M5 screws into the column).
The inlet sits in the floor of the box, so the plug goes in from below, out of the rain, and a wall takes the pull. The plug goes 18 mm into the inlet and the cable runs into the plug; smallest bend 31 mm. The box and its gland are ordinary bought parts [HUMAN part choice].
The wiring in the box is mains voltage: an electrician or the test lab has to approve it.
The "Pier" sticker moved 30 mm up and 8 degrees round, clear of the box.

**Only in the demo:** the foam supports for housing, cage and arms are cut from the real shape of each part, and the legs lie on the tarpaulin without supports.

12 parts are new and 97 changed. 2,207 parts in both models; +0.45 kg, all of it in the base assembly, so the quoted weight stays 161.66 kg. Scripts: `scripts/realism_upgrade/round18_tray_and_mains/`.


### 1.10 Connectors, housing lift and altitude clutch (28 December 2026, night, round 19)

Three changes chosen on 28 December 2026. **Calculated and checked in the 3D models only. Nothing has been built, bought or tested.**

**Taking it apart, the list to follow now.** Putting it together is the same list backwards.

| Step | What | Weight | How |
|---|---|---|---|
| 1 | Eyepieces into the tray on the pier | 0.5 kg | they stay there, covers on |
| 2 | Red altitude lock in, tube level, fork at azimuth 0 | | push, a quarter turn until it clicks; the cart needs the gap between the two rear legs |
| 3 | Carbon cage | 22 kg | 4 hand levers; straight forward, two people |
| 4 | Mirror housing onto its cart | 71 kg | column up (axis at 1,584 mm); roll the cart in until its V-block meets the column, lock its casters; column down until the housing rests on the four pads (1,564 mm); 2 red levers; column right down; strap the housing, roll the cart out |
| 5 | Mains cable off at the pier | | only now: the column needed it |
| 6 | Left arm | 16 kg | 1 red lever, up |
| 7 | Right arm with the altitude drive | 25 kg | 1 red lever, up |
| 8 | Three legs | 13 kg each | a block under the hub first; 1 red lever each, then outwards |
| 9 | Pier unit | 87 kg | one piece; the pier truck, or a hoist with the lifting bar (section 1.13, neither released yet) |

**Connectors** (the arms changed again in round 23, section 1.14)**.** The three pairs that join by themselves are now Glenair HiPer-D (aluminium shells, crimp contacts, IP67 when joined, 500 matings in the data sheet): 280-018P2H26 and 280-019S2H26 at the tube, 280-030P3H44 and 280-031S3H44 at the foot of each arm. They replace the NorComp parts, for which no float mounting exists.
At the arms the maker's own guide pins and float bushings let both halves move about 0.5 mm. At the tube the maker has no floating version, so the fork half sits on a floating plate of ours (`Alt_QD_Plate`, 1.2 mm of travel each way in a slot of the left cradle, two 4 mm guide pins).
Four acetal pads per telescope (`Alt_ReceiverPad_*`) stop the tube 0.5 mm off centre while it comes down.
The tube lead has 26 single 24 AWG wires (24 before): the two new ones carry 24 V to the camera's computer, which had no supply through the joint, with a 2 A fuse at the controller end.
Material was cut away for the connectors and checked by hand: foot of the arm about 68 MPa in its weakest section, unchanged, factor 2.4 on A356-T6; end of the cross-beam about 37 MPa; the corner taken off the stop dog changes nothing (about 23 MPa in what is left at 6 kN).

**Housing lift.** Four lifting lugs (`Lift_Lug_*`, one part used four times) sit on top of the housing, screwed into the edges of the bulkhead and the front plate. A separate lifting frame (3.2 kg, `cad/out/GB16_LiftFrame.step`) locks into them with two red levers and hangs the housing level from a crane, for a car or a crate.
**On and off the telescope no crane is needed:** the column sets the housing down on the transfer cart. For that the cart (`cad/gb16_cart_revN.py`) is 40 mm higher than before, because the housing's side lugs struck the open red levers. It tips at 20° forwards, 14° sideways and 29° backwards with the housing on it; both weigh about 150 kg together.
Factor 4 at 100 kg is met by frame, lugs and lifting eye. The tube with its cage on (93 kg) must not hang on the two handles any more (3.97 against 4), and does not have to. Proof-load frame and lugs with 200 kg first; weld sizes: section 1.12.
The hubs of the two red levers at the tube are flattened: the flange now passes them with 1.9 mm to either side (0.7 mm before). Cart and frame are in both models as hidden groups (`Housing_Cart`, `Lifting_Frame`) and not in the part count, weight or STEP file.

**Altitude clutch.** Worm wheel in CuSn12Ni2 (centrifugally cast) instead of CuSn12, clutch set to 37.0 to 38.4 N·m (34.8 to 36.2 before), outer end of the drive hub 0.15 mm shorter. In a wet 8 m/s gust the clutch now holds with a factor of **1.52 with the rear cover off and 1.59 with it on, at the lowest setting** (rule 1.5; 1.43 and 1.49 before on the same basis). Worm teeth 1.70, motor torque 2.06.

**Found on the way.** The tube lead ran through one of the six spindle screws in the left cradle, since round 17. That screw is left out and its hole filled; five hold with a factor of about 4 (4.9 with six).

**Still open:**

- (done, round 23) The connector values nobody had confirmed: section 1.14. Prices are still estimates.
- Frame: the check of its drawing (section 1.12) and the proof load. Crane: hook at 1.95 m or higher. Cart on grass: not tried.
- The pier unit (87 kg): solved in section 1.13, not load-tested.
- The cage only stays within its sag limit (34 to 38 µm of 50) if it sits on both locating pins when the levers are closed. Proposed for the manual, not decided.
- (done, round 23) Leads that touched their neighbours in the model.

34 parts are new, 44 changed and 1 is gone: 2,240 parts in both models. Scripts: `scripts/realism_upgrade/round19_connectors_cart_clutch/`.

### 1.11 Rear cover in one piece (28 December 2026, night, round 20)

The owner wants the rear cover as one part. The earlier one-piece cover could not come off, because the two focus clamp levers stand over the top edge of its eyepiece window; round 17 therefore cut it in two.

Now the cover is one part again and the **window is bigger**: 176 mm wide and 132 mm high (158 x 64 before), reaching up into the flat back of the cover. Six captive hand knobs as before, no loose parts. **It comes straight back**, with the eyepieces and the levers in place.
Checked in the model over the whole way out, with all five eyepiece pairs at 54, 65 and 76 mm eye spacing: nothing touches. At rest it clears everything inside by about 2 mm, on the way out by 2.3 mm or more; the eyepiece heater leads are 4 mm clear and no longer need notches.

What it costs: through the higher window more of the inside can be seen above the eyepieces, and more dust and damp can get in there. The mirrors of the eyepiece unit stay behind their own shutters and covers. Not built or tried by hand.

3 parts changed, 3 gone: 2,237 parts in both models. Script: `scripts/realism_upgrade/round20_one_piece_rear_cover/`.

### 1.12 Lifting frame with weld sizes, second clip on the tube lead (29 December 2026, round 21)

**Lifting frame.** 16 parts changed and 7 new, from the drawing work on the frame: guide blocks bevelled for their welds, the hook boss with a 28 mm shoulder that carries the pull instead of the weld, flats and a screw for the red levers on their cranks (the 12 mm shaft stood in an 11 mm hole before), washers under the links, and the weld beads as one part. 53 parts, 3.2 kg. Three-sheet drawing: `GB16-MEC-138`. Highest weld stress 102 MPa of 168 at 4 times 100 kg; at the lugs 21 MPa bearing and 14 MPa tear-out.
**The drawing is not released.** A qualified person has to check it and the strength figures, and the frame has to pass the 200 kg load test, before anyone lifts with it.

**Tube lead.** Since the connector moved, nothing held the lead at the cradle end, so the twist of the altitude turn could reach the crimps and the rear seal of the connector. A split clip (`Alt_TwistClip_Inner`) now sits in the mouth of the left spindle and turns with the cradle; the lead comes onto the axis just in front of it. 84 mm between the two clips take the turn of 100°.
Between the clips the wires lie in a loose plastic sleeve; the metal screen ends at the clip in the cover, because it would rub through first. Clamp the wires untwisted with the tube at 45°, with 2 to 3 mm of slack, and do not tie them between the clips.
Estimated life, for 83 mm: about 600,000 full sweeps if the strands slide on each other, 31,000 in the worst case, against roughly 6,000 in 20 years of ordinary use. Such estimates can be wrong by a factor of 10.

**Clutch stop shim.** Only its note was out of date: 1.90 mm free travel, set of 0.05 to 0.65 mm.

**Still open:** the check and the load test of the frame; a test of one sample lead with real clips, 120,000 sweeps, partly cold.

One part more in the instrument: 2,238 parts in both models, +0.01 kg, the balance is unchanged. Script: `scripts/realism_upgrade/round21_frame_welds_and_lead_clip/`.

### 1.13 Truck and lifting bar for the pier unit (29 December 2026, round 22)

The pier unit (87 kg, 89 kg with the eyepieces and the hand controller; strength worked out for 100 kg) was the last piece that had to be lifted by hand. The owner chose both ways to move it:

- **Pier truck** (11.7 kg, 41 parts, `GB16-MEC-139`): a hand truck that slides over the front tongue of the hub in place of leg 1 and locks with the same red lever. It rolls the unit over ground and up a ramp; no crane. About 175 N at the handle tips it back, it balances at 25°.
- **Lifting bar** (2.6 kg, 12 parts, `GB16-MEC-140`): an aluminium tube with two captive M12 hand screws and an eye, for a crane or hoist. For it the cross-beam has **two M12 threads** in the top of its solid ends, 956 mm apart, closed by set screws (`Fork_LiftPlug_L/_R`).

**How the truck is used:** column fully down, cross-beam square to the truck, block under the hub (under 190 mm wide, to fit between the toes). Leg 1 off, truck on until its lever clicks, strap round the cross-beam, then legs 2 and 3 off. Tip back, pull the block out, roll. Never lay the unit down, and never leave it unstrapped or on a slope: standing, about 210 N at the cross-beam tips it.
**Condition for buying the lifting column:** hanging on the bar, the lower parts pull the column apart with 339 N; it must allow at least 1,360 N of pull when fully in.
At 4 times 100 kg: highest weld 110 MPa of 168 and posts 105 MPa of 118 (truck), bar 124 MPa of 250, eye rated 3,400 N and loaded with about 1,000 N at 100 kg.

**Neither drawing is released.** A qualified person has to check both, and both have to pass load tests (200 kg), before anyone uses them. Hand calculations; weld strengths from secondary sources. Wheels, strap and column are not chosen, and rolling on grass is not tried.

Truck and bar are hidden groups in both models (`Pier_Truck`, `Pier_LiftingBar`), moved aside from the telescope, and not in the part count, weight or STEP file; their own files are `cad/out/GB16_PierTruck.step` and `cad/out/GB16_PierLiftingBar.step`, drawn where they sit on the telescope with the column down.
Two parts more in the instrument: 2,240 parts in both models, +5 g. Script: `scripts/realism_upgrade/round22_pier_truck_and_bar/`.

### 1.14 Guides for the arm connectors, block under the hub, leads (29 December 2026, round 23)

The connector values that nobody had confirmed were settled from published data (Glenair data sheets, MIL-DTL-24308) and cautious assumptions. With them neither joint was sure to find its connector as drawn in round 22. **Calculated and checked in the 3D models only; nothing bought.**

**Arms.** An arm could drift 3 to 6 mm outwards while it comes down, more than any connector guide catches, and the play of the maker's float bushings is not guaranteed. Now:

- Two hardened **guide dowels**, 8 mm, stand in each end of the cross-beam (`Fork_ArmDowel_*`) and run into the foot. They lead the arm to within 0.5 mm over the last 11.5 mm; they first touch 18 mm above the seat. Set the arm onto them by eye, with its lip against the end of the beam.
- The connectors are Glenair **280-019S3H44MTN** (beam) and **280-018P3H44MTGN** (foot), the same family as at the tube, without the maker's guide parts. The beam half sits on a **floating plate** (`Fork_ArmFloat_Plate_*`, 1.3 mm of travel each way, two 4 mm guide pins, GB16-MEC-142), the foot half is screwed in fixed on 1.18 mm spacers.
- Needed: 2.0 mm of catch; there: 3.3 mm.

**Tube.** Two small springs (`Alt_QD_Spring_*`, 0.12 mm strip) rest the floating plate near its middle, so that 2.1 mm of catch is needed and 2.3 mm are there. The pocket in the lug is 0.4 mm deeper, with 0.4 mm of shim to take out if the real pair goes together less far. Connectors in finish MT (nickel-PTFE, 500 h salt mist): 280-018P2H26MTGN and 280-019S2H26MTN.

| Value used | Figure | From |
|---|---|---|
| Distance between the joined flanges | tube 6.65 to 7.11 mm, arms 6.65 to 6.88 mm; 6.7 drawn | MIL-DTL-24308, lower end from Glenair's drawing |
| Joining force, at most | tube 76 N, arms 125 N | Glenair, same figures as MIL-DTL-24308 |
| Parting force, at most | tube 58 N, arms 95 N | assumption: highest class of MIL-DTL-24308 |
| Outside diameter of a wire | 0.8 to 1.35 mm | assumption: other makers' connectors with the same contacts |
| Life | 500 matings, then new contacts | Glenair |
| Covers | 289-003 (pins), 289-019 (sockets), without screws, with lanyard and strap | Glenair; that they hold by friction is an assumption |

Lifting an arm off takes up to 95 N more than its weight for the first 6 mm. Measure joined distance and force on the first pair before lug and foot get their last depth.

Material: the weakest section of the foot (beside the connector) and the thinnest place of the beam (3.6 mm under the wires) are unchanged. The dowel holes leave at least 4 mm of wall; by hand calculation about 24 MPa in the foot beside a hole when a latch pulls with 2.5 kN, times 3 for the edge of the hole: factor 2 or more on A356-T6.

**Block under the hub** (3.5 kg, seven parts, `GB16-MEC-141`, `cad/out/GB16_HubBlock.step`): plywood on a rubber sole, four plastic pads under the hub. It goes in from the back between legs 2 and 3, narrow end toward leg 1. Order: turn the feet down a little, block in, turn the feet up until the hub sits on the pads with the casters still free; leg 1 off; truck on and strapped (or crane hook tight); only then legs 2 and 3. **Never leave the pier unit on the block alone:** it tips from 10° or about 95 N at the cross-beam. **Not released:** a qualified person's check and a 200 kg standing test first. In both models it is the hidden group `Pier_HubBlock`, not counted, not weighed and not in the STEP file.

**Leads.** Eleven leads that ran through a neighbour by up to a few millimetres are laid clear, and the 6 mm kink in `Cbl_Tube_Fork` is gone (smallest bend 13 mm). What is left in the model are places where a lead enters its box, gland, clamp or splice, and touches of two leads side by side by about 0.3 mm.

**Words that contradicted each other** are corrected in the models: the notes of the stickers on handles, housing, cart and pier (weights; the handles are only for the housing without its cage), the thickness range of the clutch shim, and the number of cage pads on drawing 122 (four). The controller now says "Right arm not seated: altitude locked" in place of "Anvil not fitted: altitude locked".

26 parts are new and 40 changed: 2,266 parts in both models, +0.03 kg, balance unchanged. Drawings 108, 122, 128, 129, 134 and 137 reissued, 141 and 142 new. Scripts: `scripts/realism_upgrade/round23_arm_guides_and_block/`.


## 2. Parts list

| File | What it is |
|---|---|
| `cad/out/BOM_revN.csv` | the instrument: 735 lines from the model plus 29 lines with no solid (25 carried over from rev M, 4 new: connector covers, mains cover, camera fuse), same columns as `BOM_revM.csv` |
| `cad/out/BOM_Accessories_revN.csv` | observing chair (18.4 kg) and portable power station (22.4 kg) |
| `cad/out/Fasteners_totals_revN.csv` | 978 fasteners of 113 kinds (rev M: 986 of 103) |
| `cad/out/Joints_revN.csv` | 3,111 joints: what holds each part (rev M: 2,608) |
| `cad/out/Joints_gaps_revN.csv` | the gap measured in the model between the two parts of each joint |
| `cad/out/Mass_Budget_revN.csv` | mass by assembly, rev M model against the current model, then the quoted weight and what it leaves out |

The parts list is built from the masses and properties of the parts in `model/GB16_Binocular_Telescope.FCStd` by
`scripts/realism_upgrade/round6_finder_removal/bom.py`, grouped the same way as the rev M generator. Parts drawn in detail
inside a bought unit (motor stator and end bells, controller modules, the eyepieces in the tray) are listed under that unit.
The fastener schedule with clearance holes and torques is `Fasteners_revN.csv` and the joints list `Joints_revN.csv` (section 2.1). The
new fasteners are the weather-shield, hub-cover, balance-bar, knob-extension, cage-lug and camera screws, plus four M4 screws for the
dew-hood handles that are not drawn.

### 2.1 Joints list

`Joints_revN.csv` has the columns of the rev M list; a name without `_L` or `_R` stands for both sides. Up to round 15, 2,437 joints were carried over (matched by the two part names), 171
left out (finder, old connector, block-model controller, changed focuser clamp, motors, weather probe and the tube flange screws) and 630 were new. After round 15 the list had 3,067 joints, after the quick release (round 17) 3,031, after round 20 3,069, and now 3,111. The chair and power
station are accessories and are not in it. Every joint was measured in the model. Of 3,943 pairs, 3,401 touch within 0.02 mm; most of the rest have
a running clearance, a glue line or a spring between them by design. Every screw has a joint that says what it is threaded into.
Every part is tied in. The list had turned up one that was not, the hand controller's coiled lead, which round 10 connected.

New bought items to buy (they are in `BOM_revN.csv`): rear-cover hand knobs and studs, three self-mating connector pairs
with covers, mains inlet, plug and cover, the inlet box with its gland, two more 6012 bearings, two reed switches, eyepiece dust caps (two each of five sizes), worm-drive clamp rings for the column gaiter, weather-probe
radiation shield, hand-controller coiled lead, hook-and-loop ties for the mains lead, and the plate-solving camera package
(section 1.1). Made parts: lugs, cradles, latches and levers of round 17, rear cover, balance bars,
dew hood (two mouldings, two trims, two handles), hub cover, caster wheel rims and leg bumpers as drawn.

## 3. Mass and balance

**Quoted weight: 161.91 kg** (158.77 kg before round 17). This is the telescope and the fork mount it rides on, including the plate-solving camera. As
the owner asked on 22 December 2026, it leaves out the base assembly, the observing chair, the power station and the
eyepieces:

| | kg |
|---|---|
| Tube with trunnions and the tube side of the altitude drive, with the camera | 102.54 |
| less the two eyepieces in the focusers | −0.50 |
| Azimuth head: fork, azimuth bearing and drive, controller | 59.87 |
| **Quoted weight** | **161.91** |
| *Left out:* base assembly (pier, eyepiece tray, base, casters, feet, supply) | 100.52 |
| *of which* the eight eyepieces and their dust caps in the tray | 1.22 |
| *Left out:* eyepieces in the focusers | 0.50 |
| *Left out:* observing chair | 18.36 |
| *Left out:* power station (battery) | 22.41 |
| Everything together | 303.70 |

All masses are from the drawn parts (volume × density, or the catalogue mass of a bought part). By assembly:

| Group | Rev M model | Current model | Change |
|---|---|---|---|
| Tube with trunnions and the tube side of the altitude drive | 96.9 kg | 102.5 kg | +5.6 kg |
| Azimuth head: fork, azimuth bearing and drive, controller | 57.6 kg | 59.9 kg | +2.3 kg |
| Pier, base, casters, feet, supply | 94.7 kg | 100.5 kg | +5.8 kg |
| Complete instrument with the base | 249.2 kg (249.8 kg with the 0.67 kg allowance for parts not drawn) | 262.9 kg | +13.7 kg |
| *What is lifted off the fork: tube with cage 93.4 kg, housing alone 71.5 kg* | | | |
| Accessories (not in the total) | – | chair 18.4 kg, power station 22.4 kg | |

Where it came from: 10.1 kg up to round 15 as listed, −0.18 kg in round 16, and +3.1 kg in round 17 (lugs, cradles and spindles +2.2, fork with latches, second bearings and closed encoder cover +0.8, two cage clamps less −0.2, legs, mains inlet and caps +0.2), and +0.45 kg in round 18 (tray and covers +0.19, inlet box, lead and plug +0.27), and +0.23 kg in round 19 (lifting lugs with their screws +0.21, the rest connectors and pads), −0.03 kg in round 20 (rear cover), and +0.02 kg in rounds 21 and 22:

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
262.9 kg, 12.9 kg over (rev M met it by 0.16 kg). The owner now quotes the weight without the base, chair, power station
and eyepieces: 161.91 kg. Some of the
increase is better accounting rather than new hardware (the tray eyepieces and the full-size foot pads were in rev M only
as estimates or not at all).

**Balance.** The trunnions are at y = 11.1 mm, z = 240.7 mm in the tube frame (rev M position). The camera package sits
at the front of the tube, where the balance bars were, and the clamps of the carbon cage add weight in front of the axis too. Both
front bars are therefore gone, and one 0.32 kg bar (`Balance_Weight_Rear`) sits at the top of the bulkhead's back, under the rear cover.
Since round 17 the parts that turn with the tube (97.6 kg with cradles and spindles) were out of balance by 0.83 N·m, and since the lifting lugs of round 19 and the one-piece rear cover of round 20 by
**0.90 N·m** (23 N·m allowed; the clutch still holds 2.5 times the worst load of heavy eyepieces, rule 1.5), against 0.57 N·m before, 0.60 N·m before round 15, 0.36 N·m before round 14, 0.31 N·m before round 12, 0.16 N·m before round 11, 0.36 N·m before the camera and 0.22 N·m in rev M. The camera is 500 mm off the tube's centre line
to the left, which puts the centre of gravity 3 mm to the left; the altitude axis does not feel that (it runs left to
right), and the azimuth axis carries it in its bearing.

## 4. Checks run on the current model (rounds 6 to 23)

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
- Round 16 (28 December): every part compared before and after in both files: only the plate and the right cap changed, two screws gone.
- Round 17 (28 December): no collision of the new parts at 9 altitudes from −5° to 95° (only the stop's rubber pad is pressed at −5°); the way out of tube, arms, legs and both cover halves is clear, and so is every lever from closed to open;
  the disassembly in the demo page was run apart and together again on the same parts, looking for contact every 0.2 s: pieces touch only where they are seated. Every joint measured. The STEP file read back: every part name present, total volume within 0.03 %.
- Round 18 (28 December, evening): the new parts touch others only where they are seated or screwed. Pier top and head against tray, covers, eyepieces and caps as separate pieces, over the whole disassembly every 0.2 s and for ordinary eyepiece changes at four combinations of
  pier height and direction: no contact. 133 joints of the changed parts measured.
- Round 19 (28 December, night): the new parts touch others only where they are seated or screwed. Tube lifting out over 80 mm, arms over 20 mm, connectors at the end of their float: no contact. The whole new sequence with the cart was run every 0.2 s in the demo page, with the column
  moving: pieces touch only where they are seated, and everything is back in its place after assembly. 724 joints of the changed parts measured. Settling, tip-over of the whole telescope and the damper settings were not calculated again for +0.24 kg.
- Round 20 (28 December, night): the way out of the one-piece rear cover, every 10 mm (closer at the start), with five eyepiece pairs at three eye spacings: no contact.
- Round 21 (29 December): the new clip and the lead against every part around them, the changed frame parts against the rest of the frame: only the threads overlap, as drawn screws do, and two touches of the lead that were there before.
- Round 22 (29 December): the truck rolling in, tipping back and the bar going on touch nothing but their own joints (checked against the round 20 model).
- Round 23 (29 December): each arm lifting off over 19 mm, in the middle and 0.35 mm to each side: no contact except the lip against the beam's end, as intended. The new parts overlap others only where screws sit in their threads and wires in their contacts. Every lead against every part around it.
- The FreeCAD and Blender models hold the same 2,266 parts in the same
  positions; the night field exists only in Blender, and the FreeCAD levelling feet are at their flat-floor setting.

## 5. Not yet updated

**The project was wound down on 29 December 2026. Round 23 is the last version of the models.** Open points of rounds 17 to 23 are at the ends of sections 1.8, 1.10 and 1.12, and in sections 1.13 and 1.14. Also open: no round lifting column on sale was found strong enough, so it has to be custom made (at least 1,360 N of pull, three stages for 400 mm of stroke); its inside is not designed.
The pictures and the README animation show round 20: the later changes are inside the joints or in hidden groups.
Points about bearing caps, the ODU connector and the six-lever cage in the older lists below no longer apply.

**Round 15 (27 December 2026), still open:** measure one Omni 40 mm before the tray is machined; check the heater strap on the 10 and 24 mm pairs; how the eyepieces are matched into pairs.

**Round 14 (26 December 2026), still open:** choose the glue and pull a test ring.

**Round 13 (26 December 2026), still open:** the catch and the stop are calculated, not built. Try the catch on the bench, and proof-test the stop with 240 N·m, before the cage comes off a real telescope. The spring ball is a typical product
with an estimated size.

**Round 12 (26 December 2026), still open:**
- Nothing has been built or powered. The firmware ran on a PC only. It now includes the functions that switch the motor drivers, and builds for the Teensy.
- The size of the switches, the wave spring (60 N) and the ring's 0.6 mm of travel are estimates. Try one clamp with its switch on the bench first: it must open before
  the clamp loses its hold, and stay closed over temperature.
- The control board is laid out again with the new parts (13 more, 191 in all) and passes KiCad's rule check with 0 errors and 0 unconnected; no board has been made. The board inside the model's
  control box shows the new one since round 17.
- The changed lugs, lock pin and switch block are drawn (GB16-MEC-114, -115, -119, -120). The bonded cable clamp on the carbon tube is GB16-MEC-125.

**Round 11 (26 December 2026), still open:**
- The new made parts are drawn since the evening of 26 December (GB16-MEC-114 to -121), and the bulkhead, front ring, left fork arm and camera
  bracket are updated (-101, -107, -108, -111). Front plate, shell, trim bands and the camera's cable clamp followed in round 14 (-122 to -125), with the
  corrected flange (-116).
- The cam levers, spring contacts and M8 connectors are typical products with estimated sizes and masses. No product has been
  chosen. The connector's pull-out force must be checked against the pins and the two-person lift.
- The repeat of the locating pins, the sag and the clamp force are calculated, not measured. Balance, wind, settling and
  tip-over were calculated again with the new masses; the stiffness of the joint itself was calculated in round 14 and changes them very little. Since then the altitude clutch meets its rule in a wet gust, and the tube must not hang on its handles with the cage on: [STATUS.md](STATUS.md#safety-read-this-before-using-the-design).
- On the transfer cart, the housing without its cage has its centre of gravity about 215 mm behind the axis, outside the pads of the released cart: two more pads are designed for it (section 1.5).
- Taking the cage off is described in sections 1.2 and 1.4. Nobody has tried it.

- The rev M generator (`cad/gb16_run.py`), its outputs in `cad/out/` other than the rev N files above, the drawings in
  `drawings/` outside `drawings/revN/`, `design/mass_properties.json`: they still show rev M
  with the red-dot finder. `scripts/run.ps1 -Build` would overwrite the finished model with plain rev M.
- The camera bracket ([drawing 111](../drawings/revN/GB16-MEC-111.pdf)) is **preliminary, not for manufacture**: the hole patterns of the camera
  board and the Raspberry Pi are assumed.
- The verification records and risk entries are internal, no person has reviewed them, and they are not in this repository. Do not rely on the
  revision M figures for the current model. The 250 kg limit (REQ-PD-007) is not met with the base: 262.9 kg.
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
