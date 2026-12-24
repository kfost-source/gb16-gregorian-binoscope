"""test_stops.py -- the telescope's own code (see host/host.cpp) when something goes wrong in the middle of a sweep.  Needs gcc/g++."""
import ctypes as C, math, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(H, "../../gb16"); D = math.pi / 180
def build(d, flag=""):
    o = []
    for f in "align safety sun trackloop stall misc dew finestage".split(): o.append(os.path.join(d, f + ".o")); subprocess.run(["gcc", "-O1", "-std=c99", "-c", os.path.join(G, f"gb16_{f}.c"), "-o", o[-1]], check=True)
    subprocess.run(["g++", "-O1", "-std=gnu++17", "-w", *flag.split(), "-shared", "-static", "-I", os.path.join(H, "host"), "-I", G, os.path.join(H, "host/host.cpp"), *o, "-o", os.path.join(d, "h.dll")], check=True)
def child(dll, case):
    h = C.CDLL(dll); h.h_init.argtypes = [C.c_int] + [C.c_double] * 5; h.h_fault.argtypes = [C.c_double, C.c_int]; h.h_report.restype = C.c_char_p; h.h_push.argtypes = [C.c_double] * 2; h.h_dead.argtypes = [C.c_int] * 2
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
    if case == "pagestop":                                                            # the page's own stop button, 1 s into a 90 degree slew and during the 2 s warning
        cmd(star(200, 47)); run(5); s0 = st(); cmd("X"); run(1, False); s1 = st(); told = cmd("S"); run(8); far = abs(s1[0] - s0[0]) / D; r1 = far < .1 and abs(st()[0] - s1[0]) < .01 * D and told.startswith("E")
        cmd(star(20, 47)); run(1); s0 = st(); cmd("X"); run(9); return print(int(s0[0] != 100 * D), int(r1), int(abs(st()[0] - s0[0]) < .01 * D))
    if case == "resume":
        h.h_fault(1.0, 0); cmd(star(200, 47)); run(4); h.h_fault(0.0, 0); a = st()[0]; r = [st()[5] >= 1, "motors are off" in cmd("S"), "motors are off" in cmd(star(200, 47))]; h.h_push(a - 5 * D, 45 * D); run(5); a = st()[0]
        h.h_dead(2, 1); r += ["does not answer" in cmd("R"), "motors are off" in cmd("S")]; h.h_dead(2, 0); r += [cmd("R") == "K"]; run(8); r += [abs(st()[0] - a) < .02 * D, not cmd("S").startswith("E")]; s0 = st()[5]; cmd(star(200, 47)); run(60); r += [abs(math.remainder(st()[0] / D - 200, 360)) < 3, st()[5] == s0]
        return print(int(all(r)), r)
    if case in ("deadslew", "deadsweep", "deadtrack"):
        cmd(star(200 if case == "deadslew" else 104, 47)); run(5 if case == "deadslew" else 9)
        if case == "deadsweep": cmd(f"O{round(10 * D * 1e8)},0,1000000"); run(5)
        a = st()[0]; run(.1); v0 = abs(st()[0] - a) / D * 36000; h.h_dead(1, 1); run(.3, False); a = st()[0]; run(5, False); b = st(); d = abs(b[0] - a) / D * 3600; q = cmd("S"); q2 = 0
        if case == "deadtrack": return print(int(b[5] == 0 and 5 < d < 400), f"{d:.0f} arcsec in 5 s", h.h_report().decode())
        cmd(star(200, 47)); run(5, False); quiet = abs(st()[0] - b[0]) < .01 * D; h.h_dead(1, 0); run(1); c = [cmd("S") for _ in range(2)]; cmd(star(160, 47)); run(50); return print(int(v0 > 1000 and d < 20 and "does not answer" in q and quiet and not c[1].startswith("E") and abs(st()[0] / D - 160) < 3), f"{v0:.0f} arcsec/s before, {d:.1f} arcsec in the 5 s after", h.h_report().decode())
    if case == "halt":
        cmd(star(200, 47)); run(5); a = cmd("H"); run(.2); s0 = st()[0]; run(10); s1 = st()[0]; ok1 = abs(s1 - s0) < .01 * D and not cmd("S").startswith("E")
        cmd(star(s1 / D, 47)); run(9); a = st()[0]; run(20); t1 = abs(st()[0] - a) / D * 3600; cmd("H"); run(.2); a = st()[0]; run(20); t2 = abs(st()[0] - a) / D * 3600; return print(int(ok1 and t1 > 100 and t2 < 5), f"tracking {t1:.0f} arcsec in 20 s, after Stop {t2:.1f}")
    if case in ("north", "first", "pushed", "pushfree"):
        blocked = case in ("first", "pushed")
        if case == "north":
            for az in (320, 40, 330): cmd(star(az, 47)); run(80); s0 = st(); print(int(s0[5] == 0 and abs(math.remainder(s0[0] / D - az, 360)) < 3 and not cmd("S").startswith("E")), end="")
            run(20); return print("", st()[7], "loops closed")
        if case != "first": h.h_push((100 + (12 if case == "pushed" else -12)) * D, 45 * D); run(1)
        cmd(star(200, 47)); t = 0
        if blocked: h.h_fault(1.0, 0)
        while not st()[6] and t < 60: run(.1); t += 1
        t = 0
        while st()[6] and not st()[5] and t < 600: run(.1); t += 1
        s = st(); return print(int(s[5] > 0 and t <= 10) if blocked else int(s[5] == 0 and t > 100), f"after {t / 10} s", h.h_report().decode())
    if case == "locked": run(1, False); r = [cmd("S"), cmd("S")]; run(4); return print(int(any(x.startswith("E") for x in r) or a.startswith("E")), h.h_report().decode())
    run(9); s0 = st(); assert not cmd("S").endswith(",1"), "still moving"
    if case == "beep":                                                               # ms of buzzer, and s from the command until the tube moves more than the sky does
        h.h_sounded.restype = C.c_double; h.h_sounded(); r = []
        def off(): return float(cmd("S").split(",")[3]) / 1e8 / D * 60
        def go(x, rate, more=40):
            h.h_sounded(); a = off(); cmd(f"O{round(x / 60 * D * 1e8)},0,{round(rate * D * 1e8)}"); t = 0
            while abs(off() - a) < .4 and t < 60: run(.1); t += 1
            b = h.h_sounded(); run(more); r.append(f"{b:.0f}ms/{t / 10:.1f}s")
        go(300, 1); go(-300, 1); go(-290, 4 / 60, 10); go(-280, 5 / 60, 10)                  # two sweeps, each from rest; two slow moves
        go(-200, 3 / 60, 3); go(300, 1, 3); go(-300, 1, .1); cmd("X"); run(2)                # a sweep out of a slow move; turned round on the way
        cmd(f"O{round(5 * D * 1e8)},0,{round(D * 1e8)}"); run(.5); cmd("X"); run(.3); h.h_sounded(); run(2); r.append(f"{h.h_sounded():.0f}ms after a stop"); return print(*r, sep=", ")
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
        build(d); os.mkdir(d + "/w"); build(d + "/w", "-DWRAPPED=0")
        def go(c, w=""): r = subprocess.run([sys.executable, os.path.abspath(__file__), d + w + "/h.dll", c], capture_output=True, text=True); return r.stdout.strip() or "0 99 9 " + r.stderr[-300:]
        r = go("plain"); w = r.split(); ok("a sweep runs at speed, with no false stop", w[0] == "1" and abs(float(w[1])) > 60 and w[2] == "0.0", r)
        r = go("stopkey"); w = r.split(); ok("the stop key ends a sweep at once and it stays stopped", w[0] == "1" and abs(float(w[1])) < .05, r)
        r = go("beep"); w = [tuple(float(y.rstrip("ms")) for y in x.split("/")) for x in r.split(", ")[:-1]]
        ok("every sweep sounds the buzzer for 2 s before the tube moves; slow moves and turning round on the way do not", len(w) == 7 and all(1900 <= b <= 2100 and t >= 2 for b, t in (w[0], w[1], w[5])) and all(b == 0 and t < 1 for b, t in w[2:5] + w[6:]), r); ok("a stop during the warning ends the sound", r.endswith(", 0ms after a stop"), "")
        r = go("pagestop"); ok("the stop command that ends a page's movement also ends a slew, and one still waiting for its warning", r == "1 1 1", r)
        r = go("blocked"); w = r.split(); ok("a blocked axis switches the motors off", w[0] == "1" and float(w[2]) > 0 and "obstruction" in r, r)
        r = go("silent"); w = r.split(); ok("a phone that goes silent stops it", w[0] == "1" and abs(float(w[1])) < 1, r)
        r = go("locked"); ok("with the altitude lock not released the go-to is refused, and the page is told", r.startswith("1"), r)
        r = go("sun"); ok("a go-to to the Sun and a sweep towards it are refused, one beside it is not", r == "1 1 1 1", r)
        r = go("zero"); w = r.split(); ok("sweeping through north does not stop it, encoder reading 0-360", w[0] == "1" and abs(float(w[1])) > 60 and w[2] == "0.0", r)
        r = go("zero", "/w"); w = r.split(); ok("the same with a continuous encoder reading", w[0] == "1" and abs(float(w[1])) > 60 and w[2] == "0.0", r)
        for c, n in (("resume", "after an obstruction go-tos are refused until Resume; it moves nothing, and is refused while an encoder is silent"), ("deadslew", "an encoder that falls silent in a go-to stops it within 0.3 s, and new go-tos are refused until it answers"), ("deadsweep", "the same in a sweep"), ("deadtrack", "tracking goes on without an encoder"), ("halt", "the Stop button's command ends go-to and tracking"), ("north", "a full-speed go-to through north and back does not stop"), ("first", "a blocked first go-to after power-up is stopped within 1 s"), ("pushed", "after a push by hand forwards, a blocked go-to is stopped within 1 s"), ("pushfree", "after a push by hand, a free go-to is not stopped")): r = go(c); ok(n, r.startswith("1"), r)
    print("RESULT", "FAIL" if bad else "all pass"); sys.exit(bad != 0)
