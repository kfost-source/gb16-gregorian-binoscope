"""Round 22: truck and lifting bar for the pier unit (hidden groups, shapes in world coordinates of the telescope on its feet with the column down, moved aside by the group), two M12 threads with plugs in the cross-beam."""
import FreeCAD as A,Part,json,math,os,glob,numpy as np,MeshPart
S='/mnt/project-files/pier-lift/final/parts/';D='/root/w/r16/mods/r22/';os.makedirs(D,exist_ok=True);[os.remove(f) for f in glob.glob(D+'*')];META={};P=json.load(open(S+'parts.json'))
d=A.openDocument('/root/w/out8/GB16_Binocular_Telescope.FCStd');X=d.Fork_CrossBeam
MAT=dict(alu='alu_natural',steel='steel',rubber='rubber',pom='delrin_black',strap='fabric_black')
BLUE=('PierTruck_Socket','PierTruck_CrossTube','PierTruck_AxlePlate','PierTruck_Toe','PierTruck_Frame','PierTruck_Rung','PierBar_Tube')
for n,z in P.items():
    s=Part.Shape();s.importBrep(S+n+'.brep');g=z['group'];mat=MAT[z['mat']]
    if n=='PierTruck_Welds':mat='weld_bead'
    if 'Tyre' in n:mat='rubber_tyre'
    if n=='PierTruck_Latch_Lever':mat='wire_red'
    if 'Grip' in n:mat='rubber_grip'
    if 'Catch' in n:mat='alu_black'
    if n.startswith(BLUE):mat='cap_blue'
    cont=dict(truck='Pier_Truck',bar='Pier_LiftingBar',beam='AZ_Axis')[g];nt=z['note'];new=True;like=None;asm=cont;mass=z['mass']
    if g=='beam':
        asm='Fork';like='Fork_ArmLatch_Ledge_L1'
        if n=='Fork_CrossBeam':new=False;like=n;mat=X.Material;asm=X.Assembly;nt=X.Note+'; '+nt.replace('ADD TO NOTE: ','')+' (round 22)'
    st=s.copy();st.exportStep('/tmp/y.step');q=Part.Shape();q.read('/tmp/y.step');q=q.Solids[0] if len(q.Solids)==1 else q
    if q.isValid() and abs(q.Volume/s.Volume-1)<1e-4 and n!='Fork_CrossBeam':s=q
    s.exportBrep(D+n+'.brep');q=MeshPart.meshFromShape(Shape=s,LinearDeflection=.05 if n=='Fork_CrossBeam' else min(.2,max(.03,s.BoundBox.DiagonalLength*.0006)),AngularDeflection=math.radians(12),Relative=False);p,t=q.Topology
    np.savez(D+n+'.npz',v=np.array([(x.x,x.y,x.z)for x in p],'f4'),t=np.array(t,'i4'))
    pr=dict(Mass_kg=mass,Material=mat,Assembly=asm,Note=nt)
    if z['std'] or new:pr['StandardPart']=z['std']
    META[n]=dict(cont=cont,group=cont,props=pr,like=like,new=new);b=s.BoundBox;print(n,s.isValid(),len(s.Solids),mat,len(t),[round(v)for v in(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)])
C=dict(Pier_Truck=[1,0,0,-3900.0,0,1,0,0,0,0,1,0,0,0,0,1],Pier_LiftingBar=[1,0,0,-3900.0,0,1,0,1200,0,0,1,0,0,0,0,1])
json.dump(dict(parts=META,remove=[],containers=C),open(D+'meta.json','w'),indent=1);print(len(META),META['Fork_CrossBeam']['props'],META['Fork_LiftPlug_L']['props'],{c:(sum(m['cont']==c for m in META.values()),round(sum(m['props']['Mass_kg']for m in META.values() if m['cont']==c),3)) for c in C})
