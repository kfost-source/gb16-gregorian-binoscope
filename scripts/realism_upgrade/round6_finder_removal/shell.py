import FreeCAD as App, Part
V=App.Vector; W="C:/GB16/work/w7/brep/"
def rd(n): s=Part.Shape(); s.read(W+n+".brep"); return s
cur=rd("cur_Housing_Shell"); pre=rd("pre_Housing_Shell")
# side walls round the trunnions: take the pre-finder wall (holes for the axis at y 11.1)
R=[Part.makeBox(30,170,260,V(455,-70,110)), Part.makeBox(30,170,260,V(-485,-70,110))]
new=cur
for r in R:
    new=new.cut(r).fuse(pre.common(r))
# top wall under the finder: no holes at all (finder and red-dot rivet-nut holes filled)
top=Part.makeBox(90,3.0,200,V(-45,237.0,140))
print("top wall check: pre material in box",round(pre.common(top).Volume,1),"of",round(top.Volume,1),"cur",round(cur.common(top).Volume,1))
new=new.fuse(top)
new=new.removeSplitter()
sol=new.Solids; print("solids",len(sol),[round(s.Volume,1) for s in sol]); new=max(sol,key=lambda s:s.Volume)
print("valid",new.isValid(),"vol cur",round(cur.Volume,1),"new",round(new.Volume,1),"diff",round(new.Volume-cur.Volume,1),"faces",len(cur.Faces),len(new.Faces))
for r in R:
    a=new.common(r).Volume; b=pre.common(r).Volume; print("side region new",round(a,1),"pre",round(b,1))
new.exportBrep(W+"final_Housing_Shell.brep")
