/* gb16_trackloop.c -- D-017 (P3-FW-2): encoder-closed tracking correction, one instance per axis.
 * Design and stability: dvp/stage4/electronics_firmware/d017_trackloop (loop_design.py, trackloop.py = Python twin).
 *
 * Call pattern (OnStepX axis task, glue gb16_onstepx_glue.cpp):
 *   every 10 ms : gb16_tl_read(&loop, encoder_arcsec, crc_ok)
 *   every 100 ms: u = gb16_tl_step(&loop, target_arcsec, stall_trip, slewing);  axis rate = feed-forward rate + u
 * Open loop (fault, slewing, disabled) returns u = 0, i.e. exactly the way-A behaviour (PE table and backlash
 * compensation of OnStepX stay active in both modes).
 */
#include "gb16_core.h"

void gb16_tl_init(gb16_trackloop_t *t, int32_t enabled)
{
    t->state = GB16_TL_OPEN;
    t->integ = 0.0f;
    t->u_next = 0.0f;
    t->bad = 0;
    t->good_s = GB16_TL_T_GOOD_S;     /* healthy at start: engage at the first sample with a good read */
    t->trip_s = 0.0f;
    t->soft_s = 0.0f;
    t->last = 0.0f;
    t->have_last = 0;
    t->acc = 0.0f;
    t->nacc = 0;
    t->faults = 0;
    t->enabled = enabled;
}

int32_t gb16_tl_read(gb16_trackloop_t *t, float value_as, int32_t crc_ok)
{
    int32_t ok = crc_ok;
    if (ok && t->have_last && fabsf(value_as - t->last) > GB16_TL_GLITCH_AS) ok = 0;
    if (ok) {
        t->last = value_as;
        t->have_last = 1;
        t->acc += value_as;
        t->nacc += 1;
        t->bad = 0;
    } else {
        t->bad += 1;
    }
    return ok;
}

static void tl_open(gb16_trackloop_t *t, int32_t fault)
{
    t->state = GB16_TL_OPEN;
    t->integ = 0.0f;
    t->u_next = 0.0f;
    t->good_s = 0.0f;
    t->trip_s = 0.0f;
    if (fault) t->faults += 1;
}

float gb16_tl_step(gb16_trackloop_t *t, float target_as, int32_t stall_trip, int32_t slewing)
{
    int32_t healthy = (t->bad < GB16_TL_N_BAD) && (t->nacc > 0) && !stall_trip;
    float meas = 0.0f;
    float u_out;
    /* after rev M: when readings are refused for this long the axis really has moved (a slew at 2 deg/s is 72 arcsec a reading, over
     * GB16_TL_GLITCH_AS, or a push by hand).  Compare with a new reading from now on; before, all later ones were refused for good. */
    if (t->bad >= GB16_TL_N_BAD) t->have_last = 0;
    if (t->nacc > 0) meas = t->acc / (float)t->nacc;
    t->acc = 0.0f;
    t->nacc = 0;
    u_out = t->u_next;                              /* one sample of compute delay */
    if (!t->enabled || slewing) {                   /* go-to: OnStepX slews open loop, the loop restarts on arrival */
        if (t->state == GB16_TL_CLOSED) tl_open(t, 0);
        t->good_s = GB16_TL_T_GOOD_S;
        return 0.0f;
    }
    if (t->state == GB16_TL_CLOSED) {
        if (!healthy) {
            tl_open(t, 1);
        } else {
            float e = target_as - meas;
            float lim = (t->soft_s < GB16_TL_SOFT_S) ? GB16_TL_SOFT_U : GB16_TL_U_MAX;
            float u;
            t->trip_s = (fabsf(e) > GB16_TL_E_TRIP_AS) ? t->trip_s + GB16_TL_TS_S : 0.0f;
            if (t->trip_s > GB16_TL_T_TRIP_S) {
                tl_open(t, 1);
            } else {
                t->soft_s += GB16_TL_TS_S;
                u = GB16_TL_KP * e + t->integ;
                if (u > lim) {
                    u = lim;
                } else if (u < -lim) {
                    u = -lim;
                } else {
                    t->integ += GB16_TL_KI * GB16_TL_TS_S * e;      /* conditional integration: no wind-up */
                }
                t->u_next = u;
            }
        }
    } else {
        t->good_s = healthy ? t->good_s + GB16_TL_TS_S : 0.0f;
        if (t->good_s >= GB16_TL_T_GOOD_S) {
            t->state = GB16_TL_CLOSED;
            t->integ = 0.0f;
            t->soft_s = 0.0f;
            t->trip_s = 0.0f;
            t->u_next = 0.0f;
        }
    }
    return u_out;
}
