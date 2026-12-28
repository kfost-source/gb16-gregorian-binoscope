"""Foot joint of a fork arm in 3D: smallest latch force that keeps every flank seated (rigid bodies, linear program).
Origin: middle of the foot, x 499, y -330, z 905. x outward, y forward, z up. N and mm. mu 0 is the safe side."""
import numpy as np
from math import *
from scipy.optimize import linprog
g=9.81;mt=100.3;ma=20;T8=13/90;U=tan(radians(15));fw=lambda z:72.5+T8*(z+33)
def cols(mu):
    C=[]
    def add(p,n):
        n=np.array(n,float);n/=np.linalg.norm(n);a=np.cross(n,[1,0,0] if abs(n[0])<.9 else [0,1,0]);a/=np.linalg.norm(a);b=np.cross(n,a)
        for t in([0] if mu==0 else np.arange(8)*pi/4):
            f=n+mu*(cos(t)*a+sin(t)*b);C.append(np.r_[f,np.cross(p,f)])
    for sg in(1,-1):
        for z in(-33,0,33):
            for x in(-8,8):add((x,sg*(fw(z)-(x+8)*U),z),(-U,-sg,T8))       # flanks push the arm inward and up
    for y in(-100,100):
        for z in(-33,30):add((8,y,z),(1,0,0))                               # face of the arm on the end of the beam
    return C
def need(F,Mo,mu,ly):
    C=cols(mu);n=len(C);C.append(sum(np.r_[0,0,-1,np.cross((0,y,0),(0,0,-1))]for y in ly))
    A=np.array(C).T;b=-np.r_[F,Mo];s=np.array([1,1,1,.01,.01,.01]);r=linprog(np.r_[np.full(n,1e-6),1],A_eq=A*s[:,None],b_eq=b*s,method='highs')
    return round(r.x[-1]) if r.status==0 else None
def case(loads,M=(0,0,0)):
    F=np.zeros(3);Mo=np.array(M,float)
    for p,f in loads:F+=f;Mo+=np.cross(p,f)
    return F,Mo
tube=((20,330,595),(0,0,-mt/2*g));arm=((40,200,300),(0,0,-ma*g))
K={'normal use':case([tube,arm]),'tube falls to the front stop, one arm takes all':case([tube,arm],(-480e3,0,0)),'tube falls to the back stop':case([tube,arm],(480e3,0,0)),
 'arm alone, 200 N push outward at the top':case([arm,((40,330,595),(200,0,0))]),'arm alone, 200 N push inward':case([arm,((40,330,595),(-200,0,0))]),'arm alone, 200 N push to the back':case([arm,((40,330,595),(0,-200,0))]),'arm alone, 200 N push to the front':case([arm,((40,330,595),(0,200,0))])}
if __name__=='__main__':
    for n,ly in(('one latch, front',[66.3]),('two latches',[66.3,-66.3])):
        print(n)
        for k,(F,Mo) in K.items():
            print('  %-50s'%k,{mu:need(F,Mo,mu,ly) for mu in(0,.05,.1)})
    print('one latch, rear');print({k:need(F,Mo,0,[-66.3]) for k,(F,Mo) in K.items()})
    P=3073.;M=P*7;print('one cam alone at %d N: shaft bending %.0f MPa (17-4PH H900 yield about 1170), ledge %.0f MPa, bore in the A356-T6 arm %.0f MPa (yield about 165)'%(P,M*4/pi/7**3,P/5/12.4,P/(17.6*52)*(4+6*7/52)))
