"""test_sky.py [telescopes] -- gb16_sky.py against the telescope's own code (../../star_align/tests/host/host.cpp, compiled with g++), with a
simulated camera.  The camera does not make pictures: it gives the solution ASTAP would give for where the hidden telescope really points,
with errors.  The real ASTAP and a real photo are NOT tested here."""
import ctypes as C, json, math, os, random, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from concurrent.futures import ProcessPoolExecutor
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..")); G = os.path.join(H, "../../gb16"); K = os.path.join(H, "../../star_align/tests")
import gb16_sky as Q, pointing as P
from pointing import D, AS, AM, TAU
PX, W, HH = 28.46, 1456, 1088; SITES = [(40, -105), (52, 5), (-34, 151), (35, 139)]
def build(d):
    o = []
    for f in "align safety sun trackloop stall misc dew finestage".split(): o.append(os.path.join(d, f + ".o")); subprocess.run(["gcc", "-O1", "-std=c99", "-c", os.path.join(G, f"gb16_{f}.c"), "-o", o[-1]], check=True)
    subprocess.run(["g++", "-O1", "-std=gnu++17", "-w", "-shared", "-static", "-I", os.path.join(K, "host"), "-I", G, os.path.join(K, "host/host.cpp"), *o, "-o", os.path.join(d, "h.dll")], check=True)
class World:
    """the mount (C++), what the camera sees and what the eyepiece really shows.  Times are simulated."""
    def __init__(s, dll, seed, clock=0., bend=30., rest=8., noise=5., cloud=0., site_off=0.):
        s.dir = tempfile.mkdtemp(); f = os.path.join(s.dir, "h.dll"); shutil.copy(dll, f); s.h = h = C.CDLL(f); r = s.r = random.Random(seed); g = lambda q: r.gauss(0, q) * AS
        h.h_init.argtypes = [C.c_int] + [C.c_double] * 5; h.h_frame.argtypes = [C.c_char_p, C.c_char_p]; h.h_report.restype = C.c_char_p; h.h_push.argtypes = [C.c_double] * 2; h.h_restart.argtypes = [C.c_double]
        lat, lon = SITES[seed % 4]; s.real = (lat * D, lon * D, 850., 5.); s.clock = clock * 1000
        s.p = np.array([r.uniform(-3.1, 3.1), g(600), g(500), g(500), g(60), g(90), g(30)] + [0] * 7)
        ms = 1798761600000 + seed * 37 % 360 * 864e5 + ((24 - lon / 15) % 24 + r.uniform(-1.5, 1.5)) * 36e5
        h.h_init(seed, (ms + s.clock) / 864e5 + 2440587.5, lat + site_off, lon + site_off, r.uniform(0, 6), 50 * D)
        s.roll = r.uniform(0, TAU); s.at = np.array([W / 2 + r.gauss(0, 40), HH / 2 + r.gauss(0, 40)]); s.b = [g(bend), g(bend), g(bend), g(bend)]; s.rest, s.noise, s.cloud = rest, noise, cloud; s.photos = s.lost = s.n = 0; s.t = 0.; s.key = None; s.longest = 0; s.shot = None
        s.h.h_run(1000)                                       # the safety loop must be seen closed for 0.5 s before the motors come on
    def sleep(s, t): s.h.h_run(max(5, round(t * 200) * 5)); s.t += t
    def wire(s, c):
        s.sleep(.05); s.n += 1; k = s.r.random(); f = (":XA" + c + "#").encode(); s.longest = max(s.longest, len(f)); assert len(c) <= 72 and " " not in c
        if k < .01: s.lost += 1; return None
        o = C.create_string_buffer(120); ok = s.h.h_frame(f, o)
        if k < .02 or ok != 1: s.lost += 1; return None
        return o.value.decode()
    def st(s): v = (C.c_double * 8)(); s.h.h_state(v); return v
    def tube(s):                                                          # true J2000 place in the middle of the eyepiece, and the altitude
        v = s.st(); ms = (v[4] - 2440587.5) * 864e5 - s.clock; az, alt = P.to_sky(s.p, v[0], v[1]); return (*P.j2000(*P.from_altaz(az, alt, ms, s.real), P.jd_of(ms)), alt, ms)
    # the camera
    def take(s):
        s.sleep(.4); s.photos += 1; v = s.st(); key = (round(v[0], 4), round(v[1], 4), v[6])
        if v[6] or s.key is None or abs(v[0] - s.kp[0]) + abs(v[1] - s.kp[1]) > .002: s.hy = [s.r.gauss(0, s.rest) * AS, s.r.gauss(0, s.rest) * AS]; s.kp = (v[0], v[1])   # rests a little differently after each move
        s.key = key; s.shot = s.tube(); s.sleep(.6)
    def solve(s, near=None):
        V = lambda a, d: np.array([math.cos(d) * math.cos(a), math.cos(d) * math.sin(a), math.sin(d)]); s.sleep(1.5); ra, dec, alt, _ = s.shot
        if s.r.random() < s.cloud: raise Q.Trouble("the photo could not be matched to the sky")
        if near: assert P.sep(near, (ra, dec)) < 12 * D
        # the pixel the telescope points at has moved with the bending of the bracket; the solution has noise
        x = s.at + np.array([s.b[0] * math.cos(alt) + s.b[1] * math.sin(alt) + s.hy[0], s.b[2] * math.cos(alt) + s.b[3] * math.sin(alt) + s.hy[1]]) / AS / PX + np.array([s.r.gauss(0, s.noise), s.r.gauss(0, s.noise)]) / PX
        crpix = np.array([W / 2 + .5, HH / 2 + .5])
        for turn in range(126):                                             # closer to the pole than the pixel's distance from the middle, not every roll has a solution: take another
            c, q = math.cos(s.roll + turn / 20), math.sin(s.roll + turn / 20); cd = np.array([[-c, q], [q, c]]) * PX / 3600; a, d = ra, dec
            for _ in range(100):
                pl = Q.Plate((a / D, d / D), crpix, cd); u = pl.sky(x)
                if P.sep(u, (ra, dec)) < .05 * AS: return pl
                n = V(a, d) + .7 * (V(ra, dec) - V(*u)); a, d = math.atan2(n[1], n[0]) % TAU, math.atan2(n[2], math.hypot(n[0], n[1]))   # along the sky: works beside the pole too
        raise AssertionError("no photo position")
    def picture(s): return s.png
    png = b''
    def miss(s, ra, dec): t = s.tube(); return P.sep(P.apparent(t[0], t[1], P.jd_of(t[3])), (ra, dec))        # apparent place against where the eyepiece is
    def centre(s, sky, ms_alt):                                            # the observer centres a star by eye, 30 arcsec: put the tube there directly
        v = s.st(); ms = (v[4] - 2440587.5) * 864e5 - s.clock; s.h.h_push(v[0], ms_alt); s.sleep(.1); t = s.tube(); return P.from_altaz(*[q + s.r.gauss(0, 25) * AS for q in P.altaz(*P.apparent(t[0], t[1], P.jd_of(t[3])), t[3], s.real)], t[3], s.real), t[3]
def night(a):
    dll, seed, kw, cal, targets = a; kw = dict(kw); w = World(dll, seed, **kw); sky = Q.Sky(Q.Telescope(w.wire, w.sleep), w, Q.Bore([W / 2 + .5, HH / 2 + .5], PX)); R = []; out = dict(seed=seed, err="")
    try:
        for h in cal: (ra, dec), ms = w.centre(sky, h * D); sky.calibrate(*P.j2000(ra, dec, P.jd_of(ms)))
        w.h.h_push(w.r.uniform(0, 6), w.r.uniform(25, 65) * D); t = w.t; out["places"] = sky.start(); out["t0"] = w.t - t; n = w.photos
        for _ in range(targets):
            v = w.st(); ms = (v[4] - 2440587.5) * 864e5; ra, dec = P.from_altaz(w.r.uniform(0, TAU), w.r.uniform(18, 78) * D, ms, w.real); t = w.t; sky.goto(ra, dec); R.append((w.miss(ra, dec) / AM, w.t - t, 0)); w.sleep(20); R[-1] = (*R[-1][:2], w.miss(ra, dec) / AM)
        out["photos"] = (w.photos - n) / targets
    except (Q.Trouble, AssertionError) as e: out["err"] = f"{type(e).__name__} {e}"
    out.update(R=R, stops=w.st()[5], longest=w.longest, report=w.h.h_report().decode()); return out
CASES = [("as assumed, 1 calibration star", {}, (45,)), ("3 calibration stars, 30 to 70 deg high", {}, (30, 50, 70)), ("bracket bends 3 times more, 1 star", dict(bend=90), (45,)), ("bracket bends 3 times more, 3 stars", dict(bend=90), (30, 50, 70)),
         ("rests 30 arcsec differently each time", dict(rest=30), (30, 50, 70)), ("one photo in five in cloud", dict(cloud=.2), (30, 50, 70)), ("clock 60 s off", dict(clock=60), (30, 50, 70)), ("clock 10 min off", dict(clock=600), (30, 50, 70)), ("position 1 deg off", dict(site_off=1.), (30, 50, 70))]
def checks(dll):
    bad = 0
    def ok(n, c, x=""):
        nonlocal bad; bad += not c; print("PASS " if c else "FAIL ", n, f"  [{x}]")
    g = json.loads("{" + open(os.path.join(K, "golden.js")).read().split("{", 1)[1].rsplit("}", 1)[0] + "}")
    e = max(P.sep(P.altaz(*P.apparent(a[0], a[1], a[2]), (a[2] - 2440587.5) * 864e5, (a[3], a[4], a[5], a[6])), (a[7], a[8])) / AS for a in g["sky"]); ok("sky positions agree with the page and the mount", e < 2, f"{e:.2f} arcsec")
    e = max(np.linalg.norm(P.pointing(np.array(p + [0] * 7), a, b) - [x, y, z]) / AS for p, a, b, x, y, z in g["mount"]); ok("mount model equals the page's", e < 1e-3, f"{e:.1e} arcsec")
    s = (.7, -1.8, 850, 5); e = 0
    for i in range(200): a, b, m = i * .7 % TAU, (15 + i % 70) * D, 1.8e12 + i * 3e8; e = max(e, P.sep(P.altaz(*P.from_altaz(a, b, m, s), m, s), (a, b)), P.sep(P.apparent(*P.j2000(a, b - 1, P.jd_of(m)), P.jd_of(m)), (a, b - 1)))
    ok("sky conversions undo each other", e < .1 * AS, f"{e / AS:.3f} arcsec")
    pl = Q.Plate((80, 60), (500, 400), (.008, .001, .001, -.008)); e = max(np.linalg.norm(pl.pixel(*pl.sky((x, y))) - (x, y)) for x in (0, 1400) for y in (0, 1000)); ok("photo positions undo each other", e < 1e-6, f"{e:.1e} pixel")
    from astropy.wcs import WCS; ww = WCS(naxis=2); ww.wcs.ctype = ["RA---TAN", "DEC--TAN"]; ww.wcs.crval = [80, 60]; ww.wcs.crpix = [500, 400]; ww.wcs.cd = [[.008, .001], [.001, -.008]]; q = ww.all_pix2world([[13, 977]], 1)[0] * D; e = P.sep(pl.sky((13, 977)), q) / AS; ok("photo positions equal Astropy's", e < .001, f"{e:.1e} arcsec")
    # planets and Moon against Astropy
    from astropy.coordinates import get_body, EarthLocation, TETE; from astropy.time import Time; import astropy.units as u; from astropy.utils import iers; iers.conf.auto_download = False
    ob = Q.Objects(); e = {}
    for jd in (2461402.3, 2461602.7, 2461902.1):
        t = Time(jd, format="jd", scale="utc"); L = EarthLocation(lat=40 * u.deg, lon=-105 * u.deg); m = ob.moving((jd - 2440587.5) * 864e5, (40 * D, -105 * D, 850, 5))
        for n, v in m.items(): b = get_body(n.lower(), t, L).transform_to(TETE(obstime=t, location=L)); e[n] = max(e.get(n, 0), P.sep(v, (b.ra.rad, b.dec.rad)) / AM)
    ok("Moon and planets against Astropy", max(e.values()) < 2, ", ".join(f"{k} {v:.2f}'" for k, v in e.items()))
    # the command line and the answer file, with stand-ins for the camera and ASTAP
    d = tempfile.mkdtemp(); py = sys.executable
    open(os.path.join(d, "cam.py"), "w").write("import sys;open(sys.argv[1],'w').write('x')")
    open(os.path.join(d, "astap.py"), "w").write("import sys,os\na=sys.argv;o=os.path.splitext(a[a.index('-f')+1])[0]+'.ini'\nbad=os.path.exists(os.path.join(os.path.dirname(o),'bad'))\nopen(o,'w').write('\\nPLTSOLVD=F\\nCMDLINE=x\\nERROR=Not enough stars.\\n' if bad else 'PLTSOLVD=T\\nCRPIX1= 7.285E+002\\nCRPIX2= 5.445E+002\\nCRVAL1= 8.0E+001\\nCRVAL2= 1.0E+001\\nCDELT1=1\\nCDELT2=1\\nCROTA1=0\\nCROTA2=0\\nCD1_1=-7.9055555E-003\\nCD1_2= 0.0\\nCD2_1= 0.0\\nCD2_2= 7.9055555E-003\\nCMDLINE='+' '.join(a)+'\\n')")
    class Cam(Q.Camera): pass
    c = json.load(open(os.path.join(H, "../config.example.json"))); c.update(folder=d, take=[py, os.path.join(d, "cam.py"), "{photo}"]); run = subprocess.run; subprocess.run = lambda a, **k: run([py, os.path.join(d, "astap.py"), *a[1:]] if a[0] == "astap_cli" else a, **k)
    try:
        k = Cam(c); k.take(); p = k.solve((80 * D, 10 * D)); cl = open(os.path.join(d, "sky.ini")).read(); ok("the answer file of ASTAP is understood, its hint is in hours and from the south pole", abs(p.a - 80 * D) < 1e-9 and "-ra 5.33333 -spd 100.0000" in cl and "-D g05" in cl, cl.split("CMDLINE=")[1].split("-fov")[1].strip())
        open(os.path.join(d, "bad"), "w"); k.take()
        try: k.solve(); r = ""
        except Q.Trouble as x: r = str(x)
        ok("a photo that cannot be matched is said so", "Not enough stars" in r, r)
    finally: subprocess.run = run
    # stop, Sun, and the page.  The picture is only a stand-in with random dots
    import io; from PIL import Image, ImageDraw; im = Image.new("L", (W, HH), 8); dr = ImageDraw.Draw(im); rr = random.Random(1)
    for _ in range(300): x, y, z = rr.uniform(0, W), rr.uniform(0, HH), rr.expovariate(1.2); dr.ellipse((x - z, y - z, x + z, y + z), fill=255)
    f = io.BytesIO(); im.save(f, "PNG"); World.png = f.getvalue()
    w = World(dll, 3); sky = Q.Sky(Q.Telescope(w.wire, w.sleep), w, Q.Bore([W / 2 + .5, HH / 2 + .5], PX)); app = Q.App(sky, ob); import secrets, urllib.error; PW = secrets.token_urlsafe(12); d = tempfile.mkdtemp(); guard = Q.Guard(os.path.join(d, "password.json")); srv = Q.serve(app, 0, guard); threading.Thread(target=srv.serve_forever, daemon=True).start(); u0 = f"http://127.0.0.1:{srv.server_port}/"
    jar = [""]
    def ask(path, data=None, cookie=None, **h):                                # -> status, body, headers
        q = urllib.request.Request(u0 + path, data=data, headers={"Cookie": jar[0] if cookie is None else cookie, **h}, method="POST" if data is not None else "GET")
        try:
            with urllib.request.urlopen(q) as r: return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e: return e.code, e.read(), e.headers
    post = lambda q: ask("do?" + q, b"")[0]; state = lambda: json.loads(ask("state")[1])
    # the password
    acts = ("start", "look", "goto&n=Vega", "calibrate&n=Vega", "nudge&n=8,0", "resume"); shut = lambda c="": [ask("do?a=" + a, b"", c)[0] for a in acts] + [ask(p, None, c)[0] for p in ("state", "names", "photo?1")]
    ok("with no password set nothing works, and logging in with nothing neither", set(shut()) == {401} and ask("login", b"")[0] == 403 and json.loads(ask("state")[1])["ready"] is False)
    why = []
    for x in ("short", "aaaaaaaaaaaaaaaa", "MyPassword12345"):
        try: guard.set(x); why.append("taken")
        except Q.Trouble as e: why.append(str(e))
    ok("weak passwords are refused", "taken" not in why and guard.read() is None, "; ".join(why)); guard.set(PW)
    t0 = time.time(); a = ask("login", b"wrong-" + PW.encode())[0]; t1 = time.time() - t0; v0 = list(w.st()[:2]); b = shut("sky=" + secrets.token_urlsafe(32)); time.sleep(.3)
    ok("a wrong password or a made-up login gives nothing, and nothing moves", a == 403 and t1 >= 1 and set(b) == {401} and list(w.st()[:2]) == v0, f"{t1:.1f} s for a wrong one")
    c, _, h = ask("login", PW.encode()); ck = h.get("Set-Cookie", ""); jar[0] = ck.split(";")[0]; ok("the right one logs in", c == 204 and ask("state")[0] == 200 and "HttpOnly" in ck and "SameSite=Strict" in ck)
    ok("another web page cannot use the login", ask("do?a=start", b"", **{"Sec-Fetch-Site": "cross-site"})[0] == 400)
    ok("the password is not in its file nor in the page", PW not in open(guard.path).read() and PW.encode() not in ask("")[1])
    def wait(): 
        time.sleep(.2)
        while state()["busy"]: time.sleep(.05)
        return state()
    post("a=start"); r = wait(); ok("the page starts the alignment and says what is in view", "Ready" in r["text"] and "RA " in r["view"], r["text"] + " | " + r["view"])
    # as the observer would: go near a named star, bring it to the middle with the arrows, press the button
    v = w.st(); ms = (v[4] - 2440587.5) * 864e5; alt_of = lambda n: P.altaz(*ob.place(n, ms, w.real), ms, w.real)[1]; star = next(n for n in sorted(ob.fixed) if n[0] != "M" and 35 * D < alt_of(n) < 60 * D); alt = alt_of(star)
    post("a=goto&n=" + urllib.request.quote(star)); r = wait(); near = w.miss(*ob.place(star, ms, w.real)) / AM; ok("before calibration a go-to brings the star near, and says it is only near", "not calibrated" in r["text"] and near < 60, f"{star}: {near:.0f}' off")
    def off(): t = w.tube(); q = P.altaz(*ob.place(star, t[3], w.real), t[3], w.real); p = P.altaz(*P.apparent(t[0], t[1], P.jd_of(t[3])), t[3], w.real); return P.wrap(q[0] - p[0]) * math.cos(q[1]) / AM, (q[1] - p[1]) / AM
    n = 0
    for step in (8, 2, .5):
        while n < 60:
            x, y = off(); a = f"{math.copysign(step, x)},0" if abs(x) > abs(y) else f"0,{math.copysign(step, y)}"
            if max(abs(x), abs(y)) < step * .6: break
            post("a=nudge&n=" + a); wait(); w.sleep(3); n += 1
    x, y = off(); ok("the arrows bring it to the middle", math.hypot(x, y) < .6, f"{n} presses, {math.hypot(x, y):.2f}' off")
    post("a=calibrate&n=" + urllib.request.quote(star)); r = wait(); e = np.linalg.norm(sky.bore(alt) - w.at) * PX; ok("calibration on it finds the telescope's place in the photo", "Calibrated with 1 star." in r["text"] and e < 90, f"{e:.0f} arcsec off")
    v = w.st(); ms = (v[4] - 2440587.5) * 864e5; up = [n for n in ob.fixed if n[0] == "M" and P.altaz(*ob.place(n, ms, w.real), ms, w.real)[1] > 25 * D]; post("a=goto&n=" + urllib.request.quote(up[0])); r = wait(); ok("go-to by name puts the object in the eyepiece", r["text"].startswith("On ") and up[0] + " in the eyepiece" in r["view"], r["text"] + " | " + r["view"])
    q = state(); b = sky.bore(P.altaz(*ob.place(up[0], ms, w.real), ms, w.real)[1]); ok("the page has the photo, with a ring where the eyepiece points", ask("photo?1")[1] == w.png and abs(q["ring"][0] - (b[0] - .5) / W) < 1e-3 and abs(q["ring"][1] - (b[1] - .5) / HH) < 1e-3, q["ring"])
    if len(sys.argv) > 2: print("page at", u0, flush=True); time.sleep(float(sys.argv[2]))
    post("a=goto&n=Nowhere"); r = wait(); ok("an unknown name is refused", "no object" in r["text"].lower(), r["text"])
    try: sky.goto(*P.sun((w.st()[4] - 2440587.5) * 864e5)); r = "went"
    except Q.Trouble as x: r = str(x)
    ok("a go-to to the Sun, or below the horizon, is refused by the telescope", "refused" in r, r)
    real = w.sleep; cnt = [0]
    def slow(t):
        cnt[0] += 1; real(t)
        if w.st()[6] and not sky.stop and cnt[0] > 8: cnt[0] = -10**9; app.do("stop")
    sky.tel.sleep = slow; v = w.st(); ms = (v[4] - 2440587.5) * 864e5; az = P.to_sky(w.p, v[0], v[1])[0]; ra, dec = P.from_altaz(az + 2.5, 45 * D, ms, w.real)
    try: sky.stop = False; sky.goto(ra, dec); r = "went on"
    except Q.Trouble as x: r = str(x)
    c0 = w.st()[0]; real(5); ok("stop from the page ends a slew and nothing moves afterwards", r != "went on" and abs(w.st()[0] - c0) < 1e-4 and w.miss(ra, dec) > .1, r)
    # Stop by somebody who is not logged in, during a move
    sky.tel.sleep = w.sleep; real_wire = sky.tel.wire; hit = []; v = w.st(); ms = (v[4] - 2440587.5) * 864e5; ra, dec = P.from_altaz(P.to_sky(w.p, v[0], v[1])[0] - 2.5, 45 * D, ms, w.real)
    def wire(c):
        r = real_wire(c)
        if w.st()[6] and not hit: hit.append(ask("do?a=stop", b"", "")[0]); time.sleep(.3)
        return r
    sky.tel.wire = wire; sky.stop = sky.tel.halted = False
    try: sky.goto(ra, dec); r = "went on"
    except Q.Trouble as x: r = str(x)
    time.sleep(.3); c0 = w.st()[0]; w.sleep(5); ok("Stop works without the password, during a move", hit == [202] and r != "went on" and abs(w.st()[0] - c0) < 1e-4 and w.miss(ra, dec) > .1, r)
    guard.set(secrets.token_urlsafe(12)); ok("a new password ends every login", set(shut(jar[0])) == {401}); srv.shutdown(); return bad
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 24; d = tempfile.mkdtemp(); build(d); dll = os.path.join(d, "h.dll"); sys.stdout.reconfigure(encoding="utf8"); bad = checks(dll); T = [f"{'case':50s}{'50 %':>7s}{'95 %':>7s}{'worst':>7s}{'in 17.6':>9s}{'in 8.2':>8s}{'time':>7s}{'photos':>8s}{'start':>9s}{'failed':>8s}   (arcmin, s, min)"]
    with ProcessPoolExecutor(min(10, os.cpu_count() or 4)) as ex:
        for name, kw, cal in CASES:
            o = list(ex.map(night, [(dll, 100 + i, kw, cal, 8) for i in range(n)])); e = sorted(max(r[0], r[2]) for q in o for r in q["R"]); f = [q for q in o if q["err"]]; q_ = lambda v, p: v[min(len(v) - 1, int(p * len(v)))] if v else float("nan"); m = lambda v: sum(v) / max(1, len(v))
            T.append(f"{name:50s}{q_(e, .5):7.2f}{q_(e, .95):7.2f}{(e or [0])[-1]:7.2f}{100 * m([x < 8.8 for x in e]):8.1f}%{100 * m([x < 4.1 for x in e]):7.1f}%{m([r[1] for q in o for r in q['R']]):7.0f}{m([q.get('photos', 0) for q in o if 'photos' in q]):8.1f}{m([q['t0'] / 60 for q in o if 't0' in q]):9.1f}{len(f):5d}/{n}" + (f"   {f[0]['seed']}: {f[0]['err'][:90]}" if f else "")); print(T[0] + "\n" + T[1] if len(T) == 2 else T[-1], flush=True)
            if any(q["err"].startswith("Assert") for q in o): bad += 1; print("FAIL  the simulation itself")
            if any(q["longest"] > 79 or q["stops"] for q in o): bad += 1; print("FAIL  a stop or a command too long", [(q["seed"], q["stops"], q["longest"], q["report"]) for q in o if q["stops"]][:3])
    os.makedirs(os.path.join(H, "../out"), exist_ok=True); open(os.path.join(H, "../out/simulation.txt"), "w").write("\n".join(T) + "\n"); print("RESULT", "FAIL" if bad else "all pass"); sys.stdout.flush(); os._exit(bad != 0)
