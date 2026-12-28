"""outer copper, pads, solder mask and silkscreen of the routed board, from its manufacturing files, as polygons (mm, board frame x right, y down from the top left corner)"""
import glob,json,warnings,sys;warnings.filterwarnings('ignore')
from gerbonara import GerberFile
from gerbonara.excellon import ExcellonFile
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
from shapely.affinity import affine_transform
import gerbonara.graphic_primitives as gp,math
_a=gp.approximate_arc
def arc(cx,cy,x1,y1,x2,y2,cw,**k):
    if min(math.hypot(cx-x1,cy-y1),math.hypot(cx-x2,cy-y2))<1e-6:return [(x1,y1),(x2,y2)]      # corner with zero radius
    return _a(cx,cy,x1,y1,x2,y2,cw,**k)
gp.approximate_arc=arc
D='/root/w/repo/electronics/kicad/fab/GB16_Controller_P1-'
def poly(q):
    n=type(q).__name__
    if n=='Circle':return Point(q.x,q.y).buffer(q.r,quad_segs=8)
    if n=='Line':return LineString([(q.x1,q.y1),(q.x2,q.y2)]).buffer(q.width/2,quad_segs=4) if (q.x1,q.y1)!=(q.x2,q.y2) else Point(q.x1,q.y1).buffer(q.width/2,quad_segs=6)
    a=q.to_arc_poly() if n!='ArcPoly' else q
    try:a=a.approximate_arcs(max_error=.02,clip_max_error=True)
    except TypeError:a=a.approximate_arcs()
    return Polygon(a.outline).buffer(0)
def layer(f,w=0):
    from gerbonara.utils import MM
    g=GerberFile.open(D+f);out=None;batch=[];dark=True
    def flush(o):
        if not batch:return o
        u=unary_union(batch);batch.clear()
        if o is None:return u if dark else Polygon()
        return o.union(u) if dark else o.difference(u)
    for ob in g.objects:
        for q in ob.to_primitives(MM):
            if q.polarity_dark!=dark:out=flush(out);dark=q.polarity_dark
            batch.append(poly(q))
    return flush(out)
drill=[]
for f in('PTH.drl','NPTH.drl'):
    from gerbonara.utils import MM
    for ob in ExcellonFile.open(D+f).objects:
        for q in ob.to_primitives(MM):drill.append(poly(q))
H=unary_union(drill);print('holes',len(drill))
L={k:layer(f) for k,f in dict(fcu='F_Cu.gtl',bcu='B_Cu.gbl',fm='F_Mask.gts',bm='B_Mask.gbs',fs='F_Silkscreen.gto',bs='B_Silkscreen.gbo').items()}
b=L['fcu'].bounds;print({k:[round(x,2) for x in v.bounds] for k,v in L.items()},H.bounds)
x0,y1=0,120                        # top left corner in plot coordinates (origin bottom left, y up)
E=box(0,0,160,120)
out={}
for s in 'fb':
    cu,m=L[s+'cu'].difference(H),L[s+'m']
    out[s+'_pads']=cu.intersection(m);out[s+'_cu']=cu.difference(m);out[s+'_mask']=E.difference(m).difference(H);out[s+'_silk']=L[s+'s'].intersection(E).difference(m).difference(H)
R={}
for k,g in out.items():
    if k.endswith('mask'):          # in tiles: one face with 900 holes takes minutes to build
        g=g.simplify(.008);g=type(L['fcu'])([p for i in range(16) for j in range(12) for q in [g.intersection(box(10*i,10*j,10*i+10,10*j+10))] for p in(q.geoms if hasattr(q,'geoms') else [q]) if p.geom_type=='Polygon'])
    g=affine_transform(g.simplify(.008),[1,0,0,-1,-x0,y1]);P=[p for p in(g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and p.area>.003]
    R[k]=[[list(p.exterior.coords)[:-1]]+[list(i.coords)[:-1] for i in p.interiors if Polygon(i).area>.003] for p in P]
    print(k,len(P),'area',round(sum(p.area for p in P)),'points',sum(len(r)for p in R[k] for r in p))
json.dump(R,open('/root/w/pcb/layers.json','w'))
