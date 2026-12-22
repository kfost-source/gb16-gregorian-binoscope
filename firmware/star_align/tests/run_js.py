"""run_js.py page.html [hash ...] -- runs a test page in headless Edge or Chrome, one process per hash, side by side (four at most),
and prints what the page wrote to <pre id=out>.  Exit code 1 if a page wrote FAIL or nothing."""
import html, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
B = next(p for p in [os.environ.get("BROWSER_EXE", ""), r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                     shutil.which("chromium") or ""] if p and os.path.exists(p))
page = "file:///" + os.path.abspath(sys.argv[1]).replace("\\", "/").replace(" ", "%20")
def run(h):
    d = tempfile.mkdtemp(prefix="sa_")
    try:
        r = subprocess.run([B, "--headless", "--disable-gpu", "--no-first-run", "--user-data-dir=" + d, "--dump-dom", page + ("#" + h if h else "")], capture_output=True, timeout=280)
        m = re.search(r'<pre id="?out"?>(.*?)</pre>', r.stdout.decode("utf8", "replace"), re.S)
        return html.unescape(m.group(1)) if m else "FAIL: no output\n" + r.stderr.decode("utf8", "replace")[-600:]
    except subprocess.TimeoutExpired: return "FAIL: timeout"
    finally: shutil.rmtree(d, ignore_errors=True)
with ThreadPoolExecutor(4) as ex: out = list(ex.map(run, sys.argv[2:] or [""]))
sys.stdout.reconfigure(encoding="utf8")
for o in out: print(o)
sys.exit(1 if any("FAIL" in o or not o.strip() for o in out) else 0)
