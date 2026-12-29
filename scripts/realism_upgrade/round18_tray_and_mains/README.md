# Round 18: eyepiece tray and mains inlet (28 December 2026, evening)

What and why: `docs/Current_Model_Changes.md`, section 1.9. Calculated and checked in the models only; nothing built.

- `q18.py` (freecadcmd): builds the 97 changed and 12 new parts. `lead.py` searches the route of the supply's short lead; `cablelib.py` holds the cable functions.
- `run.sh`: puts them into copies of the model pair, with `apply_fc_gui.py` and `apply_bl.py` of round 17.
- `lists.py`: changed and new rows of the parts, screw, joint and mass lists. The gaps were measured with `round9_joints/measure.py` and written with `round17_quick_release/gaps.py`.

Result: 2,207 parts in both models, 262.68 kg with the base, 161.66 kg quoted. The paths point at the cloud machine used (`/root/w`). To go back: `Backup Files/Superseded models/Before tray and mains fix/`.
