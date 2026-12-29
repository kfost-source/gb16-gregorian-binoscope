import sys,os,json,glob,itertools
import FreeCAD as A,Part
V=A.Vector;S0='/root/w/s19/';P=json.load(open(S0+'parts.json'));P.pop('Scr_Spindle_4_L',0);D='/root/w/r16/mods/r19/';M=json.load(open(D+'meta.json'))['parts']
part,of=int(os.environ.get('K',0)),int(os.environ.get('N',1))
def g(n):
    f=D+n+'.brep';new=n in M;s=Part.Shape();s.importBrep(f if new else S0+'brep/'+n+'.brep');c=M[n]['cont'] if new else P[n]['cont']
    if c=='OTA_Origin':s.translate(V(0,-11.1,1259.3-0))         # upright script frame
    elif c=='AZ_Axis':s.translate(V(0,-330,790))
    else:s.transformShape(A.Matrix(*P[n]['g']),True)
    return s
# telescope level: T (y up?) is the q-frame: tube frame = fork frame when the tube looks along +z? the two script frames share the axis at y=0 z=1500 with x across
S={};names=sorted(set(P)|set(M))
def reg(n):
    c=(M.get(n) or P.get(n))['cont'];return c
mv={n for n in names if reg(n)=='OTA_Origin'};aw={n for n in names if reg(n)=='AZ_Axis'}
bb={}
def sh(n):
    if n not in S:S[n]=g(n);bb[n]=S[n].BoundBox
    return S[n]
def ov(a,b,tol=.3):
    A_,B_=sh(a),sh(b)
    if not bb[a].intersect(bb[b]):return 0
    try:return A_.common(B_).Volume
    except Exception as e:return -1
SK=os.environ.get('ONLY');new=[n for n in sorted(M) if not n.startswith(('Lift','Scr_LiftLug'))]
new=[n for n in new if (n in SK.split(',') if SK else not n.startswith(('Housing','Cbl','Fork_Cross','Alt_WormW','Alt_ClutchK','Alt_DriveH')))]
for i,n in enumerate(new):
    if i%of!=part:continue
    pool=mv if n in mv else aw
    for m in sorted(pool):
        if m==n or (m in M and m<n and m in new):continue
        v=ov(n,m)
        if abs(v)>.4:c=sh(n).common(sh(m)).BoundBox;print('OV',n,m,round(v,1),[round(q,1)for q in(c.XMin,c.XMax,c.YMin,c.YMax,c.ZMin,c.ZMax)],flush=True)
