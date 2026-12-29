# lifting lugs, holes in the housing, flattened hubs of the tube latch levers: shapes from housing-lift/parts (frame.py, hub.py)
HL='/mnt/project-files/housing-lift/parts/';Z=json.load(open(HL+'parts.json'))
for n,z in Z.items():
    if z['group']=='frame':continue
    s=Part.Shape();s.importBrep(HL+n+'.brep');nt=z['note']
    if n in P:put(n,s,'N',add=nt.replace('ADD TO NOTE: ',''),mass=P[n]['mass']*s.Volume/raw(n).Volume)
    else:
        std={'Scr_':'ISO 7380-1 - M5 x 25 - A4-80'}.get(n[:4]);S=n[-1]
        put(n,s,'N',mat=z['mat'],like='Housing_TrimRear' if 'Rear' in n else 'Housing_TrimFront',note=nt,std=std,mass=z['mass'],asm=P['Housing_TrimRear']['asm'])
# altitude clutch 37.0 to 38.4 N.m
h=raw('Alt_DriveHub');b=h.BoundBox;put('Alt_DriveHub',h.cut(Part.makeBox(1.15,300,300,V(b.XMin-1,-150,90))),'N',add='outer end 0.15 mm shorter since round 19: free travel of the clutch stop 1.90 mm')
s=raw('Alt_ClutchStopShim');b=s.BoundBox;m_=A.Matrix();m_.scale(V(.40/(b.XMax-b.XMin),1,1));q=s.transformGeometry(m_);q.translate(V(-675.05-.0-q.BoundBox.XMax+ (h.BoundBox.XMin+675.2),0,0))
put('Alt_ClutchStopShim',q,'N',add='for the setting of 37.0 to 38.4 N.m the set runs from 0.05 to 0.65 mm, about 0.40 mm expected')
for n,ch in(('Alt_ClutchKnob',(('1.75 mm','1.90 mm'),('34.8-36.2','37.0-38.4'))),('Alt_WormWheel',(('CuSn12 ','CuSn12Ni2 (centrifugally cast) '),))):
    nt,sd=P[n]['note'],P[n]['std']
    for a,b in ch:
        assert a in nt+sd,(n,a);nt=nt.replace(a,b);sd=sd.replace(a,b)
    put(n,raw(n),'N',note=nt,std=sd)
