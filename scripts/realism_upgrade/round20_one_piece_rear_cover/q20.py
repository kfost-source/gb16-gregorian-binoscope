"""Round 20: the rear cover in one piece again (28 December 2026). The eyepiece window is 176 mm wide and reaches 68 mm higher, so the cover comes straight back over eyepieces, focus rings and clamp levers.
Shapes in the frame of OTA_Origin. The one-piece cover before the split of round 17 is the starting shape."""
import FreeCAD as A,Part,json,math,os,glob,numpy as np,MeshPart
V=A.Vector;B='/root/w/brep/';P0=json.load(open('/root/w/parts.json'));D='/root/w/r16/mods/r20/';os.makedirs(D,exist_ok=True);[os.remove(f) for f in glob.glob(D+'*')];META={}
def b(n):
    s=Part.Shape();s.importBrep(B+n+'.brep');return s
W=dict(x=88.,y0=42.,y1=174.,r=26.)
def win(o=0):
    f=Part.makeBox(2*W['x']+2*o,W['y1']-W['y0']+2*o,200,V(-W['x']-o,W['y0']-o,-320));return f.makeFillet(W['r']+o,[e for e in f.Edges if e.BoundBox.ZLength>199])
def put(n,s,mass,note):
    s.exportBrep(D+n+'.brep');q=MeshPart.meshFromShape(Shape=s,LinearDeflection=.2,AngularDeflection=math.radians(12),Relative=False);p,t=q.Topology
    np.savez(D+n+'.npz',v=np.array([(x.x,x.y,x.z)for x in p],'f4'),t=np.array(t,'i4'));o=P0[n]
    META[n]=dict(cont='OTA_Origin',group='OTA_Origin',props=dict(Mass_kg=round(mass,5),Material=o['mat'],Assembly=o['asm'],Note=note),like=n,new=False);x=s.BoundBox;print('put',n,s.isValid(),len(s.Solids),round(mass,4),[round(z,1)for z in(x.XMin,x.XMax,x.YMin,x.YMax,x.ZMin,x.ZMax)],flush=True)
c=b('Rear_Cover');s=c.cut(win()).Solids[0]
put('Rear_Cover',s,P0['Rear_Cover']['mass']*s.Volume/c.Volume,P0['Rear_Cover']['note'].replace('off by hand with six knobs','off by hand in one piece, straight back, with six captive knobs; eyepieces and clamp levers stay in (window made higher in round 20)'))
L=s.common(win(2.8).cut(win()));T=L
import itertools
for d in itertools.product((-.8,0,.8),repeat=3):
    if sum(x!=0 for x in d)in(0,2):continue
    q=L.copy();q.translate(V(*d));T=T.fuse(q)
T=T.cut(s);T=sorted(T.Solids,key=lambda q:-q.Volume);print([round(q.Volume,2)for q in T]);T=T[0]
o=b('Rear_Cover_Trim_Window');put('Rear_Cover_Trim_Window',T,P0['Rear_Cover_Trim_Window']['mass']*T.Volume/o.Volume,P0['Rear_Cover_Trim_Window']['note'])
g=b('Rear_Cover_Gasket');put('Rear_Cover_Gasket',g,P0['Rear_Cover_Gasket']['mass'],P0['Rear_Cover_Gasket']['note'])
json.dump(dict(parts=META,remove=['Rear_Cover_Upper','Rear_Cover_Trim_Window_Upper','Rear_Cover_Gasket_Upper']),open(D+'meta.json','w'),indent=1)
for n,q in(('cover',s),('trim',T)):q.exportBrep('/root/w/rc/'+n+'.brep')
