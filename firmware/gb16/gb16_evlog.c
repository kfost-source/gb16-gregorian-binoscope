/* gb16_evlog.c -- rev M (Stage 6, P6-CX-6, R11.5) persistent event log of the GB-16 Smart Web Server fork (ESP32, MOD2), plain
 * C99 like the rest of the core.  A ring buffer of 32-byte records in the flash partition "evlog" (data, subtype 0x40, offset
 * 0x3E0000, size 0x10000 = 16 sectors of 4096 bytes = 2048 slots; firmware/config/partitions_gb16.csv).
 *
 *   - NOR flash: a write can only clear bits; an erase sets one 4096-byte sector to 0xFF.  The writer erases a sector when it
 *     enters it (the oldest 128 records go at once), so after the first wrap the log holds 1921..2048 records, and each sector
 *     is erased once per 2048 records written (wear spread evenly over the 16 sectors).
 *   - Each record carries a sequence number, a magic and a CRC-16/CCITT-FALSE.  gb16_evlog_open() scans the partition and
 *     continues after the newest valid record, so the log survives a power cut; a torn (half-written) or corrupt slot fails
 *     the CRC, is not reported, and is skipped by the writer (never written over without an erase).
 *   - Nothing leaves the instrument automatically: the page /log.htm offers the log as a JSON file on the user's request.
 *
 * Record layout and API: gb16_core.h.  Flash access only through gb16_hal_flash_read/write/erase (target: esp_partition_*,
 * gb16_events_sws_glue.cpp).  Host-tested with the validated C-subset interpreter against a Python NOR-flash model:
 * dvp/stage6/revM/elec/fw_tests/test_evlog.py.  The present version: ../test/test_evlog.py, and on an emulated ESP32.  Flash wear and power-cut
 * behaviour on the real ESP32 flash [TEST, OI-073].  GPL-3.0 (part of the Corresponding Source of the SWS fork).
 */
#include "gb16_core.h"

#define GB16_EVLOG_BLANK32   0xFFFFFFFF

uint16_t gb16_crc16(const uint8_t *b, int32_t n)
{
    uint32_t crc = 0xFFFF;
    int32_t i, k;
    for (i = 0; i < n; i++) {
        crc = crc ^ (((uint32_t)b[i] & 0xFF) << 8);
        for (k = 0; k < 8; k++) {
            if (crc & 0x8000) crc = ((crc << 1) ^ 0x1021) & 0xFFFF;
            else crc = (crc << 1) & 0xFFFF;
        }
    }
    return (uint16_t)crc;
}

static void gb16_ev_put(uint8_t *b, int32_t o, uint32_t v, int32_t nbytes)
{
    int32_t i;
    for (i = 0; i < nbytes; i++) b[o + i] = (uint8_t)((v >> (8 * i)) & 0xFF);
}

static uint32_t gb16_ev_get(const uint8_t *b, int32_t o, int32_t nbytes)
{
    uint32_t v = 0;
    int32_t i;
    for (i = nbytes - 1; i >= 0; i--) v = (v << 8) | ((uint32_t)b[o + i] & 0xFF);
    return v;
}

void gb16_evrec_pack(const gb16_evrec_t *r, uint8_t *b)
{
    int32_t i;
    gb16_ev_put(b, 0, r->seq, 4);
    gb16_ev_put(b, 4, r->time_s, 4);
    gb16_ev_put(b, 8, (uint32_t)r->code, 2);
    gb16_ev_put(b, 10, (uint32_t)r->axis, 1);
    gb16_ev_put(b, 11, (uint32_t)r->version, 1);
    for (i = 0; i < 4; i++) gb16_ev_put(b, 12 + 4 * i, (uint32_t)r->v[i], 4);
    gb16_ev_put(b, 28, GB16_EVLOG_MAGIC, 2);
    gb16_ev_put(b, 30, (uint32_t)gb16_crc16(b, 30), 2);
}

int32_t gb16_evrec_unpack(const uint8_t *b, gb16_evrec_t *r)
{
    int32_t i, blank = 1;
    for (i = 0; i < GB16_EVLOG_REC_BYTES; i++) {
        if (((uint32_t)b[i] & 0xFF) != 0xFF) {
            blank = 0;
            break;
        }
    }
    if (blank) return 0;
    if (gb16_ev_get(b, 28, 2) != GB16_EVLOG_MAGIC) return -1;
    if (gb16_ev_get(b, 30, 2) != (uint32_t)gb16_crc16(b, 30)) return -1;
    r->seq = gb16_ev_get(b, 0, 4);
    if (r->seq == GB16_EVLOG_BLANK32 || r->seq == 0) return -1;
    r->time_s = gb16_ev_get(b, 4, 4);
    r->code = (uint16_t)gb16_ev_get(b, 8, 2);
    r->axis = (uint8_t)gb16_ev_get(b, 10, 1);
    r->version = (uint8_t)gb16_ev_get(b, 11, 1);
    for (i = 0; i < 4; i++) r->v[i] = (int32_t)gb16_ev_get(b, 12 + 4 * i, 4);
    return 1;
}

int32_t gb16_evlog_open(gb16_evlog_t *L, uint32_t part_bytes)
{
    uint8_t b[GB16_EVLOG_REC_BYTES];
    gb16_evrec_t r;
    uint32_t off, best_off = 0, best_seq = 0;
    int32_t st, found = 0;
    L->part_bytes = part_bytes;
    L->next_off = 0;
    L->next_seq = 1;
    L->count = 0;
    L->erases = 0;
    L->skipped = 0;
    L->corrupt = 0;
    L->errors = 0;
    if (part_bytes < 2 * GB16_EVLOG_SECTOR_BYTES || (part_bytes % GB16_EVLOG_SECTOR_BYTES) != 0) {
        L->part_bytes = 0;                      /* unusable: every append refuses */
        return -1;
    }
    for (off = 0; off < part_bytes; off += GB16_EVLOG_REC_BYTES) {
        if (gb16_hal_flash_read(off, b, GB16_EVLOG_REC_BYTES) != 0) {
            L->errors += 1;
            continue;
        }
        st = gb16_evrec_unpack(b, &r);
        if (st == 1) {
            L->count += 1;
            if (!found || r.seq > best_seq) {
                best_seq = r.seq;
                best_off = off;
                found = 1;
            }
        } else if (st < 0) {
            L->corrupt += 1;
        }
    }
    if (found) {
        L->next_seq = best_seq + 1;
        L->next_off = (best_off + GB16_EVLOG_REC_BYTES) % part_bytes;
    }
    return (int32_t)L->count;
}

/* valid records in the sector at sector-aligned offset soff (they are lost when it is erased) */
static uint32_t gb16_evlog_sector_valid(gb16_evlog_t *L, uint32_t soff)
{
    uint8_t b[GB16_EVLOG_REC_BYTES];
    gb16_evrec_t r;
    uint32_t off, n = 0;
    for (off = soff; off < soff + GB16_EVLOG_SECTOR_BYTES; off += GB16_EVLOG_REC_BYTES) {
        if (gb16_hal_flash_read(off, b, GB16_EVLOG_REC_BYTES) != 0) continue;
        if (gb16_evrec_unpack(b, &r) == 1) n += 1;
    }
    return n;
}

/* returns the sequence number of the record written, or -1 (log not open, flash error) */
int32_t gb16_evlog_append(gb16_evlog_t *L, uint32_t time_s, int32_t code, int32_t axis, int32_t v0, int32_t v1, int32_t v2, int32_t v3)
{
    uint8_t b[GB16_EVLOG_REC_BYTES];
    gb16_evrec_t r;
    uint32_t slots, tries, lost;
    int32_t i, blank;
    if (L->part_bytes == 0) return -1;
    slots = L->part_bytes / GB16_EVLOG_REC_BYTES;
    for (tries = 0; tries <= slots; tries++) {      /* bounded: at most one full turn of the ring */
        if ((L->next_off % GB16_EVLOG_SECTOR_BYTES) == 0) {
            /* entering a sector: erase it first (it holds the oldest records, or is blank) */
            lost = gb16_evlog_sector_valid(L, L->next_off);
            if (gb16_hal_flash_erase(L->next_off) != 0) {
                L->errors += 1;
                return -1;
            }
            L->erases += 1;
            L->count = (L->count >= lost) ? L->count - lost : 0;
            break;
        }
        if (gb16_hal_flash_read(L->next_off, b, GB16_EVLOG_REC_BYTES) != 0) {
            L->errors += 1;
            return -1;
        }
        blank = 1;
        for (i = 0; i < GB16_EVLOG_REC_BYTES; i++) {
            if (((uint32_t)b[i] & 0xFF) != 0xFF) {
                blank = 0;
                break;
            }
        }
        if (blank) break;
        L->skipped += 1;                           /* torn or corrupt slot: never written over without an erase */
        L->next_off = (L->next_off + GB16_EVLOG_REC_BYTES) % L->part_bytes;
    }
    r.seq = L->next_seq;
    r.time_s = time_s;
    r.code = (uint16_t)(code & 0xFFFF);
    r.axis = (uint8_t)(axis & 0xFF);
    r.version = GB16_EVLOG_VERSION;
    r.v[0] = v0;
    r.v[1] = v1;
    r.v[2] = v2;
    r.v[3] = v3;
    gb16_evrec_pack(&r, b);
    i = gb16_hal_flash_write(L->next_off, b, GB16_EVLOG_REC_BYTES);
    L->next_off = (L->next_off + GB16_EVLOG_REC_BYTES) % L->part_bytes;   /* a failed write may have left a partial slot: move on */
    if (i != 0) {
        L->errors += 1;
        return -1;
    }
    L->next_seq += 1;
    L->count += 1;
    return (int32_t)r.seq;
}

/* k-th slot counted from the oldest: the oldest records are at the start of the sector after the one being written (or of the
 * sector the next record will erase) */
uint32_t gb16_evlog_slot_off(const gb16_evlog_t *L, int32_t k)
{
    uint32_t base;
    if (L->part_bytes == 0) return 0;
    base = ((L->next_off + GB16_EVLOG_SECTOR_BYTES - 1) / GB16_EVLOG_SECTOR_BYTES) * GB16_EVLOG_SECTOR_BYTES;
    return (base + (uint32_t)k * GB16_EVLOG_REC_BYTES) % L->part_bytes;
}

int32_t gb16_evlog_read(const gb16_evlog_t *L, int32_t k, gb16_evrec_t *r)
{
    uint8_t b[GB16_EVLOG_REC_BYTES];
    if (L->part_bytes == 0) return -1;
    if (gb16_hal_flash_read(gb16_evlog_slot_off(L, k), b, GB16_EVLOG_REC_BYTES) != 0) return -1;
    return gb16_evrec_unpack(b, r);
}
