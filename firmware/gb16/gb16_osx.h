// gb16_osx.h -- what gb16_board_glue.cpp asks of OnStepX, and nothing else.  On the telescope: gb16_osx_port.cpp.  On a PC: test/host_motor/fake_onstepx.cpp.
// Axis 1 = azimuth, 2 = altitude.  Angles in degrees and rates in arcsec/s unless the name says otherwise.  SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>
void osxBegin();                               // once: position trusted, not parked, limits in force
void osxPower(bool on);                        // both mount motors, OnStepX's own idea of it
bool osxPowered();                             // either of them
bool osxMotorFault();
double osxMotorDeg(int axis);                  // steps sent since the start, in degrees; must not jump when a position is set
void osxSetAxisDeg(int axis, double deg);      // tell OnStepX where the axis is; nothing moves
void osxSetSyncRate(int axis, float arcsecPerS);
bool osxGotoActive();
bool osxMoving();                              // go-to, park, home, a guide faster than 2x, or an axis still slowing down
bool osxGuiding();                             // any guide or handset movement, slow ones too
double osxToGoDeg(int axis);                   // of the go-to that is running
void osxAbort();                               // go-to, park and guides, both axes; slows down by itself
void osxStopAxis2();
bool osxTracking();
void osxSetTracking(bool on);
void osxTrackRates(double *rate, double *dra, double *ddec);   // sidereal units; 1, 0, 0 = stars
const char *osxGotoStart(double raRad, double decRad);         // 0 = started, else the reason
const char *osxParkStart(double azDeg, double altDeg);         // mount coordinates
void osxUnpark();
bool osxTimeReady();
double osxJdUt(); double osxLatDeg(); double osxLonEastDeg();
void osxWeather(float *t, float *rh, float *p);                // NAN = not known
float osxSpotTemperature(int channel);                         // OnStepX's DS18B20 channel 1 to 7 = FEATUREn_TEMP; NAN = not known
int osxNvPut(const char *name, const void *p, int n);          // 0 = done
int osxNvGet(const char *name, void *p, int n);                // 0 = exactly n bytes found
void osxLog(const char *text);
