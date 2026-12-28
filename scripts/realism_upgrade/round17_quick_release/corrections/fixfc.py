# text properties only: rewrites Document.xml inside the FCStd, every other member is copied byte for byte
import zipfile,re,sys,html
sys.path.insert(0,'/root/w/bom'); from fixmap import S,N,DROP
src='/root/w/out/GB16_Binocular_Telescope.FCStd';dst='/root/w/out2/GB16_Binocular_Telescope.FCStd'
zi=zipfile.ZipFile(src);x=zi.read('Document.xml').decode('utf8');n=0
def setp(b,p,v):
    q=re.compile(r'(<Property name="%s" type="App::PropertyString"[^>]*>\s*<String value=")[^"]*(")'%p); v=html.escape(v,quote=True)
    if q.search(b): return q.sub(lambda m:m.group(1)+v+m.group(2),b,1)
    if p=='StandardPart':
        m=re.search(r'\s*<Property name="Note" type="App::PropertyString"[^>]*>.*?</Property>',b,re.S); add=re.sub(r'value="[^"]*"',lambda _:'value="%s"'%v,m.group(0).replace('name="Note"','name="StandardPart"'),1); b=b[:m.end()]+add+b[m.end():]
        return re.sub(r'<Properties Count="(\d+)"',lambda k:'<Properties Count="%d"'%(int(k.group(1))+1),b,1)
    raise SystemExit(p)
for name in sorted(set(S)|set(N)):
    m=re.search(r'<Object name="%s"[^>]*>\s*<Properties.*?</Object>'%re.escape(name),x,re.S);assert m,name
    b=m.group(0)
    if name in S:b=setp(b,'StandardPart',S[name])
    if name in N:b=setp(b,'Note',N[name])
    x=x[:m.start()]+b+x[m.end():];n+=1
g=zi.read('GuiDocument.xml').decode('utf8')
for d in DROP:
    e=re.escape(d)
    for q,c in ((r'\s*<Dep Name="%s"/>'%e,None),(r'\s*<ObjectDeps Name="%s" Count="0"/>'%e,1),(r'\s*<Object type="Part::Feature" name="%s"[^>]*/>'%e,1),(r'\s*<Link value="%s"/>'%e,None),(r'\s*<Object name="%s">.*?</Object>'%e,1)):
        if c is None:   # keep the counts of the lists it leaves
            while True:
                m=re.search(q,x)
                if not m: break
                h=[k for k in re.finditer(r'(<ObjectDeps Name="[^"]*" |<LinkList )[cC]ount="(\d+)"',x[:m.start()])][-1]
                t=x[h.start():h.end()].replace('"%s"'%h.group(2),'"%d"'%(int(h.group(2))-1))
                x=x[:h.start()]+t+x[h.end():m.start()]+x[m.end():]
        else:
            x,k=re.subn(q,'',x,flags=re.S);assert k==1,(d,q,k)
    assert '"%s"'%d not in x
    g,k=re.subn(r'\s*<ViewProvider name="%s".*?</ViewProvider>'%e,'',g,flags=re.S);assert k==1
for t in ('<Objects Count="','<ObjectData Count="'):
    x,k=re.subn(re.escape(t)+r'(\d+)',lambda m:t+str(int(m.group(1))-len(DROP)),x);assert k==1,t
g,k=re.subn(r'(<ViewProviderData Count=")(\d+)',lambda m:m.group(1)+str(int(m.group(2))-len(DROP)),g);assert k==1
skip={d+'.Shape.brp' for d in DROP}
vp={i.filename for i in zi.infolist()}
print('members to look at',[i for i in vp if any(d in i for d in DROP)])
zo=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=6)
for i in zi.infolist():
    if i.filename in skip: continue
    zo.writestr(i,x.encode('utf8') if i.filename=='Document.xml' else g.encode('utf8') if i.filename=='GuiDocument.xml' else zi.read(i.filename),compress_type=i.compress_type)
zo.close();print(n,'parts')
