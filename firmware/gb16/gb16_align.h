/* gb16_align.h -- star alignment, the mount's side (Teensy).  The page firmware/star_align does the arithmetic of the alignment;
 * the mount keeps the resulting pointing model, applies it to every go-to, and carries out the few movements the page asks for.
 * Plain C99, no Arduino.  SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef GB16_ALIGN_H
#define GB16_ALIGN_H
#include <stdint.h>

#define GB16_AL_TERMS 14          /* IA IE AN AE NPAE CA TF A1S A1C A2S A2C E1S E2S E2C, rad; meaning: star_align/engine.js */
#define GB16_AL_START_MS 4000     /* an accepted go-to counts as moving for this long at most until the slew begins (2 s warning first) */
#define GB16_AL_WARN_MS 2000      /* buzzer before every sweep that starts from rest or from a slow move (P5-SAF-8) */
#define GB16_AL_SLOW 0.001746     /* rad/s, 0.1 deg/s (1.7 mm/s one metre from the axis): slower moves, for centring and its corrections, start without it */
#define GB16_AL_SILENT_MS 5000    /* a movement stops when the page has not been heard for this long */
#define GB16_AL_OFFSET_MAX 0.27   /* rad, 15 deg: the widest sweep is 12 */
#define GB16_AL_RATE_MAX 0.0349   /* rad/s, 2 deg/s (D-031) */
#define GB16_AL_LAND_RATE 0.00116 /* rad/s, 4 arcmin/s: takes out what a go-to is off by */
#define GB16_AL_ACCEL 0.0349      /* rad/s^2 */

typedef struct { double lat, lon, pressure_hpa, temp_c; } gb16_al_site_t;             /* rad, east positive */
typedef struct { uint32_t magic; double p[GB16_AL_TERMS]; uint32_t crc; } gb16_al_record_t;   /* as kept in NV memory */
typedef struct {
    double p[GB16_AL_TERMS]; int32_t have_model;
    double ra, dec; int32_t have_star;                       /* apparent place of the star being followed */
    double off[2], to[2], rate, speed;                       /* offset from it on the sky, x right, y up */
    int32_t fast, hold_ms, silent_ms;
    int32_t want_goto, want_save;                            /* requests to the glue; it clears them */
    int32_t start_ms;                                        /* > 0: go-to accepted, slew not begun yet; the glue sets and clears it */
    int32_t landing;                                         /* a go-to is under way: gb16_al_land when the slew is over */
    int32_t refused;                                         /* the glue sets it when a go-to is refused; told to the page once */
    double q[GB16_AL_TERMS]; int32_t got;                    /* a model on its way in: terms received so far */
} gb16_al_t;

void gb16_al_init(gb16_al_t *a);
void gb16_al_to_sky(const double *p, double ea, double ee, double *az, double *alt);
int32_t gb16_al_to_enc(const double *p, double az, double alt, double *ea, double *ee);        /* 1 = found */
int32_t gb16_al_model_ok(const double *p);
void gb16_al_pack(const gb16_al_t *a, gb16_al_record_t *r);
int32_t gb16_al_unpack(gb16_al_t *a, const gb16_al_record_t *r);                               /* 0 = refused, model unchanged */
void gb16_al_horizontal(double ra_app, double dec_app, double jd, const gb16_al_site_t *s, double *az, double *alt);
int32_t gb16_al_target(const gb16_al_t *a, double jd, const gb16_al_site_t *s, double *ea, double *ee);   /* where the encoders should read now */
int32_t gb16_al_path(const gb16_al_t *a, double jd, const gb16_al_site_t *s, double *az0, double *alt0, double *az1, double *alt1);  /* ends of the movement asked for, rad */
/* the slew is over: start from where the encoders say the tube is and drive the rest of the way, instead of leaving it to the slow trim */
void gb16_al_land(gb16_al_t *a, double ea, double ee, double jd, const gb16_al_site_t *s);
/* how fast the encoder readings must change now, rad/s: the axes are DRIVEN at this rate; the tracking loop only trims (30 arcsec/s at most) */
int32_t gb16_al_rate(const gb16_al_t *a, double jd, const gb16_al_site_t *s, double *va, double *ve);
void gb16_al_tick(gb16_al_t *a, int32_t dt_ms);                                                /* moves the offset */
int32_t gb16_al_moving(const gb16_al_t *a);
/* one command of the page; writes the answer, under 78 characters (OnStepX takes frames of 79 and drops spaces).  arrived: the axes are on target; ms: UT, ms since 1970 */
void gb16_al_command(gb16_al_t *a, const char *cmd, double ea, double ee, double ms, int32_t arrived, const gb16_al_site_t *s, char *out, int32_t n);
#endif
