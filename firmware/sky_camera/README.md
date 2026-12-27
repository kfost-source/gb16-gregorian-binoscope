# Sky camera

> **Untested on real hardware.** This has only run in simulation on a PC: never with a real camera, a real photo, the real ASTAP program or a
> Raspberry Pi. The telescope's own firmware has not run on a real board either. What is still open: [docs/STATUS.md](../../docs/STATUS.md).

Takes a photo of the sky, has ASTAP match its stars, and so tells the telescope where it points. How to use it, how exact it is in
simulation, setting up the Raspberry Pi and what must be proven first: [docs/Sky_Camera.md](../../docs/Sky_Camera.md).

The page has its own password, set on the Raspberry Pi with `python3 gb16_sky.py config.json password`. There is no default, and until one is
set only Stop works. The Pi logs in to the telescope
with the password stored by `python3 gb16_sky.py config.json telescope`. Never publish your `config.json`, `password.json` or `telescope.key`. Who can still move the telescope without it:
[docs/Sky_Camera.md](../../docs/Sky_Camera.md#who-can-move-the-telescope).

| File | What it is |
|---|---|
| `gb16_sky.py` | the program for the Raspberry Pi: camera, ASTAP, go-to and the phone page |
| `pointing.py` | sky and pointing model, the same equations as `../star_align/engine.js` |
| `config.example.json` | settings to copy to `config.json` |
| `tests/test_sky.py` | the checks and the simulated nights |
| `out/simulation.txt` | results of 100 simulated telescopes for each case |

It also needs `../star_align/catalog.js`. ASTAP and its star database are separate programs and are not included.

Licence: GPL-3.0-or-later, like the rest of `firmware/`.
