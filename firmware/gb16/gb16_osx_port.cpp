// gb16_osx_port.cpp -- gb16_osx.h on OnStepX 10.30b (commit 7a73235f).  The only GB-16 file that uses OnStepX's own classes: when a later version
// renames something, this is the file to change.  Names read in the source on 26 December 2026.  SPDX-License-Identifier: GPL-3.0-or-later
#if __has_include("../Common.h")      // not compiled on a PC
#include "gb16_board.h"
#include "gb16_osx.h"
#include "../lib/nv/Nv.h"
#include "../libApp/weather/Weather.h"
#include "../libApp/temperature/Temperature.h"
#include "../telescope/Telescope.h"
#include "../telescope/mount/Mount.h"
#include "../telescope/mount/coordinates/Transform.h"
#include "../telescope/mount/goto/Goto.h"
#include "../telescope/mount/guide/Guide.h"
#include "../telescope/mount/home/Home.h"
#include "../telescope/mount/limits/Limits.h"
#include "../telescope/mount/park/Park.h"
#include "../telescope/mount/site/Site.h"
#include "../telescope/mount/startupAuthority/StartupAuthority.h"

#ifndef DS1820_DEVICES_PRESENT
#error "GB-16: put #define DS1820_DEVICES_PRESENT into Config.h, or no temperature sensor is ever read"
#endif
static_assert(TASKS_MAX >= 48, "GB-16: 12 tasks of its own; set TASKS_MAX to 48 or more");
static Axis &ax(int axis) { return axis == 1 ? axis1 : axis2; }

void osxBegin() {
  osxUnpark();                                                  // the encoders know where the tube is; OnStepX must not restore a stored position
  startupAuthority.setTrusted(true);
}
void osxUnpark() { if (park.state != PS_UNPARKED) park.reset(); }
void osxPower(bool on) { if (on) startupAuthority.setTrusted(true); mount.enable(on); }        // a motor fault takes OnStepX's trust away
bool osxPowered() { return axis1.isEnabled() || axis2.isEnabled(); }
bool osxMotorFault() { return mount.motorFault(); }
double osxMotorDeg(int axis) { return ax(axis).getMotorPositionSteps() / ax(axis).getStepsPerMeasure() * RAD_TO_DEG; }
void osxSetAxisDeg(int axis, double deg) { ax(axis).setInstrumentCoordinate(deg * DEG_TO_RAD); }
void osxSetSyncRate(int axis, float r) { ax(axis).setSynchronizedFrequency((float)(r / 3600.0 * DEG_TO_RAD)); }

bool osxGotoActive() { return goTo.state != GS_NONE; }
bool osxMoving() { return goTo.state != GS_NONE || mount.isSlewing() || guide.active() || park.state == PS_PARKING || home.state == HS_HOMING; }
bool osxGuiding() { return guide.state != GU_NONE; }
double osxToGoDeg(int axis) { return (ax(axis).getTargetCoordinate() - ax(axis).getInstrumentCoordinate()) * RAD_TO_DEG; }
void osxAbort() { if (goTo.state != GS_NONE) goTo.abort(); guide.stopPulseGuides(); if (guide.state != GU_NONE) guide.abort(); if (goTo.state == GS_NONE && mount.isSlewing()) { axis1.autoSlewAbort(); axis2.autoSlewAbort(); } }
void osxStopAxis2() { guide.stopAxis2(GA_BREAK, true); }
bool osxTracking() { return mount.isTracking(); }
void osxSetTracking(bool on) { if (mount.isTracking() != on) mount.tracking(on); }
void osxTrackRates(double *rate, double *dra, double *ddec) { *rate = mount.trackingRate; *dra = mount.trackingRateOffsetRA; *ddec = mount.trackingRateOffsetDec; }

static const char *why(CommandError e) {
  switch (e) {
    case CE_NONE: return 0;
    case CE_SLEW_ERR_BELOW_HORIZON: return "Below the horizon: go-to refused";
    case CE_SLEW_ERR_ABOVE_OVERHEAD: case CE_SLEW_ERR_OUTSIDE_LIMITS: return "Outside the limits: go-to refused";
    case CE_SLEW_ERR_IN_STANDBY: return "Motors or time not ready: go-to refused";
    case CE_SLEW_ERR_HARDWARE_FAULT: return "A motor driver reports a fault: go-to refused";
    case CE_SLEW_IN_SLEW: case CE_SLEW_IN_MOTION: return "Still moving: go-to refused";
    default: return "Go-to refused";
  }
}
const char *osxGotoStart(double ra, double dec) {
  osxUnpark();
  Coordinate c = {}; c.r = ra; c.d = dec; c.pierSide = PIER_SIDE_NONE;
  return why(goTo.request(c, PSS_EAST_ONLY, true));             // native: OnStepX adds refraction, then our hook in Transform the pointing model
}
const char *osxParkStart(double azDeg, double altDeg) {
  osxUnpark();
  Coordinate c = {}; c.z = azDeg * DEG_TO_RAD; c.a = altDeg * DEG_TO_RAD; transform.horToEqu(&c);
  park.settings.position.h = c.h; park.settings.position.d = c.d; park.settings.position.pierSide = PIER_SIDE_EAST; park.settings.saved = true;
  return why(park.request());
}

bool osxTimeReady() { return site.isDateTimeReady(); }
double osxJdUt() { JulianDate j = site.getDateTime(); return j.day + j.hour / 24.0; }
double osxLatDeg() { return site.location.latitude * RAD_TO_DEG; }
double osxLonEastDeg() { return -site.location.longitude * RAD_TO_DEG; }                    // OnStepX counts west as positive
void osxWeather(float *t, float *rh, float *p) { *t = weather.getTemperature(); *rh = weather.getHumidity(); *p = weather.getPressure(); }
float osxSpotTemperature(int ch) {                              // a channel without a sensor would answer with the outside air
  static const uint64_t set[8] = {0, (uint64_t)FEATURE1_TEMP, (uint64_t)FEATURE2_TEMP, (uint64_t)FEATURE3_TEMP, (uint64_t)FEATURE4_TEMP,
                                  (uint64_t)FEATURE5_TEMP, (uint64_t)FEATURE6_TEMP, (uint64_t)FEATURE7_TEMP};
  return ch < 1 || ch > 7 || set[ch] == (uint64_t)OFF ? NAN : temperature.getChannel(ch);
}
int osxNvPut(const char *name, const void *p, int n) { return nv().kv().put(name, p, (uint16_t)n) == KvPartition::Status::Ok ? 0 : 1; }
int osxNvGet(const char *name, void *p, int n) { uint16_t got = 0; return nv().kv().get(name, p, (uint16_t)n, got) == KvPartition::Status::Ok && got == n ? 0 : 1; }
void osxLog(const char *t) { VF("MSG: GB16, "); VL(t); (void)t; }

int gb16HookError(int r) {                                      // what the caller of a refused go-to gets
  switch (r) {
    case 2: return CE_SLEW_ERR_OUTSIDE_LIMITS; case 3: case 5: return CE_SLEW_ERR_IN_STANDBY; case 4: return CE_SLEW_ERR_HARDWARE_FAULT; case 6: return CE_SLEW_ERR_BELOW_HORIZON;
    default: return CE_SLEW_ERR_UNSPECIFIED;
  }
}
#endif
