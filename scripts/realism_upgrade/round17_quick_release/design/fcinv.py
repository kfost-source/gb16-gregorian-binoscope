import FreeCAD as A,json,time
t=time.time();d=A.openDocument('/root/w/repo/model/GB16_Binocular_Telescope.FCStd');print('open',time.time()-t)
R=[]
for o in d.Objects:
    r=dict(n=o.Name,l=o.Label,t=o.TypeId,pl=[round(x,3) for x in o.Placement.Base]+[round(x,4) for x in o.Placement.Rotation.Q] if hasattr(o,'Placement') else None,par=[p.Label for p in o.InList],pr=[p for p in o.PropertiesList if p not in('ExpressionEngine','Label2','Visibility','Placement','Label')])
    if hasattr(o,'Shape') and not o.Shape.isNull():
        b=o.Shape.BoundBox;r['lo']=[round(b.XMin,1),round(b.YMin,1),round(b.ZMin,1)];r['hi']=[round(b.XMax,1),round(b.YMax,1),round(b.ZMax,1)];r['v']=round(o.Shape.Volume,1);r['f']=len(o.Shape.Faces)
    R.append(r)
json.dump(R,open('/root/w/fcinv.json','w'));print(len(R),time.time()-t)
