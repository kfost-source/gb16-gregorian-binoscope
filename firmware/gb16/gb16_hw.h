/* gb16_hw.h -- the arithmetic and the chip protocols behind the motor interface (gb16_board_glue.cpp): encoder frames, driver registers,
 * axis rates, the place being followed, stored records.  Plain C99, no Arduino, no OnStepX; tested on a PC by firmware/test/test_motor_interface.py.
 * SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef GB16_HW_H
#define GB16_HW_H
#include <stdint.h>
#include "gb16_align.h"

/* ---- IncOder BiSS-C encoder, read pin by pin.  Why not OnStepX's Bissc class: its read() hands out the last good value for up to a second
 * after the encoder has gone, it blocks interrupts for the whole frame (motor steps come every 28 us in a page sweep), and OnStepX makes no
 * encoder object for a step/direction axis. */
#define GB16_BISS_OK       0
#define GB16_BISS_BUSY     1      /* line held low before the start */
#define GB16_BISS_NOACK    2      /* no answer: unplugged, no supply */
#define GB16_BISS_NOSTART  3
#define GB16_BISS_CRC      4
#define GB16_BISS_ERRBIT   5      /* the encoder itself says the position is not valid */
#define GB16_ENC_COUNTS    4194304.0
void gb16_hal_biss_delay(void);   /* half a clock period: 500 ns, 1 MHz (the encoder takes 600 kHz to 2 MHz) */
void gb16_hal_pin_write(int32_t pin, int32_t level);
int32_t gb16_hal_pin_read(int32_t pin);
void gb16_hal_spi_delay(void);
uint32_t gb16_biss_crc6(uint32_t data24);
int32_t gb16_biss_read(int32_t ma, int32_t slo, uint32_t *count);          /* one frame; GB16_BISS_... */

typedef struct { double good, cand; uint32_t t_good, t_cand; int32_t have, have_cand; } gb16_plaus_t;
/* a wrong frame passes the 6-bit check once in 64: a jump no axis can make is believed only when the next reading confirms it.  1 = use it */
int32_t gb16_plaus(gb16_plaus_t *p, double deg, uint32_t now_ms);

/* ---- TMC5160 drivers: registers read back over the same software SPI as gb16_swspi_tmc_write [HUMAN H-4: addresses and bits against the data sheet] */
#define GB16_TMC_GSTAT      0x01
#define GB16_TMC_IOIN       0x04
#define GB16_TMC_RAMP_STAT  0x35
#define GB16_TMC_DRV_STATUS 0x6F
#define GB16_DRV_OK         0
#define GB16_DRV_SILENT     1     /* no TMC5160 answers: no 24 V, not plugged in */
#define GB16_DRV_NOT_ON     2     /* told to be on, but its enable input is off */
#define GB16_DRV_NOT_OFF    3     /* told to be off, but its enable input is on: the dangerous one */
#define GB16_DRV_RESET      4     /* it has restarted and lost its currents and microsteps */
#define GB16_DRV_HOT        5
#define GB16_DRV_SHORT      6
uint32_t gb16_swspi_tmc_read(int32_t cs, int32_t sck, int32_t sdi, int32_t sdo, int32_t reg);
int32_t gb16_drv_judge(uint32_t ioin, uint32_t gstat, uint32_t drv_status, int32_t want_on);
int32_t gb16_fs_reached(uint32_t ramp_stat_x, uint32_t ramp_stat_y);
const char *gb16_drv_text(int32_t code);

/* ---- axis rates, arcsec/s: the one place where a rate can be stopped */
typedef struct { int32_t may_run, anvil_ok, alt_known; double alt_deg, alt_min, alt_max; } gb16_ratelim_t;
float gb16_rate_out(int32_t axis, float rate, const gb16_ratelim_t *l);
/* outside the altitude limits and moving further out (1); used for the moves OnStepX makes by itself */
int32_t gb16_alt_overrun(double alt_deg, double alt_min, double alt_max, double rate_as);

/* ---- a move faster than tracking that did not come from our own rates, seen in the motor's step count, whoever started it */
typedef struct { double last, rate; int32_t have, fast, hold_ms; } gb16_fast_t;    /* rate: as measured, arcsec/s */
#define GB16_FAST_ON_AS   250.0
#define GB16_FAST_OFF_AS  200.0
/* own_a, own_b: our own rate before and after the interval */
int32_t gb16_fast_poll(gb16_fast_t *f, double cmd_as, double own_a, double own_b, int32_t dt_ms);

/* ---- the place in the sky being followed; angles in rad, equinox of date */
typedef struct { int32_t have; double ra, dec, jd; } gb16_follow_t;
void gb16_follow_radec(gb16_follow_t *f, double ra, double dec, double jd);
void gb16_follow_here(gb16_follow_t *f, double az, double alt, double jd, const gb16_al_site_t *s);
/* rate: 1 = stars; the Moon and the Sun are slower; dra, ddec: extra motion.  All in units of the sidereal rate, as in OnStepX */
void gb16_follow_place(gb16_follow_t *f, double jd, double rate, double dra, double ddec, const gb16_al_site_t *s, double *az, double *alt);

int32_t gb16_time_ok(int32_t ready, double jd, double lat_deg, double lon_deg);
int32_t gb16_temp_ok(float t);                                             /* a DS18B20 reads 85 before its first measurement and -127 when gone */

/* ---- stored records.  OnStepX's store takes 144 bytes an entry and has room for little more than one copy of ours, so each record is kept once, in
 * numbered parts under one checksum: a power cut in the middle of writing leaves "no record", never a mixture.  What that costs: the star
 * alignment has to be done again, the light level goes back to the default; the two factory records are written on the bench only. */
#define GB16_ST_ENTRY 144
#define GB16_ST_MAX   500
int32_t gb16_hal_nv_put(int32_t key, const void *p, int32_t n);            /* 0 = done; n up to GB16_ST_ENTRY */
int32_t gb16_hal_nv_get(int32_t key, void *p, int32_t n);                  /* 0 = found, exactly n bytes */
int32_t gb16_store_save(int32_t area, const void *p, int32_t n);           /* 0 = saved and read back */
int32_t gb16_store_load(int32_t area, void *p, int32_t n);                 /* 0 = loaded; else p is unchanged */

/* the two factory records of an instrument */
#define GB16_FACTORY_MAGIC 0x47423146u
typedef struct {
    uint32_t magic;
    float enc_zero_deg[2];                                                 /* added to the encoder's angle: azimuth from north, altitude from level */
    int32_t enc_dir[2];                                                    /* 1 or -1 */
} gb16_factory_t;
typedef struct { int16_t tab[2][10][9]; float grad[2][3], trim[2]; } gb16_factory_fs_t;      /* fine stage */
int32_t gb16_factory_ok(const gb16_factory_t *r);
#endif
