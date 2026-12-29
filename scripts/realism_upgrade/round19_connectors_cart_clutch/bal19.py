import json,Part,os
def run(S):
    P=json.load(open(S+'parts.json'));M=Y=Z=0;zs={}
    for n,p in P.items():
        if p['cont']!='OTA_Origin' or not p['mass']:continue
        s=Part.Shape();s.importBrep(S+'brep/'+n+'.brep')
        try:c=s.CenterOfGravity if s.ShapeType!='Compound' else None
        except Exception:c=None
        if c is None:
            so=s.Solids
            if so:
                v=sum(q.Volume for q in so) or 1;c=(sum(q.CenterOfMass.y*q.Volume for q in so)/v,sum(q.CenterOfMass.z*q.Volume for q in so)/v)
            else:b=s.BoundBox;c=(b.Center.y,b.Center.z)
        else:c=(c.y,c.z)
        M+=p['mass'];Y+=p['mass']*(c[0]-11.1);Z+=p['mass']*(c[1]-240.7)
    return M,Y*9.81e-3,Z*9.81e-3
for S in('/root/w/s19/','/root/w/s20/'):
    m,y,z=run(S);print('BAL',S,round(m,2),'kg  moment vector N.m',round(y,3),round(z,3),'abs',round((y*y+z*z)**.5,3))
