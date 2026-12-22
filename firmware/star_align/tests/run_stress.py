"""run_stress.py [telescopes per case] -- the simulation of sim.js with faults the engine knows nothing about, one at a time and together.
Four browser processes side by side; writes ../out/stress.txt.  The faults are explained in sim.js."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
CASES = [("as assumed", ""), ("stops 20 arcsec to either side", "hyst=20"), ("stops 60 arcsec to either side", "hyst=60"), ("unknown bending 30 arcsec", "flex=30"), ("unknown bending 90 arcsec", "flex=90"),
         ("mount creeps 5 arcsec a minute", "creep=5"), ("mount creeps 20 arcsec a minute", "creep=20"), ("mirrors shift 60 arcsec midway", "jump=60"), ("mirrors shift 240 arcsec midway", "jump=240"),
         ("encoder errors doubled", "enc=2"), ("encoder errors x4", "enc=4"), ("unsteady taps, 0.5 s spread", "react=0.5"), ("one side tapped 0.5 s later", "skew=0.5"), ("phone clock 60 s off", "clock=60"), ("phone clock 10 min off", "clock=600"),
         ("position 1 degree off", "site=1"), ("naked-eye answer 6 degrees off", "sight=6"), ("wrong group named half the time", "wrong=0.5"),
         ("rough night: all at a moderate size", "hyst=20+flex=30+creep=5+jump=30+enc=1.5+react=0.25+clock=10+sight=4+wrong=0.15"),
         ("bad night: all large", "hyst=60+flex=60+creep=10+jump=60+enc=2+react=0.4+clock=60+sight=5+wrong=0.3")]
# every process takes a share of the telescopes of every case
jobs = [";".join(f"star,{101 + 7 * i + 1000 * p},{n // 4},{f}" for i, (_, f) in enumerate(CASES)) for p in range(4)]
r = subprocess.run([sys.executable, os.path.join(H, "run_js.py"), os.path.join(H, "sim.html")] + jobs, capture_output=True, text=True, encoding="utf8")
L = [json.loads(l) if l.startswith("{") else print(l[:300]) for l in r.stdout.splitlines()]; L = [l for l in L if l]; assert len(L) == 4 * len(CASES), (len(L), r.stderr[-300:])
q = lambda v, p: sorted(v)[min(len(v) - 1, int(p * len(v)))] if v else float("nan")
T = [f"{'case':38s}{'95 % after 4':>13s}{'after 6':>9s}{'after 10':>9s}{'screen, 6':>10s}{'inside it':>10s}{'in 17.6':>8s}{'in 8.2':>8s}{'right star':>12s}{'gave up':>8s}"]
for i, (name, _) in enumerate(CASES):
    o = [L[p * len(CASES) + i] for p in range(4)]; E = lambda k: [x for d in o for x in d["err"].get(f"edge {k}", [])]; e = E(6); N = sum(d["nights"] for d in o); fails = [f for d in o for f in d["fails"]]
    pr = [x for d in o for x in d['pred'].get('edge 6', [])]; inside = 100 * sum(x < pr[j // 40] for j, x in enumerate(e)) / max(1, len(e))
    wrong = sum(f.startswith("wrong star") for f in fails)
    T.append(f"{name:38s}{q(E(4), .95):13.2f}{q(e, .95):9.2f}{q(E(10), .95):9.2f}{q(pr, .5):10.2f}{inside:9.1f}%{100 * sum(x < 8.8 for x in e) / max(1, len(e)):7.1f}%{100 * sum(x < 4.1 for x in e) / max(1, len(e)):7.1f}%"
             f"{sum(d['idOk'] for d in o):7d}/{N:<4d}{sum(f == 'gave up' for f in fails):8d}" + (f"   {wrong} WRONG STAR ACCEPTED" if wrong else ""))
t = "GO-TO ERROR, arcmin, first night, with faults the engine does not know about\n" + "\n".join(T); print(t); open(os.path.join(H, "../out/stress.txt"), "w").write(t + "\n")
