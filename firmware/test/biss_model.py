"""
biss_model.py -- a bit-level model of the IncOder's BiSS-C frame, and the driver's logic ported line for line, so that
the driver can be checked without the hardware and without a C++ compiler.

    python biss_model.py        runs the checks; exit code 0 when all pass

What is modelled
  IncOderSlave   what the encoder puts on its data line for each clock cycle, from the maker's product guide
                 (Midi Ultra, rev. 4.11.10, section 5.8.2): Ack for 12 cycles, Start, CDS, 22 position bits, nE, nW,
                 6 CRC bits (polynomial 0x43, start 0, inverted)
  bissc_read     the read sequence of the firmware's base class (Bissc::getCountBitBang and Bissc::getCount)
  crc6_incoder   IncOderBis3::crc6 of IncOder.cpp, with the same table and the same shifts
  crc6_jtw24     Jtw24::crc6 of the firmware as it is, for a 26 bit frame: the yardstick, known to work on real encoders

What is checked
  1 the table of the driver is the table of the polynomial x^6 + x + 1
  2 a plain bit-by-bit CRC gives what the firmware's existing 26 bit routine gives (so the bit-by-bit CRC is the right one)
  3 the new 24 bit routine gives what the bit-by-bit CRC gives
  4 a frame from the model encoder is read back as the position that went in, over the whole turn
  5 every single wrong bit and every pair of wrong bits in a frame is caught; so is every burst of up to 6 bits
  6 the error bit of the encoder is reported, a missing encoder (line stuck high or low) is reported
  7 counts to angle: 4 194 304 counts a turn, and a 20 bit encoder moves in steps of 4 counts (1.236 arcsec)
"""
import random
import sys

CRC6 = [0x00, 0x03, 0x06, 0x05, 0x0C, 0x0F, 0x0A, 0x09, 0x18, 0x1B, 0x1E, 0x1D, 0x14, 0x17, 0x12, 0x11,
        0x30, 0x33, 0x36, 0x35, 0x3C, 0x3F, 0x3A, 0x39, 0x28, 0x2B, 0x2E, 0x2D, 0x24, 0x27, 0x22, 0x21,
        0x23, 0x20, 0x25, 0x26, 0x2F, 0x2C, 0x29, 0x2A, 0x3B, 0x38, 0x3D, 0x3E, 0x37, 0x34, 0x31, 0x32,
        0x13, 0x10, 0x15, 0x16, 0x1F, 0x1C, 0x19, 0x1A, 0x0B, 0x08, 0x0D, 0x0E, 0x07, 0x04, 0x01, 0x02]
POLY = 0x43                                   # x^6 + x + 1
BISSC_SYNC_PHASE, BISSC_ACK_PHASE = 20, 20    # defaults of Bissc.h
ENC_BITS = 22                                 # IncOderBis3: encoderBits
COUNTS_PER_DEGREE = (1 << ENC_BITS) / 360.0


def crc6_bitwise(data, nbits):
    """CRC of the nbits low bits of data, most significant first; start 0; result inverted, as BiSS-C sends it."""
    reg = 0
    for i in range(nbits - 1, -1, -1):
        reg = (reg << 1) | ((data >> i) & 1)
        if reg & 0x40:
            reg ^= POLY
    for _ in range(6):                        # six zero bits push the message through the register
        reg <<= 1
        if reg & 0x40:
            reg ^= POLY
    return (~reg) & 0x3F


def crc6_jtw24(data):
    """Jtw24::crc6, as in the firmware: 26 bit data (24 position + 2 err/wrn)."""
    idx = (data >> 24) & 0b000011
    for sh in (18, 12, 6, 0):
        idx = ((data >> sh) & 0b111111) ^ CRC6[idx]
    return (~CRC6[idx]) & 0b111111


def crc6_incoder(data):
    """IncOderBis3::crc6: 24 bit data (22 position + 2 err/wrn)."""
    idx = (data >> 18) & 0b111111
    crc = (data >> 12) & 0b111111
    idx = crc ^ CRC6[idx]
    crc = (data >> 6) & 0b111111
    idx = crc ^ CRC6[idx]
    crc = data & 0b111111
    idx = crc ^ CRC6[idx]
    crc = CRC6[idx]
    return (~crc) & 0b111111


class IncOderSlave:
    """The data line of the encoder, one value for each clock cycle of a frame."""

    def __init__(self, resolution_bits=20, processing_cycles=12):
        self.res, self.proc = resolution_bits, processing_cycles

    def field(self, angle_counts):
        """The 22 bit position field for an angle given in counts of the encoder's own resolution."""
        return (angle_counts % (1 << self.res)) << (22 - self.res)

    def frame(self, angle_counts, valid=True):
        d = (self.field(angle_counts) << 2) | ((1 if valid else 0) << 1) | 1          # D21..D0, nE, nW
        crc = crc6_bitwise(d, 24)
        bits = [1]                                                                     # line idle (high) on the first cycle
        bits += [0] * self.proc                                                        # Ack: low while the position is prepared
        bits += [1, 0]                                                                 # Start, CDS
        bits += [(d >> i) & 1 for i in range(23, -1, -1)]
        bits += [(crc >> i) & 1 for i in range(5, -1, -1)]
        bits += [0] * 8                                                                # the line stays low until the BiSS timeout
        return bits


def bissc_read(samples, encoder_bits=ENC_BITS, multi_bits=0, crc6=crc6_incoder, err_invert=True, wrn_invert=True):
    """Bissc::getCountBitBang and the checks of Bissc::getCount.  samples: the value read in each clock cycle.
    Returns (ok, count, why)."""
    it = iter(samples)
    nxt = lambda: next(it, 1)
    found_ack = found_start = found_cds = False
    for _ in range(BISSC_SYNC_PHASE):                         # sync phase: wait for the line to go low
        if nxt() == 0:
            found_ack = True
            break
    turns = count = frame_crc = 0
    n_err = n_wrn = 1
    if found_ack:
        for _ in range(BISSC_ACK_PHASE):                      # ack phase: wait for the start bit
            if nxt() == 1:
                found_start = True
                break
        if found_start:
            if nxt() == 0:
                found_cds = True
            if found_cds:
                for i in range(1, multi_bits + 1):
                    if nxt() == 1:
                        turns |= 1 << (multi_bits - i)
                for i in range(1, encoder_bits + 1):
                    if nxt() == 1:
                        count |= 1 << (encoder_bits - i)
                n_err = nxt()
                n_wrn = nxt()
                for i in range(6):
                    if nxt() == 1:
                        frame_crc |= 1 << (5 - i)
    if not (found_ack and found_start and found_cds):
        return False, None, "no Ack" if not found_ack else ("no Start" if not found_start else "no CDS")
    enc = count | (turns << encoder_bits)
    enc = (enc << 1) | n_err
    enc = (enc << 1) | n_wrn
    if crc6(enc) != frame_crc:
        return False, None, "CRC"
    if (not n_err) if err_invert else n_err:
        return False, None, "error bit"
    return True, count, "warning bit" if ((not n_wrn) if wrn_invert else n_wrn) else ""


def main():
    rnd = random.Random(16)
    results = []

    def check(name, ok, detail=""):
        results.append(ok)
        print(("pass  " if ok else "FAIL  ") + name + (": " + detail if detail else ""))

    # 1 the table
    def rem(i):
        reg = i
        for _ in range(6):
            reg <<= 1
            if reg & 0x40:
                reg ^= POLY
        return reg & 0x3F
    check("CRC table is that of x^6 + x + 1", all(CRC6[i] == rem(i) for i in range(64)))
    # 2 bit-by-bit CRC against the firmware's existing routine
    n = 200000
    check("bit-by-bit CRC equals the firmware's 26 bit routine", all(crc6_bitwise(d, 26) == crc6_jtw24(d) for d in (rnd.getrandbits(26) for _ in range(n))),
          f"{n} random 26 bit values")
    # 3 the new routine
    check("new 24 bit routine equals the bit-by-bit CRC", all(crc6_bitwise(d, 24) == crc6_incoder(d) for d in (rnd.getrandbits(24) for _ in range(n))),
          f"{n} random 24 bit values")
    edge = [0, 1, 2, 3, (1 << 24) - 1, 1 << 23, 0x555555, 0xAAAAAA]
    check("  and at the edges", all(crc6_bitwise(d, 24) == crc6_incoder(d) for d in edge), "0, 1, all ones, alternating")
    # 4 round trip
    enc = IncOderSlave(20)
    angles = [0, 1, (1 << 20) - 1, 1 << 19, 123456] + [rnd.getrandbits(20) for _ in range(50000)]
    bad = 0
    for a in angles:
        ok, count, why = bissc_read(enc.frame(a))
        bad += not (ok and count == a << 2 and why == "")
    check("frames are read back as the position that went in", bad == 0, f"{len(angles)} positions of a 20 bit encoder")
    for res in (18, 19, 21, 22):
        e2 = IncOderSlave(res)
        check(f"  the same for a {res} bit encoder", all(bissc_read(e2.frame(a))[1] == a << (22 - res) for a in (rnd.getrandbits(res) for _ in range(2000))))
    check("  an encoder that answers after 6 or 18 cycles instead of 12 is still read",
          all(bissc_read(IncOderSlave(20, p).frame(777777))[1] == 777777 << 2 for p in (6, 18)))
    # 5 errors on the line
    f0 = enc.frame(654321)
    first, last = 1 + 12 + 2, 1 + 12 + 2 + 30                    # the 30 bits of data and CRC
    single = sum(1 for k in range(first, last) if bissc_read(f0[:k] + [1 - f0[k]] + f0[k + 1:])[0])
    check("every single wrong bit is caught", single == 0, "30 of 30")
    pairs = missed = 0
    for a in range(first, last):
        for b in range(a + 1, last):
            g = list(f0)
            g[a], g[b] = 1 - g[a], 1 - g[b]
            pairs += 1
            missed += bissc_read(g)[0]
    check("every pair of wrong bits is caught", missed == 0, f"{pairs} pairs")
    bursts = missed = 0
    for length in range(2, 7):
        for a in range(first, last - length + 1):
            for pattern in range(1 << (length - 2)):
                g = list(f0)
                flips = [a, a + length - 1] + [a + 1 + k for k in range(length - 2) if (pattern >> k) & 1]
                for k in flips:
                    g[k] = 1 - g[k]
                bursts += 1
                missed += bissc_read(g)[0]
    check("every burst of 2 to 6 bits is caught", missed == 0, f"{bursts} bursts")
    # 6 status and absence
    ok, count, why = bissc_read(enc.frame(1000, valid=False))
    check("the encoder's error bit is reported", (not ok) and why == "error bit", why)
    check("a line stuck high is reported", bissc_read([1] * 80) == (False, None, "no Ack"))
    check("a line stuck low is reported", bissc_read([0] * 80) == (False, None, "no Start"))
    # 7 scale
    check("counts per degree", abs(COUNTS_PER_DEGREE - 11650.844444444445) < 1e-9, f"{COUNTS_PER_DEGREE:.6f}")
    step = ((1 << 2) / COUNTS_PER_DEGREE) * 3600.0
    check("one step of the 20 bit encoder", abs(step - 1.2359619) < 1e-6, f"4 counts = {step:.4f} arcsec")
    ok, count, why = bissc_read(enc.frame(262144))               # a quarter turn
    check("a quarter turn reads 90 degrees", ok and abs(count / COUNTS_PER_DEGREE - 90.0) < 1e-9)
    print(f"\n{sum(results)} of {len(results)} checks pass")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
