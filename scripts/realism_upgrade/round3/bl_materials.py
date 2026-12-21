"""Extra physically based materials used by the upgraded parts (created only if missing)."""
import bpy

def _principled(name, base, metallic=0.0, rough=0.5, **kw):
    m = bpy.data.materials.get(name)
    if m:
        return m, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        try:
            b.inputs[k].default_value = v
        except Exception as e:
            print("mat input", name, k, e)
    m.diffuse_color = (*base, 1.0)
    return m, b

def _bump_noise(m, b, scale, strength, detail=4.0):
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

def _braid(m, b, scale=900.0):
    """Woven sleeve: two crossed wave patterns as bump and slight colour variation."""
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w1 = nt.nodes.new("ShaderNodeTexWave"); w1.wave_type = 'BANDS'; w1.bands_direction = 'DIAGONAL'
    w1.inputs["Scale"].default_value = scale
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, -1.0, 1.0)
    w2 = nt.nodes.new("ShaderNodeTexWave"); w2.wave_type = 'BANDS'; w2.bands_direction = 'DIAGONAL'
    w2.inputs["Scale"].default_value = scale
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = 'MAXIMUM'
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.0002
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], w2.inputs["Vector"])
    nt.links.new(w1.outputs["Fac"], mx.inputs[0]); nt.links.new(w2.outputs["Fac"], mx.inputs[1])
    nt.links.new(mx.outputs["Value"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

def ensure():
    m, b = _principled("cable_pur", (0.020, 0.020, 0.022), 0.0, 0.42)          # PUR / TPE sheath, satin black
    if b: _bump_noise(m, b, 600.0, 0.03)
    m, b = _principled("cable_pvc_grey", (0.16, 0.165, 0.17), 0.0, 0.38)
    if b: _bump_noise(m, b, 600.0, 0.03)
    m, b = _principled("braid_sleeve", (0.030, 0.030, 0.033), 0.0, 0.62)       # PET braided sleeving
    if b: _braid(m, b)
    m, b = _principled("wire_enamel", (0.55, 0.20, 0.05), 1.0, 0.30)           # enamelled copper wire
    m, b = _principled("fabric_black", (0.012, 0.012, 0.013), 0.0, 0.92)       # neoprene / nylon strap
    if b: _bump_noise(m, b, 2500.0, 0.25, 2.0)
    m, b = _principled("velcro", (0.02, 0.02, 0.02), 0.0, 1.0)
    if b: _bump_noise(m, b, 6000.0, 0.6, 1.0)
    m, b = _principled("glass_clear", (1.0, 1.0, 1.0), 0.0, 0.0)
    if b:
        for k, v in (("Transmission Weight", 1.0), ("IOR", 1.52)):
            try: b.inputs[k].default_value = v
            except Exception: pass
    m, b = _principled("glass_reflex", (1.0, 0.82, 0.80), 0.0, 0.0)            # dichroic reflector window of the sight
    if b:
        for k, v in (("Transmission Weight", 0.92), ("IOR", 1.52), ("Coat Weight", 1.0), ("Coat Tint", (1.0, 0.55, 0.5, 1.0))):
            try: b.inputs[k].default_value = v
            except Exception: pass
    m, b = _principled("brass_mass", (0.78, 0.62, 0.28), 1.0, 0.32)
    m, b = _principled("copper", (0.86, 0.46, 0.30), 1.0, 0.28)
    m, b = _principled("magnet_nickel", (0.72, 0.72, 0.70), 1.0, 0.12)
    m, b = _principled("pcb_green", (0.02, 0.16, 0.06), 0.0, 0.35)
    m, b = _principled("label_silver", (0.72, 0.73, 0.74), 1.0, 0.45)
    m, b = _principled("plastic_grey", (0.22, 0.225, 0.23), 0.0, 0.5)
    if b: _bump_noise(m, b, 900.0, 0.04)
    m, b = _principled("polyimide", (0.75, 0.42, 0.06), 0.0, 0.25)             # Kapton film heater
    m, b = _principled("pu_tread", (0.50, 0.12, 0.04), 0.0, 0.45)              # polyurethane tyre
    m, b = _principled("bubble_fluid", (0.55, 0.85, 0.25), 0.0, 0.05)
    if b:
        for k, v in (("Transmission Weight", 0.85), ("IOR", 1.36)):
            try: b.inputs[k].default_value = v
            except Exception: pass
