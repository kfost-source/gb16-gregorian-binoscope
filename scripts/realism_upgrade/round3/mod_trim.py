"""Front lip of the housing trim: inner edge bevelled all round (the outer edge already has its bevel)."""
from gbx import *
M=Module("trim"); q=Part.Shape(); q.importBrep(W+"/ext3/Housing_TrimFront.brep"); c=.28; cut=[]
tri=lambda x,s: Part.Face(Part.makePolygon([V(x,s*239.95,440.05),V(x,s*(240+c),440.001),V(x,s*239.999,440-c),V(x,s*239.95,440.05)]))
for s in(-1,1): cut.append(tri(-235,s).extrude(V(470,0,0)))
for s in(-1,1): cut.append(tri(s*235,1).revolve(V(s*235,0,0),V(0,0,1),-180*s))
r=q.cut(cut); print("trim",r.isValid(),len(r.Solids),q.Volume-r.Volume,"expected about",c*c/2*2448); M.put("Housing_TrimFront",r); M.save()
