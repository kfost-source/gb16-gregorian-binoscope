"""test_page.py [seed,scenario ...] -- the finished page, driven from the first question to the last go-to by a robot observer (robot.js),
in headless Chrome with a clock of its own.  Each run posts its result to a small server on this PC.  Four at a time."""
import http.server, os, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); B = os.environ.get("BROWSER_EXE", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
LIMIT = float(os.environ.get("LIMIT_S", "60")); got = {}
clock, robot = open(os.path.join(H, "robot.js"), encoding="utf-8").read().split("//SPLIT")
page = open(os.path.join(H, "../out/star_align.html"), encoding="utf-8").read().replace("<head>", "<head><script>" + clock + "</script>", 1).replace("</body>", "<script>" + robot + "</script></body>").encode()
class Q(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(page if self.path == "/" else b"")
    def do_POST(self): got[self.path[1:]] = self.rfile.read(int(self.headers["Content-Length"])).decode("utf8", "replace"); self.send_response(204); self.end_headers()
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Q); threading.Thread(target=srv.serve_forever, daemon=True).start()
def run(a):
    d = tempfile.mkdtemp(prefix="sa_"); t0 = time.time()
    p = subprocess.Popen([B, "--headless", "--disable-gpu", "--no-first-run", "--window-size=420,900", "--remote-debugging-port=0", "--user-data-dir=" + d, f"http://127.0.0.1:{srv.server_port}/#{a}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    while a not in got and time.time() - t0 < LIMIT: time.sleep(0.1)
    p.terminate(); p.wait(); shutil.rmtree(d, ignore_errors=True)
    return f"{got.get(a, f'FAIL {a}: no result in {LIMIT:.0f} s')}   ({time.time() - t0:.0f} s)"
sys.stdout.reconfigure(encoding="utf8")
with ThreadPoolExecutor(4) as ex: out = list(ex.map(run, sys.argv[1:] or [f"{s},{s % 3}" for s in range(1, 13)]))
print("\n".join(out)); n = sum(o.startswith("PASS") for o in out); print(f"RESULT {n} of {len(out)}"); sys.exit(n != len(out))
