"""test_evlog.py -- the event log on a PC, end to end: the mount computer's own code (host_motor/) with a clamp opened, an encoder unplugged and so on; its
message queue; the serial link; the web server's own code (login_host/) writing into a model of the flash chip; and the log read back over HTTP with the login.
Not tested here: the real ESP32, its flash, the serial wire, and how long an erase of the flash holds up the web server.
    python test_evlog.py          the checks
    python test_evlog.py serve    the log page at http://127.0.0.1:8793 with a few events in it; prints its one-time password"""
import ctypes as C, json, os, random, re, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(H, "../gb16"); sys.path.insert(0, H)
import test_login as TL, test_motor_interface as TM
from test_login import ok, new
SIZE, REC = 0x10000, 32; T0 = round((TM.JD - 2440587.5) * 86400)
src = lambda f: open(os.path.join(G, f), encoding="utf-8").read()
CODE = {k: int(v) for k, v in re.findall(r"#define GB16_EV_(\w+)\s+(\d+)", src("gb16_core.h"))}
blank = lambda: (C.c_uint8 * SIZE)(*b"\xff" * SIZE)

class Scope:
    """both computers: 'run' lets the seconds pass on both"""
    def __init__(s, d, L, flash=None, web=True):
        s.d, s.m, s.flash, s.pw, s.up, s.wire, s.asked = d, TM.M(L), flash or blank(), new(), 0.0, True, []
        s.m.start(run=0); s.w = None; s.boot() if web else None
    def line(s, c): s.asked.append((s.up, c)); r = s.m.link(c) if s.wire else None; return r if isinstance(r, str) else None
    def boot(s, why=1):
        if s.w: s.w.srv.shutdown()
        s.w = TL.Web(s.d, s.pw, line=s.line, flash=s.flash, why=why); s.w.h.h_time.argtypes = [C.c_double]; s.w.t = 0.0; s.w.h.h_time(0.0); s.ck = None
    def run(s, sec, mount=True, web=True):
        for _ in range(sec):
            s.up += 1
            if mount: s.m.L.m_run(1000)
            if web: s.w.t += 1000; s.w.h.h_time(s.w.t); s.w.h.h_poll()
    def log(s, after=0):
        if not s.ck: s.ck = s.w.enter(s.pw)[1]
        out, parts = [], 0
        while True:
            k, b, _ = s.w.ask(f"/gb16/log?after={after}", cookie=s.ck); assert k == 200, k
            j = json.loads(b); out += j["records"]; parts += 1; s.parts, s.longest, s.head = parts, max(len(b), getattr(s, "longest", 0) if parts > 1 else 0), j
            if not j["more"]: return out
            after = out[-1]["seq"]

def table():
    said = set()
    for f in ("gb16_board_glue.cpp", "gb16_onstepx_glue.cpp", "gb16_osx_port.cpp", "gb16_hw.c"):
        t = re.sub(r"//[^\n]*|/\*.*?\*/", "", src(f), flags=re.S); said |= {x for x in re.findall(r'"((?:[^"\\\n]|\\.)*)"', t) if " " in x and len(x) > 8}
    other = {x for x in said if x.startswith("GB-16: ")} | {"MSG: GB16, ", "fine-stage table", "something was in the way", "a cage clamp is open or the red lock is in", "a cage clamp or the red lock was open; press Resume"}   # no messages: compiler, prefix, a stored record's name, answers to the star page
    rows = re.findall(r"^ *\{GB16_EV_(\w+), (\d), (\d), \"(.*?)\"\}, *//?\*? *(\d+)", src("gb16_msg.c"), re.M); text = [r[3] for r in rows]
    ok("every message in the mount computer's code has a number, and no number is without a message", said - other == set(text[1:]), sorted((said - other) ^ set(text[1:])) or len(text) - 1)
    ok("numbers in order, texts all different, nothing in them that would break the page's data", [int(r[4]) for r in rows] == list(range(len(rows))) and len(set(text)) == len(text) and not any(c in t for t in text for c in '"\\#'))

def evening(d, L):
    s = Scope(d, L); s.run(3); m = s.m
    r = s.log(); ok("start: web server, mount computer and clock are in the log", [x["code"] for x in r] == [CODE["BOOT"], CODE["MOUNT_BOOT"], CODE["CLOCK"]] and r[0]["text"].endswith("power switched on"), [x["text"] for x in r])
    ok("the time in the log is right to 2 s, before the clock is known it is 0", r[0]["t"] == 0 and abs(r[2]["t"] - T0 - 1) <= 2, r[2]["t"] - T0)
    def after(what, words, code, sec=6):
        n = s.log()[-1]["seq"]; what(); s.run(sec); q = s.log(n); x = next((x for x in q if words in x["text"]), None)
        ok(f"'{words}' is in the log, code {code}, once, time right", x is not None and x["code"] == CODE[code] and sum(y["text"] == x["text"] for y in q) == 1 and abs(x["t"] - T0 - s.up + sec) <= 4 and x["v"][2] > 0, [y["text"] for y in q]); return q
    after(lambda: L.m_loop(1), "Cage clamp open or red lock in: motors off", "LOOP")
    after(lambda: L.m_loop(0), "Clamps closed, lock out: press Resume", "LOOP")
    after(L.m_resume, "Motors on", "MOTORS_ON")
    rd = m.radec(150, 50); after(lambda: (L.m_enc(1, 1), L.m_run(500), m.goto(*rd)), "Axis encoder not answering: go-to refused", "ENCODER"); L.m_enc(1, 0); L.m_run(1000); L.m_resume(); s.run(12)
    after(lambda: L.m_anvil(1), "Right arm not seated", "ANVIL_LOST"); L.m_anvil(0); s.run(12)
    after(lambda: L.m_chip(1, 4, 1 << 25), "too hot", "DRIVER"); L.m_chip(1, 4, 0); L.m_resume(); s.run(12)
    r = s.log(); ok("nothing is lost and nothing comes twice", [x["v"][3] for x in r] == [0] * len(r) and [x["v"][2] for x in r if x["v"][2]] == list(range(1, sum(x["v"][2] > 0 for x in r) + 1)), f"{len(r)} records")
    ok("the last message can still be asked for as before", m.link("XM").count(",") >= 2 and m.link("XE") == 0 and m.link("XE-1") == 0 and m.link("XE1x") == 0 and m.link("XE12345678901") == 0, m.link("XM"))
    # the web server alone starts again: its log goes on, and it does not write the old messages a second time
    s.boot(4); s.run(3); q = s.log(r[-1]["seq"]); ok("web server restarts alone: nothing written twice", [x["code"] for x in q] == [CODE["BOOT"], CODE["CLOCK"]] and "program fault" in q[0]["text"], [x["text"] for x in q])
    L.m_loop(1); s.run(1, web=False); L.m_loop(0); s.run(1, web=False); s.boot(); s.run(3); q = [x["text"] for x in s.log(q[-1]["seq"])]; ok("messages from the time it was off are fetched afterwards", any("motors off" in x for x in q) and len(q) >= 3, q)
    # the mount computer alone starts again
    n = s.log()[-1]["seq"]; m.start(run=0); s.run(4); q = s.log(n); ok("mount computer restarts alone: in the log, once", [x["code"] for x in q].count(CODE["MOUNT_BOOT"]) == 1, [x["text"] for x in q])
    # the wire
    n = s.log()[-1]["seq"]; s.wire = False; s.asked.clear(); s.run(60); k = len(s.asked); s.wire = True; s.run(12); q = s.log(n)
    ok("mount computer silent for a minute: asked seldom, one record for the loss and one for the return", k <= 9 and [(x["code"], x["v"][0]) for x in q] == [(CODE["LINK"], 0), (CODE["LINK"], 1)], f"asked {k} times")
    return s

def odd(d, L):
    s = Scope(d, L); s.run(3); n = len(s.log()); real = s.line
    for a in ("", "1", "1,2,3", "1,2,3,4,x", "1,2,3,4,5,6", "-1,2,3,4,5", "9999999999,0,1,0,2", "0,,1,0,2", "K", "1,0,0,0", " 1,0,1,0,2", "12,Motors on,3,0,2"):
        s.w.srv.shutdown(); s.w = TL.Web(s.d, s.pw, line=lambda c, a=a: a, flash=s.flash); s.w.t = 0.0; s.w.h.h_time(0.0); s.ck = None; s.run(5, mount=False); r = s.log(); 
        if len(r) != n + 1 or r[-1]["code"] != CODE["BOOT"]: ok(f"answer {a!r}", False, r[-1]); return
        n = len(r)
    ok("damaged or foreign answers on the wire write nothing", True, "12 kinds")
    s.w.srv.shutdown(); s.w = TL.Web(s.d, s.pw, line=lambda c: f"50,0,{int(c[2:]) + 1},0,999" if c == "XE0" else "50,0,0,0,0", flash=s.flash); s.w.t = 0.0; s.ck = None; s.run(3, mount=False); r = s.log()[-1]
    ok("a message number this version does not know is kept as 'other'", r["code"] == CODE["OTHER"] and r["v"][0] == 999, r["text"])

def many(d, L):
    s = Scope(d, L); s.run(3); w0, e0 = s.w.h.h_wrote(0), s.w.h.h_wrote(1)
    for k in range(3000): s.w.h.h_add(0, 14, k, 0); s.run(1, mount=False, web=k % 10 == 0)
    a = s.w.h.h_wrote(0) - w0; s.w.h.h_add(0, 2, 7, 1); r = s.log()[-1]
    ok("a fault repeated 3000 times in 5 minutes fills a small part of the log only", a <= 45, f"{a} records")
    ok("what stopped the telescope still gets in after it, with the number left out", r["code"] == 2 and r["v"][3] > 0 and sum(1 + x["v"][3] for x in s.log() if x["code"] in (2, 14)) == 3001, r["v"][3])
    # more messages between two questions than the mount computer holds
    s = Scope(d, L); s.run(3)
    for k in range(12): L.m_loop(1); s.run(1, web=False); L.m_loop(0); s.run(1, web=False)
    s.run(8); q = [x for x in s.log() if x["v"][2]]; ok("messages lost on the mount computer are counted", sum(1 + x["v"][3] for x in q) == q[-1]["v"][2] and any(x["v"][3] for x in q), f"{len(q)} kept of {q[-1]['v'][2]}")

def full(d, L):
    s = Scope(d, L); s.w.srv.shutdown(); s.w = TL.Web(s.d, s.pw, line=lambda c: None, flash=s.flash); s.w.t = 0.0; s.ck = None
    for k in range(5000): s.w.t += 30000; s.w.h.h_time(s.w.t); s.w.h.h_add(1800000000 + k, 100, k, 1)
    w, e = s.w.h.h_wrote(0), s.w.h.h_wrote(1); s.ck = None; r = s.log(); v = [x["v"][0] for x in r if x["code"] == 100]
    ok("a full log keeps the newest 1921 to 2048 records, in order, none missing", 1921 <= len(r) <= 2048 and v == list(range(v[0], 5000)), f"{len(r)} of 5000 after {e} erases")
    ok("it is handed out in small pieces", s.longest < 9000 and s.parts >= 48, f"{s.parts} pieces, the longest {s.longest} bytes")
    s.boot(); ok("the same after a restart", [x["seq"] for x in s.log()][:len(r) - 1][-1] >= r[-1]["seq"] - 1 and s.log()[-1]["code"] == CODE["BOOT"])

def cuts(d, L):
    """the power goes away in the middle of a write: at every one of the 32 bytes, and between erase and write"""
    good = 0; rnd = random.Random(1); flash = blank(); s = Scope(d, L, flash); n = 0; kept = []
    for k in range(300):
        s.w.srv.shutdown(); s.w = TL.Web(s.d, s.pw, line=lambda c: None, flash=flash); s.w.t = 0.0; s.ck = None
        for i in range(rnd.randrange(8)): s.w.h.h_add(1, 100, n, 1); kept.append(n); n += 1
        s.w.h.h_cut(k % 33); s.w.h.h_add(1, 100, n, 1); kept += [n] if k % 33 == 32 else []; n += 1
        if k % 10 == 9:
            s.boot(); r = s.log(); v = [x["v"][0] for x in r if x["code"] == 100]; q = [x["seq"] for x in r]; good += len(v) > 0 and v == kept[-len(v):] and q == sorted(set(q))
    ok("300 power cuts in the middle of writing: every whole record is kept, no half one is shown", good == 30, f"{len(kept)} records, read back {good} times")

def web(d, L, s):
    w = s.w; ok("without the login neither the page nor the data nor a trick with the address", [w.ask(p)[0] for p in ("/log.htm", "/gb16/log", "/gb16/log?after=0", "/gb16/log/", "/gb16/log?c=H", "/LOG.HTM")] == [403] * 6 and "Motors" not in w.ask("/gb16/log")[1])
    s.log(); r = w.ask("/log.htm", cookie=s.ck); ok("with it the page comes, with a Download button", r[0] == 200 and "Download" in r[1] and "http" not in r[1])
    ok("an odd 'after' does no harm", [w.ask("/gb16/log?after=" + x, cookie=s.ck)[0] for x in ("", "x", "-1", "99999999999999", "%22")] == [200] * 5)
    v = TL.Web(d, new(), line=s.line); v.t = 0.0; v.h.h_time(0.0); v.h.h_poll(); ok("without the partition everything else works, the page says so", v.enter("x")[0] == 403 and v.up == 1); v.srv.shutdown()

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        TL.build(d, "-DGB16_EVLOG=ON"); os.mkdir(os.path.join(d, "m")); L = TM.build(os.path.join(d, "m"), "motor")
        if sys.argv[1:] == ["serve"]:
            s = evening(d, L); s.w.srv.shutdown(); s.w = TL.Web(d, s.pw, line=s.line, flash=s.flash, port=8793); print("password:", s.pw, flush=True)
            while True: time.sleep(1)
        table(); s = evening(d, L); web(d, L, s); odd(d, L); many(d, L); full(d, L); cuts(d, L)
    print("\nall pass" if not TL.bad else f"\n{TL.bad} FAILED"); sys.stdout.flush(); os._exit(TL.bad != 0)
