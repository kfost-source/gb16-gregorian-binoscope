# Round 15: parts chosen by the owner (27 December 2026)

ODU tube connector on a collar of the encoder cup, HIWIN guide blocks with light preload (text only), five eyepiece pairs. What and why: `docs/Current_Model_Changes.md`, section 1.6.

- `mod_parts.py` (freecadcmd) makes the parts from the round 14 model: 109 re-made or new, 41 removed. `apply_fc_gui.py` and `apply_bl.py` (as in round 14) put them into copies of the two files; `txt.py` with `txt_edit.py` the read-me inside the .blend.
- `look_bl.py`, `look_fc.py`, then `cmpall.py`: positions, modifiers, drivers, materials, texture maps, face colors and properties of ALL parts, before against after. Run them after every change. Result here: nothing else changed
  (two foot rods show another bounding box in FreeCAD, only because it is computed roughly on their threads; same volume).
- `chk.py` masses and balance; `cmp3.py` FreeCAD against Blender; `ovl.py` overlaps; `sweep.py` tilt range.
- `bommerge.py`, `lists.py`, `jg.py`: parts list, joints and joint gaps. The parts list is merged, not overwritten: it holds corrections by hand that `round6_finder_removal/bom.py` does not know.

Needs `ext/` from `extract.py` and the common scripts as in round 14. Paths point at the scratch folder used at the time.
