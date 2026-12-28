import json,math,os,numpy as np,pickle,re
from multiprocessing import Pool
O=json.load(open('/root/work/objs.json'))
FC='/root/work/fc/'
def Q(p):
    x,y,z,w=(p[k] for k in('Q0','Q1','Q2','Q3')); n=math.sqrt(x*x+y*y+z*z+w*w);x,y,z,w=x/n,y/n,z/n,w/n
    M=np.eye(4);M[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    M[:3,3]=[p['Px'],p['Py'],p['Pz']];return M
par={}
for n,d in O.items():
    if d['type'] in('App::Part','App::DocumentObjectGroup'):
        for c in d.get('group',[]): par.setdefault(c,[]).append(n)
def chain(n):
    r=[];cur=n
    while cur in par:
        ps=par[cur]; cur=ps[0]
        if O[cur]['type']=='App::Part': r.append(cur)
    return r
AX=np.array([0.,0.,1500.]) # altitude axis, world: 790+710
def otaM(alt):
    a=math.radians(90-alt);M=np.eye(4);c,s=math.cos(a),math.sin(a);M[1:3,1:3]=[[c,-s],[s,c]]
    return M
def shape(n):
    from OCP.BRepTools import BRepTools; from OCP.BRep import BRep_Builder; from OCP.TopoDS import TopoDS_Shape
    s=TopoDS_Shape();b=BRep_Builder();assert BRepTools.Read_s(s,FC+O[n]['brp'],b);return s
def tess(n,tol=0.15,ang=0.2):
    """mesh in the parent App::Part frame. .brp holds the shape already placed? checked separately"""
    import cadquery as cq
    s=cq.Shape.cast(shape(n)); v,t=s.tessellate(tol,ang)
    return np.array([p.toTuple() for p in v]),np.array(t),s.Volume()
