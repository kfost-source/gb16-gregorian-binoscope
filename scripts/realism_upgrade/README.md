# Realism upgrade

Scripts that built the detailed parts in `model/GB16_Binocular_Telescope.blend` and `.FCStd` from the earlier "Enhanced 3D" pair.
They work inside their own folder: copy this folder somewhere outside the project first.

1. Copy the pair from `Backup Files/Superseded models/Enhanced 3D/` into a subfolder `base/`.
2. `freecadcmd extract.py`, then `freecadcmd extract_power_label.py`: export the parts to be replaced into `ext/`.
3. `freecadcmd mod_gears.py`, `mod_guard.py`, `mod_base.py`, `mod_labels.py`, `mod_handset.py`: build the new parts into `mods/`.
4. `freecad.exe apply_fc_gui.py` with `GB_ARGS="in=<base.FCStd> out=<out.FCStd> mods=<list>"` (full Windows paths).
5. `blender -b base/GB16_Binocular_Telescope.blend --python apply_bl.py -- --mods <list> --save <out.blend>`;
   add `--shots preview_shots.json --out <folder>` in a separate run on the result for the review pictures.
6. `freecadcmd clash.py`: overlaps between the changed parts and everything else in `out/GB16_Binocular_Telescope.FCStd`.

Module list: `gears,belts,guard,base_wheels,base_welds,base_feet,base_cap,labels,handset`.

## round2/

Second set of changes (inlays, motors, front dampers, quick-disconnect, rear cover). Same steps with the scripts in `round2/`;
put the pair from `Backup Files/Superseded models/Before rear cover and round 2/` in `base/`. Modules: `inlay,motor,tmd,qd,cover`.
`bal.py` gives the change of balance about the altitude axis (-0.72 kg.m, tail-heavy).

## round3/

Third set: focusers, eyepiece tray, observing chair, battery and mains cable, rounded edges, balance weights. Base pair:
`Backup Files/Superseded models/Before round 3/`. The modules are applied in stages, and the parts are exported again
after each one, because each stage works on the result of the one before (`GB_EXT` names the export folder, `GB_BASE` the
FreeCAD file):

1. `ext`: base pair. Modules `focus,tray,chair,power`.
2. `ext1`: `edges.py` and `vis.py` list the sharp edges that show (`vis1.json`); `mod_edges.py` rounds them (`edges0..7`, `GB_SHARD=k/8`).
3. `ext2`: the same with `vis2.json` and `mod_edges2.py` (`second0..5`, `GB_SHARD=k/6`).
4. `ext3`: `mod_third.py` (balance weights, leg bumpers, last hand-made edges).
5. `ext4`: `mod_fix.py`, then `mod_wedge.py` with `vis4.json` (`wedge0..7`), `mod_trim.py`, `mod_knob.py`; export again after `fix`.

Checks: `clash3.py`, `travel2.py` (focuser travel, eye spacing), `smp.py` + `swing2.py` (altitude swing), `low2.py` (pier fully
down), `balsum.py` (balance; needs the round 2 export beside this folder as `../w2/ext`), `cmp_fc.py` + `cmp_bl.py` (both models
agree), `energy.py` (battery size).

Masses entered for the new parts are estimates; the mass budget in `design/` has not been updated for them.

`r2lib.py` and `cablelib.py` (from round 2) are copied into `round3/` because `r3lib.py` imports them.

## round4/

Controller board in the Remote Slew box and the weather probe. Base pair: `Backup Files/Superseded models/Before round 4/`,
exported with `extract.py` to `ext4`.

1. The board comes from the routed KiCad file, not from `electronics/out/GB16_Controller_P1_board.json` (that file's part
   positions do not match the routed board). Export it with KiCad 10:
   `kicad-cli pcb export step --include-tracks --include-pads --include-silkscreen --include-soldermask --include-zones --subst-models -f -o ../w4/kicad/board_full.step electronics/kicad/GB16_Controller_P1.kicad_pcb`,
   then `grp.py` (FreeCAD GUI pass) sorts its faces by colour into `../w4/grp/*.brep`.
   `kparse.py electronics/kicad/GB16_Controller_P1.kicad_pcb kboard.json` reads the footprints and pads.
2. `mod_pcb.py`: board, mask, copper, pads, silkscreen and the KiCad part models by colour; the socketed modules (Teensy 4.1
   outline for MOD1, ESP32-DevKitC-32UE, four SilentStepStick TMC5160 with heat sinks) on their socket strips; terminal plugs on
   the Phoenix headers. Removes `Ctl_Components`, `Ctl_Modules`, `Ctl_Connectors`. Writes `pcb_exits.json` for the next step.
3. `mod_wire.py`: harness from the cable port along the board, a lead from every plug, the leads to the power switch, Program
   button, accessory socket and weather gland, and the antenna coax.
4. `mod_probe.py`: louvred radiation shield (76 mm, four plates and a cap) under the cross-beam with the probe inside, new lead.

Board to box frame (AZ_Axis, mm), from KiCad coordinates kx, ky and height above the bottom face sz: X = kx + 152.75, Y = ky - 100.25, Z = 42.9 - sz (the board hangs component side down).
Checks: `clash4.py` (`GB_SHARD=k/4`, export `ext5`), `diag2.py` (solid parts against the KiCad models), `pself.py` (probe),
`cmp_fc5.py` + `cmp_bl.py`. Materials added to `fc_mat.py` and `bl_materials2.py`.

