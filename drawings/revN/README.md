# GB-16 interface drawings, rev N (2026-12-23; quick-release cage added 2026-12-26)

Rev N sheets for the parts that differ from the rev M drawings, read from `model/GB16_Binocular_Telescope.FCStd` (design only, nothing built).
The rev M sheets are in [`drawings/`](../). A sheet not listed here as rev N stays valid at rev M.

| Sheets | State |
|---|---|
| 101, 102, 104, 105, 107, 108, 110 | part changed: rev N issued; reason in `drawing_index.csv` |
| 103, 106, 109 | part unchanged: the rev M sheet stays valid |
| 112 rear cover | new sheet |
| 114, 115 clamp lugs; 116 carbon-tube flange; 117 locating pin, seat and pad; 118 camera shoe; 119 lock switch block; 120 red altitude lock; 121 rear balance bar | new sheets for the quick-release cage and the safety loop |
| 122 housing front plate; 123 housing shell; 124 trim bands; 125 cable clamp of the sky camera | first drawings of parts that had none (26 December, round 14) |
| 113 front balance bar | **withdrawn**: the part is no longer in the design (replaced by 121) |
| **111 camera bracket** | new, **PRELIMINARY - NOT FOR MANUFACTURE** |

**Camera bracket (111).** The camera board's 30 mm square M2.5 hole pattern and the inside layout of the Raspberry Pi case are assumed, not
checked against real parts. Affected dimensions carry a red `*`. The bracket now sits with three V-grooves on the
balls of the shoe (118), which stays on the left front ring (107) with two M4 x 12 screws.

**Lock catch (26 December, round 13).** 108, 119 and 120 changed: the red pin has an L-shaped slot, two ball dimples and a white line; its block has a guide screw and a spring ball. 120 is no longer on hold; the catch has only been calculated and still has to be tried on the bench.

**Chosen parts (27 December, round 15).** No sheet changes: none of them shows a part that was re-made. The encoder cup (`Alt_BearingCover_L`, with its new connector collar) and
the eyepiece tray (`Pier_AccessoryTray`) are made parts without a drawing. When they are drawn: the tray's 45.2 mm seat for the 40 mm pair is PROVISIONAL until an Omni 40 mm has been
measured, and the connector cut-out is dia 20.1 +0.1 with 18.1 +0.1 across the flats in a 4 mm panel (6 mm at most).

**On hold.** 114, 115, 119: the switch pockets are for an estimated switch size.
125: the camera lead's diameter is assumed.

**Glue joint (26 December, round 14).** 116 was wrong: the tube is glued into the flange's bore, 33 mm long, not onto the 22 mm skirt. 107 and 116
now have the bore 448.6 mm for a 0.3 mm glue line. **Do not use older copies of 107 or 116.**

Tolerances that are a choice made for this issue, not an existing rule, are marked `[REV N CHOICE]` on the sheets. Prototype issue: no supplier has
confirmed any of them.

## Files
- `GB16-MEC-*.pdf`, `GB16_MEC_drawings_revN_all.pdf`: the sheets. `hole_tables/`: hole lists. `drawing_index.csv`: status and changes.
- [`cad/out/Fasteners_revN.csv`](../../cad/out/Fasteners_revN.csv): screw and torque list. [`Joints_revN.csv`](../../cad/out/Joints_revN.csv): what holds each part.

Paths beginning with `dvp/` in the notes on the sheets point to internal records that are not in this repository. Numbers such as OI-127 or D-050 on the
sheets belong to those records too.
