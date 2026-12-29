<div align="center">

<h1>GB-16 Gregorian Binoscope</h1>

<p>
  <b>An open-source 16-inch binocular telescope.</b>
  <br>
  Two complete Gregorian telescopes, one for each eye, on a go-to mount that comes apart without tools.
</p>

<h3>
  <a href="https://kfost.com/gb16-demo/">Live 3D demo</a>
  <span> · </span>
  <a href="#build-your-own">Build your own</a>
  <span> · </span>
  <a href="model/">3D models</a>
  <span> · </span>
  <a href="drawings/revN/">Drawings</a>
  <span> · </span>
  <a href="docs/">Docs</a>
</h3>

<p>
  <a href="LICENSE"><img alt="Hardware licence: CERN-OHL-P-2.0" src="https://img.shields.io/badge/hardware-CERN--OHL--P--2.0-blue"></a>
  <a href="LICENSES/MIT.txt"><img alt="Software licence: MIT" src="https://img.shields.io/badge/software-MIT-green"></a>
  <a href="firmware/LICENSE"><img alt="Firmware licence: GPL-3.0-or-later" src="https://img.shields.io/badge/firmware-GPL--3.0--or--later-orange"></a>
  <a href="LICENSES/CC-BY-4.0.txt"><img alt="Documents licence: CC BY 4.0" src="https://img.shields.io/badge/docs-CC_BY_4.0-lightgrey"></a>
  <a href="https://github.com/kfost-source/gb16-gregorian-binoscope/issues"><img alt="Contributions welcome" src="https://img.shields.io/badge/contributions-welcome-brightgreen"></a>
</p>

<img src="renders/hero.gif" width="100%" alt="Animation of the GB-16 turning, tilting, raising its pier and finding a target, then being taken apart in nine steps and put together again">

</div>

<br>

The GB-16 gives each eye its own 406 mm (16-inch) telescope. You sit at a pair of eyepieces set at a comfortable 45°, and the
image is upright and the right way round. Pick a target and the motorised mount turns to it. At the end of the night, the
telescope comes apart in nine steps.

Everything is here: the optical design, the full 3D model, drawings, parts lists, the controller board and the firmware.

```sh
git clone https://github.com/kfost-source/gb16-gregorian-binoscope.git
```

## Features

- 👀 **Two eyes, two telescopes**: 2 × 406 mm of aperture, with a full set of mirrors for each eye.
- 🔭 **Upright, correct-reading view**: the Gregorian design shows the sky the right way up and the right way round.
- 🎯 **Go-to and tracking**: worm drives and an absolute encoder on both axes, running [OnStepX](https://github.com/hjd1964/OnStepX) with a web interface.
- 🌌 **Aligns itself on the stars**: a small [sky camera](docs/Sky_Camera.md) reads the pointing from the star field. [Star alignment](docs/Star_Alignment.md) from your phone is the backup.
- 🔧 **Comes apart without tools**: 9 steps and 11 hand levers, and the electrical connectors join by themselves.
- 🪑 **Made for sitting down**: a lifting pier sets the eyepiece height, and one knob adjusts both eyepieces to your eyes.
- 🔓 **Open from end to end**: use it, change it, build it or sell it, under permissive hardware licences.

## Try the live demo

<a href="https://kfost.com/gb16-demo/"><img src="renders/hero.jpg" width="100%" alt="The GB-16 in a field at night. Select the picture to open the live 3D demo"></a>

**[Open the demo in your browser](https://kfost.com/gb16-demo/).** Send the telescope to objects in tonight's sky, look through the
eyepieces, and take it apart and put it back together.

## Gallery

<table>
  <tr>
    <td align="center" width="33%"><img src="renders/front.jpg" alt="Front view with both apertures"><br><b>Front</b></td>
    <td align="center" width="33%"><img src="renders/rear.jpg" alt="Rear view with the observing chair"><br><b>Rear</b></td>
    <td align="center" width="33%"><img src="renders/eyepieces.jpg" alt="The pair of eyepieces in the rear cover"><br><b>Eyepieces</b></td>
  </tr>
  <tr>
    <td align="center" width="33%"><img src="renders/cutaway.jpg" alt="Cutaway with the light path"><br><b>Cutaway</b></td>
    <td align="center" width="33%"><img src="renders/pier_base.jpg" alt="Lifting pier and base"><br><b>Pier and base</b></td>
    <td align="center" width="33%"><img src="renders/drives.jpg" alt="Fork and drives"><br><b>Drives</b></td>
  </tr>
  <tr>
    <td align="center" width="33%"><img src="renders/camera.jpg" alt="Sky camera beside the left aperture"><br><b>Sky camera</b></td>
    <td align="center" width="33%"><img src="renders/tray.jpg" alt="Eyepiece tray under its dew hood"><br><b>Eyepiece tray</b></td>
    <td align="center" width="33%"><img src="renders/feet.jpg" alt="Levelling feet on sloping ground, with the battery"><br><b>Levelling feet</b></td>
  </tr>
</table>

<details>
<summary><b>More close-ups</b></summary>
<br>

<table>
  <tr>
    <td align="center" width="50%"><img src="renders/cage_fitted.jpg" alt="The carbon cage fitted, held by four levers"><br><b>Carbon cage, fitted</b></td>
    <td align="center" width="50%"><img src="renders/cage_coming_off.jpg" alt="The cage coming off the white housing"><br><b>Carbon cage, coming off</b></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="renders/red_lock.jpg" alt="The red altitude lock, open and locked, with its quarter-turn catch and switch"><br><b>Red altitude lock</b></td>
    <td align="center" width="50%"><img src="renders/clamp_switch.jpg" alt="One clamp with part of its lug hidden, showing the switch"><br><b>Clamp and its safety switch</b></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="renders/cage_connector_apart.jpg" alt="Camera power connector, apart: one half on the cage, one on the housing"><br><b>Self-joining camera connector</b></td>
    <td align="center" width="50%"><img src="renders/camera_cable_relief.jpg" alt="Bend relief and clamp on the camera's cable"><br><b>Camera cable</b></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="renders/hand_controller.jpg" alt="The hand controller plugged into its socket"><br><b>Hand controller</b></td>
    <td align="center" width="50%"><img src="renders/controller.jpg" alt="Controller box and weather sensor under the fork"><br><b>Controller box and weather sensor</b></td>
  </tr>
</table>

</details>

<sub>Pictures and animation are renders of the 3D model. The animation is sped up, and it moves the pier during a go-to; the controller
keeps the pier still while the telescope slews.</sub>

## Specifications

| | GB-16 |
|---|---|
| **Aperture** | 2 × 406.4 mm (16 inches) |
| **Focal length** | 5283 mm, f/13 |
| **Optics, each side** | f/2 paraboloid primary, concave ellipsoid secondary, four flats |
| **Magnification** | 132× to 528×, with 40, 32, 24, 15 and 10 mm eyepiece pairs (1.25-inch) |
| **Largest true field** | 17.6 arcmin, a little over half the width of the Moon |
| **Central obstruction** | 34 % of the diameter |
| **Eye spacing** | 54 to 76 mm |
| **Mount** | alt-azimuth fork, worm drives with slipping clutches, absolute encoders |
| **Go-to speed** | 2° per second |
| **Controller** | custom KiCad board with a Teensy 4.1 and an ESP32 |
| **Weight** | 162 kg for the telescope and fork mount, 263 kg with the base |
| **Taking apart** | 9 steps, 11 hand levers, no tools; heaviest piece 87 kg |

<sub>Design values from the CAD model and ray tracing. Weights leave out the eyepieces, observing chair and battery.</sub>

## How it works

<p align="center"><img src="renders/section_light_path.jpg" width="80%" alt="Section through both telescopes, with the light path"></p>

1. **Collect.** Light meets the concave primary mirror (M1) and comes to a focus.
2. **Relay.** The concave secondary (M2) sits beyond that focus and sends the light back. This is what makes a Gregorian image upright.
3. **Bring together.** Two parallel flats (M3, M4) move the beam in from the tube to the spacing of your eyes.
4. **Turn to the eye.** Two more flats (M5, M6) turn it up to the 45° eyepiece. A single flat would mirror the image.

Go deeper with the [engineering summary](docs/Engineering_Summary.md), the [optical prescription](design/optical_design_report.txt) and
the [ray-trace report](verification/GB16_Optical_Verification.pdf).

## Build your own

| Step | Start here |
|---|---|
| **1. Explore the model** | [`model/`](model/) has it for Blender, FreeCAD and, as a STEP file, any other CAD program |
| **2. Plan the build** | [Engineering status](docs/STATUS.md): what to check, measure and settle before you order parts |
| **3. Source the parts** | [Parts list](cad/out/BOM_revN.csv), [fasteners](cad/out/Fasteners_revN.csv) and [eyepiece guide](docs/Eyepiece_Purchase_Spec.md) |
| **4. Make the parts** | [Drawings](drawings/revN/) for the critical interfaces; take the other dimensions from the model |
| **5. Make the controller** | [KiCad project, Gerbers and drill files](electronics/) |
| **6. Load the firmware** | [Firmware guide](firmware/README.md), with the bench tests to run before you connect the motors |

Building one, or thinking about it? [Open an issue](https://github.com/kfost-source/gb16-gregorian-binoscope/issues) and say hello.

> [!WARNING]
> **Never point the telescope at or near the Sun.** Eye injury is instant and permanent, and the concentrated beam can start a fire.
>
> **This is a heavy, motorised machine.** Before you build or handle one, read the [safety notes](docs/STATUS.md#safety-read-this-before-using-the-design). Above all:
> - Prove the motor safety shutoff and the red altitude lock on the bench before you rely on them.
> - Lock the tube with the red altitude lock, and rest it on the pin, before you open any cage lever. The motors cannot hold it.
> - Never lift the tube by its handles with the carbon cage on. The bare mirror housing tips back on its handles.
> - Load-test the cart, latches and lifting gear before they carry the telescope. Move the pier unit (87 kg) with its truck or with a hoist and the lifting bar, never by hand.
> - Before anyone lifts with the lifting frame, pier truck or lifting bar (drawings 138 to 140, not released yet), have a qualified person check them and pass the 200 kg load tests.

## Getting the files

The clone is about 320 MB to download and 680 MB on disk. You need [Git](https://git-scm.com/downloads) and
[Git LFS](https://git-lfs.com), which fetches the large 3D models. Git for Windows normally includes Git LFS. On a Mac or Linux, install both and run
`git lfs install` once before you clone.

<details>
<summary><b>The files in <code>model/</code> are only about 1 KB each</b></summary>
<br>

Git LFS was missing when you cloned. Install it, then run this in the project folder:

```sh
git lfs install
git lfs pull
```

</details>

<details>
<summary><b>Run the pointing and firmware checks</b></summary>
<br>

They need Python 3 with numpy:

```sh
python controls/test_pointing.py
python controls/test_revj.py
python firmware/test/biss_model.py
python firmware/test/test_apply.py
```

[docs/REBUILD.md](docs/REBUILD.md) covers rebuilding the CAD model, the board and the optical report.

</details>

## What's inside

| Folder | Contents |
|---|---|
| [`model/`](model/) | the complete telescope for Blender, FreeCAD and STEP |
| [`drawings/`](drawings/) | interface drawings as PDF; the newest sheets are in [`revN/`](drawings/revN/) |
| [`cad/`](cad/) | FreeCAD scripts, parts lists, fasteners, joints, mass budget, housing cart, pier truck and lifting gear |
| [`electronics/`](electronics/) | controller board: KiCad project and manufacturing files |
| [`firmware/`](firmware/) | encoder driver, motor protection, star alignment, sky camera and settings for OnStepX |
| [`controls/`](controls/) | pointing model and the go-to and tracking simulation |
| [`design/`](design/) | optical prescription, mass properties and check results |
| [`verification/`](verification/) | ray-trace report, figures and results |
| [`scripts/`](scripts/) | optical design, ray tracer and Blender build |
| [`docs/`](docs/) | engineering documents |
| [`renders/`](renders/) | pictures and animation |

> [!NOTE]
> **Use the rev N files where they exist.** They match the current model (29 December 2026). The CAD scripts and most documents describe
> the earlier revision M (17 December 2026). [Current_Model_Changes.md](docs/Current_Model_Changes.md) lists every difference.

## Contributing

Ideas, corrections and design reviews are all welcome, especially from people who make optics or build large telescopes.
[Open an issue](https://github.com/kfost-source/gb16-gregorian-binoscope/issues) or send a pull request.

If you like the project, give it a ⭐ so that more people find it.

## Licence

Free for any use, including commercial.

| What | Licence |
|---|---|
| Hardware design, models and drawings | [CERN-OHL-P-2.0](LICENSE) |
| Software | [MIT](LICENSES/MIT.txt) |
| Documents and pictures | [CC BY 4.0](LICENSES/CC-BY-4.0.txt) |
| Firmware | [GPL-3.0-or-later](firmware/LICENSE) |

[LICENSING.md](LICENSING.md) says which applies where. The firmware builds on [OnStepX](https://github.com/hjd1964/OnStepX) and the
OnStep Smart Web Server by Howard Dutton.
