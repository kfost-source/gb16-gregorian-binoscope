# GB-16 interface drawings, rev N (2026-12-23; quick-release cage added 2026-12-26, quick release of the whole telescope 2026-12-28, lifting frame, pier truck and lifting bar 2026-12-29)

Rev N sheets for the parts that differ from the rev M drawings, read from `model/GB16_Binocular_Telescope.FCStd` (design only, nothing built).
The rev M sheets are in [`drawings/`](../). A sheet not listed here as rev N stays valid at rev M.

| Sheets | State |
|---|---|
| 101, 102, 104, 105, 107, 108, 110 | part changed: rev N issued; reason in `drawing_index.csv` |
| 103, 106, 109 | part unchanged: the rev M sheet stays valid |
| 112 rear cover | new sheet |
| 114, 115 clamp lugs; 116 carbon-tube flange; 117 locating pin, seat and pad; 118 camera shoe; 119 lock switch block; 120 red altitude lock; 121 rear balance bar | new sheets for the quick-release cage and the safety loop |
| 122 housing front plate; 123 housing shell; 124 trim bands; 125 cable clamp of the sky camera | first drawings of parts that had none (26 December, round 14) |
| 128 tube lug; 129 cradle; 130 spindle; 131 tube flange; 132 tube latch shaft; 133 arm latches, link and ledges; 134 cross-beam sockets; 135 leg latch | new sheets for the quick release (28 December, round 17) |
| 136 lifting lug; 137 floating plate of the tube connector | new sheets for the housing lift and the Glenair connectors (28 December, round 19) |
| **138 lifting frame** (3 sheets: welds, single parts, load test) | new (29 December, round 21), **NOT RELEASED**: a qualified person has to check it, and the frame has to pass the 200 kg load test, before anyone lifts with it |
| **139 pier truck** (2 sheets), **140 lifting bar for the pier unit**, with the threads in the cross-beam | new (29 December, round 22), **NOT RELEASED**: the same conditions, a qualified person's check and the load tests |
| **141 block under the hub** of the pier unit | new (29 December, round 23), **NOT RELEASED**: a qualified person's check and a 200 kg standing test |
| 142 floating plate of the arm connectors | new sheet (29 December, round 23) |
| 126 encoder cover; 127 eyepiece tray | 126 drawn anew for the closed cover (round 17). **127 is on HOLD**: the two 45.2 mm seats for the 40 mm pair wait until an Omni 40 mm has been measured. 127 reissued the same evening (round 18): seats, rim and outside 9 mm further out |
| 113 front balance bar | **withdrawn**: the part is no longer in the design (replaced by 121) |
| **111 camera bracket** | new, **PRELIMINARY - NOT FOR MANUFACTURE** |

**Camera bracket (111).** The camera board's 30 mm square M2.5 hole pattern and the inside layout of the Raspberry Pi case are assumed, not
checked against real parts. Affected dimensions carry a red `*`. The bracket now sits with three V-grooves on the
balls of the shoe (118), which stays on the left front ring (107) with two M4 x 12 screws.

**Lock catch (26 December, round 13).** 108, 119 and 120 changed: the red pin has an L-shaped slot, two ball dimples and a white line; its block has a guide screw and a spring ball. 120 is no longer on hold; the catch has only been calculated and still has to be tried on the bench.

**Connectors, housing lift (28 December, night, round 19).** 33 sheets now. Reissued: 101, 122, 123, 124 (holes and gaps for the lifting lugs), 108, 128, 129, 134 (pockets and holes for the floating Glenair HiPer-D connectors; one spindle screw less in the left cradle, 129). The altitude worm wheel (now CuSn12Ni2) and the drive hub (0.15 mm shorter) have no sheet of their own. The lifting frame is on 138 (`cad/out/GB16_LiftFrame.step`).

**Arm connectors, hub block (29 December, round 23).** 38 drawings now. Reissued: 108 and 134 (guide dowels, floating plate, new connector numbers), 128 (deeper pocket with shim), 129 and 137 (centring springs), 122 (only a word: four pads of the cage, not six). 142 is new. 141 is new and, like 138 to 140, not made by `make_revN.py`. Its solid is `cad/out/GB16_HubBlock.step`.

**Pier unit (29 December, round 22).** 139 and 140 added (`cad/out/GB16_PierTruck.step`, `GB16_PierLiftingBar.step`). 140 also shows the two M12 threads in the top of the cross-beam; sheet 134 (its arm sockets) does not.

**Lifting frame (29 December, round 21).** 138 added. 136 reissued: only the two stresses in its note changed (21 and 14 MPa).

**Rear cover (28 December, night, round 20).** 112 reissued: one piece again, eyepiece window 176 x 132 mm.

**Quick release (28 December, round 17).** 31 sheets then. Reissued: 108 (arm with one-piece bearing head and dovetail foot; no cap), 112 (rear cover in two halves; one piece again since round 20), 117 (two pads per flange instead of three; the seats and pins stay) and 126 (closed cover, no collar for a connector).
The parts of all other sheets are the same shape in the model before and after. The frames agree with the model where they can be measured; free lofted flanks (108, 128, 129, 134) and
the lever's seat (132) cannot be read from the model and are marked "not checkable" in `drawing_index.csv`.
114: the slot and the switch pocket of the side lug have no use any more (four clamps); a new part can leave them out. Everything is a prototype issue: no supplier has looked at the fits.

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
