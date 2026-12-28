"""Round 16 (28 December 2026): the two screws of the altitude drive plate that sit behind the hub are left out for good, and the plate's two upper prongs with them,
so that the right bearing cap comes off.  The two shapes were made and checked in the cloud (bearing-cap-results.zip).  freecadcmd mod_capfix.py"""
from r3lib import *
M=Module("capfix"); P=IDX["parts"]; IN=os.path.join(W,"..","w24in","bearing-cap-cloud","parts")
def new(n):
    s=Part.Shape(); s.importBrep(os.path.join(IN,n+"_new.brep")); o=shp(n)
    g=o.cut(s); a=s.cut(o); pr=P[n]["props"]; k=pr["Mass_kg"]*s.Volume/o.Volume
    print(n,"valid",s.isValid(),"solids",len(s.Solids),"taken away %.0f mm3"%g.Volume,[tuple(round(v,2) for v in(q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax)) for q in g.Solids],
          "added %.1f mm3"%a.Volume,[tuple(round(v,2) for v in(q.BoundBox.XMin,q.BoundBox.XMax,q.BoundBox.YMin,q.BoundBox.YMax,q.BoundBox.ZMin,q.BoundBox.ZMax)) for q in a.Solids],"mass %.4f -> %.4f"%(pr["Mass_kg"],k))
    return s,round(k,5)
for n in("Alt_DrivePlate","Fork_BearingCap_R"): print(n,"NOTE:",P[n]["props"].get("Note"),"| screw",P["Scr_AltDrivePlate_1"]["props"])
s,k=new("Alt_DrivePlate")
M.put("Alt_DrivePlate",s,mass=k,note="10 mm plate on the outer face of the right arm: covers the lower half of the bearing seat (the bearing floats 2 mm behind it) and carries worm block and motor; it ends at the altitude axis with a 72 mm round opening, so that "
  "the right bearing cap comes off past it and the trunnion with hub, wheel and clutch lifts out of the fork (round 16: the two upper prongs and the two M5 screws into the cap are gone, no key reached them behind the hub); "
  "held by three M5 x 16 and four M6 x 25 in the arm; break the edges 0.5 mm")
s,k=new("Fork_BearingCap_R"); n0=P["Fork_BearingCap_R"]["props"].get("Note") or ""
M.put("Fork_BearingCap_R",s,mass=k,note=n0.rstrip(". ")+"; no screw holes for the drive plate (round 16)")
M.remove("Scr_AltDrivePlate_1"); M.remove("Scr_AltDrivePlate_2"); M.save()
json.dump({n:[p["props"]["Note"],p["props"]["Note"].replace("60 deg apparent field","65 deg apparent field, 19.6 mm field stop")] for n,p in P.items() if "Ultima Edge 15 mm" in str(p["props"].get("Note"))+str(p["props"].get("StandardPart")) and "60 deg" in str(p["props"].get("Note"))},open(os.path.join(W,"notes.json"),"w"),indent=0)
print("notes",list(json.load(open(os.path.join(W,"notes.json")))),[ (n,q) for n,p in P.items() for q in("StandardPart","MaterialSpec") if "60 deg" in str(p["props"].get(q)) and "15" in str(p["props"].get(q))])
