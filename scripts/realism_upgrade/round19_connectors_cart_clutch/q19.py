"""Round 19: Glenair HiPer-D connectors (arms and tube), lifting lugs on the housing, tighter altitude clutch.
T = telescope upright (y_file=y+11.1, z_file=z-1259.3), W = fork (y_file=y+330, z_file=z-790). Built for the left side, mirrored in x for the right.
Connector sizes: quick-release/connectors/README.md (read from the maker's drawings); (*) = estimate."""
import sys;sys.path.insert(0,'/root/w/scripts')
import FreeCAD as A,Part,json,math,os,glob,shutil,numpy as np,MeshPart
V=A.Vector;S0='/root/w/s19/';P=json.load(open(S0+'parts.json'));D='/root/w/r16/mods/r19/';os.makedirs(D,exist_ok=True)
for f in glob.glob(D+'*'):os.remove(f)
META={};OFF=dict(T=V(0,11.1,-1259.3),W=V(0,330,-790),N=V());CONT=dict(T='OTA_Origin',W='AZ_Axis')
DEN=dict(alu_black=2.7,alu_natural=2.7,steel=7.9,delrin_black=1.42,chrome=2.75,gold_pin=8.9,wire_red=2.7)
def raw(n):s=Part.Shape();s.importBrep(S0+'brep/'+n+'.brep');return s
def shp(n,f):s=raw(n);s.translate(OFF[f]*-1);return s
def solid(s):return s.Solids[0] if len(s.Solids)==1 else s
def mir(s):return s.mirror(V(),V(1,0,0))
def xc(r,x0,x1,y=0,z=1500):return Part.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
def yc(r,x,y0,y1,z):return Part.makeCylinder(r,y1-y0,V(x,y0,z),V(0,1,0))
def zc(r,x,y,z0,z1):return Part.makeCylinder(r,z1-z0,V(x,y,z0),V(0,0,1))
def box(x0,x1,y0,y1,z0,z1):return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def loft(a,b):return Part.makeLoft([Part.makePolygon([V(*q)for q in l]+[V(*l[0])])for l in(a,b)],True,True)
def fuse(l):
    s=l[0].multiFuse(l[1:])
    try:s=s.removeSplitter()
    except Exception:pass
    return s
def M(o,zd,xd):
    z=V(*zd);x=V(*xd);y=z.cross(x);return A.Matrix(x.x,y.x,z.x,o[0],x.y,y.y,z.y,o[1],x.z,y.z,z.z,o[2],0,0,0,1)
def at(s,m):s=s.copy();s.transformShape(m,True);return s
def emit(n,s,cont,mat,note,mass,std,asm,like,new):
    s=solid(s);s.exportBrep(D+n+'.brep');q=MeshPart.meshFromShape(Shape=s,LinearDeflection=min(.2,max(.02,s.BoundBox.DiagonalLength*.0006)),AngularDeflection=math.radians(12),Relative=False)
    p,t=q.Topology;np.savez(D+n+'.npz',v=np.array([(x.x,x.y,x.z)for x in p],'f4'),t=np.array(t,'i4'))
    pr=dict(Mass_kg=round(mass,5),Material=mat,Assembly=asm,Note=note)
    if std is not None:pr['StandardPart']=std
    META[n]=dict(cont=cont,group=cont,props=pr,like=like,new=new);b=s.BoundBox
    print('put',n,'NEW' if new else '','ok' if s.isValid() else 'INVALID',len(s.Solids),'kg',round(mass,4),[round(x,1)for x in(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)],flush=True)
def put(n,s,f,mat=None,like=None,note=None,std=None,mass=None,asm=None,add=None):
    o=P.get(n);l=o or P[like];mat=mat or l['mat']
    note=note if note is not None else l['note'] if o else ''
    if add:note=(note+'; ' if note else '')+add
    if mass is None:mass=o['mass']*s.Volume/raw(n).Volume if o and mat==o['mat'] and not mat.startswith(('chrome','delrin')) else s.Volume*1e-6*DEN[mat]
    s=s.copy();s.translate(OFF[f]);cont=(o or l)['cont'] if f=='N' else CONT[f]
    emit(n,s,cont,mat,note,mass,std,asm or l['asm'],like or n,o is None)
def two(n,s,f,**k):
    """n has %s for the side"""
    lk=k.pop('like',None)
    for S,g in(('L',lambda q:q),('R',mir)):put(n%S,g(s),f,like=(lk%S if lk and '%s' in lk else lk),**k)
exec(open('/root/w/scripts/q19_conn.py').read())
exec(open('/root/w/scripts/q19_lift.py').read())
mm=json.load(open('/root/w/r16/mods/r18/meta.json'))['parts']['Cbl_Mains'];mm['new']=False;META['Cbl_Mains']=mm      # laid on the grass again from the CAD shape, not from the already laid mesh
for e in('.brep','.npz'):shutil.copy('/root/w/r16/mods/r18/Cbl_Mains'+e,D)
for n,k,a,b in(('Cbl_Tube_Twist','Note','24 cores as a loose','26 wires as a loose'),('Alt_WormWheel','StandardPart','tin bronze CuSn12,','tin bronze CuSn12Ni2 (centrifugally cast),')):
    assert a in META[n]['props'][k];META[n]['props'][k]=META[n]['props'][k].replace(a,b)
json.dump(dict(parts=META,remove=['Scr_Spindle_4_L']),open(D+'meta.json','w'),indent=1);print(len(META),'parts, new',sum(m['new'] for m in META.values()))
