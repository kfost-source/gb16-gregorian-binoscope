// Celera Motion (Zettlex) IncOder inductive angle encoders, BiSS-C single turn (product option BIS3)
//
// Copyright (C) 2026 the GB-16 authors
//
// This file is part of a modified version of OnStepX and of the OnStep Smart Web Server, Copyright (C) Howard Dutton,
// and is derived from src/lib/encoder/bissc/Jtw24.h of those programs.
//
// This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public
// License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later
// version.  This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the
// implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for more
// details.  You should have received a copy of the GNU General Public License along with this program.  If not, see
// <https://www.gnu.org/licenses/>.
#pragma once

#include "Bissc.h"

#ifdef HAS_INCODER_BIS3

  // The frame, from the IncOder product guide (Midi Ultra, rev. 4.11.10, section 5.8.2):
  //
  //   Ack (12 clock cycles), Start, CDS, D21 .. D0, nE, nW, CRC5 .. CRC0
  //
  //   D21..D0  position, most significant bit first.  The field is always 22 bits; an encoder of lower resolution
  //            sets the low bits to 0 (a 20 bit encoder: D1 = D0 = 0), so one turn is always 4 194 304 counts here
  //   nE       1 = position valid
  //   nW       always 1
  //   CRC      6 bits over the 24 bits before it, polynomial 0x43 (x^6 + x + 1), start value 0, sent inverted
  //
  //   clock 600 kHz to 2 MHz: set BISSC_CLOCK_RATE_KHZ to 1000 in Config.h (the library's default of 4000 is too fast)

  class IncOderBis3 : public Bissc {
    public:
      // initialize BiSS-C encoder
      IncOderBis3(int16_t axis, int16_t maPin, int16_t sloPin);

    private:

      // BiSS-C 6-bit CRC of 24 bit data (22 position + 2 err/wrn)
      uint8_t crc6(uint64_t data);

      // BiSS-C 6-bit CRC table (x^6 + x^1 + 1)
      uint8_t CRC6[64] = {
        0x00, 0x03, 0x06, 0x05, 0x0C, 0x0F, 0x0A, 0x09,
        0x18, 0x1B, 0x1E, 0x1D, 0x14, 0x17, 0x12, 0x11,
        0x30, 0x33, 0x36, 0x35, 0x3C, 0x3F, 0x3A, 0x39,
        0x28, 0x2B, 0x2E, 0x2D, 0x24, 0x27, 0x22, 0x21,
        0x23, 0x20, 0x25, 0x26, 0x2F, 0x2C, 0x29, 0x2A,
        0x3B, 0x38, 0x3D, 0x3E, 0x37, 0x34, 0x31, 0x32,
        0x13, 0x10, 0x15, 0x16, 0x1F, 0x1C, 0x19, 0x1A,
        0x0B, 0x08, 0x0D, 0x0E, 0x07, 0x04, 0x01, 0x02};
  };

#endif
