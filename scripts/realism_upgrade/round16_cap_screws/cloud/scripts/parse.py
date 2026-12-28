import xml.etree.ElementTree as ET,json,sys
r=ET.parse('fc/Document.xml').getroot()
out={}
types={o.get('name'):o.get('type') for o in r.find('Objects')}
for o in r.find('ObjectData'):
    n=o.get('name'); d={'type':types.get(n)}
    for p in o.iter('Property'):
        k=p.get('name')
        if k=='Label': d['label']=p.find('String').get('value')
        elif k=='Placement': 
            q=p.find('PropertyPlacement'); d['pl']={a:float(q.get(a)) for a in('Px','Py','Pz','Q0','Q1','Q2','Q3')}
        elif k=='Shape':
            q=p.find('Part'); d['brp']=q.get('file') if q is not None else None
        elif k=='Group': d['group']=[l.get('value') for l in p.iter('Link')]
    out[n]=d
json.dump(out,open('objs.json','w'))
print(len(out)); 
from collections import Counter; print(Counter(d['type'] for d in out.values()))
for n,d in out.items():
    if 'group' in d: print(n,d.get('label'),d.get('pl'),len(d['group']))
for n,d in out.items():
    if any(s in d.get('label','') for s in('AltDrivePlate','BearingCap_','CapShim','Lift_Handle','Fork_Arm','Trunnion','Alt_Hub','Alt_Worm','Alt_Clutch','DockAnvil','StopGuard')): print(d)
