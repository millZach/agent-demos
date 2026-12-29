"""Grey stand-ins for the machines, houses and laundry (test pictures of the land only)."""
import math
import bpy
import numpy as np
from kit import *


def proxies():
    K = Kit(3, 'PROXY')
    for n, c, r in (('px_her', srgb(120, 130, 136), .6), ('px_ox', srgb(66, 76, 54), .65), ('px_stone', srgb(128, 122, 112), .9), ('px_slate', srgb(70, 72, 76), .7)):
        if n not in MAKERS:
            MAKERS[n] = lambda n=n, c=c, r=r: plain(n, c, r)
    if 'px_cloth' not in bpy.data.materials:
        m = bpy.data.materials.new('px_cloth')
        N = Nodes(m)
        d, t, a = N.new('ShaderNodeBsdfDiffuse'), N.new('ShaderNodeBsdfTranslucent'), N.new('ShaderNodeMixShader')
        d.inputs[0].default_value = t.inputs[0].default_value = (.78, .77, .73, 1)
        a.inputs[0].default_value = .4
        N.t.links.new(d.outputs[0], a.inputs[1]); N.t.links.new(t.outputs[0], a.inputs[2])
        N.out(a)
    MAKERS['px_cloth'] = lambda: bpy.data.materials['px_cloth']
    a = 'px_her'
    p = K.part('heron')                                 # kneeling, about 29 m
    p.box((-19.5, 3, .9), (6, 3.6, 1.8), None, .4, a)
    p.cyl((-20.5, 3, 1.5), (-20.5, 3, 10.5), .9, 20, .1, a, 1.2)
    p.lathe((-20.5, 1.6, 10.5), (0, 1, 0), [(0, 0), (0, 1.5), (2.8, 1.5), (2.8, 0)], 24, a)
    p.cyl((-20.5, 3, 10.5), (-30, -3, 11.5), 1.2, 20, .1, a, 1.6)
    p.cyl((-30, -9, 11), (-30, -9, 1.5), 1.5, 20, .1, a, 1.2)
    p.lathe((-30, -10.4, 1.6), (0, 1, 0), [(0, 0), (0, 1.6), (2.8, 1.6), (2.8, 0)], 24, a)
    p.cyl((-30, -9, 1.4), (-40, -9, 1.2), 1.2, 20, .1, a, .8)
    p.box((-30, -6, 12), (4, 8, 3), None, .6, a)
    S = lambda u, v: (-30 + (2.3 + .6 * math.sin(v * 3)) * math.cos(u), -6 + (3.8 + 1.1 * v) * math.sin(u), 13.6 + 8.4 * v)
    p.shell(S, np.linspace(-math.pi, math.pi, 9), np.linspace(0, 1, 5), .3, .08, (6, 5), .08, a, lift=.1)
    p.box((-29.6, -6, 22.2), (3.6, 12.4, 1.8), None, .6, a)
    p.cyl((-29.6, -6, 23), (-28.2, -6, 25), .8, 20, .1, a)
    p.box((-28, -6, 26.6), (3.8, 2.8, 3.6), None, .8, a)
    p.cyl((-26.6, -6, 26), (-25.8, -6, 25.9), 1., 32, .1, 'steel')
    p.cyl((-28, 0, 22), (-27, 0, 9), 1.2, 20, .2, a, 1.)
    p.box((-23, 0, 9), (9, 2.6, 2.6), None, .4, a)
    p.cyl((-20, 0, 9), (-12, 0, 9), 1.0, 32, .1, a)
    p.cyl((-14, 0, 9), (-12, 0, 9), 1.2, 32, .1, 'steel')
    p.cyl((-28.5, -12.3, 22), (-34, -20, 12.5), 1.1, 20, .2, a, .9)
    p.cyl((-34, -20, 12.5), (-24.5, -22, 9.6), .9, 20, .2, a, .7)
    p.box((-22, -22, 9.2), (6, 3, 1.), None, .3, a)
    p.done()
    p = K.part('ox')                                    # kneeling, about 25 m
    a = 'px_ox'
    p.box((16, 14, 1.2), (7, 5, 2.4), None, .7, a)
    p.cyl((17.5, 14, 2), (18, 14, 9), 1.8, 24, .3, a, 2.)
    p.lathe((18, 11.8, 9), (0, 1, 0), [(0, 0), (0, 2.3), (4.4, 2.3), (4.4, 0)], 24, a)
    p.cyl((18, 14, 9), (27, 11, 9.5), 2., 24, .3, a, 2.5)
    p.cyl((27, 2.5, 9.5), (27, 2, 2), 2.4, 24, .3, a, 2.)
    p.cyl((27, 2, 2), (37, 2, 1.6), 1.9, 24, .3, a, 1.4)
    S = lambda u, v: (26 - 3 * (1 - math.cos(v)) * .5 + 4.6 * math.sin(v) * math.cos(u), 7 + (5.2 + 1.6 * v) * math.sin(v) ** .7 * math.sin(u), 15 - 8 * math.cos(v))
    p.shell(S, np.linspace(-math.pi, math.pi, 13), np.linspace(.35, 2.85, 8), .4, .1, (6, 5), .1, a, lift=.15)
    p.box((20.5, 7, 21.6), (4, 6, 3.8), None, 1., a)
    p.box((18.4, 7, 21.5), (.3, 4.5, 1), None, .05, 'dark')
    for y in (-1.4, 15.4):
        p.lathe((24, y - 2.2, 18.4), (0, 1, 0), [(0, 0), (0, 2.4), (.7, 3.1), (3.7, 3.1), (4.4, 2.4), (4.4, 0)], 32, a)
    p.cyl((24, -.5, 18), (28, 0, 9), 1.9, 24, .3, a)
    p.box((23, 0, 9), (10, 3.6, 3.4), None, .6, a)
    p.cyl((18, 0, 9), (12, 0, 9), 1.15, 32, .1, a)
    p.cyl((14, 0, 9), (12, 0, 9), 1.3, 32, .1, 'steel')
    p.cyl((24, 15, 18), (21, 23, 10), 1.9, 24, .3, a)
    p.cyl((21, 23, 10), (13, 22, 4), 2., 24, .3, a, 1.5)
    p.box((12, 22, 2), (3.6, 3.6, 4), None, .9, a)
    p.done()
    p = K.part('laundry')                               # sheets on two lines, blown towards -Y
    rng = np.random.default_rng(4)
    for y0 in (-.6, .6):
        x = -10.5
        while x < 11:
            w, h = rng.uniform(.6, 2.3), rng.uniform(.8, 1.9)
            if x + w > 11.5:
                break
            u, v = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 1, 12), indexing='ij')
            ang = .75 + .25 * np.sin(u * 7 + x) - .5 * v
            X = x + u * w + .06 * np.sin(v * 6 + x * 3)
            Y = y0 - h * v * np.sin(ang) + .10 * np.sin(u * 9 + v * 5 + x * 5) * v
            Z = 9 - .35 * (1 - (X / 12) ** 2) - h * v * np.cos(ang)
            i = np.arange(13)[:, None] * 12 + np.arange(11)[None]
            F = np.stack([i, i + 12, i + 13, i + 1], -1).reshape(-1, 4)
            p.add(np.stack([X, Y, Z], -1).reshape(-1, 3), F, 'px_cloth', True)
            x += w + rng.uniform(.08, .5)
    p.done()
    p = K.part('houses')
    rng = np.random.default_rng(12)
    spots = [(-48, -20), (-44, 12), (-40, 28), (-36, -30), (-22, 14), (-20, 27), (-24, 40), (-17, -14), (-10, 15), (-8, 30), (2, 14), (4, 27), (10, 38), (16, 32), (25, 30), (34, 26), (42, 10), (44, -6), (38, -16), (27, -13), (8, -18), (46, 34), (-52, -4), (-6, 41), (-14, -25), (30, -26), (50, 20)]
    for x, y in spots:
        w, d, h = rng.uniform(6, 9), rng.uniform(5, 7), rng.uniform(3, 5.4)
        R = euler(0, 0, rng.uniform(-14, 14) + 90 * rng.integers(0, 2))
        o = np.array([x, y, 0.])
        p.box(o + (0, 0, h / 2), (w, d, h), R, .05, 'px_stone')
        for s in (-1, 1):
            t = math.atan2(2.2, d / 2)
            L = math.hypot(2.2, d / 2) + .5
            p.box(o + R @ np.array([0, s * (d / 4 + .1), h + 1.05]), (w + .6, L, .18), R @ euler(-s * math.degrees(t), 0, 0), .03, 'px_slate')
        for s in (-1, 1):
            q = [o + R @ np.array(v) for v in ((s * w / 2 * .995, -d / 2, h - .1), (s * w / 2 * .995, d / 2, h - .1), (s * w / 2 * .995, 0, h + 2.1))]
            p.add(q, [(0, 1, 2) if s > 0 else (2, 1, 0)], 'px_stone')
        p.box(o + R @ np.array([w * .3, 0, h + 2.2]), (.7, .7, 1.8), R, .04, 'px_stone')
    p.cyl((-22, -22, 0), (-22, -22, 8.6), 3.2, 32, .1, 'px_stone', 2.9)
    p.box((17.5, -7.3, 4.5), (7, 7.4, 9), None, .05, 'px_stone')
    p.box((14.8, -2.5, 7.6), (4.4, 2.2, .2), None, .02, 'wood')
    p.done()
    return K.col
