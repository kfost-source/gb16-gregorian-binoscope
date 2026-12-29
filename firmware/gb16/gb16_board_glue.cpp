// gb16_board_glue.cpp -- the motor interface: the functions declared in gb16_board.h, on the GB-16 controller board and OnStepX 10.30b.
// Pins are driven directly, chip protocols are in gb16_hw.c, OnStepX is reached only through gb16_osx.h.
// Tested on a PC with simulated encoder and driver chips and a stand-in for OnStepX (firmware/test/test_motor_interface.py).
// SPDX-License-Identifier: GPL-3.0-or-later
#include "gb16_board.h"
#include "gb16_osx.h"

static const int EN_PIN[2] = {GB16_AZ_EN_PIN, GB16_ALT_EN_PIN}, CS_PIN[2] = {GB16_AZ_CS_PIN, GB16_ALT_CS_PIN}, SCK_PIN[2] = {GB16_AZ_SCK_PIN, GB16_ALT_SCK_PIN},
                 SDI_PIN[2] = {GB16_AZ_SDI_PIN, GB16_ALT_SDI_PIN}, MA_PIN[2] = {GB16_AZ_ENC_MA_PIN, GB16_ALT_ENC_MA_PIN}, SLO_PIN[2] = {GB16_AZ_ENC_SLO_PIN, GB16_ALT_ENC_SLO_PIN};
#define AS2DEG (1.0 / 3600.0)

static bool mayRun = false;                                     // the veto: false from power-up, and whenever the motors are off
static uint32_t runAt = 0;                                      // when mayRun last changed
static float base_[2], trim_[2], onstep_[2], own_[2];           // arcsec/s: star alignment, encoder correction, OnStepX, and the result in use
static double cmdOff[2];                                        // keeps the commanded travel continuous when OnStepX is told a new position
static double altAt, altCmd; static bool altSeen = false;       // last good altitude and the commanded travel then
static gb16_follow_t follow;
static gb16_fast_t fast_[2];
static struct { bool on, park; double ra, dec; uint32_t t; } pend;   // a go-to waiting until the movement before it has ended
static_assert(sizeof(gb16_factory_fs_t::tab) == sizeof(gb16_fs_t::tab), "fine-stage table");
static bool stopping = false, inStart = false, overrun = false;
static gb16_al_site_t site() { return {gb16Latitude() * DEG_TO_RAD, gb16LongitudeEast() * DEG_TO_RAD, gb16PressureHpa(), gb16TemperatureC()}; }

// ---- encoders -----------------------------------------------------------------------------------------------------------------------
static struct { int code; uint32_t at, bad; bool have; double deg; gb16_plaus_t pl; } enc[2];
static float encZero[2] = {GB16_AZ_ENC_ZERO_DEG, GB16_ALT_ENC_ZERO_DEG}; static int32_t encDir[2] = {GB16_AZ_ENC_DIR, GB16_ALT_ENC_DIR};
extern "C" void gb16_hal_biss_delay(void) { delayNanoseconds(480); }

bool gb16ReadAxisEncoder(int axis, double *degrees) {
  auto &e = enc[axis - 1]; uint32_t now = millis();
  if (!e.have || now - e.at >= 2) {                             // asked for several times in one round of tasks: one reading serves them all
    uint32_t c = 0; int r = GB16_BISS_NOACK;
    for (int k = 0; k < 2 && r != GB16_BISS_OK; k++) r = gb16_biss_read(MA_PIN[axis - 1], SLO_PIN[axis - 1], &c);   // a motor step in the middle of a frame can spoil it: once more
    e.at = now; e.have = true;
    if (r == GB16_BISS_OK) {
      double d = remainder(encDir[axis - 1] * (c * 360.0 / GB16_ENC_COUNTS) + encZero[axis - 1], 360.0);
      if (gb16_plaus(&e.pl, d, now)) e.deg = d < 0 ? d + 360.0 : d; else r = GB16_BISS_CRC;
    }
    e.code = r; if (r != GB16_BISS_OK) e.bad++;
  }
  if (e.code != GB16_BISS_OK) return false;
  *degrees = e.deg; return true;
}

static double motorLast[2]; static uint32_t motorAt[2]; static bool motorSeen[2] = {false, false};
static double commandedDeg(int axis) {                          // a jump no motor can make is OnStepX counting anew (unpark, reset at home), not travel
  int a = axis - 1; double m = osxMotorDeg(axis); uint32_t now = millis();
  if (motorSeen[a] && fabs(m - motorLast[a]) > 0.02 + 3.0 * (now - motorAt[a]) / 1000.0) cmdOff[a] += motorLast[a] - m;
  motorLast[a] = m; motorAt[a] = now; motorSeen[a] = true;
  return m + cmdOff[a];
}
float gb16AxisCommandedArcsec(int axis) { return (float)(commandedDeg(axis) * 3600.0); }

static bool altitudeNow(double *alt) {                          // the encoder, or without it the last reading plus what has been commanded since
  if (gb16AxisAngle(2, alt)) { altAt = *alt; altCmd = commandedDeg(2); altSeen = true; return true; }
  if (altSeen) *alt = altAt + commandedDeg(2) - altCmd;
  return altSeen;
}
static bool pointing(double *z, double *a) {                    // rad, where the tube looks
  double d; if (!gb16AxisAngle(1, &d)) return false; *z = d * DEG_TO_RAD;
  if (!altitudeNow(&d)) return false; *a = d * DEG_TO_RAD;
  gb16MountToObserved(z, a); return true;
}
static double seenAz = 0, seenAlt = 0;
static void look() { double z, a; if (pointing(&z, &a)) { seenAz = z * RAD_TO_DEG - 360.0 * floor(z * RAD_TO_DEG / 360.0); seenAlt = a * RAD_TO_DEG; } }
double gb16AltitudeDeg() { look(); return seenAlt; }
double gb16AzimuthDeg() { look(); return seenAz; }

static bool tellPosition() {                                    // OnStepX counts steps; the encoders know
  double d[2]; if (!gb16AxisAngle(1, &d[0]) || !gb16AxisAngle(2, &d[1])) return false;
  for (int a = 0; a < 2; a++) {
    double m = commandedDeg(a + 1); osxSetAxisDeg(a + 1, a == 0 ? remainder(d[0], 360.0) : d[1]);
    motorLast[a] = osxMotorDeg(a + 1); cmdOff[a] = m - motorLast[a];
  }
  return true;
}

// ---- motor drivers -----------------------------------------------------------------------------------------------------------------
static int drvCode[2], drvSame[2]; static bool drvTold[2];
static void enableLines(int level) { digitalWriteFast(EN_PIN[0], level); digitalWriteFast(EN_PIN[1], level); }
bool gb16MotorsMayRun() { return mayRun; }                      // only gb16EnableBothMountDrivers says yes: the loop seen closed for 0.5 s, or Resume

void gb16DisableBothMountDrivers() {                            // called again and again while the motors have to stay off
  bool was = mayRun; mayRun = false; enableLines(HIGH);
  if (was || osxPowered()) osxPower(false);
  if (was) runAt = millis();
  enableLines(HIGH);
}
void gb16EnableBothMountDrivers() {                             // the axes stand still: no rate, no go-to
  for (int a = 0; a < 2; a++) { base_[a] = trim_[a] = onstep_[a] = own_[a] = 0; osxSetSyncRate(a + 1, 0); }
  osxSetTracking(false); tellPosition(); follow.have = 0;
  for (int a = 0; a < 2; a++) { double was = commandedDeg(a + 1); cmdOff[a] -= was; if (a == 1) altCmd -= was; }   // count from zero again: a float holds arcseconds over a few turns only
  mayRun = true; runAt = millis(); drvSame[0] = drvSame[1] = 0;
  osxPower(true);
}
static void checkDrivers() {                                    // once a second, not while slewing: OnStepX changes the drivers' settings then
  bool want = mayRun && osxPowered();
  for (int a = 0; a < 2; a++) {
    uint32_t r[3]; const int32_t reg[3] = {GB16_TMC_IOIN, GB16_TMC_GSTAT, GB16_TMC_DRV_STATUS};
    for (int k = 0; k < 3; k++) r[k] = gb16_swspi_tmc_read(CS_PIN[a], SCK_PIN[a], SDI_PIN[a], GB16_FS_SDO_PIN, reg[k]);
    int c = gb16_drv_judge(r[0], r[1], r[2], want ? 1 : 0);
    drvSame[a] = c == drvCode[a] ? drvSame[a] + 1 : 1; drvCode[a] = c;
    if (c == GB16_DRV_OK) { drvTold[a] = false; continue; }
    if (drvSame[a] < 2 || drvTold[a]) continue;                 // the same twice running, and told once
    drvTold[a] = true;
    if (want || c == GB16_DRV_NOT_OFF) gb16DriverFaultStop(gb16_drv_text(c)); else gb16Report(gb16_drv_text(c));
  }
}

// ---- rates -------------------------------------------------------------------------------------------------------------------------
static float rateFor(int axis) {
  gb16_ratelim_t l = {mayRun ? 1 : 0, gb16Axis2RateFilter(1.0f) != 0.0f, 0, 0, AXIS2_LIMIT_MIN, AXIS2_LIMIT_MAX};
  if (axis == 2) l.alt_known = altitudeNow(&l.alt_deg) ? 1 : 0;
  bool al = gb16AlignActive();
  return gb16_rate_out(axis, (al ? base_[axis - 1] : onstep_[axis - 1]) + (al || osxTracking() ? trim_[axis - 1] : 0), &l);    // nothing followed: no correction, or the encoder's noise would creep in
}
static void useRates() { for (int a = 0; a < 2; a++) { own_[a] = rateFor(a + 1); if (!osxMoving()) osxSetSyncRate(a + 1, own_[a]); } }
float gb16RateHook(int axis, float radPerS) {
  onstep_[axis - 1] = (float)(radPerS * RAD_TO_DEG * 3600.0); own_[axis - 1] = rateFor(axis);
  return (float)(own_[axis - 1] * AS2DEG * DEG_TO_RAD);
}
void gb16AxisSetBaseRate(int axis, float r) { base_[axis - 1] = r; }          // both take effect within 10 ms
void gb16AxisSetRateOffset(int axis, float r) { trim_[axis - 1] = r; }

bool gb16MountIsSlewing() { return pend.on || osxGotoActive() || osxMoving() || fast_[0].fast || fast_[1].fast; }

// where the encoders should read now.  Not taken from OnStepX's own step count: the correction itself moves that
float gb16AxisTargetEncoderArcsec(int axis) {
  float v; if (gb16AlignTargetArcsec(axis, &v)) return v;
  double d = 0, z, a;
  if (!gb16AxisAngle(axis, &d)) d = commandedDeg(axis);
  if (!mayRun || !osxTracking() || gb16MountIsSlewing() || osxGuiding() || !gb16TimeValid()) return (float)(d * 3600.0);
  gb16_al_site_t s = site(); double jd = gb16JulianDateUT();
  if (!follow.have) { if (!pointing(&z, &a)) return (float)(d * 3600.0); gb16_follow_here(&follow, z, a, jd, &s); }
  double rate, dra, ddec; osxTrackRates(&rate, &dra, &ddec);
  gb16_follow_place(&follow, jd, rate, dra, ddec, &s, &z, &a);
  gb16ObservedToMount(&z, &a);
  return (float)((axis == 1 ? d + remainder(z * RAD_TO_DEG - d, 360.0) : a * RAD_TO_DEG) * 3600.0);
}

// ---- movements -----------------------------------------------------------------------------------------------------------------------
void gb16StopGotoAndTracking() {
  pend.on = false; stopping = true; follow.have = 0;
  osxAbort(); osxSetTracking(false);
  for (int a = 0; a < 2; a++) { base_[a] = trim_[a] = onstep_[a] = own_[a] = 0; osxSetSyncRate(a + 1, 0); }
  gb16AlignEnd();
}
void gb16StopAxis2() { osxStopAxis2(); own_[1] = rateFor(2); osxSetSyncRate(2, own_[1]); }
void gb16CancelGotoIfAltitude() {
  if (pend.on || (osxGotoActive() && fabs(osxToGoDeg(2)) > 0.01)) { pend.on = false; follow.have = 0; osxAbort(); gb16AlignEnd(); }
}
static void startFailed(const char *why) { pend.on = false; follow.have = 0; gb16Buzz(); gb16Report(why); gb16AlignEnd(); }
static void startPending() {
  if (!pend.on) return;
  if (gb16MotorsOff() || !mayRun) { startFailed("Motors off: go-to dropped"); return; }
  if (osxMoving()) { if (millis() - pend.t > 10000) startFailed("The last movement does not end: go-to dropped"); return; }
  stopping = false;
  if (!tellPosition()) { startFailed("Axis encoder not answering: go-to refused"); return; }
  if (!osxPowered()) osxPower(true);                            // OnStepX switches the motors off when it has parked
  const char *no;
  inStart = true;
  if (pend.park) {
    double alt, az; gb16_park_altaz(gb16Latitude(), &alt, &az); double z = az * DEG_TO_RAD, a = alt * DEG_TO_RAD; gb16ObservedToMount(&z, &a);
    osxSetTracking(false); follow.have = 0;
    no = osxParkStart(remainder(z * RAD_TO_DEG, 360.0), fmin(fmax(a * RAD_TO_DEG, AXIS2_LIMIT_MIN), AXIS2_LIMIT_MAX));
  } else {
    bool was = osxTracking(); osxSetTracking(true);
    gb16_follow_radec(&follow, pend.ra * DEG_TO_RAD, pend.dec * DEG_TO_RAD, gb16JulianDateUT());
    no = osxGotoStart(pend.ra * DEG_TO_RAD, pend.dec * DEG_TO_RAD);
    if (no && !was) osxSetTracking(false);
  }
  inStart = false; pend.on = false;
  if (no) startFailed(no);
}
static void start(bool park, double ra, double dec) { if (osxMoving()) osxAbort(); pend = {true, park, ra, dec, millis()}; startPending(); }
void gb16StartGoto(double ra, double dec) { start(false, ra, dec); }
void gb16StartPark() { start(true, 0, 0); }

int gb16GotoHook(double ra, double dec) {
  if (inStart) return -1;
  int r = gb16GotoRequest(ra * RAD_TO_DEG, dec * RAD_TO_DEG, 0, 0, GB16_SRC_REMOTE);
  if (r == 0) gb16AlignEnd();
  return r;
}
int gb16ParkHook() {
  if (inStart) return -1;
  int r = gb16GotoRequest(0, 0, 0, 1, GB16_SRC_REMOTE);
  if (r == 0) gb16AlignEnd();
  return r;
}
bool gb16GuideHook(int axis, int dir) {
  double alt;
  if (!mayRun || gb16MotorsOff()) return false;
  if (axis == 2) {
    if (gb16Axis2RateFilter(1.0f) == 0.0f) { gb16Report("Right arm not seated: altitude locked"); return false; }
    if (altitudeNow(&alt) && ((dir > 0 && alt >= AXIS2_LIMIT_MAX) || (dir < 0 && alt <= AXIS2_LIMIT_MIN))) { gb16Report("Altitude limit"); return false; }
  }
  gb16StopRequest(); pend.on = false; follow.have = 0; gb16AlignEnd();
  return true;
}
int gb16HomeHook() { if (inStart) return -1; gb16Report("Not needed: the encoders know the position"); return 1; }
bool gb16UnparkHook(bool track) {                               // instead of OnStepX's stored position: the encoders
  if (!mayRun || gb16MotorsOff()) return false;
  osxUnpark(); if (!tellPosition()) return false;
  follow.have = 0; stopping = false; osxPower(true); osxSetTracking(track); return true;
}
void gb16StopHook() { gb16StopRequest(); pend.on = false; follow.have = 0; gb16AlignEnd(); }

// ---- sound and messages --------------------------------------------------------------------------------------------------------------
static bool level_ = false, sounding = false; static uint32_t beepEnd = 0; static bool beep = false;
static void sound() {                                           // written only when it changes, so that OnStepX's own beeps get through
  if (beep && (int32_t)(millis() - beepEnd) >= 0) beep = false;
  bool on = level_ || beep; if (on != sounding) { sounding = on; digitalWrite(GB16_BUZZER_PIN, on ? HIGH : LOW); }
}
void gb16Buzz() { beep = true; beepEnd = millis() + 500; sound(); }
void gb16BuzzerOn(bool on) { level_ = on; sound(); }
static char told[64] = ""; static uint32_t toldAt = 0, toldN = 0;
static gb16_evq_t evq;                                          // the same messages as numbers, until the web server has fetched them
void gb16Report(const char *t) { snprintf(told, sizeof told, "%s", t); toldAt = millis(); toldN++; gb16_evq_add(&evq, gb16_msg_id(t), toldAt); osxLog(t); }
void gb16LastReport(char *out, int n) { snprintf(out, n, "%lu,%lu,%s", (unsigned long)toldN, (unsigned long)(toldN ? (millis() - toldAt) / 1000 : 0), told); }
// seconds since the start, UT in Unix seconds (0 = not known), and the next message after 'after': its number (0 = none), seconds ago, which one
void gb16NextReport(char *out, int n, uint32_t after) {
  uint32_t now = millis(); gb16_evq_item_t e = {0, now}; uint32_t k = gb16_evq_next(&evq, after, &e);
  unsigned long ut = gb16TimeValid() ? (unsigned long)((gb16JulianDateUT() - 2440587.5) * 86400.0 + 0.5) : 0;
  snprintf(out, n, "%lu,%lu,%lu,%lu,%ld", (unsigned long)(now / 1000), ut, (unsigned long)k, (unsigned long)((now - e.ms) / 1000), (long)e.id);
}
void gb16Diagnosis(char *out, int n) {
  double d[2]; bool ok[2]; for (int a = 0; a < 2; a++) { d[a] = 0; ok[a] = gb16ReadAxisEncoder(a + 1, &d[a]); }
  snprintf(out, n, "%c%.4f,%d,%lu,%d;%c%.4f,%d,%lu,%d;%d", ok[0] ? '+' : '-', d[0], enc[0].code, (unsigned long)enc[0].bad, drvCode[0],
           ok[1] ? '+' : '-', d[1], enc[1].code, (unsigned long)enc[1].bad, drvCode[1], mayRun ? 1 : 0);
}

// ---- time, place, weather, temperatures, heaters ------------------------------------------------------------------------------------
double gb16JulianDateUT() { return osxJdUt(); }
double gb16Latitude() { return osxLatDeg(); }
double gb16LongitudeEast() { return osxLonEastDeg(); }
bool gb16TimeValid() { return gb16_time_ok(osxTimeReady() ? 1 : 0, osxJdUt(), osxLatDeg(), osxLonEastDeg()) != 0; }
float gb16PressureHpa() { float t, h, p; osxWeather(&t, &h, &p); return isfinite(p) && p > 500 && p < 1100 ? p : 1010.0f; }
float gb16TemperatureC() { float t, h, p; osxWeather(&t, &h, &p); return gb16_temp_ok(t) ? t : 10.0f; }
bool gb16Weather(float *t, float *rh) { float p; osxWeather(t, rh, &p); return gb16_temp_ok(*t) && isfinite(*rh) && *rh > 0 && *rh <= 100; }
void gb16TargetAltAz(double ra, double dec, int j2000, double *alt, double *az) {
  double z, a, jd = gb16JulianDateUT(); gb16_al_site_t s = site(); if (j2000) gb16_precess_j2000_to_date(jd, &ra, &dec);
  gb16_al_horizontal(ra * DEG_TO_RAD, dec * DEG_TO_RAD, jd, &s, &z, &a); *alt = a * RAD_TO_DEG; *az = z * RAD_TO_DEG;
}
constexpr bool chOk(int c) { return c >= 0 && c <= 7; }         // OnStepX 10.30b: Ds1820::getChannel() knows sensors 1 to 7, 8 is always "no reading"
constexpr bool chOwn(int a, int b) { return a == 0 || a != b; }
constexpr int CH[8] = {GB16_TEMP_CH_M2_LEFT, GB16_TEMP_CH_M2_RIGHT, GB16_TEMP_CH_BULKHEAD, GB16_TEMP_CH_FRONT, GB16_TEMP_CH_LEFT, GB16_TEMP_CH_RIGHT, GB16_TEMP_CH_TOP, GB16_TEMP_CH_BOTTOM};
constexpr bool chAll(int i = 0, int j = 1) { return i >= 8 ? true : j >= 8 ? chOk(CH[i]) && chAll(i + 1, i + 2) : chOwn(CH[i], CH[j]) && chAll(i, j + 1); }
static_assert(chAll(), "GB-16: every GB16_TEMP_CH_ must be 0 (not fitted) or 1 to 7, and no two the same");
static bool spot(int ch, float *t) { if (ch < 1) return false; *t = osxSpotTemperature(ch); return gb16_temp_ok(*t); }      // channel 0 = no such sensor (yet)
bool gb16OneWire(int id, float *t) { return spot(id == GB16_OW_M2_LEFT ? GB16_TEMP_CH_M2_LEFT : GB16_TEMP_CH_M2_RIGHT, t); }
bool gb16StructureTemps(float *t, float *gx, float *gy, float *gz) {
  float b, f, l, r, u, d; if (!spot(GB16_TEMP_CH_BULKHEAD, &b) || !spot(GB16_TEMP_CH_FRONT, &f) || !spot(GB16_TEMP_CH_LEFT, &l) || !spot(GB16_TEMP_CH_RIGHT, &r)) return false;
  *t = (b + f + l + r) / 4; *gx = r - l; *gz = GB16_TEMP_FRONT_TO_BACK_M > 0 ? (f - b) / (float)GB16_TEMP_FRONT_TO_BACK_M : 0;
  *gy = spot(GB16_TEMP_CH_TOP, &u) && spot(GB16_TEMP_CH_BOTTOM, &d) ? u - d : 0;
  return true;
}
static const struct { int feature, pin; } HEAT[4] = {{2, GB16_HEATER_M2_LEFT_PIN}, {3, GB16_HEATER_M2_RIGHT_PIN}, {5, GB16_HEATER_EYE_LEFT_PIN}, {6, GB16_HEATER_EYE_RIGHT_PIN}};
static float duty_[4]; static uint32_t dutyAt[4];
void gb16SetHeaterDuty(int feature, float duty) { for (int k = 0; k < 4; k++) if (HEAT[k].feature == feature) { duty_[k] = isfinite(duty) ? duty : 0; dutyAt[k] = millis(); } }
static void heaters() {                                         // every 0.1 s; off when nobody has set the duty for a minute
  uint32_t now = millis();
  for (int k = 0; k < 4; k++) {
    float t = fmodf(now / 1000.0f + 2.5f * k, GB16_DEW_PERIOD_S);  // one after the other, not all at once
    digitalWrite(HEAT[k].pin, now - dutyAt[k] < 60000 && gb16_time_prop_on(duty_[k], t, GB16_DEW_PERIOD_S) ? HIGH : LOW);
  }
}
bool gb16FsPositionReached() {
  if (!(GB16_FS_X_USTEP_PER_UM > 0) || !(GB16_FS_Y_USTEP_PER_UM > 0)) return true;             // no actuator chosen yet: nothing moves
  uint32_t r[2]; const int cs[2] = {GB16_FS_X_CS_PIN, GB16_FS_Y_CS_PIN};
  for (int k = 0; k < 2; k++) r[k] = gb16_swspi_tmc_read(cs[k], GB16_FS_SCK_PIN, GB16_FS_SDI_PIN, GB16_FS_SDO_PIN, GB16_TMC_RAMP_STAT);
  return gb16_fs_reached(r[0], r[1]) != 0;
}

// ---- stored records --------------------------------------------------------------------------------------------------------------------
static const char *nvName(int32_t key) { static char s[20]; snprintf(s, sizeof s, "GB16_%ld", (long)key); return s; }
extern "C" int32_t gb16_hal_nv_put(int32_t key, const void *p, int32_t n) { return osxNvPut(nvName(key), p, n); }
extern "C" int32_t gb16_hal_nv_get(int32_t key, void *p, int32_t n) { return osxNvGet(nvName(key), p, n); }
void gb16NvWrite(int area, const void *p, size_t n) { if (gb16_store_save(area, p, (int32_t)n)) gb16Report("Settings could not be saved"); }
bool gb16NvRead(int area, void *p, size_t n) { return gb16_store_load(area, p, (int32_t)n) == 0; }
extern "C" void gb16LoadFactoryRecord(gb16_fs_t *fs) {             // without a record the settings file's values stay in force
  gb16_factory_t r; static gb16_factory_fs_t f;
  if (gb16NvRead(GB16_NV_FACTORY, &r, sizeof r) && gb16_factory_ok(&r)) for (int a = 0; a < 2; a++) { encZero[a] = r.enc_zero_deg[a]; encDir[a] = r.enc_dir[a]; }
  if (gb16NvRead(GB16_NV_FACTORY_FS, &f, sizeof f)) { memcpy(fs->tab, f.tab, sizeof fs->tab); memcpy(fs->grad, f.grad, sizeof fs->grad); memcpy(fs->trim, f.trim, sizeof fs->trim); }
}
void gb16LoadRingLevels(int32_t *day, int32_t *night) {
  int32_t v[2]; if (gb16NvRead(GB16_NV_RING, v, sizeof v) && v[0] >= 0 && v[0] < GB16_LED_LEVELS && v[1] >= 0 && v[1] < GB16_LED_LEVELS) { *day = v[0]; *night = v[1]; }
}
void gb16SetParkAltAzIfUnset(double, double) {}                 // gb16StartPark always goes to gb16_park_altaz: the place the Sun check has looked at

// ---- every 10 ms -----------------------------------------------------------------------------------------------------------------------
static void board10ms() {
  static uint32_t fastAt = 0, heatAt = 0, drvAt = 0, tellAt = 0; static double ownWas[2]; static bool guided = false;
  uint32_t now = millis();
  if (!mayRun) { if (osxPowered()) osxPower(false); enableLines(HIGH); }       // whatever OnStepX has asked for meanwhile
  if (stopping) { if (osxTracking()) osxSetTracking(false); if (!osxMoving()) stopping = false; }
  if (osxGuiding()) { follow.have = 0; if (!guided) gb16AlignEnd(); guided = true; } else guided = false;
  if (now - fastAt >= 20) {
    int dt = (int)(now - fastAt); fastAt = now;
    for (int a = 0; a < 2; a++) { gb16_fast_poll(&fast_[a], commandedDeg(a + 1) * 3600.0, ownWas[a], own_[a], dt); ownWas[a] = own_[a]; }
    double alt; bool o = mayRun && altitudeNow(&alt) && gb16_alt_overrun(alt, AXIS2_LIMIT_MIN, AXIS2_LIMIT_MAX, fast_[1].rate);
    if (o && !overrun) { gb16StopAll(); gb16Buzz(); gb16Report("Altitude limit: stopped"); }
    overrun = o;
  }
  startPending(); useRates(); sound();
  if (now - heatAt >= 100) { heatAt = now; heaters(); }
  if (now - tellAt >= 1000 && !gb16MountIsSlewing()) { tellAt = now; tellPosition(); }      // the pages, the limits and the tracking rates see where the tube is, also after a push by hand
  if (mayRun && osxMotorFault()) gb16DriverFaultStop("a motor driver reports a fault");
  if (now - drvAt >= 1000 && now - runAt >= 200 && !gb16MountIsSlewing()) { drvAt = now; checkDrivers(); }
}

void gb16Begin() {
  evq = {};
  mayRun = false; pend.on = stopping = inStart = overrun = altSeen = false; follow.have = 0; runAt = millis();
  for (int a = 0; a < 2; a++) {
    pinMode(EN_PIN[a], OUTPUT); digitalWriteFast(EN_PIN[a], HIGH);
    pinMode(MA_PIN[a], OUTPUT); digitalWriteFast(MA_PIN[a], HIGH); pinMode(SLO_PIN[a], INPUT);
    pinMode(CS_PIN[a], OUTPUT); digitalWriteFast(CS_PIN[a], HIGH); pinMode(SCK_PIN[a], OUTPUT); digitalWriteFast(SCK_PIN[a], HIGH); pinMode(SDI_PIN[a], OUTPUT);
    base_[a] = trim_[a] = onstep_[a] = own_[a] = 0; cmdOff[a] = 0; motorSeen[a] = false; enc[a] = {}; fast_[a] = {}; drvCode[a] = drvSame[a] = 0; drvTold[a] = false;
  }
  for (auto &h : HEAT) { pinMode(h.pin, OUTPUT); digitalWrite(h.pin, LOW); }
  for (float &d : duty_) d = 0;
  pinMode(GB16_BUZZER_PIN, OUTPUT);
  osxBegin(); if (osxPowered()) osxPower(false);
  gb16Init();                                                   // the fine stage's chip-select lines go high here: before the first datagram on the shared wires
  for (int a = 0; a < 2; a++) (void)gb16_swspi_tmc_write(CS_PIN[a], SCK_PIN[a], SDI_PIN[a], GB16_FS_SDO_PIN, GB16_TMC_GSTAT, 7);   // the restart flag of power-up; from now on it means a fault
  gb16AlignInit();
  tasks.add(10, 0, true, 2, board10ms, "gb16brd");
}
