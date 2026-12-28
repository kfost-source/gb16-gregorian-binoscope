"""Controller board of 26 December 2026 (13 more parts, new layout): parts from the board's STEP file sorted by colour (pcb/col.py), copper, pads, mask and silkscreen from its manufacturing files (pcb/gerb.py)."""
import sys;sys.path.insert(0,'/root/w/scripts')
from qlib import *
T=A.Matrix(1,0,0,212.75, 0,-1,0,59.75, 0,0,-1,42.9, 0,0,0,1)      # STEP frame of the board -> frame of the control box: hangs with the parts down
G=A.Matrix(*P['Ctl_PCB']['g'])
def grp(*k):
    F=[]
    for c in k:
        s=Part.Shape();s.importBrep('/root/w/pcb/col/%s.brep'%c);F+=s.Faces
    s=Part.makeCompound(F);s.transformShape(T,True);return s
L=json.load(open('/root/w/pcb/layers.json'))
def flat(k,z):
    F=[]
    for p in L[k]:
        w=[Part.makePolygon([V(212.75+x,-60.25+y,z)for x,y in r]+[V(212.75+r[0][0],-60.25+r[0][1],z)])for r in p]
        f=Part.Face(w[0])
        if len(w)>1:f.cutHoles(w[1:])
        F+=f.Faces
    return F
new='routed board of 26 December 2026, 191 parts, with the 13 parts of the safety loop'
def go(n,s,note=None):
    s=s.copy();s.transformShape(G,True);put(n,s,'W',note=note,mass=P[n]['mass'])
go('Ctl_PCB',grp('507c69'),'controller board GB16_Controller_P1, 160 x 120 x 1.6 mm FR-4, 4 layers, 35 um copper; '+new)
go('Ctl_PCB_Mask',Part.makeCompound(flat('f_mask',41.34)+flat('b_mask',42.95)))
go('Ctl_PCB_Copper',Part.makeCompound(flat('f_cu',41.355)+flat('b_cu',42.935)))
go('Ctl_PCB_Pads',Part.makeCompound(flat('f_pads',41.335)+flat('b_pads',42.955)))
go('Ctl_PCB_Silk',Part.makeCompound(flat('f_silk',41.315)+(flat('b_silk',42.975) if L['b_silk'] else [])))
for n,k in dict(Metal=('d2d1c7','e4e3cf'),CapTops=('b0a998',),Black=('262525','404348','b21a0d','151618','ce6d26'),Ceramic=('614537',),Headers=('56ad71',),CapSleeves=('2367b9',),ModulePCB=('124d1f','d4ad11'),Gold=('dbbc7e',)).items():go('Ctl_Parts_'+n,grp(*k))
save('pcb',[])
