# GB-16 supplied-eyepiece purchase specification (rev J, Stage 4 update for D-013)

Design change DC-016 (P3-OPT-3, Stage 3 R2.6/R2.7), DC-033 (manager decision D-010) and manager decision D-013 option A
(40 mm eyepiece verified Strehl >= 0.95 at 0.5 field; basis `dvp/stage4/optics/README.md`, D-013).
Requirements: REQ-PD-002, REQ-PD-005, REQ-IQ-002, REQ-AL-005, REQ-AL-008.
Basis and models: `dvp/stage3/optics/README.md` (R2.6, R2.7), `r26_r27_eyepiece_fit.py`.

Every eyepiece supplied with GB-16 is bought to this specification. It is a purchase specification, not a
supplier list. No supplier has been asked, and no supplier data has been received ([HUMAN], OI-002, OI-033).

**Chosen on 27 December 2026 by the owner:** Celestron Omni 40 mm, Tele Vue Plössl 32 mm, Tele Vue Panoptic 24 mm, Celestron Ultima Edge 15 mm and 10 mm, a pair of each.
Buy and measure **one of each** before the pairs. Against the limits below, from the makers' pages (nothing measured):

| Pair | Eye relief (17 mm for f ≥ 19, else 15) | Body (≤ 48 mm) | Still to check |
|---|---|---|---|
| 40 mm Omni | not published | not published; tray seat 45.2 mm is provisional | body, eye relief, focus position, wavefront test 4.1 |
| 32 mm Plössl | 22 mm, meets it | 40.6 mm | focus only up to about 73 mm eye spacing without a 3 mm spacer ring |
| 24 mm Panoptic | 15 mm, **2 mm short** | 48.3 mm, **0.3 mm over**: 1.7 mm between the straps at 54 mm | the same focus limit |
| 15 mm Ultima Edge | 16 mm, meets it | 45 mm | focus position; field: 65°, stop 19.6 mm, 12.8 arcmin |
| 10 mm Ultima Edge | 16 mm, meets it | 36.5 mm | focus position; heater strap must close this small; **true field**: Celestron gives 60° (6.8 arcmin, used here) and a 14.7 mm stop (9.6 arcmin), which cannot both be right |

Neither maker sells these as matched pairs, so section 1 cannot be met by buying alone: pairs have to be measured and picked, or the rule has to change.

**Current model (December 2026):** the four pairs stored in the pier tray each get a push-on rubber dust cap over the eye cup,
and the tray has a two-piece dew hood (`cad/out/BOM_revN.csv`, `docs/Current_Model_Changes.md`).

## 1. Pairs

1. Eyepieces are bought as **pairs matched by the manufacturer** and supplied as pairs (D-010). The matching limits are REQ-AL-008:
   - centring of the optical axis to the barrel within 0.005 mm;
   - barrel diameter difference within 0.01 mm (the rev J holder pairs barrels within 0.004 mm, DC-026);
   - focal length difference within the REQ-AL-005 magnification limit.
2. Each pair is marked as a pair. The manufacturer states the measured values for each pair.

## 2. Mechanical interface

| Item | Limit | Why |
|---|---|---|
| Barrel | 1.25 in (31.75 mm), standard tolerance | focuser and V-seat holder (DC-003) |
| Field stop position | 0 ± 1 mm below the barrel shoulder | the focus travel supports −4.5…+4.75 mm at every IPD [CALC] |
| Field stop diameter | ≤ 27 mm | fold-mirror footprint, REQ-IQ-004 |
| Body outer diameter | **≤ 48 mm over the whole height from the shoulder to the retracted eyecup**: two bodies side by side at IPD 54 with the 1.7 mm heater strap (2 mm a side) and 2 mm between the straps [CALC, Stage 4 R7.2, P4-INT-6]; ≤ 52 mm only for a product used without straps (then no dew heating). The margin is to be checked against each product | REQ-PD-006 |

## 3. Optical

| Item | Limit | Requirement |
|---|---|---|
| Eye relief, measured from the retracted eyecup | ≥ 17 mm for f ≥ 19 mm; ≥ 15 mm for all | REQ-PD-005 |
| Image quality (lowest-power eyepiece, 40 mm), with the GB-16 objective | Strehl ≥ 0.95 at 550 nm at 0.5 of the field radius (6.75 mm from the centre of the 27 mm field stop), every azimuth, eye refocus allowed, with the nominal GB-16 objective (f/13.0, 5283 mm) | REQ-IQ-002 (D-013) |
| Image quality (40 mm), eyepiece alone (the purchase and test number) | RMS wavefront error ≤ 11 nm (Strehl ≥ 0.984) at 550 nm at 6.75 mm field height, every azimuth, in an aberration-free f/13.0 beam, after removal of piston, tilt and defocus; and ≤ 21 nm RMS at 8.1 mm (0.6 field) | REQ-IQ-002 (D-013) |
| Magnification set | lowest ≤ 135x and highest ≥ 400x in the supplied set | REQ-PD-002 |

The Stage 3 models showed these results [SIM]:
- The 32 mm Plössl (eye relief 15.3 mm) and the two Nagler-type designs (14.1 / 13.1 mm) fail the eye-relief limit.
- A line with 20 mm eye relief throughout meets it, for example Tele Vue Delos/DeLite [REF, product data].
- Tele Vue "group B" products cannot reach focus above IPD 73.3 mm. If such a product is chosen, that limit is documented.
- The 40 mm limits are the values of the representative 40 mm Plössl model used in the REQ-IQ-002 as-built analysis
  (system Strehl 0.954 at 0.5 field; eyepiece alone 10.9 nm RMS at 0.5 field, 20.5 nm at 0.6 field) [SIM,
  `dvp/stage4/optics/results/eyepiece_scale.json`]. An eyepiece that only just meets them gives the as-built yield in the
  analysis (99.1 % with P4-OPT-1); a worse one does not. No product has been measured against them ([HUMAN], OI-002).

## 4. Incoming inspection [TEST]

Check each pair on receipt:
- barrel diameter difference;
- field-stop position from the shoulder;
- eye relief at the retracted cup;
- one-pair collimation check on the binocular collimation bench (REQ-AL-001 acceptance test).

Reject the pair if any value is outside the limits.

### 4.1 40 mm image-quality test [TEST] (D-013)

1. **Qualification (first article, each new product or production lot change):** both eyepieces of 3 pairs on a
   wavefront bench: point source (550 nm filtered, or HeNe 633 nm with the result scaled and the chromatic difference
   stated) imaged by a diffraction-limited f/13.0 relay into the field-stop plane at 0, 6.75 mm and 8.1 mm from the
   axis at 4 azimuths (0/90/180/270 deg); Shack-Hartmann sensor or interferometer at the exit pupil (about 3.1 mm
   diameter, eye relief plane). Remove piston, tilt and defocus. Pass: RMS WFE ≤ 11 nm at 6.75 mm and ≤ 21 nm at
   8.1 mm at every azimuth (bench uncertainty ≤ 2 nm RMS, k = 2, stated by the test lab).
2. **Production sampling:** one pair per delivery lot (sampling plan [HUMAN] with the supplier) on the same bench at
   6.75 mm, 4 azimuths; supplier certificate with the measured values for every pair.
3. **System confirmation (prototype, once):** the 40 mm pair on the GB-16 prototype after factory alignment, Strehl or
   wavefront at 0.5 field at 4 azimuths compared with the analysis (REQ-IQ-002 acceptance test: star test at the field
   edge).

