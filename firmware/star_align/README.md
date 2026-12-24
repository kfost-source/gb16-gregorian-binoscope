# Star align

> **Tested in simulation only.** Never compiled for the telescope's controllers or used under a real sky. The page has not been tried on a
> real phone or in the dark. What is still open:
> [docs/STATUS.md](../../docs/STATUS.md#firmware-corrected-faults-and-what-is-open).

The phone page that finds where the telescope points by asking which group of stars it is pointing at. Design, accuracy, limits and
installation: [docs/Star_Alignment.md](../../docs/Star_Alignment.md).

Open `out/star_align.html` in a browser to try it on a simulated telescope.

| File | What it is |
|---|---|
| `engine.js` | sky, pointing model, fit, star choice; no page or telescope code |
| `mount.js` | the link to the telescope, and the simulated telescope |
| `app.js`, `page.html` | the page |
| `build_catalog.py` | `data/` to `catalog.js`: 1,169 stars, 49 groups |
| `build.py` | all of it to `out/star_align.html` and `out/gb16_align_page.h` |
| `tests/` | see "Checks" in the document |

The telescope side is `../gb16/gb16_align*`. Licence: GPL-3.0-or-later, like the programs it is built into.
