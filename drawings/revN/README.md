# GB-16 interface drawings, rev N (2026-12-23; 101, 107 and 111 changed 2026-12-26)

Rev N sheets for the parts that differ from the rev M drawings, read from `model/GB16_Binocular_Telescope.FCStd` (design only, nothing built).
The rev M sheets are in [`drawings/`](../). A sheet not listed here as rev N stays valid at rev M.

| Sheets | State |
|---|---|
| 101, 102, 104, 105, 107, 108, 110 | part changed: rev N issued; reason in `drawing_index.csv` |
| 103, 106, 109 | part unchanged: the rev M sheet stays valid |
| 112 rear cover, 113 balance bar | new sheets |
| **111 camera bracket** | new, **PRELIMINARY - NOT FOR MANUFACTURE** |

**Camera bracket (111).** The camera board's 30 mm square M2.5 hole pattern and the inside layout of the Raspberry Pi case are assumed, not
checked against real parts. Affected dimensions carry a red `*`. The bracket was moved in 19 mm on
26 December 2026 and now seats on the ring, held by two M4 x 16 screws in tapped holes (sheet 107, left ring only). Sheet 101 gained the hole for the camera's power lead.

**Not on any sheet yet: the quick-release cage and the safety loop (26 December 2026).** The sheets still show the old joint, with 34 screws between
the carbon tubes and the white housing. The flange, front plate, shell, trim, bulkhead, left fork arm and camera bracket have changed since, and the
new lugs, lock pin, switch block and cable clamp have no drawing. See [Current_Model_Changes.md](../../docs/Current_Model_Changes.md), sections 1.2, 1.3 and 5.

Tolerances that are a choice made for this issue, not an existing rule, are marked `[REV N CHOICE]` on the sheets. Prototype issue: no supplier has
confirmed any of them.

## Files
- `GB16-MEC-*.pdf`, `GB16_MEC_drawings_revN_all.pdf`: the sheets. `hole_tables/`: hole lists. `drawing_index.csv`: status and changes.
- [`cad/out/Fasteners_revN.csv`](../../cad/out/Fasteners_revN.csv): screw and torque list. [`Joints_revN.csv`](../../cad/out/Joints_revN.csv): what holds each part.

Paths beginning with `dvp/` in the notes on the sheets point to internal records that are not in this repository.
