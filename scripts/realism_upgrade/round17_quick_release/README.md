# Round 17: quick release (28 December 2026)

Nine steps to take the telescope apart, 11 hand levers, no tools. What and why: `docs/Current_Model_Changes.md`, section 1.8. Calculated only; nothing built.

- `design/`: builds the new parts. `qlib.py` holds the common functions; `q_tube.py` (lugs, cradles, spindles, tube latches), `q_fork.py` (arms, beam, arm latches), `q_base.py` (legs, cage, cover halves), `q_cable.py`, `q_misc.py`, `q_pcb.py` (control board from the
  routed KiCad files in `board/`). `run.sh` puts the result into copies of the model pair with `apply_fc_gui.py` and `apply_bl.py`. `sweep.py`, `near.py`, `ovl.py`, `paths.py`, `lg.py` look for collisions; `arm_latch_lp.py` and `loads.py` are the strength checks.
- `corrections/`: `fixmap.py` holds corrected part descriptions and the two switches of the side clamps that had been left behind; `fixfc.py` and `fixbl.py` write them into the models; `step_drop.py` takes parts out of the STEP file; `rb.py` reads it back.
- `lists.py`, `gaps.py`: parts, screw, joint and mass lists, and the measured gaps. How to call them is in their first lines.

Result: 2,195 parts in both models, 262.23 kg with the base, 161.66 kg quoted. The paths point at the cloud machine used (`/root/w`).
