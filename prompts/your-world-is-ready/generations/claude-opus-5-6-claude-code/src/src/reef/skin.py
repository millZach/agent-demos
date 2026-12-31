"""Colours of the cuttlefish. The skin is a pale layer (leucophores) with a blue-green one (iridophores) and three sorts of dots
over it: yellow, orange, brown. A pattern only says how far the dots are opened (0..1) at each place of the skin and at each second."""
import math
import os

import bpy
import numpy as np

from reef import place as pl
from reef.bl import CACHE, N, ss

_img = {}


def clip_small(t):
    """the picture on the screen, small and soft, linear rgb [54, 96, 3], row 0 at the bottom"""
    from common import post
    p = post.clip_picture("reef", t)
    if p not in _img:
        im = bpy.data.images.load(p, check_existing=False)
        im.scale(96, 54)
        a = np.empty(96 * 54 * 4, np.float32)
        im.pixels.foreach_get(a)
        bpy.data.images.remove(im)
        a = a.reshape(54, 96, 4)[..., :3]
        for _ in range(7):
            for ax in (0, 1):
                a = (np.take(a, np.clip(np.arange(a.shape[ax]) - 1, 0, None), ax) + 2 * a + np.take(a, np.clip(np.arange(a.shape[ax]) + 1, None, a.shape[ax] - 1), ax)) / 4
        _img[p] = a
    return _img[p]


# rust, gold, violet-brown, blue-green, white: how far brown, orange, yellow are open, and white / blue-green shine
PALETTE = np.array([[.05, 1.0, .80, .75, 0], [.0, .16, 1.0, 1.0, 0], [.40, .26, .0, -.90, 1.0], [.0, .0, .03, -1.0, 0], [.0, .02, .05, 1.0, 0]])      # last: the shine turns violet


ORDER = np.array([0, 1, 2, 3, 4, 0, 1, 2, 3, 4, 1, 0])
EDGES = np.r_[0, np.cumsum([1.0, .92, .80, .92, .46, .74, .70, .66, .80, .5, .8, .8])]


def paint(x, y, xi, nz, dark, white, fin, t):
    """x along the body (metres, 0 between the eyes, tail negative), y sideways, xi 0 at the tips of the arms .. 1 at the tail. The sums stand in fast.paint:
    1. the picture it looks at as soft large blotches, 2. from 17.2 on sand with pale stripes, 3. from 17.52 on a train of bands of every colour from the arms to the tail,
    and always some life of its own: pale spots, a fine dark net, single dots that do what they want.
    returns brown, orange, yellow, white (negative: blue-green), violet"""
    from reef import fast
    out = np.empty((len(x), 5), np.float32)
    f = lambda a: np.asarray(a, np.float32)
    fast.paint(f(x), f(y), f(xi), f(nz), f(dark), f(white), f(fin), t, f(clip_small(t)), PALETTE, ORDER, EDGES, (t - 17.52) / .72, float(ss(17.20, 17.55, t)), out)
    if t > 19.0:                                                      # calm again: dark clouds pass slowly from the arms to the tail, as over a cuttlefish that waits
        w = np.sin(2 * np.pi * (1.25 * f(xi) - .62 * (t - 19.0)) + .9 * f(nz)[:, 0])
        k = float(ss(19.05, 19.9, t)) * ss(.15, .95, w)
        out[:, 0] = np.minimum(out[:, 0] + .42 * k * (1 - out[:, 0]), 1)
        out[:, 3] *= 1 - .65 * k
    return out


_once = {}


def pattern_head(V, aux, nz, P):
    from reef.anatomy import EYE, PAIR, S, arms, taper
    key = ("head", len(V), float(nz[0, 0]), float(nz[-1, 1]))
    if key not in _once:                                             # what does not change with time
        L = arms()[3]
        k, s, a, b = aux[:, 0].astype(int), aux[:, 1], aux[:, 2], aux[:, 3]
        on = ss(.01, .07, s)
        x = V[:, 0]
        xi = .27 - .48 * np.clip(s / L[k], 0, 1) * on - .40 * np.minimum(x - .20, 0) * (1 - on)
        r = np.array([q[2] for q in PAIR] * 2)[k] * taper(s / L[k])
        xi = xi + on * (.026 * nz[:, 0] + .020 * nz[:, 1] + .016 * nz[:, 2] + .022 * np.sin(1.7 * a / r + 2.3 * k) + .012 * np.sin(s * 61 + 3 * a / r + k))      # no clean rings round the arms
        band = np.sin(s / .017 + 1.6 * nz[:, 1] + k)                 # cross bands on the arms
        d = on * .20 * ss(.0, .7, band) - on * .10
        # around the eye: a dark mask and pale lids
        e = np.linalg.norm(np.abs(V) - EYE, axis=1) / S
        side = np.abs(V[:, 1]) > .05
        lid = ss(.0565, .0515, e) * side
        mask = ss(.090, .062, e) * (1 - lid) * side
        d = d + .22 * mask - .10 * lid
        oral = ss(.30, .55, b / r) * ss(.06, .13, s)
        edge = .20 * ss(.8, 1.1, np.abs(a) / r) * on * (1 - oral)    # pale edges
        _once[key] = xi, d, oral, edge, lid, np.zeros(len(V), np.float32)
    xi, d, oral, edge, lid, no = _once[key]
    R = paint(V[:, 0], V[:, 1], xi, nz, d, (.85 - .40 * P.stretch) * oral + edge, no, P.t)      # pale sucker side
    return R[:, :4], np.stack([R[:, 4], oral, no, lid], 1).astype(np.float32)


def pattern_mantle(V, aux, nz, P):
    key = ("mantle", len(V), float(nz[0, 0]), float(nz[-1, 1]))
    if key not in _once:
        q, u, w, face, ins = aux.T
        xi = .37 + .63 * np.clip(V[:, 0] / 1.14, 0, 1.05) + .03 * w
        belly = (face < 0) * (1 - ss(0, .3, w))
        line = np.exp(-((w - .07) / .05)**2) * (w > 0) + .55 * np.exp(-((w - .97) / .05)**2)
        dash = ss(.10, .5, np.sin(V[:, 0] / .012 + 2 * nz[:, 1]))
        fin = ss(.08, .3, w)
        d = .16 * fin * dash * (1 - ss(.75, .95, w))
        glow = np.exp(-((w - .10) / .10)**2) * (w > 0) + .35 * np.exp(-((np.abs(u) - .97) / .05)**2)
        _once[key] = xi, d, np.clip(.55 * belly + .5 * line, 0, .9), fin, glow, np.zeros(len(V))
    xi, d, white, fin, glow, no = _once[key]
    R = paint(-.09 - V[:, 0], V[:, 1], xi, nz, d, white, fin, P.t)
    return R[:, :4], np.stack([R[:, 4], no, fin, glow], 1).astype(np.float32)


# ---------------------------------------------------------------------------------------------- materials
def material(name, scale=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    from reef import water
    m = bpy.data.materials.new(name)
    n = N(m).clear()
    p = n.attr("rest", "Vector")
    att = n.node("ShaderNodeAttribute", attribute_name="chro")
    c = n.sep(att.outputs["Vector"])
    white = att.outputs["Alpha"]
    ms = n.node("ShaderNodeAttribute", attribute_name="misc")
    mi = n.sep(ms.outputs["Vector"])
    fine = n.noise(p, 420, 3, .6)
    # pale layer
    leu = n.mix((.34, .285, .215), (.80, .77, .70), n.ramp(white, -.1, .9))
    leu = n.mix(leu, n.mix((.45, .40, .34), (1, 1, 1), n.noise(p, 160, 4, .6)), .35, "MULTIPLY")
    # iridophores: blue-green that turns with the angle, broken into flakes
    face = n.node("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
    irid = n.math("MAXIMUM", n.math("MULTIPLY", white, -1), n.math("MULTIPLY", ms.outputs["Alpha"], .55), clamp=True)
    flake = n.ramp(n.noise(p, 260, 2, .7), .38, .62)
    icol = n.curve(face, [(0, (.05, .34, .36)), (.35, (.06, .42, .33)), (.6, (.10, .30, .46)), (1, (.28, .26, .44))])
    icol = n.mix(icol, n.curve(face, [(0, (.27, .095, .36)), (.45, (.34, .13, .30)), (.75, (.16, .16, .44)), (1, (.36, .24, .42))]), n.math("MULTIPLY", mi[0], .9))
    leu = n.mix(leu, icol, n.math("MULTIPLY", irid, n.math("MULTIPLY_ADD", flake, .55, .40)))
    # dots. Their place belongs to the skin at rest, their shape is measured on the skin as it is stretched now (m0, m1 from animal.stretched), so they stay round
    # and equally large; where the skin is wide more of them show, where it is squeezed they are smaller
    m0, m1 = n.node("ShaderNodeAttribute", attribute_name="m0"), n.node("ShaderNodeAttribute", attribute_name="m1")
    none = n.math("LESS_THAN", n.vec("DOT_PRODUCT", m0.outputs["Vector"], (1, 1, 1), out=1), .001)      # meshes without the measure (their alpha reads 1, not 0)
    diag = n.vec("ADD", m0.outputs["Vector"], n.comb(none, none, none))
    area = n.math("MAXIMUM", m0.outputs["Alpha"], none)
    small = n.ramp(area, .25, 1.0, .55, 1.0)
    more = n.ramp(area, 1.15, 2.1)
    warp = n.vec("ADD", p, n.vec("SCALE", n.vec("SUBTRACT", n.noise(p, 300, 1, out=1), (.5, .5, .5)), scale=.0016))
    col = leu

    def dots(gap, shift, open_, size):
        v = n.node("ShaderNodeTexVoronoi", feature="F1")
        at = n.vec("ADD", warp, shift)
        n.put(v.inputs["Vector"], at); n.put(v.inputs["Scale"], 1 / gap)
        d = n.vec("SUBTRACT", at, v.outputs["Position"])
        x = n.sep(d)
        cross = n.comb(n.math("MULTIPLY", x[0], x[1]), n.math("MULTIPLY", x[0], x[2]), n.math("MULTIPLY", x[1], x[2]))
        sq = n.math("ADD", n.vec("DOT_PRODUCT", diag, n.vec("MULTIPLY", d, d), out=1), n.math("MULTIPLY", n.vec("DOT_PRODUCT", m1.outputs["Vector"], cross, out=1), 2))
        dist = n.math("DIVIDE", n.math("SQRT", n.math("MAXIMUM", sq, 0)), gap)
        rnd = n.sep(v.outputs["Color"])
        r = n.math("MULTIPLY_ADD", n.math("POWER", n.math("MAXIMUM", open_, 0), .62), .80, .10)      # a closed dot stays as a point
        r = n.math("MULTIPLY", n.math("MULTIPLY", r, size), n.math("MULTIPLY_ADD", rnd[0], .55, .70))
        k = n.ramp(dist, n.math("ADD", r, .09), n.math("SUBTRACT", r, .10))
        return n.math("MULTIPLY", k, n.math("MULTIPLY_ADD", rnd[1], .25, .72)), rnd[2]

    for i, (gap, open_, tint, tint2) in enumerate(((.00135, c[2], (.90, .52, .045), (.93, .63, .11)), (.0018, c[1], (.52, .125, .022), (.68, .20, .035)), (.0023, c[0], (.060, .030, .020), (.13, .055, .030)))):
        k, tone = dots(gap, (i * .37, i * .11, i * .23), open_, small)
        k2, tone2 = dots(gap, (i * .37 + 5.1, i * .11 + 2.3, i * .23 + 3.7), open_, more)
        k2 = n.math("MULTIPLY", k2, n.ramp(more, .02, .25))
        tone = n.math("ADD", n.math("MULTIPLY", tone, n.math("GREATER_THAN", k, k2)), n.math("MULTIPLY", tone2, n.math("LESS_THAN", k, k2)))
        k = n.math("MAXIMUM", k, k2)
        cover = k if i == 0 else n.math("MAXIMUM", n.math("MULTIPLY", cover, .9), k)
        col = n.mix(col, n.mix(tint, tint2, tone), k, "MULTIPLY" if i < 2 else "MIX")
    # relief of the skin under a millimetre
    wr = n.noise(n.vec("MULTIPLY", p, (.45, 1, 1)), 330, 4, .62)
    gr = n.voro(p, 520, "SMOOTH_F1")
    pore = n.noise(p, 1500, 2, .6)
    h = n.math("ADD", n.math("MULTIPLY", wr, .55), n.math("ADD", n.math("MULTIPLY", gr, -.35), n.math("MULTIPLY", pore, .16)))
    nor = n.bump(h, .00075, .75)
    rough = n.math("ADD", n.math("MULTIPLY_ADD", fine, .30, .36), n.math("MULTIPLY", mi[1], .1))
    b = n.principled(Base_Color=col, Roughness=rough, IOR=1.24, Normal=nor)
    n.put(b.inputs["Subsurface Weight"], .42)
    n.put(b.inputs["Subsurface Radius"], (1.0, .46, .26))
    n.put(b.inputs["Subsurface Scale"], .0085)
    n.put(b.inputs["Coat Weight"], .16); n.put(b.inputs["Coat Roughness"], .24); n.put(b.inputs["Coat IOR"], 1.22)
    n.put(b.inputs["Coat Normal"], n.bump(h, .0004, .5))
    # the hem is thin and half clear between its dots
    x = n.node("ShaderNodeMixShader")
    n.put(x.inputs[0], n.math("MULTIPLY", mi[2], n.math("MULTIPLY_ADD", cover, -.40, .52)))
    n.nt.links.new(water.finish(n, b, False).outputs[0], x.inputs[1]); n.nt.links.new(n.node("ShaderNodeBsdfTransparent", {"Color": (.97, .98, .96)}).outputs[0], x.inputs[2])
    n.out(x)
    return m


def sucker_material():
    m = bpy.data.materials.get("SUCKER")
    if m:
        return m
    from reef import water
    m = bpy.data.materials.new("SUCKER")
    n = N(m).clear()
    u = n.attr("up")
    col = n.mix((.60, .46, .36), (.80, .72, .62), n.ramp(u, -.4, .2))
    col = n.mix(col, (.42, .27, .20), n.ramp(u, .24, -.02), "MIX") if False else col
    b = n.principled(Base_Color=col, Roughness=.34, IOR=1.33, Subsurface_Weight=.6, Subsurface_Scale=.004, Subsurface_Radius=(1, .5, .3))
    water.finish(n, b)
    return m


def eye_material():
    m = bpy.data.materials.get("EYE")
    if m:
        return m
    from reef import water
    m = bpy.data.materials.new("EYE")
    n = N(m).clear()
    uv = n.node("ShaderNodeUVMap").outputs[0]
    im = bpy.data.images.load(f"{CACHE}/eye_col.png", check_existing=True)
    hi = bpy.data.images.load(f"{CACHE}/eye_aux.png", check_existing=True)
    hi.colorspace_settings.name = "Non-Color"
    t = n.node("ShaderNodeTexImage", {"Vector": uv}, image=im, interpolation="Cubic", extension="EXTEND")
    a = n.sep(n.node("ShaderNodeTexImage", {"Vector": uv}, image=hi, interpolation="Cubic", extension="EXTEND").outputs[0])
    b = n.principled(Base_Color=t.outputs[0], Metallic=n.math("MULTIPLY", a[1], .55), Roughness=n.math("MULTIPLY_ADD", a[1], -.15, .5), IOR=1.2, Normal=n.bump(a[0], .0012, .8))
    water.finish(n, b)
    return m


def picture(im, path):
    """another file for this image, only if it is another one"""
    if path and bpy.path.abspath(im.filepath) != path:
        im.filepath = path
        im.reload()


GLINT = (.20, -.55, .81)                         # where in the water surface the brightest wave stands


def cornea_material():
    """the wet clear layer over iris and pupil. What it mirrors is worked out, not traced: the round window of the bright surface with its waves, one glint in it,
    the dim water outside, and the lit screen of the shell. (Traced, it mirrored the animal's own arm and laid a brown veil over the pupil.)
    The attribute bulge holds the normal of a cornea that is more curved than the ball, in the frame of the eye"""
    m = bpy.data.materials.get("CORNEA")
    if m:
        return m
    from common import move, post
    m = bpy.data.materials.new("CORNEA")
    n = N(m).clear()
    v = n.node("ShaderNodeVectorTransform", {"Vector": n.attr("bulge", "Vector")}, vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD").outputs[0]
    nor = n.vec("NORMALIZE", v)
    g = n.node("ShaderNodeNewGeometry")
    I, X = g.outputs["Incoming"], g.outputs["Position"]
    cosi = n.vec("DOT_PRODUCT", I, nor, out=1)
    R = n.vec("REFLECT", n.vec("SCALE", I, scale=-1), nor)
    wave = n.node("ShaderNodeTexNoise", noise_dimensions="4D")
    n.put(wave.inputs["Vector"], R); n.put(wave.inputs["Scale"], 5.0); n.put(wave.inputs["Detail"], 2.0); move.num(wave.inputs["W"], "default_value", lambda t: t * .26)
    Rw = n.vec("NORMALIZE", n.vec("ADD", R, n.vec("SCALE", n.vec("SUBTRACT", wave.outputs["Color"], (.5, .5, .5)), scale=.20)))
    z = n.sep(Rw)[2]
    win = n.ramp(z, .620, .715)
    ripple = n.node("ShaderNodeTexNoise", noise_dimensions="4D")
    n.put(ripple.inputs["Vector"], n.vec("MULTIPLY", Rw, (7, 11, 3))); n.put(ripple.inputs["Scale"], 1.0); n.put(ripple.inputs["Detail"], 2.0); move.num(ripple.inputs["W"], "default_value", lambda t: t * .9)
    bright = n.math("MULTIPLY_ADD", n.ramp(ripple.outputs[0], .36, .66), .75, .45)
    col = n.mix((.0030, .0085, .0100), n.vec("SCALE", (.128, .170, .180), scale=bright), win)
    # the glint: small, crisp, drawn out along the lid
    gx = np.array(GLINT) / np.linalg.norm(GLINT); a1 = np.cross(gx, [0, 0, 1.0]); a1 /= np.linalg.norm(a1); a2 = np.cross(gx, a1)
    dx, dy = n.vec("DOT_PRODUCT", Rw, tuple(a1), out=1), n.vec("DOT_PRODUCT", Rw, tuple(a2), out=1)
    e = n.math("SQRT", n.math("ADD", n.math("POWER", n.math("ABSOLUTE", n.math("DIVIDE", dx, .150)), 2), n.math("POWER", n.math("ABSOLUTE", n.math("DIVIDE", dy, .085)), 2)))
    spot = n.math("MULTIPLY", n.ramp(e, 1.0, .72), n.math("GREATER_THAN", z, 0))
    col = n.mix(col, (4.6, 4.8, 4.6), spot)
    # the screen: where the mirrored line meets its plane
    down = n.vec("DOT_PRODUCT", R, tuple(pl.Nn), out=1)
    k = n.math("DIVIDE", n.vec("DOT_PRODUCT", n.vec("SUBTRACT", tuple(pl.C), X), tuple(pl.Nn), out=1), down)
    H = n.vec("SUBTRACT", n.vec("ADD", X, n.vec("SCALE", R, scale=k)), tuple(pl.C))
    u, w = n.vec("DOT_PRODUCT", H, tuple(pl.U), out=1), n.vec("DOT_PRODUCT", H, tuple(pl.V), out=1)
    box = lambda q, h, soft: n.ramp(n.math("ABSOLUTE", q), h + soft, h - soft)
    clip = n.math("MULTIPLY", box(u, .170, .006), box(w, .0956, .006))
    app = n.math("MULTIPLY", box(u, .187, .006), box(n.math("SUBTRACT", w, .00475), .145, .006))
    im = bpy.data.images.load(post.clip_picture("reef", move.NOW[0]), check_existing=False)
    tex = n.node("ShaderNodeTexImage", {"Vector": n.comb(n.math("MULTIPLY_ADD", u, 1/.34, .5), n.math("MULTIPLY_ADD", w, 1/.19125, .5), 0)}, image=im, interpolation="Linear", extension="EXTEND")
    move.call(lambda t: picture(im, post.clip_picture("reef", t)))
    seen = n.math("MULTIPLY", n.math("LESS_THAN", down, 0), n.at(lambda t: 1 - float(ss(4, 25, pl.lid_angle(t)))))
    col = n.mix(col, (.004, .004, .005), n.math("MULTIPLY", app, seen))
    col = n.mix(col, n.vec("SCALE", tex.outputs[0], scale=.42), n.math("MULTIPLY", clip, seen))
    fr = n.math("MULTIPLY_ADD", n.math("POWER", n.math("SUBTRACT", 1, n.math("MAXIMUM", cosi, 0)), 2.5), 1.1, .85)      # more of it at a flat angle
    cam = n.node("ShaderNodeLightPath").outputs["Is Camera Ray"]
    em = n.node("ShaderNodeEmission", {"Color": col, "Strength": n.math("MULTIPLY", fr, cam)})
    ad = n.node("ShaderNodeAddShader")
    n.nt.links.new(n.node("ShaderNodeBsdfTransparent", {"Color": (.97, .985, .98)}).outputs[0], ad.inputs[0]); n.nt.links.new(em.outputs[0], ad.inputs[1])
    n.out(ad)
    m.cycles.emission_sampling = "NONE"
    return m
