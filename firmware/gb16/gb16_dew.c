/* gb16_dew.c -- P3-ELE-1 / P3-DET-2 closed-loop secondary-mirror heaters and eyepiece straps (OnStepX fork, features 2, 3,
 * 5, 6).  Port of controls/gb16_dew.py (M2Heater, eyepiece_duty, dew_point).  Every GB16_DEW_PERIOD_S the glue reads the
 * outside BME280 (T, RH) and each M2 DS18B20, calls gb16_dew_duty() and time-proportions the output with
 * gb16_time_prop_on().  All heater outputs are off in reset (hardware pull-downs, board rev J).
 */
#include "gb16_core.h"

float gb16_dew_point(float t_c, float rh_pct)
{
    /* Magnus form, a = 17.625, b = 243.04 C (as controls/gb16_dew.py [ASSUME, standard meteorological formula]) */
    float a = 17.625f, b = 243.04f, g;
    if (rh_pct < 0.1f) rh_pct = 0.1f;
    g = logf(rh_pct / 100.0f) + a * t_c / (b + t_c);
    return b * g / (a - g);
}

float gb16_dew_setpoint(float t_amb, float t_dew)
{
    float s = t_dew + GB16_DEW_MARGIN_K;
    return (t_amb > s) ? t_amb : s;
}

void gb16_dew_init(gb16_dew_t *d)
{
    d->i = 0.0f;
}

float gb16_dew_duty(gb16_dew_t *d, float t_amb, float t_dew, float t_m2, int32_t m2_valid, float dt)
{
    float sp, e, u;
    if (!m2_valid || !(t_m2 > -60.0f && t_m2 < 80.0f)) {
        d->i = 0.0f;
        return GB16_DEW_FAILSAFE_DUTY;          /* sensor lost: never full on, never off */
    }
    sp = gb16_dew_setpoint(t_amb, t_dew);
    if (t_m2 > sp + GB16_DEW_OVER_K) {
        d->i = 0.0f;
        return 0.0f;
    }
    e = sp - t_m2;
    d->i = d->i + GB16_DEW_KI * e * dt;
    if (d->i < 0.0f) d->i = 0.0f;
    if (d->i > 1.0f) d->i = 1.0f;
    u = GB16_DEW_KP * e + d->i;
    if (u < 0.0f) u = 0.0f;
    if (u > 1.0f) u = 1.0f;
    return u;
}

float gb16_eyepiece_duty(float t_amb, float t_dew)
{
    float m = t_amb - t_dew;
    float u = (GB16_EYE_OFF_ABOVE_K - m) / (GB16_EYE_OFF_ABOVE_K - GB16_EYE_FULL_BELOW_K);
    if (u < 0.0f) u = 0.0f;
    if (u > 1.0f) u = 1.0f;
    return u;
}

int32_t gb16_time_prop_on(float duty, float t_in_period_s, float period_s)
{
    return t_in_period_s < duty * period_s;
}
