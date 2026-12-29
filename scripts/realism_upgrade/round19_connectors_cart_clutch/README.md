# Round 19: connectors, housing lift, altitude clutch (28 December 2026, night)

What and why: `docs/Current_Model_Changes.md`, section 1.10. Calculated and checked in the models only; nothing built, nothing ordered.

- `q19.py`, `q19_conn.py`, `q19_lift.py` (freecadcmd): build the changed and new parts (connectors and leads; lugs and lever hubs; worm wheel and drive hub).
- `q19x.py`: the housing cart and the lifting frame as hidden groups. Shapes go through STEP, because seven of them did not reopen from the FreeCAD file.
- `run19.sh` with `apply_fc_gui.py`, `apply_bl.py`: put them into copies of the model pair.
- `chk19.py` overlaps, `mot19.py` lifting tube and arms out and floating the connectors, `bal19.py` balance.
- `lists.py`: changed and new rows of the parts, screw, joint and mass lists. The gaps were measured with `round9_joints/measure.py`.

Result: 2,240 parts in both models, 262.92 kg with the base, 161.89 kg quoted, 1.00 N·m out of balance. The paths point at the cloud machine used (`/root/w`). To go back: `Backup Files/Superseded models/Before tray and mains fix/` (undoes rounds 18 and 19).
