import json, numpy as np, collections
C=json.load(open("cur.json"))["parts"]; P=json.load(open("pre.json"))["parts"]
sh=[];odd=[]
for n,v in C.items():
    if n in P and v["ota"]:
        d=np.array(v["c"])-np.array(P[n]["c"])
        if np.linalg.norm(d)>1e-3:
            if abs(d[1]-4.3)<2e-3 and abs(d[0])<2e-3 and abs(d[2])<2e-3: sh.append(n)
            else: odd.append((n,[round(x,3) for x in d]))
print("shifted +4.3:",len(sh)); print(collections.Counter(str(C[n]["par"]) for n in sh))
print("odd:",len(odd)); [print(o) for o in odd[:60]]
new=[n for n in C if n not in P and C[n]["ota"]]
print("new in OTA:",collections.Counter(str(C[n]["par"]) for n in new))
json.dump(sh,open("shift43.json","w"))
