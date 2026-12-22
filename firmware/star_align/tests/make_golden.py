"""make_golden.py -- reference values for the star alignment engine, from the tested pointing kernel controls/gb16_pointing.py.
Needs numpy.   python make_golden.py   writes golden.js, golden.h"""
import json, math, os, random, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "../../../controls"))
import gb16_pointing as P
rng = random.Random(5); D = math.pi / 180
sky, mount, app = [], [], []
for _ in range(40):
    ra, de = rng.uniform(0, 360) * D, rng.uniform(-75, 85) * D
    jd = P.julian_date(2027, 1, 1) + rng.uniform(0, 3650); s = P.Site(rng.uniform(-60, 65), rng.uniform(-180, 180), rng.uniform(700, 1030), rng.uniform(-10, 25))
    az, alt = P.sky_position(ra, de, jd, s)
    if alt < 5 * D: continue
    app.append([*P.apparent_place(ra, de, jd), jd, s.lat, s.lon, s.pressure_hpa, s.temp_c, az, alt])
    sky.append([ra, de, jd, s.lat, s.lon, s.pressure_hpa, s.temp_c, az, alt])
for _ in range(40):
    p = [rng.uniform(-math.pi, math.pi)] + [rng.gauss(0, q) * P.AS2R for q in (600, 500, 500, 60, 90, 30)]
    ea, ee = rng.uniform(0, 2 * math.pi), rng.uniform(2, 88) * D
    mount.append([p, ea, ee] + [float(v) for v in P.MountModel(**dict(zip(P.TERMS, p))).vector(ea, ee)])
open(os.path.join(H, "golden.js"), "w").write("var GOLDEN=" + json.dumps(dict(sky=sky, mount=mount)) + ";\n")
r = lambda v: "%.17g" % v
open(os.path.join(H, "golden.h"), "w").write("/* made by make_golden.py */\n#define N_GOLD %d\nstatic const double GOLD[N_GOLD][12] = {\n" % len(mount) +
    ",\n".join("{" + ",".join(r(v) for v in m[0] + m[1:]) + "}" for m in mount) + "};\n" +
    "#define N_SKY %d\nstatic const double SKY[N_SKY][9] = {\n" % len(app) + ",\n".join("{" + ",".join(r(v) for v in m) + "}" for m in app) + "};\n")
print(len(sky), len(mount))
