# takes parts out of the assembly STEP file: drops their occurrence and everything only they use
import re,sys,time
src,dst,names=sys.argv[1],sys.argv[2],sys.argv[3:]
t0=time.time();T=open(src,encoding='latin1').read();a=T.index('DATA;')+5;b=T.rindex('ENDSEC;')
head,body,tail=T[:a],T[a:b],T[b:]
ents={};order=[]
for m in re.finditer(r"#(\d+)\s*=((?:[^;']|'(?:[^']|'')*')*);",body):
    k=int(m.group(1));ents[k]=(m.start(),m.end());order.append(k)
print('entities',len(ents),round(time.time()-t0),'s')
rf=re.compile(r'#(\d+)');st=re.compile(r"'(?:[^']|'')*'")
def refs(k):
    s,e=ents[k];q=body[s:e];q=q[q.index('=')+1:]
    return {int(i) for i in rf.findall(st.sub('',q))}
users={}
for k in order:
    for r in refs(k): users.setdefault(r,[]).append(k)
print('graph',round(time.time()-t0),'s')
dead=set();P={}
def grab(k): s,e=ents[k];return body[s:e]
for n in names:
    pr=[k for k in order if re.search(r"=\s*PRODUCT\('%s'"%re.escape(n),grab(k))] if len(P)==0 or n not in P else []
    assert len(pr)==1,(n,pr)
    # everything that points at the product, upwards, until a list shared with other parts
    todo=[pr[0]];up=set()
    while todo:
        k=todo.pop()
        if k in up: continue
        up.add(k)
        for u in users.get(k,[]):
            h=grab(u);kind=re.search(r'=\s*\(?\s*([A-Z_]+)',h).group(1);print(n,kind) if len(up)<60 else None
            todo.append(u)
    print(n,'users up',len(up));assert len(up)<200
    dead|=up
# downwards: what is used only by dead things; the colour of a part (styled item and its list) points at the geometry from above
kind=lambda k:re.search(r'=\s*\(?\s*([A-Z_]+)',grab(k)).group(1)
while True:
    todo=list(dead);n0=len(dead)
    while todo:
        k=todo.pop()
        for r in refs(k):
            if r not in dead and all(u in dead for u in users.get(r,[])): dead.add(r);todo.append(r)
    for k in list(dead):
        if kind(k)!='ADVANCED_BREP_SHAPE_REPRESENTATION': continue
        for r in refs(k):
            if r in dead or not kind(r).endswith('BREP') : continue
            for u in users[r]:
                if u in dead: continue
                assert kind(u)=='STYLED_ITEM',kind(u);dead.add(u)
                for w in users.get(u,[]):
                    assert kind(w).startswith('MECHANICAL_DESIGN'); assert refs(w)<=dead|refs(k),'shared colour list'; dead.add(w)
    if len(dead)==n0: break
print('dead',len(dead))
more=set()
for k in dead:
    for u in users.get(k,[]):
        if u not in dead: more.add(u)
print('live things that point at dead ones',[(u,grab(u)[:160]) for u in more][:20])
import json;json.dump([sorted(dead),sorted(more)],open('/root/w/bom/step_dead.json','w'))
if not more:
    out=[];p=0
    for s,e in sorted(ents[k] for k in dead): out.append(body[p:s].rstrip('\r\n') if 0 else body[p:s]);p=e+(1 if body[e:e+1]=='\n' else 0)
    out.append(body[p:]);open(dst,'w',encoding='latin1').write(head+''.join(out)+tail);print('written',round(time.time()-t0),'s')
