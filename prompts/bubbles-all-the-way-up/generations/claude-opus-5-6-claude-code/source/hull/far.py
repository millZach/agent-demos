"""What stands behind the ship's shoulder: roof, tanks in a cradle, radiators, a mast, and the stars. World coordinates (x, y, z)."""
import bpy, math, numpy as np
from mathutils import Vector
from parts import *
from skin import material, painted
def beam(b, p, q, r, n=8): b.add(tube([p, q], r, n), tone=RNG.normal(0, .3))
def truss(b, p, q, w, bays, up=(0, 0, 1), rc=.07, rd=.04):
    """square lattice girder from p to q, width w"""
    p, q = np.array(p, float), np.array(q, float); t = (q - p) / np.linalg.norm(q - p); s = np.cross(t, up); s /= np.linalg.norm(s); u = np.cross(s, t); c = [s * a * w / 2 + u * d * w / 2 for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; L = np.linalg.norm(q - p) / bays
    for o in c: beam(b, p + o, q + o, rc, 10)
    for i in range(bays + 1):
        a = p + t * L * i
        for k in range(4):
            beam(b, a + c[k], a + c[(k + 1) % 4], rd, 6)
            if i < bays: beam(b, a + c[k if i % 2 else (k + 1) % 4], a + t * L + c[(k + 1) % 4 if i % 2 else k], rd, 6)
def ball(R, n=96, m=48): a = np.linspace(-math.pi / 2, math.pi / 2, m); return lathe([(max(1e-4, R * math.cos(t)), R * math.sin(t)) for t in a], n, rub=9.)

def build(C, M, bend):
    b = {k: Bag() for k in ("fpart", "steel", "fwhite", "dark", "pipe", "foil")}; r = np.random.default_rng(4)
    # spine: a girder that runs aft above the roof, tanks hang in it
    truss(b["fpart"], (-70, 17, 12.2), (44, 17, 12.2), 2.6, 38, rc=.11, rd=.06)
    for x in range(-66, 44, 12): beam(b["fpart"], (x, 17, 4.9), (x, 17, 11), .14, 12); beam(b["fpart"], (x - 2.4, 17, 4.9), (x, 17, 10.8), .08, 10)
    for i, x in enumerate((-20.5, -29.5, -38.5)):
        v, f, e = ball(3.5); b["fwhite"].add((v[:, [0, 2, 1]] + (x, 21.8, 12.6), f, e), tone=(-.1, 0, .3)[i])
        for z in (-1.6, 0., 1.6): k = math.sqrt(3.5 ** 2 - z * z) + .03; a = np.linspace(0, 2 * math.pi, 97); b["steel"].add(tube(np.c_[x + k * np.cos(a), 21.8 + k * np.sin(a), np.full(97, 12.6 + z)], .045, 6))
        for a in (-2.4, 2.4): beam(b["fpart"], (x + a, 18.2, 11), (x + a * .8, 19.4, 11.6), .09)
    # radiators: tall thin panels standing on the roof, ribs of pipe, one torn
    for i, x in enumerate((-43., -48.5, -54., -59.5)):
        y, z0, z1 = 26. + .4 * i, 6., (20.5, 20., 21., 20.)[i]; t = math.radians(r.normal(0, 4)); c, s = math.cos(t), math.sin(t); w = 4.2; P = lambda u, z, h: (x + u * c - h * s, y + u * s + h * c, z)
        v = np.array([P(u, z, h) for h in (-.03, .03) for u, z in ((-w / 2, z0), (w / 2, z0), (w / 2, z1), (-w / 2, z1))]); b["fwhite"].add((v, [np.array([[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])], .1), tone=(.1, -.3, .2, 0)[i])
        for u in np.linspace(-w / 2, w / 2, 15): beam(b["pipe"], P(u, z0, -.05), P(u, z1, -.05), .028, 6)
        for z in np.linspace(z0, z1, 6): beam(b["fpart"], P(-w / 2 - .1, z, -.09), P(w / 2 + .1, z, -.09), .05, 6)
    # mast with a dish
    truss(b["fpart"], (-34.5, 13, 5), (-34.5, 13, 16.4), .9, 11, up=(1, 0, 0), rc=.05, rd=.028); prof = [(k * 1.5, .42 * k * k) for k in np.linspace(.02, 1, 14)]; v, f, e = lathe(prof + [(1.47, .39)] + [(k * 1.46, .42 * k * k - .02) for k in np.linspace(.96, .02, 10)], 64, rub=.02); a = math.radians(52); v = np.stack([v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a), -(-v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a)), v[:, 1]], 1); b["fwhite"].add((v + (-34.3, 12.6, 17.2), f, e)); beam(b["steel"], (-34.5, 13, 16.4), (-34.3, 12.7, 17.2), .09)
    for k, g in b.items(): g.mesh("far_" + k, M[k], C, as_is)
    # stars: tiny lit specks all round, seen only directly
    n = 22000; r = np.random.default_rng(9); d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; D = 3e5; mag = r.pareto(1.15, n) * .10 + .10; s = D * 1.5e-4 * np.clip(mag, .5, 2.2) ** .5; t = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]) / 1.2; v = (d[:, None] * D + t[None] * s[:, None, None]).reshape(-1, 3); f = (np.array([(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)])[None] + 4 * np.arange(n)[:, None, None]).reshape(-1, 3)
    me = bpy.data.meshes.new("stars"); me.from_pydata(v.tolist(), [], f.tolist()); me.attributes.new("mag", "FLOAT", "POINT").data.foreach_set("value", np.repeat(np.clip(mag, .05, 4.), 4)); me.attributes.new("tint", "FLOAT", "POINT").data.foreach_set("value", np.repeat(r.random(n), 4))
    m, g = material("stars"); em = g.add("ShaderNodeEmission"); g.put(em.inputs[0], g.ramp(g.attr("tint"), [(0, (1, .72, .5)), (.35, (1, .92, .82)), (.7, (1, 1, 1)), (1, (.72, .82, 1))])); g.put(em.inputs[1], g.m("MULTIPLY", g.attr("mag"), 4.)); g.out(em.outputs[0]); m.cycles.emission_sampling = "NONE"; me.materials.append(m); o = bpy.data.objects.new("stars", me); C.objects.link(o)
    for k in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission", "visible_volume_scatter"): setattr(o, k, False)
