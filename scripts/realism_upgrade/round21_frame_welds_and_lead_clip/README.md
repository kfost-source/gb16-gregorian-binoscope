# Round 21: lifting frame with weld sizes, second clip on the tube lead (29 December 2026)

What and why: `docs/Current_Model_Changes.md`, section 1.12. Checked in the models only; nothing built.

- `q21_frame.py` (freecadcmd): the changed and new frame parts from the drawing work (GB16-MEC-138), and the corrected note of the clutch stop shim.
- `q21_lead.py` (freecadcmd): the clip in the left spindle and the new end of the tube lead. `run21.sh` puts both into copies of the model pair with round 19's `apply_fc_gui.py` and `apply_bl.py`.
- `lists.py`: the changed rows of the parts, joint and mass lists.

Result: 2,238 parts, 161.87 kg quoted, 262.9 kg with the base. The paths point at the cloud machine used (`/root/w`).
