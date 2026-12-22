"""test_motor_faults.py -- the faults of the released rev M stall detector and tracking loop, on the C code itself, compiled with gcc:
shown on the released files (kept in revM/ beside this test), gone in firmware/gb16.  Readings and rates as gb16_onstepx_glue.cpp uses
them.  The glue itself runs in ../star_align/tests/test_stops.py.  Neither replaces the tests on the real board."""
import os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); NEW = os.path.join(H, "..", "gb16"); OLD = os.path.join(H, "revM")
SRC = r'''
#include "gb16_core.h"
#include <stdio.h>
#include <math.h>
static gb16_trackloop_t t; static double cmd, tube; static int trips; static double at, T;
static double ph[3], amp; static unsigned long long rs = 88172645463325252ULL; static double rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (double)(rs >> 11) / 9007199254740992.0; }
/* the encoder's own error (once and twice a turn, and 3 arcsec 360 times a turn), noise of 0.6 arcsec rms, 20 bits.  Assumed, not measured */
static double raw(void) { double a = tube / 206264.806, e = amp * (32 * sin(a + ph[0]) + 8 * sin(2 * a + ph[1]) + 3 * sin(360 * a + ph[2]) + .6 * sqrt(-2 * log(1 - rnd())) * cos(6.2831853 * rnd())), v = tube + e; if (amp > 0) v = floor(v / 1.2359619 + .5) * 1.2359619; return v - 1296000 * floor(v / 1296000); }
#ifdef OLD
static gb16_stall_t s; static float lc, le;
static float rd(void) { return (float)raw(); }
static int stall(int slew) { float c = (float)cmd, e = rd(); int r = gb16_st_update(&s, c - lc, e - le, slew); lc = c; le = e; return r; }
static void init(double deg) { gb16_st_init(&s); lc = le = 0; tube = deg * 3600; cmd = 0; gb16_tl_init(&t, 1); T = 0; }
static float near_(float x) { return x; }
#else
static gb16_stallpoll_t s; static gb16_turn_t u; static double now;
static float rd(void) { now = gb16_turn_unwrap(&u, raw() / 3600) * 3600; return (float)now; }
static int stall(int slew) { return gb16_sp_poll(&s, (float)cmd, rd(), slew); }
static void init(double deg) { gb16_sp_init(&s); gb16_turn_init(&u); tube = deg * 3600; cmd = 0; gb16_tl_init(&t, 1); T = 0; }
static float near_(float x) { return (float)gb16_turn_nearest(x, now); }
#endif
static int run(double sec, double rate, double free, double hand, int slew);
/* 100000 encoders: a fast move that hands over to tracking; or a page's sweep.  -> false stops */
static int many(double v, int slew, double after) { int i, k, b = 0; amp = 1; for (i = 0; i < 100000; i++) { for (k = 0; k < 3; k++) ph[k] = 6.2831853 * rnd(); init(20 + 100 * rnd()); b += run(.5, 15, 1, 0, 0) | run(1.2 + rnd(), v, 1, 0, slew) | run(1.5, after, 1, 0, 0); } amp = 0; return b; }
/* rate in arcsec/s; free: share of the commanded travel the tube follows; hand: arcsec/s it is pushed.  -> 1 if the motors were stopped */
static int run(double sec, double rate, double free, double hand, int slew) {
    int k, n = (int)(sec * 100 + .5); trips = 0;
    for (k = 0; k < n; k++) {
        cmd += rate * .01; tube += rate * .01 * free + hand * .01; T += .01;
        gb16_tl_read(&t, rd(), 1);
        if (k % 2 == 0 && stall(slew) && !trips) { trips = 1; at = (k + 1) * .01; }
        if (k % 10 == 9) gb16_tl_step(&t, near_((float)raw()), 0, slew);
    }
    return trips;
}
static void ramp(double v, double free) { int i; for (i = 1; i <= 10; i++) run(.1, v * i / 10, free, 0, 1); }
int main(void) {
    int r, d; double w;
    for (d = 1; d >= -1; d -= 2) { init(d > 0 ? 350 : 10); r = run(30, 15 * d, 1, 0, 0); r |= run(10, 7200 * d, 1, 0, 1); r |= run(60, 15 * d, 1, 0, 0); printf("north_slew%+d %d %d\n", d, r, (int)t.state); }
    for (d = 1; d >= -1; d -= 2) { init(d > 0 ? 359.95 : .05); r = run(60, 15 * d, 1, 0, 0); printf("north_track%+d %d %d\n", d, r, (int)t.state); }
    for (d = 1; d >= -1; d -= 2) { init(200); run(20, 0, 1, 0, 0); r = run(120, 7200 * d, 0, 0, 1); printf("powerup_blocked%+d %d %.2f\n", d, r, r ? at : 120.); }
    init(200); run(20, 0, 1, 0, 0); r = run(20, 7200, 1, 0, 1); printf("powerup_free %d 0\n", r);
    init(100); run(20, 15, 1, 0, 0); run(10, 0, 1, 7200, 0); run(20, 0, 1, 0, 0); r = run(60, 7200, 0, 0, 1); printf("push_blocked %d %.2f\n", r, r ? at : 60.);
    init(100); run(2, 15, 1, 0, 0); run(10, 0, 1, -7200, 0); run(20, 0, 1, 0, 0); r = run(10, 7200, 1, 0, 1); printf("push_free %d 0\n", r);
    for (d = 1; d <= 2; d++) { init(100); run(30, 15, 1, 0, 0); run(10, 3600 * d, 1, 0, 1); run(60, 15, 1, 0, 0); printf("loop_after_slew%d %d %d\n", d, trips, (int)t.state); }
    init(100); run(30, 15, 1, 0, 0); run(4, 15, 1, 7200, 0); run(60, 15, 1, 0, 0); printf("loop_after_push 0 %d\n", (int)t.state);
    /* what must not have changed */
    init(100); run(60, 15, 1, 0, 0); r = run(30, 15, 0, 0, 0); printf("track_blocked %d %.2f\n", r, r ? at : 30.);
    init(100); run(60, 15, 1, 0, 0); run(5, 7200, 1, 0, 1); r = run(5, 7200, 0, 0, 1); printf("mid_slew_blocked %d %.2f\n", r, r ? at : 5.);
    init(359.99); run(60, 15, 1, 0, 0); r = run(30, 15, 0, 0, 0); printf("track_blocked_north %d %.2f\n", r, r ? at : 30.);
    printf("handover %d 0\n", many(7200, 1, 15)); printf("handover_landing %d 0\n", many(7200, 1, 150)); printf("sweep %d 0\n", many(5400, 0, 15));
    init(100); run(20, 15, 1, 0, 0); run(3, 5400, 1, 0, 0); r = run(3, 5400, 0, 0, 0); printf("sweep_blocked %d %.2f\n", r, r ? at : 3.);
    { double q = 0; int ok = 1; for (w = 20; w < 6000; w *= 1.04) { init(100); run(20, 15, 1, 0, 0); run(3, w, 1, 0, 0); r = run(5, w, 0, 0, 0); ok &= r; if (at > q) q = at; } printf("any_speed_blocked %d %.2f\n", ok, q); }
    init(100); run(20, 15, 1, 0, 0); run(5, 7200, 1, 0, 1); r = run(5, 15, 0, 0, 0); printf("blocked_after_slew %d %.2f\n", r, r ? at : 5.);
    (void)ramp; return 0;
}
'''
def results(d, src, flag):
    c = os.path.join(d, "t.c"); x = os.path.join(d, "t" + flag + ".exe"); open(c, "w").write(SRC)
    subprocess.run(["gcc", "-O1", "-std=c99", "-Wall", "-Wextra", *([f"-D{flag}"] if flag else []), "-I", src, c, os.path.join(src, "gb16_stall.c"), os.path.join(src, "gb16_trackloop.c"), "-lm", "-o", x], check=True, stderr=subprocess.DEVNULL if flag else None)
    return {l.split()[0]: (int(l.split()[1]), float(l.split()[2])) for l in subprocess.run([x], capture_output=True, text=True, check=True).stdout.splitlines()}
CHECKS = [  # name, what must hold now, fault present in rev M
    ("north_slew+1", "slew through north, eastward: not stopped, tracking correction on again", lambda v: v == (0, 1), True), ("north_slew-1", "the same westward", lambda v: v == (0, 1), True),
    ("north_track+1", "tracking through north: not stopped, correction stays on", lambda v: v == (0, 1), True), ("north_track-1", "the same westward", lambda v: v == (0, 1), True),
    ("powerup_blocked+1", "blocked first slew after power-up is stopped within 0.1 s", lambda v: v[0] == 1 and v[1] <= .1, True), ("powerup_blocked-1", "the same the other way", lambda v: v[0] == 1 and v[1] <= .1, True),
    ("powerup_free", "a free first slew is not stopped", lambda v: v[0] == 0, False),
    ("push_blocked", "blocked slew after a push by hand is stopped within 0.1 s", lambda v: v[0] == 1 and v[1] <= .1, True), ("push_free", "free slew after a push by hand is not stopped", lambda v: v[0] == 0, False),
    ("loop_after_slew1", "tracking correction on again after a 1 deg/s slew", lambda v: v == (0, 1), False), ("loop_after_slew2", "tracking correction on again after a 2 deg/s slew", lambda v: v == (0, 1), True), ("loop_after_push", "tracking correction on again after a fast push", lambda v: v[1] == 1, True),
    ("track_blocked", "blocked while tracking: stopped within 1 s", lambda v: v[0] == 1 and v[1] <= 1.05, False), ("mid_slew_blocked", "blocked in the middle of a slew: stopped within 0.1 s", lambda v: v[0] == 1 and v[1] <= .1, True),
    ("handover", "no false stop where a 2 deg/s slew hands over to tracking, 100000 encoders", lambda v: v[0] == 0, True), ("handover_landing", "the same into the slow final approach", lambda v: v[0] == 0, True), ("sweep", "no false stop in a 1.5 deg/s sweep of the alignment page, 100000 encoders", lambda v: v[0] == 0, True),
    ("sweep_blocked", "blocked in such a sweep: stopped within 0.1 s", lambda v: v[0] == 1 and v[1] <= .1, False), ("any_speed_blocked", "blocked at any speed from 20 to 6000 arcsec/s: stopped within 1.05 s", lambda v: v[0] == 1 and v[1] <= 1.05, None), ("blocked_after_slew", "blocked just after a slew: stopped within 1 s", lambda v: v[0] == 1 and v[1] <= 1.05, False),
    ("track_blocked_north", "blocked while tracking, just past north: stopped within 1 s", lambda v: v[0] == 1 and v[1] <= 1.05, None)]
if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d: old, new = results(d, OLD, "OLD"), results(d, NEW, "")
    bad = 0
    for k, n, f, was in CHECKS:
        good = f(new[k]) and (was is None or f(old[k]) != was); bad += not good; print("PASS " if good else "FAIL ", f"{n}  [rev M: {old[k]}, now: {new[k]}]")
    print("RESULT", "FAIL" if bad else f"all pass, {len(CHECKS)} of {len(CHECKS)}"); sys.exit(bad != 0)
