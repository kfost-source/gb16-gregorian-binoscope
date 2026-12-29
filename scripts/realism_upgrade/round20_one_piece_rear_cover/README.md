# Round 20: rear cover in one piece again (28 December 2026, night)

What and why: `docs/Current_Model_Changes.md`, section 1.11. Checked in the models only; nothing built.

- `q20.py` (freecadcmd): cuts the higher window into the one-piece cover of round 16 and makes its trim. `run20.sh` puts them into copies of the model pair with round 19's `apply_fc_gui.py` and `apply_bl.py`.
- `rcpath.py`, `rcfinal.py`: distance to everything inside along the way out, with all eyepieces and eye spacings, from the shapes in the demo page (`cdump.js`).
- `lists.py`: the changed rows of the parts, joint and mass lists.

Result: 2,237 parts, 262.89 kg with the base, 161.87 kg quoted. The paths point at the cloud machine used (`/root/w`).
