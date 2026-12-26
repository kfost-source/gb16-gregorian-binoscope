/* gb16_safety.c -- rev L (Stage 5) safety functions of the GB-16 OnStepX fork, plain C99 like the rest of the core:
 *   D-029       docking-anvil interlock: debounce of ANVIL_OK, altitude motion inhibited while the anvil is not fitted
 *   P5-SAF-3    Sun exclusion gate: no valid time -> refuse; J2000 coordinates precessed to the equinox of date (JNow) before
 *               the check of gb16_sun.c; an alt-az path check for slews given in alt-az (park)
 *   P5-SAF-3b / P5-ENV-5  park position (INTERFACE_revL.md item 2)
 *   P5-SAF-8    2 s buzzer before a slew started from a command channel (app, web page, computer)
 *   P4-INT-61   power-switch ring: lowest step by night, user may switch it off
 *   P5-SAF-15b / P4-INT-62  fine-stage drivers enabled only while a move is in progress; IHOLD = 0
 * Host-tested with the validated C-subset interpreter: dvp/stage5/revL/elec/fw_tests.  NOT YET COMPILED ON A TARGET (H-FM-1).
 * GPL-3.0 (part of the Corresponding Source of the OnStepX fork).
 */
#include "gb16_core.h"

#define GB16_S_PI   3.14159265358979
#define GB16_S_D2R  (GB16_S_PI / 180.0)
#define GB16_AS2R   (GB16_S_D2R / 3600.0)

/* ------------------------------------------------------------------------------------------------ D-029 anvil interlock */
void gb16_anvil_init(gb16_anvil_t *a)
{
    a->ok = 0;                 /* fail-safe: not fitted until GB16_ANVIL_DEBOUNCE_N closed reads have been seen */
    a->cnt = 0;
    a->losses = 0;
}

/* pin_level: electrical level of ANVIL_OK (0 = low = switch closed = anvil fitted).  Returns 1 when the debounced state changed. */
int32_t gb16_anvil_poll(gb16_anvil_t *a, int32_t pin_level)
{
    int32_t want = (pin_level == 0) ? 1 : 0;
    if (want == a->ok) {
        a->cnt = 0;
        return 0;
    }
    a->cnt += 1;
    if (a->cnt >= GB16_ANVIL_DEBOUNCE_N) {
        a->ok = want;
        a->cnt = 0;
        if (!want) a->losses += 1;
        return 1;
    }
    return 0;
}

/* the altitude rate the axis may run at (any unit): 0 while the anvil is not fitted.  Azimuth is not filtered. */
float gb16_anvil_alt_rate(const gb16_anvil_t *a, float alt_rate)
{
    if (a->ok) return alt_rate;
    return 0.0f;
}

/* a go-to (or park) is allowed when the anvil is fitted or when it does not move the altitude axis (pure azimuth move) */
int32_t gb16_anvil_goto_allowed(const gb16_anvil_t *a, double alt_from_deg, double alt_to_deg)
{
    if (a->ok) return 1;
    if (fabs(alt_to_deg - alt_from_deg) < 0.001) return 1;
    return 0;
}

/* ------------------------------------------------------------------------------------------------ P5-SAF-3 gate, JNow
 * Rigorous precession J2000.0 -> equinox of date (IAU 1976, Meeus "Astronomical Algorithms" eq. 21.3/21.4); nutation and
 * aberration (< 0.01 deg) are left out: irrelevant against the 15 deg exclusion.  Used when a command channel gives J2000
 * coordinates (e.g. an Alpaca client with EquatorialSystem J2000); OnStepX's LX200 coordinates are already JNow. */
void gb16_precess_j2000_to_date(double jd, double *ra_deg, double *dec_deg)
{
    double t = (jd - 2451545.0) / 36525.0;
    double zeta = (2306.2181 * t + 0.30188 * t * t + 0.017998 * t * t * t) * GB16_AS2R;
    double z = (2306.2181 * t + 1.09468 * t * t + 0.018203 * t * t * t) * GB16_AS2R;
    double th = (2004.3109 * t - 0.42665 * t * t - 0.041833 * t * t * t) * GB16_AS2R;
    double a0 = *ra_deg * GB16_S_D2R;
    double d0 = *dec_deg * GB16_S_D2R;
    double A = cos(d0) * sin(a0 + zeta);
    double B = cos(th) * cos(d0) * cos(a0 + zeta) - sin(th) * sin(d0);
    double C = sin(th) * cos(d0) * cos(a0 + zeta) + cos(th) * sin(d0);
    double ra = (atan2(A, B) + z) / GB16_S_D2R;
    ra = ra - 360.0 * floor(ra / 360.0);
    if (C > 1.0) C = 1.0;
    if (C < -1.0) C = -1.0;
    *ra_deg = ra;
    *dec_deg = asin(C) / GB16_S_D2R;
}

double gb16_sun_alt_deg(double jd, double lat, double lon)
{
    double sra; double sdec; double alt; double az;
    gb16_sun_radec(jd, &sra, &sdec);
    gb16_radec_to_altaz(sra, sdec, lat, gb16_lst_deg(jd, lon), &alt, &az);
    return alt;
}

/* the go-to entry point of the glue: 1 allowed, 0 refused (target), -1 refused (path), GB16_SUN_REFUSE_NOTIME no valid time.
 * coords_j2000: 1 when the command gave J2000 coordinates (precessed here), 0 for JNow. */
int32_t gb16_sun_goto_gate(int32_t time_valid, int32_t coords_j2000, double jd, double lat, double lon, double ra, double dec,
                           double alt0, double az0, int32_t filter_confirmed)
{
    double r = ra;
    double d = dec;
    if (filter_confirmed) return 1;
    if (!time_valid) return GB16_SUN_REFUSE_NOTIME;
    if (coords_j2000) gb16_precess_j2000_to_date(jd, &r, &d);
    return gb16_sun_goto_check(jd, lat, lon, r, d, alt0, az0, 0);
}

/* a slew given in alt-az (park, home): target and straight alt-az path, sampled every <= 1 deg, as gb16_sun_goto_check.
 * 1 allowed, 0 refused (target within the exclusion), -1 refused (path). */
int32_t gb16_sun_path_altaz(double jd, double lat, double lon, double alt0, double az0, double alt1, double az1, int32_t filter_confirmed)
{
    double sra; double sdec; double salt; double saz; double daz; double step; double f;
    int32_t n; int32_t k;
    if (filter_confirmed) return 1;
    gb16_sun_radec(jd, &sra, &sdec);
    gb16_radec_to_altaz(sra, sdec, lat, gb16_lst_deg(jd, lon), &salt, &saz);
    if (salt < GB16_SUN_MIN_ALT_DEG) return 1;
    if (gb16_altaz_sep(alt1, az1, salt, saz) < GB16_SUN_EXCL_DEG) return 0;
    daz = az1 - az0;
    if (daz > 180.0) daz = daz - 360.0;
    if (daz < -180.0) daz = daz + 360.0;
    step = fabs(daz);
    if (fabs(alt1 - alt0) > step) step = fabs(alt1 - alt0);
    n = (int32_t)step + 2;
    for (k = 0; k <= n; k++) {
        f = (double)k / (double)n;
        if (gb16_altaz_sep(alt0 + f * (alt1 - alt0), az0 + f * daz, salt, saz) < GB16_SUN_EXCL_DEG) return -1;
    }
    return 1;
}

/* ------------------------------------------------------------------------------------------------ P5-SAF-3b park position */
void gb16_park_altaz(double lat_deg, double *alt_deg, double *az_deg)
{
    *alt_deg = GB16_PARK_ALT_DEG;
    *az_deg = (lat_deg >= 0.0) ? 0.0 : 180.0;     /* toward the visible celestial pole */
}

/* ------------------------------------------------------------------------------------------------ P5-SAF-8 pre-motion warning */
void gb16_sw_init(gb16_slewwarn_t *w)
{
    w->state = GB16_SW_IDLE;
    w->t_ms = 0;
    w->warnings = 0;
}

/* a slew is requested; returns 1 when it may start at once (wired handset), 0 when the warning has started */
int32_t gb16_sw_request(gb16_slewwarn_t *w, int32_t source)
{
    if (source == GB16_SRC_HANDSET) {
        w->state = GB16_SW_GO;
        return 1;
    }
    if (w->state != GB16_SW_WARN) {              /* a second request during a warning does not shorten or restart it */
        w->state = GB16_SW_WARN;
        w->t_ms = 0;
        w->warnings += 1;
    }
    return 0;
}

/* called every dt_ms; returns 1 while the buzzer must sound */
int32_t gb16_sw_tick(gb16_slewwarn_t *w, int32_t dt_ms)
{
    if (w->state != GB16_SW_WARN) return 0;
    w->t_ms += dt_ms;
    if (w->t_ms >= GB16_REMOTE_SLEW_WARN_MS) {
        w->state = GB16_SW_GO;
        return 0;
    }
    return 1;
}

/* returns 1 once when the slew may start now (the glue then starts the stored go-to) */
int32_t gb16_sw_take_start(gb16_slewwarn_t *w)
{
    if (w->state == GB16_SW_GO) {
        w->state = GB16_SW_IDLE;
        return 1;
    }
    return 0;
}

/* a stop / abort during the warning: the slew never starts */
void gb16_sw_cancel(gb16_slewwarn_t *w)
{
    w->state = GB16_SW_IDLE;
    w->t_ms = 0;
}

/* ------------------------------------------------------------------------------------------------ P4-INT-61 ring level */
int32_t gb16_ring_level(int32_t day_level, int32_t night_level, int32_t time_valid, double sun_alt_deg)
{
    int32_t lv = day_level;
    if (!time_valid || sun_alt_deg < GB16_RING_NIGHT_SUN_ALT) lv = night_level;
    if (lv < 0) lv = 0;
    if (lv > GB16_LED_LEVELS - 1) lv = GB16_LED_LEVELS - 1;
    return lv;
}

/* ------------------------------------------------------------------------------------------------ P5-SAF-15b / P4-INT-62
 * EN level of both fine-stage drivers (1 = high = disabled).  The glue pulls EN low just before gb16_fs_update (so that an
 * XTARGET written by it is executed by a powered stage), then sets EN to the value returned here with moved = the return of
 * gb16_fs_update; every 0.1 s afterwards it calls this with reached = both drivers report the target reached (TMC5160
 * RAMP_STAT position_reached [HUMAN H-4]).  No move: the drivers are off again at once.  A move that does not finish within
 * GB16_FS_EN_TIMEOUT_S is counted and the drivers are switched off (the lead screws hold). */
int32_t gb16_fs_en_level(gb16_fs_t *f, int32_t moved, int32_t reached, float dt)
{
    if (!f->enabled) {
        f->en_s = 0.0f;
        return 1;
    }
    if (moved > 0) {
        f->en_s = GB16_FS_EN_TIMEOUT_S;
    } else if (f->en_s > 0.0f) {
        if (reached) {
            f->en_s = 0.0f;
        } else {
            f->en_s -= dt;
            if (f->en_s <= 0.0f) {
                f->en_s = 0.0f;
                f->en_timeouts += 1;
            }
        }
    }
    return (f->en_s > 0.0f) ? 0 : 1;
}

/* TMC5160 current scale CS (0..31) for an r.m.s. phase current, GLOBALSCALER 256:
 * I_rms = (CS + 1) / 32 * VFS / Rsense / sqrt(2)  [HUMAN H-4: formula and VFS from the ADI TMC5160A data sheet] */
int32_t gb16_tmc_cs(float i_rms_ma, float rsense_ohm)
{
    float x;
    int32_t cs;
    if (i_rms_ma <= 0.0f) return 0;
    x = 32.0f * (i_rms_ma / 1000.0f) * rsense_ohm * 1.41421356f / GB16_TMC_VFS_V - 1.0f;
    cs = (int32_t)(x + 0.5f);
    if (cs < 0) cs = 0;
    if (cs > 31) cs = 31;
    return cs;
}

/* IHOLD_IRUN register value: IHOLD bits 0-4, IRUN bits 8-12, IHOLDDELAY bits 16-19.  ihold_ma 0 gives IHOLD 0 (the lowest
 * scale); the stage current is really zero only with EN high, which gb16_fs_en_level does between moves. */
int32_t gb16_tmc_ihold_irun(float irun_ma, float ihold_ma, float rsense_ohm, int32_t iholddelay)
{
    int32_t ih = gb16_tmc_cs(ihold_ma, rsense_ohm);
    int32_t ir = gb16_tmc_cs(irun_ma, rsense_ohm);
    if (iholddelay < 0) iholddelay = 0;
    if (iholddelay > 15) iholddelay = 15;
    return ih + ir * 256 + iholddelay * 65536;
}

/* ------------------------------------------------------------------------------------------------ safety loop: cage clamps + red altitude lock */
void gb16_loop_init(gb16_loop_t *p)
{
    p->ok = 0;
    p->off = 1;
    p->cnt = 0;
    p->polls = 0;
    p->opens = 0;
}

/* One read of LOOP_OPEN (0 = closed).  Returns GB16_LOOP_... when something changed. */
int32_t gb16_loop_poll(gb16_loop_t *p, int32_t pin_level)
{
    int32_t closed = (pin_level == 0) ? 1 : 0;
    if (p->polls < GB16_LOOP_BOOT_N) {
        p->polls = p->polls + 1;
    }
    if (closed == p->ok) {
        p->cnt = 0;
        return GB16_LOOP_NONE;
    }
    p->cnt = p->cnt + 1;
    if (p->cnt < (closed ? GB16_LOOP_CLOSE_N : GB16_LOOP_OPEN_N)) {
        return GB16_LOOP_NONE;
    }
    p->cnt = 0;
    p->ok = closed;
    if (!closed) {
        p->off = 1;
        p->opens = p->opens + 1;
        return GB16_LOOP_OPENED;
    }
    if (p->opens == 0 && p->polls < GB16_LOOP_BOOT_N) {
        p->off = 0;
        return GB16_LOOP_READY;
    }
    return GB16_LOOP_CLOSED;
}

int32_t gb16_loop_resume(gb16_loop_t *p)
{
    if (!p->ok) {
        return 1;
    }
    p->off = 0;
    return 0;
}

/* The lock cannot be in when the tube stands away from level: then an open loop is a loose cage clamp (or a broken wire) with nothing
 * but the friction clutch holding a tail-heavy tube.  Altitude not known: alarm. */
int32_t gb16_loop_alarm(const gb16_loop_t *p, int32_t alt_known, double alt_deg)
{
    if (p->ok || (p->opens == 0 && p->polls < 100)) {        /* the first second after power-up is not a fault */
        return 0;
    }
    if (!alt_known) {
        return 1;
    }
    return (alt_deg > GB16_LOOP_LOCK_ALT_DEG || alt_deg < -GB16_LOOP_LOCK_ALT_DEG) ? 1 : 0;
}
