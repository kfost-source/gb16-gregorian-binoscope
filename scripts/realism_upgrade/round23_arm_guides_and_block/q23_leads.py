import sys;sys.path.insert(0,'/root/w/pc/scripts/realism_upgrade/round18_tray_and_mains')
import FreeCAD as A,Part,json,numpy as np,glob,math,os,MeshPart,cablelib as cl
D='/root/w/r16/mods/r23/';os.makedirs(D,exist_ok=True);R={}
for f in glob.glob('/root/w/tmp/route23_*.json'):R.update(json.load(open(f)))
d=A.openDocument('/root/w/out9/GB16_Binocular_Telescope.FCStd');J=json.load(open('/root/w/tmp/cc23.json'));META={}
for n,X in sorted(R.items()):
    o=next(q for q in d.Objects if q.Label==n);C0=np.array(J[n]['C']);G=np.array(J[n]['glob']).reshape(4,4);X=(np.array(X)-G[:3,3])@G[:3,:3]
    if n=='Cbl_Tube_Fork' or np.linalg.norm(cl.resample(C0,n=len(X)-1)-X,axis=1).max()>.3:pass
    else:print('same',n);continue
    X=cl.gentle_smooth(X,2,6);m=max(20,int(cl.arclen(X)[-1]/2.6));P=cl.resample(X,n=m);P[0]=C0[0];P[-1]=C0[-1]
    # radius as before: tube_solid(r) gives volume pi r^2 L
    s=cl.tube_solid(P,J[n]['r']);v0=o.Shape.Volume;s.exportBrep(D+n+'.brep')
    q=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=math.radians(14),Relative=False);p,t=q.Topology
    np.savez(D+n+'.npz',v=np.array([(x.x,x.y,x.z)for x in p],'f4'),t=np.array(t,'i4'))
    par=o.getParentGeoFeatureGroup().Name
    pr=dict(Mass_kg=round(o.Mass_kg*s.Volume/v0,5),Material=o.Material,Assembly=o.Assembly,Note=getattr(o,'Note',''));
    if hasattr(o,'StandardPart'):pr['StandardPart']=o.StandardPart
    META[n]=dict(cont=par,group=par,props=pr,like=n,new=False)
    b=s.BoundBox;c=o.Shape.BoundBox;print('put',n,s.isValid(),len(s.Solids),'vol',round(v0),round(s.Volume),'box change',[round(x-y,1) for x,y in((b.XMin,c.XMin),(b.XMax,c.XMax),(b.YMin,c.YMin),(b.YMax,c.YMax),(b.ZMin,c.ZMin),(b.ZMax,c.ZMax))],'tris',len(t),round(o.Mass_kg,4),pr['Mass_kg'])
json.dump(META,open('/root/w/tmp/meta23c.json','w'),indent=1)
