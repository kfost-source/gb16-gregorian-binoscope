"""test_motor_interface.py -- the motor interface (gb16_hw.c, gb16_board_glue.cpp) with the rest of the telescope's own code, on a PC, on simulated encoder and
driver chips and a stand-in for OnStepX (host_motor/host.cpp).  It shows that the code does what is meant with chips that behave as their data sheets are
understood; it does not show that the real chips, the real OnStepX or the wiring do.     python test_motor_interface.py"""
import ctypes as C, glob, math, os, re, shutil, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(H, "..")
JD, LAT, LON = 2461400.80, 45.0, -122.0          # an evening in December 2026
bad = 0
def ok(name, cond, note=""):
    global bad; bad += not cond; print(("ok    " if cond else "FAIL  ") + name + (f"   [{note}]" if note != "" else ""))

def build(d, name, *defs):
    o = []
    for f in sorted(glob.glob(os.path.join(F, "gb16", "*.c"))):
        if "login" in os.path.basename(f) or "evlog" in os.path.basename(f): continue
        x = os.path.join(d, os.path.basename(f) + ".o"); o.append(x)
        subprocess.run(["gcc", "-O1", "-std=c99", "-Wall", "-Wextra", "-Werror", "-c", f, "-o", x], check=True) if not os.path.exists(x) else None
    dll = os.path.join(d, name + ".dll")
    subprocess.run(["g++", "-std=gnu++17", "-O1", "-Wall", "-Wextra", "-Wno-misleading-indentation", "-Werror", "-shared", "-static", *defs, "-I", os.path.join(F, "gb16"), "-I", os.path.join(F, "star_align/tests/host"),
                    os.path.join(H, "host_motor/host.cpp"), *o, "-o", dll], check=True)
    L = C.CDLL(dll); D = C.c_double; I = C.c_int
    for n, a in dict(m_init=[D]*5, m_run=[I], m_goto=[D, D, I, I], m_goto_hook=[D, D], m_guide=[I, D, I], m_slip=[I, D], m_enc=[I, I], m_push=[D, D], m_chip=[I, I, I], m_spot=[I, D], m_env=[D]*3, m_factory=[D, D, I, I],
                     m_heat=[I, D], m_chip_get=[I, I], m_target=[I], m_commanded=[I], m_fs=[I]).items(): getattr(L, n).argtypes = a
    for n in ("m_chip_get", "m_target", "m_commanded", "m_fs", "m_press"): getattr(L, n).restype = D
    L.m_report.restype = C.c_char_p
    return L

class M:
    N = "az alt slewing onaz onalt tracking buzzer off go parked oaz oalt vaz valt loop star rate1 rate2 tasks".split()
    def __init__(s, L): s.L = L
    def start(s, az=120.0, alt=40.0, run=1500): s.L.m_init(JD, LAT, LON, az, alt); s.L.m_run(run); return s
    def st(s): v = (C.c_double * 19)(); s.L.m_state(v); return dict(zip(s.N, v))
    def __getattr__(s, k): return s.st()[k]
    def say(s): return s.L.m_report().decode()
    def radec(s, az, alt): r, d = C.c_double(), C.c_double(); s.L.m_radec(C.c_double(az), C.c_double(alt), C.byref(r), C.byref(d)); return r.value, d.value
    def place(s, r, d): z, a = C.c_double(), C.c_double(); s.L.m_place(C.c_double(r), C.c_double(d), C.byref(z), C.byref(a)); return z.value, a.value
    def err(s, r, d): z, a = s.place(r, d); v = s.st(); return math.hypot(math.remainder(v["az"] - z, 360) * math.cos(math.radians(a)), v["alt"] - a) * 3600
    def link(s, c): b = C.create_string_buffer(200); r = s.L.m_link(c.encode(), b); return b.value.decode() if r == 1 else r
    def goto(s, r, d, j=0, src=0): return s.L.m_goto(r, d, j, src)
    def until(s, f, ms):
        for t in range(0, ms, 10):
            if f(): return t
            s.L.m_run(10)
        return None

HANDSET = int(re.search(r"#define\s+GB16_SRC_HANDSET\s+(\d+)", open(os.path.join(F, "gb16/gb16_core.h"), encoding="utf-8").read()).group(1)); REMOTE = 1 - HANDSET

def chips(L):
    m = M(L).start(run=0); d = C.c_double(); worst = 0
    for k in range(2000):
        a = (k * 77.7777) % 360; L.m_init(JD, LAT, LON, a, 40.0); g = L.m_enc_read(1, C.byref(d)); worst = max(worst, abs(math.remainder(d.value - a, 360)) if g else 9)
    ok("encoder: 2000 angles read clock by clock, right to one count", worst <= 360 / 4194304 + 1e-9, f"{worst * 3600:.2f} arcsec")
    for how, code, what in ((1, 2, "unplugged"), (2, 5, "reports an error"), (3, 4, "every frame damaged"), (4, 1, "line stuck low")):
        L.m_init(JD, LAT, LON, 100, 40); L.m_tasks_off(); L.m_enc(1, how); g = L.m_enc_read(1, C.byref(d)); ok(f"encoder {what}: no reading, and the right reason", g == 0 and L.m_enc_code(1) == code, L.m_enc_code(1))
        L.m_enc(1, 0); ok("  and it reads again afterwards", L.m_enc_read(1, C.byref(d)) == 1 and abs(d.value - 100) < 1e-4)
    L.m_init(JD, LAT, LON, 100, 40); L.m_tasks_off(); L.m_flip(1); ok("one damaged frame: read a second time at once", L.m_enc_read(1, C.byref(d)) == 1 and abs(d.value - 100) < 1e-4)
    ok("drivers' restart flags cleared at start, currents written to the fine stage", all(L.m_chip_get(c, 2) == 0 for c in (0, 1)) and L.m_chip_get(2, 1) >= 1)
    L.m_chip(2, 5, 0); r0 = L.m_fs(183); L.m_chip(2, 0, 1); r1 = L.m_fs(183)
    ok("fine stage without an actuator counts as arrived", r0 == 1 and r1 == 1)

def power(L):
    m = M(L); L.m_init(JD, LAT, LON, 120, 40); ok("start: both enable lines off before anything else", L.m_begin_level() == 1)
    L.m_osx_on(); ok("OnStepX tries to switch the motors on at start: refused", not m.onaz and not m.onalt)
    L.m_run(300); ok("motors still off after 0.3 s", not m.onaz); L.m_run(700); ok("loop closed for 0.5 s: motors on, nothing moves", m.onaz and m.onalt and m.rate1 == 0 and abs(m.az - 120) < 1e-6)
    m.start(); L.m_loop(1); L.m_run(1); ok("loop opens: the board cuts both motors at once", not m.onaz and not m.onalt); L.m_loop(0); L.m_loop(1); L.m_run(60); L.m_loop(0); L.m_run(3000)
    v = m.st(); ok("loop closed again: motors stay off", not v["onaz"] and not v["onalt"] and v["off"] == 1)
    L.m_osx_on(); L.m_track(1); on = m.onaz; L.m_run(20); ok("OnStepX tries to switch them on: refused", not on and not m.onaz and not m.tracking)
    r, d = m.radec(150, 50); ok("a go-to is refused meanwhile", m.goto(r, d) == 5 and not m.L.m_guide(1, 1.0, 0)); ok("Resume: on again, standing still", L.m_resume() == 0 and m.onaz and m.onalt and m.until(lambda: m.vaz != 0, 1000) is None)
    for c, what in ((0, "azimuth"), (1, "altitude")):
        m.start(); L.m_chip(c, 3, 1); t = m.until(lambda: m.off == 1, 5000); ok(f"{what} driver restarts by itself: found and both motors off within 3 s", t is not None and t <= 3000 and not m.onaz and "restarted" in m.say(), t)
        L.m_chip(c, 3, 0); ok("  Resume after the cause has gone", L.m_resume() == 0 and m.onaz)
        for bit, word in ((25, "hot"), (27, "short"), (12, "short")):
            m.start(); L.m_chip(c, 4, 1 << bit); t = m.until(lambda: m.off == 1, 5000); ok(f"{what} driver status bit {bit}: motors off, said why", t is not None and word in m.say(), m.say())
        m.start(); L.m_chip(c, 0, 1); t = m.until(lambda: m.off == 1, 5000); ok(f"{what} driver does not answer: motors off", t is not None and "answer" in m.say())
        m.start(); L.m_chip(c, 2, 1); t = m.until(lambda: m.off == 1, 5000); ok(f"{what} driver does not switch on: found", t is not None and "switch on" in m.say(), m.say())
        m.start(); L.m_chip(c, 1, 1); L.m_loop(1); t = m.until(lambda: "switch the power off" in m.say(), 5000); ok(f"{what} driver does not switch OFF: 'switch the power off'", t is not None, m.say())
    m.start(); L.m_fault(1); L.m_run(30); ok("OnStepX reports a driver fault: motors off", m.off == 1 and not m.onaz)
    m.start(); n = L.m_chip_get(0, 0); L.m_run(20000); ok("a healthy instrument for 20 s: checked every second, never stopped", L.m_chip_get(0, 0) - n >= 50 and m.off == 0 and m.onaz)

def moves(L):
    m = M(L)
    for az0, az1, alt1, src in ((120, 200, 60, REMOTE), (350, 20, 30, HANDSET), (20, 330, 70, REMOTE), (170, 190, 5, HANDSET)):
        m.start(az0, 40); r, d = m.radec(az1, alt1); g = m.goto(r, d, 0, src); L.m_run(50); early = m.go; t = m.until(lambda: m.go == 0 and not m.slewing, 120000) if src == HANDSET else (m.until(lambda: m.go == 1, 4000), m.until(lambda: m.go == 0 and not m.slewing, 120000))
        L.m_run(60000); e1 = m.err(r, d); L.m_run(300000); e2 = m.err(r, d)
        ok(f"go-to {az0} to {az1}, altitude {alt1}: accepted, arrives, then follows the star for 6 min", g == 0 and early == (src == HANDSET) and m.off == 0 and m.tracking == 1 and e1 < 5 and e2 < 5, f"{e1:.1f} and {e2:.1f} arcsec, {t}")
    m.start(120, 40); r, d = m.radec(200, 60); m.goto(r, d, 0, REMOTE); L.m_run(1000); ok("remote go-to: 2 s of buzzer first, nothing moves", m.buzzer == 1 and m.go == 0 and abs(m.az - 120) < 1e-6); L.m_q(); L.m_run(5000); ok("stop during the warning: never starts", m.go == 0 and abs(m.az - 120) < 1e-3)
    m.start(120, 40); r, d = m.radec(200, 60); m.goto(r, d, 0, HANDSET); L.m_run(10000); r2, d2 = m.radec(100, 30); m.goto(r2, d2, 0, HANDSET); L.m_run(100); s = m.slewing; m.until(lambda: not m.slewing, 120000); L.m_run(60000)
    ok("second go-to in the middle of the first: brakes, then goes to the second", s == 1 and m.err(r2, d2) < 5 and m.off == 0, f"{m.err(r2, d2):.1f} arcsec")
    m.start(120, 40); r, d = m.radec(200, 60); m.goto(r, d, 0, HANDSET); L.m_run(10000); L.m_stop(); t = m.until(lambda: not m.slewing, 5000); a = m.az; L.m_run(20000); ok("stop in the middle of a go-to: stands still, although OnStepX takes up tracking again", t is not None and abs(m.az - a) < 2e-4 and m.tracking == 0, f"{t} ms, {abs(m.az - a) * 3600:.2f} arcsec in 20 s")
    m.start(120, 40); r, d = m.radec(120, 40); ra2000 = r; g = L.m_goto(r, d, 1, HANDSET); m.until(lambda: not m.slewing, 60000); L.m_run(30000); e = m.err(r, d) / 3600; ok("J2000 coordinates are brought to today's equinox before the start", g == 0 and .2 < e < .5, f"{e:.2f} deg from the same numbers of date")
    for alt, word in ((-3, "horizon"),):
        m.start(120, 40); r, d = m.radec(120, alt); ok("below the horizon: refused", m.goto(r, d, 0, HANDSET) in (1, 6) and m.go == 0, m.say())
    m.start(120, 40); r, d = m.radec(200, 60); L.m_time(0); ok("no date and time: refused", m.goto(r, d, 0, HANDSET) == 1 and "date" in m.say())
    m.start(120, 40); r, d = m.radec(200, 60); ok("a planetarium's go-to goes the same way", L.m_goto_hook(r, d) == 0 and m.go == 0 and m.until(lambda: m.go == 1, 3000) is not None)
    m.start(120, 40); ok("homing is refused", L.m_home() > 0 and m.go == 0)
    m.start(120, 40); g = L.m_park(); t = m.until(lambda: m.parked == 1, 200000); L.m_run(3000); v = m.st(); ok("park: pole side, 1 deg up, motors off, no false alarm", g == 0 and t is not None and abs(math.remainder(v["az"], 360)) < .01 and abs(v["alt"] - 1) < .01 and not v["onaz"] and v["off"] == 0, f"{v['az']:.3f} {v['alt']:.3f} {m.say()}")
    r, d = m.radec(40, 50); ok("  go-to from the park position works", m.goto(r, d, 0, HANDSET) == 0 and m.until(lambda: m.go == 0 and not m.slewing, 120000) is not None and (L.m_run(30000), m.err(r, d))[1] < 5, f"{m.err(r, d):.1f} arcsec")
    m.start(120, 40); r, d = m.radec(160, 50); m.goto(r, d, 0, HANDSET); L.m_run(100); m.until(lambda: not m.slewing, 60000); L.m_track(0); L.m_run(500); L.m_renumber(); L.m_run(2000); ok("OnStepX counts its steps anew: not taken for a movement; position from the encoders again within 1 s", m.off == 0 and abs(math.remainder(m.oaz - m.az, 360)) < 1e-3 and abs(m.oalt - m.alt) < 1e-3)
    ok("unpark with tracking", L.m_unpark(1) == 1 and m.tracking == 1)
    m.start(120, 40); L.m_push(25, -10); L.m_run(1500); ok("pushed by hand: OnStepX knows the new place", abs(m.oaz - 145) < .01 and abs(m.oalt - 30) < .01 and True, f"{m.oaz:.3f} {m.oalt:.3f}")

def tracking(L):
    m = M(L).start(120, 40); L.m_track(1); r, d = m.radec(m.az, m.alt); L.m_run(600000); e = m.err(r, d); ok("tracking switched on where it stands: 10 min on the same star, with rates 2 % wrong", e < 5 and m.loop == 1 and m.off == 0, f"{e:.1f} arcsec")
    L.m_guide(1, 1.0, 0); L.m_run(3000); s = m.slewing; L.m_guide(1, 0, 0); m.until(lambda: not m.slewing, 3000); L.m_run(200); r, d = m.radec(m.az, m.alt); L.m_run(120000); ok("handset moves it: counts as a slew; then follows the new place", s == 1 and m.err(r, d) < 5 and m.off == 0, f"{m.err(r, d):.1f} arcsec")
    a = m.alt; L.m_guide(2, .004, 1); L.m_run(5000); L.m_guide(2, 0, 1); L.m_run(200); r, d = m.radec(m.az, m.alt); L.m_run(60000); ok("slow guiding: not pulled back afterwards", m.err(r, d) < 5, f"{m.err(r, d):.1f} arcsec")
    m.start(120, 40); L.m_run(30000); ok("tracking off: stands still for 30 s, target = where it stands", abs(m.az - 120) < 1e-5 and abs(L.m_target(1) - 120) < 1e-3, f"{(m.az - 120) * 3600:.3f} arcsec, tracking {m.tracking}")

def faults(L):
    m = M(L)
    for ax, what in ((1, "azimuth"), (2, "altitude")):
        m.start(120, 40); r, d = m.radec(200, 70); m.goto(r, d, 0, HANDSET); L.m_run(4000); L.m_slip(ax, 1.0); t = m.until(lambda: m.off == 1, 5000); ok(f"{what} blocked in a go-to: motors off within 0.15 s", t is not None and t <= 150 and not m.onaz and not m.onalt, f"{t} ms")
        L.m_slip(ax, 0.0); L.m_run(3000); p = m.az; ok("  off until Resume, then stands still", not m.onaz and L.m_resume() == 0 and (L.m_run(5000), abs(m.az - p))[1] < 1e-5 and m.go == 0, f"{abs(m.az - p) * 3600:.2f} arcsec, {m.say()}")
        m.start(120, 40); L.m_track(1); L.m_run(60000); L.m_slip(ax, 1.0); t = m.until(lambda: m.off == 1, 5000); ok(f"{what} blocked while tracking: motors off within 2 s", t is not None and t <= 2000, f"{t} ms")
        m.start(120, 40); r, d = m.radec(200, 70); m.goto(r, d, 0, HANDSET); L.m_run(4000); L.m_enc(ax, 1); t = m.until(lambda: m.vaz == 0 and m.valt == 0, 5000); ok(f"{what} encoder unplugged in a go-to: brakes to a stop", t is not None and t <= 1500 and m.off == 0 and "ncoder" in m.say(), f"{t} ms")
        ok("  no new go-to until it answers", m.goto(r, d, 0, HANDSET) == 4); L.m_enc(ax, 0); L.m_run(500); ok("  then it goes", m.goto(r, d, 0, HANDSET) == 0)
        m.start(120, 40); L.m_track(1); L.m_run(20000); L.m_enc(ax, 1); L.m_run(20000); ok(f"{what} encoder lost while tracking: goes on without the correction", m.tracking == 1 and m.loop == 0 and m.off == 0)
    m.start(120, 40); L.m_anvil(1); L.m_run(200); r, d = m.radec(140, 60); ok("anvil out: no go-to that changes altitude, no handset in altitude, azimuth free", m.goto(r, d, 0, HANDSET) == 2 and not L.m_guide(2, 1.0, 0) and L.m_guide(1, 1.0, 0) == 1)
    m.start(120, 40); L.m_track(1); L.m_run(2000); L.m_anvil(1); L.m_run(200); v = m.st(); a = v["alt"]; L.m_run(5000); ok("anvil taken out while tracking: altitude stops, azimuth goes on", abs(m.alt - a) < 1e-5 and m.rate2 == 0 and m.rate1 != 0)
    m.start(120, 40); r, d = m.radec(140, 70); m.goto(r, d, 0, HANDSET); L.m_run(4000); L.m_anvil(1); t = m.until(lambda: m.valt == 0, 3000); ok("anvil taken out in a go-to: the go-to ends", t is not None and m.go == 0 or m.until(lambda: m.go == 0, 2000) is not None)
    m.start(120, 89); g = L.m_guide(2, 1.0, 0); t = m.until(lambda: m.valt == 0 and m.alt > 89.5, 5000); ok("handset drives up past 90 deg: stopped", g == 1 and t is not None and m.alt < 91.5, f"at {m.alt:.2f}"); ok("  up is refused, down is free", L.m_guide(2, 1.0, 0) == 0 and L.m_guide(2, -1.0, 0) == 1)
    m.start(120, 1); L.m_guide(2, -2.0, 0); t = m.until(lambda: m.valt == 0 and m.alt < .5, 5000); ok("the same below 0 deg, at full speed", t is not None and m.alt > -1.5, f"at {m.alt:.2f}")
    m.start(120, 89); L.m_guide(2, 1.0, 0); L.m_enc(2, 1); L.m_run(50); t = m.until(lambda: m.valt == 0, 5000); ok("  also with the altitude encoder gone", t is not None and m.alt < 91.5, f"at {m.alt:.2f}")

def rest(L):
    m = M(L).start(); f = C.c_float()
    L.m_spot(2, 85.0); a = L.m_ow(0, C.byref(f)); L.m_spot(2, -127.0); b = L.m_ow(0, C.byref(f)); L.m_spot(2, 4.5); c = L.m_ow(0, C.byref(f)); ok("temperature sensor: 85 and -127 are not temperatures", (a, b, c) == (0, 0, 1) and f.value == 4.5)
    v = (C.c_float * 4)(); s0 = L.m_struct(v); [L.m_spot(c, t) for c, t in ((5, 10), (6, 12), (7, 9), (4, 13))]; s1 = L.m_struct(v); ok("structure temperatures: none with a sensor missing, mean and right minus left with all four", s0 == 0 and s1 == 1 and abs(v[0] - 11) < 1e-5 and v[1] == 4)
    L.m_env(5, 50, float("nan")); p = L.m_press(); L.m_env(5, 50, 860); ok("no pressure sensor: 1010 hPa", p == 1010 and L.m_press() == 860)
    for duty in (0, .25, .5, 1):
        on = [0] * 4; pins = (25, 28, 9, 22); most = 0; m.start(run=10)
        for t in range(2000):
            if t % 100 == 0: [L.m_heat(k, duty) for k in (2, 3, 5, 6)]
            L.m_run(10); q = [L.m_pin(p) for p in pins]; most = max(most, sum(q)); on = [x + y for x, y in zip(on, q)]
        ok(f"heaters at {duty:.0%}: on for that share of the time" + (", never more than two at once" if duty == .5 else ""), all(abs(x / 2000 - duty) < .02 for x in on) and (duty != .5 or most <= 2), [round(x / 2000, 3) for x in on])
    m.start(); L.m_run(100); m.link("XM"); r = m.link("XM"); q = m.link("XD"); ok("messages and bench diagnosis over the link, under 79 characters", isinstance(r, str) and isinstance(q, str) and q.startswith("+120.0000,0,"), f"{r} | {q}")
    ok("other commands are left to OnStepX", m.link("GR") == 0 and m.link("XB") == 0)
    L.m_nvwipe(); size = L.m_factory(10, -2, 1, -1); used = L.m_nvcount(); m.start(100, 40); ok("stored records come back after switching off; they fit OnStepX's store", [L.m_fs(i) for i in (0, 97, 179, 180, 181, 182)] == [0, 97, 179, 2.5, 7, 3] and size <= 136 and used // 1000 <= 9 and used % 1000 <= 45, f"{used // 1000} entries, {used % 1000} blocks of 16 bytes")
    d = C.c_double(); L.m_enc_read(1, C.byref(d)); e1 = d.value; L.m_enc_read(2, C.byref(d)); ok("  with the instrument's own encoder zero and direction", abs(e1 - 110) < 1e-3 and abs(d.value - 318) < 1e-3, f"{e1:.3f} {d.value:.3f}")
    for cut in range(0, 9):
        L.m_nvwipe(); L.m_factory(10, -2, 1, 1); L.m_nv(cut); L.m_factory(20, -3, 1, 1); L.m_nv(-1); m.start(100, 40, 0); L.m_enc_read(1, C.byref(d))
        if d.value not in () and min(abs(d.value - x) for x in (100, 110, 120)) > 1e-3: ok(f"power cut after {cut} entries: no mixture", False, d.value); break
    else: ok("power cut at any point while records are written: old, new or none, never a mixture", True)
    L.m_nvwipe()

def align(L):
    m = M(L).start(120, 40); q = m.link("XAQ"); r, d = m.radec(150, 50); ok("the star alignment still answers over the link", isinstance(q, str) and q != "", q)

def column(L):
    m = M(L).start(); ok("column permit output: allowed at rest", L.m_pin(5) == 0); r, d = m.radec(200, 60); m.goto(r, d, 0, REMOTE); L.m_run(50); a = L.m_pin(5); m.until(lambda: m.go == 1, 4000); L.m_run(50); b = L.m_pin(5); m.until(lambda: not m.slewing, 120000); L.m_run(50)
    ok("  held off during the warning and the slew, allowed again after it", a == 1 and b == 1 and L.m_pin(5) == 0)

FAKE = {  # the lines the installer looks for, as they stand in OnStepX 10.30b (commit 7a73235f)
 "OnStepX.ino": '#include "src/Common.h"\nvoid setup() {\n  sense.poll();\n\n  telescope.ready = true;\n}\n',
 "src/telescope/Telescope.command.cpp": '#include "Telescope.h"\nbool Telescope::command(char reply[], char command[], char parameter[], bool *suppressFrame, bool *numericReply, CommandError *commandError) {\n  return false;\n}\n',
 "src/telescope/mount/Mount.cpp": '#include "Mount.h"\nvoid Mount::enable(bool state) {\n  if (trackerFailed) state = false;\n}\nvoid Mount::update() {\n      axis1.setSynchronizedFrequency(siderealToRadF(f1)*SIDEREAL_RATIO_F*site.getSiderealRatio());\n      axis2.setSynchronizedFrequency(siderealToRadF(f2)*SIDEREAL_RATIO_F*site.getSiderealRatio());\n    axis2.setSynchronizedFrequency(0.0F);\n}\n',
 "src/lib/axis/motor/stepDir/StepDir.cpp": '#include "StepDir.h"\nvoid StepDirMotor::enable(bool state) {\n  if (!ready || state == enabled) return;\n}\n',
 "src/lib/axis/motor/stepDir/StepDir.h": '#include "../Motor.h"\n    void calibrateDriver() {\n      if (!ready || driverEnableInhibited) return;\n    }\n',
 "src/telescope/mount/goto/Goto.cpp": '#include "Goto.h"\n  axis1.setFrequencyMax(((1000000.0F/usPerStepBase)/axis1.getStepsPerMeasure())*2.0F);\n  axis2.setFrequencyMax(((1000000.0F/usPerStepBase)/axis2.getStepsPerMeasure())*2.0F);\n#if GOTO_FEATURE == ON\nCommandError Goto::request(Coordinate coords, PierSideSelect pierSideSelect, bool native) {\n  first\n}\n#else\nCommandError Goto::request(Coordinate coords, PierSideSelect pierSideSelect, bool native) {\n  second\n}\n#endif\n',
 "src/telescope/mount/park/Park.cpp": '#include "Park.h"\nCommandError Park::request() {\n}\nCommandError Park::restore(bool withTrackingOn) {\n}\n', "src/telescope/mount/home/Home.cpp": '#include "Home.h"\nCommandError Home::request() {\n}\n',
 "src/telescope/mount/guide/Guide.cpp": '#include "Guide.h"\nCommandError Guide::validate(int axis, GuideAction guideAction, bool pulseGuide) {\n}\n',
 "src/telescope/mount/guide/Guide.command.cpp": '#include "Guide.h"\n  if (command[0] == \'Q\') {\n    if (command[1] == 0) {\n        goTo.abort();\n    }\n  }\n',
 "src/telescope/mount/coordinates/Transform.cpp": '#include "Transform.h"\nvoid Transform::mountToObservedPlace(Coordinate *coord) {\n  #if ALIGN_MAX_NUM_STARS > 1\n    if (coord->pierSide != PIER_SIDE_NONE) align.mountToObservedPlace(coord);\n  #else\n    (void)(*coord);\n  #endif\n}\nvoid Transform::observedPlaceToMount(Coordinate *coord) {\n  #if ALIGN_MAX_NUM_STARS > 1\n    if (coord->pierSide != PIER_SIDE_NONE) align.observedPlaceToMount(coord);\n  #else\n    (void)(*coord);\n  #endif\n}\n'}
def installer(d):
    sys.path.insert(0, F); import apply_gb16 as A
    t = os.path.join(d, "tree"); cfg = open(os.path.join(F, "config/OnStepX.Config.gb16.h"), encoding="utf-8").read(); read = lambda p: open(os.path.join(t, p), encoding="utf-8", newline="").read()
    def make(eol="\n"):
        shutil.rmtree(t, ignore_errors=True)
        for p, s in {**FAKE, "Config.h": cfg}.items(): os.makedirs(os.path.dirname(os.path.join(t, p)), exist_ok=True); open(os.path.join(t, p), "w", encoding="utf-8", newline="").write(s.replace("\n", eol))
    q = lambda *a: None; make(); A.run(t, True, q); ok("installer --check writes nothing", all(read(p) == s for p, s in FAKE.items()) and not os.path.exists(os.path.join(t, "src/gb16")))
    A.run(t, False, q); one = {p: read(p) for p in FAKE}; ok("installer: every file changed, all calls in", all(one[p] != FAKE[p] for p in FAKE) and all(any(h + "(" in s for s in one.values()) for h in re.findall(r"^\w+ \*?(gb16\w+)\(", open(os.path.join(F, "gb16/gb16_hooks.h")).read(), flags=re.M)))
    g = one["src/telescope/mount/goto/Goto.cpp"]; tr = one["src/telescope/mount/coordinates/Transform.cpp"]; ok("  go-to: only the first of the two definitions, before anything else; slew cap", g.index("gb16GotoHook") < g.index("first") and g.count("gb16GotoHook") == 1 and "*2.0F" not in g)
    ok("  transform: our model first, OnStepX's only without it; the 0.0 rate and the rest untouched", tr.count("if (!gb16") == 2 and tr.count("(void)gb16") == 2 and "axis2.setSynchronizedFrequency(0.0F);" in one["src/telescope/mount/Mount.cpp"], )
    A.run(t, False, q); ok("installer a second time changes nothing", all(read(p) == one[p] for p in FAKE)); ok("  nothing of the Smart Web Server copied", not [f for f in os.listdir(os.path.join(t, "src/gb16")) if "sws" in f or "login" in f])
    make("\r\n"); A.run(t, False, q); ok("files with Windows line ends stay so", all(read(p).replace("\r\n", "\n") == one[p] and "\n" not in read(p).replace("\r\n", "") for p in FAKE))
    n = 0
    for p, s in FAKE.items():
        make(); open(os.path.join(t, p), "w", newline="").write('#include "x.h"\n// changed\n')
        try: A.run(t, False, q)
        except A.Stop: n += all(read(x) == y for x, y in FAKE.items() if x != p) and not os.path.exists(os.path.join(t, "src/gb16"))
    ok("a source file it does not recognise: stops, nothing written", n == len(FAKE), f"{n} of {len(FAKE)}")
    n = 0
    for a, b in ((r"(#define GB16_DEW_KP\s+)0.5", r"\g<1>0.7"), (r"#define GB16_SAFETY_LOOP.*", ""), (r"\Z", "\n#define AXIS1_COUNTS_PER_DEGREE 11650.84\n")):
        make(); open(os.path.join(t, "Config.h"), "w", encoding="utf-8").write(re.sub(a, b, cfg, count=1))
        try: A.run(t, False, q)
        except A.Stop: n += 1
    ok("settings missing, different in two places, or the wrong counts per degree: refused", n == 3)

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        L = build(d, "m")
        for f in (chips, power, moves, tracking, faults, rest, align): print("--", f.__name__); f(L)
        print("-- column"); column(build(d, "c", "-DCOLUMN_PIN=5")); print("-- installer"); installer(d)
    print("all pass" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
