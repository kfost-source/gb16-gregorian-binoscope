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
    _p("weld_bead", (0.32, 0.33, 0.35), 0.0, 0.42)                                                          # painted-over weld
    _p("screen_glass", (0.005, 0.005, 0.006), 0.0, 0.04, **{"Coat Weight": 1.0})
    m, b = _p("rubber_tyre", (0.010, 0.010, 0.011), 0.0, 0.85, **{"Specular IOR Level": 0.15})
    if b:
        nt = m.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3000.0
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

    def bump(m, b, scale, strength):
        nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexVoronoi"); nz.inputs["Scale"].default_value = scale
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = 0.0004
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    m, b = _p("upholstery", (0.030, 0.032, 0.037), 0.0, 0.55, **{"Specular IOR Level": 0.35, "Sheen Weight": 0.15})      # marine vinyl
    if b: bump(m, b, 700.0, 0.30)
    m, b = _p("upholstery_mesh", (0.014, 0.015, 0.017), 0.0, 0.9, **{"Sheen Weight": 0.3})                                 # woven centre panel
    if b: bump(m, b, 450.0, 0.8)
    m, b = _p("abs_dark", (0.022, 0.023, 0.026), 0.0, 0.5)
    if b: bump(m, b, 1500.0, 0.12)
    m, b = _p("abs_light", (0.33, 0.35, 0.37), 0.0, 0.5)
    if b: bump(m, b, 1500.0, 0.12)
    _p("lcd_glow", (0.6, 0.85, 1.0), 0.0, 0.4, **{"Emission Color": (0.6, 0.85, 1.0, 1.0), "Emission Strength": 1.5})
    _p("led_green", (0.05, 0.8, 0.2), 0.0, 0.4, **{"Emission Color": (0.05, 0.9, 0.2, 1.0), "Emission Strength": 2.0})
    m, b = _p("powder_black", (0.016, 0.016, 0.017), 0.0, 0.5)
    if b: bump(m, b, 2200.0, 0.15)
    # controller board and weather probe (round 4)
    _p("pcb_core", (0.42, 0.40, 0.24), 0.0, 0.7)
    _p("pcb_mask", (0.008, 0.10, 0.035), 0.0, 0.22, **{"Alpha": 0.94, "Coat Weight": 0.6, "Coat Roughness": 0.08})
    _p("pcb_copper", (0.85, 0.50, 0.28), 1.0, 0.35)
    _p("pcb_green", (0.010, 0.18, 0.07), 0.0, 0.25, **{"Coat Weight": 0.6, "Coat Roughness": 0.08})
    _p("pcb_black", (0.010, 0.011, 0.012), 0.0, 0.25, **{"Coat Weight": 0.6, "Coat Roughness": 0.08})
    _p("tin", (0.80, 0.81, 0.80), 1.0, 0.28)
    m, b = _p("ic_black", (0.012, 0.012, 0.013), 0.0, 0.55)
    if b: bump(m, b, 3000.0, 0.08)
    _p("mlcc_tan", (0.36, 0.25, 0.15), 0.0, 0.5)
    _p("terminal_green", (0.06, 0.40, 0.13), 0.0, 0.45)
    _p("cap_blue", (0.02, 0.09, 0.40), 0.0, 0.3, **{"Coat Weight": 0.4})
    _p("gold_pin", (0.95, 0.72, 0.36), 1.0, 0.22)
    _p("wire_red", (0.55, 0.02, 0.015), 0.0, 0.35)
    _p("wire_blue", (0.02, 0.08, 0.45), 0.0, 0.35)
    _p("wire_white", (0.80, 0.80, 0.77), 0.0, 0.35)
    _p("wire_black", (0.012, 0.012, 0.013), 0.0, 0.35)
    m, b = _p("asa_white", (0.86, 0.86, 0.83), 0.0, 0.45)
    if b: bump(m, b, 2500.0, 0.06)
    m, b = _p("ptfe_white", (0.92, 0.92, 0.91), 0.0, 0.8, **{"Subsurface Weight": 0.3})
    if b: bump(m, b, 4000.0, 0.2)

