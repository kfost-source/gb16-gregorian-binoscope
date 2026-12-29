"""Round 23: block under the pier hub (hidden group Pier_HubBlock), corrected notes; writes r23/meta.json from the three parts of the round."""
exec(open('/root/w/scripts/pre23.py').read())
S='/mnt/project-files/pier-lift/block/parts/';Q=json.load(open(S+'parts.json'));META.clear();tot=0
for n,z in Q.items():
    s=Part.Shape();s.importBrep(S+n+'.brep');emit(n,s,'Pier_HubBlock',dict(ply='birch_ply',rubber='rubber',pom='delrin_black')[z['mat']],z['note'],z['mass'],'','Pier_HubBlock',None,True);tot+=z['mass']
print('block kg',round(tot,2))
for f in('meta23a','meta23c'):META.update(json.load(open('/root/w/tmp/%s.json'%f)))
N={}
def nt(n,a,b):
    t=P[n]['note'];assert a in t,(n,t);N[n]=dict(Note=t.replace(a,b))
for S_ in'LR':
    nt('Lbl_L4_'+S_,'Tube 91 kg: lift with 4 people, 2 per side, or use the cart','For the housing alone (71 kg): 4 people, 2 per side, or the cart. Never lift with the cage on')
    nt('Lbl_L5_'+S_,'L5 91 kg - TUBE ASSEMBLY. Two or more people. Move on the cart only','L5 93 kg - TUBE ASSEMBLY (housing 71 kg, cage 22 kg). Take the cage off before the housing is moved, then on the cart only')
nt('Lbl_L6_Cart','CART + HOUSING 149 kg','CART + HOUSING 150 kg')
nt('Lbl_L7_AzBase','L7 AZIMUTH HEAD 26 kg - two people','L7 AZIMUTH HEAD - stays on the pier unit, 87 kg together: use the pier truck or the lifting bar')
nt('Lbl_L7_Pier','L7 PIER 28 kg - two people','L7 PIER UNIT 87 kg - do not lift by hand, use the pier truck or the lifting bar')
t=P['Alt_ClutchStopShim']['std'];u=t.replace('0.05-0.60 mm','0.05-0.65 mm').replace('drawn 0.36 mm, nominal','drawn 0.36 mm, about 0.40 mm expected');assert t!=u;N['Alt_ClutchStopShim']=dict(Note=P['Alt_ClutchStopShim']['note'],StandardPart=u)
C=dict(Pier_HubBlock=[1,0,0,-3900.0,0,1,0,2400,0,0,1,0,0,0,0,1])
json.dump(dict(parts=META,remove=[],containers=C,notes=N),open(D+'meta.json','w'),indent=1);print(len(META),sum(m['new'] for m in META.values()),len(N),[n for n in META if not os.path.exists(D+n+'.brep')])
