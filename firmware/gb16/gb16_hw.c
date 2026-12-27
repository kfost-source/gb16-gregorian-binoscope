/* gb16_hw.c -- see gb16_hw.h.  SPDX-License-Identifier: GPL-3.0-or-later */
#include "gb16_hw.h"
#include <math.h>
#include <string.h>
#define HW_D2R 0.017453292519943295
#define HW_2PI 6.283185307179586

/* ---------------------------------------------------------------------------------------------- encoder */
uint32_t gb16_biss_crc6(uint32_t d)                       /* x^6 + x + 1 over 24 bits, sent inverted; as firmware/incoder/IncOder.cpp */
{
    uint32_t r = d << 6;
    int32_t i;
    for (i = 29; i >= 6; i--) if ((r >> i) & 1u) r ^= 0x43u << (i - 6);
    return ~r & 0x3Fu;
}

static int32_t biss_bit(int32_t ma, int32_t slo)          /* one clock: the bit put out at the last rising edge is read just before the next */
{
    int32_t b;
    gb16_hal_pin_write(ma, 0);
    gb16_hal_biss_delay();
    b = gb16_hal_pin_read(slo);
    gb16_hal_pin_write(ma, 1);
    gb16_hal_biss_delay();
    return b;
}

int32_t gb16_biss_read(int32_t ma, int32_t slo, uint32_t *count)
{
    int32_t i, found = 0;
    uint32_t d = 0, crc = 0;
    gb16_hal_pin_write(ma, 1);
    for (i = 0; i < 100 && !gb16_hal_pin_read(slo); i++) gb16_hal_biss_delay();      /* up to 50 us: the end of the frame before */
    if (!gb16_hal_pin_read(slo)) return GB16_BISS_BUSY;
    for (i = 0; i < 20 && !found; i++) found = !biss_bit(ma, slo);
    if (!found) return GB16_BISS_NOACK;
    for (i = 0, found = 0; i < 30 && !found; i++) found = biss_bit(ma, slo);
    if (found) found = !biss_bit(ma, slo);                                             /* CDS is always 0 */
    if (found) {
        for (i = 0; i < 24; i++) d = (d << 1) | (uint32_t)biss_bit(ma, slo);
        for (i = 0; i < 6; i++) crc = (crc << 1) | (uint32_t)biss_bit(ma, slo);
    }
    gb16_hal_pin_write(ma, 0);                                                         /* end of frame, as OnStepX does it */
    for (i = 0; i < 4; i++) gb16_hal_biss_delay();
    gb16_hal_pin_write(ma, 1);
    if (!found) return GB16_BISS_NOSTART;
    if (gb16_biss_crc6(d) != crc) return GB16_BISS_CRC;
    if (!((d >> 1) & 1u)) return GB16_BISS_ERRBIT;
    *count = d >> 2;
    return GB16_BISS_OK;
}

static int32_t near_enough(double a, double b, uint32_t dt_ms)
{
    double dt = dt_ms > 1000u ? 1.0 : dt_ms / 1000.0;
    return fabs(remainder(a - b, 360.0)) <= 0.05 + 60.0 * dt;                          /* 60 deg/s: a hard push by hand */
}

int32_t gb16_plaus(gb16_plaus_t *p, double deg, uint32_t now)
{
    if (!p->have || near_enough(deg, p->good, now - p->t_good) || (p->have_cand && near_enough(deg, p->cand, now - p->t_cand))) {
        p->good = deg; p->t_good = now; p->have = 1; p->have_cand = 0;
        return 1;
    }
    p->cand = deg; p->t_cand = now; p->have_cand = 1;
    return 0;
}

/* ---------------------------------------------------------------------------------------------- drivers */
static uint32_t tmc_frame(int32_t cs, int32_t sck, int32_t sdi, int32_t sdo, uint32_t addr)
{
    int32_t i;
    uint32_t v = 0;
    gb16_hal_pin_write(sck, 1);
    gb16_hal_pin_write(cs, 0);
    gb16_hal_spi_delay();
    for (i = 0; i < 40; i++) {
        gb16_hal_pin_write(sck, 0);
        gb16_hal_pin_write(sdi, i < 8 ? (int32_t)((addr >> (7 - i)) & 1u) : 0);
        gb16_hal_spi_delay();
        gb16_hal_pin_write(sck, 1);
        if (i >= 8) v = (v << 1) | (uint32_t)(gb16_hal_pin_read(sdo) & 1);
        gb16_hal_spi_delay();
    }
    gb16_hal_pin_write(cs, 1);
    gb16_hal_spi_delay();
    return v;
}

uint32_t gb16_swspi_tmc_read(int32_t cs, int32_t sck, int32_t sdi, int32_t sdo, int32_t reg)
{
    tmc_frame(cs, sck, sdi, sdo, (uint32_t)reg & 0x7Fu);                               /* the answer comes with the next datagram */
    return tmc_frame(cs, sck, sdi, sdo, (uint32_t)reg & 0x7Fu);
}

int32_t gb16_drv_judge(uint32_t ioin, uint32_t gstat, uint32_t st, int32_t want_on)
{
    int32_t enn = (int32_t)((ioin >> 4) & 1u);                                         /* DRV_ENN as the chip itself sees it: 1 = off */
    if ((ioin >> 24) != 0x30u) return GB16_DRV_SILENT;                                 /* VERSION */
    if (!want_on && !enn) return GB16_DRV_NOT_OFF;
    if (st & ((1u << 27) | (1u << 28) | (1u << 12) | (1u << 13))) return GB16_DRV_SHORT;   /* s2ga s2gb s2vsa s2vsb */
    if (st & (1u << 25)) return GB16_DRV_HOT;                                          /* ot */
    if (gstat & 1u) return GB16_DRV_RESET;
    if (want_on && enn) return GB16_DRV_NOT_ON;
    return GB16_DRV_OK;
}

const char *gb16_drv_text(int32_t c)
{
    switch (c) {
        case GB16_DRV_SILENT: return "a motor driver does not answer";
        case GB16_DRV_NOT_ON: return "a motor driver did not switch on";
        case GB16_DRV_NOT_OFF: return "a motor driver did not switch off: switch the power off";
        case GB16_DRV_RESET: return "a motor driver has restarted: switch the telescope off and on";
        case GB16_DRV_HOT: return "a motor driver is too hot";
        case GB16_DRV_SHORT: return "a motor or its cable has a short circuit";
        default: return "";
    }
}

static int32_t reached(uint32_t r) { return r != 0xFFFFFFFFu && ((r >> 9) & 1u); }      /* position_reached; all ones = nobody answers */
int32_t gb16_fs_reached(uint32_t x, uint32_t y) { return reached(x) && reached(y); }

/* ---------------------------------------------------------------------------------------------- rates */
float gb16_rate_out(int32_t axis, float r, const gb16_ratelim_t *l)
{
    if (!l->may_run || !isfinite(r)) return 0.0f;
    if (r > 7200.0f) r = 7200.0f;                                                      /* 2 deg/s (D-031) */
    if (r < -7200.0f) r = -7200.0f;
    if (axis == 2) {
        if (!l->anvil_ok) return 0.0f;
        if (l->alt_known && ((r > 0.0f && l->alt_deg >= l->alt_max) || (r < 0.0f && l->alt_deg <= l->alt_min))) return 0.0f;
    }
    return r;
}

int32_t gb16_alt_overrun(double alt, double lo, double hi, double rate)
{
    return (alt > hi + 0.05 && rate > 20.0) || (alt < lo - 0.05 && rate < -20.0);
}

int32_t gb16_fast_poll(gb16_fast_t *f, double cmd, double a, double b, int32_t dt_ms)
{
    double v;
    if (dt_ms <= 0) return f->fast;
    f->rate = f->have ? (cmd - f->last) * 1000.0 / dt_ms : 0.0;
    v = f->rate < fmin(a, b) ? f->rate - fmin(a, b) : (f->rate > fmax(a, b) ? f->rate - fmax(a, b) : 0.0);
    f->last = cmd; f->have = 1;
    if (fabs(v) > (f->fast ? GB16_FAST_OFF_AS : GB16_FAST_ON_AS)) { f->fast = 1; f->hold_ms = 100; }
    else if (f->hold_ms > 0) f->hold_ms -= dt_ms;
    else f->fast = 0;
    return f->fast;
}

/* ---------------------------------------------------------------------------------------------- the place being followed */
void gb16_follow_radec(gb16_follow_t *f, double ra, double dec, double jd) { f->ra = ra; f->dec = dec; f->jd = jd; f->have = 1; }

void gb16_follow_here(gb16_follow_t *f, double az, double alt, double jd, const gb16_al_site_t *s)
{
    double a = az, h = alt, ra = 0, dec = 0, a1, h1, th = fmod((280.46061837 + 360.98564736629 * (jd - 2451545.0)) * HW_D2R + s->lon, HW_2PI);
    int32_t k;
    for (k = 0; k < 6; k++) {                              /* the exact way there includes refraction; put what is left back in */
        double sd = sin(s->lat) * sin(h) + cos(s->lat) * cos(h) * cos(a);
        double x = cos(h) * cos(a), y = cos(h) * sin(a), z = sin(h);
        dec = atan2(sd, hypot(y, z * cos(s->lat) - x * sin(s->lat)));
        ra = th - atan2(-y, z * cos(s->lat) - x * sin(s->lat));
        gb16_al_horizontal(ra, dec, jd, s, &a1, &h1);
        a += remainder(az - a1, HW_2PI); h += alt - h1;
    }
    gb16_follow_radec(f, fmod(ra + 2 * HW_2PI, HW_2PI), dec, jd);
}

void gb16_follow_place(gb16_follow_t *f, double jd, double rate, double dra, double ddec, const gb16_al_site_t *s, double *az, double *alt)
{
    double turn = 360.98564736629 * HW_D2R * (jd - f->jd);
    f->ra += (1.0 - rate + dra) * turn; f->dec += ddec * turn; f->jd = jd;
    gb16_al_horizontal(f->ra, f->dec, jd, s, az, alt);
}

int32_t gb16_time_ok(int32_t ready, double jd, double lat, double lon)
{
    if (!ready || !(jd > 2461041.5 && jd < 2488070.0)) return 0;                       /* 2026 to 2099 */
    if (!(fabs(lat) <= 90.0 && fabs(lon) <= 360.0)) return 0;
    return !(fabs(lat) < 1e-6 && fabs(lon) < 1e-6);                                    /* 0, 0: nobody has entered a site */
}

int32_t gb16_temp_ok(float t) { return isfinite(t) && t > -45.0f && t < 70.0f; }

/* ---------------------------------------------------------------------------------------------- records */
static uint8_t st_buf[GB16_ST_MAX + 8], st_back[GB16_ST_MAX + 8];                      /* length, checksum, data */

static uint32_t st_crc(const uint8_t *p, int32_t n)                                    /* over the length and the data */
{
    uint32_t c = 0xFFFFFFFFu;
    int32_t i, k;
    for (i = 0; i < n + 8; i++) {
        if (i >= 4 && i < 8) continue;
        c ^= p[i];
        for (k = 0; k < 8; k++) c = (c >> 1) ^ ((c & 1u) ? 0xEDB88320u : 0u);
    }
    return c;
}

static int32_t st_read(int32_t area, uint8_t *b, int32_t n)
{
    uint32_t len, crc;
    int32_t i;
    for (i = 0; i < n + 8; i += GB16_ST_ENTRY)
        if (gb16_hal_nv_get(area * 8 + i / GB16_ST_ENTRY, b + i, n + 8 - i < GB16_ST_ENTRY ? n + 8 - i : GB16_ST_ENTRY)) return 1;
    memcpy(&len, b, 4); memcpy(&crc, b + 4, 4);
    return len != (uint32_t)n || crc != st_crc(b, n);
}

int32_t gb16_store_load(int32_t area, void *p, int32_t n)
{
    if (n < 1 || n > GB16_ST_MAX || st_read(area, st_back, n)) return 1;
    memcpy(p, st_back + 8, (size_t)n);
    return 0;
}

int32_t gb16_store_save(int32_t area, const void *p, int32_t n)
{
    uint32_t v = (uint32_t)n;
    int32_t i;
    if (n < 1 || n > GB16_ST_MAX) return 1;
    memcpy(st_buf, &v, 4); memcpy(st_buf + 8, p, (size_t)n);
    v = st_crc(st_buf, n); memcpy(st_buf + 4, &v, 4);
    for (i = 0; i < n + 8; i += GB16_ST_ENTRY)
        if (gb16_hal_nv_put(area * 8 + i / GB16_ST_ENTRY, st_buf + i, n + 8 - i < GB16_ST_ENTRY ? n + 8 - i : GB16_ST_ENTRY)) return 1;
    return st_read(area, st_back, n) || memcmp(st_back + 8, p, (size_t)n) != 0;
}

int32_t gb16_factory_ok(const gb16_factory_t *r)
{
    int32_t a;
    if (r->magic != GB16_FACTORY_MAGIC) return 0;
    for (a = 0; a < 2; a++) if ((r->enc_dir[a] != 1 && r->enc_dir[a] != -1) || !(fabsf(r->enc_zero_deg[a]) <= 360.0f)) return 0;
    return 1;
}
