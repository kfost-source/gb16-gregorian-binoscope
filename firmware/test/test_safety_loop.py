"""test_safety_loop.py -- the safety loop (cage-clamp and tube-latch switches, red altitude lock) on the firmware's own code, on a PC with gcc/g++:
the C logic with every kind of input, and the mount's program on the simulated mount of star_align/tests/host.  The board's own cut-off
(OR gates in the enable lines) needs no program and is checked from the netlist.  Neither replaces the test on the real telescope."""
import csv, ctypes as C, math, os, random, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "../star_align/tests")); import test_stops as TS
G = os.path.join(H, "../gb16"); D = math.pi / 180; NET = os.environ.get("GB16_NETLIST", os.path.join(H, "../../electronics/out/GB16_Controller_P1_netlist.csv")); bad = 0
def ok(n, c, x=""): global bad; bad += not c; print("PASS " if c else "FAIL ", n, f"  [{x}]" if x != "" else "")
class L(C.Structure): _fields_ = [(n, C.c_int32) for n in ("ok", "off", "cnt", "polls", "opens")]
def twin(seq):                                               # the rule in plain words, written apart from the C code
    ok_, off, opens, out = 0, 1, 0, []
    for i, lv in enumerate(seq):
        need = 50 if not ok_ else 2; w = seq[max(0, i + 1 - need):i + 1]
        if len(w) == need and all((x == 0) != bool(ok_) for x in w):
            ok_ = 1 - ok_
            if not ok_: off = 1; opens += 1
            elif opens == 0 and i + 1 < 300: off = 0
        out.append((ok_, off))
    return out
def logic(d):
    dll = os.path.join(d, "s.dll"); subprocess.run(["gcc", "-O1", "-std=c99", "-Wall", "-Wextra", "-shared", "-static", "-I", G, *[os.path.join(G, f"gb16_{f}.c") for f in ("safety", "sun", "misc", "finestage", "dew")], os.path.join(d, "hal.c"), "-o", dll], check=True)
    h = C.CDLL(dll); h.gb16_loop_alarm.argtypes = [C.POINTER(L), C.c_int32, C.c_double]; p = L()
    def feed(seq):
        h.gb16_loop_init(C.byref(p)); r = []
        for lv in seq: h.gb16_loop_poll(C.byref(p), lv); r.append((p.ok, p.off))
        return r
    ok("nothing plugged in: never closed, motors never released", all(x == (0, 1) for x in feed([1] * 2000)) and h.gb16_loop_resume(C.byref(p)) == 1 and p.off == 1)
    r = feed([0] * 100); ok("closed at power-up: released after 0.5 s, not before", r[48] == (0, 1) and r[49] == (1, 0))
    r = feed([1] * 400 + [0] * 100); ok("closed later than 3 s after power-up: stays off until Resume", r[-1] == (1, 1) and h.gb16_loop_resume(C.byref(p)) == 0 and p.off == 0)
    r = feed([0] * 100 + [1] * 2 + [0] * 500); ok("opened for 20 ms: off, and still off 5 s after it closed again", r[101] == (0, 1) and r[-1] == (1, 1))
    ok("a single 10 ms spike does not stop the program (the board filters it as well)", feed([0] * 100 + [1] + [0] * 50)[-1] == (1, 0))
    rnd = random.Random(7); n = 0
    for _ in range(300):
        s = []
        while len(s) < 1500: s += [rnd.randint(0, 1)] * rnd.choice([1, 1, 2, 3, 49, 50, 51, 120])
        n += feed(s) != twin(s)
    ok("300 random sequences of 1500 reads agree with the rule", n == 0, n)
    feed([1] * 99); q = h.gb16_loop_alarm(C.byref(p), 1, 45.0); feed([1] * 100); a = [h.gb16_loop_alarm(C.byref(p), k, x) for k, x in ((1, 0.5), (1, 2.9), (1, 3.1), (1, 45), (1, -3.5), (0, 0))]; ok("alarm only with the tube away from level, or its angle unknown", a == [0, 0, 1, 1, 1, 1], a)
    ok("no alarm in the first second after power-up", q == 0); feed([0] * 100); ok("no alarm while the loop is closed", h.gb16_loop_alarm(C.byref(p), 1, 45.0) == 0)
def mount(d):
    TS.build(d); h = C.CDLL(os.path.join(d, "h.dll")); h.h_init.argtypes = [C.c_int] + [C.c_double] * 5; h.h_report.restype = C.c_char_p; h.h_sounded.restype = C.c_double; h.h_push.argtypes = [C.c_double] * 2; h.h_fault.argtypes = [C.c_double, C.c_int]
    jd = 2461213.85
    def cmd(c): o = C.create_string_buffer(120); h.h_frame((":XA" + c + "#").encode(), o); return o.value.decode()
    def st(): v = (C.c_double * 8)(); h.h_state(v); return v
    def run(s):
        for _ in range(int(s * 10 + .5)): h.h_run(100); cmd("S")
    def goto(az, alt=47):
        t = (jd - 2451545) / 36525; lst = (280.46061837 + 360.98564736629 * (st()[4] - 2451545) - 105) * D; la = 40 * D; az *= D; alt *= D
        de = math.asin(math.sin(la) * math.sin(alt) + math.cos(la) * math.cos(alt) * math.cos(az)); ha = math.atan2(-math.sin(az) * math.cos(alt) * math.cos(la), math.sin(alt) - math.sin(la) * math.sin(de))
        return cmd(f"T{round((lst - ha) % (2 * math.pi) * 1e8)},{round(de * 1e8)}")
    def start(alt=45.0, closed=True):
        h.h_loop(0 if closed else 1); h.h_init(1, jd, 40.0, -105.0, 100 * D, alt * D); cmd("P0,0,0,0,0,0"); cmd("P5,0,0,0,0,0"); cmd("P10,0,0,0,0"); run(1)
    start(); on = h.h_on(); goto(200); run(5); v = st()[0]; run(.1); moving = abs(st()[0] - v) / D > .1; h.h_loop(1); h.h_run(40); off = not h.h_on(); a = st()[0]; h.h_run(3000); still = abs(st()[0] - a) < 1e-9
    ok("a clamp opens in a 2 deg/s slew: motors off within 40 ms, nothing moves after it", on and moving and off and still)
    h.h_sounded(); run(5); s = h.h_sounded(); ok("tube away from level: the buzzer sounds without a pause, and the message says why", s > 4900 and b"CAGE LOOSE" in h.h_report(), f"{s:.0f} ms of 5000")
    r = [goto(160).startswith("E"), cmd("R"), h.h_on()]; ok("go-to and Resume are refused while it is open", r[0] and r[1].startswith("Ea cage clamp") and r[2] == 0, r[1])
    h.h_loop(0); run(3); h.h_sounded(); a = st()[0]; r = [h.h_on() == 0, goto(160).startswith("E")]; run(5); r += [h.h_sounded() == 0, abs(st()[0] - a) < 1e-9]; ok("closed again: buzzer quiet, motors still off, go-to refused", all(r), r)
    r = cmd("R"); run(3); q = [r == "K", h.h_on() == 1, abs(st()[0] - a) < .02 * D]; goto(160); run(60); q += [abs(math.remainder(st()[0] / D - 160, 360)) < 3]; ok("Resume: motors on, nothing moves until the next go-to, which then arrives", all(q), q)
    start(); goto(104); run(9); a = st()[0]; h.h_loop(1); run(.1); a = st()[0]; run(20); ok("a clamp opens while tracking: off, stays put", h.h_on() == 0 and abs(st()[0] - a) < 1e-9)
    start(); run(3); ok("an ordinary power-up away from level: motors on, no buzzer, no message", h.h_on() == 1 and h.h_sounded() == 0 and h.h_report() == b"", h.h_report().decode())
    start(); h.h_loop(1); run(1); h.h_init(1, jd, 40.0, -105.0, 100 * D, 45 * D); h.h_sounded(); run(4); ok("switched on with a clamp open and the tube away from level: off, and the buzzer sounds", h.h_on() == 0 and h.h_sounded() > 2900)
    start(.5); h.h_loop(1); h.h_sounded(); run(5); ok("the red lock pushed in with the tube level: motors off, no endless buzzer", h.h_on() == 0 and h.h_sounded() < 300 and b"red lock" in h.h_report(), h.h_report().decode())
    start(.5, False); r = [h.h_on() == 0]; run(5); h.h_loop(0); run(2); r += [h.h_on() == 0, cmd("R") == "K", h.h_on() == 1]; ok("switched on with the lock in: off; lock out: still off until Resume", all(r), r)
def board():
    if not os.path.exists(NET): return ok("netlist found", False, NET)
    n = {r["net"]: r["pins"] for r in ({"net": x[0], "pins": x[-1]} for x in csv.reader(open(NET, encoding="utf8")) if len(x) > 2)}; f = lambda net: set(p.split("(")[0] for p in n.get(net, "").split())
    ok("board: the driver enables hang on the OR gates only, not on the computer", {"DRV1.L1"} <= f("AZ_ENN") and {"DRV2.L1"} <= f("ALT_ENN") and not any(p.startswith("MOD1") for p in f("AZ_ENN") | f("ALT_ENN")) and not any(p.startswith("DRV") for p in f("AZ_EN") | f("ALT_EN")), sorted(f("AZ_ENN")))
    ok("board: both gates and pin 11 of the computer see the loop", len([p for p in f("LOOP_OPEN") if p.startswith("U")]) == 2 and "MOD1.L13" in f("LOOP_OPEN") and "J20.3" in f("LOOP_J"), sorted(f("LOOP_OPEN")))
    # transistor gate voltage for a loop with an extra series resistance (1k in the junction box, 2k2 load, 10k / 22k divider)
    g = lambda extra, v=12.0: v * (l := 1 / (1 / 2200 + 1 / 32000)) / (l + 1000 + extra) * 22 / 32
    ok("loop closed: gate well above the 2.5 V the 2N7002 needs at most", g(0) > 5, f"{g(0):.1f} V, {1000 * 12 / (1000 + 2200 * 32000 / 34200):.1f} mA through the switches"); ok("wet or dirty path across an open switch: read as open from about 15 kohm up", g(15000) < 1.0, f"{g(15000):.2f} V")
if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        open(os.path.join(d, "hal.c"), "w").write("#include <stdint.h>\nvoid gb16_hal_tmc_write(int32_t a,int32_t b,int32_t c){(void)a;(void)b;(void)c;} void gb16_hal_pin_write(int32_t a,int32_t b){(void)a;(void)b;} int32_t gb16_hal_pin_read(int32_t a){(void)a;return 0;} void gb16_hal_spi_delay(void){}\n")
        logic(d); mount(d)
    board(); print("RESULT", "FAIL" if bad else "all pass"); sys.exit(bad != 0)
