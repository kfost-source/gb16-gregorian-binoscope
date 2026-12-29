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


## round5/

`mod_dewcover.py` (gbx module, `GB_EXT=ext4`): rubber dust caps on the 10 tray eyepieces and the two-piece dew hood
(`Pier_DewHood_A/B` with trim and handle). Applied with `run_fc.sh` and `apply_bl.py` like the other modules.
`clash_dc.py` checks the new parts at the drawn height; `sweep.py` lowers the parts that ride on the lift column in 3 mm
steps over the full 116 mm and checks them against the caps and hood (closest 1.55 mm); `pdown.py` lists the lowest
moving parts by radius over the tray.
`night.py` (Blender, `-- --save out.blend [--exposure 2.1]`) turns the Blender file into the night field: terrain
(3.2 deg slope, undulation, tussocks, flat contact patches), levelling feet extended to the ground with the pads swivelled,
chair and power station settled, mains cable draped, grass (geometry nodes), stones, trees, cabin, night-sky world, moonlight,
Material Preview with scene world and lights, overlays off, cameras/studio/finder/cutaway controls hidden.
`pics.py` renders the check pictures with EEVEE; `shot.py` opens the file in the Blender window and saves a screenshot.

## round6_finder_removal/

Takes the binocular finder out of the design and moves the altitude axis back to y = 11.1 mm in the tube frame (22 Dec 2026).
`com.py` (freecadcmd) dumps each part's centre of mass in the tube frame; `an.py` finds the 97 parts that moved +4.3 mm with
the trunnions in the finder step (plus `Alt_ClutchKnob` and `Cbl_Tube_Twist`), `bal.py` the balance with and without the finder.
`diffs.py` and `shell.py` rebuild the housing shell: the pre-finder side walls round the trunnions, the top filled where the
finder screws were. `trunk.py` lays the tube lead back down (keeping its path beside the heater lead) and restores the bulkhead
cable hole. `rmfinder_fc.py` (freecad.exe, offscreen) and `rmfinder_bl.py` (Blender) apply it all; flanges, saddles and the cable
duct come from `Backup Files/Superseded models/Before binocular finder/`. `txt_bl.py` writes `README_GB16_new.txt` into the
.blend. Checks: `sweep.py` (Blender, tube against the mount from -5 to 95 deg) and `check_fc.py` (overlaps and balance).
`dump.py` + `bom.py` build `cad/out/BOM_revN.csv`, the accessories list, fastener totals and mass budget from the FreeCAD model.

`cutfix.py` (Blender, `-- --save out.blend`) merges vertices closer than 0.1 mm in the re-made `Housing_Shell` and `Housing_Bulkhead` meshes; the shell still has 235 open edges, so its `Cutaway` boolean is set to Hole Tolerant (without it the cutaway left the housing closed). `cuttest.py` counts faces with `cutaway` off and on.

## round7_plate_solver/

The plate-solving camera on the left front ring (all `PSC_*` parts, assembly `Plate_Solver`): Raspberry Pi Global Shutter
Camera, Computar M2514-MP2 25 mm lens with a rubber hood, Raspberry Pi 5 in its case, Pololu 24 V to 5 V converter in a
Hammond box, one machined bracket, leads, clips and a cable gland in the housing front plate.

- `mod_psc.py`: builds the parts as a gbx module (run with `GB_EXT=ext5 GB_MODEL=<model .FCStd> freecadcmd mod_psc.py` in
  the gbx working folder), then rebalances the tube: removes the bottom balance bar and its two screws and thins the top
  bar from the front (its counterbores kept), so the tube's moment about the altitude axis is zero along the tube.
- `balance_check.py`: tube mass, centre of gravity against the altitude axis and the out-of-balance torque, from the FCStd.
- `overlap_check.py`: exact overlap volumes for the pairs that the Blender sweep (`round6_finder_removal/sweep.py`) flags.
- `txt_bl.py`, `README_GB16_new.txt`: the read-me text inside the .blend.
- The parts list comes from `round6_finder_removal/bom.py`, which now lists the camera products as bought units and writes
  the quoted weight (no base, chair, power station or eyepieces) at the end of `Mass_Budget_revN.csv`.

## round8_camera_mount/

26 December 2026: the camera package moved in 19 mm so that its bracket sits on the left front ring; its power lead runs through a gland in the side of
the housing to the junction box; plugs seated; screws of the Raspberry Pi and converter box drawn. Set `GBW` to the gbx working folder.
`mod_psc2.py` builds the parts, `apply_fc_gui.py` puts them into the FreeCAD model, `txt.py` updates the read-me text in the .blend, `chk.py` checks
masses, balance and lost parts, `sweep.py` checks the tube against the mount over the tilt range, `shots2.json` lists the check pictures.

## round10_handset_lead/

26 December 2026: the hand controller's coiled lead connected at both ends (new socket and plug, beam hole moved, lead inside the beam re-ended). Set `GBW` to
the gbx working folder. `mod_handset.py` builds the parts and checks their fit, `apply_fc_gui.py` and round 4's `apply_bl.py` put them into the models, `txt.py` updates
the read-me text in the .blend, `chk.py` checks masses and lost parts, `five.py` and `rot.py` compare the two models and check the clearance in azimuth.

## round11_cage_quick_release/

26 December 2026: the carbon cage on six cam levers and two locating pins, self-connecting heater and camera leads, camera on a three-ball shoe with one hand
knob, altitude service lock, rear balance bar. The scripts run in the gbx working folder (its path is written at the top of `chk.py`). `mod_cage.py` builds the parts in two halves
(`GB_HALF=cage` and `GB_HALF=cam`), `run2.sh` puts them into both models (round 10's `apply_fc_gui.py`, the `apply_bl.py` here) and runs the checks: `chk.py` masses, balance and lost
parts, `sweep.py` tilt range, `path.py` pulling the cage off, `ovl.py` overlaps, `cmp3.py` FreeCAD against Blender. `rt_cage.py` (ray trace) and `fe.py` (sag) are the
alignment checks, `txt.py` updates the read-me text in the .blend, `pics.py` with `shots.json` renders the pictures in `renders/cage_quick_release_2026-12-26/`.

## round9_joints/

`joints.py` writes `cad/out/Joints_revN.csv` from `Joints_revM.csv` and the parts dump of `round6_finder_removal/dump.py`, and reports parts that are
not tied in. `measure.py` (freecadcmd, on a copy of the model) measures the gap of every joint; results in `cad/out/Joints_gaps_revN.csv`.

## round16_cap_screws/, round17_quick_release/

Bearing cap screws, and the quick release of the whole telescope (28 December 2026): see the `README.md` in each folder.

## round18_tray_and_mains/

Eyepiece tray further out, mains inlet in its own box (28 December 2026, evening): see its own `README.md`.

## round19_connectors_cart_clutch/

Glenair connectors, lifting lugs, housing cart and lifting frame, altitude worm wheel and clutch (28 December 2026, night): see its own `README.md`.

## round20_one_piece_rear_cover/

Rear cover in one piece again, with a higher eyepiece window (28 December 2026, night): see its own `README.md`.

## round21_frame_welds_and_lead_clip/

Lifting frame with weld sizes, second clip on the tube lead (29 December 2026): see its own `README.md`.

## round22_pier_truck_and_bar/

Truck and lifting bar for the pier unit (29 December 2026): see its own `README.md`.

## round23_arm_guides_and_block/

Guide dowels and floating plates for the arm connectors, the block under the pier hub, eleven leads laid clear, corrected notes. See its README. Last round.
