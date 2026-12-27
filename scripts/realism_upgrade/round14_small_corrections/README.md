# Round 14: small corrections (26 December 2026)

`mod_fix.py` makes the parts from the round 13 model: 37 re-made, 4 new (the glue lines of the carbon tubes), 2 removed (old text "LIFT POINT 80 kg").
`chk.py` masses, balance and changed parts; `cmp3.py` FreeCAD against Blender; `ovl.py` overlaps; `sweep.py` tilt; `txt.py` with `txt_edit.py` the read-me inside the .blend.
Common scripts and materials: as in round 13. Paths point at the scratch folder used at the time.
What changed and why: `docs/Current_Model_Changes.md`, round 14.

**Faults found after the first issue and corrected on 26/27 December** (shapes in FreeCAD unchanged):
- The carbon tubes lost their black flocking inside, and in Blender their carbon pattern: a part with more than one material came back in its first one.
  Put back with `fix_tube_look.py` (Blender) and `fix_tube_look_fc.py` (FreeCAD, colours per face).
- In Blender the three foot knobs floated 133, 59 and 35 mm above their rods, because the scene's foot height was taken out of the new meshes. Put back with `fix_knobs.py`.
- In Blender the four new glue rings stayed whole in the section view. They now have the flange's Cutaway modifier (`fix_glue_section.py`).
- Older, in FreeCAD only: the colour lists of `Housing_Shell` and `Bridge_Box` no longer fitted their faces. Put back with `fix_inside_black_fc.py`.

`apply_bl.py` and `apply_fc_gui.py` here keep the look and the scene's height of a re-made part, and `apply_bl.py` gives a new part the modifiers of the part named as `like`. **Use these two for the next change**, not the copies of earlier
rounds; `apply_bl.py` needs `ext/index.json` from `extract.py`. Tested: the whole round repeated from the round 13 .blend gives the corrected model.
After every change also compare materials, texture maps, modifiers and positions of ALL parts in the .blend with the version before.
