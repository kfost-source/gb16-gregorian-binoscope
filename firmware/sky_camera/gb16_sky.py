"""gb16_sky.py -- the sky camera of the GB-16: takes a photo of the sky, finds where it is (ASTAP), and so tells the telescope where it points.

    python3 gb16_sky.py config.json password     sets the password of the page; nothing but Stop works before
    python3 gb16_sky.py config.json telescope    lets this Pi log in to the telescope: asks for its settings password, once
    python3 gb16_sky.py config.json              serves a page on port 8080 for the phone

What it does
  start      photographs the sky where the tube stands, then at five more places, and works out the pointing model.  No star has to be named.
  go-to      sends the telescope, takes a photo on arrival and drives out what is left.  Every photo also improves the model.
  look       says what the telescope is pointing at.
  calibrate  once, with a known star centred in the eyepiece: where in the photo the telescope points.  Repeated at other heights it also
             learns how the bracket bends.
The motion itself is the telescope's: its Sun limit, altitude lock, warning and stop all stay in force (../gb16/gb16_align*).
SPDX-License-Identifier: GPL-3.0-or-later"""
import contextlib, getpass, hashlib, hmac, http.client, http.cookies, http.server, json, math, os, re, secrets, subprocess, sys, threading, time, urllib.parse, urllib.request
import erfa, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pointing as P
from pointing import D, AS, AM, TAU
HERE = os.path.dirname(os.path.abspath(__file__))
class Trouble(Exception): pass                                            # said to the user in these words

# ------------------------------------------------------------------------------------------------ photo and solution
class Plate:
    """where a photo is: the straight (TAN) projection of a solved photo, J2000"""
    def __init__(s, crval, crpix, cd): s.a, s.d = crval[0] * D, crval[1] * D; s.crpix = np.array(crpix, float); s.cd = np.array(cd, float).reshape(2, 2) * D; s.inv = np.linalg.inv(s.cd)
    def scale(s): return math.sqrt(abs(np.linalg.det(s.cd))) / AS         # arcsec a pixel
    def sky(s, xy):
        x, e = s.cd @ (np.array(xy, float) - s.crpix); c = math.cos(s.d) - e * math.sin(s.d)
        return (s.a + math.atan2(x, c)) % TAU, math.atan2(math.sin(s.d) + e * math.cos(s.d), math.hypot(x, c))
    def pixel(s, ra, dec):
        h = ra - s.a; k = math.sin(s.d) * math.sin(dec) + math.cos(s.d) * math.cos(dec) * math.cos(h)
        if k < .5: raise Trouble("that star is not in the photo")
        return s.crpix + s.inv @ [math.cos(dec) * math.sin(h) / k, (math.cos(s.d) * math.sin(dec) - math.sin(s.d) * math.cos(dec) * math.cos(h)) / k]
def read_ini(text):
    v = dict(l.split("=", 1) for l in text.splitlines() if "=" in l); v = {k.strip(): q.strip() for k, q in v.items()}
    if v.get("PLTSOLVD") != "T": raise Trouble("the photo could not be matched to the sky" + (": " + v["ERROR"] if v.get("ERROR") else ""))
    f = lambda *k: [float(v[q]) for q in k]; return Plate(f("CRVAL1", "CRVAL2"), f("CRPIX1", "CRPIX2"), f("CD1_1", "CD1_2", "CD2_1", "CD2_2"))
class Camera:
    """any camera whose program can be started from a command line and leaves a photo behind; then ASTAP"""
    def __init__(s, c): s.c = c
    def take(s):
        c = s.c; img = os.path.join(c["folder"], c["photo"]); ini = os.path.splitext(img)[0] + ".ini"
        for f in (img, ini):
            if os.path.exists(f): os.remove(f)
        try: r = subprocess.run([a.replace("{photo}", img) for a in c["take"]], capture_output=True, timeout=c["exposure_s"] + 20)
        except (OSError, subprocess.TimeoutExpired): raise Trouble("the camera does not answer")
        if r.returncode or not os.path.exists(img): raise Trouble("the camera gave no photo")
    def picture(s):
        with open(os.path.join(s.c["folder"], s.c["photo"]), "rb") as f: return f.read()
    def solve(s, near=None):
        c = s.c; img = os.path.join(c["folder"], c["photo"]); ini = os.path.splitext(img)[0] + ".ini"
        a = [c["astap"], "-f", img, "-fov", str(c["field_height_deg"]), "-d", c["database"], "-D", c["database_name"]]
        a += ["-ra", f"{near[0] / D / 15:.5f}", "-spd", f"{near[1] / D + 90:.4f}", "-r", "12"] if near else ["-r", "180"]
        try: subprocess.run(a, capture_output=True, timeout=60)           # its exit code does not tell the failures apart: the .ini does
        except (OSError, subprocess.TimeoutExpired): raise Trouble("the star matching program does not answer")
        if not os.path.exists(ini): raise Trouble("the star matching program gave no answer")
        with open(ini, encoding="latin1") as f: p = read_ini(f.read())
        if abs(p.scale() / c["arcsec_per_pixel"] - 1) > .03: raise Trouble("the photo was matched to a wrong place")
        return p
class Bore:
    """where in the photo the telescope points, pixels: a fixed place, and how it moves as the tube rises (the bracket bends under its own weight)"""
    def __init__(s, centre, arcsec_px, cal=()): s.centre = np.array(centre, float); s.px = arcsec_px; s.cal = [list(c) for c in cal]
    def __call__(s, alt):
        if not s.cal: return s.centre
        # least squares, held by what is likely: the camera within 1 deg of parallel, bending within 60 arcsec, a star centred to 30 arcsec
        A = np.array([[1, math.cos(c[0]), math.sin(c[0])] for c in s.cal]) / (30 / s.px); y = (np.array([c[1:] for c in s.cal]) - s.centre) / (30 / s.px)
        w = np.diag([(s.px / 3600) ** 2, (s.px / 60) ** 2, (s.px / 60) ** 2]); return s.centre + np.array([1, math.cos(alt), math.sin(alt)]) @ np.linalg.solve(A.T @ A + w, A.T @ y)

# ------------------------------------------------------------------------------------------------ telescope
class Key:
    """the telescope's settings password.  The telescope wants the password itself, so it has to be kept readable: only this user of the Pi may read the file"""
    def __init__(s, path): s.path = path
    def read(s):
        try:
            with open(s.path) as f: return f.read().strip() or None
        except (OSError, ValueError): return None
    def set(s, pw):
        with contextlib.suppress(OSError): os.remove(s.path + ".new")      # an old one could have other rights
        with os.fdopen(os.open(s.path + ".new", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as h: h.write(pw + "\n")
        os.replace(s.path + ".new", s.path)
class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(s, *a): return None                              # the password goes to the telescope's address and nowhere else
class Wire:
    """one command to the telescope -> its answer, or None: try again.  Logs in when the telescope asks for it (../gb16/gb16_login_sws_glue.cpp)"""
    def __init__(s, base, key): s.base, s.key, s.token, s.one, s.net = base.rstrip("/"), key, "", threading.Lock(), urllib.request.build_opener(urllib.request.ProxyHandler({}), Stay)
    def ask(s, path, headers, data=None): return s.net.open(urllib.request.Request(s.base + path, data=data, headers=headers), timeout=4)
    def login(s, pw):
        """-> None: try again"""
        try:
            with s.ask("/login", {"X-GB16-Password": pw}, b"") as r: t = http.cookies.SimpleCookie(r.headers.get("Set-Cookie", "")).get("gb16login")
        except urllib.error.HTTPError as e:
            if e.code == 403: raise Trouble("the telescope refused its settings password. Set it again on the Pi: python3 gb16_sky.py config.json telescope")
            if e.code == 429 or e.code >= 500: return None
            raise Trouble(f"the telescope answered {e.code} to the login")
        except (OSError, http.client.HTTPException): return None
        if not t: raise Trouble("the telescope's answer to the login was garbled")
        s.token = t.value; return True
    def __call__(s, c):
        used = s.token
        try:
            with s.ask("/gb16/align?c=" + urllib.parse.quote(c), {"Cookie": "gb16login=" + used} if used else {}) as r: return r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code >= 500: return None
            if e.code != 403: raise Trouble(f"the telescope answered {e.code}")
        except (OSError, http.client.HTTPException): return None
        if c == "H": return None                                           # Stop needs no login and never waits for one
        with s.one:
            if s.token == used:                                            # else another thread has just logged in
                pw = s.key.read()
                if not pw: raise Trouble("this Pi cannot log in to the telescope yet. On the Pi: python3 gb16_sky.py config.json telescope")
                s.login(pw)
        return None                                                        # the command is not sent from here: Stop may have been pressed meanwhile, and the caller looks
class Telescope:
    """the commands of ../gb16/gb16_align.c: whole numbers of 1e-8 rad, no spaces.  Every command may safely arrive twice."""
    def __init__(s, wire, sleep=time.sleep): s.wire, s.sleep, s.place, s.halted = wire, sleep, None, False
    def cmd(s, c):
        for n in range(6):
            if s.halted and c not in ("H", "R"): raise Trouble("stopped")   # a lost command must not be sent again after Stop
            t = s.wire(c)
            if t: 
                if t[0] == "E": raise Trouble(t[1:])
                return t
            s.sleep(.15 * (n + 1))
        raise Trouble("the telescope does not answer")
    def state(s, c="S"):
        v = [float(x) for x in s.cmd(c).split(",")]
        if len(v) != 6: raise Trouble("the telescope's answer was garbled")
        return dict(ea=v[0] / 1e8, ee=v[1] / 1e8, ms=v[2], x=v[3] / 1e8, y=v[4] / 1e8, moving=v[5] == 1)
    def halt(s): s.halted = True; s.cmd("H"); s.sleep(.5); s.cmd("H")     # twice: a command already on its way could arrive after the first
    def site(s):
        if not s.place: v = [float(x) for x in s.cmd("I").split(",")]; s.place = (v[0] / 1e8, v[1] / 1e8, v[2] / 10, v[3] / 10)
        return s.place
    def model(s, p):
        q = [round(P.wrap(p[0]) * 1e8)] + [round(v * 1e8) for v in p[1:]]
        for k in range(0, 14, 5): s.cmd("P" + ",".join(map(str, [k] + q[k:k + 5])))
    def track(s, ra, dec): return s.state(f"T{round(ra % TAU * 1e8)},{round(dec * 1e8)}")
    def offset(s, x, y, rate): return s.state(f"O{round(x * 1e8)},{round(y * 1e8)},{round(rate * 1e8)}")

# ------------------------------------------------------------------------------------------------ the work
class Sky:
    GOOD, AGAIN, TRIES = 15 * AS, 90 * AS, 4                              # close enough; worth a new go-to instead of a nudge; photos a go-to at most
    def __init__(s, tel, camera, bore, record=None, save=lambda r: None, say=lambda t: None):
        s.tel, s.cam, s.bore, s.save, s.say = tel, camera, bore, save, say; s.rec = record or {}; s.obs, s.model, s.stop = [], None, False; s.prior = P.prior_for(s.rec.get("learned"))
    def rest(s, limit=150):
        t = 0
        while True:
            if s.stop: raise Trouble("stopped")
            q = s.tel.state()
            if not q["moving"]: return q
            if t > limit: raise Trouble("the telescope does not come to rest")
            s.tel.sleep(.4); t += .4
    def photo(s, near=None, tries=4):
        """one(), again after a few seconds when the photo could not be matched (a cloud passing)"""
        for n in range(tries):
            try: return s.one(near)
            except Trouble as e:
                if "photo could not be matched" not in str(e) or n == tries - 1: raise
                s.tel.sleep(2)
    def one(s, near=None):
        """-> observation: encoder readings and the true direction of the telescope at the same moment"""
        for _ in range(3):
            a = s.rest(); s.cam.take(); b = s.tel.state()             # the photo is matched afterwards: its moment is known better so
            if b["moving"] or abs(P.wrap(b["ea"] - a["ea"])) * math.cos(a["ee"]) > .02 or abs(b["ee"] - a["ee"]) > .02: continue
            ms = (a["ms"] + b["ms"]) / 2; plate = s.cam.solve(near)
            ea, ee = a["ea"] + P.wrap(b["ea"] - a["ea"]) / 2, (a["ee"] + b["ee"]) / 2; r0, d0 = plate.sky(s.bore(ee)); ra, dec = P.apparent(r0, d0, P.jd_of(ms)); az, alt = P.altaz(ra, dec, ms, s.tel.site())
            if abs(alt - ee) > 4 * D: raise Trouble("the photo and the telescope's height do not agree: check date, time and place, or the photo was matched wrongly")
            return dict(ea=ea, ee=ee, ms=ms, az=az, alt=alt, sigma=10 * AS, ra=ra, dec=dec, j=(r0, d0), plate=plate)
        raise Trouble("the telescope kept moving during the photo")
    def learn(s, o=None):
        if o: s.obs = (s.obs + [o])[-30:]
        p, C, x = P.solve(s.obs, s.prior); s.model = (p, C, x); s.tel.model(p); return p
    def start(s, places=5):
        s.obs = []; s.say("Photographing the sky where the telescope points"); o = s.photo(); s.learn(o); az0 = o["az"]; seen = 1
        for k in range(places):
            q = s.tel.state(); az, alt = az0 + (k + 1) * TAU / (places + 1), (60 if k % 2 else 35) * D; s.say(f"Going to place {k + 2} of {places + 1}"); ra, dec = P.from_altaz(az, alt, q["ms"], s.tel.site())
            if P.sep((ra, dec), P.sun(q["ms"])) < 25 * D: continue
            s.tel.track(ra, dec)
            try: s.rest(); s.learn(s.photo(P.j2000(ra, dec, P.jd_of(q["ms"])), 2)); seen += 1
            except Trouble as e:
                if "photo could not be matched" not in str(e): raise      # a cloud, a tree, a house: the next place will do
        if seen < 4: raise Trouble(f"only {seen} places could be seen: try again under a clearer sky")
        s.rec["learned"] = P.learn(*s.model[:2]); s.tel.cmd("W"); s.save(s.rec); s.say(f"Ready: {seen} places measured"); return seen
    def goto(s, ra, dec, name="the object"):
        """apparent place.  -> distance from the object on the last photo, rad"""
        if not s.model: s.say("Finding out where the telescope points"); s.learn(s.photo())
        s.say(f"Going to {name}"); s.tel.track(ra, dec); near = None; e = None
        for n in range(s.TRIES):
            q = s.rest(); near = P.j2000(ra, dec, P.jd_of(q["ms"])); o = s.photo(near); az, alt = P.altaz(ra, dec, o["ms"], s.tel.site())
            x, y = P.wrap(o["az"] - az) * math.cos(alt), o["alt"] - alt; e = math.hypot(x, y)
            if not s.bore.cal:                                                # the photo cannot say yet where the eyepiece points: near is all there is
                if n == 0 and e > s.AGAIN: s.learn(o); s.tel.track(ra, dec); continue
                s.say(f"Near {name}. The camera is not calibrated yet: bring a bright star to the middle of the eyepiece with the arrows, then press the last button"); return e
            s.obs = (s.obs + [o])[-30:]
            if e < s.GOOD: s.say(f"On {name}"); return e
            if n == s.TRIES - 1: break
            if e > s.AGAIN: s.learn(); s.tel.track(ra, dec)                # the model takes it in, for the rest of the sky too
            else: q = s.tel.state(); s.tel.offset(q["x"] - x, q["y"] - y, 4 * AM)
        s.say(f"{e / AM:.1f} arcminutes from {name}"); return e
    def nudge(s, x, y): q = s.tel.state(); s.tel.offset(q["x"] + x, q["y"] + y, 5 * AM)      # the arrows: right and up, on the sky; slow enough to start without the buzzer
    def calibrate(s, ra, dec):
        """a star (J2000) is centred in the eyepiece now"""
        o = s.photo(); s.bore.cal.append([o["ee"], *map(float, o["plate"].pixel(ra, dec))]); s.rec["bore"] = s.bore.cal; s.obs = []; s.model = None; s.save(s.rec); s.say(f"Calibrated with {len(s.bore.cal)} star{'s' * (len(s.bore.cal) > 1)}. Now let it find out again where the telescope points")

# ------------------------------------------------------------------------------------------------ what there is to see
# well-known objects, J2000, compared with the SIMBAD catalogue; more in objects.csv (name, ra in hours, dec in degrees)
SOME = """M1 Crab Nebula,5.575,22.02;M3,13.703,28.38;M5,15.310,2.08;M8 Lagoon Nebula,18.060,-24.39;M11 Wild Duck Cluster,18.852,-6.27;M13 Hercules Cluster,16.695,36.46;M15,21.500,12.17;M22,18.607,-23.90;M27 Dumbbell Nebula,19.993,22.72;M31 Andromeda Galaxy,0.712,41.27;M33 Triangulum Galaxy,1.564,30.66;M35,6.152,24.34;M37,5.873,32.55;M42 Orion Nebula,5.588,-5.39;M44 Beehive,8.670,19.62;M45 Pleiades,3.773,24.11;M51 Whirlpool Galaxy,13.498,47.20;M57 Ring Nebula,18.893,33.03;M81,9.927,69.07;M82,9.930,69.68;M92,17.285,43.14;M101,14.053,54.35;M104 Sombrero Galaxy,12.667,-11.62;Double Cluster,2.340,57.14"""
class Objects:
    def __init__(s, catalog=os.path.join(HERE, "../star_align/catalog.js"), extra=os.path.join(HERE, "objects.csv")):
        t = open(catalog, encoding="utf-8").read(); c = json.loads(t[t.index("{"):t.rindex("}") + 1]); s.fixed = {}
        for i, n in (c["names"].items() if isinstance(c["names"], dict) else enumerate(c["names"])):
            if n: q = c["stars"][int(i)]; s.fixed[n] = (q[0] * D, q[1] * D, q[2], q[3])
        rows = [l.split(",") for l in SOME.split(";")] + ([l.rstrip().rsplit(",", 2) for l in open(extra, encoding="utf-8") if l.count(",") >= 2] if os.path.exists(extra) else [])
        for n, r, d in rows: s.fixed[n.strip()] = (float(r) * 15 * D, float(d) * D, 0, 0)
    def moving(s, ms, site):                                             # planets and the Moon, apparent place to about an arcminute
        jd = P.jd_of(ms); h = erfa.epv00(jd, 0)[0]; sun = np.array(h["p"]); out = {}; rn = erfa.pnm06a(jd, 0)
        for k, n in ((1, "Mercury"), (2, "Venus"), (4, "Mars"), (5, "Jupiter"), (6, "Saturn"), (7, "Uranus"), (8, "Neptune")):
            v = np.array(erfa.plan94(jd, 0, k)["p"]) - sun; v = np.array(erfa.plan94(jd - np.linalg.norm(v) * .0057755, 0, k)["p"]) - sun; out[n] = v
        g = float(erfa.gst06a(jd, 0, jd, 0)) + site[1]; o = 4.2588e-5 * np.array([math.cos(site[0]) * math.cos(g), math.cos(site[0]) * math.sin(g), math.sin(site[0])])   # the observer, au: matters for the Moon only
        r = {}
        for n, v in out.items(): w = rn @ v; r[n] = (math.atan2(w[1], w[0]) % TAU, math.asin(w[2] / np.linalg.norm(w)))
        w = rn @ np.array(erfa.moon98(jd, 0)["p"]) - o; r["Moon"] = (math.atan2(w[1], w[0]) % TAU, math.asin(w[2] / np.linalg.norm(w))); return r
    def place(s, name, ms, site):                                        # apparent
        m = s.moving(ms, site)
        if name in m: return m[name]
        if name not in s.fixed: raise Trouble(f"no object called {name}")
        r, d, pr, pd = s.fixed[name]; y = (P.jd_of(ms) - 2451545) / 365.25 * AS / 1000; return P.apparent(r + pr * y / math.cos(d), d + pd * y, P.jd_of(ms))
    def near(s, ra, dec, ms, site, n=3):
        a = [(P.sep((ra, dec), P.apparent(v[0], v[1], P.jd_of(ms))), k) for k, v in s.fixed.items() if abs(v[1] - dec) < .3] + [(P.sep((ra, dec), v), k) for k, v in s.moving(ms, site).items()]; return sorted(a)[:n]

# ------------------------------------------------------------------------------------------------ page
PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Sky camera</title><style>body{background:#000;color:#e33;font:18px system-ui;max-width:26em;margin:1em auto;padding:0 1em}button,input{font:inherit;color:#f55;background:#200;border:1px solid #a22;border-radius:8px;padding:.7em;width:100%;margin:.3em 0;box-sizing:border-box}#stop{background:#700;color:#fdd;font-weight:bold;position:sticky;top:.3em;z-index:2;min-height:3.6em}[hidden]{display:none!important}</style>
<h1 style="font-size:1.2em">Sky camera</h1><button id=stop>Stop</button><p id=t role=status>...</p><form id=w hidden><input id=p type=password autocomplete=current-password placeholder="Password" aria-label="Password"><button>Log in</button><p id=e role=alert></p></form><div id=all hidden><p id=v></p><div id=f hidden style="position:relative;overflow:hidden"><img id=i alt="The last photo of the sky" style="width:100%;display:block"><span id=o style="position:absolute;border:2px solid #f33;border-radius:50%;aspect-ratio:1;transform:translate(-50%,-50%);box-sizing:content-box"></span></div><button data-a=start>Find out where the telescope points</button><button data-a=look>What is it pointing at?</button><input id=n list=l placeholder="Object" aria-label="Object"><datalist id=l></datalist><button data-a=goto>Go to this object</button><div style="display:flex;gap:.4em"><button data-a=nudge data-n="-1,0" aria-label="left">&larr;</button><button data-a=nudge data-n="1,0" aria-label="right">&rarr;</button><button data-a=nudge data-n="0,1" aria-label="up">&uarr;</button><button data-a=nudge data-n="0,-1" aria-label="down">&darr;</button><select id=m aria-label="Step" style="font:inherit;color:#f55;background:#200"><option value=8>8'</option><option value=2>2'</option><option value=.5>0.5'</option></select></div><button data-a=calibrate>This star is centred in the eyepiece now</button><button data-a=resume id=r hidden>The way is clear: motors on again</button></div>
<script>const $=i=>document.getElementById(i),go=(a,n)=>fetch("do?a="+a+"&n="+encodeURIComponent(n||$("n").value),{method:"POST"});document.querySelectorAll("[data-a]").forEach(b=>b.onclick=()=>go(b.dataset.a,b.dataset.n&&b.dataset.n.split(",").map(v=>v*$("m").value).join()));$("stop").onclick=()=>go("stop");
let named=0,k=0;const names=()=>fetch("names").then(r=>r.ok?r.json():[]).then(q=>{if(q.length)named=1;q.forEach(n=>{const o=document.createElement("option");o.value=n;$("l").append(o)})});
$("w").onsubmit=async e=>{e.preventDefault();$("e").textContent="";try{const r=await fetch("login",{method:"POST",body:$("p").value});$("p").value="";$("e").textContent=r.ok?"":r.status===429?"Try again in a moment":"That password is not right"}catch(x){$("e").textContent="No connection to the camera"}};
setInterval(async()=>{try{const r=await fetch("state"),s=await r.json(),out=r.status===401;$("t").textContent=out&&!s.ready?"No password is set yet. Set one on the Raspberry Pi; see docs/Sky_Camera.md. Stop works.":s.text;$("w").hidden=!out||!s.ready;$("all").hidden=out;if(out)return;if(!named)names();$("v").textContent=s.view;if(s.shots&&s.shots!==k){k=s.shots;$("f").hidden=false;$("i").src="photo?"+k;const o=$("o").style;o.left=s.ring[0]*100+"%";o.top=s.ring[1]*100+"%";o.width=s.ring[2]*100+"%"}$("r").hidden=!/motors/i.test(s.text)||/are on/.test(s.text);document.querySelectorAll("[data-a]").forEach(b=>b.disabled=s.busy)}catch(e){$("t").textContent="No connection to the camera"}},700)</script>"""
class App:
    def __init__(s, sky, objects): s.sky, s.ob, s.text, s.view, s.busy, s.lock, s.pic, s.ring, s.shots = sky, objects, "Ready", "", False, threading.Lock(), None, None, 0; sky.say = lambda t: setattr(s, "text", t)
    def look(s):
        o = s.sky.photo(); n = s.ob.near(o["ra"], o["dec"], o["ms"], s.sky.tel.site()); a, b = o["j"][0] / D / 15, o["j"][1] / D
        s.view = f"RA {int(a)}h {int(a % 1 * 60):02d}m, Dec {b:+.1f}°. " + "; ".join(f"{k} {'in the eyepiece' if d < 8.8 * AM else f'{d / D:.1f}° away'}" for d, k in n if d < 12 * D)
        # the photo itself, with the eyepiece's field: middle and width in parts of the photo
        w, h = (s.sky.bore.centre - .5) * 2; q = s.sky.bore(o["ee"]) - .5; s.pic = s.sky.cam.picture(); s.ring = [q[0] / w, q[1] / h, 17.6 * 60 / s.sky.bore.px / w]; s.shots += 1
    def do(s, a, name=""):
        if a == "stop":
            s.sky.stop = True
            try: s.sky.tel.halt(); s.text = "Stopped"
            except Trouble: s.text = "The telescope did not answer: use its power switch if it is still moving"
            return True
        with s.lock:
            if s.busy: return False
            s.busy = True; s.sky.stop = s.sky.tel.halted = False
        try:
            if a == "resume": s.sky.tel.cmd("R"); s.text = "The motors are on"; return True
            t = s.sky.tel.state()["ms"]
            if a == "start": s.sky.start(); s.look()
            elif a == "nudge":
                try: x, y = (float(v) for v in name.split(","))
                except ValueError: raise Trouble("that is not a step")
                if not math.hypot(x, y) <= 30: raise Trouble("that step is too long")
                s.sky.nudge(x * AM, y * AM)
            elif a == "look": s.look(); s.text = "Ready"
            elif a == "goto": s.sky.goto(*s.ob.place(name, t, s.sky.tel.site()), name); s.look()
            elif a == "calibrate":
                if name not in s.ob.fixed: raise Trouble("choose the star that is centred first")
                s.sky.calibrate(*P.j2000(*s.ob.place(name, t, s.sky.tel.site()), P.jd_of(t)))
        except Trouble as e: s.text = "Stopped" if s.sky.stop else str(e)[:1].upper() + str(e)[1:]
        finally: s.busy = False
        return True
class Guard:
    """the password of the page.  Only a salted scrypt hash is kept, in password.json in the photo folder of this Pi.  There is no default"""
    HOURS, SHORTEST = 12, 12
    def __init__(s, path): s.path, s.open, s.one = path, {}, threading.Lock()
    def read(s):
        try:
            with open(s.path) as f: r = json.load(f); return bytes.fromhex(r["salt"]), bytes.fromhex(r["hash"])
        except (OSError, ValueError, KeyError, TypeError): return None
    def hash(s, pw, salt): return hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1)
    def set(s, pw):
        if len(pw) < s.SHORTEST: raise Trouble(f"the password needs at least {s.SHORTEST} characters")
        if len(set(pw)) < 5 or "password" in pw.lower(): raise Trouble("that password is too easy to guess")
        salt = secrets.token_bytes(16); f = os.open(s.path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(f, "w") as h: json.dump(dict(salt=salt.hex(), hash=s.hash(pw, salt).hex()), h)
        os.replace(s.path + ".new", s.path)
    def login(s, pw):
        """-> a token for the cookie; None = wrong; False = another try is being checked.  One at a time and a second for a wrong one: guessing is slow"""
        if not s.one.acquire(blocking=False): return False
        try:
            r = s.read()
            if not r or not hmac.compare_digest(s.hash(pw, r[0]), r[1]): time.sleep(1); return None
            now = time.monotonic(); s.open = {k: v for k, v in s.open.items() if v[0] > now}; t = secrets.token_urlsafe(32); s.open[t] = (now + s.HOURS * 3600, r[1]); return t
        finally: s.one.release()
    def ok(s, cookie):
        try: c = http.cookies.SimpleCookie(cookie or "").get("sky")
        except http.cookies.CookieError: return False
        v = c and s.open.get(c.value); r = v and s.read(); return bool(r and v[0] > time.monotonic() and v[1] == r[1])   # a new password ends every login
def serve(app, port, guard):
    class Q(http.server.BaseHTTPRequestHandler):
        timeout = 20
        def out(s, code, b=b"", kind="application/json", cookie=None):
            s.send_response(code)
            if cookie: s.send_header("Set-Cookie", f"sky={cookie}; HttpOnly; SameSite=Strict; Path=/; Max-Age={guard.HOURS * 3600}")
            s.send_header("Cache-Control", "no-store"); s.send_header("Content-Type", kind); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
        def do_GET(s):
            p = s.path.strip("/")
            if p == "": s.out(200, PAGE.encode(), "text/html; charset=utf-8")
            elif not guard.ok(s.headers.get("Cookie")): s.out(401, json.dumps(dict(text=app.text, ready=guard.read() is not None)).encode())
            elif p == "state": s.out(200, json.dumps(dict(text=app.text, view=app.view, busy=app.busy, ring=app.ring, shots=app.shots)).encode())
            elif p == "names": s.out(200, json.dumps(sorted(app.ob.fixed) + ["Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]).encode())
            elif p.startswith("photo") and app.pic: s.out(200, app.pic, "image/png")
            else: s.out(404)
        def do_POST(s):
            u = urllib.parse.urlparse(s.path); q = dict(urllib.parse.parse_qsl(u.query)); a = q.get("a")
            if s.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"): return s.out(400)
            if u.path == "/login":
                try: n = int(s.headers.get("Content-Length", 0)); pw = s.rfile.read(n).decode() if 0 < n <= 1000 else ""
                except ValueError: return s.out(400)
                t = guard.login(pw); return s.out(204, cookie=t) if t else s.out(429 if t is False else 403)
            if u.path != "/do" or a not in ("start", "look", "goto", "calibrate", "stop", "resume", "nudge"): return s.out(400)
            if a != "stop" and not guard.ok(s.headers.get("Cookie")): return s.out(401)      # Stop is open to everybody
            threading.Thread(target=app.do, args=(a, q.get("n", "")), daemon=True).start(); s.out(202)
        def log_message(s, *a): pass
    return http.server.ThreadingHTTPServer(("", port), Q)
def main(path, what=""):
    c = json.load(open(path)); f = os.path.join(c["folder"], "record.json"); os.makedirs(c["folder"], exist_ok=True); rec = json.load(open(f)) if os.path.exists(f) else {}; guard = Guard(os.path.join(c["folder"], "password.json"))
    if what == "password":
        a = getpass.getpass("New password for the camera page: ")
        if a != getpass.getpass("Once more: "): sys.exit("The two were not the same. Nothing was changed.")
        try: guard.set(a)
        except Trouble as e: sys.exit(f"{str(e)[0].upper()}{str(e)[1:]}. Nothing was changed.")
        return print("Set. Phones that were logged in have to log in again.")
    wire = Wire(c["telescope"], Key(os.path.join(c["folder"], "telescope.key")))
    if what == "telescope":
        a = getpass.getpass("The telescope's settings password, from its label: ").strip()
        try: good = a and a.isascii() and wire.login(a)
        except Trouble: good = False
        if good is None: sys.exit("The telescope did not answer. Switch it on, connect the Pi to its Wi-Fi and try again. Nothing was changed.")
        if not good: sys.exit("The telescope did not accept that password. Nothing was changed.")
        wire.key.set(a); return print("The telescope accepted it. This Pi now logs in by itself.")
    if what: sys.exit(__doc__)
    if not wire.key.read(): print("This Pi cannot log in to the telescope yet: only Stop works. Set it up with: python3 gb16_sky.py", path, "telescope", flush=True)
    if not guard.read(): print("No password is set: only Stop works. Set one with: python3 gb16_sky.py", path, "password", flush=True)
    def save(r):
        with open(f + ".new", "w") as h: json.dump(r, h)
        os.replace(f + ".new", f)
    sky = Sky(Telescope(wire), Camera(c), Bore([c["width"] / 2 + .5, c["height"] / 2 + .5], c["arcsec_per_pixel"], rec.get("bore", ())), rec, save)
    serve(App(sky, Objects()), c.get("port", 8080), guard).serve_forever()
if __name__ == "__main__": main(*sys.argv[1:3])
