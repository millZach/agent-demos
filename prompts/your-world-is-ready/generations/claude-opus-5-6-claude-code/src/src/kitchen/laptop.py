"""The laptop: dark grey aluminium, used. LID is an empty in the hinge line, LID.rotation_euler.x = 108 degrees is shut."""
import math
import os

import numpy as np

from kitchen.kit import *
from common import move, film, post

HY, HZ = -.036, .762
W, D = .356, .248
FRONT = .2652                                                           # the lid ends here when it is shut
OPEN = math.radians(108)
TOP = .7600


def shut(t):
    """0 open, 1 shut. The lid follows her fingers: woman/touch.py says how far; the line below only if she is not there"""
    try:
        from woman import touch
        return float(touch.shut(t))
    except ImportError:
        x = np.clip((t - 7.45) / (film.LID["kitchen"] - 7.45), 0, 1)
        return float(.62 * x * x * (3 - 2 * x) + .38 * x ** 5) if t < film.LID["kitchen"] else 1.0


def alu(name="LAPTOP_ALU", seed=0):
    n = NT(name)
    g = n.noise(5200, 2, .6)
    big = n.noise(12, 6, .7, seed=2 + seed)
    c = n.mix(n.rng(g, .3, .7), (.115, .118, .125), (.165, .168, .175))
    c = n.mix(n.mul(n.rng(big, .48, .72), .35), c, (.085, .082, .080))
    # fine scratches and the shine of hands
    s1 = n.noise(1, 2, .5, v=n.map(n.obj(), (55, 2600, 400), rot=(0, 0, .5)), seed=5)
    s2 = n.noise(1, 2, .5, v=n.map(n.obj(), (70, 3300, 400), rot=(0, 0, -.9)), seed=6)
    sc = n.m1("MAXIMUM", n.mul(n.rng(s1, .735, .76), n.rng(n.noise(18, 3, seed=8), .45, .6)), n.mul(n.rng(s2, .74, .765), n.rng(n.noise(15, 3, seed=9), .5, .6)))
    c = n.mix(n.mul(sc, .7), c, (.40, .40, .41))
    r = n.mixf(n.rng(n.noise(9, 7, .72, seed=4 + seed), .35, .68), .30, .47)
    r = n.mixf(sc, r, .25)
    h = n.add(n.mul(g, .3), n.mul(sc, -1))
    return n.surf(n.bsdf(Base_Color=c, Metallic=.92, Roughness=r, Normal=n.bump(h, .000018)))


def keys(par):
    kc = NT("KEYCAP")
    r = kc.rnd()
    wear = kc.rng(kc.noise(160, 4, .6), .35, .7)
    k = kc.surf(kc.bsdf(Base_Color=kc.mix(wear, (.0165, .0165, .0175), (.019, .019, .0198)), Roughness=kc.mixf(r, .54, .58), Specular_IOR_Level=.35, Normal=kc.bump(kc.noise(2600, 2), .00002)))      # the same satin on every key: smoother patches mirror the lamp like foil
    lg = NT("LEGEND")
    lm = lg.surf(lg.bsdf(Base_Color=(.52, .53, .55), Roughness=.5, Emission_Color=(.75, .85, 1), Emission_Strength=.028))
    lm.cycles.emission_sampling = "NONE"
    rows = [
        (["esc"] + [f"F{i}" for i in range(1, 13)] + ["del"], [1.25] + [1] * 12 + [1.25], -.0560, .0100),
        (list("`1234567890-=") + ["back"], [1] * 13 + [1.5], -.0725, .0155),
        (["tab"] + list("QWERTYUIOP[]\\"), [1.5] + [1] * 13, -.0915, .0155),
        (["caps"] + list("ASDFGHJKL;'") + ["enter"], [1.75] + [1] * 11 + [1.75], -.1105, .0155),
        (["shift"] + list("ZXCVBNM,./") + ["shift"], [2.25] + [1] * 10 + [2.25], -.1295, .0155),
        (["fn", "ctrl", "alt", "cmd", "", "cmd", "alt", "<", "v", ">"], [1, 1, 1, 1.25, 5.5, 1.25, 1, .85, .85, .8], -.1485, .0155)]
    u = .0190
    rs = np.random.RandomState(2)
    for names, ws, y, h in rows:
        f = 14.5 * u / (sum(ws) * u)
        x = -14.5 * u / 2
        for nm, w in zip(names, ws):
            w = w * u * f
            cx = x + w / 2
            zt = TOP + .0002 + rs.normal(0, .00005)
            o = plate("key", rrect(w - .0031, h, .0016, 5), .0014, k, par, .00035, loc=(cx, y, zt - .0010), rot=(rs.normal(0, .004), rs.normal(0, .004), 0), seg=3)
            if nm:
                text("legend", nm, .0052 if len(nm) == 1 else .0026, lm, "Inter-Medium", parent=par, loc=(cx if len(nm) == 1 else cx, y + (0 if len(nm) == 1 else -h * .22), zt + .00044))
            x += w


def build(sc, t):
    a = alu()
    root = empty("LAPTOP")
    # base
    n = 10
    # the front edge lies exactly under the edge of the shut lid (y = -.2652): before, the base stood out 14 mm in front of it and looked like an open gap
    plate("base", rrect(W, FRONT - .031, .0105, n, 0, -(FRONT + .031) / 2), .0150, a, root, .0016, loc=(0, 0, TOP - .0150), seg=4)
    dk = plastic("LAPTOP_BLACK", (.014, .014, .0145), .45)
    # keyboard tray: a dark sunken field drawn as a thin plate, 0.1 mm proud so that the edge catches light
    plate("key_well", rrect(.2810, .1135, .003, 6, 0, -.1025), .00012, dk, root, 0, loc=(0, 0, TOP - .00002))
    keys(root)
    tp = alu("TOUCHPAD", 3)
    plate("pad_gap", rrect(.1472, .0912, .0052, 8, 0, -.2130), .00006, dk, root, 0, loc=(0, 0, TOP))
    plate("pad", rrect(.1462, .0902, .0048, 8, 0, -.2130), .00012, tp, root, .00005, loc=(0, 0, TOP))
    # speakers: rows of tiny holes left and right
    V, F = [], []
    for sx in (-1, 1):
        for i in range(8):
            for j in range(66):
                c = (sx * (.1505 + i * .0021), -.0475 - j * .00168 - (i % 2) * .00084)
                q = [(c[0] + .00048 * math.cos(b), c[1] + .00048 * math.sin(b), TOP + .00005) for b in np.linspace(0, 6.283, 7)[:-1]]
                F.append(tuple(range(len(V), len(V) + 6)))
                V += q
    mesh("speaker", V, F, dk, False, root)
    for x, w in ((-W / 2, .009), (-W / 2, .0091)):
        pass
    for k, (y, w) in enumerate(((-.062, .0092), (-.080, .0092), (-.104, .0155))):
        box("port", (-W / 2 - .00008, y - w / 2, TOP - .0098), (-W / 2 + .002, y + w / 2, TOP - .0066), dk, .0012, 2, root)
        box("port", (W / 2 - .002, y - w / 2, TOP - .0098), (W / 2 + .00008, y + w / 2, TOP - .0066), dk, .0012, 2, root)
    ru = plastic("RUBBER", (.02, .02, .02), .8)
    for x in (-.15, .15):
        for y in (-.055, -.243):
            lathe("foot", [(0, 0), (.0075, 0), (.008, .001), (.008, TOP - .0150 - .7401), (0, TOP - .0150 - .7401)], ru, 24, root, loc=(x, y, .7401))
    tube("hinge", [(-.150, HY, HZ - .0012), (.150, HY, HZ - .0012)], .0050, dk, 20, root)
    # LID: built open, in the plane of the screen
    C, U, Vv, N, _ = post.frame("kitchen")
    ang = math.atan2(-N[2], -N[1])                                    # not used, kept for reading: the screen leans back by 18 degrees
    M = Matrix(((U[0], Vv[0], N[0], C[0]), (U[1], Vv[1], N[1], C[1]), (U[2], Vv[2], N[2], C[2]), (0, 0, 0, 1)))
    lid = empty("LID", (0, HY, HZ))
    bpy.context.view_layer.update()
    pl = empty("LID_PLANE", parent=lid)
    pl.matrix_parent_inverse = lid.matrix_world.inverted()
    pl.matrix_world = M
    b, tp_ = -.1130, .1135                                            # lower and upper edge of the lid along v
    h = tp_ - b
    ls = alu("LID_ALU", 7)
    plate("lid_back", rrect(W, h, .0105, 10, 0, (b + tp_) / 2), .0052, ls, pl, .0014, loc=(0, 0, -.0056), seg=4)
    # rim around the glass
    o, i = rrect(W, h, .0105, 10, 0, (b + tp_) / 2), rrect(W - .0024, h - .0024, .0095, 10, 0, (b + tp_) / 2)
    m = len(o)
    V = [(p[0], p[1], z) for pts, z in ((o, -.0006), (o, .0008), (i, .0008), (i, -.0006)) for p in pts]
    F = [(r * m + k, r * m + (k + 1) % m, ((r + 1) % 4) * m + (k + 1) % m, ((r + 1) % 4) * m + k) for r in range(4) for k in range(m)]
    bevel(mesh("lid_rim", V, F, ls, True, pl), .0003)
    # seal of black rubber round the glass: fills the 1.5 mm between glass and base when the lid is shut, a hair of shadow stays
    so, si = rrect(W - .0030, h - .0030, .0090, 10, 0, (b + tp_) / 2), rrect(W - .0066, h - .0066, .0075, 10, 0, (b + tp_) / 2)
    V = [(p[0], p[1], z) for pts, z in ((so, .0006), (so, .0018), (si, .0018), (si, .0006)) for p in pts]
    mesh("lid_seal", V, F, plastic("LID_SEAL", (.006, .006, .0065), .6), True, pl)
    # black print under the glass with a window for the picture (post.SCREEN)
    sw, sh = post.SCREEN
    bz = emit("BEZEL_PRINT", (0, 0, 0), 0)
    nb = NT("BEZEL")
    bm = nb.surf(nb.bsdf(Base_Color=(.0035, .0035, .0038), Roughness=.6))
    q = rrect(sw, sh, .0035, 10)
    V = [(p[0], p[1], .00005) for p in i] + [(p[0], p[1], .00005) for p in q]
    F = [(k, (k + 1) % m, m + (k + 1) % m, m + k) for k in range(m)]
    mesh("bezel", V, F, bm, False, pl)
    lens = plastic("CAM_LENS", (.004, .005, .010), .08)
    lathe("webcam", [(0, .00012), (.0016, .00012), (.0016, 0)], lens, 20, pl, loc=(0, sh / 2 + .0022, .00002))
    lathe("webcam_ring", [(.0016, .0001), (.0021, .0001)], plastic("CAM_RING", (.03, .03, .032), .3), 20, pl, loc=(0, sh / 2 + .0022, .00002))
    # the glass: only a mirror, prints and dust in front of the shining plane
    g = NT("SCREEN_GLASS")
    uv = g.uv()
    gr, du = g.img("screen_grease.png", uv, True), g.img("screen_dust.png", uv, True)
    fr = g.new("Fresnel", {"IOR": 1.56}).outputs[0]
    shine = g.mixs(g.m1("MINIMUM", g.mul(gr, 1.35), .85), g.sh("BsdfGlossy", Color=(1, 1, 1), Roughness=.004), g.sh("BsdfGlossy", Color=(1, 1, 1), Roughness=.24))
    clear = g.mixs(fr, g.sh("BsdfTransparent", Color=g.mix(gr, (.985, .985, .985), (.90, .90, .90))), shine)
    film_ = g.mixs(g.mul(gr, .085), clear, g.sh("BsdfDiffuse", Color=(.6, .6, .6)))
    sd = g.mixs(g.mul(du, .42), film_, g.sh("BsdfDiffuse", Color=(.50, .48, .45)))
    lp = g.new("LightPath")
    gm = g.surf(g.mixs(lp.outputs["Is Shadow Ray"], sd, g.sh("BsdfTransparent")))
    pts = i
    V = [(p[0] * .9995, p[1] * .9995, .00070) for p in pts]
    mesh("screen_glass", V, [tuple(range(m))], gm, False, pl, uv=[(p[0] / sw + .5, p[1] / sh + .5) for p in pts])
    # stickers on the back
    for nm, x, y, w, hh, r in (("sticker_ink", .092, .018, .060, .060, .22), ("sticker_hello", -.094, -.046, .088, .037, -.10)):
        s = NT(nm.upper())
        im = s.img(nm + ".png", ext="CLIP")
        al = s.img(nm + ".png", ext="CLIP", alpha=True)
        scf = s.rng(s.noise(240, 5, .7), .62, .68, 0, .55)
        bd = s.bsdf(Base_Color=s.mix(scf, im, (.62, .60, .56)), Roughness=s.mixf(s.noise(50, 4), .22, .5), Normal=s.bump(s.noise(90, 3), .00012))
        sm = s.surf(s.mixs(al, s.sh("BsdfTransparent"), bd.outputs[0]))
        e = empty("STICKER", (x, y, -.00575), (math.pi, 0, r), pl)
        sheet(nm, w, hh, sm, 1, 1, parent=e)
    lg = metal("LID_LOGO", (.42, .43, .45), .12)
    for q_, w in ((.017, .0017), (.0105, .0015)):                       # the maker of the machine: three nested squares
        a_, b_ = rrect(q_, q_, q_ * .16, 5), rrect(q_ - 2 * w, q_ - 2 * w, q_ * .10, 5)
        k = len(a_)
        mesh("logo", [(p[0], p[1] + .004, -.00568) for p in a_ + b_], [(j, k + j, k + (j + 1) % k, (j + 1) % k) for j in range(k)], lg, False, pl)
    mesh("logo", [(p[0], p[1] + .004, -.00568) for p in rrect(.0045, .0045, .0008, 5)], [tuple(range(20))[::-1]], lg, False, pl)
    bpy.context.view_layer.update()
    post.put(sc, "kitchen", t, parent=lid)
    m = bpy.data.materials.get("POST_CLIP")
    im = next((n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None) if m else None
    if im and move.FILM[0]:
        d = f"{os.environ.get('WORLDS_CLIPS', post.ROOT + '/cache/clips')}/{post.INNER['kitchen']}"

        def clip(t):
            """a single picture of the film without neighbours would flash on the screen for one picture: then the one still clip stays"""
            n = film.frame(t)
            has = lambda k: os.path.exists(f"{d}/f{k:05d}.exr")
            p = f"{d}/f{n:05d}.exr" if has(n) and any(has(n + k) for k in (-2, -1, 1, 2)) else d + ".exr"
            if os.path.exists(p) and bpy.path.abspath(im.filepath) != p:
                im.filepath = p
                im.reload()
        move.call(clip)
    move.obj(lid, lambda t: Matrix.Translation(Vector((0, HY, HZ))) @ Matrix.Rotation(OPEN * shut(t), 4, "X"))
    return lid
