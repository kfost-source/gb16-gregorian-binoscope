"""
test_pointing.py -- checks of gb16_pointing.py against worked examples in Meeus, Astronomical Algorithms (2nd edition),
and against its own inverse functions.

    python test_pointing.py
"""
import math
import random
import sys

import numpy as np

import gb16_pointing as P

D2R, AS = P.D2R, P.AS2R
results = []


def check(name, got, want, tol, unit=""):
    ok = abs(got - want) <= tol
    results.append(ok)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: {got:.6f} {unit} (expected {want:.6f}, tolerance {tol:g})")


print("Meeus examples")
# 7.a: 1957 October 4.81 -> JD 2436116.31
check("Julian date, example 7.a", P.julian_date(1957, 10, 4.81), 2436116.31, 1e-6)
# 12.a/12.b: 1987 April 10, 19h21m00s UT -> mean sidereal time 8h34m57.0896s
jd = P.julian_date(1987, 4, 10, 19 + 21 / 60.0)
check("Julian date, example 12.b", jd, 2446896.30625, 1e-6)
check("mean sidereal time, example 12.b", P.gmst(jd) / D2R / 15.0, 8 + 34 / 60.0 + 57.0896 / 3600.0, 0.001 / 3600.0, "h")
# 12.a: apparent sidereal time at 0h UT that day 13h10m46.1351s
jd0 = P.julian_date(1987, 4, 10, 0.0)
check("apparent sidereal time, example 12.a", P.gast(jd0) / D2R / 15.0, 13 + 10 / 60.0 + 46.1351 / 3600.0, 0.02 / 3600.0, "h")
# 22.a: nutation 1987 April 10, 0h TD: dpsi = -3.788", deps = +9.443", true obliquity 23d26'36.850"
dpsi, deps, eps = P.nutation(jd0)
check("nutation in longitude, example 22.a", dpsi / AS, -3.788, 0.5, "arcsec")
check("nutation in obliquity, example 22.a", deps / AS, 9.443, 0.2, "arcsec")
check("true obliquity, example 22.a", eps / D2R, 23 + 26 / 60.0 + 36.850 / 3600.0, 0.3 / 3600.0, "deg")
# 21.b: theta Persei, J2000 place with proper motion applied (41.054063, +49.227750) -> 2028 November 13.19 TD
jd = 2462088.69
ra, dec = P.precess_j2000(41.054063 * D2R, 49.227750 * D2R, jd)
check("precession in right ascension, example 21.b", ra / D2R, 41.547214, 2e-5, "deg")
check("precession in declination, example 21.b", dec / D2R, 49.348483, 2e-5, "deg")
# 13.b: Venus at Washington, H = 64.352133, dec = -6.719892, lat = 38.921389 -> A = 68.0337 (from south, westward), h = 15.1249
az, alt = P.equatorial_to_horizontal(64.352133 * D2R, -6.719892 * D2R, 38.921389 * D2R)
check("azimuth, example 13.b", az / D2R, 180.0 + 68.0337, 1e-4, "deg")
check("altitude, example 13.b", alt / D2R, 15.1249, 1e-4, "deg")
ha, dc = P.horizontal_to_equatorial(az, alt, 38.921389 * D2R)
check("back to hour angle", ha / D2R, 64.352133, 1e-9, "deg")
check("back to declination", dc / D2R, -6.719892, 1e-9, "deg")
# 16: refraction at the horizon about 34 arcmin, at 45 deg about 1 arcmin
check("refraction at the horizon", P.refraction(0.0) / D2R * 60, 28.98, 0.6, "arcmin (true altitude 0, Saemundsson)")
check("refraction at 45 degrees", P.refraction(45 * D2R) / D2R * 60, 1.0, 0.03, "arcmin")
# 25.a: Sun 1992 October 13.0 TD: true longitude 199.90988 deg
check("longitude of the Sun, example 25.a", P.sun_longitude(2448908.5) / D2R, 199.90988, 0.002, "deg")
# 23.a: theta Persei on 2028 November 13.19: nutation and aberration together +30.045" in RA, +6.697" in dec
ra_m, dec_m = P.precess_j2000(41.054063 * D2R, 49.227750 * D2R, jd)
ra_a, dec_a = P.apparent_place(41.054063 * D2R, 49.227750 * D2R, jd)
check("nutation and aberration in right ascension, example 23.a", (ra_a - ra_m) / AS, 15.843 + 30.045, 0.6, "arcsec")
check("nutation and aberration in declination, example 23.a", (dec_a - dec_m) / AS, 6.217 + 6.697, 0.6, "arcsec")

print("Mount model")
random.seed(3)
m0 = P.MountModel()
v = m0.vector(40 * D2R, 30 * D2R)
check("perfect mount points where the encoders say (north)", v[0], math.cos(30 * D2R) * math.cos(40 * D2R), 1e-12)
check("perfect mount points where the encoders say (up)", v[2], math.sin(30 * D2R), 1e-12)
# each term moves the line of sight the way its definition says
m = P.MountModel(AN=600 * AS)
check("azimuth axis leaning north raises a northern target", m.sky(0.0, 20 * D2R)[1] / AS - 20 * 3600, -600.0, 0.01, "arcsec")
m = P.MountModel(AE=600 * AS)
check("azimuth axis leaning east lowers an eastern target", m.sky(90 * D2R, 20 * D2R)[1] / AS - 20 * 3600, -600.0, 0.01, "arcsec")
m = P.MountModel(CA=300 * AS)
a_, e_ = m.sky(10 * D2R, 0.0)
check("collimation error at the horizon is all in azimuth", (a_ - 10 * D2R) / AS, 300.0, 0.01, "arcsec")
m = P.MountModel(NPAE=300 * AS)
a_, e_ = m.sky(10 * D2R, 0.0)
check("non-perpendicular axes: no error at the horizon", (a_ - 10 * D2R) / AS, 0.0, 0.01, "arcsec")
a_, e_ = m.sky(10 * D2R, 60 * D2R)
check("non-perpendicular axes: tan(altitude) on the azimuth circle at 60 degrees", (a_ - 10 * D2R) / AS, -300.0 * math.tan(60 * D2R), 1.0, "arcsec")
# inverse
real = P.MountModel(IA=1.3 * D2R, IE=-0.4 * D2R, AN=420 * AS, AE=-250 * AS, NPAE=95 * AS, CA=-140 * AS, TF=60 * AS)
worst = 0.0
for _ in range(300):
    az, alt = random.uniform(0, 360) * D2R, random.uniform(5, 88) * D2R
    ea, ee = real.encoders(az, alt)
    a2, e2 = real.sky(ea, ee)
    worst = max(worst, P.separation(az, alt, a2, e2) / AS)
check("encoders() is the inverse of sky(), worst of 300 directions", worst, 0.0, 1e-4, "arcsec")
# alignment: recover the seven terms from twelve stars read without error
obs = []
for _ in range(12):
    az, alt = random.uniform(0, 360) * D2R, random.uniform(15, 80) * D2R
    ea, ee = real.encoders(az, alt)
    obs.append((ea, ee, az, alt))
fit, rms = P.fit_model(obs)
for k in P.TERMS:
    check(f"alignment recovers {k}", fit.p[k] / AS, real.p[k] / AS, 0.05, "arcsec")
check("alignment residual", rms / AS, 0.0, 0.01, "arcsec")

print("Tracking")
site = P.Site(40.0, -105.0)
jd = P.julian_date(2027, 3, 15, 4.0)
# a star on the celestial equator crossing the meridian moves in azimuth at 15.04 * cos(dec) / cos(alt) * ... : compare with the closed form
ra0 = P.lst(jd, site.lon)            # close to the meridian
a0, e0, ra_rate, alt_rate = P.axis_rates(ra0, 0.0, jd, site, P.MountModel())
want = P.SIDEREAL_RATE * math.sin(site.lat) / 1.0 + 0.0     # at the meridian, dA/dt = w (sin(lat) + cos(lat) tan(alt) ) for a southern transit
want = P.SIDEREAL_RATE * (math.sin(site.lat) + math.cos(site.lat) * math.tan(e0))
check("azimuth rate at the meridian against the closed form", ra_rate / AS, want / AS, 0.3, "arcsec/s")
check("altitude rate at the meridian is zero", alt_rate / AS, 0.0, 0.3, "arcsec/s")

n_fail = results.count(False)
print(f"\nRESULT: {len(results) - n_fail} of {len(results)} checks pass")
sys.exit(1 if n_fail else 0)
