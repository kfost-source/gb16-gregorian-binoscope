# Current model

| File | Open with |
|---|---|
| `GB16_Binocular_Telescope.blend` | Blender 5.3 or newer: studio, cameras, materials |
| `GB16_Binocular_Telescope.FCStd` | FreeCAD 26.3 |

Both hold the same 2,182 parts. They are newer than the revision M documents; see
[CHANGES_SINCE_REV_M.md](../docs/CHANGES_SINCE_REV_M.md). The files are stored with Git LFS.

**In Blender:** Blender opens files in plain grey. Hover over the 3D view, press `Z`, choose Rendered, then press `0` on the number pad
for the camera view.

- Frames 1 to 18 switch between the prepared cameras.
- Rotate `GB16_OTA` about X to change altitude (90° minus altitude), and `AZ_Axis` to turn in azimuth.
- Select `CUTAWAY_CONTROL` and set its custom property `cutaway` to 1 to section the model, and `light_path` to 1 to show the light path.
