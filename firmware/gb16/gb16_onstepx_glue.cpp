// gb16_onstepx_glue.cpp -- binds the GB-16 core (gb16_core.h, plain C) to OnStepX 10.30b on the mount computer (MOD1).
// Everything it needs from the board and from OnStepX is declared in gb16_board.h and written in gb16_board_glue.cpp and gb16_osx_port.cpp;
// firmware/apply_gb16.py puts the calls into OnStepX.  Run on a PC in star_align/tests/host/host.cpp and test/host_motor; not yet on the
// telescope's own hardware (H-FM-1).  "H-020" marks what was to be checked against OnStepX's source, done on 26 December 2026.
//
// GPL-3.0, part of the Corresponding Source of the GB-16 OnStepX fork.

#include "gb16_board.h"

#if GB16_TRACK_LOOP == ON || GB16_STALL_DETECT == ON || GB16_FINE_STAGE == ON || GB16_DEW_CLOSED_LOOP == ON || GB16_ANVIL_INTERLOCK == ON || GB16_SUN_EXCLUSION == ON || GB16_SAFETY_LOOP == ON

static gb16_trackloop_t tl[2];
static gb16_stallpoll_t st[2];                           // after rev M: keeps the last readings itself (gb16_stall.c, end)
static gb16_turn_t turn[2];                             // after rev M: axis angles that run on past 360 deg
static const char *offWhy = 0;                          // why, if it was a driver; 0 = something was in the way
static bool motorsOff = false;                         // after a stall stop, until gb16ResumeRequest
static double encNow[2];                               // latest good reading, arcsec, continuous
static gb16_fs_t fs;
static gb16_dew_t dew[2];
static int32_t ledLevel = GB16_RING_NIGHT_LEVEL, ledPattern = GB16_LED_PAT_OK;
// rev L (dvp/stage5/revL/elec): D-029 anvil interlock, P5-SAF-3 Sun, P5-SAF-8 warning, P4-INT-61 ring, P5-SAF-15b fine-stage EN
// rev M (dvp/stage6/revM/elec): D-031 slew cap (gb16SlewRateFilter), D-036 column permit (gb16Warn10ms), P6-DEC-6 software SPI
static gb16_anvil_t anvil;
static gb16_loop_t loop_;                               // safety loop: cage clamps + red altitude lock (board: LOOP_OPEN, OR gates in both enable lines)
static bool loopAlarm = false;
static gb16_slewwarn_t slewWarn;
static int sunFilterConfirmed = 0;                     // set only by the twice-warning handset/web dialog; never stored (P5-SAF-3)
static int32_t ringDayLevel = GB16_RING_DAY_LEVEL, ringNightLevel = GB16_RING_NIGHT_LEVEL;   // user settings (NV, H-020)
static struct { bool pending; bool isPark; double ra, dec, alt, az; } gotoHeld = {false, false, 0, 0, 0, 0};

// ---- hardware access ------------------------------------------------------------------------------------------------
// rev M (P6-DEC-6, OI-073): software SPI.  The hardware SPI object claimed pins 11/12/13, but the fine-stage SDI is pin 41 and
// pin 12 is the altitude encoder's SLO input (AXIS2_ENCODER_B_PIN 12).  The datagram is now bit-banged on SCK 13 / SDI 41 /
// SDO 34 (gb16_swspi_tmc_write, host-tested in dvp/stage6/revM/elec/fw_tests), as OnStepX drives its own TMC drivers.
extern "C" void gb16_hal_pin_write(int32_t pin, int32_t level) { digitalWriteFast((uint8_t)pin, level ? HIGH : LOW); }
extern "C" int32_t gb16_hal_pin_read(int32_t pin) { return digitalReadFast((uint8_t)pin) ? 1 : 0; }
extern "C" void gb16_hal_spi_delay(void) { delayNanoseconds(250); }   // SCK <= 2 MHz [HUMAN H-4: TMC5160 SCK timing]
extern "C" void gb16_hal_tmc_write(int32_t drv, int32_t reg, int32_t value) {
  // DRV3 CS pin 30, DRV4 CS pin 31; SCK 13 / SDI 41 shared with DRV2 and SDO 34 shared by all four: this is called only
  // from the same task that services the axis drivers (board note), never from an interrupt [H-020: OnStepX tasks are
  // cooperative, so a datagram of DRV2 and one of DRV3/4 cannot interleave].
  const int cs = (drv == 3) ? GB16_FS_X_CS_PIN : GB16_FS_Y_CS_PIN;
  (void)gb16_swspi_tmc_write(cs, GB16_FS_SCK_PIN, GB16_FS_SDI_PIN, GB16_FS_SDO_PIN, reg, value);   // status byte: driver faults (H-4)
}

// gb16ReadAxisEncoder may return 0..360 or a continuous angle: everything reads the axes through gb16AxisAngle, which makes the angle
// continuous.  After rev M: before, a jump from 360 to 0 stopped the motors.
bool gb16AxisAngle(int axis, double *degrees) {
  double deg;
  if (!gb16ReadAxisEncoder(axis, &deg) || !isfinite(deg)) return false;
  if (axis == 2 && deg > 180.0) deg -= 360.0;           // altitude a little below the horizon reads 359.x
  *degrees = gb16_turn_unwrap(&turn[axis - 1], deg);
  encNow[axis - 1] = *degrees * 3600.0;
  return true;
}
static bool readEncoder(int axis, float *arcsec) {
  double deg;
  if (!gb16AxisAngle(axis, &deg)) return false;
  *arcsec = (float)(deg * 3600.0);
  return true;
}

// every stop goes through here.  After rev M: the tracking loop forgets the trim it had learned; before, it went on turning a stopped axis by
// up to some 0.5 arcsec/s.  With tracking off gb16AxisTargetEncoderArcsec must return the axis' present reading (H-020).
void gb16StopAll() {
  gb16StopGotoAndTracking();
  for (int a = 0; a < 2; a++) { gb16_tl_init(&tl[a], GB16_TRACK_LOOP == ON); gb16AxisSetRateOffset(a + 1, 0.0f); }
}

// ---- tasks ------------------------------------------------------------------------------------------------------------
static void gb16Read10ms() {                           // 100 Hz: encoder reads for the tracking loop
  for (int a = 0; a < 2; a++) {
    float v;
    bool ok = readEncoder(a + 1, &v);
    gb16_tl_read(&tl[a], ok ? v : 0.0f, ok ? 1 : 0);
  }
}

#if GB16_STAR_ALIGN == ON
bool gb16AlignMoving();                                // gb16_align_onstepx_glue.cpp: a sweep or offset of the alignment page is running
bool gb16AlignWarning();                               // the same: the 2 s before a sweep
#else
static bool gb16AlignMoving() { return false; }
static bool gb16AlignWarning() { return false; }
#endif

extern "C" void gb16StopRequest();
static void gb16Stall20ms() {                          // 50 Hz: stall / slip detector (D-015)
  for (int a = 0; a < 2; a++) {
    float enc, cmd = gb16AxisCommandedArcsec(a + 1);   // H-020: OnStepX axis position from its step count
    bool slewing = gb16MountIsSlewing();               // H-020: must be true for every move faster than tracking, the handset's too
    if (!readEncoder(a + 1, &enc)) {
      if (gb16_sp_missed(&st[a], (slewing || gb16AlignMoving()) ? 1 : 0)) {   // after rev M: before, the move went on unwatched
        gb16StopAll();                     // brakes; the drivers stay on
        gb16Buzz(); gb16Report("Axis encoder not answering: stopped");
      }
      continue;
    }
    if (motorsOff || loop_.off) { gb16_sp_init(&st[a]); st[a].d.tripped = 1; continue; }   // nothing is driven: a push by hand is no fault
    if (gb16_sp_poll(&st[a], cmd, enc, slewing ? 1 : 0)) {
      gb16DisableBothMountDrivers();                   // EN high on DRV1 and DRV2 at once (H-020: axis1.enable(false) ...)
      gb16StopAll();
      motorsOff = true; offWhy = 0; gb16Buzz(); ledPattern = GB16_LED_PAT_FAULT;
      gb16Report("obstruction: drivers off");
    }
  }
}

// a motor driver that is not as it should be (gb16_board_glue.cpp): the same as after an obstruction, off until Resume
void gb16DriverFaultStop(const char *why) {
  gb16DisableBothMountDrivers(); gb16StopRequest(); gb16StopAll();
  motorsOff = true; offWhy = why; gb16Buzz(); ledPattern = GB16_LED_PAT_FAULT; gb16Report(why);
}

static void gb16Loop100ms() {                          // 10 Hz: tracking correction (D-017)
  bool slewing = gb16MountIsSlewing();
  bool open = false;
  for (int a = 0; a < 2; a++) {
    float target = (float)gb16_turn_nearest(gb16AxisTargetEncoderArcsec(a + 1), encNow[a]);   // H-020: pointing-model target of the axis in encoder coordinates, any turn
    float u = gb16_tl_step(&tl[a], target, st[a].d.tripped, slewing ? 1 : 0);
    gb16AxisSetRateOffset(a + 1, u);                   // H-020: added to the axis tracking rate, arcsec/s of axis
    if (tl[a].state == GB16_TL_OPEN && !slewing) open = true;
  }
  if (ledPattern != GB16_LED_PAT_FAULT) ledPattern = open ? GB16_LED_PAT_OPENLOOP : GB16_LED_PAT_OK;
  analogWrite(23, GB16_LED_PWM_MAX - gb16_led_pwm(ledLevel, ledPattern, millis() / 1000.0f));  // STATUS_N active low
}

static void gb16Slow10s() {                            // 0.1 Hz: dew heaters and fine stage
  float tAmb, rh, tM2[2], gx, gy, gz, tStruct;
  bool wOk = gb16Weather(&tAmb, &rh);                  // H-020: OnStepX weather (outside BME280)
  float tDew = gb16_dew_point(tAmb, rh);
  for (int k = 0; k < 2; k++) {
    bool ok = gb16OneWire(k == 0 ? GB16_OW_M2_LEFT : GB16_OW_M2_RIGHT, &tM2[k]);
    float d = wOk ? gb16_dew_duty(&dew[k], tAmb, tDew, tM2[k], ok ? 1 : 0, GB16_DEW_PERIOD_S) : GB16_DEW_FAILSAFE_DUTY;
    gb16SetHeaterDuty(k == 0 ? 2 : 3, d);              // features 2/3, time-proportioned by gb16_time_prop_on
  }
  float e = wOk ? gb16_eyepiece_duty(tAmb, tDew) : 1.0f;
  gb16SetHeaterDuty(5, e); gb16SetHeaterDuty(6, e);
  if (gb16StructureTemps(&tStruct, &gx, &gy, &gz)) {  // mean of the structure DS18B20; T_X, T_Y, T_Z gradients
    if (fs.enabled || (fs.ustep_per_um[0] > 0.0f && fs.ustep_per_um[1] > 0.0f)) digitalWrite(GB16_FS_EN_PIN, LOW);   // powered for the XTARGET write
    int32_t moved = gb16_fs_update(&fs, gb16AltitudeDeg(), tStruct, gx, gy, gz, gb16MountIsSlewing() ? 1 : 0);
    digitalWrite(GB16_FS_EN_PIN, gb16_fs_en_level(&fs, moved, 0, 0.0f) ? HIGH : LOW);       // rev L P5-SAF-15b: off again unless moving
  }
}

// ---- rev L: D-029 docking-anvil interlock ---------------------------------------------------------------------------
static void gb16Anvil10ms() {                          // 100 Hz poll of ANVIL_OK (Teensy pin 2, active low)
  if (gb16_anvil_poll(&anvil, digitalRead(GB16_ANVIL_PIN) == LOW ? 0 : 1) && !anvil.ok) {
    gb16StopAxis2();                                   // H-020: stop the altitude axis only (tracking in azimuth may go on)
    gb16CancelGotoIfAltitude();                        // H-020: a go-to in progress that moves altitude is aborted
    gb16Buzz();
    gb16Report("Right arm not seated: altitude locked");
  }
}
// ---- safety loop: any cage clamp open or gone, red altitude lock pushed in, a broken wire or a pulled plug -------------
// The board has already switched both drivers off when this runs (OR gates, no software in between).  The worms hold the tube then.
static void gb16Loop10ms() {                           // 100 Hz poll of LOOP_OPEN (Teensy pin 11, high = open)
  int32_t ev = gb16_loop_poll(&loop_, digitalRead(GB16_LOOP_PIN) == LOW ? 0 : 1);
  if (loop_.off) gb16DisableBothMountDrivers();        // held off by the program too, also after the loop has closed again
  if (ev == GB16_LOOP_OPENED) {
    gb16StopRequest(); gb16StopAll(); gb16Buzz(); ledPattern = GB16_LED_PAT_FAULT;
    gb16Report("Cage clamp open or red lock in: motors off");
  } else if (ev == GB16_LOOP_CLOSED) {
    gb16Report("Clamps closed, lock out: press Resume");
  } else if (ev == GB16_LOOP_READY && !motorsOff) {
    for (int k = 0; k < 2; k++) gb16_sp_init(&st[k]);  // before: the "tripped" mark set while the loop was off stayed, and the tracking correction never came on
    gb16EnableBothMountDrivers();
  }
  double alt = 0;
  bool known = loop_.ok || gb16AxisAngle(2, &alt);
  bool a = gb16_loop_alarm(&loop_, known ? 1 : 0, alt) != 0;
  if (a && !loopAlarm) gb16Report("CAGE LOOSE: close the clamps, do not lift it off");
  loopAlarm = a;
}
// called by the fork's altitude rate path (H-020: Axis2 tracking/guide/handset rate setter) before a rate is applied
extern "C" float gb16Axis2RateFilter(float rate) { return gb16_anvil_alt_rate(&anvil, rate); }
// rev M (P6-DEC-1, D-031): called by the fork wherever a slew rate is set (H-020: OnStepX goto-rate setter, :SX93 rate steps,
// handset, LX200 :RA/:RE, Alpaca MoveAxis) so that no slew exceeds GB16_SLEW_RATE_MAX_DEGS (2 deg/s) on either axis.
// FALLBACK if OnStepX 10.30b has no single point to call it from (H-020, OI-P6-DEC-4): SLEW_RATE_BASE_DESIRED 1.0 in the config,
// so the user's range (half to twice the base) ends at 2.0 deg/s; the default slew then is 1 deg/s (default go-to times double).
extern "C" double gb16SlewRateFilter(double degs) { return gb16_slew_rate_limit(degs); }

// ---- after rev M: motors on again after a stall stop -------------------------------------------------------------------
// Only by a deliberate press (Resume on a page; H-020: also a handset key if there is one free), after the user has looked at the telescope.
// Nothing moves: the axes stand still until the next go-to.  0 = on; 1 = an encoder does not answer, 2 = the safety loop is open: motors stay off.
bool gb16MotorsOff() { return motorsOff || loop_.off; }
const char *gb16MotorsOffWhy() {
  if (loop_.off && !loop_.ok) return "a cage clamp is open or the red lock is in";
  return loop_.off ? "a cage clamp or the red lock was open; press Resume" : (offWhy ? offWhy : "something was in the way");
}
extern "C" void gb16StopRequest();
extern "C" int gb16ResumeRequest() {
  double d;
  if (!motorsOff && !loop_.off) return 0;
  if (!loop_.ok) { gb16Report("Cage clamp open or red lock in: motors stay off"); return 2; }
  if (!gb16AxisAngle(1, &d) || !gb16AxisAngle(2, &d)) { gb16Report("Axis encoder not answering: motors stay off"); return 1; }
  gb16StopRequest(); gb16StopAll();        // whatever was asked for meanwhile is dropped
  for (int a = 0; a < 2; a++) { gb16_sp_init(&st[a]); gb16_tl_init(&tl[a], GB16_TRACK_LOOP == ON); }
  (void)gb16_loop_resume(&loop_); motorsOff = false; offWhy = 0; ledPattern = GB16_LED_PAT_OK;
  gb16EnableBothMountDrivers(); gb16Report("Motors on");
  return 0;
}

// ---- rev L: go-to / park entry point (H-020: OnStepX go-to request, LX200 :MS# / :hP# / Alpaca SlewTo..., before acceptance)
// source: GB16_SRC_HANDSET for the wired handset's buttons, GB16_SRC_REMOTE for any command channel (Wi-Fi, web, USB/serial;
// the Wi-Fi Smart Hand Controller arrives on a command channel too, so it gets the warning: safe side [H-020]).
// Returns 0 when accepted (started now or after the warning), else a refusal shown to the user.
extern "C" int gb16GotoRequest(double ra, double dec, int coordsJ2000, int isPark, int source) {
  if (loop_.off) { gb16Buzz(); gb16Report(loop_.ok ? "Motors off after the safety loop opened: press Resume" : "Cage clamp open or red lock in: motors off"); return 5; }
  if (motorsOff) { gb16Buzz(); gb16Report(offWhy ? "Motors off after a driver fault: press Resume" : "Motors off after an obstruction: press Resume"); return 3; }
  if (st[0].missed >= GB16_ST_MISSED_MAX || st[1].missed >= GB16_ST_MISSED_MAX) { gb16Buzz(); gb16Report("Axis encoder not answering: go-to refused"); return 4; }
  if (!isPark && !gb16TimeValid()) { gb16Buzz(); gb16Report("No date/time/site: go-to refused"); return 1; }   // also with the Sun filters confirmed: where the target is, is not known
  double alt0 = gb16AltitudeDeg(), az0 = gb16AzimuthDeg(), alt1, az1;
  int ok;
  if (isPark) {
    gb16_park_altaz(gb16Latitude(), &alt1, &az1);
    ok = gb16TimeValid() ? gb16_sun_path_altaz(gb16JulianDateUT(), gb16Latitude(), gb16LongitudeEast(), alt0, az0, alt1, az1, sunFilterConfirmed)
                         : (sunFilterConfirmed ? 1 : GB16_SUN_REFUSE_NOTIME);
  } else {
    ok = gb16_sun_goto_gate(gb16TimeValid() ? 1 : 0, coordsJ2000, gb16JulianDateUT(), gb16Latitude(), gb16LongitudeEast(), ra, dec, alt0, az0,
                            sunFilterConfirmed);
    gb16TargetAltAz(ra, dec, coordsJ2000, &alt1, &az1);   // H-020: target alt/az now (for the anvil rule)
  }
  if (ok != 1) {
    gb16Buzz();
    gb16Report(ok == GB16_SUN_REFUSE_NOTIME ? "No date/time/site: go-to refused" : (ok == 0 ? "Too close to the Sun (target)" : "Too close to the Sun (path)"));
    return 1;                                          // H-020: LX200 'below horizon / limits' class error code
  }
  if (!isPark && (alt1 < AXIS2_LIMIT_MIN || alt1 > AXIS2_LIMIT_MAX)) { gb16Buzz(); gb16Report("Below the horizon: go-to refused"); return 6; }
  if (!isPark && coordsJ2000) gb16_precess_j2000_to_date(gb16JulianDateUT(), &ra, &dec);   // before: checked at the right place, then driven to the J2000 one, 0.4 deg off
  if (!gb16_anvil_goto_allowed(&anvil, alt0, alt1)) { gb16Buzz(); gb16Report("Right arm not seated: altitude locked"); return 2; }
  gotoHeld = {true, isPark != 0, ra, dec, alt1, az1};
  gb16_sw_request(&slewWarn, source);                  // handset: GO at once; remote: 2 s warning first (P5-SAF-8)
  return 0;
}
extern "C" void gb16StopRequest() { gb16_sw_cancel(&slewWarn); gotoHeld.pending = false; }   // H-020: :Q# / Abort hook

static void gb16Warn10ms() {                           // buzzer during the warning, then start the held go-to
  gb16BuzzerOn(gb16_sw_tick(&slewWarn, 10) != 0 || gb16AlignWarning() || loopAlarm);      // H-020: buzzer pin 17 on/off (STATUS_BUZZER)
#if GB16_COLUMN_INHIBIT_PIN >= 0                       // rev M (P6-DEC-2, D-036): column only while no slew is running or pending
  digitalWrite(GB16_COLUMN_INHIBIT_PIN, gb16_column_permit((gb16MountIsSlewing() || gb16AlignMoving()) ? 1 : 0, (gotoHeld.pending || slewWarn.state != GB16_SW_IDLE || gb16AlignWarning()) ? 1 : 0) ? LOW : HIGH);
#endif
  if (gb16_sw_take_start(&slewWarn) && gotoHeld.pending) {
    gotoHeld.pending = false;
    if (gotoHeld.isPark) gb16StartPark(); else gb16StartGoto(gotoHeld.ra, gotoHeld.dec);   // H-020: OnStepX goTo / park
  }
}

static void gb16Sun1s() {                              // 1 Hz: Sun stop while tracking/moving (P5-SAF-3) and ring level (P4-INT-61)
  bool tv = gb16TimeValid();
  double jd = gb16JulianDateUT(), lat = gb16Latitude(), lon = gb16LongitudeEast();
  if (tv && gb16_sun_track_check(jd, lat, lon, gb16AltitudeDeg(), gb16AzimuthDeg(), sunFilterConfirmed)) {
    gb16StopAll(); gb16Buzz(); gb16Report("Sun within 15 deg: stopped");
  }
  ledLevel = gb16_ring_level(ringDayLevel, ringNightLevel, tv ? 1 : 0, tv ? gb16_sun_alt_deg(jd, lat, lon) : 0.0);
}

static void gb16FsEn100ms() {                          // P5-SAF-15b: fine-stage drivers off once the move is done
  bool reached = gb16FsPositionReached();              // H-4/H-020: RAMP_STAT position_reached of DRV3 and DRV4
  digitalWrite(GB16_FS_EN_PIN, gb16_fs_en_level(&fs, 0, reached ? 1 : 0, 0.1f) ? HIGH : LOW);
}

void gb16Init() {
  for (int a = 0; a < 2; a++) { gb16_tl_init(&tl[a], GB16_TRACK_LOOP == ON); gb16_sp_init(&st[a]); gb16_turn_init(&turn[a]); encNow[a] = 0; gb16_dew_init(&dew[a]); }
  gb16_fs_init(&fs);
  fs.ustep_per_um[0] = GB16_FS_X_USTEP_PER_UM;         // 0.0 until the actuator is chosen: gb16_fs_update never moves
  fs.ustep_per_um[1] = GB16_FS_Y_USTEP_PER_UM;
  gb16LoadFactoryRecord(&fs);                          // table, gradient matrix, trim; backlash and PE table (P3-FW-7)
  pinMode(GB16_FS_EN_PIN, OUTPUT); digitalWrite(GB16_FS_EN_PIN, HIGH);    // rev L: fine-stage drivers off until a move
  // rev M (P6-DEC-6): software-SPI pins (the hardware SPI object is not started: pins 11/12 stay with their owners; 12 = altitude encoder SLO)
  pinMode(GB16_FS_X_CS_PIN, OUTPUT); digitalWrite(GB16_FS_X_CS_PIN, HIGH);
  pinMode(GB16_FS_Y_CS_PIN, OUTPUT); digitalWrite(GB16_FS_Y_CS_PIN, HIGH);
  pinMode(GB16_FS_SCK_PIN, OUTPUT); digitalWrite(GB16_FS_SCK_PIN, HIGH);  // mode 3 idle level
  pinMode(GB16_FS_SDI_PIN, OUTPUT); pinMode(GB16_FS_SDO_PIN, INPUT);
#if GB16_COLUMN_INHIBIT_PIN >= 0
  pinMode(GB16_COLUMN_INHIBIT_PIN, OUTPUT); digitalWrite(GB16_COLUMN_INHIBIT_PIN, HIGH);   // rev M (P6-DEC-2): inhibited until the first 10 ms tick
#endif
  for (int d = 3; d <= 4; d++)                         // rev L P4-INT-62: IRUN 500 mA, IHOLD 0, IHOLDDELAY 6 [HUMAN H-4: register map]
    gb16_hal_tmc_write(d, GB16_TMC_IHOLD_IRUN, gb16_tmc_ihold_irun(GB16_FS_IRUN_MA, GB16_FS_IHOLD_MA, GB16_FS_RSENSE_OHM, 6));
  pinMode(GB16_ANVIL_PIN, INPUT);                      // rev L D-029: the board has the pull-up (10k); no internal pull-up needed
  pinMode(GB16_LOOP_PIN, INPUT);                       // the board has the pull-up (10k)
  gb16_loop_init(&loop_); loopAlarm = false; gb16DisableBothMountDrivers();   // off until the loop has been seen closed for 0.5 s
  gb16_anvil_init(&anvil); gb16_sw_init(&slewWarn); sunFilterConfirmed = 0; motorsOff = false; offWhy = 0;
  gb16LoadRingLevels(&ringDayLevel, &ringNightLevel);  // H-020: user settings, defaults GB16_RING_DAY/NIGHT_LEVEL
  { double pa, pz; gb16_park_altaz(gb16Latitude(), &pa, &pz); gb16SetParkAltAzIfUnset(pa, pz); }   // P5-SAF-3b, H-020
  tasks.add(10, 0, true, 2, gb16Read10ms, "gb16enc");  // H-020: OnStepX task API
  tasks.add(20, 0, true, 2, gb16Stall20ms, "gb16st");
  tasks.add(100, 0, true, 3, gb16Loop100ms, "gb16tl");
  tasks.add(10000, 0, true, 7, gb16Slow10s, "gb16slw");
  tasks.add(10, 0, true, 2, gb16Anvil10ms, "gb16anv");   // rev L D-029
  tasks.add(10, 0, true, 1, gb16Loop10ms, "gb16lop");    // safety loop
  tasks.add(10, 0, true, 3, gb16Warn10ms, "gb16wrn");    // rev L P5-SAF-8
  tasks.add(1000, 0, true, 4, gb16Sun1s, "gb16sun");     // rev L P5-SAF-3, P4-INT-61
  tasks.add(100, 0, true, 7, gb16FsEn100ms, "gb16fen");  // rev L P5-SAF-15b (same priority as the 10 s task: one SPI user)
}

#endif
