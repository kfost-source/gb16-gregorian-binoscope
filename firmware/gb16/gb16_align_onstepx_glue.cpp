// gb16_align_onstepx_glue.cpp -- binds gb16_align.c (star alignment, mount side) to OnStepX 10.30b on the Teensy.
// Compiled and run on a PC against star_align/tests/host/host.cpp; not compiled for the Teensy (H-FM-1).  Names marked H-020 are to be checked against the
// OnStepX source before the first build.  Read on 21 December 2026 in the current source: Transform::observedPlaceToMount and
// Transform::mountToObservedPlace (src/telescope/mount/coordinates/Transform.cpp) are the two places where the pointing model
// is applied; for an ALTAZM mount axis 1 is coord->z and axis 2 is coord->a.  The logic it calls is host-tested
// (firmware/star_align/tests/test_align.c).  SPDX-License-Identifier: GPL-3.0-or-later
#include <Arduino.h>
extern "C" {
#include "gb16_core.h"
#include "gb16_align.h"
}
#if GB16_STAR_ALIGN == ON

static gb16_al_t al;
static gb16_al_site_t alSite() { return {gb16Latitude() * DEG_TO_RAD, gb16LongitudeEast() * DEG_TO_RAD, gb16PressureHpa(), gb16TemperatureC()}; }   // H-020: site; BME280

// ---- the pointing model, for every go-to from every source ------------------------------------------------------------
// H-020: called at the top of the two Transform functions; when they return true OnStepX's own align model is skipped.
// "Mount" coordinates are then the readings of the two absolute encoders, so ALIGN_MODEL_MEMORY and OnStepX's own star
// alignment (:A1# ... :A9#) stay unused.
bool gb16ObservedToMount(double *z, double *a) {
  double ea, ee;
  if (!al.have_model || !gb16_al_to_enc(al.p, *z, *a, &ea, &ee)) return false;
  *z = ea; *a = ee; return true;
}
bool gb16MountToObserved(double *z, double *a) {
  if (!al.have_model) return false;
  double az, alt; gb16_al_to_sky(al.p, *z, *a, &az, &alt); *z = az; *a = alt; return true;
}

// ---- while the page runs an alignment -----------------------------------------------------------------------------------
// The axes are DRIVEN at the rate the target moves and the tracking loop (30 arcsec/s at most) only trims what is left: a sweep is
// 1800 arcsec/s.  H-020, two places: (1) gb16AxisTargetEncoderArcsec returns gb16AlignTargetArcsec's value when that returns true;
// (2) Mount::update(), called once a second, must leave the rates to gb16AxisSetBaseRate while gb16AlignActive() is true, or it
// would put its own tracking rate back in the middle of a sweep (axis1/axis2.setSynchronizedFrequency).
void gb16StopAll(); bool gb16MotorsOff(); const char *gb16MotorsOffWhy(); extern "C" int gb16ResumeRequest(); extern "C" void gb16StopRequest();
extern "C" int gb16GotoRequest(double ra, double dec, int coordsJ2000, int isPark, int source);                            // gb16_onstepx_glue.cpp
bool gb16AlignActive() { return al.have_star && al.have_model && !al.want_goto && al.start_ms <= 0 && !gb16MountIsSlewing(); }
bool gb16AlignTargetArcsec(int axis, float *arcsec) {
  gb16_al_site_t s = alSite(); double ea, ee;
  if (!gb16AlignActive() || !gb16_al_target(&al, gb16JulianDateUT(), &s, &ea, &ee)) return false;
  double deg = (axis == 1 ? ea : ee) * RAD_TO_DEG, now;
  extern bool gb16AxisAngle(int axis, double *degrees);        // continuous: the azimuth target is taken in the turn the axis is in
  if (axis == 1 && gb16AxisAngle(1, &now)) deg = now + remainder(deg - now, 360.0);
  *arcsec = (float)(deg * 3600.0); return true;
}
bool gb16AlignWarning() { return gb16AlignActive() && al.hold_ms > 0; }        // the buzzer itself is switched in one place only: gb16Warn10ms
bool gb16AlignMoving() { return gb16AlignActive() && gb16_al_moving(&al); }
static void gb16Align100ms() {
  bool slewing = gb16MountIsSlewing();
  if (al.want_goto) {
    al.want_goto = 0;                                     // Sun, anvil, slew cap and the 2 s warning are all in the usual gate; it takes degrees
    if (gb16GotoRequest(al.ra * RAD_TO_DEG, al.dec * RAD_TO_DEG, 0, 0, GB16_SRC_REMOTE) != 0) { al.have_star = 0; al.refused = 1; }
    else { al.start_ms = GB16_AL_START_MS; al.landing = 1; }   // not there yet, although nothing moves during the warning
  } else if (al.start_ms > 0) al.start_ms = slewing ? 0 : al.start_ms - 100;
  if (gb16AlignActive()) {
    gb16_al_site_t s = alSite(); double va, ve;
    extern bool gb16AxisAngle(int axis, double *degrees); double ea, ee;
    if (al.landing && gb16AxisAngle(1, &ea) && gb16AxisAngle(2, &ee)) gb16_al_land(&al, ea * DEG_TO_RAD, ee * DEG_TO_RAD, gb16JulianDateUT(), &s);
    if (gb16_al_rate(&al, gb16JulianDateUT(), &s, &va, &ve)) { gb16AxisSetBaseRate(1, (float)(va * RAD_TO_DEG * 3600.0)); gb16AxisSetBaseRate(2, (float)(ve * RAD_TO_DEG * 3600.0)); }
    gb16_al_tick(&al, 100);                               // the 1 Hz Sun check and the stall detector stay in force during sweeps
  }
  if (al.want_save) { al.want_save = 0; gb16_al_record_t r; gb16_al_pack(&al, &r); gb16NvWrite(GB16_NV_ALIGN, &r, sizeof r); }   // H-020: NV area
}
// H-020: MUST be called by gb16StopGotoAndTracking (Sun, stall), gb16StopRequest (:Q#), a park, the handset and any go-to that did not come
// from here; without it the axes would go on being driven after a stop
void gb16AlignEnd() {
  if (al.have_star) { gb16AxisSetBaseRate(1, 0.0f); gb16AxisSetBaseRate(2, 0.0f); al.refused = 1; }        // told to the page once
  al.have_star = 0; al.want_goto = 0; al.start_ms = 0; al.landing = 0; al.to[0] = al.off[0]; al.to[1] = al.off[1]; al.hold_ms = 0; al.speed = 0;
}

// H-020: command channel, reached from the ESP32 only: ":XA<command>#", answer up to '#'; the reply buffer of OnStepX holds 80
void gb16AlignCommand(const char *cmd, char *reply, int n) {
  double ea = 0, ee = 0; gb16_al_site_t s = alSite();
  if (cmd[0] == 'H' && !cmd[1]) { gb16StopRequest(); gb16StopAll(); al.refused = 0; snprintf(reply, n, "K"); return; }     // Stop button: everything stands still
  if (cmd[0] == 'R' && !cmd[1]) { int r = gb16ResumeRequest(); al.refused = 0; snprintf(reply, n, r == 2 ? "Ea cage clamp is open or the red lock is in; the motors stay off" : r ? "Ean axis encoder does not answer; the motors stay off" : "K"); return; }
  if (gb16MotorsOff() && strchr("STOX", cmd[0])) { snprintf(reply, n, "Ethe motors are off: %s", gb16MotorsOffWhy()); return; }
  extern bool gb16AxisAngle(int axis, double *degrees);
  if (!gb16AxisAngle(1, &ea) || !gb16AxisAngle(2, &ee)) { snprintf(reply, n, "Ean axis encoder does not answer"); return; }
  if (!gb16TimeValid()) { snprintf(reply, n, "Ethe telescope has no date and time yet"); return; }
  gb16_al_command(&al, cmd, ea * DEG_TO_RAD, ee * DEG_TO_RAD, (gb16JulianDateUT() - 2440587.5) * 86400000.0, gb16MountIsSlewing() ? 0 : 1, &s, reply, n);
  // stop also ends a go-to that is running or waiting for its 2 s warning, not only an offset; the page or the camera is told by the next answer
  if (cmd[0] == 'X' && !cmd[1] && (al.want_goto || al.start_ms > 0 || gb16MountIsSlewing())) { gb16StopRequest(); gb16StopAll(); }
  // a sweep reaches up to 15 degrees from the star the go-to gate approved: check its whole path against the Sun before it moves
  double az0, alt0, az1, alt1;
  if (cmd[0] == 'O' && gb16_al_moving(&al) && gb16_al_path(&al, gb16JulianDateUT(), &s, &az0, &alt0, &az1, &alt1) &&
      gb16_sun_path_altaz(gb16JulianDateUT(), gb16Latitude(), gb16LongitudeEast(), alt0 * RAD_TO_DEG, az0 * RAD_TO_DEG, alt1 * RAD_TO_DEG, az1 * RAD_TO_DEG, 0) != 1) {
    gb16_al_command(&al, "X", 0, 0, 0, 1, &s, reply, n); snprintf(reply, n, "Etoo close to the Sun");
  }
}
void gb16AlignInit() {                                    // H-020: after gb16Init()
  gb16_al_record_t r; gb16_al_init(&al);
  if (gb16NvRead(GB16_NV_ALIGN, &r, sizeof r)) gb16_al_unpack(&al, &r);
  tasks.add(100, 0, true, 3, gb16Align100ms, "gb16al");
}
#endif
