"""Round 19 accessories, hidden in both models: transfer cart (cad/gb16_cart_revN.py) and lifting frame (housing-lift/parts), each in a container of its own beside the telescope."""
import FreeCAD as A,Part,json,math,os,glob,csv,numpy as np,MeshPart
V=A.Vector;D='/root/w/r16/mods/r19x/';os.makedirs(D,exist_ok=True);[os.remove(f) for f in glob.glob(D+'*')]
META={};SX=-2600.0;H=1564.0
def emit(n,s,cont,mat,note,mass,std,asm):
    s.exportStep('/tmp/x.step');s=Part.Shape();s.read('/tmp/x.step')      # FreeCAD could not reopen seven of the original shapes from its own file
    s=s.Solids[0] if len(s.Solids)==1 else s
    s.exportBrep(D+n+'.brep');q=MeshPart.meshFromShape(Shape=s,LinearDeflection=min(.2,max(.03,s.BoundBox.DiagonalLength*.0006)),AngularDeflection=math.radians(12),Relative=False);p,t=q.Topology
    np.savez(D+n+'.npz',v=np.array([(x.x,x.y,x.z)for x in p],'f4'),t=np.array(t,'i4'));META[n]=dict(cont=cont,group=cont,props=dict(Mass_kg=round(mass,5),Material=mat,Assembly=asm,Note=note,StandardPart=std),like=None,new=True);assert s.isValid(),n
d=A.openDocument('/root/w/pc/cad/out/GB16_Cart_revN.FCStd')
for r in csv.DictReader(open('/root/w/pc/cad/out/BOM_Cart_revN.csv')):
    n=r['name']
    if n.startswith('Acc_'):continue
    mt='paint_graphite' if r['material']=='steel' else 'rubber_tyre' if 'Caster' in n else 'fabric_black' if 'Strap' in n else 'label_white' if n.startswith('Lbl') else 'delrin_white' if 'Pad' in n or 'DockV' in n else 'delrin_black'
    emit(n if n.startswith(('Cart','Lbl_L7_C')) else n+'_Cart',d.getObject(n).Shape.copy(),'Housing_Cart',mt,r['note'],float(r['mass_g'])/1000,r['standard'],'Housing_Cart')
HL='/mnt/project-files/housing-lift/parts/'
for n,z in json.load(open(HL+'parts.json')).items():
    if z['group']!='frame':continue
    s=Part.Shape();s.importBrep(HL+n+'.brep');emit(n,s,'Lifting_Frame',z['mat'],z['note'],z['mass'],z['std'],'Lifting_Frame')
YC,ZC=11.1,240.7      # altitude axis in the frame of the tube
C=dict(Housing_Cart=[1,0,0,SX,0,1,0,0,0,0,1,0,0,0,0,1],Lifting_Frame=[1,0,0,SX,0,0,-1,ZC,0,1,0,H-YC,0,0,0,1])
json.dump(dict(parts=META,remove=[],containers=C),open(D+'meta.json','w'),indent=1);print(len(META),'accessory parts',round(sum(m['props']['Mass_kg'] for m in META.values() if m['cont']=='Lifting_Frame'),3),round(sum(m['props']['Mass_kg'] for m in META.values() if m['cont']=='Housing_Cart'),1))
