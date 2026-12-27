// gb16_board.h -- everything the telescope's own code (gb16_onstepx_glue.cpp, gb16_align_onstepx_glue.cpp) needs from the board and from OnStepX.
// Written in gb16_board_glue.cpp; the calls into OnStepX itself are all in gb16_osx_port.cpp.  SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <Arduino.h>
#if __has_include("../Common.h")      // in OnStepX these files lie in src/gb16 (apply_gb16.py); on a PC the test gives the settings itself
  #include "../Common.h"
  #include "../lib/tasks/OnTask.h"
#endif
#if !defined(ON) || !defined(OFF) || !defined(GB16_TRACK_LOOP) || !defined(GB16_SAFETY_LOOP) || !defined(GB16_STAR_ALIGN)
  #error "GB-16: the settings are not visible here.  Every '== ON' below would compare 0 with 0 and be true."
#endif
#include "gb16_hooks.h"
// these ten stand in the settings and in gb16_core.h; the plain C files see only gb16_core.h, so that one counts.  apply_gb16.py refuses if they differ
#ifndef GB16_CORE_H
#undef GB16_TL_KP
#undef GB16_TL_KI
#undef GB16_DEW_MARGIN_K
#undef GB16_DEW_OVER_K
#undef GB16_DEW_KP
#undef GB16_DEW_KI
#undef GB16_DEW_FAILSAFE_DUTY
#undef GB16_DEW_PERIOD_S
#undef GB16_FS_T_MIN_C
#undef GB16_FS_T_STEP_C
#endif
extern "C" {
#include "gb16_core.h"
#include "gb16_hw.h"
}
// one-wire sensors
#ifndef GB16_OW_M2_LEFT
  #define GB16_OW_M2_LEFT  0
  #define GB16_OW_M2_RIGHT 1
#endif
// stored records
#ifndef GB16_NV_ALIGN
  #define GB16_NV_ALIGN    0
#endif
#define GB16_NV_FACTORY  1
#define GB16_NV_RING     2
#define GB16_NV_FACTORY_FS 3

// ---- used by the other gb16 files
float gb16AxisCommandedArcsec(int axis); float gb16AxisTargetEncoderArcsec(int axis);
void gb16AxisSetRateOffset(int axis, float arcsecPerS); void gb16AxisSetBaseRate(int axis, float arcsecPerS);
bool gb16MountIsSlewing(); void gb16DisableBothMountDrivers(); void gb16EnableBothMountDrivers();
void gb16StopGotoAndTracking(); void gb16StopAxis2(); void gb16CancelGotoIfAltitude();
void gb16StartGoto(double raDeg, double decDeg); void gb16StartPark();                       // equinox of date
void gb16Buzz(); void gb16BuzzerOn(bool on); void gb16Report(const char *text);
double gb16AltitudeDeg(); double gb16AzimuthDeg(); void gb16TargetAltAz(double raDeg, double decDeg, int j2000, double *alt, double *az);
bool gb16TimeValid(); double gb16JulianDateUT(); double gb16Latitude(); double gb16LongitudeEast(); float gb16PressureHpa(); float gb16TemperatureC();
bool gb16ReadAxisEncoder(int axis, double *degrees);
bool gb16Weather(float *t, float *rh); bool gb16OneWire(int id, float *t); void gb16SetHeaterDuty(int feature, float duty);
bool gb16StructureTemps(float *t, float *gx, float *gy, float *gz); bool gb16FsPositionReached();
void gb16LoadRingLevels(int32_t *day, int32_t *night); void gb16SetParkAltAzIfUnset(double alt, double az);
void gb16NvWrite(int area, const void *p, size_t n); bool gb16NvRead(int area, void *p, size_t n);
extern "C" void gb16LoadFactoryRecord(gb16_fs_t *fs);
void gb16LastReport(char *out, int n);                          // ":XM#": number, age in s, text
void gb16NextReport(char *out, int n, uint32_t after);           // ":XE<number>#": for the event log on the web server
void gb16Diagnosis(char *out, int n);                           // ":XD#": both encoders and both drivers, for the first tests on the bench

// ---- written in the other gb16 files
void gb16Init(); void gb16AlignInit(); void gb16StopAll(); void gb16AlignEnd(); bool gb16AlignActive(); bool gb16MotorsOff();
bool gb16AlignTargetArcsec(int axis, float *arcsec);
bool gb16AxisAngle(int axis, double *degrees); void gb16DriverFaultStop(const char *why);
extern "C" void gb16StopRequest(); extern "C" float gb16Axis2RateFilter(float rate);
extern "C" int gb16GotoRequest(double ra, double dec, int coordsJ2000, int isPark, int source);
