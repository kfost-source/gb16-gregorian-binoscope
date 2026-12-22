import FreeCAD as App, Part, os, json
D="C:/GB16/"; W="C:/GB16/work/w7/"
cur=App.openDocument(D+"model/GB16_Binocular_Telescope.FCStd"); pre=App.openDocument(D+"Backup Files/Superseded models/Before binocular finder/GB16_Binocular_Telescope.FCStd")
info={}
for n in ("Housing_Shell","Housing_Bulkhead","Trunnion_Flange_L","Trunnion_Flange_R","Trunnion_Saddle_L","Trunnion_Saddle_R","Tube_CableDuct","Cbl_Tube_Trunk"):
    a=cur.getObject(n); b=pre.getObject(n)
    print(n,"parents",[p.Name for p in a.InList],[p.Name for p in b.InList],"vol",round(a.Shape.Volume,1),round(b.Shape.Volume,1),"mass",a.Mass_kg,b.Mass_kg,"faces",len(a.Shape.Faces),len(b.Shape.Faces))
    sa=a.Shape.copy(); sb=b.Shape.copy()
    sa.exportBrep(W+"brep/cur_"+n+".brep"); sb.exportBrep(W+"brep/pre_"+n+".brep")
    if n in ("Housing_Shell","Housing_Bulkhead"):
        F=sb.cut(sa); K=sa.cut(sb)
        for lab,X in (("fill (pre-cur)",F),("cut (cur-pre)",K)):
            for s in X.Solids:
                bb=s.BoundBox; print("   ",lab,round(s.Volume,2),[round(v,1) for v in (bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax)])
        F.exportBrep(W+"brep/F_"+n+".brep"); K.exportBrep(W+"brep/K_"+n+".brep")
