// gb16_hooks.h -- the calls that firmware/apply_gb16.py puts into OnStepX's own files.  Written in gb16_board_glue.cpp.  SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
void gb16Begin();                                    // setup(), just before telescope.ready = true.  Until then no mount motor can be switched on
bool gb16MotorsMayRun();                             // Mount::enable, StepDirMotor::enable and ::calibrateDriver (axes 1 and 2): false = leave them off
float gb16RateHook(int axis, float radPerS);         // Mount::update: OnStepX's tracking rate in, the rate to use out
int gb16GotoHook(double raRad, double decRad);       // Goto::request: -1 = our own start, go on; 0 = taken over (starts after the warning); > 0 = refused
int gb16ParkHook();                                  // Park::request: the same
bool gb16UnparkHook(bool track);                     // Park::restore: false = motors off
int gb16HomeHook();                                  // Home::request, and any other go-to in mount coordinates: the same
int gb16HookError(int r);                             // a refusal above as an OnStepX CommandError (gb16_osx_port.cpp)
bool gb16GuideHook(int axis, int dir);               // Guide::validate: may a handset key or a guide command move this axis?  dir -1, 1, 0 = both ways
void gb16StopHook();                                 // :Q#
bool gb16ObservedToMount(double *z, double *a);      // Transform: true = the star alignment's model has been applied, skip OnStepX's own
bool gb16MountToObserved(double *z, double *a);
bool gb16LinkCommand(char *reply, const char *command, const char *parameter, bool *numericReply);     // Telescope::command
