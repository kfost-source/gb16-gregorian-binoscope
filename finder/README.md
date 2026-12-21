# GB-16 binocular finder (replaces the rev M red-dot finder)

A 6 x 30 binocular finder with 45° erecting prisms, on a tip-tilt alignment mount, standing where the rev M red-dot finder stood:
on the flat top of the housing shell, centred between the tubes (x = 0) and on the altitude trunnion plane (z = 240.7 mm).

**It is in the main model** (`model/`, both files) since 2026-12-20, with the altitude trunnions moved up 4.3 mm to rebalance the tube.
The files here are the finder on its own.

| File | What it is |
|---|---|
| `GB16_Binocular_Finder.FCStd` | FreeCAD model, 95 parts, coloured by material. App::Part `Binocular_Finder` holding `Finder_Mount` (fixed), `Slide_Left`, `Slide_Right` and `IPD_Drive`; every part has `material`, `mass_g`, `description`. `REF_Housing_Shell_Top` is only a reference slab for the shell under it. |
| `GB16_Binocular_Finder.step` | the same solids as STEP |
| `renders/finder_*.jpg` | studio renders of the finder; `renders/context_*.jpg` the finder on the telescope (rendered from the main model) |
| `out/parts.csv`, `out/parts.json` | parts list with materials, masses, centres of gravity and the checks below |
| `scripts/` | `build_finder_fc.py` (FreeCAD geometry, checks, mass, STEP, meshes), `color_fc.py` (colours, FreeCAD GUI offscreen), `build_finder_bl.py` (Blender file and renders), `render_in_context.py` (preview on the telescope) |

All coordinates are the telescope frame of the main model (the `OTA_Origin` part / object): x across the tubes (+x is the observer's
left), y up (shell top y = 240 mm), z along the tubes towards the sky.

## The binocular

- 6 x 30, true field 7.5°, exit pupil 5 mm, eye relief 15 mm; cemented achromat objectives f = 120 mm, multi-coated.
- 45° erecting prisms (BaK4), so the image is upright and right way round, and the eyepieces point up and back towards the observer.
- Individual diopter focusing (-5 to +3 dpt) with engraved scales; fold-down rubber eyecups.
- Eye spacing (IPD) 54 to 76 mm, see the next section.
- Illuminated cross-hair reticle in the right eyepiece (red LED, at least 620 nm, rheostat with 10 steps, CR2032).
- Sliding dew shields with flocking; ribbed rubber armour; black satin body.
- Labels on the prism housings: L18 "NEVER point at the Sun, caps ON in daylight" (hazard H03, carried over from the red-dot finder), and the specification.

## Eye spacing (IPD)

The range matches the main binoscope: **54 to 76 mm, nominal 65 mm, stops at 54.0 and 76.5 mm** (`cad/gb16_fold.py`).
Both tubes stand on carriages that slide on two 6 mm cross rods. One pinion between two racks moves them equally and in opposite
directions, so the finder stays centred on x = 0 and is designed to keep its two axes parallel. The knob faces the observer, between
the tubes: the full range is 0.44 turn. The bright knurled nut in front of it locks the setting. The scale is read from above, in the
gap between the tubes.

To set it in the models:

- FreeCAD: select `Finder_Settings` and change `IPD_mm` (54 to 76).
- Blender: select the empty `Binocular_Finder` and change the custom property `ipd_mm` (54 to 76). If Blender asks, allow the file's drivers to run.

This slide replaces the central hinge of the first version. That hinge could not open beyond 64 mm; the 56 to 74 mm once stated for it was wrong.

## The alignment mount

The eye-spacing slide, with the binocular on it, is screwed to a tilting cradle. The cradle pivots on a 12 mm steel ball at its rear end, in cone seats:

- **Elevation:** the knurled knob at the front (M6 x 0.75 fine thread, ball tip on a hardened pad) tilts the cradle up and down.
  One turn is about 23 arcmin on the sky; range about ±1.5°. A knurled natural-aluminium lock ring holds the setting.
- **Azimuth:** two opposed knurled M5 x 0.5 push screws in the yoke at the front steer the cradle tongue left and right.
  One turn is about 13 arcmin; range about ±0.85°, set by the clearance of the hold-down studs. Jam nuts lock them.
- **Hold-down:** two springs on studs pull the cradle onto the ball and the elevation screw; the knurled thumb nuts set the preload
  and clamp the cradle once aligned.

To align: centre a distant target or a bright star in the main telescope at low power, loosen the two thumb nuts a quarter turn,
bring the cross-hair onto it with the elevation knob and the azimuth pair, tighten the jam nuts, the lock ring and the thumb nuts.

The base plate takes the two existing M4 rivet nuts of the red-dot finder and four new M5 rivet nuts (four 7 mm holes in the shell).

## Checks (from `scripts/build_finder_fc.py`)

- No interference between the 95 parts (above 0.5 mm³; 0.05 mm³ at the pinion) at eye spacings of 54, 60, 65, 70, 76 and 76.5 mm.
  Closest approach of the two sides at 54 mm: dew shields 9.6 mm, eyecups 22.8 mm.
- No interference with any part of the telescope at 54, 65 and 76.5 mm, except the four new M5 screws in the shell, which need the four new holes.
- Clear view: the lowest ray of the 7.5° field passes the front rings of the tubes about 80 mm above them, at any eye spacing.
- The 18 rev M finder parts it replaces: `Finder_Shoe`, `Finder_Sight`, `Finder_Cap`, `Finder_ClampJaw`, `Finder_ClampScrew`, `Finder_Dial`,
  `Finder_BatteryCap`, `Finder_Adjuster_Elevation`, `Finder_Adjuster_Windage`, `Finder_Lens_Front`, `Finder_Window_Rear`, `Finder_Emitter`,
  `Finder_LED`, `Finder_RivetNut_1/2` (kept, reused), `Scr_Finder_1/2`, `Lbl_L18` (moved onto the binocular); in the merged model also its text `Lbl_L18_Text`.

## Mass and balance

- Finder 1.63 kg (binocular with carriages 0.98 kg, mount and slide base 0.66 kg), against 0.18 kg for the red-dot finder: **+1.45 kg**. CG at y = 287, z = 226 mm.
- Left alone, that would put the tube up to 4.0 N·m out of balance. The trunnions were therefore moved up 4.3 mm (2026-12-20): the axis is now at
  **y = 15.4, z = 240.7 mm** (was 11.1, 240.7).
- Out of balance now: **0.56 N·m** (0.21 N·m before the finder), from the masses in the FreeCAD model. It is not smaller because the trunnions
  themselves went up with the axis, which lifts the centre of gravity another 0.35 mm, and because the finder sits slightly behind the axis.
  The wet clutch hold margin is about 1.48 (interpolated between 1.51 before the finder and 1.23 without the move).

## What was changed in the main model

- The axis stays at the same height above the floor and the fork is untouched; the tube sits 4.3 mm lower on it (`OTA_Origin` y = -15.4 mm).
- 98 parts moved up 4.3 mm on the tube: trunnions, altitude wheel, clutch, encoder rotor and their fasteners.
- 8 parts rebuilt with the rev M generator at the new height: both flanges and saddles (milled to the shell radius), `Housing_Shell`
  (trunnion, dowel and cable holes, plus the four 7 mm holes at x = ±24, z = 175 and 297), `Housing_Bulkhead` (cable hole), cable duct and `Cbl_Tube_Trunk`
  (also laid beside the heater lead, which it overlapped slightly before).
- 17 red-dot parts removed (all in the list above except the two rivet nuts, which are reused); the 95 finder parts, and in Blender its label text, added.
- Checks: no new overlaps in the tube; nothing on the tube touches the mount from -5° to +95° (5° steps); the light path is clear; the 47 mechanical
  checks of `scripts/check_mechanics.py` pass. Lifting handles to fork 21.3 mm (was 25.5), handles to trunnion flange 39.4 mm (was 43.1).
- **Not updated:** the rev M generator and outputs (`cad/`, drawings, BOM, `design/mass_properties.json`) and `docs/` still have the
  red-dot finder and the axis at y = 11.1 mm, so `check_cad_match.py` will report differences. The finder covers part of the "GB-16" logo on top of the housing.

## Rebuild

```powershell
cd finder\scripts
& "$env:LOCALAPPDATA\Programs\FreeCAD 26.3\bin\freecadcmd.exe" build_finder_fc.py
$env:QT_QPA_PLATFORM="offscreen"; & "$env:LOCALAPPDATA\Programs\FreeCAD 26.3\bin\freecad.exe" color_fc.py
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python build_finder_bl.py -- --render --spp 160 --res 1600
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b "..\..\model\GB16_Binocular_Telescope.blend" --python render_in_context.py -- --spp 128 --res 1600
```

`scripts/assembly/` holds the steps that changed the main model, numbered in order. They start from the earlier model pair, which is not in this repository, and use a work folder
(`GBW`); step 1 runs inside a copy of `cad/` and `design/`. `build_finder_fc.py` checks clashes against the backup model, which has no binocular finder in it.
