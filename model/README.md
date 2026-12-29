# Current model

| File | Open with |
|---|---|
| `GB16_Binocular_Telescope.blend` | Blender 5.3 or newer: night field, materials, cameras |
| `GB16_Binocular_Telescope.FCStd` | FreeCAD 26.3 |
| `GB16_Binocular_Telescope_STEP.zip` | any CAD program: one STEP file with part names and colours, 53 MB zipped, 290 MB unpacked |

All three hold the same 2,266 parts. The cart and the lifting frame of the mirror housing, and the truck, the lifting bar and the hub block of the pier unit, are hidden groups in the Blender and FreeCAD files and are not counted. In the STEP file some swept and cut parts are split along planes, because Onshape distorted them. They are newer than the revision M documents; see
[Current_Model_Changes.md](../docs/Current_Model_Changes.md). The files are stored with Git LFS.

**In Blender** the file opens on the telescope at night on sloping grass, already in colour. The field exists only in Blender. In FreeCAD the
levelling feet are set for a flat floor.

- Rotate `GB16_OTA` about X to change altitude (90° minus altitude), and `AZ_Axis` to turn in azimuth.
- The cameras, the daytime studio and the cutaway controls are hidden. Show them in the Outliner (collections `Cameras`,
  `Studio (daytime lights and floor)` and `Controls`). Frames 1 to 18 switch between the prepared cameras.
- To section the model, select `CUTAWAY_CONTROL` and set its custom property `cutaway` to 1. Set `light_path` to 1 to show the light path.
