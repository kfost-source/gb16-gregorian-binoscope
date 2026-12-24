"""test_wifi.py -- the telescope's Wi-Fi never comes up with the maker's password (../gb16/gb16_sws_glue.cpp), and settings changed on the network page
reach the next start (../gb16/gb16_network_sws_glue.cpp).  The project's own code, compiled with g++ against a stand-in for Smart Web Server that was
written from its source.  Not tested here: a real radio, phone or ESP32."""
import ctypes as C, os, random, sys, tempfile
import test_login as L
from test_login import ok
LABEL = "AP GB16-00042 PSK-FOR-THE-PC-TEST 7"
class Unit(L.Web):
    def __init__(s, d, pw): super().__init__(d, pw); s.h.h_wifi.restype = C.c_char_p; s.pw = pw; s.ck = s.enter(pw)[1] if pw else ""
    def radio(s): return s.h.h_wifi().decode().splitlines()
    def off_on(s, bad="", home=1): s.up = s.h.h_restart(bad.encode(), home); return s.radio()
    def store(s, n, p, ap=1, sta=0, ch=7, ip=192): s.h.h_store(n.encode(), p.encode(), ap, sta, ch, ip)
    def page(s, q): return s.ask("/net.htm?" + q, cookie=s.ck)[0]
def checks(d):
    w = Unit(d, L.new()); ok("a new telescope starts with the name and password of its label", w.up == 1 and w.radio() == [LABEL], w.radio())
    r = []
    for p in ("password", "Password", "12345678", "", "short", "elevenchars"):
        for ap in (0, 1): w.store("GB16", p, ap); r.append(w.off_on())
    ok("a stored default, empty or short password is replaced, whether its Wi-Fi was on or off", all(x == [LABEL] for x in r), len(r))
    w.store("My scope", "a-password-of-mine", 0, 1); r = w.off_on(home=0); ok("home Wi-Fi with the maker's 'password' is not joined, and the telescope's own is on", r == ["AP My scope a-password-of-mine 7"], r)
    # through the page
    w = Unit(d, L.new())
    k = w.page("apssid=My+scope&appwd=a-password-of-mine&apch=3&apen=1&apip1=10"); a = w.radio(); b = w.off_on(); ok("name, password, channel and address from the page are used at the next start, not before", k == 200 and a == [LABEL] and b == ["AP My scope a-password-of-mine 3"] and w.h.h_ip() == 10, b)
    k = w.page("appwd=another-of-mine"); b = w.off_on(); ok("a new password sent without the name is kept too", k == 200 and b == ["AP My scope another-of-mine 3"], b)
    k = w.page("stssid=Home+net&stpwd=home-secret&staen=1&stadhcp=1"); b = w.off_on(); ok("home Wi-Fi switched on there is joined, next to the telescope's own", k == 200 and b == ["AP My scope another-of-mine 3", "home Home net home-secret"], b)
    b = w.off_on(home=0); ok("if it does not answer, the telescope's own Wi-Fi is there", w.up == 1 and b[0] == "AP My scope another-of-mine 3")
    k = w.page("stssid=Home+net&stpwd=&stadhcp=1"); b = w.off_on(); ok("and unticking it switches it off", k == 200 and b == ["AP My scope another-of-mine 3"], b)
    before = w.off_on(); bad = ["appwd=password", "appwd=short", "appwd=" + "x" * 32, "appwd=twelve-chars-%C3%A9", "apssid=x&appwd=a-password-of-mine", "apssid=x&apen=0", "apen=0", "apssid=" + "x" * 32 + "&apen=1", "stssid=" + "x" * 33, "stssid=x&stpwd=password&staen=1", "stssid=x&stpwd=1234567&staen=1", "stpwd=" + "x" * 64,
        "apch=0", "apch=12", "apch=-1", "apch=x", "apip1=0", "apip1=127", "apip1=224", "apip1=256", "apip2=1x", "apsn1=0", "apgw4=999", "apssid=x&apen=&apen=1"]
    r = [q for q in bad if w.page(q) != 400]; ok("weak passwords and settings that would lock the owner out are refused and change nothing", not r and w.off_on() == before, r or len(bad))
    v = Unit(d, L.new()); k = v.page("stssid=New+net&staen=1"); ok("home Wi-Fi cannot be switched on while its password is the maker's", k == 400 and v.off_on() == [LABEL])
    v.ask("/net.htm?appwd=a-password-of-mine&apssid=x&apen=1"); ok("without the login nothing can be changed", v.off_on() == [LABEL])
    # odd stores and radios
    v.store("x", "a-password-of-mine", 1, 0, 99, 0); b = v.off_on(); ok("a damaged channel and address are put right", b == ["AP x a-password-of-mine 7"] and v.h.h_ip() == 192, b)
    b = v.off_on(bad="x"); ok("if the radio refuses the owner's settings, it starts with the label's", v.up == 1 and b[-1] == LABEL, b)
    b = v.off_on(); ok("and tries the owner's again next time", b == ["AP x a-password-of-mine 7"])
    rnd = random.Random(2); n = 0
    for i in range(3000):
        v.store(rnd.choice(["", "GB16", "mine"]), rnd.choice(["", "password", "1", "Password", "12345678", "a-good-one-here"]), rnd.randrange(2), rnd.randrange(2), rnd.randrange(256), rnd.randrange(256)); b = v.off_on(rnd.choice(["", "", "mine"]), rnd.randrange(2))
        n += not (b and all(x.split(" ")[2] in ("PSK-FOR-THE-PC-TEST", "a-good-one-here") for x in b if x[:2] == "AP") and b[0][:2] == "AP" and not any(x[:4] == "home" for x in b))
    ok("3,000 random stores: own Wi-Fi always on, always with a proper password", n == 0)
    # no factory record, or one with a default in it
    u = Unit(d, None); ok("without a factory record there is no Wi-Fi at all", u.up == 0 and u.radio() == [] and u.off_on() == [])
    for key in ("psk", "web", "ota"):
        u = Unit(d, L.new()); u.h.h_factory(key.encode(), b"password"); u.off_on(); ok(f"a factory record with 'password' as {key} gives no Wi-Fi", u.up == 0 and u.radio() == [])
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8"); d = tempfile.mkdtemp(); L.build(d); checks(d)
    print("RESULT", f"{L.bad} failed" if L.bad else "all pass"); sys.stdout.flush(); os._exit(L.bad != 0)
