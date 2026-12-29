# GB-16 firmware: the IncOder driver and the settings for the controller board

The controller runs two open-source programs by Howard Dutton, both under GPL-3.0-or-later:

| Program | Runs on | Does |
|---|---|---|
| OnStepX | Teensy 4.1 (MOD1) | pointing model, go-to, tracking, step generation, the command set planetarium programs speak |
| OnStep Smart Web Server (SWS) | ESP32 module (MOD2) | Wi-Fi, web page, and reading the two axis encoders |

Neither knows the Celera Motion IncOder. This folder adds it.

> **Untested on real hardware.** This firmware has run only on a PC, against simulated chips. The mount computer's program builds for the Teensy, but nothing has
> been loaded onto a board or has moved a motor. Do not connect it to a telescope before the bench tests below are done.

**Status (26 December 2026): all code is written and tested on a PC against simulated chips. The complete OnStepX program with
this code has been built for the Teensy 4.1 in the cloud without errors. Nothing has run on the telescope's own board.** See "The motor interface" below for what is tested and what is not.

## What is here

| File | What it is |
|---|---|
| `incoder/IncOder.h`, `IncOder.cpp` | the driver: class `IncOderBis3`, a sub-class of the firmware's own BiSS-C reader |
| `apply_incoder.py` | puts the driver into a checked-out copy of both programs and makes the seven small changes that register it |
| `config/SmartWebServer.Config.gb16.h` | the settings of the Smart Web Server for this board |
| `config/OnStepX.Config.gb16.h` | the settings of OnStepX for this board and these gears |
| `apply_gb16.py` | puts the telescope's own code (`gb16/`) into a checked-out copy of OnStepX and installs the calls to it |
| `apply_gb16_sws.py` | the same for the Smart Web Server. Update both programs together |
| `gb16/gb16_hw.*`, `gb16_board*`, `gb16_osx*`, `gb16_hooks.h` | the motor interface: encoders, motor drivers, every start and stop (see "The motor interface") |
| `test/test_motor_interface.py`, `test/host_motor/` | the motor interface with simulated encoder and driver chips |
| `test/biss_model.py` | bit-level model of the encoder's frame and of the driver's logic, with 19 checks |
| `test/test_apply.py` | 18 checks of `apply_incoder.py` on stand-ins for the firmware files |
| `GPL_COMPLIANCE.md` | what shipping this firmware in a product obliges you to do |
| `config/partitions_gb16.csv` | rev J: ESP32 flash layout, two OTA slots, otadata, factory NVS "fctry" (P3-FW-5/-6) |
| `fixture/gen_unit_credentials.py` | rev J: per-unit credentials and factory-NVS input, written at the programming station (P3-FW-6) |
| `star_align/`, `gb16/gb16_align*` | star alignment in place of a finder: phone page and telescope side; not yet switched on in `config/` (see `docs/Star_Alignment.md`) |
| `gb16/gb16_login*` | the login in front of every page of the telescope (see "The telescope's login" below); tested on a PC only |
| `sky_camera/` | go-to from photos of the sky, for the Raspberry Pi; simulated only, not yet run with a real camera (see [docs/Sky_Camera.md](../docs/Sky_Camera.md)) |

## The encoder's frame

From the maker's product guide (IncOder Midi Ultra, revision 4.11.10, section 5.8, option BIS3):

| | |
|---|---|
| Line | RS-422, one clock pair to the encoder, one data pair back; unidirectional BiSS-C, one encoder per line |
| Clock | 600 kHz to 2 MHz. The firmware's default is 4 MHz, so `BISSC_CLOCK_RATE_KHZ 1000` must be set; the driver refuses to compile otherwise |
| Frame | Ack for 12 clock cycles, Start, CDS, then 30 bits: D21 to D0, nE, nW, CRC5 to CRC0 |
| Position | always a 22-bit field, most significant bit first. The 20-bit encoder sets the last two bits to 0, so it moves in steps of 4 counts (1.24″) |
| nE, nW | nE = 1 means the position is valid; nW is always 1 |
| CRC | 6 bits over the 24 bits before it, polynomial 0x43, start value 0, sent inverted |
| Scale | 4,194,304 counts a turn = 11,650.844444 counts a degree |
| Freshness | the encoder measures every 0.14 ms by itself when it is read more slowly than that; a frame returns the latest finished measurement |

The firmware's BiSS-C reader already handles Ack, Start, CDS, a position field of 8 to 31 bits, the two status bits and a
6-bit CRC. The driver therefore only sets the field to 22 bits with no turn counter, keeps both status bits active-low,
and supplies the CRC routine for a 24-bit message.

Not stated by the maker and to be found on the first article: which wire of each pair is the positive one (pair colours:
data green/black, clock blue/black, supply red/black). If no frame is read, swap the two wires of a pair in the plug, or
use the firmware's `HIGH_SLO`/`LOW_SLO` and `HIGH_MA`/`LOW_MA` settings.

## Installing it

1. Get both programs at the versions the script was written against: OnStepX 10.30b (commit `7a73235f`) and
   SmartWebServer 2.11d (commit `8954eb74`), both of 13 December 2026.
2. `python apply_incoder.py --onstepx <folder> --sws <folder> --check` lists what would change;
   without `--check` it makes the changes. If a line it expects has moved in a later version it stops and writes nothing.
3. Copy the lines of `config/*.gb16.h` into each program's `Config.h`.
4. Build and load: OnStepX for "Teensy 4.1", the Smart Web Server for "ESP32 Dev Module", with the Arduino IDE or
   `arduino-cli`, as each program's own instructions describe.

The changes the script makes, for doing them by hand:

| File | Change |
|---|---|
| `src/lib/encoder/bissc/` (both) | add `IncOder.h`, `IncOder.cpp` |
| `src/lib/Constants.h` (both) | `#define INCODER_BIS3 13`, `ENC_LAST` 12 → 13 |
| `src/lib/encoder/EncoderBase.h` (both) | define `HAS_INCODER_BIS3` when an axis uses it; add it to the `HAS_BISS_C` line |
| `src/lib/encoder/Encoder.h` (both) | `#include "bissc/IncOder.h"` |
| OnStepX `src/telescope/mount/Mount.axis.cpp` | `#elif AXISn_ENCODER == INCODER_BIS3` creating `IncOderBis3 encAxisn(...)`, for axis 1 and 2 |
| OnStepX `src/Config.defaults.h` | add it to the two lists of absolute encoders |
| SWS `src/libApp/encoders/Encoders.h` | add it to the two lists of absolute encoders |
| SWS `src/libApp/encoders/Encoders.cpp` | the include, and the `#elif` for axis 1 and 2 |

## How the encoders act on the mount

**As the board is fitted**, the ESP32 reads both encoders four times a second, asks OnStepX where it thinks the axes
are, and when either differs by more than `AXISn_ENCODER_DIFF_LIMIT_TO` it sends OnStepX the encoder angles
(command `:SX44`). OnStepX takes them as where the tube points and tracks on from there: the coordinates are
corrected, the tube is not moved. During a go-to the correction is applied just before the end, so the go-to finishes
on the encoder's reading. This gives:

- the mount knows where it points from the moment it is switched on, with no homing;
- a hand push or a slipped clutch does not lose the alignment: the next go-to lands, and one go-to brings the object back;
- go-to accuracy that does not depend on the gears;
- tracking as smooth as the microstepping, with the worm's periodic error left in it (about ±10″ a worm turn).

**The other way.** OnStepX itself can close a position loop on an absolute encoder, but only on an axis whose driver
is one of its "servo" types, and then the Teensy must read the encoder. The board has two links for each encoder port
for this (fitted: ESP32; the open pair beside them: Teensy pins 26/27 and 32/12), and the settings are sketched at the
end of `config/OnStepX.Config.gb16.h`. This would also take the worm's periodic error out of the tracking and turn the
tube back by itself after a push (`controls/gb16_sim.py` shows both ways). It is untried, and a closed loop on a
1.24″ encoder has to be tuned so that it does not hunt. The same driver serves both ways.

## What was checked

| Check | Result |
|---|---|
| `test/biss_model.py`: the driver's CRC table and routine against a bit-by-bit CRC, and that against the firmware's existing 26-bit routine; 50,000 frames from a model encoder read back; every single, double and short burst error caught; error bit, dead line, scale | 19 of 19 |
| `test/test_apply.py`: the script finds and changes the expected lines, keeps line endings, changes nothing twice, refuses a tree it does not recognise | 18 of 18 |
| Compiled for Teensy 4.1 and ESP32 | done on 27 December 2026 for both programs with all of the code in this folder; not loaded on a board |
| `apply_incoder.py` run on the real trees | done on 27 December 2026 on OnStepX 10.30b (commit 7a73235f) and Smart Web Server 2.11d (8954eb74): every line was found and changed |
| Read a real encoder | **not done** |
| The settings files | option names taken from the two `Config.h` files as read on 14 December 2026; values from the gear ratios and the board; not run |

## Design revision J (Stage 3, 2026-12-15)

What changed in the settings, and what the GB-16 forks of the two programs must add.  The `GB16_...` lines in
`config/*.gb16.h` are **fork settings, not upstream options**: the code behind them is in `gb16/`. It has been compiled for
both boards and has only run on a PC.  Their behaviour is fixed by the reference implementations named below,
which are tested on the PC.  Record: `dvp/stage3/integration/revJ_elec/README.md`.

| ID | What | Where | Reference / test |
|---|---|---|---|
| P3-ELE-1, P3-DET-2 | M2 heaters (2 x 2 W) in closed loop: M2 held at max(ambient, dew point + 1 K) from its DS18B20 and the BME280, now outside the box; two eyepiece straps (1.5 W) on new outputs 9 and 22, scheduled on the dew-point margin | OnStepX `FEATURE2..6`, `GB16_DEW_*` | `controls/gb16_dew.py`, `controls/test_revj.py` |
| P3-ELE-2 | status light off in reset (board), dimmed by PWM on pin 23 | board; OnStepX `STATUS_LED` + fork PWM floor [TEST luminance] | - |
| P3-ELE-6 | limit and home inputs gone: `LIMIT_SENSE`, `AXISn_SENSE_HOME` off | OnStepX | option names [HUMAN confirm] |
| P3-FW-1 | stall/slip detector, 20 ms poll, 200″ slewing / 10″ tracking, 150″ backlash mask, both drivers off on a trip | SWS `ENCODER_POLLING_RATE_MS 20`, `GB16_STALL_*` (way A; way B waits for D-FM-3) | `dvp/stage3/firmware_motion/stall_detector.py` |
| P3-FW-3 | 3-star alignment offered and prompted first | `GB16_ALIGN_STARS_DEFAULT 3` | - |
| P3-FW-4 | Teensy Program line to a button on the box (board J15/J19) | board | `update_recovery_model.py` (100 %) |
| P3-FW-5 | signed OTA (arduino-esp32 >= 3.3.8, ECDSA P-256) with app rollback; no secure boot, no flash encryption (GPL §6) | SWS `GB16_OTA_*`, `partitions_gb16.csv` | rollback in the prebuilt bootloader [HUMAN] |
| P3-FW-6 | per-unit credentials from the factory NVS; no compiled-in or empty password; no open AP; reset restores the label credentials. Command ports unchanged (D-FM-2) | SWS `GB16_CREDENTIALS_*`; `fixture/gen_unit_credentials.py` | `--selftest` |
| P3-FW-7 | worm backlash <= 30″ and PE <= ±10″ to the gear RFQ [ASSUME targets]; per-unit backlash and a 64-point PE table from the factory record | `GB16_BACKLASH_*`, `GB16_PE_TABLE_*` | fixture station 2 |
| P3-FW-9 | altitude soft limits 0..90° stay 5° inside the new hard stops at −5°/95° | OnStepX `AXIS2_LIMIT_*` (unchanged values) | - |
| P3-TUB-3 | fine stage under the right eyepiece carriage: DRV3/DRV4 in TMC5160 positioning mode, table (altitude × structure temperature) → x/y, dead band, stroke limits, hold while slewing | `GB16_FS_*` | `controls/gb16_finestage.py`, `controls/test_revj.py` |

Not changed, on purpose: the encoder loop on the Teensy (P3-FW-2, decision D-FM-3), the 2°/s slew cap (P3-FW-8b,
D-FM-4), the command-port authentication (D-FM-2).

### Fine stage: factory calibration (P3-TUB-3, OI-TR-4)

1. Instrument on the end-of-line alignment fixture (station 2) in a temperature chamber; stage homed on its switches and
   set to zero; table cleared.
2. At each soak temperature (−10, 0, 10, 20, 30 °C; soak until the four structure sensors agree within 0.5 K [ASSUME]),
   step the tube through 0 to 90° altitude in 10° steps and record the right image's vergence error H and V against the
   left (arcmin) with the fixture's camera, together with the four structure temperatures.
3. `gb16_finestage.calibrate()` turns the points into the 10 × 9 table (x = H / 0.344 µm, y = −V / 0.132 µm, least-squares
   bilinear surface); it is written to the factory record (int16, 0.1 µm).
4. Verify with the correction on, at points between the nodes (for example 45° and 15 °C, 75° and 5 °C): the residual
   must be within the REQ-AL-002/003 limits.  If the left-right shell difference explains the residual, fit
   `GB16_FS_GRAD_*`; if it does not, the stage drifts or repeats badly: [TEST] calibration repeatability (OI-TR-4).
5. In the field the owner can store one trim offset per axis (both eyes on a star); a reset to defaults keeps the table.

## Design revision L (Stage 5, 2026-12-16)

Record, evidence and before → after: `dvp/stage5/revL/elec/README.md`. Host tests (49, the C executed by the validated
interpreter): `dvp/stage5/revL/elec/fw_tests` (the 29 Stage 4 tests re-pointed at `firmware/`, a check that they did read `firmware/`, and 19 new ones).
Not compiled for a target (no toolchain, H-FM-1); every OnStepX name in the glue is still H-020.

| Item | What | Files |
|---|---|---|
| D-029 | docking-anvil interlock: input ANVIL_OK on Teensy pin 2 (board J20 pin 1, active low, pull-up on the board), debounced 5 × 10 ms, starts "not fitted"; while not fitted the altitude axis does not move (go-to, park, tracking and handset rates in altitude held at 0), azimuth is free; message "Right arm not seated: altitude locked" | `gb16/gb16_safety.c`, glue, `OnStepX.Config.gb16.h` |
| P5-SAF-3 | Sun exclusion 15° (target and path; 1 Hz stop while tracking); per-power-cycle filter confirmation; no valid time → go-to refused; J2000 input precessed to the equinox of date first | `gb16/gb16_sun.c` (the Stage 5 safety copy plus its include), `gb16_safety.c`, glue |
| P5-ENV-5 / P5-SAF-3b | park: altitude 0°, azimuth toward the celestial pole (north / south), path checked against the Sun | `gb16_safety.c`, config |
| P5-SAF-8 | a slew started from any command channel (app, web page, computer) starts after a 2 s buzzer; wired-handset buttons at once; a stop cancels it | `gb16_safety.c`, glue |
| P4-INT-61 | power-switch ring: night level (Sun below −6° or no time) default the lowest step, 0 = off allowed | `gb16_safety.c`, config |
| P5-SAF-15b / P4-INT-62 | fine-stage drivers enabled only for a move (off at "position reached" or after 3 s); `GB16_FS_IHOLD_MA 0` written into IHOLD_IRUN | `gb16_safety.c`, `gb16_finestage.c`, glue, config |
| D-030 | azimuth clutch 31 N·m noted in the config | config |

## Design revision M (Stage 6, 2026-12-17)

Record, evidence and before → after: `dvp/stage6/revM/elec/README.md`. Host tests (70, the C executed by the validated
interpreter): `dvp/stage6/revM/elec/fw_tests` (the 29 Stage 4 tests re-pointed at `firmware/` + a check that they did, the 19 rev L
tests re-pointed with the park lines updated, 12 rev M tests, 9 event-log tests). Not compiled for a target (no toolchain,
H-FM-1); every OnStepX/SWS name in the glue is still H-020. The controller board stays P1 rev L hardware (OI-072).

| Item | What | Files |
|---|---|---|
| D-031 / P6-DEC-1 | slew cap 2.0°/s on both axes from every source: `GB16_SLEW_RATE_MAX_DEGS 2.0`, `gb16_slew_rate_limit`, glue hook `gb16SlewRateFilter` (H-020; fallback `SLEW_RATE_BASE_DESIRED 1.0` if OnStepX has no single rate setter) | `gb16_misc.c`, `gb16_core.h`, glue, config |
| D-036 / P6-DEC-2 | column permit: `gb16_column_permit` (no slew running or pending); output `GB16_COLUMN_INHIBIT_PIN -1` = not fitted until the next board | `gb16_misc.c`, `gb16_core.h`, glue, config |
| P6-DEC-6 / OI-073 | fine-stage drivers on a software SPI (SCK 13, SDI 41, SDO 34, CS 30/31; mode 3, 40 bits): `gb16_swspi_tmc_write`; no `SPI.h`, pin 12 (altitude encoder) no longer claimed | `gb16_misc.c`, glue |
| P6-DEC-6 | park altitude 0.0 → 1.0° (config and core default) | config, `gb16_core.h` |
| P6-CX-6 | event log: partition `evlog` (data, 0x40, 0x3E0000, 0x10000), ring of 32-byte records with sequence number and CRC, sector erase on entry, power-cut safe; JSON download from the page `/log.htm` on request only | `gb16_evlog.c`, `gb16_core.h`, `gb16_sws_glue.cpp`, `SmartWebServer.Config.gb16.h`, `partitions_gb16.csv` |
| D-033 | handset: wired industrial pendant on J13 (ST4 lines), no battery: cradle J14 unused | config comments |

## After revision M: motor-stop faults corrected (21 December 2026)

**Result: the two motor faults found in the released rev M firmware are corrected in this folder, with four more that were found beside them.
There is now also a Resume button and a stop when an encoder fails. Tested on a PC only. Do not power the motors from this firmware before the board tests below are done.**

| Fault in rev M | What happened (PC test of the released code) | Now |
|---|---|---|
| Turning through north | the azimuth reading jumps between 360° and 0°, the stall detector saw a blocked axis and switched the motors off, slewing or tracking | the reading is made continuous; no stop |
| Blocked first move after power-up | the first reading was compared with zero; a blocked slew from 200° azimuth ran for 100 s before the stop | stopped after 0.03 s |
| After a push by hand | the push stayed in the detector's running total: a blocked slew after a 20° push was not stopped within 60 s | the total starts afresh with each slew; 0.03 s |
| Tracking correction after a full-speed slew | at 2°/s the axis moves 72″ between two readings, over the 60″ limit for a false reading, so all later readings were refused and the correction stayed off | on again after the slew |
| End of a fast move | the 10″ limit for tracking was applied to a second that still held up to 2° of slewing, where the encoder's own small error can reach 10″: about 1 false stop in 10,000 fast moves with the error assumed in the test | fast moves are judged as slews, and the tracking window starts empty; none in 300,000 |
| After a stop | the tracking correction kept its last trim and went on turning the stopped axis by about 0.5″ a second (seen while testing the corrected code; the released code has the same loop) | every stop clears it |

**New: Resume.** After an obstruction the motors stay off and every go-to is refused, until the user presses "The way is clear: motors on" on the
alignment page (command `:XAR#`, function `gb16ResumeRequest`). Nothing moves until the next go-to. It is refused while an encoder does not
answer. Before, only switching the telescope off and on helped. It needs `GB16_STAR_ALIGN ON`, or a handset key wired to the same function.

**New: stop when an encoder fails.** After 0.1 s without a good reading, a go-to or a sweep is stopped, with the motors still holding, and new
go-tos are refused until the encoder answers. Tracking goes on without the correction, as before.

Files: `gb16/gb16_stall.c` and `gb16_core.h` (`gb16_sp_poll`, `gb16_turn_unwrap`, `gb16_turn_nearest`), `gb16_trackloop.c` (one line),
`gb16_onstepx_glue.cpp` (`gb16AxisAngle`: every axis reading goes through it; `gb16StopAll`: every stop). The limits (10″ tracking, 200″ slewing) are unchanged; from 250″/s a move now
counts as a slew whatever started it.

`gb16ReadAxisEncoder`, which hands over the encoder's angle on the Teensy, was written on 26 December 2026 (see "The motor interface").

| Check on the PC | Result |
|---|---|
| `python firmware/test/test_motor_faults.py`: the released and the corrected C code side by side | 21 of 21 |
| `python firmware/star_align/tests/test_stops.py`: the glue itself on a simulated mount | 20 of 20 |
| `python firmware/star_align/tests/test_chain.py buttons`: Stop and Resume pressed on the real page | 10 of 10, with "not logged in" |
| Existing rev M tests (internal records, not in this repository), encoder and installer tests | 70 of 70, 19 of 19, 18 of 18 |

### Needed before the motors are powered

1. **Build it for the Teensy** with `apply_gb16.py` (see "The motor interface"). A trial build in the cloud succeeded, with the calls in the finished program.
   For a telescope, build again with its own sensor numbers, encoder zeros and directions.
2. **Motor power off, board on.** Turn each axis by hand. Azimuth twice through north both ways: the angle must run on without a jump. Altitude
   through its range. Unplug each encoder: the reading must be reported as bad.
3. **Check directions.** A positive motor command and a rising encoder angle must be the same way on both axes, at the same scale. If one is
   reversed, the detector stops every move.
4. **Motors on, tube balanced, nobody near, power switch in reach.** Lowest speed first: a short move each way, the stop button, then through north.
5. **Blocked axis**, with a soft stop at low speed: first move after power-up, after a push by hand, and in the middle of a move. The motors must
   switch off each time, stay off, and come on with Resume without moving. Then the same at 2°/s.
   Then unplug an encoder during a slow go-to: it must stop.
6. Track for 10 minutes after a 2°/s slew and confirm that the correction is on (status light).

### Still open

- A push backwards by hand while tracking still stops the motors, because the detector cannot tell a hand from an obstacle. Resume now switches
  them on again.
- Risk entries for Resume and the encoder stop are drafted, but no person has reviewed them.

## The motor interface (26 December 2026)

**Result: the functions that connect the telescope's own code to the motors, the encoders and OnStepX are written. They work on a PC with simulated chips.
They have not run on the real board, with a real driver chip, or inside the real OnStepX.**

| File in `gb16/` | What it does |
|---|---|
| `gb16_hw.c`, `.h` | reads the IncOder pin by pin (a wrong frame is read once more, a dead one is reported at once), reads the TMC5160 drivers back, limits the rates, keeps the followed place, checks stored records |
| `gb16_board_glue.cpp`, `gb16_board.h` | motors on and off, go-to, park, stop, tracking target, buzzer, heaters, temperatures, messages |
| `gb16_osx_port.cpp`, `gb16_osx.h` | the only file that uses OnStepX's own classes |
| `gb16_hooks.h` | the calls that `apply_gb16.py` puts into OnStepX's files |

What the user gets:

- **No motor without permission.** OnStepX switches motors on by itself in several places. All of them now ask first. The motors are off from power-up until the
  safety loop has been closed for 0.5 s, and after any stop for a fault until Resume.
- **Drivers are checked every second** when the telescope is not slewing: no answer, restarted, too hot, short circuit, not on, not off. A fault switches both motors off. If a
  driver does not switch off, the message says to switch the power off.
- **Every go-to from every source** goes through the same check (time, Sun, 0 to 90° altitude, anvil, safety loop, 2 s warning). Homing is refused, because the encoders know the position.
- **Altitude limits 0 and 90°** also hold for the handset; the telescope brakes and stops about 1° beyond at full speed. The hard stops are at -5 and 95°.
- **OnStepX takes the position from the encoders** once a second, so a push by hand or an unpark cannot leave it wrong.
- **For the bench:** `:XD#` shows both encoders and both drivers, `:XM#` the last message.

### Faults found on the way, now corrected

| Fault | What it would have done |
|---|---|
| `AXISn_COUNTS_PER_DEGREE` in the settings (found in the cloud build) | OnStepX uses it for the motor: a 1° go-to would have moved 0.16° or 0.25° |
| After power-up the mark "blocked" stayed set from the time the safety loop was still off | the tracking correction would never have come on until Resume was pressed |
| J2000 coordinates were checked at the right place, then driven to without the correction for precession | go-to about 0.4° beside the object |
| OnStepX's own limits are -10 and 80° | no go-to above 80° |
| No altitude check in the common go-to check; a go-to without date and time was possible with the Sun filters confirmed | refused now |
| Column permit output (not fitted yet) did not know the sweeps of the star alignment | the column could have moved during a sweep |

### Installing it in OnStepX

1. Put the lines of `config/OnStepX.Config.gb16.h` into the tree's `Config.h`. `TASKS_MAX` must be 48 or more (it is 60 in 10.30b).
   `DS1820_DEVICES_PRESENT` must stay defined, or OnStepX leaves out the code that reads the temperature sensors.
2. `python apply_gb16.py --onstepx <folder> --check`, then without `--check`. It stops without writing anything if a line it expects has changed.
3. Build, and check that `gb16Begin` is in the finished program.

### Not proven, and still open

- Everything on real hardware. (The build for the Teensy 4.1 succeeded in the cloud on 26 December 2026.) The TMC5160 register bits and the IncOder timing are as understood from the data sheets.
- To be found on the first instrument: encoder zero and direction (`GB16_AZ_ENC_ZERO_DEG` and the three lines after it), motor direction, serial numbers of the temperature sensors (`FEATURE2_TEMP` to `FEATURE7_TEMP`; the right structure sensor is number 4, because OnStepX never answers for number 8).
- Nothing writes the factory record yet; until then the settings file's values count.
- A sweep of the star alignment runs at 256 microsteps, up to about 110,000 steps a second. Whether the Teensy keeps up is not tested.
- OnStepX's sync command (`:CM#`) has no lasting effect: the star alignment gives the pointing.
- OnStepX's driver calibration at start is skipped, because it would switch the motors on.

| Check on the PC | Result |
|---|---|
| `python firmware/test/test_motor_interface.py` | 106 of 106 |
| `test_motor_faults.py`, `test_safety_loop.py`, `test_stops.py`, `test_chain.py buttons` | 21, 23, 20 and 10, all pass |
| `test_link.py`, `test_login.py`, `test_sky.py`, `test_align.c`, `biss_model.py`, `test_apply.py`, `test_page.py`, `test_wifi.py` | all pass |
| rev M tests (internal records, not in this repository) | 69 of 70. The one that fails lists the settings that were new at rev M; it has failed since the safety loop added more |

## Safety loop: cage clamps and red lock (26 December 2026)

**Result: both motors are off while a clamp of the carbon cage is open or the red altitude lock is pushed in, and stay off until Resume. Tested on a PC only, never tried on real hardware.** `gb16DisableBothMountDrivers` and
`gb16EnableBothMountDrivers`, which switch the real drivers, are part of the motor interface above.

`gb16/gb16_safety.c` (`gb16_loop_*`) reads the loop on pin 11 every 10 ms (`GB16_SAFETY_LOOP ON`, `GB16_LOOP_PIN 11`): open counts after 20 ms, closed after 0.5 s.
The board's own logic takes the enable signal away from both drivers as well, without the program. The circuit and what the user sees are in [docs/Control_System.md](../docs/Control_System.md), section 9.

| Check on the PC | Result |
|---|---|
| `python firmware/test/test_safety_loop.py`: the logic, the glue on the simulated mount, and the board's netlist | 23 of 23 |
| `python firmware/star_align/tests/test_stops.py` and `test_chain.py buttons`, run again | 20 of 20, 10 of 10 |

On the board, before the motors are powered: with each clamp switch, the lock switch and the plug opened in turn, measure that both drivers' enable pins go high with the Teensy
**held in Program mode** too, so that the cut-off is seen to work without the program.

## The telescope's login (24 December 2026)

**Result: every web page of the telescope now asks for the unit's settings password. Tested on a PC against a stand-in for the ESP32's web
server. It compiles for the ESP32 (27 December 2026) and has not run on one.**

Smart Web Server 2.11d asks for a password only on its network page. Its mount page starts a go-to for anybody on the Wi-Fi. So
the check stands in front of all pages, not only the star alignment.

- **Password:** the "settings password" on the unit's label, read from the factory record. It is not in the firmware. Without a proper one (missing,
  under 12 characters, or the maker's default) nobody can log in.
- **Without the login** only these work: the login itself, the star alignment page (its commands do not), and Stop (`H`). The login page has a Stop button.
- **A login** lasts 12 hours, for 8 browsers at once; switching off ends all. After a wrong try that phone waits a second; others do not.
- **Not covered:** planetarium apps on ports 9996 to 9999.

Files: `gb16/gb16_login.c`, `gb16_login.h`, `gb16_login_sws_glue.cpp`, one line in `gb16_sws_glue.cpp`. `gb16_align_sws_glue.cpp` now uses `www`, the
server's real name in Smart Web Server 2.11d.

To install: copy these files into the Smart Web Server and call `gb16LoginStart()` straight after `www.begin()` in `SmartWebServer.ino`. Called before it,
nobody can log in.

Check: `python firmware/test/test_login.py`, all pass. It includes the camera computer logging in and doing a whole go-to through the login.

To check on the real ESP32, before anybody relies on it:

1. It compiles with arduino-esp32 3.3.8 (done). Its `addMiddleware`, `collectHeaders` and `begin()` were read in the source, not run. That a request stops
   when the check does not pass it on was assumed; that part of the source could not be read.
2. Without a login, `/mount.htm`, `/mount-ajax-get.txt?goto=go`, `/net.htm` and an unknown address all answer 403, and `/gb16/align?c=H` stops the mount.
3. The factory record is read, and the label's password works in Safari and Chrome.
4. Stop still answers while several phones are connected.

Changing the settings password on the telescope is not possible yet.

## Link to the mount computer, and the network page's password (24 December 2026)

**Result: both are written and pass their tests on a PC. Both compile for their chips (27 December 2026). Neither has run over a real serial line.**

**Link.** `gb16OnStepCommand` sends one star alignment command from the web server to the mount computer and brings back the answer. It passes on only
an answer of the right form for that command. Anything cut off, late or left over from another command counts as no answer, and the page and the
camera then ask again. So Stop is confirmed only when the mount computer has answered it.

**Network page.** Smart Web Server ships it with the password "password", and one login there opens it for everybody. Now the unit's own password
replaces it at the start and at every visit. Who is logged in to the telescope sees the page without a second login; nobody else does. The page refuses a
new access point or update password under 12 characters or a known default, a home Wi-Fi password under 8, and any change of the settings password.

Files: `gb16/gb16_link_sws_glue.cpp`, `gb16/gb16_link_onstepx_glue.cpp`, `gb16/gb16_network_sws_glue.cpp`.

To install:

- Smart Web Server: copy the two `_sws_glue` files, and call `gb16NetworkStart()` straight after `gb16LoginStart()`.
- OnStepX: copy the other file, and put this first in `Telescope::command`: `if (gb16LinkCommand(reply, command, parameter, numericReply)) return true;`

Check: `python firmware/test/test_link.py`, all pass. It includes whole go-tos from the camera through both ends of the link, with one command in 50 lost.

To check on real hardware:

1. Both programs compile with the new files (done).
2. At the baud rate in use, no command fails for lack of time (limit 0.4 s), also while a go-to runs and a planetarium app is connected.
3. Stop from a phone stops the motors while the mount is moving, and with the serial wire pulled out the page says there is no answer.
4. After a cold start and after a settings reset, `/net.htm` does not accept "password".

## Wi-Fi without a default password (24 December 2026)

**Result: the telescope's Wi-Fi never starts with "password", and settings changed on the network page are used at the next start. Tested on a PC
against a stand-in for the Smart Web Server, not on a real radio.**

- `gb16WifiStart()` now uses the web server's own store, which the network page changes. Its separate store is gone.
- A default password, or one under 12 characters, is replaced by the one on the label. The maker's network name becomes the label's.
- The telescope's own Wi-Fi is always on. Home Wi-Fi is joined only if it is switched on with a name and a proper password.
- If the radio refuses the owner's settings, it starts with the label's for that time.
- A missing or wrong factory record means no Wi-Fi at all.
- The page refuses settings that would lock the owner out: switching the telescope's own Wi-Fi off, or an unusable channel or address.

To install: in `setup()` of `SmartWebServer.ino`, replace `wifiManager.init();` by `gb16WifiStart();`. Nothing else in 2.11d starts the Wi-Fi. Keep
`DEBUG` OFF: with it, 2.11d writes the Wi-Fi passwords to the serial port.

Files: `gb16/gb16_sws_glue.cpp`, `gb16/gb16_network_sws_glue.cpp`, `config/SmartWebServer.Config.gb16.h`. Check: `python firmware/test/test_wifi.py`, all pass.

To check on real hardware:

1. A new board shows the label's network name and takes only the label's password.
2. Name, password and home Wi-Fi changed on the page work after switching off and on.
3. A board without a factory record shows no network and keeps running.
4. Home Wi-Fi whose router uses the addresses 192.168.0.x: the telescope uses the same range and may need another on the page.

Still open: an owner who changes the Wi-Fi password and forgets it has no way back in except over the ESP32's USB socket, with the lid off.

## Warning buzzer during star alignment (24 December 2026)

Two faults, found by reading and confirmed on the simulated mount, are corrected:

- Only the first sweep on a star warned. Now every sweep that starts from rest, or out of a slow move, waits 2 s with the buzzer on.
- The buzzer was switched off again within 10 ms by the go-to warning's own task, so the first warning sounded for 0.19 s of its 2 s. Now one task alone switches it.

Moves at 0.1 degrees a second or slower still start without it, see [docs/Star_Alignment.md](../docs/Star_Alignment.md#limits). The camera page's arrows went from 8 to 5 arcminutes
a second, to stay below that. Files: `gb16/gb16_align.c`, `gb16_align.h`, `gb16_align_onstepx_glue.cpp`, `gb16_onstepx_glue.cpp`, `sky_camera/gb16_sky.py`.
Check: `python firmware/star_align/tests/test_stops.py`. On the real board: listen that the sound lasts 2 s, also at the second sweep.

## Event log on the web server (27 December 2026)

**Result: the web server now keeps what the telescope reported, also after the power is off, and shows it on a page with a download. Both programs compile for their
chips. Tested on a PC and, for the part that writes the flash, on an emulated ESP32. Not tested on a real board.**

- **What is kept:** every message of the mount computer (cage clamp or lock, motor driver, encoder, anvil, Sun, limits, refused go-tos, motors on), starts of either
  computer, and when the mount computer stops answering. About the last 1,900 to 2,000 records.
- **Where to see it:** "Log" in the web server's menu, behind the login. Nothing is sent by itself.
- **How it gets there:** the mount computer holds its last 16 messages as numbers (`gb16_msg.c`). The web server asks for the next one once a second with
  `:XE<number>#`, and every 10 s while nobody answers.
- **Power cuts:** a record cut off in the middle is left out, all others stay.
- **A fault that comes and goes** cannot fill the log or wear out the flash: 40 records at once, then one every 30 s. What was left out is counted.
- **Not in the log:** the park, updates, low supply voltage at the mount computer and the fine stage's time-out, because the mount computer gives no message for them. If the
  mount computer does not answer when the web server starts, the web server waits for it (as 2.11d does) and logs nothing until then.

Files: `gb16/gb16_events_sws_glue.cpp`, `gb16_msg.c`, `gb16_evlog.c`; on the mount computer `gb16_board_glue.cpp` and `gb16_link_onstepx_glue.cpp`. Install both programs
together: an older mount program does not know the question, and then only the web server's own events are kept.

`apply_gb16_sws.py` now installs everything on the Smart Web Server (login, Wi-Fi, star page, network page, event log), as `apply_gb16.py` does for OnStepX. It replaces the separate
steps in the sections above; the settings and `apply_incoder.py` come first.

Check: `python firmware/test/test_evlog.py`, all pass. On the real board: open a cage clamp, switch the power off and on, and find the message on the page; press Stop on one phone while
another reads the whole log.
