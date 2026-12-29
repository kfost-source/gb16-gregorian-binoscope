"""Round 21: lifting frame with the weld sizes of drawing GB16-MEC-138 (16 parts changed, 7 new) and the note of the clutch stop shim. Shapes of the frame in the frame of Lifting_Frame."""
import FreeCAD as A,Part,json,math,os,glob,shutil,numpy as np,MeshPart
S='/mnt/project-files/housing-lift/weld-change/';M='/root/w/r16/mods/';D=M+'r21/';os.makedirs(D,exist_ok=True);[os.remove(f) for f in glob.glob(D+'*')];META={}
Z=json.load(open(S+'parts.json'));O=json.load(open(M+'r19x/meta.json'))['parts']
def bb(s):x=s.BoundBox;return [round(z,1)for z in(x.XMin,x.XMax,x.YMin,x.YMax,x.ZMin,x.ZMax)]
allp={}
for n in O:
    if n.startswith('LiftFrame_'):q=Part.Shape();q.importBrep(M+'r19x/'+n+'.brep');allp[n]=(q,O[n]['props']['Mass_kg'])
for n,z in Z.items():
    s=Part.Shape();s.importBrep(S+n+'.brep');s.exportBrep(D+n+'.brep')
    q=MeshPart.meshFromShape(Shape=s,LinearDeflection=.1,AngularDeflection=math.radians(12),Relative=False);p,t=q.Topology
    np.savez(D+n+'.npz',v=np.array([(x.x,x.y,x.z)for x in p],'f4'),t=np.array(t,'i4'))
    new=n not in O;assert new==(z['status']=='new'),n
    META[n]=dict(cont='Lifting_Frame',group='Lifting_Frame',props=dict(Mass_kg=z['mass'],Material=z['mat'],Assembly='Lifting_Frame',Note=z['note'],StandardPart=z['std']),like=None if new else n,new=new)
    print(n,'new' if new else bb(allp[n][0]),'->',bb(s),s.isValid(),len(s.Solids),flush=True);allp[n]=(s,z['mass'])
n='Alt_ClutchStopShim';m=json.load(open(M+'r19/meta.json'))['parts'][n];nt=m['props']['Note'];a='1.75 mm free travel less the shim; 0.05-0.57 mm covers facing friction +-15 % [EST]; for the setting of 37.0 to 38.4 N.m the set runs from 0.05 to 0.65 mm, about 0.40 mm expected'
assert a in nt;m['props']['Note']=nt.replace(a,'1.90 mm free travel less the shim; a set of 0.05-0.65 mm covers facing friction +-15 % [EST] at the setting of 37.0 to 38.4 N.m, about 0.40 mm expected');META[n]=m
for e in('.brep','.npz'):shutil.copy(M+'r19/'+n+e,D+n+e)
json.dump(dict(parts=META,remove=[]),open(D+'meta.json','w'),indent=1)
print('frame',len(allp),'parts',round(sum(v[1]for v in allp.values()),4),'kg')
N=sorted(allp);B={n:allp[n][0].BoundBox for n in N};k=0
for i,a in enumerate(N):
    for b in N[:i]:
        if B[a].intersect(B[b]) and (a in Z or b in Z):
            v=allp[a][0].common(allp[b][0]).Volume
            if v>.5:print('OVERLAP',a,b,round(v,2));k+=1
print('overlaps',k)
