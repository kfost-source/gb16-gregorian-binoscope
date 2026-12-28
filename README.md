# GB-16: a 16-inch twin-Gregorian binoscope

![The GB-16 turning, tilting, raising its pier and finding a target, then being taken apart in nine steps and put together again](renders/hero.gif)

*The GB-16 at work, then taken apart and put together: 9 steps, 11 hand levers, no tools. This is an animation of the 3D model. In the go-to, the pier
moves to keep the eyepieces at one height; the present controller still locks the pier during a slew. The quick release is calculated
only; nothing has been built or tested. The mirror housing (71 kg) goes straight onto its cart, and the pier (87 kg) needs a lift.*

The GB-16 is a design for a large binocular telescope: two complete 406 mm (16-inch) Gregorian telescopes in one body, one for each
eye, on a motorised alt-azimuth fork and a lifting pier. The view is upright and correct-reading, through a pair of 1.25-inch
eyepieces set at 45°.

> **Status: a design, not a product. No GB-16 has been built.** Every figure here comes from CAD, ray tracing or simulation. The
> firmware has never run on a real board, and the drawings are not a complete manufacturing set.
> See [docs/STATUS.md](docs/STATUS.md) before relying on anything.

> **Safety: read this before using the design.**
>
> - **The motor safety shutoff is untested on real hardware.** It is meant to switch both motors off when a clamp of the carbon cage or a latch of the
>   tube is open, or the red altitude lock is in. The firmware that switches the motors is written, but it has only been tested on a PC.
> - **The red altitude lock is untested too.** It is all that holds the tube when the carbon cage is off. In calculation its stop carries 400 N·m, against
>   153 N·m from the bare tube resting on it. A tube that drops onto it could reach roughly 480 N·m, so the tube must rest on the pin before any cage
>   lever is opened.
> - **The quick release is calculated only.** No latch, lug or cradle has been built or load-tested.
> - **The lifting points fall just short of the design's own rule** for the tube with its cage: 3.97 times the load, where the rule is 4. The mirror housing
>   alone meets it (5.19), but **it does not hang level on its handles and tips back**: its back must be held up as well. No fitting for that is designed yet.
> - **The altitude clutch falls short in wet, gusty wind:** with the rear cover off, 1.44 times the load, where the rule is 1.5.
>
> The two margins are calculated, not measured. [More in docs/STATUS.md](docs/STATUS.md#safety-read-this-before-using-the-design).

## Download everything

Paste this one line into Command Prompt, PowerShell or a Mac or Linux terminal, and press Enter:

```
git clone https://github.com/kfost-source/gb16-gregorian-binoscope.git
```

It makes a folder called `gb16-gregorian-binoscope`, inside the folder you are in, with every file of the project. The download is
about 320 MB and takes about 680 MB on disk.

You need [Git](https://git-scm.com/downloads) and [Git LFS](https://git-lfs.com), which fetches the two large 3D models. Git for
Windows normally includes Git LFS. On a Mac or Linux, install both, then run `git lfs install` once before you clone.

If the files in `model/` are only about 1 KB each, Git LFS was missing. Install it, open the project folder in the terminal, and run
`git lfs install`, then `git lfs pull`.

## At a glance

| | |
|---|---|
| Aperture | 2 × 406.4 mm |
| Optics, each side | f/2 paraboloid primary, concave ellipsoid secondary (Gregorian), four flats |
| Focal length | 5283 mm, f/13 |
| Magnification | 132× to 528× with five pairs of eyepieces: 40, 32, 24, 15 and 10 mm (chosen, not yet tried) |
| Largest true field | 17.6 arcmin (the Moon does not fit in one view) |
| Central obstruction | 34 % of the diameter |
| Eye spacing | 54 to 76 mm, one knob moves both eyepieces |
| Mount | alt-azimuth fork, worm drives with slipping clutches, absolute encoder on each axis |
| Controller | own board (KiCad), OnStepX and Smart Web Server with an added encoder driver |
| Weight | 161.66 kg for the telescope and fork mount, calculated. This leaves out the base assembly (100.1 kg), eyepieces, observing chair and battery. With the base it is 262.2 kg, over the 250 kg design limit |
| Taking apart | 9 steps, 11 hand levers, no tools; heaviest piece 87 kg (designed and calculated only: [section 1.8](docs/Current_Model_Changes.md#18-quick-release-of-the-whole-telescope-28-december-2026-round-17)) |
| Finding objects | no finder. A small camera on the tube is meant to work out the pointing from the stars (hardware designed, software tested in simulation only, never with a real camera: [Sky_Camera.md](docs/Sky_Camera.md)). The backup asks the observer which star group is in view (tested in simulation only: [Star_Alignment.md](docs/Star_Alignment.md)) |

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
| ![Pier and base](renders/pier_base.jpg) | ![Controller box and weather sensor](renders/controller.jpg) |
| ![Plate-solving camera beside the left aperture](renders/camera.jpg) | ![Drives](renders/drives.jpg) |
| ![Eyepiece tray under its dew hood](renders/tray.jpg) | ![Levelling feet on sloping ground, with the battery](renders/feet.jpg) |

**Close-ups of the earlier design (26 December 2026).** These show the carbon cage with six levers and the old tube connector. The current design has four cage
levers and new latches at the tube, arms and legs; the animation at the top and the pictures above show it.

The carbon tubes, secondary mirrors and camera come off the white housing in one piece, without tools, two people. The red lock goes in first, because without the cage the tube is heavy at the back and would swing: push it in with the
tube level, turn it a quarter until it clicks, then turn the tube nose-up by hand until it rests on the pin. Only then open the levers.
The motors cannot hold it; only the cage or the lock can.

| | |
|---|---|
| ![The carbon cage fitted, earlier design with six levers](renders/cage_fitted.jpg) | ![The cage coming off the white housing, earlier design with six levers](renders/cage_coming_off.jpg) |
| ![Camera power connector, apart: one half on the cage, one on the housing](renders/cage_connector_apart.jpg) | ![The red altitude lock, open and locked, with its quarter-turn catch and switch](renders/red_lock.jpg) |
| ![One clamp with part of its lug hidden, showing the switch](renders/clamp_switch.jpg) | ![Bend relief and clamp on the camera's cable](renders/camera_cable_relief.jpg) |
| ![The hand controller plugged into its socket](renders/hand_controller.jpg) | |

These are computer renders of the model in `model/`, set up at night on sloping grass. Soft lamps were added for the
animation, close-ups and sections. The animation is sped up: the design turns at no more than 2° a second.

## What is in this repository

| Folder | Contents |
|---|---|
| [`model/`](model/) | the current Blender and FreeCAD models, and the same model as a STEP file for other CAD programs |
| [`docs/`](docs/) | engineering documents; start with [Engineering_Summary.md](docs/Engineering_Summary.md) |
| [`cad/`](cad/) | the FreeCAD scripts that generate the revision M instrument; its model, STEP file, parts list and fastener schedule are in `cad/out/`, with the current parts, screw and joints lists and mass budget (`*_revN.csv`) and the transfer cart that can also hold a tube without its cage (`GB16_Cart_revN.*`) |
| [`drawings/`](drawings/) | ten interface drawings (PDF), revision M; [`revN/`](drawings/revN/) has the 31 sheets that are new or changed for the current model |
| [`electronics/`](electronics/) | the controller board: circuit and router scripts, KiCad project, manufacturing files |
| [`firmware/`](firmware/) | encoder driver, motor protection, star alignment and settings for OnStepX and the Smart Web Server |
| [`controls/`](controls/) | pointing kernel, its tests, and the go-to and tracking simulation |
| [`design/`](design/) | generated data: prescription, mass properties, check results |
| [`verification/`](verification/) | ray-trace verification report, figures and results |
| [`scripts/`](scripts/) | optical design, ray tracer, Blender build |
| [`renders/`](renders/) | pictures of the current model |

## Which version is which

Two states of the design are here, and they differ:

- **Revision M** (17 December 2026) is the last fully checked design. The CAD scripts, STEP file, drawings, check results and most of
  the text in `docs/` describe it.
- **The current model** (28 December 2026) is in `model/` and in the pictures above, apart from the close-ups marked as earlier. [docs/Current_Model_Changes.md](docs/Current_Model_Changes.md)
  lists what changed and what has not caught up. Its [parts list](cad/out/BOM_revN.csv) and [mass budget](cad/out/Mass_Budget_revN.csv) are
  called rev N.

## Try it

The light checks need only Python 3 with numpy (matplotlib for the simulation):

```sh
python controls/test_pointing.py
python controls/test_revj.py
python firmware/test/biss_model.py
python firmware/test/test_apply.py
```

[docs/REBUILD.md](docs/REBUILD.md) covers rebuilding the CAD model, the board and the optical report.

## Safety

Never point a telescope of this size at or near the Sun: eye injury is instant and permanent, and the concentrated beam can start a
fire. This is a heavy, motorised machine with pinch points. The analyses here are not a safety certification.

## Feedback

Questions, corrections and reviews are welcome in the Issues tab, above all from people who make optics or build large telescopes.

## Licence

Open source, for any use including commercial: [CERN-OHL-P-2.0](LICENSE) for the design, MIT for the software, CC BY 4.0 for documents
and pictures, and GPL-3.0-or-later for `firmware/`, which builds on OnStepX. [LICENSING.md](LICENSING.md) says which applies where.
