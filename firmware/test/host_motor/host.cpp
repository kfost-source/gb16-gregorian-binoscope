// host.cpp -- the motor interface on a PC: the real files of firmware/gb16 on simulated chips.  Every pin the program writes reaches a model of the
// board: two IncOder encoders that answer clock by clock (BiSS-C), two TMC5160 that answer bit by bit (SPI), the OR gates of the safety loop, the
// anvil switch, buzzer and heaters.  OnStepX itself is replaced by the stand-in at the end of this file (gb16_osx.h), which behaves as its source does:
// it ramps, it restarts tracking after an aborted go-to, it switches the motors on by itself.  Used by ../test_motor_interface.py.
// SPDX-License-Identifier: GPL-3.0-or-later
#include "../../star_align/tests/host/Arduino.h"
#include "../../config/OnStepX.Config.gb16.h"
#ifdef COLUMN_PIN                      // a board with the column-permit output
  #undef GB16_COLUMN_INHIBIT_PIN
  #define GB16_COLUMN_INHIBIT_PIN COLUMN_PIN
#endif
void analogWrite(int, int); int digitalRead(int);
#include "gb16_onstepx_glue.cpp"
#include "gb16_align_onstepx_glue.cpp"
#include "gb16_link_onstepx_glue.cpp"
#include "gb16_board_glue.cpp"

static uint32_t now_ms = 0; uint32_t millis() { return now_ms; }
static struct { uint32_t period, next; void (*f)(); } T[24]; static int nT = 0;
uint8_t Tasks::add(uint32_t p, uint32_t, bool, uint8_t, void (*f)(), const char *name) { if (strlen(name) > 7) abort(); T[nT] = {p, p, f}; nT++; return 1; } Tasks tasks;
static double jd0, lat_, lon_; static bool timeReady = true;

// ---- the instrument ---------------------------------------------------------------------------------------------------------------------
static int pin[64]; static bool loopOpen, anvilOut;
static double tube[2], slip[2]; static int encDead[2]; static long badFrames;         // encDead: 1 unplugged, 2 error bit, 3 every frame damaged, 4 line stuck low
static struct { bool ma = true, active = false; int k = 0; uint32_t frame = 0; int slo = 1; double t0 = 0; } E[2];
static double clockNs = 0;                                                             // time within one round; an encoder left alone for 15 us starts afresh
static struct { int cs = 1; int n = 0; uint64_t in = 0, out = 0; uint32_t reply = 0; int sdo = 1; bool dead = false, stuckOn = false, stuckOff = false; uint32_t gstat = 1, drv = 0, ramp = 0x200; long reads = 0, writes = 0; } C[4];
static const int CSP[4] = {GB16_AZ_CS_PIN, GB16_ALT_CS_PIN, GB16_FS_X_CS_PIN, GB16_FS_Y_CS_PIN}, SCKP[4] = {GB16_AZ_SCK_PIN, 13, 13, 13}, SDIP[4] = {GB16_AZ_SDI_PIN, 41, 41, 41},
                 ENP[4] = {GB16_AZ_EN_PIN, GB16_ALT_EN_PIN, GB16_FS_EN_PIN, GB16_FS_EN_PIN}, MAP[2] = {GB16_AZ_ENC_MA_PIN, GB16_ALT_ENC_MA_PIN}, SLP[2] = {GB16_AZ_ENC_SLO_PIN, GB16_ALT_ENC_SLO_PIN};
static bool chipOff(int c) { return C[c].stuckOn ? false : C[c].stuckOff ? true : (pin[ENP[c]] != 0 || (c < 2 && loopOpen)); }     // DRV_ENN after the OR gate
static bool powered(int a) { return !C[a].dead && !chipOff(a); }
static int crcFlip = 0;
static uint32_t frameOf(int a) {
  double d = tube[a] / 360.0; d -= floor(d); uint32_t c = (uint32_t)(d * 4194304.0) & 0x3FFFFF, v = (c << 2) | (encDead[a] == 2 ? 1u : 3u), x = gb16_biss_crc6(v);
  if (encDead[a] == 3) x ^= 5; if (crcFlip > 0) { crcFlip--; v ^= 1u << 12; badFrames++; } return (v << 6) | x;
}
static uint32_t regOf(int c, int reg) { switch (reg) { case 0x04: return 0x30000000u | (chipOff(c) ? 0x10u : 0u); case 0x01: return C[c].gstat; case 0x6F: return C[c].drv; case 0x35: return C[c].ramp; } return 0; }
static void setPin(int p, int v) {
  int was = pin[p]; pin[p] = v; if (was == v) return;
  for (int a = 0; a < 2; a++) if (p == MAP[a]) {
    auto &e = E[a]; double t = now_ms * 1e6 + clockNs; if (t - e.t0 > 15000 && e.active) { e.active = false; e.slo = 1; } e.t0 = t;
    if (!v) { if (!e.active) { e.active = true; e.k = 0; e.frame = frameOf(a); } }
    else if (e.active) {                                                     // rising edge: 1..: ack 12 clocks, start, CDS, 30 bits, then stop (low until the timeout)
      e.k++; e.slo = e.k <= 1 ? 1 : e.k <= 13 ? 0 : e.k == 14 ? 1 : e.k == 15 ? 0 : e.k <= 45 ? (int)((e.frame >> (45 - e.k)) & 1) : 0;
      if (e.k > 45) { e.active = false; e.slo = 1; }
    }
  }
  for (int c = 0; c < 4; c++) {
    if (p == CSP[c]) { if (!v) { C[c].n = 0; C[c].in = 0; C[c].out = (uint64_t)C[c].reply; } else if (C[c].n == 40 && !C[c].dead) {
        int ad = (int)(C[c].in >> 32) & 0xFF; if (ad & 0x80) { C[c].writes++; if ((ad & 0x7F) == 1) C[c].gstat &= ~(uint32_t)C[c].in; C[c].reply = (uint32_t)C[c].in; } else { C[c].reads++; C[c].reply = regOf(c, ad); } } }
    if (pin[CSP[c]] == 0 && p == SCKP[c]) { if (!v) C[c].sdo = (int)((C[c].out >> (39 - C[c].n)) & 1); else { C[c].in = (C[c].in << 1) | (uint64_t)pin[SDIP[c]]; C[c].n++; } }
  }
}
static int getPin(int p) {
  for (int a = 0; a < 2; a++) if (p == SLP[a]) return encDead[a] == 1 ? 1 : encDead[a] == 4 ? 0 : (now_ms * 1e6 + clockNs - E[a].t0 > 15000 ? 1 : E[a].slo);
  if (p == 34) { for (int c = 0; c < 4; c++) if (pin[CSP[c]] == 0 && !C[c].dead) return C[c].sdo; return 1; }
  if (p == GB16_LOOP_PIN) return loopOpen; if (p == GB16_ANVIL_PIN) return anvilOut; return pin[p];
}
void digitalWrite(int p, int v) { setPin(p, v ? 1 : 0); } void digitalWriteFast(uint8_t p, int v) { setPin(p, v ? 1 : 0); }
int digitalRead(int p) { return getPin(p); } int digitalReadFast(uint8_t p) { return getPin(p); } void pinMode(int, int) {} void analogWrite(int, int) {} void delayNanoseconds(int n) { clockNs += n; }

// ---- the stand-in for OnStepX ---------------------------------------------------------------------------------------------------------------
static struct { double steps[2], index[2], sync[2], v[2], to[2]; bool on = false, tracking = false, go = false, parking = false, parked = false, abort = false, wasTracking = false, selfEnable = true, fault = false; double guide[2]; bool pulse = false; double ra, dec; int refine = 0; } O;
static char lastLog[80]; static float envT = 10, envH = 50, envP = 850, spotT[9]; static struct { char name[16]; uint8_t d[200]; int n; } NV[24]; static int nNV = 0, nvCut = -1;
static double inst(int a) { return O.steps[a] + O.index[a]; }
static void enable_(bool on) { if (on && !gb16MotorsMayRun()) on = false; if (!on) O.tracking = false; O.on = on; digitalWriteFast(EN_PIN[0], on ? 0 : 1); digitalWriteFast(EN_PIN[1], on ? 0 : 1); }
static void update() {                                          // Mount::update, once a second and on every change of tracking: 2 % wrong on purpose, the loop has to make up for it
  if (O.go || O.guide[0] != 0 || O.guide[1] != 0) { if (!O.pulse) { O.sync[1] = 0; return; } }
  double r[2] = {0, 0};
  if (O.tracking) { gb16_al_site_t s = site(); gb16_follow_t f; double z = inst(0) * DEG_TO_RAD, a = inst(1) * DEG_TO_RAD, z1, a1, jd = osxJdUt(); gb16MountToObserved(&z, &a);
    gb16_follow_here(&f, z, a, jd, &s); gb16_al_horizontal(f.ra, f.dec, jd + 1 / 86400.0, &s, &z1, &a1); r[0] = remainder(z1 - z, 2 * M_PI) * 1.02; r[1] = (a1 - a) * .98; }
  if (O.pulse) for (int a = 0; a < 2; a++) r[a] += O.guide[a] * DEG_TO_RAD;
  for (int a = 0; a < 2; a++) O.sync[a] = gb16RateHook(a + 1, (float)r[a]) * RAD_TO_DEG;
}
static void tracking_(bool on) { if (on) { if (O.selfEnable) enable_(true); if (O.on) O.tracking = true; } else O.tracking = false; update(); }
void osxBegin() { O.parked = false; } void osxPower(bool on) { enable_(on); } bool osxPowered() { return O.on; } bool osxMotorFault() { return O.fault; } void osxUnpark() { O.parked = false; }
double osxMotorDeg(int a) { return O.steps[a - 1]; } void osxSetAxisDeg(int a, double d) { O.index[a - 1] = d - O.steps[a - 1]; }
void osxSetSyncRate(int a, float r) { O.sync[a - 1] = r / 3600.0; } bool osxGotoActive() { return O.go; }
static bool axisMoving() { return O.v[0] != 0 || O.v[1] != 0; }
bool osxMoving() { return O.go || axisMoving() || (!O.pulse && (O.guide[0] != 0 || O.guide[1] != 0)); } bool osxGuiding() { return O.guide[0] != 0 || O.guide[1] != 0; }
double osxToGoDeg(int a) { return O.to[a - 1] - inst(a - 1); } void osxAbort() { O.abort = O.go; O.guide[0] = O.guide[1] = 0; } void osxStopAxis2() { O.guide[1] = 0; }
bool osxTracking() { return O.tracking; } void osxSetTracking(bool on) { if (O.tracking != on) tracking_(on); }
void osxTrackRates(double *r, double *a, double *d) { *r = 1; *a = *d = 0; }
static const char *go_(double z, double a, bool park) {
  if (O.go) { O.abort = true; return "Still moving: go-to refused"; } if (a < -.01 || a > 90.01) return "Below the horizon: go-to refused";
  O.to[0] = inst(0) + remainder(z - inst(0), 360); O.to[1] = a; O.wasTracking = O.tracking; if (O.selfEnable) enable_(true); if (!O.on) return "Motors or time not ready: go-to refused"; O.go = true; O.parking = park; O.abort = false; return 0; }
static void aim() { gb16_al_site_t s = site(); double z, a; gb16_al_horizontal(O.ra, O.dec, osxJdUt(), &s, &z, &a); gb16ObservedToMount(&z, &a); O.to[0] = inst(0) + remainder(z * RAD_TO_DEG - inst(0), 360); O.to[1] = a * RAD_TO_DEG; }
const char *osxGotoStart(double ra, double dec) { O.ra = ra; O.dec = dec; O.refine = 3; gb16_al_site_t s = site(); double z, a; gb16_al_horizontal(ra, dec, osxJdUt(), &s, &z, &a); gb16ObservedToMount(&z, &a); return go_(z * RAD_TO_DEG, a * RAD_TO_DEG, false); }
const char *osxParkStart(double z, double a) { return go_(z, a, true); }
bool osxTimeReady() { return timeReady; } double osxJdUt() { return jd0 + now_ms / 86400000.0; } double osxLatDeg() { return lat_; } double osxLonEastDeg() { return lon_; }
void osxWeather(float *t, float *h, float *p) { *t = envT; *h = envH; *p = envP; } float osxSpotTemperature(int c) { return c >= 1 && c <= 7 ? spotT[c] : NAN; }              // as OnStepX: 8 never answers

int osxNvPut(const char *n, const void *p, int k) { if (k > 144) return 1; if (nvCut == 0) return 0; if (nvCut > 0) nvCut--; int i = 0; while (i < nNV && strcmp(NV[i].name, n)) i++; if (i == nNV) nNV++; strcpy(NV[i].name, n); memcpy(NV[i].d, p, k); NV[i].n = k; return 0; }
int osxNvGet(const char *n, void *p, int k) { for (int i = 0; i < nNV; i++) if (!strcmp(NV[i].name, n)) { if (NV[i].n != k) return 1; memcpy(p, NV[i].d, k); return 0; } return 1; }
void osxLog(const char *t) { snprintf(lastLog, sizeof lastLog, "%s", t); }
static void osxMs() {                                           // 1 ms of OnStepX: 2 deg/s, 2 deg/s2, twice that for an abort
  const double A = 2.0 / 1000, V = 2.0;
  for (int a = 0; a < 2; a++) {
    double want = 0, acc = O.abort ? 2 * A : A;
    if (O.go && !O.abort) { double d = O.to[a] - inst(a), lim = sqrt(2 * 1.8 * fabs(d)); want = d > 0 ? fmin(V, lim) : -fmin(V, lim); if (fabs(d) < .0004 && fabs(O.v[a]) < .05) { O.steps[a] += d; O.v[a] = want = 0; } }
    else if (!O.pulse) want = O.guide[a];
    double dv = want - O.v[a]; if (fabs(dv) > acc) dv = dv > 0 ? acc : -acc; O.v[a] += dv; if (want == 0 && fabs(O.v[a]) < A) O.v[a] = 0;
    double r = O.v[a] + (O.go || osxMoving() ? 0 : O.sync[a]);
    if (!O.on) { r = 0; O.v[a] = 0; } O.steps[a] += r / 1000; if (powered(a)) tube[a] += r / 1000 * (1 - slip[a]);
  }
  if (O.go && !O.parking && !O.abort && O.on && !axisMoving() && O.refine > 0 && fabs(osxToGoDeg(1)) < .001 && fabs(osxToGoDeg(2)) < .001) { O.refine--; aim(); }      // the star has moved on: GOTO_REFINE_STAGES
  if (O.go && !axisMoving() && (O.abort || !O.on || (fabs(osxToGoDeg(1)) < .001 && fabs(osxToGoDeg(2)) < .001))) {
    bool done = !O.abort && O.on; O.go = false; if (O.parking && done) { O.parked = true; enable_(false); } else if (O.wasTracking) tracking_(true); O.parking = O.abort = false; }
}

extern "C" {
void m_init(double jd, double lat, double lon, double az, double alt) {
  now_ms = 0; nT = 0; jd0 = jd; lat_ = lat; lon_ = lon; memset(pin, 0, sizeof pin); loopOpen = anvilOut = false; timeReady = true; O = {}; envT = 10; envH = 50; envP = 850;
  for (int a = 0; a < 2; a++) { E[a] = {}; encDead[a] = 0; slip[a] = 0; } for (auto &c : C) c = {}; for (float &t : spotT) t = NAN; crcFlip = 0; nvCut = -1;
  tube[0] = az; tube[1] = alt; al = {}; enable_(false); gb16Begin(); }
int m_begin_level() { return pin[GB16_AZ_EN_PIN] && pin[GB16_ALT_EN_PIN]; }
void m_run(int ms) { for (int t = 0; t < ms; t++) { now_ms++; clockNs = 0; osxMs(); if (now_ms % 1000 == 0) update(); for (int i = 0; i < nT; i++) if ((int32_t)(now_ms - T[i].next) >= 0) { T[i].next += T[i].period; T[i].f(); } } }
void m_state(double *v) { v[0] = tube[0]; v[1] = tube[1]; v[2] = gb16MountIsSlewing(); v[3] = powered(0); v[4] = powered(1); v[5] = O.tracking; v[6] = pin[GB16_BUZZER_PIN]; v[7] = gb16MotorsOff(); v[8] = O.go; v[9] = O.parked;
  v[10] = inst(0); v[11] = inst(1); v[12] = O.v[0]; v[13] = O.v[1]; v[14] = tl[0].state == GB16_TL_CLOSED && tl[1].state == GB16_TL_CLOSED; v[15] = al.have_star; v[16] = own_[0]; v[17] = own_[1]; v[18] = nT; }
void m_place(double ra, double dec, double *az, double *alt) { gb16_al_site_t s = site(); double z, a; gb16_al_horizontal(ra * DEG_TO_RAD, dec * DEG_TO_RAD, osxJdUt(), &s, &z, &a); *az = z * RAD_TO_DEG; *alt = a * RAD_TO_DEG; }
void m_radec(double az, double alt, double *ra, double *dec) { gb16_al_site_t s = site(); gb16_follow_t f; gb16_follow_here(&f, az * DEG_TO_RAD, alt * DEG_TO_RAD, osxJdUt(), &s); *ra = f.ra * RAD_TO_DEG; *dec = f.dec * RAD_TO_DEG; }
int m_goto(double ra, double dec, int j2000, int src) { return gb16GotoRequest(ra, dec, j2000, 0, src); }
int m_goto_hook(double ra, double dec) { return gb16GotoHook(ra * DEG_TO_RAD, dec * DEG_TO_RAD); } int m_park() { return gb16ParkHook(); } int m_home() { return gb16HomeHook(); } int m_unpark(int t) { return gb16UnparkHook(t != 0); }
int m_guide(int axis, double degs, int pulse) { if (degs == 0) { O.guide[axis - 1] = 0; return 1; } if (!gb16GuideHook(axis, degs > 0 ? 1 : -1)) return 0; if (O.go) { O.abort = true; return 0; } if (O.selfEnable) enable_(true); O.pulse = pulse != 0; O.guide[axis - 1] = degs; if (pulse) update(); return 1; }
void m_q() { gb16StopHook(); O.abort = O.go; O.guide[0] = O.guide[1] = 0; } int m_resume() { return gb16ResumeRequest(); } void m_stop() { gb16StopRequest(); gb16StopAll(); }
void m_loop(int open) { loopOpen = open != 0; } void m_anvil(int out) { anvilOut = out != 0; } void m_slip(int a, double s) { slip[a - 1] = s; } void m_enc(int a, int how) { encDead[a - 1] = how; } void m_flip(int n) { crcFlip = n; }
void m_push(double daz, double dalt) { tube[0] += daz; tube[1] += dalt; } void m_time(int ok) { timeReady = ok != 0; } void m_osx_on() { enable_(true); } void m_track(int on) { tracking_(on != 0); }
void m_chip(int c, int what, int v) { auto &q = C[c]; if (what == 0) q.dead = v; if (what == 1) q.stuckOn = v; if (what == 2) q.stuckOff = v; if (what == 3) q.gstat = (uint32_t)v; if (what == 4) q.drv = (uint32_t)v; if (what == 5) q.ramp = (uint32_t)v; }
double m_chip_get(int c, int what) { return what == 0 ? C[c].reads : what == 1 ? C[c].writes : what == 2 ? C[c].gstat : C[c].n; } void m_fault(int on) { O.fault = on != 0; }
void m_renumber() { O.steps[0] = O.steps[1] = 0; O.index[0] = O.index[1] = 0; }
const char *m_report() { return lastLog; } int m_pin(int p) { return getPin(p); } void m_spot(int c, double t) { spotT[c] = (float)t; } void m_env(double t, double h, double p) { envT = (float)t; envH = (float)h; envP = (float)p; }
int m_link(const char *cmd, char *out) { char c[3] = {cmd[0], cmd[1], 0}; bool num = true; char r[200]; memset(r, 0x55, sizeof r); if (!gb16LinkCommand(r, c, cmd + 2, &num)) return 0; if (strlen(r) > 78) return -1; strcpy(out, r); return 1; }
void m_nv(int cut) { nvCut = cut; } void m_nvwipe() { nNV = 0; } int m_nvcount() { int b = 0; for (int i = 0; i < nNV; i++) b += (NV[i].n + 15) / 16; return nNV * 1000 + b; }
int m_factory(double z0, double z1, int d0, int d1) { gb16_factory_t r = {GB16_FACTORY_MAGIC, {(float)z0, (float)z1}, {d0, d1}}; static gb16_factory_fs_t f; for (int i = 0; i < 180; i++) (&f.tab[0][0][0])[i] = (int16_t)i; f.grad[1][2] = 2.5f; f.trim[0] = 7;
  gb16NvWrite(GB16_NV_FACTORY, &r, sizeof r); gb16NvWrite(GB16_NV_FACTORY_FS, &f, sizeof f); gb16_al_record_t a = {}; gb16NvWrite(GB16_NV_ALIGN, &a, sizeof a); int32_t v[2] = {3, 1}; gb16NvWrite(GB16_NV_RING, v, sizeof v); return (int)sizeof a; }
double m_fs(int i) { return i < 180 ? (&fs.tab[0][0][0])[i] : i == 180 ? fs.grad[1][2] : i == 181 ? fs.trim[0] : i == 182 ? ringDayLevel : (gb16FsPositionReached() ? 1 : 0); }
int m_enc_read(int a, double *d) { now_ms += 5; return gb16ReadAxisEncoder(a, d) ? 1 : 0; } int m_enc_code(int a) { return enc[a - 1].code; } int m_drv(int a) { return drvCode[a - 1]; }
double m_target(int a) { return gb16AxisTargetEncoderArcsec(a) / 3600.0; } double m_commanded(int a) { return gb16AxisCommandedArcsec(a) / 3600.0; } void m_heat(int f, double d) { gb16SetHeaterDuty(f, (float)d); }
int m_ow(int id, float *t) { return gb16OneWire(id, t); } int m_struct(float *v) { return gb16StructureTemps(v, v + 1, v + 2, v + 3); } double m_press() { return gb16PressureHpa(); } void m_tasks_off() { nT = 0; }
}
