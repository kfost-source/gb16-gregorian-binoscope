/* gb16_stall.c -- P3-FW-1 stall / slip / obstruction detector, per axis, every GB16_ST_POLL_S (20 ms), in the OnStepX axis
 * task (way B: the mount computer reads the encoders, D-017).  Port of dvp/stage3/firmware_motion/stall_detector.py
 * (Detector), with the sliding window held in a ring buffer instead of a Python list.
 * Requirement after D-015: REQ-EL-004 'stall detection within 1 s or before 10 arcsec of blocked travel'.
 * On a trip the glue disables BOTH mount drivers (EN high) at once, stops go-to and tracking, sounds the buzzer, sets
 * the light pattern GB16_LED_PAT_FAULT and reports "obstruction" to the handset and web page.  The worm self-locks.
 */
#include "gb16_core.h"

void gb16_st_init(gb16_stall_t *s)
{
    int32_t i;
    for (i = 0; i < GB16_ST_HIST; i++) {
        s->hc[i] = 0.0f;
        s->he[i] = 0.0f;
    }
    s->head = 0;
    s->n = 0;
    s->since_rev = 0.0f;
    s->last_dir = 0;
    s->cum = 0.0f;
    s->tripped = 0;
}

int32_t gb16_st_update(gb16_stall_t *s, float d_cmd, float d_enc, int32_t slewing)
{
    int32_t direction = (d_cmd > 0.0f) - (d_cmd < 0.0f);
    int32_t sgn, nwin, i, k;
    float rate, win, sc, se;
    if (direction != 0 && s->last_dir != 0 && direction != s->last_dir) {
        s->since_rev = 0.0f;
        s->cum = 0.0f;
        s->n = 0;
    }
    if (direction != 0) s->last_dir = direction;
    sgn = (s->last_dir != 0) ? s->last_dir : 1;
    s->since_rev += fabsf(d_cmd);
    s->cum += (d_cmd - d_enc) * (float)sgn;
    s->hc[s->head] = d_cmd;
    s->he[s->head] = d_enc;
    s->head = (s->head + 1) % GB16_ST_HIST;
    if (s->n < GB16_ST_HIST) s->n += 1;
    rate = fabsf(d_cmd) / GB16_ST_POLL_S;
    if (rate > 0.0f) {
        win = 1.5f * GB16_ST_TRACK_AS / rate;
        if (win < GB16_ST_WINDOW_S) win = GB16_ST_WINDOW_S;
    } else {
        win = GB16_ST_MAX_WINDOW_S;
    }
    if (win > GB16_ST_MAX_WINDOW_S) win = GB16_ST_MAX_WINDOW_S;
    nwin = (int32_t)(win / GB16_ST_POLL_S + 0.5f);
    if (nwin < 1) nwin = 1;
    if (s->n > nwin) s->n = nwin;                   /* drop the oldest entries beyond the window */
    if (slewing) {
        if (s->cum > GB16_ST_SLEW_AS) s->tripped = 1;
        return s->cum > GB16_ST_SLEW_AS;
    }
    if (s->since_rev < GB16_ST_BACKLASH_MASK) return 0;
    sc = 0.0f;
    se = 0.0f;
    for (i = 0; i < s->n; i++) {
        k = (s->head - 1 - i + GB16_ST_HIST) % GB16_ST_HIST;
        sc += s->hc[k];
        se += s->he[k];
    }
    if ((sc - se) * (float)sgn > GB16_ST_TRACK_AS) {
        s->tripped = 1;
        return 1;
    }
    return 0;
}

/* ---- after rev M: from positions to differences ------------------------------------------------------------------------
 * Up to rev M the glue subtracted consecutive readings itself.  Three faults came from that:
 *   - an azimuth reading that jumps between 360 and 0 deg looked like a blocked axis: motors off at north;
 *   - the first difference after power-up was the whole absolute reading (nothing to subtract from yet).  It went into the running
 *     total 'cum', and a blocked first slew was not noticed until the motor had been commanded that far;
 *   - a push by hand went into 'cum' in the same way: a missed block or a false stop at the next slew.
 * gb16_sp_poll() has no difference before the second reading, and starts the running total afresh at the start of each slew.
 *   - a fourth: the 10 arcsec limit for tracking was applied to a second that could still contain the end of a slew, or a fast sweep of the
 *     alignment page.  Over the up to 2 deg moved in it, the encoder's own small error alone can add up to nearly 10 arcsec: a rare false
 *     stop.  Now everything faster than GB16_ST_FAST_AS is judged as a slew (200 arcsec), and the tracking window starts empty after it.
 */
void gb16_sp_init(gb16_stallpoll_t *q)
{
    gb16_st_init(&q->d);
    q->last_cmd = 0.0f;
    q->last_enc = 0.0f;
    q->have_last = 0;
    q->was_slewing = 0;
    q->missed = 0;
}

/* without readings a blocked axis cannot be noticed.  While tracking the correction loop opens and tracking goes on, as before; a move
 * faster than tracking is stopped.  The count runs on at rest, so that a new move can be refused. */
int32_t gb16_sp_missed(gb16_stallpoll_t *q, int32_t fast)
{
    if (q->missed < GB16_ST_MISSED_MAX) q->missed += 1;
    return fast && q->missed >= GB16_ST_MISSED_MAX;
}

int32_t gb16_sp_poll(gb16_stallpoll_t *q, float cmd_as, float enc_as, int32_t slewing)
{
    int32_t trip = 0;
    q->missed = 0;
    if (q->have_last && fabsf(cmd_as - q->last_cmd) > (q->was_slewing ? GB16_ST_FAST_OFF_AS : GB16_ST_FAST_AS) * GB16_ST_POLL_S) slewing = 1;
    if (slewing && !q->was_slewing) q->d.cum = 0.0f;
    if (!slewing && q->was_slewing) q->d.n = 0;
    q->was_slewing = slewing;
    if (q->have_last) trip = gb16_st_update(&q->d, cmd_as - q->last_cmd, enc_as - q->last_enc, slewing);
    q->last_cmd = cmd_as;
    q->last_enc = enc_as;
    q->have_last = 1;
    return trip;
}

/* The IncOder gives an angle within one turn.  The result runs on past 360 deg and below 0; a reading that already does so is
 * passed on unchanged.  Good while the axis moves less than half a turn between two readings (10 ms apart). */
void gb16_turn_init(gb16_turn_t *u)
{
    u->raw = 0.0;
    u->turns = 0;
    u->have = 0;
}

double gb16_turn_unwrap(gb16_turn_t *u, double deg)
{
    if (u->have && deg - u->raw > 180.0) u->turns -= 1;
    if (u->have && deg - u->raw < -180.0) u->turns += 1;
    u->raw = deg;
    u->have = 1;
    return deg + 360.0 * (double)u->turns;
}

double gb16_turn_nearest(double target_as, double ref_as)
{
    int32_t i;
    for (i = 0; i < 100 && target_as - ref_as > 648000.0; i++) target_as -= 1296000.0;
    for (i = 0; i < 100 && target_as - ref_as < -648000.0; i++) target_as += 1296000.0;
    return target_as;
}
