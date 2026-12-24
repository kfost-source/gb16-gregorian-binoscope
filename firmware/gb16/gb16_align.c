/* gb16_align.c -- see gb16_align.h.  Same formulae as star_align/engine.js and controls/gb16_pointing.py; all three are checked
 * against one another (star_align/tests).  SPDX-License-Identifier: GPL-3.0-or-later */
#include "gb16_align.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define AL_PI 3.14159265358979323846
#define AL_D2R (AL_PI / 180.0)
#define AL_AS (AL_D2R / 3600.0)
#define AL_MAGIC 0x47423136u

static double al_mod(double x, double m) { x = fmod(x, m); return x < 0.0 ? x + m : x; }

void gb16_al_init(gb16_al_t *a) { memset(a, 0, sizeof(*a)); }

/* ---------------------------------------------------------------------------------------------- mount model */
static void al_vec(const double *p, double ea, double ee, double v[3])
{
    double a = ea + p[0] + p[7] * sin(ea) + p[8] * cos(ea) + p[9] * sin(2 * ea) + p[10] * cos(2 * ea);
    double e = ee + p[1] + p[6] * cos(ee) + p[11] * sin(ee) + p[12] * sin(2 * ee) + p[13] * cos(2 * ee);
    double sa = sin(a), ca = cos(a), ce = cos(e), se = sin(e), cc = cos(p[5]), sc = sin(p[5]), x, y, z, t;
    double ux = -sa * cos(p[4]), uy = ca * cos(p[4]), uz = sin(p[4]);                       /* altitude axis */
    x = cc * (ca * ce + uz * sa * se) + sc * ux;                                            /* optical axis, raised about it */
    y = cc * (sa * ce - uz * ca * se) + sc * uy;
    z = cc * (uy * ca - ux * sa) * se + sc * uz;
    t = x * cos(p[2]) + z * sin(p[2]); z = z * cos(p[2]) - x * sin(p[2]); x = t;            /* azimuth axis leans north */
    t = y * cos(p[3]) + z * sin(p[3]); z = z * cos(p[3]) - y * sin(p[3]); y = t;            /* and east */
    v[0] = x; v[1] = y; v[2] = z;
}

void gb16_al_to_sky(const double *p, double ea, double ee, double *az, double *alt)
{
    double v[3];
    al_vec(p, ea, ee, v);
    *az = al_mod(atan2(v[1], v[0]), 2 * AL_PI);
    *alt = atan2(v[2], sqrt(v[0] * v[0] + v[1] * v[1]));
}

int32_t gb16_al_to_enc(const double *p, double az, double alt, double *ea, double *ee)
{
    /* always started from the model's own guess, never from where the tube is now: from the far side of the sky the
     * iteration can run off to a wrong solution */
    double w[3], v[3], va[3], ve[3], a = az - p[0], e = alt - p[1];
    int32_t k, i, ok = 0;
    w[0] = cos(alt) * cos(az); w[1] = cos(alt) * sin(az); w[2] = sin(alt);
    for (k = 0; k < 15; k++) {
        double aa = 0, ae = 0, eer = 0, ba = 0, be = 0, d, det, n = 0;
        al_vec(p, a, e, v);
        for (i = 0; i < 3; i++) n += (w[i] - v[i]) * (w[i] - v[i]);
        if (n < 1e-22) { ok = 1; break; }                                                   /* 1e-11 rad */
        al_vec(p, a + 1e-6, e, va); al_vec(p, a, e + 1e-6, ve);
        for (i = 0; i < 3; i++) {
            double ja = (va[i] - v[i]) * 1e6, je = (ve[i] - v[i]) * 1e6;
            d = w[i] - v[i]; aa += ja * ja; ae += ja * je; eer += je * je; ba += ja * d; be += je * d;
        }
        det = aa * eer - ae * ae;
        if (det < 1e-18) break;                                                             /* at the zenith */
        a += (ba * eer - be * ae) / det; e += (be * aa - ba * ae) / det;
    }
    *ea = al_mod(a, 2 * AL_PI); *ee = e;
    return ok;
}

int32_t gb16_al_model_ok(const double *p)
{
    static const double lim_deg[GB16_AL_TERMS] = {360, 5, 3, 3, 1, 1, 0.5, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1};
    int32_t i;
    for (i = 0; i < GB16_AL_TERMS; i++) if (!(fabs(p[i]) <= lim_deg[i] * AL_D2R)) return 0;       /* also refuses not-a-number */
    return 1;
}

static uint32_t al_crc(const double *p)
{
    const uint8_t *b = (const uint8_t *)p; uint32_t c = 0xFFFFFFFFu; size_t i; int k;
    for (i = 0; i < GB16_AL_TERMS * sizeof(double); i++) { c ^= b[i]; for (k = 0; k < 8; k++) c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u))); }
    return ~c;
}
void gb16_al_pack(const gb16_al_t *a, gb16_al_record_t *r) { memset(r, 0, sizeof(*r)); r->magic = AL_MAGIC; memcpy(r->p, a->p, sizeof(r->p)); r->crc = al_crc(r->p); }
int32_t gb16_al_unpack(gb16_al_t *a, const gb16_al_record_t *r)
{
    if (r->magic != AL_MAGIC || r->crc != al_crc(r->p) || !gb16_al_model_ok(r->p)) return 0;
    memcpy(a->p, r->p, sizeof(a->p)); a->have_model = 1;
    return 1;
}

/* ---------------------------------------------------------------------------------------------- sky (Meeus 12, 13, 16, 22) */
void gb16_al_horizontal(double ra, double dec, double jd, const gb16_al_site_t *s, double *az, double *alt)
{
    double t = (jd - 2451545.0) / 36525.0, om = (125.04452 - 1934.136261 * t) * AL_D2R, ls = (280.4665 + 36000.7698 * t) * AL_D2R, lm = (218.3165 + 481267.8813 * t) * AL_D2R;
    double dpsi = (-17.20 * sin(om) - 1.32 * sin(2 * ls) - 0.23 * sin(2 * lm) + 0.21 * sin(2 * om)) * AL_AS;
    double deps = (9.20 * cos(om) + 0.57 * cos(2 * ls) + 0.10 * cos(2 * lm) - 0.09 * cos(2 * om)) * AL_AS;
    double eps = (23.0 + 26.0 / 60 + 21.448 / 3600 - (46.8150 * t + 0.00059 * t * t - 0.001813 * t * t * t) / 3600.0) * AL_D2R + deps;
    double th = al_mod(280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * t * t - t * t * t / 38710000.0, 360.0) * AL_D2R;
    double ha = th + dpsi * cos(eps) + s->lon - ra, sh = sin(s->lat) * sin(dec) + cos(s->lat) * cos(dec) * cos(ha), h, d;
    h = asin(sh > 1 ? 1 : (sh < -1 ? -1 : sh));
    *az = al_mod(atan2(-cos(dec) * sin(ha), sin(dec) * cos(s->lat) - cos(dec) * cos(ha) * sin(s->lat)), 2 * AL_PI);
    d = h / AL_D2R; if (d < -1) d = -1;
    *alt = h + 1.02 / tan((d + 10.3 / (d + 5.11)) * AL_D2R) / 60.0 * AL_D2R * (s->pressure_hpa / 1010.0) * (283.0 / (273.0 + s->temp_c));
}

int32_t gb16_al_target(const gb16_al_t *a, double jd, const gb16_al_site_t *s, double *ea, double *ee)
{
    double az, alt;
    if (!a->have_star || !a->have_model) return 0;
    gb16_al_horizontal(a->ra, a->dec, jd, s, &az, &alt);
    return gb16_al_to_enc(a->p, az + a->off[0] / cos(alt), alt + a->off[1], ea, ee);
}

int32_t gb16_al_path(const gb16_al_t *a, double jd, const gb16_al_site_t *s, double *az0, double *alt0, double *az1, double *alt1)
{
    double az, alt;
    if (!a->have_star) return 0;
    gb16_al_horizontal(a->ra, a->dec, jd, s, &az, &alt);
    *az0 = al_mod(az + a->off[0] / cos(alt), 2 * AL_PI); *alt0 = alt + a->off[1];
    *az1 = al_mod(az + a->to[0] / cos(alt), 2 * AL_PI); *alt1 = alt + a->to[1];
    return 1;
}

/* ---------------------------------------------------------------------------------------------- movement */
int32_t gb16_al_moving(const gb16_al_t *a) { return a->hold_ms > 0 || fabs(a->to[0] - a->off[0]) > 1e-9 || fabs(a->to[1] - a->off[1]) > 1e-9; }

static void al_where(const gb16_al_t *a, double ea, double ee, double jd, const gb16_al_site_t *s, double *x, double *y)
{
    double az, alt, taz, talt;
    gb16_al_horizontal(a->ra, a->dec, jd, s, &az, &alt); gb16_al_to_sky(a->p, ea, ee, &taz, &talt);
    *x = remainder(taz - az, 2 * AL_PI) * cos(alt); *y = talt - alt;
}
void gb16_al_land(gb16_al_t *a, double ea, double ee, double jd, const gb16_al_site_t *s)
{
    double x, y;
    a->landing = 0;
    if (!a->have_star || !a->have_model) return;
    al_where(a, ea, ee, jd, s, &x, &y);
    if (fabs(x) > GB16_AL_OFFSET_MAX || fabs(y) > GB16_AL_OFFSET_MAX) { a->have_star = 0; a->refused = 1; return; }   /* the slew was cut short */
    a->off[0] = x; a->off[1] = y; a->to[0] = a->to[1] = 0; a->rate = GB16_AL_LAND_RATE; a->speed = 0;
}

int32_t gb16_al_rate(const gb16_al_t *a, double jd, const gb16_al_site_t *s, double *va, double *ve)
{
    gb16_al_t b = *a; double a0, e0, a1, e1;
    if (!gb16_al_target(a, jd, s, &a0, &e0)) return 0;
    gb16_al_tick(&b, 100);
    if (!gb16_al_target(&b, jd + 0.1 / 86400.0, s, &a1, &e1)) return 0;
    *va = remainder(a1 - a0, 2 * AL_PI) * 10; *ve = (e1 - e0) * 10;
    return 1;
}

void gb16_al_tick(gb16_al_t *a, int32_t dt_ms)
{
    double dx, dy, d, v, dt = dt_ms / 1000.0;
    if (!gb16_al_moving(a)) { a->speed = 0; return; }
    a->silent_ms += dt_ms;
    if (a->silent_ms > GB16_AL_SILENT_MS) { a->to[0] = a->off[0]; a->to[1] = a->off[1]; a->hold_ms = 0; a->speed = 0; return; }
    if (a->hold_ms > 0) { a->hold_ms -= dt_ms; return; }                                    /* the buzzer sounds, nothing moves */
    dx = a->to[0] - a->off[0]; dy = a->to[1] - a->off[1]; d = sqrt(dx * dx + dy * dy);
    v = a->speed + GB16_AL_ACCEL * dt;                                                      /* speed up, cruise, slow down in time */
    if (v > a->rate) v = a->rate;
    if (v > sqrt(2 * GB16_AL_ACCEL * d)) v = sqrt(2 * GB16_AL_ACCEL * d);
    a->speed = v;
    if (d <= v * dt || d < 5e-8) { a->off[0] = a->to[0]; a->off[1] = a->to[1]; a->speed = 0; }
    else { a->off[0] += dx * v * dt / d; a->off[1] += dy * v * dt / d; }
}

/* ---------------------------------------------------------------------------------------------- commands
 * Whole numbers separated by commas, angles in units of 1e-8 rad (0.002 arcsec): OnStepX drops spaces and takes at most 79 characters.
 * S                     state: ea,ee,ms,x,y,moving   (x, y: where the tube is from the star by the encoders, not where it should be)
 * I                     site: latitude,longitude,pressure (0.1 hPa),temperature (0.1 C)
 * P first,p..           terms of the pointing model, in order, at most 5 at a time; in use when the last has come
 * T ra,dec              go to an apparent place and follow it
 * O x,y,rate            move to an offset from it (rate per second)
 * X                     stop where it is and keep following
 *                       a part whose answer was lost may be sent again
 * W                     keep the model in the memory that survives power-off
 * Answers: the state after S, T, O, X; the site after I; "K" after P, W; "E" and the reason if refused */
#define AL_U 1e-8
static int32_t al_numbers(const char *s, double *v, int32_t max)      /* how many, or 0 if anything else is in there */
{
    int32_t n = 0; char *end;
    for (;;) {
        long long k;
        if (n == max || !((*s >= '0' && *s <= '9') || *s == '-')) return 0;
        k = strtoll(s, &end, 10);
        if (end == s || k > 100000000000LL || k < -100000000000LL) return 0;
        v[n++] = (double)k; s = end;
        if (*s == 0) return n;
        if (*s++ != ',') return 0;
    }
}

void gb16_al_command(gb16_al_t *a, const char *c, double ea, double ee, double ms, int32_t arrived, const gb16_al_site_t *s, char *out, int32_t n)
{
    double v[8]; const char *err = 0; int32_t k, i, state = 0; double x = 0, y = 0;
    a->silent_ms = 0;
    if (a->refused && c[0] != 'T' && c[0] != 'P') { a->refused = 0; snprintf(out, (size_t)n, "Ethe telescope refused or stopped (Sun, altitude lock, blocked, stop key)"); return; }
    switch (c[0]) {
        case 'S': state = 1; if (c[1]) err = "unknown command"; break;
        case 'I': if (c[1]) err = "unknown command"; break;
        case 'P':
            k = al_numbers(c + 1, v, 6) - 1; i = k > 0 ? (int32_t)v[0] : -1;
            if (k < 1 || i < 0 || (i != 0 && i > a->got) || i + k > GB16_AL_TERMS) { a->got = 0; err = "model: terms missing"; break; }
            memcpy(a->q + i, v + 1, sizeof(double) * (size_t)k);
            a->got = i + k; for (; i < a->got; i++) a->q[i] *= AL_U;
            if (a->got == GB16_AL_TERMS) { if (gb16_al_model_ok(a->q)) { memcpy(a->p, a->q, sizeof(a->p)); a->have_model = 1; } else err = "model out of range"; }
            break;
        case 'T':
            state = 1;
            if (al_numbers(c + 1, v, 2) != 2 || v[0] < 0 || v[0] * AL_U > 2 * AL_PI + 1e-7 || fabs(v[1] * AL_U) > AL_PI / 2) err = "place not understood";
            else if (!a->have_model) err = "no pointing model yet";
            else { a->ra = v[0] * AL_U; a->dec = v[1] * AL_U; a->have_star = 1; a->off[0] = a->off[1] = a->to[0] = a->to[1] = a->speed = 0; a->fast = 0; a->hold_ms = 0; a->start_ms = 0; a->refused = 0; a->want_goto = 1; }
            break;
        case 'O':
            state = 1;
            if (al_numbers(c + 1, v, 3) != 3 || fabs(v[0] * AL_U) > GB16_AL_OFFSET_MAX || fabs(v[1] * AL_U) > GB16_AL_OFFSET_MAX || v[2] <= 0) err = "offset out of range";
            else if (!a->have_star) err = "no star is being followed";
            else {
                int32_t running = gb16_al_moving(a) && a->fast;
                a->to[0] = v[0] * AL_U; a->to[1] = v[1] * AL_U; a->rate = v[2] * AL_U > GB16_AL_RATE_MAX ? GB16_AL_RATE_MAX : v[2] * AL_U;
                a->fast = a->rate > GB16_AL_SLOW;
                if (a->fast && !running && gb16_al_moving(a)) { a->hold_ms = GB16_AL_WARN_MS; a->speed = 0; }
            }
            break;
        case 'X': state = 1; if (c[1]) { err = "unknown command"; break; } a->to[0] = a->off[0]; a->to[1] = a->off[1]; a->hold_ms = 0; a->speed = 0; break;
        case 'W': if (c[1]) err = "unknown command"; else if (a->have_model) a->want_save = 1; else err = "no pointing model yet"; break;
        default: err = "unknown command";
    }
    if (err) { snprintf(out, (size_t)n, "E%s", err); return; }
    if (c[0] == 'I') { snprintf(out, (size_t)n, "%.0f,%.0f,%.0f,%.0f", s->lat / AL_U, s->lon / AL_U, s->pressure_hpa * 10, s->temp_c * 10); return; }
    if (!state) { snprintf(out, (size_t)n, "K"); return; }
    if (a->have_star && a->have_model && arrived && !a->want_goto) {
        al_where(a, ea, ee, ms / 86400000.0 + 2440587.5, s, &x, &y);
        if (fabs(x) > 1) x = 0;
    }
    snprintf(out, (size_t)n, "%.0f,%.0f,%.0f,%.0f,%.0f,%d", ea / AL_U, ee / AL_U, ms, x / AL_U, y / AL_U, (!arrived || a->want_goto || a->start_ms > 0 || a->landing || gb16_al_moving(a)) ? 1 : 0);
}
