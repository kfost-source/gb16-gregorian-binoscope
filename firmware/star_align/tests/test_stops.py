"""test_stops.py -- the telescope's own code (see host/host.cpp) when something goes wrong in the middle of a sweep.  Needs gcc/g++."""
import ctypes as C, math, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(H, "../../gb16"); D = math.pi / 180
def build(d, flag=""):
    o = []
    for f in "align safety sun trackloop stall misc dew finestage".split(): o.append(os.path.join(d, f + ".o")); subprocess.run(["gcc", "-O1", "-std=c99", "-c", os.path.join(G, f"gb16_{f}.c"), "-o", o[-1]], check=True)
    subprocess.run(["g++", "-O1", "-std=gnu++17", "-w", *flag.split(), "-shared", "-static", "-I", os.path.join(H, "host"), "-I", G, os.path.join(H, "host/host.cpp"), *o, "-o", os.path.join(d, "h.dll")], check=True)
def child(dll, case):
    h = C.CDLL(dll); h.h_init.argtypes = [C.c_int] + [C.c_double] * 5; h.h_fault.argtypes = [C.c_double, C.c_int]; h.h_report.restype = C.c_char_p; h.h_push.argtypes = [C.c_double] * 2
    def cmd(c): o = C.create_string_buffer(120); h.h_frame((":XA" + c + "#").encode(), o); return o.value.decode()
    def st(): v = (C.c_double * 8)(); h.h_state(v); return v
    def run(s, talk=True):
        for _ in range(int(s * 10)):
            h.h_run(100)
            if talk: cmd("S")
    noon = case == "sun"; jd = 2461213.30 if noon else 2461213.85                   # 40 N, 105 W: local midday in June, or night
    h.h_init(1, jd, 40.0, -105.0, (-3.0 if case == "zero" else 100.0) % 360 * D, 45 * D)
    cmd("P0,0,0,0,0,0"); cmd("P5,0,0,0,0,0"); cmd("P10,0,0,0,0"); run(1)
    def star(az, alt):                                                                # the place that stands there now
        t = (jd - 2451545) / 36525; lst = (280.46061837 + 360.98564736629 * (st()[4] - 2451545) - 105) * D; la = 40 * D; az *= D; alt *= D
        de = math.asin(math.sin(la) * math.sin(alt) + math.cos(la) * math.cos(alt) * math.cos(az)); ha = math.atan2(-math.sin(az) * math.cos(alt) * math.cos(la), math.sin(alt) - math.sin(la) * math.sin(de))
        return f"T{round((lst - ha) % (2 * math.pi) * 1e8)},{round(de * 1e8)}"
    if case == "locked": h.h_fault(0.0, 1); run(1)
    if case == "sun":
        import re; sun = [None]
        # the Sun then: found by asking for go-tos until one is refused is slow; low-precision formula instead
        n = st()[4] - 2451545; g = (357.528 + .9856003 * n) * D; l = (280.46 + .9856474 * n + 1.915 * math.sin(g)) * D; e = 23.44 * D; ra = math.atan2(math.cos(e) * math.sin(l), math.cos(l)); de = math.asin(math.sin(e) * math.sin(l))
        th = (280.46061837 + 360.98564736629 * n - 105) * D - ra; la = 40 * D; alt = math.asin(math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(th)); az = math.atan2(-math.cos(de) * math.sin(th), math.sin(de) * math.cos(la) - math.cos(de) * math.cos(th) * math.sin(la))
        a = cmd(star(az / D, alt / D)); run(1); a = cmd("S") if not a.startswith("E") else a; r1 = a + h.h_report().decode()
        off = 24 / math.cos(alt); h.h_push(az - off * D, alt); cmd(star(az / D - off, alt / D)); run(8); a = cmd("S"); before = st()[0]
        b = cmd(f"O{round(14 * D * 1e8)},0,3000000"); run(4); return print(int("refused" in r1 or "Sun" in r1), int(b.startswith("E") and "Sun" in b), int(abs(st()[0] - before) < .1 * D), int(not a.startswith("E")))
    a = cmd(star(1.5 if case == "zero" else 104, 47))
    if case == "locked": run(1, False); r = [cmd("S"), cmd("S")]; run(4); return print(int(any(x.startswith("E") for x in r) or a.startswith("E")), h.h_report().decode())
    run(9); s0 = st(); assert not cmd("S").endswith(",1"), "still moving"
    cmd(f"O{round((-10 if case == 'zero' else 10) * D * 1e8)},0,1000000"); run(5); s1 = st(); moving = abs(s1[2]) > 1000 / 3600 * D
    if case == "stopkey": h.h_stop()
    if case == "blocked": h.h_fault(1.0, 0)
    run(1.5); s2 = st(); run(3 if case != "silent" else 0, True)
    if case == "silent": run(9, False); s2 = st(); run(3, False)
    s3 = st(); print(int(moving), f"{(s3[0] - s2[0]) / D * 60:.2f}", s3[5], h.h_report().decode() or "-", cmd("S"))
if __name__ == "__main__":
    if len(sys.argv) > 2: child(sys.argv[1], sys.argv[2]); sys.exit()
    bad = 0
    def ok(n, c, x=""): global bad; bad += not c; print("PASS " if c else "FAIL ", n, f"  [{x}]")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        build(d); os.mkdir(d + "/w"); build(d + "/w", "-DWRAPPED=1")
        def go(c, w=""): r = subprocess.run([sys.executable, os.path.abspath(__file__), d + w + "/h.dll", c], capture_output=True, text=True); return r.stdout.strip() or "0 99 9 " + r.stderr[-300:]
        r = go("plain"); w = r.split(); ok("a sweep runs at speed, with no false stop", w[0] == "1" and abs(float(w[1])) > 60 and w[2] == "0.0", r)
        r = go("stopkey"); w = r.split(); ok("the stop key ends a sweep at once and it stays stopped", w[0] == "1" and abs(float(w[1])) < .01, r)
        r = go("blocked"); w = r.split(); ok("a blocked axis switches the motors off", w[0] == "1" and float(w[2]) > 0 and "obstruction" in r, r)
        r = go("silent"); w = r.split(); ok("a phone that goes silent stops it", w[0] == "1" and abs(float(w[1])) < 1, r)
        r = go("locked"); ok("with the altitude lock not released the go-to is refused, and the page is told", r.startswith("1"), r)
        r = go("sun"); ok("a go-to to the Sun and a sweep towards it are refused, one beside it is not", r == "1 1 1 1", r)
        r = go("zero"); w = r.split(); ok("sweeping through azimuth zero does not stop it, with a continuous encoder angle", w[0] == "1" and w[2] == "0.0", r)
        r = go("zero", "/w"); w = r.split(); ok("known fault shown: with the encoder's own 0-360 reading the motors are cut there", float(w[2]) > 0, r)
    print("RESULT", "FAIL" if bad else "all pass"); sys.exit(bad != 0)
