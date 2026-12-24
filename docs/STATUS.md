# Status

**Nothing has been built.** There is no prototype, no measured performance and no certification. Everything is calculated.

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

**The current model** weighs 258.6 kg with its base, 9.5 kg more than revision M, so it does **not** meet the 250 kg limit as that was
written. The weight now quoted, 157.3 kg, is the telescope and fork mount only: it leaves out the base assembly (100.9 kg), eyepieces,
observing chair and battery. Interference was
re-checked for the changed parts only. Drive sizing, wind and tip-over were not re-run
([Current_Model_Changes.md](Current_Model_Changes.md)).

An internal review scored the design at revision M against 61 requirements: 15 pass, 37 at risk (they pass on paper but rest on an estimate or an
untested assumption), 6 unverified and 3 fail. The failures are the gap between the two focus rings (7 mm, 15 mm wanted), the predicted
first-pass factory yield, and the predicted first-year service rate.

## Firmware: corrected faults and what is open

**There is no loadable firmware yet.** Some hardware functions, among them the one that reads the axis encoders, are not written. Everything
below was tested on a PC only.

Corrected in December 2026 (details in [firmware/README.md](../firmware/README.md)):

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

Still open:

- A push backwards by hand while tracking stops the motors, because the detector cannot tell a hand from an obstacle. "The way is clear:
  motors on" on the alignment page switches them on again.
- The risk assessment does not cover star alignment, the motors-on button or the stop when an encoder fails.
- The sky camera's software ([Sky_Camera.md](Sky_Camera.md)) is untested on real hardware: it has not run with a real camera, real photos, the
  real star-matching program (ASTAP) or a Raspberry Pi.
- Planetarium apps connect to the telescope without any login.
  Anyone who knows the telescope's Wi-Fi passphrase can still move it that way.
- Nothing has been compiled for the ESP32 or the Teensy. That includes the login, the network page fix and the link that passes a web page's
  commands to the mount computer; the link has not run over a real serial line.
- About 25 hardware functions for the Teensy are not written. They are declared at the top of
  [host.cpp](../firmware/star_align/tests/host/host.cpp).
- The Wi-Fi must be started by `gb16WifiStart`. The web server's own start-up would use the maker's "password" for the Wi-Fi itself.
- Wi-Fi settings changed on the network page are stored but not used: `gb16WifiStart` does not read them. The settings password cannot be
  changed yet.
- The red-on-black alignment page has not been tried on a real phone or in the dark.
- The board tests in [firmware/README.md](../firmware/README.md) must be done before the motors are powered.

## What is still needed before anyone builds one

- Firmware compiled and run on the real boards.
- Mirror and eyepiece tolerances repeated with suppliers' real figures. The two sides must be bought as matched sets.
- Load tests of the lifting handles, wind drag, clutch friction and pinch forces measured on hardware.
- Tolerances and finishes on the made parts. The ten drawings cover the critical interfaces only.
- About 9 kg taken out, or the weight limit rewritten to match the quoted weight.
- The star alignment that replaces the finder, run on the real controllers, and the sky camera's software run with the real camera.
- Drawings, fastener schedule and the remaining documents brought up to the current model
  ([Current_Model_Changes.md](Current_Model_Changes.md), section 5).

## Reading the documents

The documents grew with the design, so some sections describe an earlier revision; each says which. They also cite internal records
(`dvp/…`) and superseded revisions (`Backup Files/…`) that are not in this repository. Labels in square brackets show where a number
comes from: `[CALC]` calculated, `[SIM]` simulated, `[EST]` estimated, `[ASSUME]` assumed, `[TEST]` to be settled by a test,
`[HUMAN]` needs a person to decide or confirm.
