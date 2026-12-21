// Celera Motion (Zettlex) IncOder inductive angle encoders, BiSS-C single turn (product option BIS3)
//
// Copyright (C) 2026 the GB-16 authors
//
// This file is part of a modified version of OnStepX and of the OnStep Smart Web Server, Copyright (C) Howard Dutton,
// and is derived from src/lib/encoder/bissc/Jtw24.cpp of those programs.
//
// This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public
// License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later
// version.  This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the
// implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for more
// details.  You should have received a copy of the GNU General Public License along with this program.  If not, see
// <https://www.gnu.org/licenses/>.

#include "IncOder.h"

#ifdef HAS_INCODER_BIS3

#include <stdio.h>

// the IncOder accepts a BiSS clock of 600 kHz to 2 MHz only
#if BISSC_CLOCK_RATE_KHZ < 600 || BISSC_CLOCK_RATE_KHZ > 2000
  #error "Configuration (Config.h): INCODER_BIS3 needs BISSC_CLOCK_RATE_KHZ from 600 to 2000, use 1000"
#endif

// the encoder answers after 12 clock cycles; the library must wait at least that long for the start bit
#if BISSC_ACK_PHASE < 14
  #error "Configuration (Config.h): INCODER_BIS3 needs BISSC_ACK_PHASE of 14 or more, the default is 20"
#endif

// initialize BiSS-C encoder
IncOderBis3::IncOderBis3(int16_t axis, int16_t maPin, int16_t sloPin) {
  if (axis < 1 || axis > 9) return;

  this->axis = axis;

  this->maPin = maPin;
  this->sloPin = sloPin;

  snprintf(encoderName, sizeof(encoderName), "INCODER Ax%d", axis);

  // the position field of the frame is 22 bits whatever the resolution of the encoder (the unused low bits are 0),
  // so there are 4194304 counts a turn: 11650.844444 counts a degree
  encoderBits = 22;
  encoderMultiTurnBits = 0;

  // nE is 1 when the position is valid and nW is always 1: both are active low,
  // which is what encoderErrInvert = true and encoderWrnInvert = true (the defaults of the base class) mean
}

// BiSS-C 6-bit CRC of 24 bit data (22 position + 2 err/wrn)
uint8_t IncOderBis3::crc6(uint64_t data) {
  uint8_t crc;
  uint64_t idx;
  idx = ((data >> 18) & 0b111111);
  crc = ((data >> 12) & 0b111111);
  idx = crc ^ CRC6[idx];
  crc = ((data >> 6) & 0b111111);
  idx = crc ^ CRC6[idx];
  crc = (data & 0b111111);
  idx = crc ^ CRC6[idx];
  crc = CRC6[idx];
  return (~crc & 0b111111);
}

#endif
