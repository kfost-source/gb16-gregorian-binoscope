// Arduino.h -- a stand-in for the Arduino core on a PC, only for tests/test_chain.py.  SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define ON -1
#define OFF -2
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define INPUT 0
#define DEG_TO_RAD 0.017453292519943295
#define RAD_TO_DEG 57.29577951308232
void pinMode(int, int); void digitalWrite(int, int); void digitalWriteFast(uint8_t, int); int digitalReadFast(uint8_t); void delayNanoseconds(int); uint32_t millis(); 
struct Tasks { uint8_t add(uint32_t period, uint32_t duration, bool repeat, uint8_t priority, void (*callback)(), const char *name); }; extern Tasks tasks;
