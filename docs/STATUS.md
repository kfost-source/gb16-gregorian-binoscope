# Status

**Nothing has been built.** There is no prototype, no measured performance and no certification. Everything is calculated.

## Safety: read this before using the design

- **The motor safety shutoff is untested on real hardware.** It is designed to switch both motors off when any of the four clamps of the carbon
  cage or either latch of the tube is open, when the tube or an arm is lifted out of its connector, when the red altitude lock is pushed in, or when its wire breaks. Its logic was tested on a PC only. No switch, clamp or board
  has been built. The functions that switch the real drivers are written and the program builds for the Teensy, but it has never run on one. It has one channel, so a contact that sticks closed is not noticed, and it is
  not a certified safety function. The sizes of the switches and springs are estimates.
- **The shutoff does not hold the tube.** Without the cage the tube is 153 N·m heavy at the back, and the clutch holds about 37 N·m. Only the
  cage or the red lock holds it.
- **The quick release (28 December 2026) is calculated and checked in the 3D models only.** Nothing has been built or tested: no latch, lug, cradle or lever. The latch
  forces are design values that have to be set, measured and proof-tested on real parts. The sag of the cage joint with its four levers stays inside its limit
  only if the cage sits on both locating pins when the levers are closed ([Current_Model_Changes.md](Current_Model_Changes.md), section 1.10).
- **The mirror housing without its cage (71 kg) tips back when it is lifted by its handles.** Its centre of gravity is about 155 mm behind the middle of the handles. So do not lift it by hand:
  the telescope sets it down on its cart by itself, and a lifting frame on four lugs hangs it level from a crane. Cart, lugs and frame are calculated only, never built or load-tested.
- **The lifting gear is not released.** Drawings 138 (lifting frame), 139 (pier truck), 140 (lifting bar for the pier unit) and 141 (block under the hub) need a qualified person's check, and each piece has to pass its
  200 kg load test, before anyone lifts with it. The pier unit weighs 87 kg ([Current_Model_Changes.md](Current_Model_Changes.md), sections 1.12 and 1.13).
- **The red lock is calculated, not tested.** The stop it works on carries 400 N·m in calculation, against 153 N·m from the bare tube **resting** on the pin. A
  tube that drops onto the pin is roughly estimated at 480 N·m, more than has been calculated. So, before any cage lever is opened: tube level, push the pin
  in, turn it a quarter clockwise until it clicks, then turn the tube nose-up by hand until it rests on the pin. The catch must be tried on
  a bench, and the stop proof-tested with 240 N·m, before the cage comes off a real telescope.
- **One calculated margin falls short of the design's own rules, and one only just meets them:**

| Margin | Current model | Rule |
|---|---|---|
| Lifting points: two handles rated 185 kg each, tube with its cage, 93.4 kg | **3.97** | 4 |
| Altitude clutch, wet, in an 8 m/s gust, rear cover off | **1.52** | 1.5 |

  So the tube must not hang on its handles with the cage on, and does not have to: the cage comes off first and the telescope sets the housing (71.5 kg) down on its cart.
  With the rear cover on, the same clutch case is 1.59. Both are for the lowest setting of the clutch (37.0 N·m) and the stronger bronze of its worm wheel. Both wind figures assume a wind force factor of 1.2; a higher
  real one would lower them. Nothing has been measured and no person has reviewed these figures.
- **The drawings are a prototype issue** that no supplier has confirmed. The switch pockets wait for a chosen switch, and the camera bracket is not for manufacture.
  **Sheet 116, the flange of the carbon tube, was wrong until this correction:** it showed the glue on a 22 mm skirt. The tube is glued into the bore, 33 mm long. Do not use older copies of it,
  or of sheet 107, whose ring had no room for glue
  ([drawings/revN](../drawings/revN/README.md)).
- **Do not put the housing on the released transfer cart without its cage.** Its weight then lies outside the cart's pads. A cart with two more pads is designed for
  this (`cad/out/GB16_Cart_revN.*`). It is 40 mm higher since 28 December, clears the lugs and red levers of the quick release in the model, and takes the housing straight from the telescope. It is calculated only, never built or tried on grass.
- **The glue joint of the carbon tubes is untested.** The epoxy first chosen is stiffer than wanted. Choose the glue and pull a test ring before any tube is glued.
- **The parts chosen on 27 December 2026 have not been bought or measured** ([Current_Model_Changes.md](Current_Model_Changes.md), section 1.6). Measure one 40 mm eyepiece before the tray is
  machined: its seat is provisional. The chosen guide blocks have a light preload; by calculation 94.4 % of instruments then meet every alignment limit, where the design's rule is 95 %.
  The tube connector chosen that day (ODU) has been replaced by self-mating Glenair HiPer-D connectors (500 matings in the data sheet). Float, joining force, joined distance and covers are settled from published data and cautious assumptions ([Current_Model_Changes.md](Current_Model_Changes.md), section 1.14); measure them on the first pair.

## What has been checked, at revision M

| Check | Result |
|---|---|
| Interference between all solids in CAD, at three eye spacings and three altitudes | none |
| Light path | no part in the beam |
| Blender model against CAD, part for part | 1,729 of 1,729 objects match |
| Controller board, KiCad design-rule check | 0 errors |
| Firmware logic, tested on a computer, not on the boards | all tests pass |
| Calculated tip-over angle | 11.3° |
| Calculated mass | 249.84 kg against a limit of 250 kg |

**The current model** weighs 262.9 kg with its base, 13.7 kg more than revision M, so it does **not** meet the 250 kg limit as that was
written. The weight now quoted, 161.91 kg, is the telescope and fork mount only: it leaves out the base assembly (100.5 kg), eyepieces,
observing chair and battery. Interference was
re-checked for the changed parts only. Drive sizing, wind and tip-over were calculated again for the current model, but those records are internal and
no person has reviewed them, so do not rely on the revision M figures above for the current model
([Current_Model_Changes.md](Current_Model_Changes.md)). The camera bracket is drawn on assumed hole patterns and is not ready to be made.

An internal review scored the design at revision M against 61 requirements: 15 pass, 37 at risk (they pass on paper but rest on an estimate or an
untested assumption), 6 unverified and 3 fail. The failures are the gap between the two focus rings (7 mm, 15 mm wanted), the predicted
first-pass factory yield, and the predicted first-year service rate.

## Firmware: corrected faults and what is open

**No firmware has run on a real board.** Both programs have been built (27 December 2026), the mount computer's (OnStepX with the GB-16 additions) for the
Teensy 4.1 and the web server's for the ESP32. Neither has been loaded on a board. Everything below was tested on a PC only, against simulated chips.

New on 27 December 2026: **an event log on the web server.** It keeps what the telescope reported (an open cage clamp, a motor or encoder fault, a refused
go-to) also after the power is off, and shows it on the page "Log" behind the login. It was tested on a PC, and the part that writes the memory on an
emulated ESP32, not on real hardware. **Update both programs together:** with an older mount computer program the log holds only the web server's own events.

Corrected in December 2026 (details in [firmware/README.md](../firmware/README.md)):

- **Go-tos stopped far short.** A wrong motor scale in the settings (`AXISn_COUNTS_PER_DEGREE`) would have moved the telescope only 0.16° to 0.25° for each
  degree asked. If your copy of
  [OnStepX.Config.gb16.h](../firmware/config/OnStepX.Config.gb16.h) has a line `#define AXIS1_COUNTS_PER_DEGREE`, it has the fault: download again.
- The tracking correction would never have come on after power-up until Resume was pressed.
- A go-to with J2000 coordinates ended about 0.4° beside the object.
- The stall detector stopped the motors when the azimuth reading passed between 360° and 0°.
- After power-up, or after a push by hand, a blocked slew could go unnoticed for a long time.
- The tracking correction stayed off after a full-speed slew, and could keep turning an axis slowly after a stop.
- At the end of a fast move, or in a fast sweep, the stall detector could take the encoder's own small error for a blocked axis: about 1 in
  10,000 fast moves with the error assumed in the test. After the correction there were none in 300,000 simulated moves.
- The alignment page had no Stop button, and its stop command did not end a go-to.
- The telescope's web pages had no login. Earlier versions of this page said the alignment page was behind the telescope's web login; that was
  wrong. Smart Web Server 2.11d asks for a password only on its network page. A login now stands in front of every page; without it only the
  login page, opening the alignment page (not its commands) and Stop work.
- The network page had the maker's default password, and one login there opened it for everybody. The telescope's own login now covers it, and
  weak new passwords are refused.
- The Wi-Fi could start with the maker's "password", and settings changed on the network page did not reach the start-up. It now starts with the
  password on the telescope's label or a proper one of the owner's, and uses the page's settings at the next start.
- The buzzer before a star alignment sweep sounded for 0.19 s of its 2 s, and only before the first sweep on a star. Every sweep that starts from
  rest, or out of a slow move, now sounds it for the full 2 s before the tube moves.

Still open:

- The safety shutoff has never run on real hardware (see the top of this page).
- A push backwards by hand while tracking stops the motors, because the detector cannot tell a hand from an obstacle. "The way is clear:
  motors on" on the alignment page switches them on again.
- Risk entries for star alignment, the motors-on button, the stop when an encoder fails and a loose cage are drafted, but no person has reviewed them.
- The sky camera's software ([Sky_Camera.md](Sky_Camera.md)) is untested on real hardware: it has not run with a real camera, real photos, the
  real star-matching program (ASTAP) or a Raspberry Pi.
- Planetarium apps connect to the telescope without any login.
  Anyone who knows the telescope's Wi-Fi passphrase can still move it that way.
- Both programs have been built but never loaded on a board. Untried on hardware are the login, the network page, the Wi-Fi start-up, the event log, the buzzer and the
  link that passes a web page's commands to the mount computer. The link has not run over a real serial line, the Wi-Fi has not run on a real
  radio or with a real phone, and nobody has heard the buzzer on the real board.
- **Do not count on the buzzer as a warning of every movement.** Moves at 0.1°/s or slower start without it, by choice: the arrows, the slow runs
  over the edges and the small corrections.
- The functions that read the encoders and switch the motors have only met simulated chips. Encoder zeros and directions, motor directions and the serial
  numbers of the temperature sensors must be found on the first telescope.
- An owner who changes the Wi-Fi password and forgets it can only get back in through the ESP32's USB socket, with the lid off.
- The settings password cannot be changed yet.
- The red-on-black alignment page has not been tried on a real phone or in the dark.
- The board tests in [firmware/README.md](../firmware/README.md) must be done before the motors are powered.

## What is still needed before anyone builds one

- Both programs run on the real boards.
- Mirror and eyepiece tolerances repeated with suppliers' real figures. The two sides must be bought as matched sets.
- The lifting frame, its four lugs and the housing cart built and proof-tested, after a qualified person has checked drawing 138; the same for the pier truck, the lifting bar and the block (139, 140, 141).
- One cage clamp with its switch tried on the bench, then the whole shutoff on the real board, with the program halted too.
- The latches of the quick release built and proof-tested.
- Load tests of the lifting handles, wind drag, clutch friction and pinch forces measured on hardware.
- Tolerances and finishes on the made parts. The drawings cover the critical interfaces only.
- About 12 kg taken out, or the weight limit rewritten to match the quoted weight.
- The star alignment that replaces the finder, run on the real controllers, and the sky camera's software run with the real camera.
- Drawings, fastener schedule and the remaining documents brought up to the current model
  ([Current_Model_Changes.md](Current_Model_Changes.md), section 5).

## Reading the documents

The documents grew with the design, so some sections describe an earlier revision; each says which. They also cite internal records
(`dvp/…`) and superseded revisions (`Backup Files/…`) that are not in this repository. Labels in square brackets show where a number
comes from: `[CALC]` calculated, `[SIM]` simulated, `[EST]` estimated, `[ASSUME]` assumed, `[TEST]` to be settled by a test,
`[HUMAN]` needs a person to decide or confirm.
