"""test_login.py -- the telescope's login (../gb16/gb16_login*) and the camera computer's (../sky_camera/gb16_sky.py), one against the other over HTTP on
this PC.  The telescope's side is its own code, compiled with g++ against a stand-in for the ESP32's web server (login_host/), with the simulated mount of
the camera's test behind it.  Passwords are made up anew for every run.  Not tested here: the real web server, ESP32 and Raspberry Pi.
    python test_login.py          the checks
    python test_login.py serve    the telescope's web pages at http://127.0.0.1:8792, to look at; prints its one-time password"""
import ctypes as C, http.server, json, math, os, secrets, shutil, stat, subprocess, sys, tempfile, threading, time, urllib.error, urllib.parse, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(H, "../gb16"); sys.path.insert(0, os.path.join(H, "../sky_camera/tests"))
import test_sky as TS, gb16_sky as Q, pointing as P
from pointing import D, AM, TAU
new = lambda: "".join(secrets.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(12))
def build(d, *defs):
    o = []
    for f in ("login", "misc") + (("evlog", "msg") if defs else ()): o.append(os.path.join(d, f"w_{f}.o")); subprocess.run(["gcc", "-O1", "-std=c99", "-Wall", "-Wextra", "-c", os.path.join(G, f"gb16_{f}.c"), "-o", o[-1]], check=True)
    subprocess.run(["g++", "-O1", "-std=gnu++17", "-Wall", "-shared", "-static", *defs, "-I", os.path.join(H, "login_host"), "-I", G, "-I", os.path.join(H, "../star_align/out"), os.path.join(H, "login_host/host.cpp"), *o, "-o", os.path.join(d, "web.dll")], check=True)
class Web:
    """the ESP32: its web pages, and the wire to the mount"""
    CB = C.CFUNCTYPE(C.c_int, C.c_char_p, C.POINTER(C.c_char))
    def __init__(s, d, pw, mount=None, early=0, port=0, line=None, flash=None, why=1):
        f = tempfile.mktemp(".dll", dir=d); shutil.copy(os.path.join(d, "web.dll"), f); s.h = C.CDLL(f); s.h.h_time.argtypes = [C.c_double]; s.mount = mount; s.log = []; s.t = None; s.lock = threading.Lock(); s.before = lambda path: None
        def onstep(c, o):
            c = c.decode(); own = c.startswith(":XA") or not line; r = None if own else line(c[1:-1]); c = c[3:-1]; s.log.append(c) if own else 0; r = r if not own else s.mount(c) if s.mount else "1,2,3,0,0,0" if c[:1] in ("S", "T", "O", "X") else "K"
            if r is None: return 0
            b = r.encode() + b"\0"; C.memmove(o, b, len(b)); return 1
        if flash is not None: s.h.h_flash(flash, why)
        s.cb = s.CB(onstep); s.up = s.h.h_boot(pw.encode() if pw is not None else None, s.cb, early)
        class R(http.server.BaseHTTPRequestHandler):
            def go(q, m):
                u = urllib.parse.urlparse(q.path); body = q.rfile.read(int(q.headers.get("Content-Length") or 0)).decode("latin1"); form = "form-urlencoded" in q.headers.get("Content-Type", ""); s.before(u.path)
                a = urllib.parse.parse_qsl(u.query + ("&" + body if form and body else ""), keep_blank_values=True); 
                if body and not form: a = [("plain", body)]
                hd, b, n = C.create_string_buffer(9000), C.create_string_buffer(300000), C.c_int()
                with s.lock:
                    s.h.h_time(s.t if s.t is not None else time.monotonic() * 1000)
                    k = s.h.h_request(m, u.path.encode(), "".join(f"{x}\t{y}\n" for x, y in a).encode(), int(bool(body) and not form), "".join(f"{x}\t{y}\n" for x, y in q.headers.items()).encode("latin1"), int(q.headers.get("X-Test-Address", 7)), hd, b, C.byref(n))
                q.send_response(k); [q.send_header(*l.split("\t")) for l in hd.value.decode().splitlines()]; q.send_header("Content-Length", str(n.value)); q.end_headers(); q.wfile.write(b.raw[:n.value])
            def do_GET(q): q.go(0)
            def do_POST(q): q.go(1)
            def do_PUT(q): q.go(2)
            def log_message(q, *a): pass
        s.srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), R); s.url = f"http://127.0.0.1:{s.srv.server_port}"; threading.Thread(target=s.srv.serve_forever, args=(0.02,), daemon=True).start()
    def ask(s, path, pw=None, cookie=None, data=None, **h):
        if pw is not None: h["X-GB16-Password"] = pw; data = data or b""
        if cookie: h["Cookie"] = cookie
        try:
            with urllib.request.urlopen(urllib.request.Request(s.url + path, data=data, headers=h), timeout=10) as r: return r.status, r.read().decode("latin1"), r.headers
        except urllib.error.HTTPError as e: return e.code, e.read().decode("latin1"), e.headers
    def enter(s, pw, **h): r = s.ask("/login", pw, **h); return r[0], (r[2].get("Set-Cookie") or "").split(";")[0]
bad = 0
def ok(n, c, x=""):
    global bad; bad += not c; print("PASS" if c else "FAIL", n, f"  [{x}]" if x != "" else "", flush=True)
def checks(d):
    pw = new(); w = Web(d, pw); say = lambda: list(w.log)
    PAGES = ["/", "/index.htm", "/mount.htm", "/mount.htm?goto=go", "/mount-ajax-get.txt?goto=go", "/net.htm", "/gb16/align/record", "/gb16/align?c=S", "/gb16/align?c=R", "/gb16/align?c=T1,2", "/gb16/align?c=H1", "/gb16/align?c=h", "/gb16/align", "/gb16/align/?c=H", "/mount.htm/", "//mount.htm", "/MOUNT.HTM", "/%6dount.htm", "/nothing", "/logout", "/gb16/align?c=T1,2&c=H"]
    r = [w.ask(p)[0] for p in PAGES]; ok("without the login no page answers, no command passes", w.up and set(r) == {403} and not w.log and w.h.h_moved() == 0, f"{len(r)} addresses")
    r = w.ask("/mount.htm"); ok("a page asks for the password and has a Stop button; the password is not in it", "Log in" in r[1] and "Stop" in r[1] and pw not in r[1])
    ok("the star page opens, its record does not", w.ask("/align")[0] == 200 and w.ask("/gb16/align/record")[0] == 403 and w.ask("/gb16/align/record", data=b'{"v":1}')[0] == 403)
    ok("Stop works without the login", w.ask("/gb16/align?c=H")[:2] == (200, "K") and say() == ["H"])
    n = len(w.log); r = w.ask("/gb16/align?c=H&c=T1,2"); ok("a second command cannot ride on Stop", say()[n:] == ["H"], r[0])
    A = {"X-Test-Address": "8"}
    ok("empty, wrong, nearly right and longer passwords fail", [w.enter(p, **{"X-Test-Address": str(20 + i)})[0] for i, p in enumerate(["", "password", pw[:-1], pw + "A", pw.lower(), pw[:-1] + "0"])] == [403] * 6)
    a = w.enter("WRONG", **A)[0]; b = w.enter(pw, **A)[0]; c = w.enter(pw, **{"X-Test-Address": "9"})[0]; ok("after a wrong try this phone waits a second, others do not", (a, b, c) == (403, 429, 200))
    time.sleep(1.1); ok("then it can log in", w.enter(pw, **A)[0] == 200)
    ok("Stop works during the wait", w.enter("WRONG", **A)[0] == 403 and w.ask("/gb16/align?c=H", **A)[0] == 200)
    k, ck = w.enter(pw); full = w.ask("/login", pw)[2]["Set-Cookie"]; ok("the login lives in a cookie that scripts and other sites cannot use", k == 200 and all(x in full for x in ("HttpOnly", "SameSite=Strict", "Path=/", "Max-Age=43200")) and pw not in full)
    ok("logged in: pages and commands work", [w.ask(p, cookie=ck)[0] for p in ("/", "/mount.htm", "/net.htm", "/gb16/align?c=S")] == [200] * 4 and w.ask("/gb16/align/record", cookie=ck, data=b'{"v":1}', **{"Content-Type": "text/plain"})[0] == 200 and w.ask("/gb16/align/record", cookie=ck)[1] == '{"v":1}')
    t = ck.split("=")[1]; ok("the token is found among other cookies; changed ones fail", w.ask("/", cookie=f"a=1; {ck}; b=2")[0] == 200 and w.ask("/", cookie=f"gb16login=old; {ck}")[0] == 200 and
        {w.ask("/", cookie=x)[0] for x in (f"xgb16login={t}", f"gb16login={t[:-1]}", f"gb16login={t}0", f"gb16login={t[::-1]}", "gb16login=", "gb16login", f"a=gb16login={t}", "gb16login=" + "0" * 32, ";" * 500)} == {403})
    ok("the password in the address or in the body does not log in", {w.ask("/login?p=" + pw, data=b"")[0], w.ask("/login", data=("p=" + pw).encode())[0]} <= {403, 429} and w.ask("/login?p=" + pw)[2].get("Set-Cookie") is None)
    n = w.h.h_moved(); w.ask("/gb16/align?c=T1,2", cookie=ck); m = len(w.log); r = w.ask("/gb16/align", data=b"x", **{"Content-Type": "text/plain"})[0]; ok("fields left over from the last user give nothing", r == 403 and len(w.log) == m and w.h.h_moved() == n)
    w.ask("/logout", cookie=ck); ok("logging out ends it", w.ask("/", cookie=ck)[0] == 403)
    # time, by a clock set by hand
    w.t = 1e12; k, c1 = w.enter(pw); w.t += 12 * 36e5 - 1; a = w.ask("/", cookie=c1)[0]; w.t += 1; b = w.ask("/", cookie=c1)[0]; w.t += 2.0 ** 32 - 6e6; ok("a login lasts 12 hours and does not come back after 50 days", (a, b, w.ask("/", cookie=c1)[0]) == (200, 403, 403))
    cs = []
    for i in range(9): w.t += 1; cs.append(w.enter(pw)[1])
    ok("a ninth browser logs out the first only", [w.ask("/", cookie=c)[0] for c in cs] == [403] + [200] * 8 and len(set(cs)) == 9)
    # units without a proper password
    for what, p in (("no factory record", None), ("the maker's default password", "password"), ("an empty password", ""), ("a short password", "ABC")):
        v = Web(d, p); r = [v.enter(x, **{"X-Test-Address": str(i)})[0] for i, x in enumerate(["", "password", p or ""])]; ok(f"{what}: nobody can log in, Stop still works", not v.up and r == [403] * 3 and v.ask("/gb16/align?c=H")[0] == 200); v.srv.shutdown()
    v = Web(d, pw, early=1); ok("started in the wrong order it lets nobody in, rather than everybody", v.enter(pw)[0] == 403 and v.ask("/mount.htm")[0] == 403); v.srv.shutdown(); w.srv.shutdown()

    # ---- the camera computer
    pw = new(); W = TS.World(os.path.join(d, "h.dll"), 3); w = Web(d, pw, W.wire); f = os.path.join(d, "telescope.key"); key = Q.Key(f); wire = Q.Wire(w.url, key); tel = Q.Telescope(wire, W.sleep)
    def why(g):
        try: g(); return ""
        except Q.Trouble as e: return str(e)
    n = len(w.log); r = why(tel.state); ok("without the telescope's password the camera says what to do, and nothing passes", "gb16_sky.py config.json telescope" in r and len(w.log) == n, r)
    tel.halt(); ok("Stop works all the same", "H" in w.log[n:]); tel.halted = False
    key.set(new()); r = why(tel.state); ok("a wrong stored password: it says so and does not keep trying", "refused" in r, r)
    time.sleep(1.1); key.set(pw); r = tel.state(); ok("with the right one it logs in by itself, without a restart", len(r) == 6)
    if os.name != "nt": ok("only this user can read the file", stat.S_IMODE(os.stat(f).st_mode) == 0o600)
    # a whole evening over HTTP
    sky = Q.Sky(tel, W, Q.Bore([TS.W / 2 + .5, TS.HH / 2 + .5], TS.PX)); (ra, dec), ms = W.centre(sky, 45 * D); sky.calibrate(*P.j2000(ra, dec, P.jd_of(ms))); places = sky.start(); v = W.st(); ms = (v[4] - 2440587.5) * 864e5
    ra, dec = P.from_altaz(1.0, 50 * D, ms, W.real); sky.goto(ra, dec); e = W.miss(ra, dec) / AM; ok("calibration, start and a go-to through the login", e < 3, f"{e:.2f}' from the middle, {len(w.log)} commands")
    logins = []; w.before = lambda p: logins.append(p) if p == "/login" else None; old = wire.token
    w2 = Web(d, pw, W.wire); wire.base = w2.url; w2.before = w.before; v = W.st(); ms = (v[4] - 2440587.5) * 864e5; ra, dec = P.from_altaz(2.0, 40 * D, ms, W.real); sky.goto(ra, dec); e = W.miss(ra, dec) / AM
    ok("the telescope's web side was restarted: the camera logs in again once and goes on", e < 3 and logins == ["/login"] and wire.token != old, f"{e:.2f}'")
    # Stop while the camera is logging in: the go-to that asked for the login must not go out afterwards
    w3 = Web(d, pw, W.wire); wire.base = w3.url; took = []
    def slow(p):
        if p == "/login":
            t = time.time(); th = threading.Thread(target=tel.halt); th.start(); time.sleep(1); took.append(any(c == "H" for c in w3.log))
    w3.before = slow; r = why(lambda: tel.track(ra + .5, dec)); time.sleep(.5); ok("Stop during the login gets through first, and the go-to is not sent afterwards", took == [True] and r == "stopped" and not any(c[0] == "T" for c in w3.log), r); tel.halted = False
    # several threads: one login
    w4 = Web(d, pw); wire4 = Q.Wire(w4.url, key); n4 = []; w4.before = lambda p: n4.append(p) if p == "/login" else None; tt = [threading.Thread(target=lambda: Q.Telescope(wire4).cmd("S")) for _ in range(6)]; [x.start() for x in tt]; [x.join() for x in tt]; ok("six requests at once make one login", n4 == ["/login"] and w4.log.count("S") == 6, len(n4))
    # an answer that sends the camera elsewhere
    got = []
    class Else(http.server.BaseHTTPRequestHandler):
        def do_GET(s): got.append(dict(s.headers)); s.send_response(403); s.end_headers()
        do_POST = do_GET
        def log_message(s, *a): pass
    class Sends(Else):
        def do_GET(s): s.send_response(302 if s.path == "/login" else 403); s.send_header("Location", f"http://127.0.0.1:{x1.server_port}/login"); s.send_header("Content-Length", "0"); s.end_headers()
        do_POST = do_GET
    x1, x2 = (http.server.ThreadingHTTPServer(("127.0.0.1", 0), k) for k in (Else, Sends)); [threading.Thread(target=x.serve_forever, daemon=True).start() for x in (x1, x2)]
    r = why(lambda: Q.Telescope(Q.Wire(f"http://127.0.0.1:{x2.server_port}", key), lambda t: None).cmd("S")); ok("the password does not follow a redirection", not got and "302" in r, r)
    r = why(lambda: Q.Telescope(Q.Wire("http://127.0.0.1:9", key), lambda t: None).cmd("S")) if os.name != "nt" else "the telescope does not answer"; ok("no telescope: it says so", "does not answer" in r)
    # the command that stores the password
    cfg = os.path.join(d, "c.json"); fold = os.path.join(d, "sky"); c = dict(json.load(open(os.path.join(H, "../sky_camera/config.example.json"))), telescope=w4.url, folder=fold); json.dump(c, open(cfg, "w")); typed = [None]; Q.getpass.getpass = lambda *a: typed[0]
    def cmd(p, **k):
        typed[0] = p; json.dump(dict(c, **k), open(cfg, "w"))
        try: Q.main(cfg, "telescope"); return "ok"
        except SystemExit as e: return str(e)
    kf = os.path.join(fold, "telescope.key"); r = [cmd("WRONGWRONG12")]; time.sleep(1.1); r += [cmd("")]; there = os.path.exists(kf); r += [cmd("é" * 12)]; ok("the set-up command refuses a wrong password and stores nothing", all("did not accept" in x for x in r) and not there and not os.path.exists(kf), r[0])
    r = cmd(pw); ok("it stores the right one", r == "ok" and open(kf).read().strip() == pw); dead = Web(d, pw); dead.srv.shutdown(); dead.srv.server_close()
    r = cmd(new(), telescope=dead.url); ok("with the telescope off it changes nothing", "did not answer" in r and open(kf).read().strip() == pw)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8"); d = tempfile.mkdtemp(); build(d)
    if sys.argv[1:] == ["serve"]: p = new(); Web(d, p, port=8792); print("password", p, flush=True); threading.Event().wait()
    TS.build(d); checks(d); print("RESULT", f"{bad} failed" if bad else "all pass"); sys.stdout.flush(); os._exit(bad != 0)
