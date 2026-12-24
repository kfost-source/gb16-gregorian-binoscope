"""test_link.py -- from the web server to the mount computer and back (../gb16/gb16_link_*), and the network page without the maker's password
(../gb16/gb16_network_sws_glue.cpp).  The project's own code, compiled with g++ against stand-ins for Smart Web Server and OnStepX that were written from
their source.  Not tested here: the real serial line, ESP32 and Teensy."""
import ctypes as C, os, random, sys, tempfile, time
import test_login as L
from test_login import ok, Q, TS, P, D, AM
def link(d):
    said = [""]; w = L.Web(d, L.new(), lambda c: said[0]); w.h.h_raw(1); o = C.create_string_buffer(90)
    def one(c, line, n=82): said[0] = line; k = w.h.h_link(c.encode("latin1"), o, n); return o.value.decode() if k else None
    st = "1,-2,1798761600000,0,-5,1"
    good = [("H", "K"), ("R", "K"), ("W", "K"), ("P0,1,2", "K"), ("S", st), ("T1,2", st), ("O1,2,3", st), ("X", st), ("I", "69813170,-183259571,8500,50"), ("I", "0,0,0,-50"), ("T1,2", "Etoo close to the Sun"), ("S", "E" + "x" * 77)]
    r = [one(f":XA{c}#", a + "#") == a for c, a in good]; ok("proper answers come through unchanged", all(r), len(r))
    bad = [("H", ""), ("H", "K"), ("H", "0"), ("H", "1#"), ("H", "KK#"), ("H", "#"), ("H", st + "#"), ("R", "nNpHEo250#"), ("S", "K#"), ("S", "E#"), ("S", st), ("S", st[2:] + "#"), ("S", st + ",1#"), ("S", "1,,3,4,5,1#"), ("S", "1,2,3,4,5,#"), ("S", "1,2,3,4,5,-#"), ("S", "1,2-3,3,4,5,1#"),
           ("S", "1,2,3,4,5,1.5#"), ("S", "12:34:56#"), ("I", st + "#"), ("I", "1,2,3#"), ("T1,2", "K#"), ("S", "E" + "x" * 78 + "#"), ("S", "E" + "x" * 200 + "#")]
    r = [(c, a) for c, a in bad if one(f":XA{c}#", a) is not None]; ok("anything else is no answer: late, cut off, too long, of another command", not r, r or len(bad))
    said[0] = "K#"; n = len(w.log); odd = ["", "#", ":XA#", ":XAH", ":XAH#:Q#", ":Q#", ":MS#", "XAH#", ":XAH #", ":XAH\n#", ":XAH\x80#", ":XA" + "1" * 76 + "#"]; r = [c for c in odd if one(c, "K#") is not None]; ok("only one whole star alignment command can be sent", not r and len(w.log) == n, r or len(odd))
    ok("the longest allowed is sent; an answer longer than the room for it is not", one(":XAP" + "1" * 74 + "#", "K#") == "K" and one(":XAS#", st + "#", 10) is None)
    rnd = random.Random(1); r = 0
    for _ in range(20000): a = "".join(rnd.choice("0123456789,-KE#:. ") for _ in range(rnd.randrange(0, 95))); x = one(":XAH#", a); r += x is not None and not (x == "K" or x[0] == "E")
    ok("20,000 random lines never pass for 'stopped'", r == 0)
    # through the web page's address: no answer is 504, and the page asks again
    said[0] = "nNpHEo250#"; ok("the page is told when there was no proper answer", w.ask("/gb16/align?c=H")[0] == 504); w.srv.shutdown()
def mount(d):
    W = TS.World(os.path.join(d, "h.dll"), 5); f = lambda s: (lambda o: (W.h.h_frame(s.encode(), o), o.value.decode()))(C.create_string_buffer(120))
    ok("the mount computer takes only its own commands", [f(s)[0] for s in (":GR#", ":XB1#", ":X#", ":MS#", "XAS#", ":XAS")] == [0] * 6 and f(":XAS#")[0] == 1)
    ok("nonsense is refused in words, within the room OnStepX has", all(k == 1 and v[0] == "E" for k, v in map(f, (":XA#", ":XAZ#", ":XAS1#", ":XAT#", ":XAT9e99,1#", ":XAP99#", ":XA" + "9" * 75 + "#"))) and f(":XA" + "9" * 76 + "#")[0] == 0)
    pw = L.new(); w = L.Web(d, pw, W.wire); key = Q.Key(os.path.join(d, "k")); key.set(pw); tel = Q.Telescope(Q.Wire(w.url, key), W.sleep); sky = Q.Sky(tel, W, Q.Bore([TS.W / 2 + .5, TS.HH / 2 + .5], TS.PX))
    (ra, dec), ms = W.centre(sky, 45 * D); sky.calibrate(*P.j2000(ra, dec, P.jd_of(ms))); sky.start(); e = []
    for az, alt in ((1, 50), (4, 30), (5.5, 65)): v = W.st(); ra, dec = P.from_altaz(az, alt * D, (v[4] - 2440587.5) * 864e5, W.real); sky.goto(ra, dec); e.append(W.miss(ra, dec) / AM)
    ok("camera, web server, link, mount computer: three go-tos, one command in 50 lost on the way", max(e) < 3 and W.lost > 0, f"{max(e):.2f}' at most, {len(w.log)} commands, {W.lost} lost")
    v = W.st(); ra, dec = P.from_altaz(2.0, 40 * D, (v[4] - 2440587.5) * 864e5, W.real); tel.track(ra, dec); W.sleep(6); going = W.st()[6]
    while w.ask("/gb16/align?c=H")[0] != 200: pass
    a = W.st()[0]; W.sleep(10); ok("Stop without a login goes all the way through and ends a go-to", going == 1 and abs(W.st()[0] - a) < 1e-4); w.srv.shutdown()
def network(d):
    pw = L.new(); w = L.Web(d, pw); w.h.h_master.restype = C.c_char_p; M = lambda: w.h.h_master().decode(); A = {"X-Test-Address": "9"}
    ok("the maker's password is gone from the start", M() == pw and w.h.h_locked() == 1)
    ok("without the login the network page stays shut, whatever password is offered", {w.ask(p)[0] for p in ("/net.htm", "/net.htm?login=password", "/net.htm?login=" + pw, "/net.htm?appwd=ABCDEFGHJKLMNP")} == {403} and w.h.h_stored() == 0)
    ck = w.enter(pw)[1]; r = w.ask("/net.htm", cookie=ck); ok("with it the page opens at once, without a second login", r[:2] == (200, "the network settings") and w.h.h_locked() == 1)
    ok("one login does not open it for others", w.ask("/net.htm")[0] == 403)
    w.h.h_setmaster(b"password"); w.ask("/net.htm", cookie=ck); ok("a stored maker's password is replaced at the next visit", M() == pw)
    r = [w.ask("/net.htm?" + q, cookie=ck)[0] for q in ("webpwd=ABCDEFGHJKLMNP", "appwd=short", "appwd=password", "otapwd=1", "stpwd=password", "stpwd=1234567", "apssid=x&appwd=ok-long-enough&appwd=1", "login=password&webpwd=password")]; ok("weak passwords and a new settings password are refused", r == [400] * 8 and w.h.h_stored() == 0 and M() == pw)
    r = [w.ask("/net.htm?" + q, cookie=ck)[0] for q in ("appwd=ABCDEFGHJKLMNP", "stpwd=home-wifi", "webpwd=&appwd=")]; ok("proper ones pass, empty fields are ignored", r == [200] * 3 and w.h.h_stored() == 2)
    r = w.ask("/net.htm?logout=1", cookie=ck); ok("its log-out button logs out of the telescope", "Log in" in r[1] and w.ask("/net.htm", cookie=ck)[0] == 403); w.srv.shutdown()
    v = L.Web(d, None); v.h.h_master.restype = C.c_char_p; a = v.h.h_master().decode(); ok("without a factory record it is a random one", a != "password" and len(a) == 30 and v.ask("/net.htm?login=" + a)[0] == 403); v.srv.shutdown()
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8"); d = tempfile.mkdtemp(); L.build(d); TS.build(d); link(d); mount(d); network(d)
    print("RESULT", f"{L.bad} failed" if L.bad else "all pass"); sys.stdout.flush(); os._exit(L.bad != 0)
