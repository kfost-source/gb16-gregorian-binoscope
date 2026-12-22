"""test_chain.py [seed ...] -- the finished page against the telescope's own code, connected as on the telescope.

page (headless Chrome, HttpMount) -> HTTP on this PC with delays and lost packets -> the checks of gb16_align_sws_glue.cpp ->
OnStepX's frame rules (79 characters, no spaces) -> gb16_align_onstepx_glue.cpp, gb16_onstepx_glue.cpp and gb16_align.c, compiled here
with g++ -> a simulated mount with hidden errors.  "buttons" instead of seeds tests Stop and Resume.  A robot plays the observer.  Night 1 is a first alignment; night 2 the telescope is
switched on again, unmoved.  Four seeds at a time.  Needs gcc/g++ (GPL) and Chrome or Chromium."""
import ctypes as C, http.server, json, math, os, random, shutil, subprocess, sys, tempfile, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); B = os.environ.get("BROWSER_EXE", r"C:\Program Files\Google\Chrome\Application\chrome.exe"); G = os.path.join(H, "../../gb16"); D = math.pi / 180; AS = D / 3600
W = tempfile.mkdtemp(prefix="sa_chain_"); LIMIT = float(os.environ.get("LIMIT_S", "100"))
objs = []
for f in "align safety sun trackloop stall misc dew finestage".split():
    objs.append(os.path.join(W, f + ".o")); subprocess.run(["gcc", "-O1", "-std=c99", "-c", os.path.join(G, f"gb16_{f}.c"), "-o", objs[-1]], check=True)
subprocess.run(["g++", "-O1", "-std=gnu++17", "-w", "-shared", "-static", "-I", os.path.join(H, "host"), "-I", G, os.path.join(H, "host/host.cpp"), *objs, "-o", os.path.join(W, "host.dll")], check=True)
clock, robot = open(os.path.join(H, "robot.js"), encoding="utf-8").read().split("//SPLIT")
chain = open(os.path.join(H, "robot_chain.js"), encoding="utf-8").read().split("//SPLIT")
src = open(os.path.join(H, "../out/star_align.html"), encoding="utf-8").read(); key = "!/claude|localhost|127\\.0\\.0\\.1/.test(location.hostname)"; assert src.count(key) == 1
page = src.replace(key, "true").replace("<head>", "<head><script>" + clock + chain[0] + "</script>", 1).replace("</body>", "<script>" + chain[1] + "</script></body>").encode()
SITES = [(40, -105), (52, 5), (-34, 151), (35, 139)]

class Telescope:
    def __init__(self, seed):
        dll = os.path.join(W, f"host{seed}.dll"); shutil.copy(os.path.join(W, "host.dll"), dll); self.h = h = C.CDLL(dll); r = self.r = random.Random(seed)
        h.h_fault.argtypes = [C.c_double, C.c_int]; h.h_init.argtypes = [C.c_int] + [C.c_double] * 5; h.h_push.argtypes = [C.c_double] * 2; h.h_report.restype = C.c_void_p; h.h_restart.argtypes = [C.c_double]; h.h_frame.argtypes = [C.c_char_p, C.c_char_p]
        lat, lon = SITES[seed % 4]; self.site = [lat, lon]; g = lambda s: r.gauss(0, s) * AS
        self.truth = [r.uniform(-3.1, 3.1), g(600), g(500), g(500), g(60), g(90), g(30)] + [0] * 7
        # near local midnight; the season follows the seed
        ms = 1798761600000 + seed * 37 % 360 * 864e5 + ((24 - lon / 15) % 24 + r.uniform(-1.5, 1.5)) * 36e5
        h.h_init(seed, ms / 864e5 + 2440587.5, lat, lon, r.uniform(0, 6), 45 * D); self.t = 0; self.rec = b""; self.n = self.lost = self.longest = self.worst = 0; self.lock = threading.Lock(); self.visit = 1; self.special = ""
        self.ph = (C.c_double * 6)(); h.h_phase(self.ph)
    def go(self, t):
        d = int(t - self.t); d -= d % 5
        if d > 0: self.h.h_run(min(d, 600000)); self.t += d
    def frame(self, c):
        o = C.create_string_buffer(120); f = (":XA" + c + "#").encode(); self.longest = max(self.longest, len(f)); k = self.h.h_frame(f, o)
        self.worst = max(self.worst, len(o.value)); return o.value.decode() if k == 1 else None
    def state(self): v = (C.c_double * 8)(); self.h.h_state(v); return dict(c=[v[0], v[1]], r=[v[2], v[3]], ms=(v[4] - 2440587.5) * 864e5, t=self.t, stops=v[5])
T = {}
class Q(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def out(self, code, b=b"", x=None):
        self.send_response(code); self.send_header("Content-Length", str(len(b))); self.send_header("Content-Type", "text/html; charset=utf-8")
        if x: self.send_header("X-Truth", json.dumps(x))
        self.end_headers(); self.wfile.write(b)
    def both(self, body=None):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query, keep_blank_values=True)); p = u.path.strip("/").split("/"); m = T.get(int(p[0])) if p[0].isdigit() else None
        if not m: return self.out(404)
        with m.lock:
            if "t" in q: m.go(float(q["t"]))
            w = "/".join(p[1:])
            if w == "": m.t = 0; return self.out(200, page)
            if w == "setup": return self.out(200, json.dumps(dict(truth=m.truth, ph=list(m.ph), visit=m.visit, special=m.special, state=m.state(), site=m.site)).encode())
            if w == "truth": return self.out(200, b"", m.state())
            if w == "fault": m.h.h_fault(float(q["slip"]), 0); return self.out(200, b"", m.state())
            if w == "push": m.h.h_push(float(q["a"]), float(q["e"])); return self.out(200, b"", m.state())
            if w == "done": m.result = json.loads(body); return self.out(204)
            if w == "gb16/align/record":
                if body is not None:
                    if not 0 < len(body) < 6000 or body[:1] != b"{": return self.out(507)
                    m.rec = body; return self.out(200, b"", m.state())
                return self.out(200, m.rec, m.state())
            if w == "gb16/align":
                m.n += 1; c = q.get("c", "")
                if not 0 < len(c) <= 72 or any(k in c for k in " #:"): return self.out(400)
                if m.special.startswith("not logged in") and c != "H": return self.out(403, b"", m.state())
                k = m.r.random()                                                    # 1 % lost on the way there, 1 % on the way back
                if k < .01: m.lost += 1; return self.out(504, b"", m.state())
                a = m.frame(c)
                if a is None or k < .02: m.lost += 1; return self.out(504, b"", m.state())
                return self.out(200, a.encode(), m.state())
        self.out(404)
    def do_GET(self): self.both()
    def do_POST(self): self.both(self.rfile.read(int(self.headers["Content-Length"])))
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Q); srv.daemon_threads = True; srv.handle_error = lambda *a: None; threading.Thread(target=srv.serve_forever, daemon=True).start()
def visit(m, seed):
    m.result = None; d = tempfile.mkdtemp(prefix="sa_"); t0 = time.time()
    p = subprocess.Popen([B, "--headless", "--disable-gpu", "--no-first-run", "--window-size=420,900", "--remote-debugging-port=0", "--user-data-dir=" + d, f"http://127.0.0.1:{srv.server_port}/{seed}/#{seed}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    while m.result is None and time.time() - t0 < LIMIT: time.sleep(.05)
    p.terminate(); p.wait(); shutil.rmtree(d, ignore_errors=True); return m.result or {"error": f"no result in {LIMIT:.0f} s"}
def run(seed):
    m = T[seed] = Telescope(seed); a = visit(m, seed); b = {}
    if not a.get("error"): m.h.h_restart(.97); m.visit = 2; b = visit(m, seed)
    ok = not a.get("error") and not b.get("error") and a["p95"] < 1.0 and b["p95"] < 1.0 and len(b["stars"]) == 1 and m.longest <= 79 and m.worst <= 78
    f = lambda r: r.get("error") or f"{len(r['stars'])} stars in {r['min']:.0f} min, screen {r['says']:.2f}', true 95 % {r['p95']:.2f}', a go-to landed {r['landed']:.2f}' off"
    return f"{'PASS' if ok else 'FAIL'} seed {seed}: night 1: {f(a)}; night 2: {f(b) if b else '-'}; stops {m.state()['stops']:.0f} {C.string_at(m.h.h_report()).decode()!r}; {m.n} commands, {m.lost} lost, longest {m.longest}, longest answer {m.worst}" + ("" if ok else "\n   " + " | ".join(a.get("log", [])[-12:]) + " || " + " | ".join(b.get("log", [])[-8:]) + "\n   edges " + str(a.get("edges")) + str(a.get("st")))
def special(a):                                                            # the Stop button, and Resume after an obstruction, on the real page
    seed, what = a; m = T[seed] = Telescope(seed); m.special = what; r = visit(m, seed); return f"{'PASS' if r.get('ok') else 'FAIL'} {what}, seed {seed}: {r.get('said') or r.get('error')}"
sys.stdout.reconfigure(encoding="utf8")
if sys.argv[1:] == ["buttons"]:
    with ThreadPoolExecutor(4) as ex: out = list(ex.map(special, [(1, "stop in a go-to"), (2, "stop in a sweep"), (3, "stop in an edge run"), (4, "resume"), (5, "stop in a go-to"), (6, "stop in a sweep"), (7, "stop in an edge run"), (8, "resume"), (9, "not logged in"), (10, "not logged in")]))
    print("\n".join(out)); n = sum(o.startswith("PASS") for o in out); print(f"RESULT {n} of {len(out)}"); sys.stdout.flush(); os._exit(n != len(out))
with ThreadPoolExecutor(4) as ex: out = list(ex.map(run, map(int, sys.argv[1:] or range(1, 9))))
print("\n".join(out)); n = sum(o.startswith("PASS") for o in out); print(f"RESULT {n} of {len(out)}"); sys.stdout.flush(); os._exit(n != len(out))
