# rev M generator run for two trunnion heights; writes every tube solid to brep, and the masses
import os,sys,json,math
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import gb16_run as R, FreeCAD as App
V=App.Vector
def build(y):
    G=R.Geo(R.REV); P=json.load(open(os.path.join(HERE,"..","design","optical_design.json")))
    A=R.Assembly(); F=R.Fasteners(A)
    R.build_structure(A,F,G,P); R.build_curved(A,F,G,R.REV); R.build_fold(A,F,G); R.add_handles(A,F,G); R.tube_internal(A,F,G); R.bridge_branches(A,F,G)
    R.add_finder(A,F,G)
    m0,c0=R.mass_cg(R.instantiate(A,G,G.IPD_NOM,groups=R.OTA_GROUPS))
    z=round(c0.z,1); y0=round(c0.y,1); y=y if y is not None else y0
    R.add_trunnions(A,F,G,y,z); X=G.XA+240.0+32.0+R.XT
    R.alt_drive_tube_side(A,F,G,y,z,X); R.tube_trunk(A,F,G,y,z,X)
    it=R.instantiate(A,G,G.IPD_NOM,groups=R.OTA_GROUPS)
    tube=[i for i in it if i.part.asm not in R.DRIVE_ASM]
    m,c=R.mass_cg(tube); mf,cf=R.mass_cg(tube,lambda i:i.part.asm=="Finder" or i.name=="Lbl_L18")
    ma,ca=R.mass_cg(it)
    print("axis",y,z,"cg0",c0,m0,"tube",m,c,"finder",mf,cf,"all",ma,ca)
    return {i.name:i for i in it}
out=os.path.join(HERE,"..","brep"); os.makedirs(out,exist_ok=True)
a=build(None); b=build(15.4)
print(len(a),len(b),set(a)^set(b))
ch=[]
for n in b:
    s,t=a[n].shape,b[n].shape
    same=abs(s.Volume-t.Volume)<1e-4 and (R.com(s)-R.com(t)).Length<1e-4 and len(s.Faces)==len(t.Faces)
    if not same:
        s.exportBrep(os.path.join(out,"old_"+n+".brep")); t.exportBrep(os.path.join(out,"new_"+n+".brep"))
        d=R.com(t)-R.com(s); ch.append(dict(n=n,dv=round(t.Volume-s.Volume,3),d=[round(x,3) for x in d],asm=b[n].part.asm,group=b[n].part.group,mass=b[n].mass_g(),look=b[n].part.look))
json.dump(ch,open(os.path.join(HERE,"..","changed.json"),"w"),indent=0)
json.dump({n:[i.mass_g(),list(R.com(i.shape)),i.part.asm] for n,i in b.items()},open(os.path.join(HERE,"..","mass.json"),"w"))
odd=[c for c in ch if not(abs(c["d"][1]-4.3)<.002 and abs(c["dv"])<.01 and abs(c["d"][0])<.002 and abs(c["d"][2])<.002)]
print("changed",len(ch),"not a plain +4.3 shift:"); 
for c in odd: print(c)
