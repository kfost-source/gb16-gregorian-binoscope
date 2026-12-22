"""Field-at-night setting for the GB-16 Blender model: rough sloping lawn with the levelling feet set to it (mount level),
night sky world, moonlight, distant hills and trees; opens in Material Preview with helper objects hidden.
blender -b in.blend --python night.py -- --save out.blend"""
import bpy, bmesh, math, sys, numpy as np, mathutils
from mathutils import Vector, Matrix, Quaternion
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAVE = argv[argv.index("--save") + 1] if "--save" in argv else None
sc = bpy.context.scene
vl = sc.view_layers[0]
rng = np.random.default_rng(1616)

def ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ terrain height field (metres)
FEET = {1: (0.0, -1.25), 2: (0.797, 0.13), 3: (-0.797, 0.13)}
CHAIR_F = [(-0.272, 0.35), (0.272, 0.35), (-0.225, 1.23), (0.225, 1.23)]
PWR_C = [(1.044, -0.603), (0.985, -0.823), (1.377, -0.719), (1.331, -0.889)]
CONTACTS = [(x, y, 0.10, 0.22) for x, y in FEET.values()] + [(x, y, 0.045, 0.12) for x, y in CHAIR_F] + [(x, y, 0.07, 0.16) for x, y in PWR_C]

def sinsum(n, lmin, lmax, amp, seed):
    r = np.random.default_rng(seed)
    lam = np.exp(r.uniform(np.log(lmin), np.log(lmax), n)); th = r.uniform(0, 2 * np.pi, n); ph = r.uniform(0, 2 * np.pi, n)
    a = (lam / lmax) ** 0.9; a = a / np.sqrt((a ** 2).sum() / 2) * amp
    def f(x, y):
        out = np.zeros_like(x)
        for i in range(n):
            out += a[i] * np.sin(2 * np.pi / lam[i] * (x * np.cos(th[i]) + y * np.sin(th[i])) + ph[i])
        return out
    return f
SLOPE_DEG, SLOPE_AZ = 3.2, math.radians(-62.0)     # ground falls towards az -62 deg (front right of the mount)
undul = sinsum(7, 4.0, 12.0, 0.015, 11)
rough = sinsum(18, 0.10, 0.9, 0.0045, 12)
hillf = sinsum(9, 45.0, 320.0, 7.0, 13)
ridgef = sinsum(5, 0.6, 2.5, 1.0, 14)               # used on azimuth (radians) for the far ridge line
NB = 2600
bx = rng.uniform(-1, 1, NB); by = rng.uniform(-1, 1, NB)
br = 14.0 * np.sqrt(rng.uniform(0, 1, NB)); bth = rng.uniform(0, 2 * np.pi, NB)
bx, by = br * np.cos(bth), br * np.sin(bth)
bsig = rng.uniform(0.035, 0.13, NB); bh = rng.uniform(0.003, 0.018, NB) * np.where(rng.uniform(0, 1, NB) < 0.8, 1, -0.6)

def H_smooth(x, y):
    s = x * math.cos(SLOPE_AZ) + y * math.sin(SLOPE_AZ)
    h = -math.tan(math.radians(SLOPE_DEG)) * 30.0 * np.tanh(s / 30.0)
    h = h + undul(x, y) * (1 - 0.6 * ss(np.hypot(x, y), 20, 60))
    r = np.hypot(x, y)
    az = np.arctan2(y, x)
    h = h + ss(r, 14, 110) * (hillf(x, y) + 7.0)
    h = h + ss(r, 120, 520) * (26.0 + 14.0 * ridgef(np.cos(az) * 3, np.sin(az) * 3))
    return h

def mask(x, y):
    m = np.ones_like(x)
    for cx, cy, a, b in CONTACTS:
        m *= ss(np.hypot(x - cx, y - cy), a, b)
    return m

def H_detail(x, y):
    d = rough(x, y) * (1 - ss(np.hypot(x, y), 25, 60))
    near = np.hypot(x, y) < 15.0
    if near.any():
        xs, ys = x[near], y[near]; acc = np.zeros_like(xs)
        for i in range(NB):
            s = bsig[i]; sel = (np.abs(xs - bx[i]) < 4 * s) & (np.abs(ys - by[i]) < 4 * s)
            if sel.any():
                acc[sel] += bh[i] * np.exp(-((xs[sel] - bx[i]) ** 2 + (ys[sel] - by[i]) ** 2) / (2 * s * s))
        d[near] += acc
    return d * mask(x, y)

fx = np.array([p[0] for p in FEET.values()]); fy = np.array([p[1] for p in FEET.values()])
C = -0.035 - H_smooth(fx, fy).max()
def H(x, y): return H_smooth(x, y) + H_detail(x, y) + C
def Hs(x, y): return H_smooth(x, y) + C                          # contact patches are smooth (detail masked to 0)
def grad(x, y, e=0.02):
    x = np.float64(x); y = np.float64(y)
    gx = (Hs(np.array([x + e]), np.array([y])) - Hs(np.array([x - e]), np.array([y])))[0] / (2 * e)
    gy = (Hs(np.array([x]), np.array([y + e])) - Hs(np.array([x]), np.array([y - e])))[0] / (2 * e)
    return gx, gy

# ------------------------------------------------------------------ terrain mesh (sinh-spaced grid: 15 mm cells at the mount, ~20 m at 700 m)
N, A, B = 600, 700.0, 7.8
u = np.linspace(-1, 1, N); g = A * np.sinh(B * u) / np.sinh(B)
X, Y = np.meshgrid(g, g, indexing="ij")
Z = H(X.ravel(), Y.ravel()).reshape(X.shape)
verts = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
ii = np.arange(N * N).reshape(N, N)
quads = np.column_stack([ii[:-1, :-1].ravel(), ii[1:, :-1].ravel(), ii[1:, 1:].ravel(), ii[:-1, 1:].ravel()])
me = bpy.data.meshes.new("Field_Ground")
me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
me.loops.add(quads.size); me.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", (np.arange(len(quads)) * 4).astype(np.int32)); me.polygons.foreach_set("loop_total", np.full(len(quads), 4, np.int32))
me.update(); me.validate()
me.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
env = bpy.data.collections.new("Field_Night"); sc.collection.children.link(env)
ground = bpy.data.objects.new("Field_Ground", me); env.objects.link(ground)
print("terrain verts", len(verts), "C=%.4f" % C)

# ------------------------------------------------------------------ materials
def nodes_mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt
def principled(nt, out_loc=(600, 0)):
    o = nt.nodes.new("ShaderNodeOutputMaterial"); o.location = out_loc
    p = nt.nodes.new("ShaderNodeBsdfPrincipled"); p.location = (out_loc[0] - 300, 0)
    nt.links.new(p.outputs[0], o.inputs[0]); return p

m_g, nt = nodes_mat("field_lawn")
p = principled(nt, (900, 0)); p.inputs["Roughness"].default_value = 0.93
p.inputs["Specular IOR Level"].default_value = 0.25
tc = nt.nodes.new("ShaderNodeTexCoord")
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.35; n1.inputs["Detail"].default_value = 6
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 4.0; n2.inputs["Detail"].default_value = 8
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = 0.6
nt.links.new(n1.outputs["Fac"], mx.inputs[0]); nt.links.new(n2.outputs["Fac"], mx.inputs[2])
cr = nt.nodes.new("ShaderNodeValToRGB"); el = cr.color_ramp.elements
el[0].position = 0.42; el[0].color = (0.028, 0.050, 0.017, 1)
el[1].position = 0.80; el[1].color = (0.070, 0.070, 0.036, 1)
e2 = el.new(0.60); e2.color = (0.040, 0.062, 0.022, 1)
nt.links.new(mx.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], p.inputs["Base Color"])
nb = nt.nodes.new("ShaderNodeTexNoise"); nb.inputs["Scale"].default_value = 90.0; nb.inputs["Detail"].default_value = 10; nb.inputs["Roughness"].default_value = 0.7
vb = nt.nodes.new("ShaderNodeTexVoronoi"); vb.inputs["Scale"].default_value = 160.0
nt.links.new(tc.outputs["Object"], nb.inputs["Vector"]); nt.links.new(tc.outputs["Object"], vb.inputs["Vector"])
ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.5
nt.links.new(vb.outputs["Distance"], ad.inputs[0]); nt.links.new(nb.outputs["Fac"], ad.inputs[2])
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55; bump.inputs["Distance"].default_value = 0.004
nt.links.new(ad.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], p.inputs["Normal"])
ground.data.materials.append(m_g)

def flat_mat(name, col, rough=0.85, emis=None, estr=0.0):
    m, nt = nodes_mat(name); p = principled(nt)
    p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Roughness"].default_value = rough
    if emis: p.inputs["Emission Color"].default_value = (*emis, 1); p.inputs["Emission Strength"].default_value = estr
    m.diffuse_color = (*col, 1); return m
m_bark = flat_mat("field_bark", (0.035, 0.025, 0.018), 0.9)
m_pine = flat_mat("field_conifer", (0.012, 0.026, 0.014), 0.9)
m_leaf = flat_mat("field_broadleaf", (0.020, 0.034, 0.014), 0.9)
m_wall = flat_mat("field_cabin", (0.05, 0.04, 0.032), 0.9)
m_roof = flat_mat("field_roof", (0.025, 0.025, 0.028), 0.8)
m_win = flat_mat("field_window", (0.2, 0.12, 0.05), 0.5, emis=(1.0, 0.62, 0.28), estr=6.0)

# ------------------------------------------------------------------ trees and a distant cabin
def mk_mesh(name, build):
    bm = bmesh.new(); build(bm); m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); return m
def conifer(bm):
    r = np.random.default_rng(7)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.22, radius2=0.10, depth=2.0, matrix=Matrix.Translation((0, 0, 1.0)))
    tiers = 9
    for k in range(tiers):
        t = k / (tiers - 1); z0 = 1.2 + t * 8.6; rad = 2.5 * (1 - t) ** 0.9 + 0.35; h = 2.6 - 1.2 * t
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=13, radius1=rad, radius2=0.04, depth=h, matrix=Matrix.Translation((0, 0, z0 + h / 2)) @ Matrix.Rotation(float(r.uniform(0, 6.28)), 4, "Z"))
        for v in res["verts"]:
            if v.co.z < z0 + 0.05:
                v.co.x *= float(r.uniform(0.75, 1.15)); v.co.y *= float(r.uniform(0.75, 1.15)); v.co.z -= float(r.uniform(0.0, 0.45))
def broadleaf(bm):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.3, radius2=0.18, depth=3.4, matrix=Matrix.Translation((0, 0, 1.7)))
    r = np.random.default_rng(5)
    for (x, y, z, s) in [(0, 0, 5.6, 3.1), (1.6, 0.6, 4.6, 2.2), (-1.4, -0.8, 4.8, 2.3), (0.3, -1.5, 6.6, 1.9), (-0.6, 1.3, 6.9, 1.8)]:
        res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=s, matrix=Matrix.Translation((x, y, z)))
        for v in res["verts"]:
            v.co += (v.co - Vector((x, y, z))).normalized() * float(r.uniform(-0.25, 0.3)) * s * 0.4
me_c = mk_mesh("Field_Tree_Conifer", conifer); me_b = mk_mesh("Field_Tree_Broadleaf", broadleaf)
for m in (me_c, me_b):
    for f in m.polygons: f.material_index = 0 if f.center.z < (2.5 if m is me_c else 3.0) and Vector((f.center.x, f.center.y)).length < 0.4 else 1
    m.materials.append(m_bark); m.materials.append(m_pine if m is me_c else m_leaf)
trees = bpy.data.collections.new("Field_Trees"); env.children.link(trees)
pts = []
for k in range(16):
    rr = rng.uniform(48, 240); aa = rng.uniform(0, 2 * np.pi); cxx, cyy = rr * np.cos(aa), rr * np.sin(aa)
    for j in range(int(rng.integers(8, 26))):
        d = rng.uniform(0, 6 + rr * 0.1); t = rng.uniform(0, 2 * np.pi)
        pts.append((cxx + d * np.cos(t), cyy + d * np.sin(t)))
for j in range(40):
    rr = rng.uniform(45, 330); aa = rng.uniform(0, 2 * np.pi); pts.append((rr * np.cos(aa), rr * np.sin(aa)))
pts = np.array(pts); zt = H(pts[:, 0].copy(), pts[:, 1].copy())
for i, (x, y) in enumerate(pts):
    con = rng.uniform() < 0.6
    o = bpy.data.objects.new("Field_Tree_%03d" % i, me_c if con else me_b); trees.objects.link(o)
    s = rng.uniform(0.65, 1.2); o.scale = (s, s, s * rng.uniform(0.9, 1.25))
    o.location = (x, y, zt[i] - 0.3); o.rotation_euler = (rng.normal(0, 0.03), rng.normal(0, 0.03), rng.uniform(0, 6.28))
print("trees", len(pts))
def cabin(bm):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((7, 5, 3, 1)) @ Matrix.Translation((0, 0, 0.5)))
for_cab = mk_mesh("Field_Cabin", cabin); for_cab.materials.append(m_wall)
cx_, cy_ = 95.0, 150.0; cz_ = float(H(np.array([cx_]), np.array([cy_]))[0])
cab = bpy.data.objects.new("Field_Cabin", for_cab); env.objects.link(cab); cab.location = (cx_, cy_, cz_ - 0.2); cab.rotation_euler = (0, 0, math.radians(-30))
rf = bpy.data.meshes.new("Field_Cabin_Roof")
rf.from_pydata([(-3.8, -2.8, 3.0), (3.8, -2.8, 3.0), (3.8, 2.8, 3.0), (-3.8, 2.8, 3.0), (-3.8, 0, 4.9), (3.8, 0, 4.9)], [], [(0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)])
rf.materials.append(m_roof); ro = bpy.data.objects.new("Field_Cabin_Roof", rf); env.objects.link(ro); ro.parent = cab
for k, xw in enumerate((-1.8, 1.4)):
    wm = bpy.data.meshes.new("Field_Cabin_Window_%d" % k)
    wm.from_pydata([(xw - 0.5, -2.52, 1.0), (xw + 0.5, -2.52, 1.0), (xw + 0.5, -2.52, 1.9), (xw - 0.5, -2.52, 1.9)], [], [(0, 1, 2, 3)])
    wm.materials.append(m_win); w = bpy.data.objects.new("Field_Cabin_Window_%d" % k, wm); env.objects.link(w); w.parent = cab

# ------------------------------------------------------------------ grass tufts (geometry nodes, near the mount) and a few stones
def tuft(bm):
    r = np.random.default_rng(3)
    for k in range(28):
        a = r.uniform(0, 6.28); d = r.uniform(0, 0.035); x0, y0 = d * math.cos(a), d * math.sin(a)
        h = r.uniform(0.025, 0.075); w = r.uniform(0.0025, 0.0045); lean = r.uniform(0.15, 0.6); la = r.uniform(0, 6.28)
        ux, uy = -math.sin(la), math.cos(la)
        tip = Vector((x0 + math.cos(la) * lean * h, y0 + math.sin(la) * lean * h, h))
        mid = Vector((x0 + math.cos(la) * lean * h * 0.35, y0 + math.sin(la) * lean * h * 0.35, h * 0.55))
        v = [bm.verts.new((x0 - ux * w, y0 - uy * w, -0.005)), bm.verts.new((x0 + ux * w, y0 + uy * w, -0.005)),
             bm.verts.new(mid + Vector((ux, uy, 0)) * w * 0.6), bm.verts.new(mid - Vector((ux, uy, 0)) * w * 0.6), bm.verts.new(tip)]
        bm.faces.new((v[0], v[1], v[2], v[3])); bm.faces.new((v[3], v[2], v[4]))
me_t = mk_mesh("Field_GrassTuft", tuft)
m_gr, ntg = nodes_mat("field_grass_blade"); pg = principled(ntg); pg.inputs["Roughness"].default_value = 0.8
oi = ntg.nodes.new("ShaderNodeObjectInfo"); crg = ntg.nodes.new("ShaderNodeValToRGB"); eg = crg.color_ramp.elements
eg[0].color = (0.028, 0.050, 0.016, 1); eg[1].color = (0.075, 0.075, 0.034, 1)
ntg.links.new(oi.outputs["Random"], crg.inputs[0]); ntg.links.new(crg.outputs[0], pg.inputs["Base Color"])
me_t.materials.append(m_gr)
tuft_o = bpy.data.objects.new("Field_GrassTuft", me_t); env.objects.link(tuft_o); tuft_o.hide_set(True); tuft_o.hide_render = True
ng = bpy.data.node_groups.new("Field_Grass", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
pos = ng.nodes.new("GeometryNodeInputPosition")
ln = ng.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; ng.links.new(pos.outputs[0], ln.inputs[0])
mr = ng.nodes.new("ShaderNodeMapRange"); mr.clamp = True
mr.inputs["From Min"].default_value = 5.0; mr.inputs["From Max"].default_value = 15.0; mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
ng.links.new(ln.outputs["Value"], mr.inputs["Value"])
rp = ng.nodes.new("FunctionNodeRandomValue"); rp.data_type = "FLOAT"
cmp = ng.nodes.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "LESS_THAN"
ng.links.new([o for o in rp.outputs if o.type == "VALUE"][0], cmp.inputs[0]); ng.links.new(mr.outputs["Result"], cmp.inputs[1])
dist = ng.nodes.new("GeometryNodeDistributePointsOnFaces"); dist.inputs["Density"].default_value = 130.0
dist.inputs["Seed"].default_value = 16
ng.links.new(gi.outputs[0], dist.inputs["Mesh"]); ng.links.new(cmp.outputs[0], dist.inputs["Selection"])
obi = ng.nodes.new("GeometryNodeObjectInfo"); obi.inputs["Object"].default_value = tuft_o
rv = ng.nodes.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"; rv.inputs["Min"].default_value = (-0.12, -0.12, 0.0); rv.inputs["Max"].default_value = (0.12, 0.12, 6.28)
rs = ng.nodes.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"; fl = [i for i in rs.inputs if i.type == "VALUE" and i.name in ("Min", "Max")]; fl[0].default_value = 0.55; fl[1].default_value = 1.35
inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
ng.links.new(dist.outputs["Points"], inst.inputs["Points"]); ng.links.new(obi.outputs["Geometry"], inst.inputs["Instance"])
ng.links.new(rv.outputs[0], inst.inputs["Rotation"]); ng.links.new([o for o in rs.outputs if o.type == "VALUE"][0], inst.inputs["Scale"])
join = ng.nodes.new("GeometryNodeJoinGeometry"); ng.links.new(gi.outputs[0], join.inputs[0]); ng.links.new(inst.outputs[0], join.inputs[0])
ng.links.new(join.outputs[0], go.inputs[0])
mod = ground.modifiers.new("Field_Grass", "NODES"); mod.node_group = ng
def rock(bm, seed):
    r = np.random.default_rng(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in res["verts"]:
        v.co *= float(r.uniform(0.75, 1.15)); v.co.z *= 0.6
m_rock = flat_mat("field_stone", (0.085, 0.080, 0.072), 0.8)
rocks = [mk_mesh("Field_Stone_%d" % k, lambda bm, k=k: rock(bm, 40 + k)) for k in range(3)]
for m in rocks: m.materials.append(m_rock)
keep_out = [((-0.05, 1.25), (-0.95, -0.30)), ((-0.40, 0.40), (0.20, 1.40))]
ns = 0
while ns < 70:
    rr = 0.6 + 9.0 * rng.uniform() ** 1.5; aa = rng.uniform(0, 6.28); x, y = rr * math.cos(aa), rr * math.sin(aa)
    if any(a[0] < x < a[1] and b[0] < y < b[1] for a, b in keep_out): continue
    if min(math.hypot(x - cx, y - cy) for cx, cy, _, _ in CONTACTS) < 0.35: continue
    s_ = float(rng.uniform(0.02, 0.09)); z = float(H(np.array([x]), np.array([y]))[0])
    o = bpy.data.objects.new("Field_Stone_%02d" % ns, rocks[ns % 3]); env.objects.link(o)
    o.location = (x, y, z - 0.25 * s_); o.scale = (s_ * rng.uniform(0.8, 1.3), s_, s_); o.rotation_euler = (0, 0, rng.uniform(0, 6.28)); ns += 1

# ------------------------------------------------------------------ levelling feet: extend each foot to the ground, pad swivelled to the slope
for i, (x, y) in FEET.items():
    hg = float(Hs(np.array([x]), np.array([y]))[0]); d = -hg
    gx, gy = grad(x, y); n = Vector((-gx, -gy, 1.0)).normalized()
    q = Vector((0, 0, 1)).rotation_difference(n)
    piv = Vector((x, y, 0.040 - d))
    Rm = Matrix.Translation(piv) @ q.to_matrix().to_4x4() @ Matrix.Translation(-piv)
    names = [o.name for o in sc.objects if o.name.startswith("Base_LevellingFoot_") and o.name.endswith("_%d" % i) and "_Nut_" not in o.name]
    for nm in names:
        o = sc.objects[nm]
        mw = Matrix.Translation((0, 0, -d)) @ o.matrix_world
        if "_Pad_" in nm or "_Sole_" in nm: mw = Rm @ mw
        o.matrix_world = mw
    knob_bot = 0.400 - d
    print("foot %d: ground %.1f mm, extended %.1f mm, pad tilt %.2f deg, knob-to-lock-wheel %.1f mm, parts %s" % (i, hg * 1000, d * 1000, math.degrees(math.acos(n.z)), (knob_bot - 0.2315) * 1000, names))
    assert knob_bot - 0.2315 > 0.005
# caster and base clearance
for o in sc.objects:
    if o.type == "MESH" and o.name.startswith(("Base_Caster_Wheel", "Base_Hub", "Base_Leg_")):
        M = o.matrix_world; vs = np.array([(M @ v.co)[:] for v in o.data.vertices])
        gz = H(vs[:, 0].copy(), vs[:, 1].copy())
        print("clearance %-22s %.1f mm" % (o.name, (vs[:, 2] - gz).min() * 1000))

# ------------------------------------------------------------------ chair and power station rest on the ground
def settle(root_name, contacts, zc=0.0):
    root = sc.objects[root_name]
    P = np.array(contacts); g = Hs(P[:, 0].copy(), P[:, 1].copy())
    Am = np.column_stack([P[:, 0], P[:, 1], np.ones(len(P))]); a, b, c = np.linalg.lstsq(Am, g, rcond=None)[0]
    n = Vector((-a, -b, 1)).normalized(); q = Vector((0, 0, 1)).rotation_difference(n)
    p0 = Vector((P[:, 0].mean(), P[:, 1].mean(), zc))
    Mx = Matrix.Translation(Vector((p0.x, p0.y, a * p0.x + b * p0.y + c))) @ q.to_matrix().to_4x4() @ Matrix.Translation(-p0)
    newc = [Mx @ Vector((x, y, zc)) for x, y in contacts]
    gz = Hs(np.array([v.x for v in newc]), np.array([v.y for v in newc]))
    lift = max(float(gz[k] - newc[k].z) for k in range(len(newc)))
    Mx = Matrix.Translation((0, 0, lift)) @ Mx
    root.matrix_world = Mx @ root.matrix_world
    gaps = [((Mx @ Vector((x, y, zc))).z - float(Hs(np.array([(Mx @ Vector((x, y, zc))).x]), np.array([(Mx @ Vector((x, y, zc))).y]))[0])) * 1000 for x, y in contacts]
    print("settle %s tilt %.2f deg, contact gaps mm %s" % (root_name, math.degrees(math.acos(n.z)), [round(v, 1) for v in gaps]))
    return Mx
Mch = settle("Observing_Chair", CHAIR_F)
Mps = settle("Power_Station", PWR_C)
# mains cable and its ties follow the ground (the end at the power station moves with the station)
for nm in ("Cbl_Mains", "Cbl_Mains_Tie_1", "Cbl_Mains_Tie_2"):
    o = sc.objects[nm]
    if o.parent and o.parent.name in ("Power_Station", "Observing_Chair"):
        print(nm, "parented to", o.parent.name, "- moved with it"); continue
    M = o.matrix_world; Mi = M.inverted()
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    W = np.array([(M @ Vector(v))[:] for v in co])
    hz = H(W[:, 0].copy(), W[:, 1].copy())
    wz = 1 - ss(W[:, 2], 0.06, 0.25); wx = ss(W[:, 0], 0.93, 1.08)
    A1 = W.copy(); A1[:, 2] += wz * hz
    Mn = np.array(Mps); A2 = (np.column_stack([W, np.ones(len(W))]) @ Mn.T)[:, :3]
    Wn = A1 * (1 - wx)[:, None] + A2 * wx[:, None]
    L = np.array([(Mi @ Vector(v))[:] for v in Wn])
    o.data.vertices.foreach_set("co", L.astype(np.float32).ravel()); o.data.update()
    print(nm, "draped on the ground, max drop %.1f mm" % (-(Wn[:, 2] - W[:, 2]).min() * 1000))

# ------------------------------------------------------------------ night sky world
w = bpy.data.worlds.new("Night_Sky"); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
N_ = nt.nodes.new; Lk = nt.links.new
out = N_("ShaderNodeOutputWorld"); out.location = (1600, 0)
bg = N_("ShaderNodeBackground"); bg.location = (1400, 0); Lk(bg.outputs[0], out.inputs[0])
tc = N_("ShaderNodeTexCoord")
nrm = N_("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; Lk(tc.outputs["Generated"], nrm.inputs[0])
sep = N_("ShaderNodeSeparateXYZ"); Lk(nrm.outputs[0], sep.inputs[0])
sky = N_("ShaderNodeValToRGB"); el = sky.color_ramp.elements
el[0].position = 0.0; el[0].color = (0.0105, 0.0135, 0.026, 1)
el[1].position = 1.0; el[1].color = (0.0012, 0.0024, 0.0085, 1)
e = el.new(0.25); e.color = (0.0042, 0.0068, 0.0170, 1)
Lk(sep.outputs["Z"], sky.inputs[0])
def math_(op, a=None, b=None, va=None, vb=None):
    m = N_("ShaderNodeMath"); m.operation = op
    if a is not None: Lk(a, m.inputs[0])
    elif va is not None: m.inputs[0].default_value = va
    if b is not None: Lk(b, m.inputs[1])
    elif vb is not None: m.inputs[1].default_value = vb
    return m.outputs[0]
def dot_(vec_out, v):
    d = N_("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; Lk(vec_out, d.inputs[0]); d.inputs[1].default_value = v; return d.outputs["Value"]
def mixadd(c1, c2, fac):
    m = N_("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = "ADD"; m.clamp_result = False
    Lk(fac, m.inputs["Factor"]); Lk(c1, m.inputs[6]); Lk(c2, m.inputs[7]); return m.outputs[2]
def rgb(c):
    n = N_("ShaderNodeRGB"); n.outputs[0].default_value = (*c, 1); return n.outputs[0]
above = math_("SMOOTH_MIN", math_("MULTIPLY", sep.outputs["Z"], vb=12.0), vb=1.0, b=None)
above = math_("MAXIMUM", above, vb=0.0)
# light-pollution glow of a town beyond the hills, low in the north-east
gdir = (math.cos(math.radians(62)), math.sin(math.radians(62)), 0.0)
gd = math_("POWER", math_("MAXIMUM", dot_(nrm.outputs[0], gdir), vb=0.0), vb=3.0)
gz = math_("EXPONENT", math_("MULTIPLY", math_("MAXIMUM", sep.outputs["Z"], vb=0.0), vb=-7.0))
glow = math_("MULTIPLY", gd, gz)
col = mixadd(sky.outputs[0], rgb((0.030, 0.019, 0.009)), glow)
# Milky Way: soft band with dust lanes
mwn = Vector((0.35, -0.55, 0.76)).normalized()
band = math_("EXPONENT", math_("MULTIPLY", math_("POWER", dot_(nrm.outputs[0], tuple(mwn)), vb=2.0), vb=-1.0 / 0.11 ** 2))
nz = N_("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5.0; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.62; Lk(nrm.outputs[0], nz.inputs["Vector"])
dust = N_("ShaderNodeTexNoise"); dust.inputs["Scale"].default_value = 11.0; dust.inputs["Detail"].default_value = 8; Lk(nrm.outputs[0], dust.inputs["Vector"])
mw = math_("MULTIPLY", math_("MULTIPLY", band, math_("POWER", nz.outputs["Fac"], vb=2.2)), math_("MAXIMUM", math_("SUBTRACT", vb=None, va=1.25, b=math_("MULTIPLY", dust.outputs["Fac"], vb=1.6)), vb=0.0))
mw = math_("MULTIPLY", mw, above)
col = mixadd(col, rgb((0.020, 0.020, 0.024)), mw)
# stars: sparse Voronoi points, brightness from the cell colour, denser in the band, dimmed near the horizon
def stars(scale, thr, gain, extra=None):
    v = N_("ShaderNodeTexVoronoi"); v.voronoi_dimensions = "3D"; v.inputs["Scale"].default_value = scale; v.inputs["Randomness"].default_value = 1.0
    Lk(nrm.outputs[0], v.inputs["Vector"])
    core = math_("SUBTRACT", va=1.0, b=math_("MINIMUM", math_("DIVIDE", v.outputs["Distance"], vb=0.16), vb=1.0))
    core = math_("POWER", core, vb=3.0)
    sepc = N_("ShaderNodeSeparateColor"); Lk(v.outputs["Color"], sepc.inputs[0])
    t = thr if extra is None else None
    if extra is None:
        sel = math_("MAXIMUM", math_("SUBTRACT", sepc.outputs[0], vb=thr), vb=0.0)
    else:
        sel = math_("MAXIMUM", math_("SUBTRACT", sepc.outputs[0], b=math_("SUBTRACT", va=thr, b=math_("MULTIPLY", extra, vb=0.03))), vb=0.0)
    lum = math_("MULTIPLY", math_("MULTIPLY", math_("POWER", math_("DIVIDE", sel, vb=1.0 - thr), vb=2.0), vb=gain), core)
    tint = math_("MULTIPLY", sepc.outputs[1], vb=1.0)
    return lum, tint
lum1, _ = stars(240.0, 0.990, 9.0)
lum2, _ = stars(520.0, 0.975, 2.5, extra=band)
lum = math_("MULTIPLY", math_("ADD", lum1, lum2), math_("MULTIPLY", above, above))
col = mixadd(col, rgb((0.85, 0.90, 1.0)), lum)
Lk(col, bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0
old_world = sc.world
if old_world: old_world.use_fake_user = True
sc.world = w
# moonlight from behind the usual viewpoint, about 30 deg up
moon = bpy.data.lights.new("Moonlight", "SUN"); moon.energy = 0.70; moon.color = (0.72, 0.80, 1.0); moon.angle = math.radians(0.52)
try: moon.use_shadow = True
except Exception: pass
mo = bpy.data.objects.new("Moonlight", moon); env.objects.link(mo)
az, el_ = math.radians(-128.0), math.radians(31.0)
mdir = Vector((math.cos(el_) * math.cos(az), math.cos(el_) * math.sin(az), math.sin(el_)))
mo.rotation_euler = (-mdir).to_track_quat("-Z", "Y").to_euler(); mo.location = mdir * 30

# ------------------------------------------------------------------ studio, cameras, finder: kept in the file but not shown
studio = bpy.data.collections.get("Studio")
cams = bpy.data.collections.new("Cameras"); sc.collection.children.link(cams)
for o in list(sc.objects):
    if o.type == "CAMERA":
        for c in list(o.users_collection): c.objects.unlink(o)
        cams.objects.link(o)
if studio: studio.name = "Studio (daytime lights and floor)"
def lc(name, root=None):
    root = root or vl.layer_collection
    if root.collection.name == name: return root
    for ch in root.children:
        r = lc(name, ch)
        if r: return r
lc(cams.name).hide_viewport = True
if studio: lc(studio.name).exclude = True
fz = bpy.data.collections.get("GB16_Binocular_Finder")
if fz:
    lc(fz.name).hide_viewport = True; fz.hide_render = True
ctl = bpy.data.collections.get("Controls")
if ctl: lc(ctl.name).hide_viewport = True; print("Controls hidden:", [o.name for o in ctl.objects])
for scr in bpy.data.screens:
    for ar in scr.areas:
        for sp in ar.spaces:
            if sp.type in ("DOPESHEET_EDITOR", "GRAPH_EDITOR", "NLA_EDITOR", "SEQUENCE_EDITOR") and hasattr(sp, "show_markers"): sp.show_markers = False
print("studio objects", [o.name for o in studio.objects] if studio else None)

# ------------------------------------------------------------------ look of the viewport on opening
vs_ = sc.view_settings; vs_.view_transform = "AgX"; vs_.look = "AgX - Base Contrast" if "AgX - Base Contrast" in [l.name for l in bpy.types.ColorManagedViewSettings.bl_rna.properties["look"].enum_items] else vs_.look
vs_.exposure = float(argv[argv.index("--exposure") + 1]) if "--exposure" in argv else 2.1
try:
    sc.eevee.use_shadows = True
except Exception: pass
eye, tgt = Vector((-3.75, -5.85, 1.50)), Vector((0.05, -0.10, 1.12))
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type != "VIEW_3D": continue
        for sp in a.spaces:
            if sp.type != "VIEW_3D": continue
            sh = sp.shading; sh.type = "MATERIAL"; sh.use_scene_world = True; sh.use_scene_lights = True
            ov = sp.overlay
            for k in ("show_extras", "show_floor", "show_axis_x", "show_axis_y", "show_axis_z", "show_cursor", "show_relationship_lines", "show_outline_selected", "show_object_origins", "show_bones", "show_motion_paths"):
                if hasattr(ov, k): setattr(ov, k, False)
            sp.clip_start = 0.02; sp.clip_end = 3000.0; sp.lens = 50.0
            r3 = sp.region_3d
            if r3:
                r3.view_perspective = "PERSP"; r3.view_location = tgt
                r3.view_rotation = (tgt - eye).to_track_quat("-Z", "Y"); r3.view_distance = (tgt - eye).length
for o in sc.objects: o.select_set(False)
vl.objects.active = None
if SAVE:
    bpy.ops.wm.save_as_mainfile(filepath=SAVE, compress=True)
    print("saved", SAVE)
