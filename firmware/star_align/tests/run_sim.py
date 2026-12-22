"""run_sim.py [mounts per process] -- the Monte Carlo of sim.js in four browser processes side by side; writes ../out/simulation.json and .txt"""
import json, math, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); n = int(sys.argv[1]) if len(sys.argv) > 1 else 50
J = lambda m, s, k: f"{m},{s},{k}"
jobs = [";".join([J("star", s, n), J("learn", 10 + s, n // 3), J("eye", 20 + s, n // 3), J("present", 30 + s, n)]) for s in range(1, 5)]
r = subprocess.run([sys.executable, os.path.join(H, "run_js.py"), os.path.join(H, "sim.html")] + jobs, capture_output=True, text=True, encoding="utf8")
E, P, T, tot = {}, {}, {}, {}
for l in r.stdout.splitlines():
    if not l.startswith("{"): print(l[:400]); continue
    o = json.loads(l)
    for src, dst in ((o["err"], E), (o["pred"], P), (o["time"], T)):
        for k, v in src.items(): dst.setdefault(k, []).extend(v)
    t = tot.setdefault(o["mode"], dict(fails=[], sweepT=[]))
    for k, v in o.items():
        if k in ("fails", "sweepT"): t[k] += v
        elif k == "surpriseBig": a, b = map(int, v.split(" of ")); t["surprise>14"] = t.get("surprise>14", 0) + a; t["added"] = t.get("added", 0) + b
        elif isinstance(v, (int, float)) and k != "seed": t[k] = t.get(k, 0) + v
q = lambda v, p: sorted(v)[min(len(v) - 1, int(p * len(v)))]
out, L = {}, []
L.append("GO-TO ERROR, arcmin, 40 random targets a telescope between 15 and 80 degrees altitude (field of the 40, 32 and 24 mm eyepieces 17.6, of the 10 mm 8.2 arcmin across)")
L.append(f"{'alignment':20s}{'telescopes':>11s}{'rms':>7s}{'50 %':>7s}{'95 %':>7s}{'99 %':>7s}{'worst':>7s}{'in 17.6':>9s}{'in 8.2':>8s}{'screen says 95 %':>18s}{'time':>8s}")
for k in sorted(E, key=lambda k: (k.split(" ")[0] != "present", k.split(" ")[0], int(k.split(" ")[1]))):
    e = E[k]; d = dict(telescopes=len(e) // 40, rms=math.sqrt(sum(x * x for x in e) / len(e)), p50=q(e, .5), p95=q(e, .95), p99=q(e, .99), worst=max(e), in176=sum(x < 8.8 for x in e) / len(e), in82=sum(x < 4.1 for x in e) / len(e))
    if k in P: d["predicted95"] = q(P[k], .5); d["minutes"] = q(T[k], .5) / 60
    out[k] = d
    L.append(f"{k:20s}{d['telescopes']:11d}{d['rms']:7.2f}{d['p50']:7.2f}{d['p95']:7.2f}{d['p99']:7.2f}{d['worst']:7.2f}{100*d['in176']:8.1f}%{100*d['in82']:7.1f}%" + (f"{d['predicted95']:18.2f}{d['minutes']:6.1f} min" if k in P else ""))
for m, t in tot.items():
    s = t.pop("sweepT"); f = t.pop("fails"); t["sweep_s_median"], t["sweep_s_95"] = (round(q(s, .5)), round(q(s, .95))) if s else (0, 0)
    t["fails"] = {x: f.count(x) for x in sorted(set(f))}; L.append(f"{m}: " + json.dumps(t))
os.makedirs(os.path.join(H, "../out"), exist_ok=True)
json.dump(dict(errors=out, counts=tot), open(os.path.join(H, "../out/simulation.json"), "w"), indent=1); txt = "\n".join(L); open(os.path.join(H, "../out/simulation.txt"), "w").write(txt + "\n"); print(txt)
