"""We go under: from 56.5 s the gold rises from below over our eyes like a slow wave, by 56.92 s it is everything (the jump at 56.94 s is behind it), and from 57.0 s it clears from below and we are inside the honey.
A sheet that hangs 6 mm before the camera, nearer than the surface of the brew ever comes (10 mm at 56.94 s; behind that surface the sheet cannot be seen, that was the hole at 3413 to 3417). It has a thin bright lip and gets thick quickly downwards. No flash: its light is that of the honey on both sides."""
import math
import numpy as np
import bpy
import look
from lib import *

T0, T1 = 56.40, 57.52                                              # first and last moment it is there


def front(t):
    """Height of the wave (the picture is -.56 to .56 high): it swells slowly, then rises evenly."""
    u = min(1., max(0., (t - 56.40) / .52)); return -.86 + 2.10 * u * u * (1.6 - .6 * u)


def back(t):
    """Below this height the honey is clear again (soft over .9)."""
    u = min(1., max(0., (t - 56.95) / .55)); return -.80 + 2.75 * u * u * (3 - 2 * u) if t > 56.95 else -3.


def build():
    from pour import gold
    cam = bpy.context.scene.camera; col = collection("eye_veil"); d = .0062; w = d * 1.6; g = G("eye_veil"); t = g.value("time", 0.); h = g.value("front", -2.); b = g.value("back", -3.); full = g.value("full", 0.)
    lens = g.value("lens", 1.); dr = bpy.data.materials["eye_veil"].node_tree.driver_add('nodes["lens"].outputs[0].default_value').driver; x_ = dr.variables.new(); x_.name = "lens"; x_.targets[0].id_type = "CAMERA"; x_.targets[0].id = cam.data; x_.targets[0].data_path = "lens"; dr.expression = "lens / 18"
    p = g.obj() * (1 / d); X, Y = p.x * lens, p.y * lens; wave = g.sin(X * 1.9 + t * 3.4 + .6) * .085 + g.sin(X * 4.3 - t * 5.0 + 2.) * .030 + (g.noise(g.xyz(X * 1.5, t * 1.1, 3.), 1.2, 2, .5) - .5) * .12; dep = h + wave - Y
    # what flows in it: long soft streams that rise with the wave
    run = Y - t * 1.5; wx = g.noise(g.xyz(X * .8, run * .8, t * .4), 1.3, 2, .5) - .5; wy = g.noise(g.xyz(X * .8 + 7., run * .8, t * .4), 1.3, 2, .5) - .5; qx, qy = X * .85 + wx * 1.5, run * .80 + wy * 1.5; n1 = g.noise(g.xyz(qx, qy, t * .3), 1.5, 2, .45, .3); n2 = g.noise(g.xyz(qx * 1.5, qy * 1.2, 4. + t * .3), 1.6, 2, .5, .4)
    k = g.clamp(.44 + (n1 - .5) * 1.25 + (n2 - .5) * .5 + g.map(dep, 0., .9, -.24, .04)); c, e = gold(g, k)
    line = g.map(g.abs(n2 - .5), .0, .035, 1, 0) * g.map(n1, .42, .62) * .16; lip = g.map(dep, .0, .014) * g.map(dep, .070, .016); c = g.mixc(g.clamp(line + lip * .55), c, (1., .74, .22)); body = g.emission(g.hsv(c, .492, 1.04, 1.), e * 1.42 + line * .3 + lip * .35)
    # the surface: thick slow honey. Under its edge it draws what stands behind it softly downwards: nothing at the edge, more the deeper it is, never so much that a line folds over (no second mouth). It hides everything within a quarter of the picture
    tr = g.t.nodes.new("ShaderNodeVectorTransform"); tr.vector_type = "NORMAL"; tr.convert_from = "OBJECT"; tr.convert_to = "WORLD"; g.set(tr, "Vector", g.xyz((n1 - .5) * .10 * g.map(dep, .0, .15), g.clamp(dep) * -1.3, 1.)); un = g.t.nodes.new("ShaderNodeVectorMath"); un.operation = "NORMALIZE"; g.t.links.new(tr.outputs[0], un.inputs[0])
    clear = g.refraction(g.mixc(g.map(dep, 0., .25), (1., .80, .42), (1., .56, .15)), .0, 1.18, S(g, un.outputs[0], True)); deep = g.clamp(g.map(dep, -.03, .25) * .80 + .20 + full); under = g.map(dep, .0, .008)
    gone = g.map((b - Y + (n1 - .5) * .8), .0, .90)
    m = g.out(g.mix(under * (1 - gone), g.transparent(), g.mix(deep, clear, body)), show_only=True); m.cycles.emission_sampling = "NONE"
    x = np.linspace(-w, w, 3); XX, YY = np.meshgrid(x, x, indexing="ij"); o = mesh("eye_veil", np.stack([XX, YY, 0 * XX], -1).reshape(-1, 3), grid_faces(3, 3), m, col=col); o.parent = cam; o.location = (0, 0, -d); o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = False
    for i in range(3):                                                 # not there outside its time, whatever else is rendered in the same run
        o.driver_add("scale", i).driver.expression = f"1 if {T0 * 60:.1f} <= frame <= {T1 * 60:.1f} else 0"
    return o


def animate(f0, f1):
    nt = bpy.data.materials["eye_veil"].node_tree
    for n, fn in (("time", lambda t: t - 56.), ("front", front), ("back", back), ("full", lambda t: float(ss(56.82, 56.93, t)))):
        look.keys(nt, f'nodes["{n}"].outputs[0].default_value', f0 - 1, [fn(f / 60) for f in range(f0 - 1, f1 + 2)])
