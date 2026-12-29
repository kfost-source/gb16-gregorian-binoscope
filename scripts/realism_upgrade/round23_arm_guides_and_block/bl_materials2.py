"""Materials added by the realism upgrade (created only if missing)."""
import bpy
def _p(name, base, metallic=0.0, rough=0.5, **kw):
    m = bpy.data.materials.get(name)
    if m: return m, None
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*base, 1.0); b.inputs["Metallic"].default_value = metallic; b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        try: b.inputs[k].default_value = v
        except Exception as e: print("mat", name, k, e)
    m.diffuse_color = (*base, 1.0)
    return m, b
def ensure():
    _p("label_white", (0.86, 0.86, 0.84), 0.0, 0.32, **{"Coat Weight": 0.35, "Coat Roughness": 0.12})   # printed vinyl with laminate
    _p("label_ink", (0.002, 0.002, 0.0025), 0.0, 0.9, **{"Specular IOR Level": 0.03})                                                       # black print
    _p("birch_ply", (0.60, 0.42, 0.24), 0.0, 0.55)
    _p("weld_bead", (0.32, 0.33, 0.35), 0.0, 0.42)                                                          # painted-over weld
    _p("screen_glass", (0.005, 0.005, 0.006), 0.0, 0.04, **{"Coat Weight": 1.0})
    m, b = _p("rubber_tyre", (0.010, 0.010, 0.011), 0.0, 0.85, **{"Specular IOR Level": 0.15})
    if b:
        nt = m.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3000.0
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
