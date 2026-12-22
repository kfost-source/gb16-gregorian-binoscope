# GB-16: a 16-inch twin-Gregorian binoscope

![The GB-16](renders/hero.jpg)

The GB-16 is a design for a large binocular telescope: two complete 406 mm (16-inch) Gregorian telescopes in one body, one for each
eye, on a motorised alt-azimuth fork and a lifting pier. The view is upright and correct-reading, through a pair of 1.25-inch
eyepieces set at 45°.

> **Status: a design, not a product. No GB-16 has been built.** Every figure here comes from CAD, ray tracing or simulation. The
> firmware additions have never been compiled for the target boards, and the drawings are not a complete manufacturing set.
> See [docs/STATUS.md](docs/STATUS.md) before relying on anything.

## At a glance

| | |
|---|---|
| Aperture | 2 × 406.4 mm |
| Optics, each side | f/2 paraboloid primary, concave ellipsoid secondary (Gregorian), four flats |
| Focal length | 5283 mm, f/13 |
| Magnification | 132× to 528× with 40 mm to 10 mm eyepieces |
| Largest true field | 17.6 arcmin (the Moon does not fit in one view) |
| Central obstruction | 34 % of the diameter |
| Eye spacing | 54 to 76 mm, one knob moves both eyepieces |
| Mount | alt-azimuth fork, worm drives with slipping clutches, absolute encoder on each axis |
| Controller | own board (KiCad), OnStepX and Smart Web Server with an added encoder driver |
| Mass | 249.8 kg at revision M; parts added since are not in this figure |

## How it works

![Section through both telescopes, with the light path](renders/section_light_path.jpg)

Light meets the primary mirror (M1), comes to a focus, and is relayed by the concave secondary (M2). The real focus in front of the
secondary is what makes a Gregorian give an upright image. Two parallel flats (M3, M4) bring the beam in from the tube axis, 470 mm
from its twin, to the spacing of your eyes. A pair of flats (M5, M6) then turns it up to the 45° eyepiece. Two flats are used there
because one would mirror the image.

The full prescription is in [design/optical_design_report.txt](design/optical_design_report.txt), and an independent ray-trace check is
in [verification/GB16_Optical_Verification.pdf](verification/GB16_Optical_Verification.pdf).

## Pictures

| | |
|---|---|
| ![Rear](renders/rear.jpg) | ![Front](renders/front.jpg) |
| ![Eyepieces](renders/eyepieces.jpg) | ![Cutaway](renders/cutaway.jpg) |
| ![Drives](renders/drives.jpg) | ![Pier and base](renders/pier_base.jpg) |
| ![Eyepiece tray under its dew hood](renders/tray.jpg) | ![Levelling feet on sloping ground, with the battery](renders/feet.jpg) |

These are computer renders, taken at night on sloping grass. They are newer than the files in `model/`: they add the field, the dew hood
over the eyepiece tray and the dust caps, and leave out the binocular finder, which is being removed from the design. The matching
models will follow.

## What is in this repository

| Folder | Contents |
|---|---|
| [`model/`](model/) | the current Blender and FreeCAD models |
| [`docs/`](docs/) | engineering documents; start with [Engineering_Summary.md](docs/Engineering_Summary.md) |
| [`cad/`](cad/) | the FreeCAD scripts that generate the revision M instrument; its model, STEP file, parts list and fastener schedule are in `cad/out/` |
| [`drawings/`](drawings/) | ten interface drawings (PDF), revision M |
| [`finder/`](finder/) | the 6×30 binocular finder: FreeCAD, STEP, renders, scripts |
| [`electronics/`](electronics/) | the controller board: circuit and router scripts, KiCad project, manufacturing files |
| [`firmware/`](firmware/) | encoder driver and settings for OnStepX and the Smart Web Server |
| [`controls/`](controls/) | pointing kernel, its tests, and the go-to and tracking simulation |
| [`design/`](design/) | generated data: prescription, mass properties, check results |
| [`verification/`](verification/) | ray-trace verification report, figures and results |
| [`scripts/`](scripts/) | optical design, ray tracer, Blender build |
| [`renders/`](renders/) | pictures of the current model |

## Which version is which

Two states of the design are here, and they differ:

- **Revision M** (17 December 2026) is the last fully checked design. `cad/`, `drawings/`, `docs/`, `design/`, and the parts list describe it.
- **The current model** in `model/` is newer, and the pictures above are newer still. [docs/CHANGES_SINCE_REV_M.md](docs/CHANGES_SINCE_REV_M.md) lists
  the differences. The parts list, drawings and mass figures have not caught up yet.

## Try it

The light checks need only Python 3 with numpy (matplotlib for the simulation):

```sh
python controls/test_pointing.py
python controls/test_revj.py
python firmware/test/biss_model.py
python firmware/test/test_apply.py
```

[docs/REBUILD.md](docs/REBUILD.md) covers rebuilding the CAD model, the board and the optical report.

**Getting the big files:** the Blender and FreeCAD files in `model/` are stored with Git LFS. Install [Git LFS](https://git-lfs.com)
before cloning, or open the file on GitHub and press the download button.

## Safety

Never point a telescope of this size at or near the Sun: eye injury is instant and permanent, and the concentrated beam can start a
fire. This is a heavy, motorised machine with pinch points. The analyses here are not a safety certification.

## Feedback

Questions, corrections and reviews are welcome in the Issues tab, above all from people who make optics or build large telescopes.

## Licence

Open source, for any use including commercial: [CERN-OHL-P-2.0](LICENSE) for the design, MIT for the software, CC BY 4.0 for documents
and pictures, and GPL-3.0-or-later for `firmware/`, which builds on OnStepX. [LICENSING.md](LICENSING.md) says which applies where.
