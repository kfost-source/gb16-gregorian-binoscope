"""Az_GuardDeck: rounded plan corners and a rolled (hemmed) safety edge all round."""
import sys, math
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gbx import *
M = Module("guard")
old = shp("Az_GuardDeck")
C = V(0, -330, 0)
Z0, Z1 = 786.5, 788.0           # sheet underside / top
R_DECK, HALF_W, Y_END = 176.0, 106.2, -622.0
R_OUT, R_IN = 40.0, 30.0        # convex corner radius at the tongue end, concave radius where the tongue meets the round deck
BEAD = 2.4                      # radius of the rolled edge (edge is a full round, 4.8 mm)

def plan(offset):
    """the deck outline (plan) shrunk by `offset`, as a face at z=0"""
    r = R_DECK - offset; hw = HALF_W - offset; ye = Y_END + offset
    rect = Part.makeBox(2 * hw, (C.y - ye), 1, V(-hw, ye, 0))
    disc = Part.makeCylinder(r, 1, V(C.x, C.y, 0))
    s = disc.fuse(rect).removeSplitter()
    # fillet the vertical edges at the tongue corners (convex) and where the tongue meets the disc (concave)
    ed_out, ed_in = [], []
    for e in s.Edges:
        p0, p1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if abs(p0.x - p1.x) < 1e-6 and abs(p0.y - p1.y) < 1e-6 and abs(p0.z - p1.z) > 0.5:
            if abs(p0.y - ye) < 1e-3: ed_out.append(e)
            elif abs(abs(p0.x) - hw) < 1e-3: ed_in.append(e)
    s = s.makeFillet(R_OUT - offset, ed_out)
    s = s.makeFillet(R_IN + offset, [e for e in s.Edges if abs(e.Vertexes[0].Point.x - e.Vertexes[-1].Point.x) < 1e-6 and abs(e.Vertexes[0].Point.y - e.Vertexes[-1].Point.y) < 1e-6
                                     and abs(abs(e.Vertexes[0].Point.x) - hw) < 1e-3 and e.Vertexes[0].Point.y > ye + 5])
    f = [f for f in s.Faces if abs(f.normalAt(0, 0).z + 1) < 1e-6][0]
    return f

# sheet: outline shrunk by the bead radius, so the bead forms the outer edge
fo = plan(BEAD)
sheet = fo.extrude(V(0, 0, -(Z1 - Z0))) if fo.normalAt(0, 0).z < 0 else fo.extrude(V(0, 0, Z1 - Z0))
sheet.translate(V(0, 0, Z1 if sheet.BoundBox.ZMax < 0.5 else Z0 - sheet.BoundBox.ZMin))
sheet = sheet.cut(Part.makeCylinder(150.0, 40, V(C.x, C.y, Z0 - 20)))
# rolled edge: a full round of radius BEAD swept round the outline, its top flush with the deck
path = Part.Wire(Part.__sortEdges__([e for e in fo.OuterWire.Edges]))
path.translate(V(0, 0, Z1 - BEAD - path.BoundBox.ZMin))
e0 = path.Edges[0]; p0 = e0.valueAt(e0.FirstParameter); t0 = e0.tangentAt(e0.FirstParameter)
circ = Part.Wire([Part.makeCircle(BEAD, p0, t0)])
bead = path.makePipeShell([circ], True, False)
if bead.Volume < 0: bead.reverse()
print("bead valid", bead.isValid(), bead.Volume)
# collar (with its screw holes) from the old part
collar = old.common(Part.makeCylinder(151.6, Z0 - 771.0 + 0.01, V(C.x, C.y, 771.0)))
deck = sheet.fuse([bead, collar]).removeSplitter()
# stud holes with their countersinks, as before
for x in (-70.0, 70.0):
    deck = deck.cut(Part.makeCylinder(2.0, 10, V(x, -580, Z0 - 5))).cut(Part.makeCylinder(3.6, 1.0 + 1e-3, V(x, -580, Z1 - 1.0)))
# break the edge round the collar bottom and the inner deck edge
print("deck valid", deck.isValid(), deck.Volume, "old", old.Volume)
note = (IDX["parts"]["Az_GuardDeck"]["props"]["Note"] + "; upgrade: plan corners rounded R40 (tongue end) and R30 (where the tongue joins the "
        "round deck), and the whole outer edge rolled under into a 4.8 mm full round (hemmed safety edge), flush with the top of the deck")
M.put("Az_GuardDeck", deck, note=note, lin=0.03, ang=8)
M.save()
