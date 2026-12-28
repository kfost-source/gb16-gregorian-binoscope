import sys;sys.path.insert(0,'/root/w/scripts');from ovl import *
base={}
for a in map(float,sys.argv[1:]):
    for q in list(cache):
        if q[1] is not None:cache.pop(q)
    for v,n,k in run(a,True,tol=2):
        if v>0:print('alt',a,v,n,k)
