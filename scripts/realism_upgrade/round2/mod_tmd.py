"""Both front dampers moved to the rear side of the front bridge, on the same four bosses, now screwed from behind."""
from r2lib import *
M=Module("tmd")
R=App.Matrix(); R.rotateY(math.pi); T=App.Matrix(); T.move(V(0,0,1128+1153)); MX=T.multiply(R)
for ax in "XY":
    b="TMD_Front_"+ax; n=IDX["parts"][b]["props"].get("Note","") or ""
    M.put(b,place(shp(b),MX),note="on the rear side of the front bridge, out of sight from the front, on the same bosses; re-tune on the built telescope (75 mm nearer the altitude axis). "+n)
    M.put(b+"_Plate",place(shp(b+"_Plate"),MX))
    for k in "12": M.put("Scr_%s_%s"%(b,k),place(shp("Scr_%s_%s"%(b,k)),MX),note="from behind the bridge, into the boss")
br=shp("Front_Bridge"); pts=[(sx*30.5,sy*170.0) for sx in(-1,1) for sy in(-1,1)]
br=br.fuse([Part.makeCylinder(2.6,13.0,V(x,y,1140.0),V(0,0,1)) for x,y in pts]).removeSplitter()
br=br.cut([Part.makeCylinder(2.1,12.4,V(x,y,1128.0),V(0,0,1)) for x,y in pts])
M.put("Front_Bridge",br); M.save()
