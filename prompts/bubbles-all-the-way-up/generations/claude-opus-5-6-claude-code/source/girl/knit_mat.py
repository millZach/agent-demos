"""Brings the sweater into Blender: yarn meshes and loose fibres, faded mustard wool."""
import bpy
from world import *
import build


def wool(name="girl_wool", col=((.232, .135, .039), (.364, .236, .081), (.464, .333, .147))):          # a touch darker than her skin, so that her face stays the brightest place
    m, g = material(name); at = g.add("ShaderNodeAttribute", attribute_name="yarn"); n, ply, row = g.sep(at.outputs["Vector"]); p = g.coord(); f, _ = g.noise(p, 1500., 3, .6); big, _ = g.noise(p, 11., 3, .5)
    k = g.m("ADD", g.m("MULTIPLY", n, .55), g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", f, .5), .7), g.m("ADD", .5, g.m("MULTIPLY", g.m("SUBTRACT", big, .5), .9)))); c = g.ramp(k, [(.10, col[0]), (.5, col[1]), (.92, col[2])]); c = g.mix(g.ramp(ply, [(.78, .55), (.98, 0.)]), c, (.105, .056, .016)); b = g.add("ShaderNodeBsdfPrincipled"); I = b.inputs
    g.put(I["Base Color"], c); I["Roughness"].default_value = .92; I["Specular IOR Level"].default_value = .25; I["Sheen Weight"].default_value = .55; I["Sheen Roughness"].default_value = .45; I["Sheen Tint"].default_value = (1., .86, .60, 1); I["Subsurface Weight"].default_value = .35; I["Subsurface Radius"].default_value = (1., .62, .25); I["Subsurface Scale"].default_value = .0014
    bm = g.add("ShaderNodeBump"); bm.inputs["Distance"].default_value = .0004; bm.inputs["Strength"].default_value = .8; g.put(bm.inputs["Height"], f); g.put(I["Normal"], bm.outputs[0]); g.out(b.outputs[0]); return m


def fibre():
    m, g = material("girl_fuzz"); b = g.add("ShaderNodeBsdfHairPrincipled", model="CHIANG", parametrization="COLOR"); b.inputs["Color"].default_value = (.60, .42, .16, 1); b.inputs["Roughness"].default_value = .45; b.inputs["Radial Roughness"].default_value = .5; g.out(b.outputs[0]); return m


def add(col, d):
    mm = wool()
    for k in ("near", "far"):
        o = build.mesh(f"girl_knit_{k}", d[k + "_v"], d[k + "_f"], [mm], col, dict(yarn=d[k + "_a"]))
        if k == "near": s = o.modifiers.new("round yarn", "SUBSURF"); s.levels = 0; s.render_levels = 1                    # nine sides are seen as facets when the sweater is sharp
    if "darn_v" in d.files: build.mesh("girl_darn", d["darn_v"], d["darn_f"], [wool("girl_darn", ((.150, .106, .042), (.262, .196, .084), (.368, .288, .146)))], col, dict(yarn=d["darn_a"]))
    P, r = d["fuzz_p"], d["fuzz_r"]; import numpy as np
    build.curves("girl_fuzz", P, np.repeat(r[:, None], P.shape[1], 1) * np.linspace(1, .4, P.shape[1])[None], np.zeros(len(P)), fibre(), col)
