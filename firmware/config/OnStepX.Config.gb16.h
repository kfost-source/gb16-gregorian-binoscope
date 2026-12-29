// OnStepX.Config.gb16.h -- settings of OnStepX (Teensy 4.1 target; MOD1 = GB16-MCU1, industrial i.MX RT1062, D-014) for the GB-16
// controller P1, design revision M: rev J + Stage 4 patch (D-014..D-018, D-027, OI-045; dvp/stage4/electronics_firmware) + rev L
// (D-029 anvil interlock, D-030, P5-SAF-3/3b/8/15b, P4-INT-61/62; dvp/stage5/revL/elec) + rev M (D-031 slew cap 2 deg/s, D-036
// column permit, P6-DEC-6 software SPI and park 1 deg; dvp/stage6/revM/elec).  The board stays P1 rev L hardware (OI-072).
//
// Not a complete Config.h: these are the lines of OnStepX's Config.h (version 10.30b) to change, and a few to add.
// NOT YET RUN ON HARDWARE.  Values marked "first article" are to be found on the first instrument.
//
// Two kinds of line below:
//   * OnStepX options: names as read from OnStepX's Config.h on 14 December 2026 (unchanged from rev H where marked).
//   * GB16_... lines: settings of the GB-16 fork of OnStepX (code still to be written in the fork; NOT upstream options).
//     Their behaviour is specified here and in firmware/README.md "Rev J"; the fork code is firmware/gb16/ (plain C99 core,
//     gb16_core.h, host-tested by dvp/stage4/electronics_firmware/oi045_fork/tests) plus the OnStepX glue
//     firmware/gb16/gb16_onstepx_glue.cpp.  NOT YET COMPILED for the target (toolchain H-FM-1).
// GPL: this file is built into the firmware and is part of the Corresponding Source (firmware/GPL_COMPLIANCE.md).
//
// The board follows the MaxPCB4 pin map for both mount axes (driver pins, status light 23, buzzer 17, time pulse 20,
// hand controller lines 3 to 6, serial link to the ESP32 on pins 7 and 8).  Rev J (P3-ELE-6) removed the CAN port and
// the limit/home inputs: pins 9, 21, 22, 30 and 31 are now outputs (see "pins" below), so the MaxPCB4 limit and home
// senses must stay off.  Rev L (D-029): pin 2 is the docking-anvil input ANVIL_OK (board J20 pin 1, active low, see below)
// senses must stay off.
//
// Gears: altitude 110-tooth worm wheel and 24 : 72 belt = 330 : 1; azimuth 170 teeth and 24 : 72 = 510 : 1.
// Steps per degree = 200 x microsteps x ratio / 360.

// --- controller ------------------------------------------------------------------------------------------------------
// D-014 (P4-ELE-1): MOD1 is GB16-MCU1 with MIMXRT1062CVJ5B (industrial, 528 MHz maximum).  Build with the Teensyduino
// "CPU Speed" option 528 MHz (F_CPU 528000000) -- never 600 MHz on the industrial part [REF NXP IMXRT1060IEC Rev 4].
// A prototype Teensy 4.1 (DVJ6B) runs the same build.
#define PINMAP                        MaxPCB4
#define SERIAL_B_BAUD_DEFAULT        9600      // link to the ESP32 module; the Smart Web Server raises it after connecting
#define STATUS_LED                    OFF      // driven by the fork (pin 23, gb16Loop100ms), not by OnStepX: the ring of the power switch: red from rev J (EAO 82-6151.2114), off in reset
#define WEATHER               BME280_0x76      // probe on J9, OUTSIDE the box from rev J (P3-ELE-1); first article: 0x76 or 0x77
#define LIMIT_SENSE                   OFF      // rev J: no limit input any more (pin 9 drives eyepiece heater 1)
#define AXIS1_SENSE_HOME              OFF      // rev J: no home inputs (pins 21, 22 reused); absolute encoders need none
#define AXIS2_SENSE_HOME              OFF      // [HUMAN: confirm these three option names in 10.30b Config.h; not read in this session]

// --- axis 1: azimuth -------------------------------------------------------------------------------------------------
#define AXIS1_DRIVER_MODEL        TMC5160
#define AXIS1_STEPS_PER_DEGREE  72533.333      // 200 x 256 x 510 / 360: one microstep is 0.050 arcsec
#define AXIS1_REVERSE                 OFF      // first article
#define AXIS1_LIMIT_MIN              -360      // the slip ring lets the fork turn without limit (MOUNT_TYPE below)
#define AXIS1_LIMIT_MAX               360      // azimuth clutch 31 N.m from rev L (D-030, was 25): the drive slips it with a factor 5.8 at
                                               // the 2 deg/s cap of rev M (3.8 at 4 deg/s) [CALC dvp/stage6/decisions/dec1_slew drive sizing copy]
#define AXIS1_DRIVER_MICROSTEPS       256
#define AXIS1_DRIVER_MICROSTEPS_GOTO   16      // slewing at 2 deg/s (rev M cap) is 9 kHz of steps instead of 145 kHz
#define AXIS1_DRIVER_IHOLD            500      // mA
#define AXIS1_DRIVER_IRUN            1000      // mA while tracking: cool and quiet
#define AXIS1_DRIVER_IGOTO           2000      // mA while slewing: the current the drive sizing assumes
#define AXIS1_DRIVER_STATUS            ON      // driver faults over SPI

// --- axis 2: altitude ------------------------------------------------------------------------------------------------
#define AXIS2_DRIVER_MODEL        TMC5160
#define AXIS2_STEPS_PER_DEGREE  46933.333      // 200 x 256 x 330 / 360: one microstep is 0.077 arcsec
#define AXIS2_REVERSE                 OFF      // first article
#define AXIS2_LIMIT_MIN                 0      // degrees of altitude.  Rev J (P3-FW-9): mechanical hard stops at -5 and +95 deg
#define AXIS2_LIMIT_MAX                90      // (CAD, stop torque above the 35 N.m altitude clutch); these soft limits stay 5 deg inside them
                                               // rev L (D-029): the -5 deg stop is the docking anvil, fitted after docking; ANVIL_OK below
#define AXIS2_DRIVER_MICROSTEPS       256
#define AXIS2_DRIVER_MICROSTEPS_GOTO   16
#define AXIS2_DRIVER_IHOLD            500
#define AXIS2_DRIVER_IRUN            1000
#define AXIS2_DRIVER_IGOTO           2000
#define AXIS2_DRIVER_STATUS            ON

// --- mount -----------------------------------------------------------------------------------------------------------
#define MOUNT_TYPE              ALTAZM_UNL     // alt-azimuth with unlimited azimuth
#define TIME_LOCATION_SOURCE          OFF      // GPS if the module is fitted on J8 (then TIME_LOCATION_PPS_SENSE HIGH)
#define STATUS_BUZZER                  ON      // the buzzer has its own drive circuit
#define ST4_INTERFACE                  ON      // wired handset on J13 (rev M, D-033: industrial wired pendant, no radio, no battery)
#define ST4_HAND_CONTROL               ON
#define TRACK_AUTOSTART                ON
#define LIMIT_HORIZON                   0      // degrees of altitude in which go-tos are accepted; OnStepX's own values are -10 and 80
#define LIMIT_OVERHEAD                 90      // [HUMAN: they are only the values at first start; :Sh# and :So# change them]
#define SLEW_RATE_BASE_DESIRED        2.0      // deg/s; OnStepX lets the user set half to twice this, but rev M (D-031, P6-DEC-1) caps every
                                               // slew at GB16_SLEW_RATE_MAX_DEGS below (supersedes the 'no slew cap' part of D-018)
#define GB16_SLEW_RATE_MAX_DEGS       2.0      // rev M (D-031): REQ-EL-004 contact force <= 150 N at the eyepiece end (141 N) and the fork
                                               // arm (125 N) with the 31 N.m clutch [CALC] + [ASSUME] k 75 N/mm (assumption A-17); gb16SlewRateFilter (H-020 hook)
#define ALIGN_MODEL_MEMORY             ON

// --- rev J, P3-FW-3: alignment ---------------------------------------------------------------------------------------
#define GB16_ALIGN_STARS_DEFAULT        3      // the handset and the web page offer a 3-star alignment first, and prompt for the
                                               // third star before long tracking; go-to may still start after 2 (REQ-ME-004)

// --- switched outputs ------------------------------------------------------------------------------------------------
// J11 (tube): fans, secondary-mirror heaters; J16 (rev J): eyepiece heater straps; J12: accessory socket (own regulator).
// Heater wattage, rev J (P3-DET-2): M2 2 x 2 W, eyepiece 2 x 1.5 W, all at 12 V.
#define FEATURE1_PURPOSE           SWITCH      // mirror fans on/off.  The rev J fan (San Ace 9GA0812P4H001, P3-STR-31) HAS a PWM input,
                                               // but J11 carries no PWM signal wire (only the low-side FAN- return): chopping the
                                               // return of a PWM fan is not a speed control, so the fans run at full speed when on
                                               // (P4-ICD-OI-09: a FAN_PWM wire needs a J11 pin -- board decision P4-ELE-3, not made)
#define FEATURE1_NAME              "Fans"
#define FEATURE1_PIN                   24
#define FEATURE2_PURPOSE              OFF      // heater, switched by the fork: secondary mirror, left
#define FEATURE2_NAME           "M2 left"
#define FEATURE2_PIN                   25
#define FEATURE2_TEMP                 OFF      // first article: serial number of the DS18B20 on the back of the left M2 (P3-ELE-1)
#define FEATURE3_PURPOSE              OFF      // heater, switched by the fork: secondary mirror, right
#define FEATURE3_NAME          "M2 right"
#define FEATURE3_PIN                   28
#define FEATURE3_TEMP                 OFF      // first article: the DS18B20 on the right M2
#define FEATURE4_PURPOSE           SWITCH      // accessory 12 V on the M12 socket (J12, own 1 A regulator from rev J)
#define FEATURE4_NAME         "Accessory"
#define FEATURE4_PIN                   29
#define FEATURE4_TEMP                 OFF      // first article: serial number of the fine stage's RIGHT structure sensor (GB16_TEMP_CH_RIGHT), not of the accessory
// FEATURE5/6: OnStepX offers up to eight auxiliary features [HUMAN: confirm the count in 10.30b; not read in this session]
#define FEATURE5_PURPOSE              OFF      // heater, switched by the fork: rev J: eyepiece heater strap, left (J16 pin 2)
#define FEATURE5_NAME     "Eyepiece left"
#define FEATURE5_PIN                    9
#define FEATURE5_TEMP                 OFF      // no sensor on the strap: driven by GB16_EYEPIECE_* below
#define FEATURE6_PURPOSE              OFF      // heater, switched by the fork: rev J: eyepiece heater strap, right (J16 pin 4)
#define FEATURE6_NAME    "Eyepiece right"
#define FEATURE6_PIN                   22
#define FEATURE6_TEMP                 OFF

// --- rev J, P3-ELE-1: closed-loop secondary-mirror heaters (GB-16 fork; reference: controls/gb16_dew.py) --------------
// The upstream dew-heater law works on the margin to the dew point only.  The fork replaces it, for features 2 and 3, with:
//   setpoint = max(T_ambient, T_dewpoint + GB16_DEW_MARGIN_K), T from the outside BME280, M2 temperature from its DS18B20;
//   duty     = PI on (setpoint - T_M2), time-proportioned over GB16_DEW_PERIOD_S, limited to 0..1;
//   a missing or implausible sensor reading -> GB16_DEW_FAILSAFE_DUTY (heater never left fully on);
//   M2 above setpoint + GB16_DEW_OVER_K -> heater off (this is what keeps the glass within 1 K of ambient: REQ-ME-010, R6.13).
#define GB16_DEW_CLOSED_LOOP            ON
#define GB16_DEW_MARGIN_K             1.0      // K above the dew point
#define GB16_DEW_OVER_K               1.0      // K above setpoint: always off
#define GB16_DEW_PERIOD_S              10      // s, time-proportioning period (the glass time constant is minutes)
#define GB16_DEW_KP                   0.5      // duty per K   [ASSUME, tune on the prototype: TEST]
#define GB16_DEW_KI                 0.002      // duty per K.s [ASSUME, as above]
#define GB16_DEW_FAILSAFE_DUTY       0.25      // sensor lost: 0.5 W per M2 heater, above the 0.06-0.21 W need (P3-DET-1) [EST]
#define GB16_EYEPIECE_FULL_BELOW_K    1.0      // eyepiece straps (no sensor): duty 1 when T_amb - T_dew <= 1 K,
#define GB16_EYEPIECE_OFF_ABOVE_K     5.0      //   0 when >= 5 K, linear between [ASSUME, tune: TEST]
#define GB16_CHARGE_BELOW_0C          OFF      // rev M (D-033): the handset is a wired industrial pendant on J13 with no battery, so nothing
                                               // charges and the cradle contacts J14 are not used (no cradle supplied).  Rev L text kept:
                                               // kept OFF (P4-ICD-OI-11): board P1-J has no switched cradle supply (CRADLE_5V is
                                               // always on through F-PTC), so the fork cannot block charging.  Cold-charge safety of
                                               // the handset's Li-ion cell therefore rests on the handset's own charger (H-ELE-3,
                                               // [HUMAN]); if it has no cold cut-off, a high-side switch on CRADLE_5V is needed
                                               // (board option P4-ELE-4, not made: router near capacity)

// --- one-wire bus ----------------------------------------------------------------------------------------------------
#define ONE_WIRE_PIN                   10      // the temperature sensors of the tube; the pin map's default is pin 1, used here by the GPS port
// On the bus (rev J): the primary-mirror sensors, one DS18B20 on the back of each M2 (P3-ELE-1) and four on the structure
// for the fine stage (P3-TUB-3: bulkhead, front ring, left shell, right shell).  Serial numbers: first article / factory record.

// --- rev J, P3-FW-1: stall, slip and obstruction detector (GB-16 fork; reference: stall_detector.py) ----------------
// Commanded travel against encoder travel each GB16_STALL_POLL_MS; on a trip both axis drivers are disabled at once (EN),
// the buzzer sounds and a message goes to the handset/web page.  The worm is self-locking, so the axis holds with drivers off.
// From Stage 4 (D-017 decided: way B) the mount computer reads the encoders and the detector runs in the OnStepX axis task
// (firmware/gb16/gb16_stall.c).  D-015 (decided b): REQ-EL-004 reads 'within 1 s or before 10 arcsec of blocked travel';
// the 10 arcsec tracking threshold below meets it at every axis rate (host test test_stall_d015).
#define GB16_STALL_DETECT               ON
#define GB16_STALL_POLL_MS              20
#define GB16_STALL_SLEW_ARCSEC         200      // slip summed since the motion started or last reversed
#define GB16_STALL_TRACK_ARCSEC         10      // slip over a sliding window of max(1 s, 1.5 x threshold / rate), at most 10 s
#define GB16_STALL_TRACK_WINDOW_MAX_S   10
#define GB16_STALL_BACKLASH_MASK_ARCSEC 150     // commanded travel after a reversal during which the tracking test is suspended

// --- rev J, P3-FW-7: worm backlash and periodic error (per-unit compensation hooks) ----------------------------------
// Gear specification to the supplier (R5/R8 RFQ): backlash <= 30 arcsec, periodic error <= +-10 arcsec on the sky [ASSUME targets].
// Each instrument is measured at end of line (fixture station 2: encoder reversal test and a worm-period recording) and the
// values are written to the fork's factory record in EEPROM; a reset to defaults keeps them.
#define GB16_BACKLASH_FROM_FACTORY      ON      // way A: OnStepX backlash compensation per axis loaded from the factory record
                                               // (OnStepX's own backlash setting and units to be confirmed in 10.30b source [HUMAN])
#define GB16_BACKLASH_MAX_ARCSEC        60      // a factory value above this is refused (the fixture flags the gear)
#define GB16_PE_TABLE_FROM_FACTORY      ON      // per-axis periodic-error table, 64 points over one worm turn, from the factory record
#define GB16_PE_TABLE_POINTS            64      //   applied as a rate offset in way A; in way B the encoder loop removes PE itself

// --- rev J, P3-TUB-3: fine correction stage under the right eyepiece carriage (GB-16 fork; reference: controls/gb16_finestage.py)
// Drivers DRV3 (x) and DRV4 (y): TMC5160 in its own positioning mode, written over SPI.  They share the altitude driver's SCK
// (pin 13) and SDI (pin 41) and the common SDO (pin 34); all driver SPI traffic must come from one task.  Home switches on
// the drivers' REFL inputs.  Actuator: two small steppers [ASSUME until the CAD workstream's choice is reconciled].
#define GB16_FINE_STAGE                 ON
#define GB16_FS_X_CS_PIN                30
#define GB16_FS_Y_CS_PIN                31
#define GB16_FS_EN_PIN                  21      // both fine-stage drivers; high (disabled) in reset
#define GB16_FS_SCK_PIN                 13      // shared with axis 2
#define GB16_FS_SDI_PIN                 41      // shared with axis 2
#define GB16_FS_SDO_PIN                 34      // shared by all four drivers
#define GB16_FS_IRUN_MA                500      // Stage 4 (P4-ICD-OI-08): 0.5 A r.m.s. per phase, the CAD actuator value; board +24 V
                                               // allocation 0.25 A per driver [CALC, 10 ohm a phase ASSUME].  Still [HUMAN H-018:
                                               // the chosen actuator's rated current]; hold current 0: the stage holds unpowered
#define GB16_FS_IHOLD_MA                 0      // rev L (P4-INT-62): IHOLD field 0 written with IRUN (gb16_tmc_ihold_irun); the stage current is
                                               // zero between moves because the drivers are disabled (EN high, P5-SAF-15b below)
#define GB16_FS_IDLE_DISABLE            ON      // rev L (P5-SAF-15b, R10.2): GB16_FS_EN_PIN low only while a move is in progress
                                               // (gb16_fs_en_level: enabled at the XTARGET write, off at 'position reached' or after 3 s)
#define GB16_FS_X_USTEP_PER_UM        0.0      // [HUMAN: actuator lead and gearing]; 0 keeps the stage disabled until set
#define GB16_FS_Y_USTEP_PER_UM        0.0
#define GB16_FS_X_STROKE_UM            250      // +- soft limits from home-centred zero (stage stroke >= +-0.25 / +-0.15 mm)
#define GB16_FS_Y_STROKE_UM            150
#define GB16_FS_X_DEADBAND_UM         0.36      // half the 0.73 um resolution that gives 0.25 arcmin in H [CALC c3_actuator]
#define GB16_FS_Y_DEADBAND_UM         0.95      // half the 1.9 um for V
#define GB16_FS_UPDATE_S                10      // table evaluated every 10 s; the stage moves only beyond the dead band
#define GB16_FS_MOVE_WHILE_SLEWING     OFF      // hold during go-to; correct on arrival
// Correction table: x and y in units of 0.1 um, over altitude 0..90 deg in 10 deg steps (10 nodes) and structure temperature
// -10..+30 C in 5 C steps (9 nodes); bilinear interpolation, clamped at the edges.  Structure temperature = mean of the four
// structure DS18B20; GB16_FS_GRAD_* add a linear term in (T_right_shell - T_left_shell), 0 until the calibration shows it is needed.
// The table is written per unit by the factory calibration (procedure: firmware/README.md "Rev J", fine stage) and stored in
// the factory record.  A user trim (one offset per axis, set while observing a star with both eyes) is stored separately.
#define GB16_FS_ALT_NODES               10
#define GB16_FS_T_NODES                  9
#define GB16_FS_T_MIN_C                -10
#define GB16_FS_T_STEP_C                 5
#define GB16_FS_GRAD_X_UM_PER_K        0.0      // rev J name kept: x stage per K of T_X (right - left shell)
#define GB16_FS_GRAD_Y_UM_PER_K        0.0      // y stage per K of T_X
// Stage 4 (D-027): the factory record holds a 2 x 3 matrix of gradient terms (stage x, y) x (T_X right-left, T_Y top-bottom,
// T_Z front-back per m); the rev J defaults above are its T_X column.  T_Y needs two more DS18B20 (top and bottom of the
// shell) on the one-wire bus (P4-FW-3); T_Z uses front ring - bulkhead.
#define GB16_FS_GRAD_SOURCES             3
// D-027 calibration acceptance (firmware/gb16/gb16_misc.c gb16_cal_accept, run by the fixture after the calibration):
// residual fraction of each thermal-gradient term <= T_X 0.40, T_Y 0.40, T_Z 0.24; gravity, mismatch, soak <= 0.10.
#define GB16_CAL_ACCEPT_TX            0.40
#define GB16_CAL_ACCEPT_TY            0.40
#define GB16_CAL_ACCEPT_TZ            0.24
#define GB16_CAL_ACCEPT_OTHER         0.10

// --- Stage 4, D-017 (P3-FW-2, decided): encoder-closed tracking loop (way B) ------------------------------------------------
// The board's encoder links are moved to the mount computer (P4-FW-1: the 0R links to the Teensy pins fitted, the ESP32 links
// not fitted).  The motors stay TMC5160 step/direction (NOT the upstream SERVO_TMC5160 model: the worm backlash would sit
// inside a fast motor servo); the fork reads the IncOder axis encoders over BiSS-C at 100 Hz and adds a slow rate offset to
// OnStepX's tracking rate (firmware/gb16/gb16_trackloop.c; design dvp/stage4/electronics_firmware/d017_trackloop):
//   PI on the rate, Ts 0.1 s (10 reads averaged), crossover 0.30 rad/s, phase margin 69 deg, gain margin 31 dB [SIM/CALC];
//   clamp +-30 arcsec/s (soft start 5 arcsec/s for 30 s); falls back to open loop (way A behaviour, PE table and backlash
//   compensation kept) after 5 bad reads, |error| > 300 arcsec for 2 s, or a stall trip; re-engages after 5 s of good reads.
#define GB16_TRACK_LOOP                 ON
#define GB16_TL_PERIOD_MS              100
#define GB16_TL_READ_MS                 10
#define GB16_TL_KP                0.284605      // 1/s
#define GB16_TL_KI                0.0284605     // 1/s^2
#define GB16_TL_U_MAX_ARCSEC_S          30
#define AXIS1_ENCODER                  OFF      // OnStepX makes no encoder object for a TMC5160 step/direction axis; the fork reads the
#define AXIS2_ENCODER                  OFF      // IncOders itself (gb16_hw.c, gb16_board_glue.cpp), for the loop, the stall detector and every go-to
#define AXIS1_ENCODER_A_PIN             26      // MA (clock); with AXIS1_ENCODER OFF only the fork uses these two
#define AXIS1_ENCODER_B_PIN             27      // SLO (data)
#define GB16_AZ_ENC_MA_PIN     AXIS1_ENCODER_A_PIN
#define GB16_AZ_ENC_SLO_PIN    AXIS1_ENCODER_B_PIN
#define AXIS2_ENCODER_A_PIN             32      // MA (clock); with AXIS2_ENCODER OFF only the fork uses these two
#define AXIS2_ENCODER_B_PIN             12      // SLO (data)
#define GB16_ALT_ENC_MA_PIN     AXIS2_ENCODER_A_PIN
#define GB16_ALT_ENC_SLO_PIN    AXIS2_ENCODER_B_PIN
                                               // Never set AXISn_COUNTS_PER_DEGREE here: OnStepX takes it for the MOTOR's steps per degree
                                               // (found in the cloud build, 26 December 2026: a 1 degree go-to would have moved 0.16 / 0.25 degree)
#define GB16_AZ_ENC_ZERO_DEG          0.0      // first article: added to the reading so that azimuth is counted from true north, eastward,
#define GB16_ALT_ENC_ZERO_DEG         0.0      // and altitude from level.  A factory record in the controller goes before these four lines
#define GB16_AZ_ENC_DIR                 1      // first article: 1 or -1; a positive motor command must make the angle rise
#define GB16_ALT_ENC_DIR                1

// --- 26 December 2026: pins and channels the motor interface uses itself (gb16_board_glue.cpp; netlist of board P1) --------------------
#define GB16_AZ_EN_PIN                 33      // through the OR gates of the safety loop; high = driver off
#define GB16_AZ_CS_PIN                 35
#define GB16_AZ_SCK_PIN                36
#define GB16_AZ_SDI_PIN                37
#define GB16_ALT_EN_PIN                40
#define GB16_ALT_CS_PIN                14
#define GB16_ALT_SCK_PIN               13
#define GB16_ALT_SDI_PIN               41
#define GB16_BUZZER_PIN                17
#define GB16_HEATER_M2_LEFT_PIN        25      // the four heaters are switched by the fork, not by OnStepX's features (their PURPOSE is OFF)
#define GB16_HEATER_M2_RIGHT_PIN       28
#define GB16_HEATER_EYE_LEFT_PIN        9
#define GB16_HEATER_EYE_RIGHT_PIN      22
#define DS1820_DEVICES_PRESENT             // OnStepX leaves out its DS18B20 code when no FEATUREn_PURPOSE is DEW_HEATER, as here: without this line no sensor is read
#define GB16_TEMP_CH_M2_LEFT            2      // n = the DS18B20 whose serial number stands in FEATUREn_TEMP; first article: enter the numbers
#define GB16_TEMP_CH_M2_RIGHT           3
#define GB16_TEMP_CH_BULKHEAD           5      // structure sensors of the fine stage
#define GB16_TEMP_CH_FRONT              6
#define GB16_TEMP_CH_LEFT               7
#define GB16_TEMP_CH_RIGHT              4      // not 8: OnStepX 10.30b answers for sensors 1 to 7 only.  Feature 4 is a plain switch and needs no sensor of its own
#define GB16_TEMP_CH_TOP                0      // 0 = not fitted (only sensor 1 is still free, so not both top and bottom)
#define GB16_TEMP_CH_BOTTOM             0
#define GB16_TEMP_FRONT_TO_BACK_M     0.0      // first article: metres between front ring and bulkhead sensors; 0 = front-to-back term not used

// --- rev L (Stage 5): safety functions of the fork (firmware/gb16/gb16_safety.c, gb16_sun.c; host tests dvp/stage5/revL/elec/fw_tests)
// D-029 docking-anvil interlock: microswitch Sw_AnvilPresent on the right fork-arm anvil seat closes to GND when the -5 deg
// anvil is fitted.  While ANVIL_OK is not asserted the altitude axis does not move (go-to, park, tracking and handset rates in
// altitude are held at 0; azimuth is not affected) and the handset/web page show "Right arm not seated: altitude locked".
#define GB16_ANVIL_INTERLOCK            ON
#define GB16_ANVIL_PIN                   2      // board J20 pin 1 (pull-up 10k on the board); low = anvil fitted
#define GB16_ANVIL_DEBOUNCE_MS          50      // 5 equal reads 10 ms apart; starts 'not fitted' at power-up (fail-safe)
// Safety loop (26 December 2026, board change 2): 12 V through one normally-closed switch at each cage clamp and tube latch and one on the
// red altitude lock, back on J20 pin 3.  Loop open = the board switches both mount drivers off by itself (OR gates in the enable lines);
// the program also stops, keeps the motors off until Resume, and sounds the buzzer without end if the tube is not level.
#define GB16_SAFETY_LOOP                ON
#define GB16_LOOP_PIN                   11      // board net LOOP_OPEN: low = loop closed, high = open (10k pull-up on the board)
// P5-SAF-3 (R10.3, REQ-SA-001): Sun exclusion
#define GB16_SUN_EXCLUSION              ON      // refuse go-to within 15 deg of the Sun (target and path),
                                               // stop motion within 15 deg while tracking/guiding; override only by the per-power-cycle
                                               // "both apertures have full-aperture ISO 12312-2 filters" confirmation (never stored).
                                               // Coordinates are compared at the equinox of date (JNow): J2000 input is precessed first.
                                               // No valid date/time/site: every go-to is refused (hand-controller rates still work).
// P5-SAF-8 (hazard H27): a slew started from a command channel (Wi-Fi app, web page, USB/serial computer) starts after a 2 s
// buzzer; the wired handset's buttons move at once.  A stop during the 2 s cancels the slew.
#define GB16_REMOTE_SLEW_WARN_MS      2000
// P5-ENV-5 / P5-SAF-3b park position (INTERFACE_revL.md item 2; rev M INTERFACE_revM.md item 2): altitude 1 deg (just above the
// horizon; rev L 0 deg), azimuth toward the celestial pole
// (true north at a northern site, south at a southern one): the tube front faces away from the midday Sun.  The fork writes it
// as OnStepX's park position at the first start and after a reset to defaults [H-020: OnStepX park storage].  The park slew
// passes the Sun path check.  Manual: parked just above the horizon (1 deg), covers on, tie-downs fitted when unattended.
#define GB16_PARK_ALT_DEG              1.0      // rev M (P6-DEC-6, OI-073): 1 deg above AXIS2_LIMIT_MIN 0 (was 0.0, on the limit)
#define GB16_COLUMN_INHIBIT_PIN         -1      // rev M (P6-DEC-2, D-036): column permit output; -1 = not fitted (board P1 rev L has no free
                                               // routed pin: next board spin, OI-072 [HUMAN pin choice]); the load-priority switch still works
#define GB16_PARK_AZ_POLE               ON
// P4-INT-61 (R7.6): the red ring of the power switch is seen from the left eyepiece at the zenith.  By night (Sun below -6 deg,
// or no valid time) it runs at the night level: default the lowest step (12/4095 of full); the user may set 0 = off.
#define GB16_RING_DAY_LEVEL              4
#define GB16_RING_NIGHT_LEVEL            1      // 0 = off allowed; luminance <= 0.1 cd/m2 at the eyepiece [TEST]

// --- star alignment (firmware/star_align) -------------------------------------------------------------------------------------------------
#define GB16_STAR_ALIGN                 ON
