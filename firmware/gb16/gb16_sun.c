/* gb16_sun.c -- rev L: copied from dvp/stage5/safety/firmware_sun/patch/gb16_sun.c (P5-SAF-3); the only change is the include below,
 * which the target build needs for the math prototypes (sin, floor ...); the host interpreter ignores #include lines. */
#include "gb16_core.h"

/* gb16_sun.c -- P5-SAF-3 (R10.3, REQ-SA-001): go-to Sun exclusion for the GB-16 OnStepX fork.
 * Proposed new file firmware/gb16/gb16_sun.c (C99 subset of the fork core; host-tested with the validated cinterp).
 *  - Sun position: low-precision formulas (Astronomical Almanac / Meeus ch. 25 low accuracy), about 0.01 deg 1950-2050.
 *  - gb16_sun_goto_check(): refuses a go-to whose TARGET is within GB16_SUN_EXCL_DEG of the Sun, or whose PATH (the alt-az
 *    straight-line slew that ALTAZM mounts make, sampled every <= 1 deg) passes within GB16_SUN_EXCL_DEG of the Sun while
 *    the Sun is above GB16_SUN_MIN_ALT_DEG, unless the user has confirmed a full-aperture ISO 12312-2 filter on BOTH
 *    apertures in this power cycle (flag cleared at every power-up; never stored in EEPROM).
 *  - gb16_sun_track_check(): called once a second while tracking or moving by hand-controller rates; returns 1 when the
 *    pointing comes within GB16_SUN_EXCL_DEG of the Sun without the filter flag -> the glue stops the axes and beeps.
 * Return codes: 1 = allowed, 0 = refused (target), -1 = refused (path). */
#define GB16_SUN_EXCL_DEG      15.0
#define GB16_SUN_MIN_ALT_DEG   -1.0
#define GB16_PI 3.14159265358979
#define GB16_D2R (GB16_PI / 180.0)

double gb16_wrap360(double x)
{
    double y = x - 360.0 * floor(x / 360.0);
    return y;
}

void gb16_sun_radec(double jd, double *ra_deg, double *dec_deg)
{
    double n = jd - 2451545.0;
    double L = gb16_wrap360(280.460 + 0.9856474 * n);
    double g = gb16_wrap360(357.528 + 0.9856003 * n) * GB16_D2R;
    double lam = (L + 1.915 * sin(g) + 0.020 * sin(2.0 * g)) * GB16_D2R;
    double eps = (23.439 - 0.0000004 * n) * GB16_D2R;
    *ra_deg = gb16_wrap360(atan2(cos(eps) * sin(lam), cos(lam)) / GB16_D2R);
    *dec_deg = asin(sin(eps) * sin(lam)) / GB16_D2R;
}

double gb16_sep_deg(double ra1, double dec1, double ra2, double dec2)
{
    double c = sin(dec1 * GB16_D2R) * sin(dec2 * GB16_D2R) + cos(dec1 * GB16_D2R) * cos(dec2 * GB16_D2R) * cos((ra1 - ra2) * GB16_D2R);
    if (c > 1.0) { c = 1.0; }
    if (c < -1.0) { c = -1.0; }
    return acos(c) / GB16_D2R;
}

/* local sidereal time (deg) from JD (UT) and east longitude (deg); IAU 1982 GMST, low precision is enough here */
double gb16_lst_deg(double jd, double lon_deg)
{
    double d = jd - 2451545.0;
    return gb16_wrap360(280.46061837 + 360.98564736629 * d + lon_deg);
}

/* alt/az (az from north through east) of an RA/Dec at a latitude and LST; results through pointers */
void gb16_radec_to_altaz(double ra, double dec, double lat, double lst, double *alt, double *az)
{
    double h = (lst - ra) * GB16_D2R;
    double sd = sin(dec * GB16_D2R);
    double cd = cos(dec * GB16_D2R);
    double sl = sin(lat * GB16_D2R);
    double cl = cos(lat * GB16_D2R);
    double sa = sd * sl + cd * cl * cos(h);
    double a = asin(sa);
    double y = -cd * sin(h);
    double x = sd * cl - cd * cos(h) * sl;
    *alt = a / GB16_D2R;
    *az = gb16_wrap360(atan2(y, x) / GB16_D2R);
}

double gb16_altaz_sep(double alt1, double az1, double alt2, double az2)
{
    return gb16_sep_deg(az1, alt1, az2, alt2);
}

int gb16_sun_goto_check(double jd, double lat, double lon, double ra_t, double dec_t, double alt0, double az0, int filter_confirmed)
{
    double sra; double sdec; double salt; double saz; double talt; double taz; double lst; double daz; double step;
    int n; int k;
    if (filter_confirmed) { return 1; }
    gb16_sun_radec(jd, &sra, &sdec);
    if (gb16_sep_deg(ra_t, dec_t, sra, sdec) < GB16_SUN_EXCL_DEG) { return 0; }
    lst = gb16_lst_deg(jd, lon);
    gb16_radec_to_altaz(sra, sdec, lat, lst, &salt, &saz);
    if (salt < GB16_SUN_MIN_ALT_DEG) { return 1; }
    gb16_radec_to_altaz(ra_t, dec_t, lat, lst, &talt, &taz);
    daz = taz - az0;                       /* ALTAZM_UNL takes the shorter way round */
    if (daz > 180.0) { daz = daz - 360.0; }
    if (daz < -180.0) { daz = daz + 360.0; }
    step = fabs(daz);
    if (fabs(talt - alt0) > step) { step = fabs(talt - alt0); }
    n = (int)step + 2;
    for (k = 0; k <= n; k++) {
        double f = (double)k / (double)n;
        double pa = alt0 + f * (talt - alt0);
        double pz = az0 + f * daz;
        if (gb16_altaz_sep(pa, pz, salt, saz) < GB16_SUN_EXCL_DEG) { return -1; }
    }
    return 1;
}

int gb16_sun_track_check(double jd, double lat, double lon, double alt, double az, int filter_confirmed)
{
    double sra; double sdec; double salt; double saz;
    if (filter_confirmed) { return 0; }
    gb16_sun_radec(jd, &sra, &sdec);
    gb16_radec_to_altaz(sra, sdec, lat, gb16_lst_deg(jd, lon), &salt, &saz);
    if (salt < GB16_SUN_MIN_ALT_DEG) { return 0; }
    if (gb16_altaz_sep(alt, az, salt, saz) < GB16_SUN_EXCL_DEG) { return 1; }
    return 0;
}
