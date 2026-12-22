# Rebuilding

Windows paths are shown; adjust them to your install. Used here: FreeCAD 26.3, Blender 5.3, KiCad 10, Python 3 with numpy, scipy and
matplotlib. Run everything from the top folder of the repository.

| Task | Command |
|---|---|
| Optical design | `python scripts/optics_design.py design` |
| Revision M CAD model and checks (about 15 minutes) | set `GB16_STEPS=check,export`, then `freecadcmd cad/gb16_run.py` |
| Drive sizing | `python cad/gb16_drive_sizing.py M` |
| Controller board (needs KiCad) | `powershell -File electronics/make_board.ps1` |
| Go-to and tracking simulation | `python controls/gb16_sim.py` |
| Ray-trace verification, stages 1 to 3 | `python scripts/rt_stage1.py verification`, then `rt_stage2.py`, then `rt_stage3.py verification 1500` |
| Ray-trace report | `python scripts/rt_report.py verification` |

`scripts/run.ps1 -Build` writes the plain revision M model over `model/GB16_Binocular_Telescope.blend`. Copy the current model somewhere
else first.

The scripts in `scripts/realism_upgrade/` turned the revision M model into the current one, step by step.
They start from intermediate models that are not in this repository, so they are here as a record and will not run as they are. One step, adding a binocular
finder that was later removed, is only in the Git history.
