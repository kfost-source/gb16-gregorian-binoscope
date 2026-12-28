import FreeCAD as A,FreeCADGui as G,ImportGui,Part,os,sys,traceback
from collections import defaultdict
try:
    d=A.newDocument('s');ImportGui.insert('/root/w/repo/electronics/kicad/GB16_Controller_P1.step','s')
    grp=defaultdict(list);use=defaultdict(set)
    for o in d.Objects:
        if not o.isDerivedFrom('Part::Feature') or not o.Shape.Faces:continue
        pl=o.getGlobalPlacement();s=o.Shape.copy();s.Placement=A.Placement();s.Placement=pl
        vo=o.ViewObject
        try:c=[tuple(m.DiffuseColor[:3]) for m in vo.ShapeAppearance]
        except Exception:c=[tuple(x[:3]) for x in vo.DiffuseColor]
        F=s.Faces
        if len(c)!=len(F):c=[c[0]]*len(F)
        for f,k in zip(F,c):
            k='%02x%02x%02x'%tuple(round(v*255)for v in k);grp[k].append(f);use[k].add(o.Label)
    os.makedirs('/root/w/pcb/col',exist_ok=True)
    with open('/root/w/pcb/col.txt','w') as h:
        for k in grp:
            Part.makeCompound(grp[k]).exportBrep('/root/w/pcb/col/%s.brep'%k);h.write('%s %d %s\n'%(k,len(grp[k]),sorted(use[k])[:9]))
except Exception:open('/root/w/pcb/col.txt','w').write(traceback.format_exc())
os._exit(0)
