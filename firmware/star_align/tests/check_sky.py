"""check_sky.py -- the sky equations against Astropy / ERFA (open source, BSD), which share no code with this project.
The engine equals controls/gb16_pointing.py to 1e-9 arcsec (test_engine.html), so that kernel is compared here."""
import math, os, random, sys, warnings; import numpy as np
warnings.filterwarnings("ignore")
from astropy.utils import iers; iers.conf.auto_download = False; iers.conf.iers_degraded_accuracy = "ignore"
from astropy.time import Time; from astropy.coordinates import SkyCoord, AltAz, EarthLocation; import astropy.units as u
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../controls")); import gb16_pointing as P
rng = random.Random(9); raw, rel, ref = [], [], []; D = math.pi / 180
def sep(a, b, c, d): return math.hypot(math.remainder(a - c, 2 * math.pi) * math.cos(b), b - d) / D * 3600
for _ in range(60):
    jd = P.julian_date(2026, 12, 1) + rng.uniform(0, 1500); lat, lon = rng.uniform(-60, 60), rng.uniform(-180, 180); pr, tc = rng.uniform(750, 1020), rng.uniform(-10, 25)
    # UT1 = the clock's UTC here: the difference, at most 0.9 s, only turns the whole sky and is absorbed by the heading term
    t = Time(jd, format="jd", scale="utc"); t.delta_ut1_utc = 0.0; L = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=0 * u.m); s = P.Site(lat, lon, 0.0, tc); sr = P.Site(lat, lon, pr, tc)
    ra, de = np.array([rng.uniform(0, 360) for _ in range(40)]), np.array([rng.uniform(-80, 85) for _ in range(40)]); c = SkyCoord(ra * u.deg, de * u.deg)
    a = c.transform_to(AltAz(obstime=t, location=L)); b = c.transform_to(AltAz(obstime=t, location=L, pressure=pr * u.hPa, temperature=tc * u.deg_C, relative_humidity=0.5, obswl=0.55 * u.um)); k = []
    for i in range(40):
        if not 15 < a.alt.deg[i] < 80: continue
        z, h = P.sky_position(ra[i] * D, de[i] * D, jd, s); raw.append(sep(z, h, a.az.rad[i], a.alt.rad[i]))
        z2, h2 = P.sky_position(ra[i] * D, de[i] * D, jd, sr); ref.append(abs((h2 - h) - (b.alt.rad[i] - a.alt.rad[i])) / D * 3600)
w, m = max(raw), max(ref); ok = w < 5 and m < 10                # 10 arcsec: as well as a star can be centred
print(f"{'PASS' if ok else 'FAIL'}  {len(raw)} star places 2026-2031, 15 to 80 degrees altitude, against Astropy: without refraction worst {w:.2f}, median {sorted(raw)[len(raw)//2]:.2f} arcsec; refraction worst {m:.2f}, median {sorted(ref)[len(ref)//2]:.2f} arcsec")
sys.exit(not ok)
