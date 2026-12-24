/* gcc -O1 -std=c99 -Wall -Wextra -Werror -I../../gb16 test_align.c ../../gb16/gb16_align.c ../../gb16/gb16_sun.c ../../gb16/gb16_safety.c -lm */
#include "gb16_align.h"
#include "gb16_core.h"
#include "golden.h"
#include <math.h>
#include <stdio.h>
#include <string.h>
static int bad = 0, all = 0;
static void ok(const char *n, int c, double x) { all++; if (!c) bad++; printf("%s  %s  [%g]\n", c ? "PASS" : "FAIL", n, x); }
int main(void)
{
    const double AS = 3.14159265358979323846 / 648000, D = AS * 3600; double w = 0, w2 = 0, w3 = 0, az, alt, a, e; int i, j, miss = 0; char o[512], c[512];
    gb16_al_site_t s = {40 * D, -105 * D, 840, 5}; gb16_al_t t; gb16_al_record_t r;
    for (i = 0; i < N_GOLD; i++) {
        double p[14] = {0}; memcpy(p, GOLD[i], 7 * sizeof(double));
        gb16_al_to_sky(p, GOLD[i][7], GOLD[i][8], &az, &alt);
        w = fmax(w, hypot(hypot(cos(alt) * cos(az) - GOLD[i][9], cos(alt) * sin(az) - GOLD[i][10]), sin(alt) - GOLD[i][11]) / AS);
        for (j = 7; j < 14; j++) p[j] = (j % 3 - 1) * 20 * AS;
        gb16_al_to_sky(p, GOLD[i][7], GOLD[i][8], &az, &alt);
        if (!gb16_al_to_enc(p, az, alt, &a, &e)) miss++;
        w2 = fmax(w2, hypot(remainder(a - GOLD[i][7], 360 * D) * cos(e), e - GOLD[i][8]) / AS);
    }
    ok("mount model equals the Python kernel, worst arcsec", w < 1e-3, w); ok("encoder angles are its inverse, worst arcsec", w2 < 1e-3 && !miss, w2);
    for (i = 0; i < N_SKY; i++) { gb16_al_site_t q = {SKY[i][3], SKY[i][4], SKY[i][5], SKY[i][6]}; gb16_al_horizontal(SKY[i][0], SKY[i][1], SKY[i][2], &q, &az, &alt); w3 = fmax(w3, hypot(remainder(az - SKY[i][7], 360 * D) * cos(alt), alt - SKY[i][8]) / AS); }
    ok("azimuth and altitude equal the Python kernel, worst arcsec", w3 < 0.01, w3);
#define CMD(x) gb16_al_command(&t, x, 1.0, 0.7, 1800000000000.0, 1, &s, o, sizeof o)
#define ERR (o[0] == 'E')
#define GOOD CMD("P0,100000000,200000,-100000,100000,0"); CMD("P5,0,0,0,0,0"); CMD("P10,0,0,0,0")
    gb16_al_init(&t); (void)c;
    CMD("T100000000,50000000"); ok("no go-to without a model", ERR && !t.want_goto, 0);
    CMD("O0,0,100000"); ok("no offset without a star", ERR, 0);
    CMD("P0,1"); CMD("P5,0,0,0,0,0"); ok("a model with a part missing is refused", ERR && !t.have_model, 0);
    CMD("P0,nan"); ok("words are refused", ERR, 0); CMD("P0, 1"); ok("a space is refused", ERR, 0); CMD("P0,1,2,3,4,5,6,7,8"); ok("too many numbers are refused", ERR, 0); CMD("T,"); ok("so is nothing at all", ERR, 0);
    CMD("P0,100000000,20000000,0,0,0"); CMD("P5,0,0,0,0,0"); CMD("P10,0,0,0,0"); ok("an altitude index of 11 degrees is refused", ERR && !t.have_model, 0);
    CMD("P0,100000000,200000,-100000,100000,0"); CMD("P5,0,0,0,0,0"); ok("a model is not used before it is complete", o[0] == 'K' && !t.have_model, 0); CMD("P10,0,0,0,0,1"); ok("a fifteenth term is refused", ERR && !t.have_model, 0);
    GOOD; ok("a good model is taken", o[0] == 'K' && t.have_model && fabs(t.p[1] - 0.002) < 1e-15, t.p[1]);
    CMD("T150000000,50000000"); ok("go-to is asked for, and reported as moving", t.want_goto && o[strlen(o) - 1] == '1', 0); t.want_goto = 0;
    t.start_ms = 100; CMD("S"); ok("still moving while its warning sounds", o[strlen(o) - 1] == '1', 0); t.start_ms = 0; CMD("S"); ok("and then not", o[strlen(o) - 1] == '0', 0);
    t.refused = 1; CMD("S"); ok("a refused go-to is told", ERR, 0); CMD("S"); ok("once", !ERR, 0);
    { double ta, te, jd = 1800000000000.0 / 86400000.0 + 2440587.5; gb16_al_target(&t, jd, &s, &ta, &te); t.landing = 1; CMD("S"); a = o[strlen(o) - 1] == '1'; gb16_al_land(&t, ta, te - 0.002, jd, &s); ok("a go-to that ends 7 arcmin low is driven the rest of the way", a && !t.landing && fabs(t.off[1] + 0.002) < 1e-6 && gb16_al_moving(&t), t.off[1] / D * 60);
      for (i = 0; i < 100; i++) { CMD("S"); gb16_al_tick(&t, 100); } ok("within ten seconds", !gb16_al_moving(&t) && t.off[1] == 0, 0); gb16_al_land(&t, ta + 1, te, jd, &s); CMD("S"); ok("a slew cut short is told", ERR && !t.have_star, 0); GOOD; CMD("T150000000,50000000"); t.want_goto = 0; }
    CMD("O50000000,0,100000"); ok("an offset of 29 degrees is refused", ERR, 0);
    CMD("Z"); ok("an unknown command is refused", ERR, 0); CMD("SX"); ok("so is a run-together one", ERR, 0); CMD(""); ok("and an empty one", ERR, 0);
    CMD("O10000000,0,50000000"); for (i = 0; i < 19; i++) gb16_al_tick(&t, 100);
    ok("a sweep waits for its 2 s warning", t.off[0] == 0 && t.hold_ms > 0, t.hold_ms);
    { double last = t.off[0], vmax = 0, amax = 0, v0 = 0; for (i = 0; i < 200 && gb16_al_moving(&t); i++) { CMD("S"); gb16_al_tick(&t, 100); a = (t.off[0] - last) * 10; vmax = fmax(vmax, a); if (t.off[0] < 0.0995) amax = fmax(amax, fabs(a - v0) * 10); v0 = a; last = t.off[0]; }
      ok("then moves at no more than 2 degrees a second", vmax <= GB16_AL_RATE_MAX * 1.0001 && vmax > 0.03, vmax / D); ok("without a jerk", amax < 1.7 * GB16_AL_ACCEL, amax / D); ok("and ends exactly there", t.off[0] == 0.1 && !gb16_al_moving(&t), i / 10.0); }
    CMD("O0,0,2000000"); gb16_al_tick(&t, 100); ok("the way back, from rest, warns again", t.off[0] == 0.1 && t.hold_ms > 0, t.hold_ms); for (i = 0; i < 24; i++) { CMD("S"); gb16_al_tick(&t, 100); } a = t.off[0];
    CMD("O10000000,0,2000000"); gb16_al_tick(&t, 100); ok("turning round on the way does not", a < 0.1 && t.hold_ms <= 0 && t.off[0] != a, 0); CMD("O0,0,2000000");
    CMD("X"); CMD("O9000000,0,145444"); gb16_al_tick(&t, 100); ok("a slow move starts at once", t.hold_ms <= 0 && gb16_al_moving(&t), 0); a = t.off[0]; CMD("O0,0,2000000"); gb16_al_tick(&t, 100); ok("a sweep out of a slow move warns first", t.hold_ms > 0 && t.off[0] == a, 0); CMD("O0,0,2000000"); gb16_al_tick(&t, 100); ok("asking twice does not start the 2 s again", t.hold_ms == GB16_AL_WARN_MS - 200, t.hold_ms); for (i = 0; i < 19; i++) { CMD("S"); gb16_al_tick(&t, 100); }
    { double va, ve, a0, e0, a1, e1; for (i = 0; i < 20; i++) { CMD("S"); gb16_al_tick(&t, 100); } gb16_al_rate(&t, 2461500.75, &s, &va, &ve); gb16_al_target(&t, 2461500.75, &s, &a0, &e0); gb16_al_tick(&t, 100); gb16_al_target(&t, 2461500.75 + 0.1 / 86400, &s, &a1, &e1); ok("the driving rate is how the target moves", fabs((a1 - a0) * 10 - va) < 1e-9 && fabs(va) > 0.015, va / D); }
    CMD("X"); a = t.off[0]; gb16_al_tick(&t, 100); ok("stop stops", t.off[0] == a && !gb16_al_moving(&t), 0);
    CMD("O-10000000,0,500000"); for (i = 0; i < 100; i++) gb16_al_tick(&t, 100); ok("it stops by itself when the page goes silent", !gb16_al_moving(&t) && t.off[0] > -0.09, t.off[0] / D);
    { gb16_al_t q; int d; gb16_al_init(&q); gb16_al_pack(&t, &r); ok("the model survives power-off", gb16_al_unpack(&q, &r) && !memcmp(q.p, t.p, sizeof q.p), 0);
      gb16_al_init(&q); d = 0; for (i = 0; i < (int)sizeof(r.p); i++) { ((unsigned char *)r.p)[i] ^= 4; d += gb16_al_unpack(&q, &r); ((unsigned char *)r.p)[i] ^= 4; } memset(&r, 0xFF, sizeof r); d += gb16_al_unpack(&q, &r); memset(&r, 0, sizeof r); d += gb16_al_unpack(&q, &r); ok("a damaged, blank or zero record is refused", d == 0 && !q.have_model, d); }
    gb16_al_init(&t); GOOD; CMD("T150000000,50000000"); t.want_goto = 0; { double e1, h1, e2, h2, jd = 2461500.75; i = gb16_al_target(&t, jd, &s, &e1, &h1); ok("target can be computed", i, h1 / D); t.off[1] = 0.01; gb16_al_target(&t, jd, &s, &e2, &h2); ok("an upward offset raises the tube", fabs(h2 - h1 - 0.01) < 1e-4, (h2 - h1));
      { double v[6] = {0}; int q; gb16_al_command(&t, "S", e2, h2, (jd - 2440587.5) * 86400000.0, 1, &s, o, sizeof o); q = sscanf(o, "%lf,%lf,%lf,%lf,%lf,%lf", v, v + 1, v + 2, v + 3, v + 4, v + 5); ok("where the tube is comes from the encoders", q == 6 && fabs(v[3]) < 20 && fabs(v[4] - 1e6) < 20, v[4]); } }
    { gb16_al_site_t q = {-1.5, -3.14159265, 1050, -39.9}; gb16_al_command(&t, "S", 6.28318530, -1.57079632, 1899999999999.0, 1, &s, o, sizeof o); a = strlen(o); gb16_al_command(&t, "I", 1, 1, 1, 1, &q, o, sizeof o); a = fmax(a, strlen(o)); t.refused = 1; CMD("S"); a = fmax(a, strlen(o)); ok("the longest answer fits OnStepX's 80 characters", a <= 78, a); }
    { char tiny[20]; gb16_al_command(&t, "S", 1, 1, 1, 1, &s, tiny, sizeof tiny); ok("a small buffer is not overrun", strlen(tiny) < sizeof tiny, 0); }
    { /* sweeps of 14 degrees from a star 20 degrees from the Sun, towards it from either side and away; then the same at night */
      double jd = 2461213.3, sr, sd, z0, h0, z1, h1; int q, res[4]; gb16_al_init(&t); GOOD; memset(t.p, 0, sizeof t.p); gb16_sun_radec(jd, &sr, &sd);
      for (q = 0; q < 4; q++) { double lat = 40, lon = -105, az_s, alt_s, day = q < 3 ? jd : jd + 0.5; double off = q == 1 ? -0.24 : 0.24; double saz, salt; gb16_radec_to_altaz(sr, sd, lat, gb16_lst_deg(jd, lon), &salt, &saz);
        /* a star at the Sun's height, 20 degrees to its left (right for q = 1 sweeping towards, q = 2 sweeping away) */
        az_s = saz + (q == 1 || q == 2 ? 20 : -20) / cos(salt * D); alt_s = salt;
        { double H, dc = asin(sin(lat * D) * sin(alt_s * D) + cos(lat * D) * cos(alt_s * D) * cos(az_s * D)); H = atan2(-sin(az_s * D) * cos(alt_s * D) * cos(lat * D), sin(alt_s * D) - sin(lat * D) * sin(dc));
          t.dec = dc; t.ra = remainder(gb16_lst_deg(jd, lon) * D - H, 2 * 3.14159265358979323846); if (t.ra < 0) t.ra += 2 * 3.14159265358979323846; }
        t.have_star = 1; t.off[0] = t.off[1] = t.to[1] = 0; t.to[0] = off; i = gb16_al_path(&t, jd, &s, &z0, &h0, &z1, &h1);
        if (q == 0) { ok("the path starts at the star", i && fabs(remainder(z0 / D - az_s, 360)) < 0.1 && fabs(h0 / D - alt_s) < 0.1, h0 / D - alt_s); ok("and ends at the end of the sweep", fabs(remainder(z1 - z0, 360 * D) * cos(h0) - off) < 1e-3, (z1 - z0) / D); }
        res[q] = gb16_sun_path_altaz(day, lat, lon, h0 / D, z0 / D, h1 / D, z1 / D, 0); }
      ok("a sweep towards the Sun is refused, from either side", res[0] != 1 && res[1] != 1, res[0]); ok("one away from it is allowed", res[2] == 1, res[2]); ok("and so is any at night", res[3] == 1, res[3]); }
    printf("RESULT%s %d of %d\n", bad ? " FAIL" : ": all pass", all - bad, all); return bad != 0;
}
