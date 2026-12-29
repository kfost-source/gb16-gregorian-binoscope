# Round 22: truck and lifting bar for the pier unit (29 December 2026)

What and why: `docs/Current_Model_Changes.md`, section 1.13. Checked in the models only; nothing built.

- `q22.py` (freecadcmd): puts the parts of the truck and the bar into hidden groups, and the two M12 threads with their plugs into the cross-beam. `run22.sh` puts them into copies of the model pair with round 19's `apply_fc_gui.py` and `apply_bl.py`.
- `lists.py`: the changed rows of the parts, screw, joint and mass lists.

Result: 2,240 parts, 161.88 kg quoted, 262.9 kg with the base. The paths point at the cloud machine used (`/root/w`).
