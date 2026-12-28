import sys;sys.path.insert(0,'/root/work')
from path2 import *
S=os.environ['S'];s,r,t=dict(R=('R',RR+RC,os.environ.get('T','cover off')),L=('L',RL,'cup off'),C=('R',RR,'new cover on'))[S]
J=[(s,r,t,a,c) for c in(4.0,3.0,2.0,1.5,1.0) for a in (0,1)]
if __name__=='__main__':
    with Pool(2) as p:
        for x in p.imap_unordered(f,J): print(x,flush=True)
