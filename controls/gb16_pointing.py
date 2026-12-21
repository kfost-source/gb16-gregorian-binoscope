"""
gb16_pointing.py -- pointing kernel of the GB-16 controller (reference implementation).

Everything the controller needs to turn "go to this object" into two axis angles and two axis rates:

  time            Julian date, Greenwich and local sidereal time (mean and apparent)
  place           J2000 catalogue position -> apparent place of date (precession, nutation, annual aberration)
  sky             apparent place -> azimuth and altitude at the site, with refraction
  mount model     what the two axis encoders read for a given direction in the sky, with the seven errors of a real
                  alt-azimuth mount (two index errors, two tilts of the azimuth axis, the altitude axis not square to it,
                  the optical axis not square to the altitude axis, tube droop), and the inverse
  alignment       fitting those seven numbers from a few stars the observer has centred
  tracking        the two axis rates, by differencing the axis angles a short time apart

Plain Python with numpy.  The firmware carries the same formulae in C++; this file is the one that is tested
(test_pointing.py) and that the simulation (gb16_sim.py) uses.

Conventions: angles in radians inside the functions unless a name ends in _deg; azimuth from north through east;
longitude positive east; right ascension and sidereal time as angles.  Formulae from J. Meeus, Astronomical
Algorithms, 2nd edition (chapter numbers in the comments).
"""
import math

import numpy as np

D2R = math.pi / 180.0
AS2R = D2R / 3600.0
TWO_PI = 2.0 * math.pi
SIDEREAL_RATE = 1.00273790935 * TWO_PI / 86400.0        # rad per second of time


# ------------------------------------------------------------------------------------------------ time
def julian_date(year, month, day, hour=0.0):
    """Julian date of a Gregorian calendar date and UT hour (Meeus 7)."""
    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + a // 4
    return math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + hour / 24.0 + b - 1524.5


def centuries(jd):
    return (jd - 2451545.0) / 36525.0


def gmst(jd_ut):
    """Greenwich mean sidereal time as an angle (Meeus 12.4)."""
    t = centuries(jd_ut)
    th = 280.46061837 + 360.98564736629 * (jd_ut - 2451545.0) + 0.000387933 * t * t - t ** 3 / 38710000.0
    return (th % 360.0) * D2R


def nutation(jd):
    """Nutation in longitude and obliquity, and the true obliquity (Meeus 22, the four largest terms: 0.5 arcsec)."""
    t = centuries(jd)
    om = (125.04452 - 1934.136261 * t) * D2R
    ls = (280.4665 + 36000.7698 * t) * D2R
    lm = (218.3165 + 481267.8813 * t) * D2R
    dpsi = (-17.20 * math.sin(om) - 1.32 * math.sin(2 * ls) - 0.23 * math.sin(2 * lm) + 0.21 * math.sin(2 * om)) * AS2R
    deps = (9.20 * math.cos(om) + 0.57 * math.cos(2 * ls) + 0.10 * math.cos(2 * lm) - 0.09 * math.cos(2 * om)) * AS2R
    eps0 = (23.0 + 26.0 / 60 + 21.448 / 3600 - (46.8150 * t + 0.00059 * t * t - 0.001813 * t ** 3) / 3600.0) * D2R
    return dpsi, deps, eps0 + deps


def gast(jd_ut):
    """Greenwich apparent sidereal time."""
    dpsi, deps, eps = nutation(jd_ut)
    return (gmst(jd_ut) + dpsi * math.cos(eps)) % TWO_PI


def lst(jd_ut, lon):
    """Local apparent sidereal time; longitude positive east."""
    return (gast(jd_ut) + lon) % TWO_PI


# ------------------------------------------------------------------------------------------------ place
def precess_j2000(ra, dec, jd):
    """Mean place of J2000.0 -> mean place of date (Meeus 21.2 to 21.4)."""
    t = centuries(jd)
    zeta = (2306.2181 * t + 0.30188 * t * t + 0.017998 * t ** 3) * AS2R
    z = (2306.2181 * t + 1.09468 * t * t + 0.018203 * t ** 3) * AS2R
    theta = (2004.3109 * t - 0.42665 * t * t - 0.041833 * t ** 3) * AS2R
    a = math.cos(dec) * math.sin(ra + zeta)
    b = math.cos(theta) * math.cos(dec) * math.cos(ra + zeta) - math.sin(theta) * math.sin(dec)
    c = math.sin(theta) * math.cos(dec) * math.cos(ra + zeta) + math.cos(theta) * math.sin(dec)
    return (math.atan2(a, b) + z) % TWO_PI, math.asin(max(-1.0, min(1.0, c)))


def sun_longitude(jd):
    """True geometric longitude of the Sun (Meeus 25, low accuracy: 0.01 degree)."""
    t = centuries(jd)
    l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t
    m = (357.52911 + 35999.05029 * t - 0.0001537 * t * t) * D2R
    c = (1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m) + (0.019993 - 0.000101 * t) * math.sin(2 * m) + 0.000289 * math.sin(3 * m)
    return ((l0 + c) % 360.0) * D2R


def apparent_place(ra0, dec0, jd, pm_ra=0.0, pm_dec=0.0):
    """Catalogue place J2000.0 -> apparent place of date.
    pm_ra, pm_dec: proper motion in rad per year (pm_ra in right ascension itself, not times cos dec)."""
    years = (jd - 2451545.0) / 365.25
    ra, dec = precess_j2000(ra0 + pm_ra * years, dec0 + pm_dec * years, jd)
    dpsi, deps, eps = nutation(jd)
    # nutation (Meeus 23.1)
    dra = (math.cos(eps) + math.sin(eps) * math.sin(ra) * math.tan(dec)) * dpsi - math.cos(ra) * math.tan(dec) * deps
    ddec = math.sin(eps) * math.cos(ra) * dpsi + math.sin(ra) * deps
    # annual aberration (Meeus 23.2 without the eccentricity terms: 0.4 arcsec)
    k = 20.49552 * AS2R
    lam = sun_longitude(jd)
    dra += -k * (math.cos(ra) * math.cos(lam) * math.cos(eps) + math.sin(ra) * math.sin(lam)) / math.cos(dec)
    ddec += -k * (math.cos(lam) * math.cos(eps) * (math.tan(eps) * math.cos(dec) - math.sin(ra) * math.sin(dec)) + math.cos(ra) * math.sin(dec) * math.sin(lam))
    return (ra + dra) % TWO_PI, dec + ddec


# ------------------------------------------------------------------------------------------------ sky
def equatorial_to_horizontal(ha, dec, lat):
    """Hour angle and declination -> azimuth (from north through east) and altitude (Meeus 13.5, 13.6)."""
    sin_h = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(ha)
    alt = math.asin(max(-1.0, min(1.0, sin_h)))
    az = math.atan2(-math.cos(dec) * math.sin(ha), math.sin(dec) * math.cos(lat) - math.cos(dec) * math.cos(ha) * math.sin(lat))
    return az % TWO_PI, alt


def horizontal_to_equatorial(az, alt, lat):
    """Azimuth and altitude -> hour angle and declination."""
    sin_d = math.sin(lat) * math.sin(alt) + math.cos(lat) * math.cos(alt) * math.cos(az)
    dec = math.asin(max(-1.0, min(1.0, sin_d)))
    ha = math.atan2(-math.cos(alt) * math.sin(az), math.sin(alt) * math.cos(lat) - math.cos(alt) * math.cos(az) * math.sin(lat))
    return ha, dec


def refraction(alt_true, pressure_hpa=1010.0, temp_c=10.0):
    """Refraction to add to a true altitude to get the apparent one (Saemundsson, Meeus 16.4)."""
    h = max(alt_true / D2R, -1.0)
    r = 1.02 / math.tan((h + 10.3 / (h + 5.11)) * D2R)                # arcminutes
    return r / 60.0 * D2R * (pressure_hpa / 1010.0) * (283.0 / (273.0 + temp_c))


class Site:
    def __init__(self, lat_deg, lon_deg, pressure_hpa=1010.0, temp_c=10.0):
        self.lat, self.lon = lat_deg * D2R, lon_deg * D2R
        self.pressure_hpa, self.temp_c = pressure_hpa, temp_c


def sky_position(ra0, dec0, jd_ut, site, refract=True):
    """J2000 catalogue place -> observed azimuth and altitude at the site."""
    ra, dec = apparent_place(ra0, dec0, jd_ut)
    az, alt = equatorial_to_horizontal(lst(jd_ut, site.lon) - ra, dec, site.lat)
    if refract:
        alt += refraction(alt, site.pressure_hpa, site.temp_c)
    return az, alt


def unit_vector(az, alt):
    """Direction as (north, east, up)."""
    return np.array([math.cos(alt) * math.cos(az), math.cos(alt) * math.sin(az), math.sin(alt)])


def vector_to_azalt(v):
    return math.atan2(v[1], v[0]) % TWO_PI, math.asin(max(-1.0, min(1.0, v[2] / np.linalg.norm(v))))


def separation(az1, alt1, az2, alt2):
    """Angle between two directions."""
    c = float(np.dot(unit_vector(az1, alt1), unit_vector(az2, alt2)))
    s = float(np.linalg.norm(np.cross(unit_vector(az1, alt1), unit_vector(az2, alt2))))
    return math.atan2(s, c)


# ------------------------------------------------------------------------------------------------ mount model
TERMS = ("IA", "IE", "AN", "AE", "NPAE", "CA", "TF")


def _rot(axis, angle, v):
    """Rotate v about a unit axis by an angle (right-hand rule)."""
    return v * math.cos(angle) + np.cross(axis, v) * math.sin(angle) + axis * float(np.dot(axis, v)) * (1.0 - math.cos(angle))


class MountModel:
    """The geometry of a real alt-azimuth mount, exact (no small-angle series).

    IA    index error of the azimuth encoder
    IE    index error of the altitude encoder
    AN    tilt of the azimuth axis toward north
    AE    tilt of the azimuth axis toward east
    NPAE  the altitude axis is not square to the azimuth axis by this angle
    CA    the optical axis is not square to the altitude axis by this angle
    TF    tube droop, proportional to the cosine of the altitude
    """

    def __init__(self, **terms):
        self.p = {k: 0.0 for k in TERMS}
        self.p.update(terms)

    def vector(self, enc_az, enc_alt):
        """Direction in the sky (north, east, up) for a pair of encoder readings."""
        p = self.p
        a = enc_az + p["IA"]
        e = enc_alt + p["IE"] + p["TF"] * math.cos(enc_alt)
        f = np.array([math.cos(a), math.sin(a), 0.0])                              # level, along the azimuth of the fork
        u = np.array([-math.sin(a) * math.cos(p["NPAE"]), math.cos(a) * math.cos(p["NPAE"]), math.sin(p["NPAE"])])   # altitude axis
        line = f * math.cos(p["CA"]) + u * math.sin(p["CA"])                       # optical axis at altitude zero (f is square to u)
        d = _rot(u, -e, line)                                                      # raised by the altitude angle
        # the azimuth axis leans north by AN and east by AE: turn the mount frame into the true frame
        d = _rot(np.array([0.0, 1.0, 0.0]), p["AN"], d)                            # about the east axis: up goes toward north
        d = _rot(np.array([1.0, 0.0, 0.0]), -p["AE"], d)                           # about the north axis: up goes toward east
        return d

    def sky(self, enc_az, enc_alt):
        return vector_to_azalt(self.vector(enc_az, enc_alt))

    def encoders(self, az, alt, near=None):
        """Encoder readings that point the telescope at an azimuth and altitude (Newton iteration on the exact model)."""
        want = unit_vector(az, alt)
        x = np.array([az - self.p["IA"], alt - self.p["IE"]]) if near is None else np.array(near, dtype=float)
        for _ in range(12):
            v = self.vector(x[0], x[1])
            err = math.atan2(float(np.linalg.norm(np.cross(v, want))), float(np.dot(v, want)))
            if err < 1e-11:
                break
            h = 1e-6
            ja = (self.vector(x[0] + h, x[1]) - v) / h
            je = (self.vector(x[0], x[1] + h) - v) / h
            jac = np.column_stack([ja, je])
            dx, *_ = np.linalg.lstsq(jac, want - v, rcond=None)
            x = x + dx
        x[0] = x[0] % TWO_PI
        return float(x[0]), float(x[1])


def fit_model(observations, terms=TERMS, start=None, iterations=20, prior=None, sigma=30.0 * AS2R):
    """Fit mount-model terms to alignment stars.

    observations: list of (enc_az, enc_alt, true_az, true_alt): the encoder readings with a star centred, and where
                  that star really was (observed place, refraction included).
    terms:        the terms to fit.  The others keep the values of 'start' (for example the factory calibration).
    prior:        dict term -> expected size (rad).  A term with a prior is pulled toward its value in 'start' (or zero)
                  with that strength, so that a few stars cannot push it to a wild value.
    sigma:        how well a star is centred (rad); sets the weight of the priors against the stars.
    Returns (MountModel, rms residual on the sky in rad).
    Two stars determine IA, IE, AN and AE.  NPAE, CA and TF belong to the instrument, not to the night: they are
    measured once with many stars and kept.
    """
    base = dict(start.p) if start is not None else {k: 0.0 for k in TERMS}
    if start is None:
        # the first star gives the two index errors well enough to start from (the azimuth zero of the encoder is arbitrary)
        ea, ee, ta, tt = observations[0]
        base["IA"], base["IE"] = (ta - ea + math.pi) % TWO_PI - math.pi, tt - ee
    x0 = np.array([base[k] for k in terms], dtype=float)
    x = x0.copy()
    prior = prior or {}

    def model_of(xv):
        p = dict(base)
        p.update(dict(zip(terms, xv)))
        return MountModel(**p)

    def star_residuals(xv):
        m = model_of(xv)
        out = []
        for ea, ee, ta, tt in observations:
            v = m.vector(ea, ee)
            w = unit_vector(ta, tt)
            # error resolved along azimuth (on the sky) and altitude
            east = np.array([-math.sin(ta), math.cos(ta), 0.0])
            up = np.array([-math.sin(tt) * math.cos(ta), -math.sin(tt) * math.sin(ta), math.cos(tt)])
            out += [float(np.dot(v - w, east)), float(np.dot(v - w, up))]
        return np.array(out)

    def residuals(xv):
        pr = [(xv[i] - x0[i]) * sigma / prior[k] for i, k in enumerate(terms) if k in prior]
        return np.concatenate([star_residuals(xv), np.array(pr)]) if pr else star_residuals(xv)

    for _ in range(iterations):
        r = residuals(x)
        jac = np.zeros((len(r), len(x)))
        for jx in range(len(x)):
            dx = np.zeros(len(x))
            dx[jx] = 1e-6
            jac[:, jx] = (residuals(x + dx) - r) / 1e-6
        step, *_ = np.linalg.lstsq(jac, -r, rcond=None)
        x = x + step
        if float(np.max(np.abs(step))) < 1e-10:
            break
    r = star_residuals(x)
    return model_of(x), math.sqrt(float(np.mean(r * r)) * 2.0)


# ------------------------------------------------------------------------------------------------ tracking
def axis_targets(ra0, dec0, jd_ut, site, model, near=None):
    """Encoder angles that put a J2000 object on the optical axis at a given time."""
    az, alt = sky_position(ra0, dec0, jd_ut, site)
    return model.encoders(az, alt, near=near)


def axis_rates(ra0, dec0, jd_ut, site, model, dt=1.0):
    """Axis angles and rates (rad/s) for tracking, by a central difference over dt seconds."""
    h = dt / 86400.0
    a1, e1 = axis_targets(ra0, dec0, jd_ut - h / 2, site, model)
    a2, e2 = axis_targets(ra0, dec0, jd_ut + h / 2, site, model, near=(a1, e1))
    a0, e0 = axis_targets(ra0, dec0, jd_ut, site, model, near=(a1, e1))
    da = (a2 - a1 + math.pi) % TWO_PI - math.pi
    return a0, e0, da / dt, (e2 - e1) / dt


def hms(h, m, s):
    return (h + m / 60.0 + s / 3600.0) * 15.0 * D2R


def dms(sign, d, m, s):
    return sign * (d + m / 60.0 + s / 3600.0) * D2R
