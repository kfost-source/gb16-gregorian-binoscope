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

**The current model** adds 9.4 kg to revision M: 258.6 kg from the drawn parts, so it does **not** meet the 250 kg limit. Interference was
re-checked for the changed parts only. Drive sizing, wind and tip-over were not re-run
([Current_Model_Changes.md](Current_Model_Changes.md)).

An internal review scored the design at revision M against 61 requirements: 15 pass, 37 at risk (they pass on paper but rest on an estimate or an
untested assumption), 6 unverified and 3 fail. The failures are the gap between the two focus rings (7 mm, 15 mm wanted), the predicted
first-pass factory yield, and the predicted first-year service rate.

## Known faults in the firmware

The star alignment software ([Star_Alignment.md](Star_Alignment.md)) has been tested in simulation only. Two faults are known in it:

- **The alignment page has no Stop button on the screen.** Where the guide mentions a stop button, it does not mean one on the page.
- **The stop command that such a button would send does not end a go-to**, whether it is already moving or still in its 2 s warning.

Two older faults in the stall detector, in `gb16Stall20ms()` of [gb16_onstepx_glue.cpp](../firmware/gb16/gb16_onstepx_glue.cpp), are not
corrected yet either. Do not rely on it to stop a blocked axis.

- **A blocked first slew after power-up can go unnoticed for a long time.** The first encoder reading is compared with zero instead of
  with a real earlier reading. In a computer test with the axis at 100°, the motors stopped after 50 s instead of 0.04 s.
- **False stop at north.** If the azimuth reading jumps between 360° and 0°, the detector sees a blocked axis and switches the motors off.

## What is still needed before anyone builds one

- Firmware compiled and run on the real boards.
- Mirror and eyepiece tolerances repeated with suppliers' real figures. The two sides must be bought as matched sets.
- Load tests of the lifting handles, wind drag, clutch friction and pinch forces measured on hardware.
- Tolerances and finishes on the made parts. The ten drawings cover the critical interfaces only.
- About 9 kg taken out, or the weight limit changed.
- The star alignment that replaces the finder, run on the real controllers.
- Drawings, fastener schedule and the remaining documents brought up to the current model
  ([Current_Model_Changes.md](Current_Model_Changes.md), section 5).

## Reading the documents

The documents grew with the design, so some sections describe an earlier revision; each says which. They also cite internal records
(`dvp/…`) and superseded revisions (`Backup Files/…`) that are not in this repository. Labels in square brackets show where a number
comes from: `[CALC]` calculated, `[SIM]` simulated, `[EST]` estimated, `[ASSUME]` assumed, `[TEST]` to be settled by a test,
`[HUMAN]` needs a person to decide or confirm.
