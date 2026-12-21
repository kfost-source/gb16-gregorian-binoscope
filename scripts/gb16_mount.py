"""
GB-16 alt-azimuth mount: raked twin-arm fork on a motorised lifting pier with a three-leg outrigger base.

World frame (mm): Z up, floor at Z = 0. The altitude axis is the X axis through (0, 0, H).
The instrument looks toward -Y; the observer stands on the +Y side.  The fork is raked forward so the
space below and behind the eyepieces stays clear all the way to the zenith.

Every part of the mount comes from the FreeCAD model (cad/gb16_mountcad.py); this script places the imported parts
in the scene (those that turn in azimuth under AZ_Axis), gives them their look and adds the printed markings.
"""
import math
from math import sin, cos, pi, radians, hypot

import bpy
from mathutils import Vector, Matrix

import gb16_lib as L
from gb16_lib import MM, T, R
from gb16_ota import basis, apply_look


class Mount:
    def __init__(self, P, top, ota, man):
        g = man["mount"]
        self.P, self.ota, self.H = P, ota, g["H"]
        self.RAKE = g["RAKE"]             # fork base is this far in front of the altitude axis
        self.DROP = 560.0                 # top of the cross-beam below the altitude axis
        self.XI = g["XI"]                 # inner face of the fork arms
        self.XT = 60.0                    # arm thickness
        self.LEG_R = g["LEG_R"]           # foot radius from the pier axis
        self.C = L.collection("Mount", top)
        self.CF = L.collection("Mount.Fasteners", self.C)
        self.ROOT = L.empty("GB16_Mount", (0, 0, 0), coll=self.C, size=300)
        self.z_xb1 = self.H - self.DROP
        self.z_xb0 = self.z_xb1 - 90.0
        self.z_azm = g["z_azm"]
        self.z_top0 = g["z_top0"]
        self.Z_COL1 = g["Z_COL1"]         # top of the fixed outer column
        self.AZ = L.empty("AZ_Axis", (0, -self.RAKE, self.z_azm), parent=self.ROOT, coll=self.C, size=200, kind='SINGLE_ARROW')
        bpy.context.view_layer.update()

    def reg(self, ob, mass=None, az=False, coll=None):
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        (coll or self.C).objects.link(ob)
        par = self.AZ if az else self.ROOT
        Mw = ob.matrix_basis.copy()
        ob.parent = par
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = par.matrix_world.inverted() @ Mw
        if mass is not None:
            ob["mass_kg"] = float(mass)
        return ob

    # =============================================================================
    def build(self, cad):
        objs, man = cad
        n = 0
        for m in man["parts"]:
            if m["frame"] != "floor":
                continue
            ob = objs[m["name"]]
            apply_look(ob, m)
            self.reg(ob, mass=max(m["mass_g"], 0.0) / 1000.0, az=(m["group"] == "az"), coll=self.CF if m["kind"] == "fastener" else None)
            n += 1
        print(f"[geom] {n} parts of the mount imported from the CAD model")
        self.markings()

    def markings(self):
        """Printed and engraved markings (not parts)."""
        y0 = -self.RAKE
        tx = L.text("Logo_Fork", "GB-16", 34.0, 0.5, mat='text_dark', spacing=1.08)
        tx.matrix_basis = basis((1, 0, 0), (0, 0, 1), (0, -1, 0), (0, y0 - 108.05, (self.z_xb0 + self.z_xb1) / 2))
        self.reg(tx, az=True)
        ticks = []
        for k in range(36):
            a = 2 * pi * k / 36
            tk = L.box("t", 0.6, 0.5, 7.0 if k % 3 == 0 else 4.0, center=(0, 0, 0), mats=['text_dark'])
            tk.matrix_basis = T(143.6 * cos(a), y0 + 143.6 * sin(a), self.z_azm + 16.0) @ Matrix.Rotation(a + pi / 2, 4, 'Z')
            ticks.append(tk)
        self.reg(L.join(ticks, "Az_ScaleTicks"), az=True)
        tx = L.text("Label_Height", "HEIGHT", 4.6, 0.3, mat='text_white')
        tx.matrix_basis = basis((-1, 0, 0), (0, 0, 1), (0, 1, 0), (-6.0, y0 + 132.05, 474.0))
        self.reg(tx)

    # -----------------------------------------------------------------------------
    def report(self, m_ota, on_tube=()):
        """Static stability of the complete instrument (worst case over all azimuths).
        on_tube: the parts of the altitude drive that sit on the trunnions (still in the telescope frame here); they are
        centred on the altitude axis and count with the rotating part of the mount."""
        bpy.context.view_layer.update()
        rot, fix = [], []
        for o in on_tube:
            if "mass_kg" in o.keys() and o.type == 'MESH':
                vol, cen = L.volume_centroid(o.data, o.matrix_world)
                rot.append((o["mass_kg"], Vector((cen.x if vol > 0 else 0.0, 0.0, self.H * MM))))
        for o in bpy.data.objects:
            if "mass_kg" not in o.keys() or o.type != 'MESH':
                continue
            p = o
            is_m = False
            is_az = False
            while p is not None:
                if p == self.AZ:
                    is_az = True
                if p == self.ROOT:
                    is_m = True
                p = p.parent
            if not is_m:
                continue
            vol, cen = L.volume_centroid(o.data, o.matrix_world)
            if vol <= 0:
                cen = o.matrix_world.translation.copy()
            (rot if is_az else fix).append((o["mass_kg"], cen))
        m_rot = sum(m for m, c in rot)
        m_fix = sum(m for m, c in fix)
        c_rot = sum((c * m for m, c in rot), Vector((0, 0, 0)))
        c_fix = sum((c * m for m, c in fix), Vector((0, 0, 0)))
        ota_c = Vector((0, 0, self.H * MM))
        M_az = m_rot + m_ota
        c_az = (c_rot + ota_c * m_ota) / M_az
        M = M_az + m_fix
        c_all = (c_rot + ota_c * m_ota + c_fix) / M
        pier = Vector((0, -self.RAKE * MM, 0))
        # horizontal offset of the rotating mass from the azimuth axis (swings round with azimuth)
        e_rot = hypot(c_az.x - pier.x, c_az.y - pier.y)
        e_fix = (c_fix / m_fix) - pier if m_fix else Vector((0, 0, 0))
        e_worst = (e_rot * M_az + hypot(e_fix.x, e_fix.y) * m_fix) / M
        r_tip = (self.LEG_R - 30.0) * MM * 0.5          # incircle of the foot triangle
        margin = r_tip - e_worst
        tip_deg = math.degrees(math.atan2(margin, c_all.z))
        out = dict(mount_mass_kg=m_rot + m_fix, mount_rotating_kg=m_rot, mount_fixed_kg=m_fix, total_mass_kg=M, cg_height_m=c_all.z, cg_offset_worst_m=e_worst,
                   tipping_radius_m=r_tip, tip_angle_deg=tip_deg, az_moment_Nm=M_az * 9.81 * e_rot,
                   altitude_axis_height_mm=[self.Z_COL1 + 8.0 + (self.H - self.z_top0), self.Z_COL1 + 8.0 + (self.H - self.z_top0) + 400.0],   # rev L (P5-SAF-10c): the flange lands on the 8 mm collar on top of the outer column (1384, was 1376)
                   altitude_axis_height_shown_mm=self.H)
        print(f"[mount] rotating mass {m_rot:.1f} kg, fixed {m_fix:.1f} kg, total with OTA {M:.1f} kg")
        print(f"[mount] CG height {c_all.z:.3f} m, worst-case horizontal CG offset {e_worst * 1000:.0f} mm, tipping radius {r_tip * 1000:.0f} mm "
              f"-> static tip angle {tip_deg:.1f} deg ; azimuth bearing moment {out['az_moment_Nm']:.0f} N.m")
        print(f"[mount] altitude-axis height range {out['altitude_axis_height_mm']}")
        return out
