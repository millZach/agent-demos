"""The laptop: scallop shell with pearl keys and a mother-of-pearl screen. shell.put(sc, t) returns the empties SHELL and LID."""
import math

import bpy
import numpy as np

from reef import place as pl
from reef import water
from reef.bl import N, data, empty, mesh, ss


lid_angle = pl.lid_angle


def nacre(n, p, seed=0.0, lines=None):
    """mother-of-pearl: pale, silky, colours that turn with the angle and follow the lines of growth"""
    big = n.noise(p, 14, 3, .55)
    ln = lines if lines is not None else n.noise(n.vec("MULTIPLY", p, (.3, 1, 1)), 90, 3, .6)
    face = n.node("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    ph = n.math("ADD", n.math("MULTIPLY", big, 2.1), n.math("ADD", n.math("MULTIPLY", ln, .85), n.math("MULTIPLY", face, 1.5)))
    hue = n.curve(n.math("FRACT", ph), [(0, (.80, .62, .66)), (.22, (.86, .78, .62)), (.42, (.56, .80, .66)), (.62, (.50, .72, .84)), (.82, (.70, .60, .84)), (1, (.80, .62, .66))])
    col = n.mix((.78, .75, .70), hue, .62)
    col = n.mix(col, (.93, .90, .84), n.ramp(n.noise(p, 60, 4, .6), .55, .8, 0, .5))
    col = n.mix(col, n.mix((.42, .37, .30), (1, 1, 1), n.ramp(n.noise(p, 9, 4, .6), .25, .62)), .55, "MULTIPLY")      # old, stained in places
    col = n.mix(col, (.70, .69, .67), 1.0, "MULTIPLY")
    b = n.principled(Base_Color=col, Roughness=n.math("MULTIPLY_ADD", n.noise(p, 220, 3, .6), .22, .13), IOR=1.62)
    n.put(b.inputs["Thin Film Thickness"], n.math("MULTIPLY_ADD", n.math("ADD", big, n.math("MULTIPLY", ln, .6)), 420, 180))
    n.put(b.inputs["Thin Film IOR"], 1.45)
    n.put(b.inputs["Subsurface Weight"], .25); n.put(b.inputs["Subsurface Scale"], .004); n.put(b.inputs["Subsurface Radius"], (1, .8, .7))
    return b


def inside(n, p, T, ph):
    """the inner side of a valve: pearl with its lines of growth, warm at the rim"""
    r = n.comb(n.math("MULTIPLY", ph, .22), n.math("MULTIPLY", T, .9), 0)
    rad = n.noise(n.comb(n.math("MULTIPLY", ph, 9), n.math("MULTIPLY", T, 3), 0), 4, 3, .6)
    wav = n.math("ADD", T, n.math("MULTIPLY", n.noise(n.comb(n.math("MULTIPLY", ph, 1.4), n.math("MULTIPLY", T, 1.5), 0), 3, 3), .05))
    ring = n.noise(n.comb(n.math("MULTIPLY", ph, .04), wav, 0), 46, 4, .65)
    inn = nacre(n, p, lines=ring)
    rimc = n.ramp(T, .90, .985)
    warm = n.mix((.50, .20, .10), (.70, .44, .26), n.noise(r, 30, 4, .6))
    b0 = inn.inputs["Base Color"].links[0].from_socket
    b0 = n.mix(b0, (.42, .34, .27), n.math("MULTIPLY", n.ramp(ring, .56, .72), n.math("MULTIPLY_ADD", n.ramp(T, .35, .95), .5, .12)))      # brown lines where it stopped growing
    n.put(inn.inputs["Base Color"], n.mix(b0, n.mix(warm, (.30, .10, .07), n.ramp(rad, .5, .75)), n.math("MULTIPLY", rimc, .82)))
    n.put(inn.inputs["Roughness"], n.mix(inn.inputs["Roughness"].links[0].from_socket, (.55, .55, .55), rimc))
    n.put(inn.inputs["Normal"], n.bump(n.math("ADD", n.math("MULTIPLY", n.noise(n.comb(n.math("MULTIPLY", ph, .08), T, 0), 120, 3, .6), .7), n.math("MULTIPLY", n.noise(p, 300, 3), .3)), .0006, .6))
    return inn


def shell_material():
    """one material for both valves: aux = T (0 hinge .. 1 edge), angle, side (0 in, 1 out), growth"""
    m = bpy.data.materials.new("SHELL")
    n = N(m).clear()
    a = n.node("ShaderNodeAttribute", attribute_name="aux")
    T, ph, side = n.sep(a.outputs["Vector"])
    grow = a.outputs["Alpha"]
    p = n.node("ShaderNodeTexCoord").outputs["Object"]
    r = n.comb(n.math("MULTIPLY", ph, .22), n.math("MULTIPLY", T, .9), 0)
    rad = n.noise(n.comb(n.math("MULTIPLY", ph, 9), n.math("MULTIPLY", T, 3), 0), 4, 3, .6)
    inn = inside(n, p, T, ph)
    # outside: rust and cream bands with the growth, dirt between the ribs, crusts of rose algae
    band = n.noise(n.comb(n.math("MULTIPLY", ph, .10), T, 0), 13, 4, .65)
    col = n.curve(band, [(.30, (.20, .065, .040)), (.45, (.42, .17, .09)), (.55, (.66, .46, .32)), (.68, (.36, .13, .08)), (.8, (.58, .36, .25))])
    col = n.mix(col, (.70, .60, .48), n.math("MULTIPLY", n.ramp(rad, .55, .8), .5))
    col = n.mix(col, (.13, .11, .075), n.math("MULTIPLY", n.ramp(n.noise(p, 55, 5, .65), .48, .70), .7))
    crust = n.ramp(n.math("ADD", n.noise(p, 17, 5, .62), n.math("MULTIPLY", n.voro(p, 90), -.10)), .53, .60)
    rose = n.mix((.42, .17, .22), (.62, .40, .44), n.noise(p, 120, 4, .65))
    col = n.mix(col, rose, n.math("MULTIPLY", crust, .85))
    h = n.math("ADD", n.math("MULTIPLY", n.noise(p, 380, 4, .65), .6), n.math("ADD", n.math("MULTIPLY", crust, 1.0), n.math("MULTIPLY", grow, .25)))
    out = n.principled(Base_Color=col, Roughness=n.math("MULTIPLY_ADD", n.noise(p, 90, 3), .3, .5), IOR=1.4, Normal=n.bump(h, .0011, .9))
    x = n.node("ShaderNodeMixShader")
    s0, s1 = water.finish(n, inn, False), water.finish(n, out, False)
    n.put(x.inputs[0], n.math("GREATER_THAN", side, .5))
    n.nt.links.new(s0.outputs[0], x.inputs[1]); n.nt.links.new(s1.outputs[0], x.inputs[2])
    n.out(x)
    return m


def sheet_material():
    """clear over the app, pearl towards the edge. aux = x, y from the middle, q"""
    from reef.setting import OPEN
    m = bpy.data.materials.new("PEARL_SHEET")
    n = N(m).clear()
    a = n.node("ShaderNodeAttribute", attribute_name="aux")
    x, y, T = n.sep(a.outputs["Vector"])
    ph_ = a.outputs["Alpha"]
    p = n.node("ShaderNodeTexCoord").outputs["Object"]
    # distance to the opening of the setting: a clean rectangle with round corners. The pearl begins under the lip, the joint outside of it stays open
    a_, b_, yc, r_ = OPEN
    qx = n.math("MAXIMUM", n.math("SUBTRACT", n.math("ABSOLUTE", x), a_ - r_), 0)
    qy = n.math("MAXIMUM", n.math("SUBTRACT", n.math("ABSOLUTE", n.math("SUBTRACT", y, yc)), b_ - r_), 0)
    away = n.math("SUBTRACT", n.math("SQRT", n.math("ADD", n.math("MULTIPLY", qx, qx), n.math("MULTIPLY", qy, qy))), r_)
    edge = n.math("GREATER_THAN", away, .0083)
    b = inside(n, p, T, ph_)
    s = water.finish(n, b, False)
    # the clear part: a thin silky gloss that takes on colour at a flat angle
    face = n.node("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    ph = n.math("FRACT", n.math("ADD", n.math("MULTIPLY", n.noise(p, 9, 2), 1.6), n.math("MULTIPLY", face, 1.2)))
    hue = n.curve(ph, [(0, (1, .72, .76)), (.3, (1, .95, .70)), (.5, (.66, 1, .80)), (.75, (.62, .82, 1)), (1, (1, .72, .76))])
    g = n.node("ShaderNodeBsdfGlossy", {"Color": hue, "Roughness": .20})
    f = n.node("ShaderNodeFresnel", {"IOR": 1.30}).outputs[0]
    c = n.node("ShaderNodeMixShader")
    n.put(c.inputs[0], n.math("MULTIPLY", f, .8))
    n.nt.links.new(n.node("ShaderNodeBsdfTransparent").outputs[0], c.inputs[1]); n.nt.links.new(g.outputs[0], c.inputs[2])
    z = n.node("ShaderNodeMixShader")
    n.put(z.inputs[0], edge)
    n.nt.links.new(c.outputs[0], z.inputs[1]); n.nt.links.new(s.outputs[0], z.inputs[2])
    n.out(z)
    return m


def setting_material():
    """polished mother-of-pearl: the colours wander along the lip and turn with the angle, thin dark lines where the layers end"""
    m = bpy.data.materials.new("PEARL_SETTING")
    n = N(m).clear()
    a = n.node("ShaderNodeAttribute", attribute_name="aux")
    s, q, _ = n.sep(a.outputs["Vector"])
    p = n.node("ShaderNodeTexCoord").outputs["Object"]
    ln = n.noise(n.comb(n.math("MULTIPLY", s, 26), n.math("MULTIPLY", q, 1.6), 0), 3.0, 4, .62)
    slow = n.noise(n.comb(n.math("MULTIPLY", s, 9), n.math("MULTIPLY", q, .5), 3.0), 2.0, 2, .5)
    face = n.node("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    ph = n.math("FRACT", n.math("ADD", n.math("MULTIPLY", slow, 3.4), n.math("ADD", n.math("MULTIPLY", ln, .55), n.math("MULTIPLY", face, 1.3))))
    hue = n.curve(ph, [(0, (.92, .56, .62)), (.2, (.95, .80, .52)), (.42, (.46, .84, .64)), (.62, (.40, .68, .92)), (.82, (.70, .52, .90)), (1, (.92, .56, .62))])
    col = n.mix((.86, .82, .75), hue, .80)
    col = n.mix(col, (.34, .27, .21), n.math("MULTIPLY", n.ramp(ln, .62, .72), .45))
    b = n.principled(Base_Color=col, Roughness=n.math("MULTIPLY_ADD", n.noise(p, 160, 3, .6), .14, .08), IOR=1.62)
    n.put(b.inputs["Thin Film Thickness"], n.math("MULTIPLY_ADD", slow, 420, 190)); n.put(b.inputs["Thin Film IOR"], 1.45)
    n.put(b.inputs["Subsurface Weight"], .2); n.put(b.inputs["Subsurface Scale"], .003); n.put(b.inputs["Subsurface Radius"], (1, .8, .7))
    n.put(b.inputs["Normal"], n.bump(n.math("ADD", n.math("MULTIPLY", ln, .7), n.math("MULTIPLY", n.noise(p, 420, 3), .3)), .0004, .6))
    water.finish(n, b)
    return m


def key_material():
    m = bpy.data.materials.new("PEARL_KEYS")
    n = N(m).clear()
    a = n.node("ShaderNodeAttribute", attribute_name="aux")
    r = n.sep(a.outputs["Vector"])
    p = n.vec("ADD", n.node("ShaderNodeTexCoord").outputs["Object"], n.comb(n.math("MULTIPLY", r[0], 3.0), r[1], 0))
    b = nacre(n, p)
    c = b.inputs["Base Color"].links[0].from_socket
    n.put(b.inputs["Base Color"], n.mix(c, n.mix((.92, .86, .74), (.60, .55, .58), r[1]), .45))
    n.put(b.inputs["Normal"], n.bump(n.noise(p, 400, 3), .0002, .5))
    water.finish(n, b)
    return m


def pressed(V, one=468, most=.0025):
    """the pearls give way under the arms that lie or tap on them. V: 51 pearls one after the other, in the frame of the lower valve"""
    from reef import animal
    from reef.anatomy import arms, taper
    P = V.reshape(-1, one, 3)
    top = np.c_[P[:, :, :2].mean(1), P[:, :, 2].max(1)].astype(float)
    L, R = arms()[3:5]
    r = (R[:, None] * taper(np.linspace(0, 1, animal.NS)))[:, ::2]
    B = np.stack([-pl.U, pl.NH, pl.Z], 1)

    def f(t):
        X = (animal.pose(t).world_lines[:, ::2] - pl.HINGE) @ B
        gap = (np.linalg.norm(X[None] - top[:, None, None], axis=3) - r[None]).min((1, 2))
        x = np.clip((.005 - gap) / .008, 0, 1)
        Q = P.copy()
        Q[:, :, 2] -= (most * x * x * (3 - 2 * x))[:, None]
        return Q.reshape(-1, 3)
    return f


def put(sc, t):
    from common import move, post
    I = lambda X, Y, Zz, o: [[X[0], Y[0], Zz[0], o[0]], [X[1], Y[1], Zz[1], o[1]], [X[2], Y[2], Zz[2], o[2]], [0, 0, 0, 1]]
    S = empty("SHELL", I(pl.U, pl.V, pl.Nn, pl.HINGE))
    L = empty("LID", parent=S)
    B = empty("SHELL_BASE", I(-pl.U, pl.NH, pl.Z, pl.HINGE))
    m, k = shell_material(), key_material()
    for nm, par in (("upper", L), ("lower", B)):
        d = data("shell_" + nm)
        ob = mesh("SHELL_" + nm.upper(), d["V"], d["F"], m, {"aux": d["aux"]})
        ob.parent = par
    d = data("shell_keys")
    K = mesh("SHELL_KEYS", d["V"], d["F"], k, {"aux": d["aux"]})
    K.parent = B
    move.pts(K, pressed(d["V"]))
    d = data("shell_sheet")
    mesh("SHELL_SHEET", d["V"], d["F"], sheet_material(), {"aux": d["aux"]}).parent = L
    d = data("shell_setting")
    mesh("SHELL_SETTING", d["V"], d["F"], setting_material(), {"aux": d["aux"]}).parent = L
    bpy.context.view_layer.update()
    post.put(sc, "reef", t, parent=L)                                  # laid in while the lid stands open; from then on it rides on it
    # the black of the app goes on a little under the lip: its own plate ends 3 mm too early at the top
    if (t < 17.2 or move.FILM[0]) and "POST_PLATE" in bpy.data.materials:
        mesh("SHELL_BACK", [[x, y + pl.DOWN, -.0006] for x, y in ((-.2, -.150), (.2, -.150), (.2, .160), (-.2, .160))], [[0, 1, 2, 3]], bpy.data.materials["POST_PLATE"]).parent = L
    from mathutils import Matrix
    M, Mb = S.matrix_world.copy(), B.matrix_world.copy()

    def shake(t):
        """the clap runs through the shell: it hops by less than a millimetre and comes to rest"""
        a = max(t - 17.25, 0)
        return .0009 * math.exp(-a / .06) * math.sin(a * 75)

    move.obj(L, lambda t: Matrix.Translation((0, 0, shake(t))) @ M @ Matrix.Rotation(math.radians(lid_angle(t)), 4, "X"))
    move.obj(B, lambda t: Matrix.Translation((0, 0, shake(t))) @ Mb)
    bpy.context.view_layer.update()
    return S, L
