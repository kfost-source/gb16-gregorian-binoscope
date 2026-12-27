// host.cpp -- the telescope's own code (gb16_onstepx_glue.cpp, gb16_align_onstepx_glue.cpp, gb16_align.c and the safety files), run on
// a PC on a simulated mount, for tests/test_chain.py.  The board and OnStepX are replaced in this file by simple stand-ins; the real
// functions are in gb16/gb16_board_glue.cpp and are tested in firmware/test/test_motor_interface.py.  SPDX-License-Identifier: GPL-3.0-or-later
#include "Arduino.h"
#include "../../../config/OnStepX.Config.gb16.h"
#define GB16_OW_M2_LEFT 0
#define GB16_OW_M2_RIGHT 1
#define GB16_NV_ALIGN 0
// ---- stand-ins for gb16_board_glue.cpp
float gb16AxisCommandedArcsec(int axis); float gb16AxisTargetEncoderArcsec(int axis); void gb16AxisSetRateOffset(int axis, float arcsecPerS); void gb16AxisSetBaseRate(int axis, float arcsecPerS);
bool gb16MountIsSlewing(); void gb16DisableBothMountDrivers(); void gb16EnableBothMountDrivers(); void gb16StopGotoAndTracking(); void gb16StopAxis2(); void gb16CancelGotoIfAltitude(); void gb16StartGoto(double raDeg, double decDeg); void gb16StartPark();
void gb16Buzz(); void gb16BuzzerOn(bool on); void gb16Report(const char *text); double gb16AltitudeDeg(); double gb16AzimuthDeg(); void gb16TargetAltAz(double raDeg, double decDeg, int j2000, double *alt, double *az);
bool gb16TimeValid(); double gb16JulianDateUT(); double gb16Latitude(); double gb16LongitudeEast(); float gb16PressureHpa(); float gb16TemperatureC(); bool gb16ReadAxisEncoder(int axis, double *degrees);
bool gb16Weather(float *t, float *rh); bool gb16OneWire(int id, float *t); void gb16SetHeaterDuty(int feature, float duty); bool gb16StructureTemps(float *t, float *gx, float *gy, float *gz); bool gb16FsPositionReached();
void gb16LoadRingLevels(int32_t *day, int32_t *night); void gb16SetParkAltAzIfUnset(double alt, double az); void gb16NvWrite(int area, const void *p, size_t n); bool gb16NvRead(int area, void *p, size_t n);
void analogWrite(int, int); int digitalRead(int);
extern "C" {
#include "gb16_core.h"
void gb16LoadFactoryRecord(gb16_fs_t *fs);
}
// ---- the code under test, unchanged
#include "gb16_onstepx_glue.cpp"
#include "gb16_align_onstepx_glue.cpp"
#include "gb16_link_onstepx_glue.cpp"

void gb16LastReport(char *o, int n) { snprintf(o, n, "0,0,"); } void gb16Diagnosis(char *o, int n) { snprintf(o, n, "0"); } void gb16NextReport(char *o, int n, uint32_t) { snprintf(o, n, "0,0,0,0,0"); }
// ---- the simulated mount --------------------------------------------------------------------------------------------------------
static const double AS = DEG_TO_RAD / 3600;
static struct { uint32_t period, next; void (*f)(); } T[16]; static int nT = 0; static uint32_t now_ms = 0;
uint8_t Tasks::add(uint32_t p, uint32_t, bool, uint8_t, void (*f)(), const char *) { T[nT] = {p, p, f}; nT++; return 1; } Tasks tasks;
static uint64_t rs = 1; static double rnd() { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (rs >> 11) / 9007199254740992.0; }
static double gauss(double s) { return s * sqrt(-2 * log(1 - rnd())) * cos(2 * M_PI * rnd()); }
static struct { double jd0, lat, lon, pr, tc, c[2], base[2], trim[2], cmd[2], phase[2][3], slewTo[2], slip; bool slewing, on, locked, dead[2]; int stops, buzz, refused; bool sound; double sounded; char report[120]; char nv[256]; size_t nvn; } M;
static double encErr(int a, double t) { return (32 * sin(t + M.phase[a][0]) + 8 * sin(2 * t + M.phase[a][1]) + 3 * sin(360 * t + M.phase[a][2])) * AS; }
// The azimuth encoder reads 0..360 (WRAPPED 1), as the IncOder does; a continuous reading (WRAPPED 0) must work as well.  gb16AxisAngle in the glue
// makes it continuous; up to rev M the jump at zero switched the motors off as if blocked.
#ifndef WRAPPED
#define WRAPPED 1
#endif
static double enc(int a) { double lsb = 2 * M_PI / 1048576, r = floor((M.c[a] + encErr(a, M.c[a]) + gauss(0.6 * AS)) / lsb + .5) * lsb; return a == 0 && WRAPPED ? r - 2 * M_PI * floor(r / (2 * M_PI)) : r; }
bool gb16ReadAxisEncoder(int axis, double *d) { if (M.dead[axis - 1]) return false; *d = enc(axis - 1) * RAD_TO_DEG; return true; }
bool gb16TimeValid() { return true; } double gb16JulianDateUT() { return M.jd0 + now_ms / 86400000.0; } double gb16Latitude() { return M.lat; } double gb16LongitudeEast() { return M.lon; }
float gb16PressureHpa() { return (float)M.pr; } float gb16TemperatureC() { return (float)M.tc; } bool gb16MountIsSlewing() { return M.slewing; }
void gb16AxisSetBaseRate(int a, float r) { M.base[a - 1] = r * AS; } void gb16AxisSetRateOffset(int a, float r) { M.trim[a - 1] = r * AS; }
float gb16AxisCommandedArcsec(int a) { return (float)(M.cmd[a - 1] / AS); }
float gb16AxisTargetEncoderArcsec(int a) { float v; if (gb16AlignTargetArcsec(a, &v)) return v; double d; gb16ReadAxisEncoder(a, &d); return (float)(d * 3600); }
void gb16StopGotoAndTracking() { M.slewing = false; M.base[0] = M.base[1] = M.trim[0] = M.trim[1] = 0; M.stops++; gb16AlignEnd(); }
void gb16DisableBothMountDrivers() { M.on = false; } void gb16EnableBothMountDrivers() { M.on = true; } void gb16StopAxis2() { M.base[1] = 0; } void gb16CancelGotoIfAltitude() { M.slewing = false; } void gb16StartPark() {}
void gb16Buzz() { M.buzz++; } void gb16BuzzerOn(bool on) { M.sound = on; } void gb16Report(const char *t) { snprintf(M.report, sizeof M.report, "%s", t); }
// where OnStepX believes it points: through the hook it will have in Transform
double gb16AltitudeDeg() { double z = enc(0), a = enc(1); gb16MountToObserved(&z, &a); return a * RAD_TO_DEG; }
double gb16AzimuthDeg() { double z = enc(0), a = enc(1); gb16MountToObserved(&z, &a); return z * RAD_TO_DEG; }
static void where(double ra, double dec, double *z, double *a) { gb16_al_site_t s = alSite(); gb16_al_horizontal(ra * DEG_TO_RAD, dec * DEG_TO_RAD, gb16JulianDateUT(), &s, z, a); }
void gb16TargetAltAz(double ra, double dec, int, double *alt, double *az) { double z, a; where(ra, dec, &z, &a); *alt = a * RAD_TO_DEG; *az = z * RAD_TO_DEG; }
void gb16StartGoto(double ra, double dec) { double z, a; where(ra, dec, &z, &a); if (!gb16ObservedToMount(&z, &a)) return; double e[2] = {enc(0), enc(1)};
  M.slewTo[0] = M.c[0] + remainder(z - e[0], 2 * M_PI) + gauss(8 * AS); M.slewTo[1] = M.c[1] + a - e[1] + gauss(8 * AS); M.slewing = true; }      // open loop: ends some arcseconds off
bool gb16Weather(float *t, float *rh) { *t = 10; *rh = 50; return true; } bool gb16OneWire(int, float *t) { *t = 10; return true; } void gb16SetHeaterDuty(int, float) {} bool gb16StructureTemps(float *, float *, float *, float *) { return false; }
bool gb16FsPositionReached() { return true; } void gb16LoadRingLevels(int32_t *, int32_t *) {} void gb16SetParkAltAzIfUnset(double, double) {} void gb16LoadFactoryRecord(gb16_fs_t *) {}
void gb16NvWrite(int, const void *p, size_t n) { memcpy(M.nv, p, n); M.nvn = n; } bool gb16NvRead(int, void *p, size_t n) { if (M.nvn != n) return false; memcpy(p, M.nv, n); return true; }
void analogWrite(int, int) {} void pinMode(int, int) {} void digitalWrite(int, int) {} void digitalWriteFast(uint8_t, int) {} int digitalReadFast(uint8_t) { return 0; } void delayNanoseconds(int) {}
static bool loopOpen = false;
int digitalRead(int pin) { return pin == GB16_LOOP_PIN ? (loopOpen ? HIGH : LOW) : pin == GB16_ANVIL_PIN ? (M.locked ? HIGH : LOW) : LOW; } uint32_t millis() { return now_ms; }

extern "C" {
void h_init(int seed, double jd, double lat, double lon, double az, double alt) {
  memset(&M, 0, sizeof M); nT = 0; now_ms = 0; rs = 88172645463325252ULL ^ ((uint64_t)seed * 0x9E3779B97F4A7C15ULL); for (int i = 0; i < 20; i++) rnd();
  M.jd0 = jd; M.lat = lat; M.lon = lon; M.pr = 850; M.tc = 5; M.on = true; M.c[0] = az; M.c[1] = alt; for (auto &q : M.phase) for (double &x : q) x = 2 * M_PI * rnd();
  M.locked = false; gb16Init(); gb16AlignInit(); }
void h_phase(double *p) { memcpy(p, M.phase, sizeof M.phase); }
void h_push(double c0, double c1) { gb16AlignEnd(); M.c[0] = c0; M.c[1] = c1; }
void h_restart(double days) { char nv[256]; size_t n = M.nvn; memcpy(nv, M.nv, sizeof nv); M.jd0 += days + now_ms / 86400000.0; now_ms = 0; nT = 0; memset(&al, 0, sizeof al); memcpy(M.nv, nv, sizeof nv); M.nvn = n; M.base[0] = M.base[1] = M.trim[0] = M.trim[1] = 0; M.slewing = false; gb16Init(); gb16AlignInit(); }
void h_run(int ms) {                                                            // 5 ms at a time
  for (int t = 0; t < ms; t += 5) {
    now_ms += 5;
    if (M.slewing) { double v = 2 * DEG_TO_RAD * .005, d0 = M.slewTo[0] - M.c[0], d1 = M.slewTo[1] - M.c[1], b = fmax(fabs(d0), fabs(d1)), f = b > v ? v / b : 1; if (M.on) { M.c[0] += d0 * f * (1 - M.slip); M.c[1] += d1 * f * (1 - M.slip); M.cmd[0] += d0 * f; M.cmd[1] += d1 * f; } if (f == 1) M.slewing = false; }
    else for (int a = 0; a < 2; a++) { double d = (M.base[a] + M.trim[a]) * .005; M.cmd[a] += d; if (M.on) M.c[a] += d * (1 - M.slip); }
    for (int i = 0; i < nT; i++) if ((int32_t)(now_ms - T[i].next) >= 0) { T[i].next += T[i].period; T[i].f(); }
    if (M.sound) M.sounded += 5;
  } }
// a frame as OnStepX's command buffer takes it: spaces dropped, 79 characters with ':' and '#'.  0 = no answer
int h_frame(const char *in, char *out) {
  char f[80]; int n = 0; for (const char *c = in; *c; c++) { if (*c == ' ' || *c == '\r' || *c == '\n') continue; if (n > 78) return 0; f[n++] = *c; } f[n] = 0;
  if (n < 3 || f[0] != ':' || f[n - 1] != '#') return 0;
  // then as OnStepX: two letters and the rest, a reply of 80, "0" or "1" without '#' unless the handler says otherwise
  f[n - 1] = 0; char command[3] = {f[1], f[2], 0}; bool numeric = true; char r[400]; memset(r, 0x55, sizeof r); r[0] = 0;
  if (!gb16LinkCommand(r, command, n > 4 ? f + 3 : "", &numeric) || numeric) return 0;
  if (strlen(r) > 78 || r[80] != 0x55) return -1; strcpy(out, r); return 1; }
void h_state(double *v) { v[0] = M.c[0]; v[1] = M.c[1]; v[2] = M.slewing ? 0 : (M.base[0] + M.trim[0]); v[3] = M.slewing ? 0 : (M.base[1] + M.trim[1]); v[4] = M.jd0 + now_ms / 86400000.0; v[5] = M.stops; v[6] = M.slewing; v[7] = tl[0].state + tl[1].state; }
const char *h_report() { return M.report; }
double h_sounded() { double s = M.sounded; M.sounded = 0; return s; }                 // ms the buzzer was on since the last call
void h_stop() { gb16StopRequest(); gb16StopGotoAndTracking(); }
void h_dead(int axis, int dead) { M.dead[axis - 1] = dead != 0; }
void h_drive(float r) { gb16AxisSetBaseRate(1, r); }
void h_loop(int open) { loopOpen = open != 0; } int h_on() { return M.on; }
void h_fault(double slip, int locked) { M.slip = slip; M.locked = locked != 0; }
}
