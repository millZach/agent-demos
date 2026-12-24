"""Teeth, gums and the dark of her mouth in Blender (forms: mouth.py). Attributes: edge = 0 at the neck .. 1 at the edge of a tooth, tooth = a number for every tooth, far = distance from the middle (1 = 22 mm)."""
import math, os, sys
import numpy as np
import place
from world import *


def enamel(name):
    """not white: ivory at the neck, paler in the middle, a little glassy and bluish at the edge, chalky flecks on the new teeth, a wet film"""
    m, g = material(name); at = lambda n: g.add("ShaderNodeAttribute", attribute_name=n).outputs["Fac"]; e, k = at("edge"), at("tooth"); far = at("far"); p = g.coord("Object"); big, _ = g.noise(p, 330., 3, .5); fine, _ = g.noise(g.v("MULTIPLY", p, (900., 900., 260.)), 1., 3, .55); fleck, _ = g.noise(p, 520., 2, .5)
    c = g.ramp(e, [(0., (.78, .610, .390)), (.22, (.910, .805, .610)), (.62, (.955, .880, .715)), (.90, (.925, .865, .725)), (1., (.800, .750, .640))]); c = g.mix(g.ramp(fleck, [(.60, 0.), (.70, .30)]), c, (.90, .87, .79)); c = g.mix(g.m("MULTIPLY", k, .22), c, (.780, .690, .520)); c = g.mix(g.ramp(big, [(.35, .16), (.65, 0.)]), c, (.760, .665, .510)); c = g.mix(g.ramp(far, [(.22, 0.), (.45, .30), (.80, .78)]), c, (.300, .200, .120))        # further back in the mouth less light comes in
    b = g.add("ShaderNodeBsdfPrincipled"); I = b.inputs; g.put(I["Base Color"], c); g.put(I["Roughness"], g.ramp(fine, [(.3, .22), (.7, .36)])); I["IOR"].default_value = 1.62; b.subsurface_method = "RANDOM_WALK"; I["Subsurface Weight"].default_value = .15; I["Subsurface Radius"].default_value = (1., .80, .55); I["Subsurface Scale"].default_value = .0005; I["Coat Weight"].default_value = 1.; I["Coat Roughness"].default_value = .06; I["Coat IOR"].default_value = 1.36
    bm = g.add("ShaderNodeBump"); bm.inputs["Distance"].default_value = .00006; bm.inputs["Strength"].default_value = .6; g.put(bm.inputs["Height"], fine); g.put(I["Normal"], bm.outputs[0]); g.out(b.outputs[0]); return m


def flesh(name, col, deep, coat=1., rough=.32, lump=.00012):
    m, g = material(name); p = g.coord("Object"); n, _ = g.noise(p, 420., 4, .6); s, _ = g.noise(p, 1500., 2, .5); b = g.add("ShaderNodeBsdfPrincipled"); I = b.inputs; g.put(I["Base Color"], g.mix(g.ramp(n, [(.35, 0.), (.7, 1.)]), col, deep)); I["Roughness"].default_value = rough; b.subsurface_method = "RANDOM_WALK"; I["Subsurface Weight"].default_value = 1.; I["Subsurface Radius"].default_value = (1., .30, .18); I["Subsurface Scale"].default_value = .0011; I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = .08; I["Coat IOR"].default_value = 1.36
    bm = g.add("ShaderNodeBump"); bm.inputs["Distance"].default_value = lump; bm.inputs["Strength"].default_value = .5; g.put(bm.inputs["Height"], g.m("ADD", g.m("MULTIPLY", n, .7), g.m("MULTIPLY", s, .4))); g.put(I["Normal"], bm.outputs[0]); g.out(b.outputs[0]); return m


def dark(name):
    m, g = material(name); b = g.add("ShaderNodeBsdfPrincipled"); I = b.inputs; I["Base Color"].default_value = (.035, .0085, .0075, 1); I["Roughness"].default_value = .55; I["Coat Weight"].default_value = .25; I["Coat Roughness"].default_value = .25; g.out(b.outputs[0]); return m


def add(col, d, mesh):
    """the objects girl_m_... from the arrays m_* of head.npz. mesh: build.mesh"""
    mats = dict(teeth_up=lambda: enamel("girl_enamel"), gum_up=lambda: flesh("girl_gum", (.470, .150, .128), (.400, .110, .098)), mouth=lambda: dark("girl_dark_mouth"), tongue2=lambda: flesh("girl_tongue2", (.40, .125, .110), (.330, .095, .085), .8, .40, .0002)); made = {}; out = []
    for k in ("teeth_up", "teeth_low", "gum_up", "gum_low", "mouth", "tongue2"):
        if f"m_{k}_v" not in d.files: continue
        q = k.replace("low", "up"); made[q] = made.get(q) or mats[q](); out.append(mesh("girl_m_" + k, d[f"m_{k}_v"], d[f"m_{k}_f"], [made[q]], col, dict(edge=d[f"m_{k}_e"], tooth=d[f"m_{k}_n"], far=np.clip(np.abs(place.back(d[f"m_{k}_v"].astype(float))[:, 0]) / 22., 0, 1))))
    return out
