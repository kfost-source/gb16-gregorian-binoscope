import json,sys
O=json.load(open('/root/w/gbb.json'));P=json.load(open('/root/w/parts.json'))
q=list(map(float,sys.argv[1].split(',')));c=sys.argv[2] if len(sys.argv)>2 else None
for n,o in sorted(O.items()):
    b=o['bb']
    if c and not P[n]['cont'].startswith(c):continue
    if b[1]>=q[0] and b[0]<=q[1] and b[3]>=q[2] and b[2]<=q[3] and b[5]>=q[4] and b[4]<=q[5]:print(n,[round(v,1) for v in b],P[n]['note'][:140])
