"""Stand-in for the city, only for tests: wet ground, grey blocks, signs as lamps, evening sky."""
import bpy
import numpy as np

from common import look, plan


def emit(name, col, s=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e, o = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value, e.inputs[1].default_value = (*col, 1), s
    t.links.new(e.outputs[0], o.inputs[0])
    return m


def quad(sc, name, c, w, h, face, m, sample=True):
    """upright sign: middle c, looks along face (x, y)"""
    f = np.array([*face, 0.0]); f /= np.linalg.norm(f)
    u = np.array([-f[1], f[0], 0])
    c = np.array(c, float)
    z = np.array([0, 0, 1.0])
    v = [c - u * w / 2 - z * h / 2, c + u * w / 2 - z * h / 2, c + u * w / 2 + z * h / 2, c - u * w / 2 + z * h / 2]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(x) for x in v], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    if not sample:
        m.cycles.emission_sampling = "NONE"
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def block(sc, x0, x1, y0, y1, z0, z1, m, rot=0, at=(0, 0)):
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    me = bpy.data.meshes.new("block")
    me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(m)
    ob = bpy.data.objects.new("block", me)
    sc.collection.objects.link(ob)
    ob.rotation_euler[2] = rot
    ob.location = (*at, 0)
    return ob


def build(sc, t, q):
    from people.stuff import N
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    n = w.node_tree
    n.nodes.clear()
    o, b, g, r, s = [n.nodes.new("ShaderNode" + k) for k in ("OutputWorld", "Background", "TexCoord", "ValToRGB", "SeparateXYZ")]
    n.links.new(g.outputs["Generated"], s.inputs[0])
    n.links.new(s.outputs[2], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (.13, .11, .12, 1)
    e[1].position, e[1].color = .62, (.022, .036, .080, 1)
    k = e.new(.16); k.color = (.085, .10, .15, 1)
    n.links.new(r.outputs[0], b.inputs[0])
    b.inputs[1].default_value = 2.6
    n.links.new(b.outputs[0], o.inputs[0])
    # ground
    g = N("wet")
    co = g.n("NewGeometry").outputs["Position"]
    big, mid, fine = g.noise(co, .35, 4), g.noise(co, 2.2, 5), g.noise(co, 95, 3)
    pud = g.ramp(g.math("ADD", big, g.math("MULTIPLY", g.math("SUBTRACT", mid, .5), .3)), .50, .57)
    col = g.mixc(pud, (.030, .030, .032, 1), (.012, .012, .013, 1))
    rough = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", 1.0, pud), .26), .035)
    bu = g.n("Bump", None, Strength=g.math("SUBTRACT", 1.0, g.math("MULTIPLY", pud, .97)), Distance=.004, Height=fine)
    p = g.n("BsdfPrincipled", None, Base_Color=col, Roughness=rough, Normal=bu.outputs[0])
    wet = g.done(p.outputs[0])
    block(sc, -300, 300, -120, 600, -1, 0, wet)
    for a, b_, c, d in ((-26, 11.7, -95, -33.3), (-26, 11.7, -23.7, -13.3), (22.3, 26, -95, -3), (-9.6, 9.6, -2.7, 40)):
        block(sc, a, b_, c, d, .0, plan.KERB, wet)
    grey = N("wall")
    gm = grey.done(grey.n("BsdfPrincipled", None, Base_Color=(.07, .068, .066, 1), Roughness=.7).outputs[0])
    block(sc, -9.5, 9.5, .6, 34, 0, 62, gm)
    block(sc, 26, 50, -110, -34, 0, 30, gm); block(sc, 26, 50, -24, -3, 0, 40, gm)
    block(sc, -50, -26, -110, -34, 0, 26, gm); block(sc, -50, -26, -24, -13, 0, 30, gm)
    for sd in (1, -1):
        a = np.radians(-14 if sd > 0 else 15)
        for y0, y1, h in ((0, 40, 34), (42, 90, 52), (92, 200, 40), (205, 480, 60)):
            x0, x1 = (26, 50) if sd > 0 else (-50, -26)
            block(sc, x0, x1, y0, y1, 0, h, gm, a, (0 if sd > 0 else 0, -3))
    # signs: right side leads with warm white
    quad(sc, "earth", (0, 0, 14.5), 18, 10.125, (0, -1), emit("earth", (.10, .14, .24), 1.0))
    quad(sc, "ribbon", (0, -.2, 7.6), 19, 1.1, (0, -1), emit("ribbon", (.8, .32, .06), 1.0), False)
    quad(sc, "warm", (24.5, -14, 11.2), 16, 11, (-1, -.35), emit("warm", (1.25, 1.02, .78), 5.0))
    quad(sc, "warm2", (25.8, -48, 9), 14, 9, (-1, .15), emit("warm2", (1.2, 1.0, .8), 4.0))
    quad(sc, "red", (25.0, -30.5, 13), 5, 8, (-1, -.5), emit("red", (.7, .10, .05), 3.0))
    quad(sc, "left1", (-25.9, -18, 13), 8, 6, (1, -.4), emit("left1", (.30, .42, .75), 3.0))
    quad(sc, "left2", (-25.9, -44, 8), 9, 4, (1, -.2), emit("left2", (.65, .50, .30), 2.4))
    quad(sc, "behind", (6, -92, 14), 22, 12, (0, 1), emit("behind", (.75, .82, 1.0), 2.2))          # the square goes on behind the camera
    for y in range(-90, 0, 9):                                   # shop windows
        quad(sc, "shopR", (25.95, y, 2.4), 6, 3.2, (-1, 0), emit("shopR", (.95, .66, .36), 2.4), False)
        quad(sc, "shopL", (-25.95, y + 3, 2.2), 5.5, 3.0, (1, 0), emit("shopL", (.80, .62, .42), 1.8), False)
    quad(sc, "door", (0, .5, 2.2), 15, 3.2, (0, -1), emit("door", (.95, .72, .45), 1.6), False)
    # fronts and signs behind the camera light the faces of those who look at us
    quad(sc, "behind", (6, -116, 52), 80, 40, (0, 1), emit("behind", (1.0, .90, .80), 6.0))
    quad(sc, "behind2", (-22, -62, 13), 13, 9, (.8, .6), emit("behind2", (.62, .74, 1.0), 3.4))
