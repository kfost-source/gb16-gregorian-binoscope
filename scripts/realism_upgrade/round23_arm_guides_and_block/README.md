# Round 23: guides for the arm connectors, block under the hub, leads (29 December 2026)

What and why: `docs/Current_Model_Changes.md`, section 1.14. Checked in the models only; nothing built. Last round of the project.

- `q23_connectors.py` (freecadcmd, with `pre23.py`): dowels, floating plates and new connectors at the arms; springs and shims at the tube.
- `route23.py`, `q23_leads.py`: eleven leads laid clear of their neighbours.
- `q23_block_notes.py`: the block under the hub (hidden group `Pier_HubBlock`), corrected notes, and the list of all changes for the two models.
- `run23.sh` with `apply_fc_gui.py`, `apply_bl.py`, `fc_mat.py`, `bl_materials2.py`: puts everything into copies of the model pair. `pathfix.py` clears folder names of the computer from the Blender file.
- `lists.py`: the changed rows of the parts, screw, joint and mass lists.

Result: 2,266 parts, 161.91 kg quoted, 262.9 kg with the base. The paths point at the cloud machine used (`/root/w`).
