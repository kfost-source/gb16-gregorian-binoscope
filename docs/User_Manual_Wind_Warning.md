# GB-16 User Manual – Wind and weather warning (draft text)

Status: draft section for the GB-16 user manual, Stage 5 (spec Rev D). Required by REQ-ME-003 (manager decisions D-022 and D-030, 2026-12-16). The complete user manual is not yet written; this text is to be placed in its "Safety" and "Observing conditions" chapters unchanged in meaning. Wording and layout of the final manual, translation and the safety-sign format (ISO 3864-2 / ISO 7010 style) are [HUMAN] (technical author).

---

## ⚠ WARNING – Wind

**Using the GB-16 in high wind is not recommended.**

- Wind shakes the telescope. Even a light breeze makes the image move and blur at high magnification. This is normal for a telescope of this size and is not a fault. Image steadiness in wind is not guaranteed at any wind speed.
- Strong wind can damage the telescope. A gust can force the tube to move against its drives, push it into the end stops, or tip the instrument when it is on its casters.

**Park the telescope and cover it if:**

- the wind speed is above **8 m/s (29 km/h, 18 mph; the top of Beaufort 4 "moderate breeze": small branches move, dust and loose paper are raised)**, or gusts are expected to reach it; or
- you cannot keep watching the weather while you observe.

**To park:** point the tube just above level, at altitude 1° (parked just above the horizon (1°): the factory park position: the hand controller *Park* command), with the azimuth toward the celestial pole (true north at northern sites) and, by day, the front of the tube facing away from the Sun; let it stop, switch the drives off, set both clutches to their working setting, lower the lifting column fully, stand the instrument on its feet (not on its casters), and fit the front caps and the tube cover. **Whenever you leave the instrument parked outdoors, fit the three tie-down straps (supplied)** (tie-down kit: straps to the ends of the fork cross-beam and to the pier, screw-in ground anchors).

**Do not:**

- leave the telescope unattended and uncovered outdoors;
- observe with the tube near the horizon pointing into a strong wind;
- move the instrument on its casters in wind above 8 m/s.

Wind also brings dust and moisture onto the mirrors. Fit the dust caps whenever you stop observing. At the horizon park the top ventilation slots face up: the tube cover is essential in rain or dew.

---

## Basis (for the design file, not for the manual)

| Item | Value | Evidence |
|---|---|---|
| Parking wind speed in the manual | 8 m/s | REQ-ME-003 Rev D target ≤ 8 m/s (manager decision D-030); equal to the gust the drives must hold |
| Image motion at 5 m/s (why the warning exists) | 10.3 arcsec RMS against the former 1 arcsec target | [SIM on ASSUME] dvp/stage3/structure/dynamics/README_dynamics.md §6; 8.5 arcsec RMS at zenith after the P4-MASS changes [SIM] dvp/stage4/mass/results.json |
| Drive hold at an 8 m/s gust | see REQ-ME-003 MARGIN (clutch hold ratio, dry and wet) | [CALC] cad/out/drive_sizing_revM.* (rev M, slew 2°/s; rev K/L files kept) |
| Survival parked at 20 m/s | park just above the horizon (1°): tip factor 1.58 at Cd 1.2 (rev L 0° park: 1.60 at Cd 1.2, 0.96 at Cd 2.0); with the three tie-downs (>= 500 N each, supplied) >= 1.5 up to Cd 2.2 (396 N per anchor) | [CALC on ASSUME Cd] dvp/stage6/decisions/README.md (P6-DEC-4, D-034; Stage 5: dvp/stage5/environment/README.md P5-ENV-5); park definition: dvp/stage6/revM/INTERFACE_revM.md item 2 |
| Beaufort 4 = 5.5–7.9 m/s, Beaufort 5 = 8.0–10.7 m/s | — | [REF] Beaufort wind scale (WMO); citation of the exact source document for the manual [HUMAN] |

The instruction to stand the instrument on its feet when parked follows from the tip-over results: on casters the worst-case tip angle is 11.35° against 13.9–18.8° on feet (after P4-MASS-1..4, [CALC] dvp/stage4/mass/results.json; rev K caster case re-run in dvp/stage4/revK/tipover).
