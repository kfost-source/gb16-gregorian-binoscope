# Licensing

Copyright © 2026 Kurt Foster. The GB-16 is open source. You may use, build, change, share and sell it, or products based on it, under
these licences:

| What | Licence | In short |
|---|---|---|
| **The design**: optics, mechanics, CAD and Blender models, drawings, parts lists, controller board, design and result data (`model/`, `cad/out/`, `drawings/`, `electronics/` except its scripts, `design/`, `verification/`, `controls/out/`, `dvp/`) | [CERN-OHL-P-2.0](LICENSE) | keep the notices |
| **Software**: every script and program outside `firmware/` (`*.py`, `*.ps1`, `*.sh`) | [MIT](LICENSES/MIT.txt) | keep the notice |
| **Documents and pictures**: `docs/`, `renders/`, the README files and other images | [CC BY 4.0](LICENSES/CC-BY-4.0.txt) | give credit |
| **Firmware**: `firmware/` | [GPL-3.0-or-later](firmware/LICENSE) | share the source of what you distribute |

None of the first three requires you to publish your own changes. The firmware is different because its encoder driver is derived from
OnStepX and the OnStep Smart Web Server by Howard Dutton, which are GPL-licensed.

The star positions in `firmware/star_align/` come from the Hipparcos catalogue (new reduction, van Leeuwen 2007; ESA) and the star letters from
VizieR catalogue IV/27A. They remain under their providers' terms.

Everything is provided as is, without warranty. The design has not been built or certified.

Product and company names in the parts lists belong to their owners. Mentioning them does not imply any endorsement, and these licences do
not cover the bought parts themselves.
