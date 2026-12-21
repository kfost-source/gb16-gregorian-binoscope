"""GUI pass: read the KiCad STEP with its colours, sort every face by colour into groups, save the groups as BREP (board frame of the STEP)."""
import FreeCAD as App, FreeCADGui as Gui, ImportGui, Part, os, json, traceback, collections
W=os.path.dirname(os.path.abspath(__file__)); log=open(W+"/grp.log","w")
G={(0.68,0.7,0.57):"core",(0.31,0.48,0.41):"mask",(0.85,0.8,0.0):"copper",(0.74,0.74,0.74):"pads",(1.0,1.0,1.0):"silk",
   (0.34,0.68,0.44):"term",(0.82,0.82,0.78):"tin",(0.89,0.89,0.81):"tin",(0.69,0.66,0.6):"alu",(0.15,0.14,0.14):"black",(0.08,0.09,0.09):"black",
   (0.25,0.26,0.28):"black",(0.7,0.1,0.05):"traco",(0.14,0.4,0.73):"capblue",(0.07,0.3,0.12):"modpcb",(0.83,0.68,0.07):"gold",(0.86,0.74,0.5):"gold",
   (0.38,0.27,0.22):"mlcc",(0.81,0.43,0.15):"black"}
try:
    d=App.newDocument("b"); ImportGui.insert(W+"/kicad/board_full.step","b"); F=collections.defaultdict(list); miss=collections.Counter(); ref=collections.defaultdict(list)
    for o in d.Objects:
        if o.TypeId!="Part::Feature": continue
        s=o.Shape.copy(); s.Placement=o.getGlobalPlacement()
        cols=[tuple(round(c,2) for c in m.DiffuseColor[:3]) for m in o.ViewObject.ShapeAppearance]
        if len(cols)==1: cols=cols*len(s.Faces)
        lab=o.Label
        for f,c in zip(s.Faces,cols):
            g=G.get(c)
            if g is None: miss[c]+=1; g="black"
            F[g].append(f)
    for g,l in F.items():
        Part.makeCompound(l).exportBrep(W+"/grp/%s.brep"%g); log.write("%s %d faces\n"%(g,len(l)))
    log.write("missing colours %s\n"%dict(miss))
except Exception: log.write(traceback.format_exc())
log.close(); os._exit(0)
