import FreeCAD as A,json
d=A.openDocument('/root/w/repo/model/GB16_Binocular_Telescope.FCStd')
o=d.getObject('Fork_Arm_L') or [x for x in d.Objects if x.Label=='Fork_Arm_L'][0]
print(o.PropertiesList);print({p:str(getattr(o,p))[:200] for p in o.PropertiesList if p not in('Shape',)})
def chain(o):
    r=[]
    while True:
        g=[p for p in o.InList if p.TypeId in('App::Part','App::DocumentObjectGroup')]
        if not g:break
        o=g[0];r.append(o.Label)
    return r
R={}
for o in d.Objects:
    if o.TypeId=='Part::Feature':
        R[o.Label]=dict(ch=chain(o),**{p:(getattr(o,p) if isinstance(getattr(o,p),(int,float,str)) else str(getattr(o,p))) for p in o.PropertiesList if p not in('Shape','ExpressionEngine','Placement')})
        try: R[o.Label]['com']=list(o.getGlobalPlacement().multVec(o.Placement.inverse().multVec(o.Shape.CenterOfMass)))
        except Exception as e: R[o.Label]['com']=None
json.dump(R,open('/root/w/fcprops.json','w'))
