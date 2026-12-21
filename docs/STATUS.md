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

An internal review scored the design against 61 requirements: 15 pass, 37 at risk (they pass on paper but rest on an estimate or an
untested assumption), 6 unverified and 3 fail. The failures are the gap between the two focus rings (7 mm, 15 mm wanted), the predicted
first-pass factory yield, and the predicted first-year service rate.

## What is still needed before anyone builds one

- Firmware compiled and run on the real boards.
- Mirror and eyepiece tolerances repeated with suppliers' real figures. The two sides must be bought as matched sets.
- Load tests of the lifting handles, wind drag, clutch friction and pinch forces measured on hardware.
- Tolerances and finishes on the made parts. The ten drawings cover the critical interfaces only.
- Drawings, parts list, mass budget and documents brought up to the current model
  ([CHANGES_SINCE_REV_M.md](CHANGES_SINCE_REV_M.md)).

## Reading the documents

The documents grew with the design, so some sections describe an earlier revision; each says which. They also cite internal records
(`dvp/…`) and superseded revisions (`Backup Files/…`) that are not in this repository. Labels in square brackets show where a number
comes from: `[CALC]` calculated, `[SIM]` simulated, `[EST]` estimated, `[ASSUME]` assumed, `[TEST]` to be settled by a test,
`[HUMAN]` needs a person to decide or confirm.
