"""footprints and pads of the routed KiCad board -> board coordinates (kicad - (60, 40)), same form as the electronics json parts"""
import re, json, math, sys
src = open(sys.argv[1], encoding="utf-8").read()
def sexp(s):
    tok = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', s); st = [[]]
    for t in tok:
        if t == "(": st.append([])
        elif t == ")": x = st.pop(); st[-1].append(x)
        else: st[-1].append(t.strip('"') if t.startswith('"') else t)
    return st[0][0]
T = sexp(src); out = []
for fp in [x for x in T if isinstance(x, list) and x and x[0] == "footprint"]:
    at = next(x for x in fp if isinstance(x, list) and x[0] == "at"); X, Y = float(at[1]), float(at[2]); R = float(at[3]) if len(at) > 3 else 0.0
    ref = next((x[2] for x in fp if isinstance(x, list) and x[0] == "property" and x[1] == "Reference"), None)
    val = next((x[2] for x in fp if isinstance(x, list) and x[0] == "property" and x[1] == "Value"), None)
    layer = next(x[1] for x in fp if isinstance(x, list) and x[0] == "layer")
    pads = []
    for p in [x for x in fp if isinstance(x, list) and x[0] == "pad"]:
        pa = next(x for x in p if isinstance(x, list) and x[0] == "at"); px, py = float(pa[1]), float(pa[2])
        a = math.radians(R); qx = X + px * math.cos(a) + py * math.sin(a); qy = Y - px * math.sin(a) + py * math.cos(a)
        pads.append([p[1], round(qx - 60, 3), round(qy - 40, 3)])
    xs = [p[1] for p in pads] or [X - 60]; ys = [p[2] for p in pads] or [Y - 40]
    out.append(dict(ref=ref, value=val, footprint=fp[1].split(":")[-1], rot=R, layer=layer, pads=pads, box=[min(xs), min(ys), max(xs), max(ys)]))
json.dump(dict(parts=out), open(sys.argv[2], "w"), indent=0); print(len(out), "footprints")
