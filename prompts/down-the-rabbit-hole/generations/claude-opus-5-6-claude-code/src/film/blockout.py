"""Rough composition stills for the framing choice. Crude shapes, real camera, real light.
blockout.py -- <option A|B|C> <seconds,comma> <outdir> [spp] [WxH]
"""
import bpy, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as tl

argv = sys.argv[sys.argv.index('--') + 1:]
OPT = argv[0]; TIMES = [float(x) for x in argv[1].split(',')]; OUT = argv[2]
SPP = int(argv[3]) if len(argv) > 3 else 64
W, H = map(int, (argv[4] if len(argv) > 4 else '1280x720').split('x'))
os.makedirs(OUT, exist_ok=True)
rng = random.Random(7)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
Z, V = tl.depth(); P, Y, R = tl.look()


# ---------------------------------------------------------------- materials
def mat(name, col, rough=0.5, metal=0.0, emit=None, strength=0, trans=0, attr=False, noise=0.35, scale=6, bump=0.15, stretch=(1, 1, 1), coat=0, transl=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
        b.inputs['Base Color'].default_value = (0, 0, 0, 1); m.cycles.emission_sampling = 'NONE'; return m
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    L.new(tc.outputs['Object'], mp.inputs[0])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8
    L.new(mp.outputs[0], n.inputs['Vector'])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    if attr:
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; L.new(a.outputs['Color'], mx.inputs[6])
    else:
        mx.inputs[6].default_value = (*col, 1)
    rp = nt.nodes.new('ShaderNodeMapRange'); rp.inputs['From Min'].default_value = 0.3; rp.inputs['From Max'].default_value = 0.7
    rp.inputs['To Min'].default_value = 1 - noise; rp.inputs['To Max'].default_value = 1 + noise; L.new(n.outputs['Fac'], rp.inputs['Value'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.75; rr.inputs['To Max'].default_value = 1.2; L.new(oi.outputs['Random'], rr.inputs['Value'])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(rp.outputs[0], mu.inputs[0]); L.new(rr.outputs[0], mu.inputs[1])
    L.new(mu.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], b.inputs['Base Color'])
    if bump:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.01
        L.new(n.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if transl:
        t = nt.nodes.new('ShaderNodeBsdfTranslucent'); t.inputs['Color'].default_value = (*col, 1)
        ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value = transl
        out = nt.nodes['Material Output']; L.new(b.outputs[0], ms.inputs[1]); L.new(t.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs[0])
    return m


M = dict(
    pine=mat('pine', (0.32, 0.19, 0.09), 0.55, stretch=(1, 6, 6), scale=5),
    sage=mat('sage', (0.20, 0.24, 0.16), 0.5, noise=0.25),
    cream=mat('cream', (0.48, 0.42, 0.30), 0.5, noise=0.2),
    blue=mat('blue', (0.16, 0.21, 0.25), 0.5, noise=0.25),
    mahog=mat('mahog', (0.105, 0.038, 0.018), 0.32, stretch=(8, 8, 1), scale=5, coat=0.3),
    oak=mat('oak', (0.050, 0.030, 0.018), 0.42, stretch=(8, 8, 1), scale=6),
    black=mat('black', (0.012, 0.010, 0.009), 0.28, coat=0.4),
    book=mat('book', (1, 1, 1), 0.5, attr=True, noise=0.3, scale=25),
    pot=mat('pot', (1, 1, 1), 0.22, attr=True, noise=0.12, scale=9, bump=0.03, coat=0.3),
    brass=mat('brass', (0.62, 0.40, 0.14), 0.28, 1.0, noise=0.25, scale=14, bump=0.03),
    dial=mat('dial', (0.62, 0.58, 0.48), 0.4, noise=0.12),
    ink=mat('ink', (0.01, 0.01, 0.012), 0.4),
    soil=mat('soil', (0.085, 0.052, 0.030), 0.95, scale=9, bump=0.9, noise=0.6),
    brick=mat('brick', (0.14, 0.085, 0.055), 0.9, scale=11, bump=0.9, noise=0.6),
    stone=mat('stone', (0.075, 0.068, 0.06), 0.85, scale=5, bump=0.9, noise=0.5),
    root=mat('root', (0.13, 0.085, 0.05), 0.85, scale=30, bump=0.6),
    grass=mat('grass', (0.09, 0.17, 0.03), 0.5, transl=0.45, bump=0),
    petal=mat('petal', (0.8, 0.8, 0.76), 0.5, transl=0.4, bump=0),
    leaf=mat('leaf', (0.26, 0.12, 0.035), 0.6, scale=40, transl=0.3, noise=0.6),
    dress=mat('dress', (0.66, 0.50, 0.21), 0.85, scale=180, noise=0.08, bump=0.1, transl=0.25),
    white=mat('white', (0.74, 0.70, 0.62), 0.85, scale=180, noise=0.06, bump=0.1, transl=0.35),
    boot=mat('boot', (0.012, 0.010, 0.009), 0.35, scale=30, coat=0.4),
    skin=mat('skin', (0.62, 0.36, 0.25), 0.45, scale=60, noise=0.08, bump=0.05),
    paper=mat('paper', (0.52, 0.42, 0.27), 0.8, noise=0.3, scale=5),
    flame=mat('flame', (0, 0, 0), emit=(1.0, 0.42, 0.10), strength=38),
    flameb=mat('flameb', (0, 0, 0), emit=(0.12, 0.30, 1.0), strength=7),
)
g = bpy.data.materials.new('glass'); g.use_nodes = True; nt = g.node_tree
gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.03
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.45
ms = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fr.outputs[0], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(gl.outputs[0], ms.inputs[2])
nt.links.new(ms.outputs[0], nt.nodes['Material Output'].inputs[0]); M['glass'] = g


# ---------------------------------------------------------------- mesh building
class MB:
    def __init__(s): s.v = []; s.f = []; s.m = []; s.c = []; s.mats = []; s.smooth = []

    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)

    def add(s, v, f, m, c=(1, 1, 1), sm=False):
        o = len(s.v); s.v += [tuple(x) for x in v]; k = s.mi(m)
        for q in f: s.f.append([i + o for i in q]); s.m.append(k); s.c.append(c); s.smooth.append(sm)

    def box(s, x0, x1, y0, y1, z0, z1, m, c=(1, 1, 1), rot=None, piv=None):
        v = [Vector(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        if rot:
            v = [rot @ (p - piv) + piv for p in v]
        s.add(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, c)

    def lathe(s, prof, m, c=(1, 1, 1), n=20, at=(0, 0, 0), axis='Z', sm=True):
        v = []; f = []
        for r, z in prof:
            for i in range(n):
                a = 2 * math.pi * i / n
                p = (r * math.cos(a), r * math.sin(a), z)
                if axis == 'Y': p = (p[0], p[2], p[1])
                v.append((p[0] + at[0], p[1] + at[1], p[2] + at[2]))
        for j in range(len(prof) - 1):
            for i in range(n):
                a = j * n + i; b = j * n + (i + 1) % n
                q = (a, b, b + n, a + n)
                f.append(q if axis == 'Z' else q[::-1])
        s.add(v, f, m, c, sm)

    def mesh(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); me.update()
        for m in s.mats: me.materials.append(M[m])
        me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', s.smooth)
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); buf = []
        for p, c in zip(me.polygons, s.c): buf += [*c, 1] * p.loop_total
        ca.data.foreach_set('color', buf)
        return me


LEATHER = [(0.10, 0.045, 0.022), (0.15, 0.075, 0.035), (0.07, 0.03, 0.02), (0.09, 0.018, 0.014), (0.03, 0.05, 0.03), (0.028, 0.036, 0.055), (0.34, 0.26, 0.15), (0.05, 0.035, 0.028), (0.20, 0.11, 0.05), (0.13, 0.03, 0.02)]


def m_books(w, h, r):
    b = MB(); x = -w / 2
    while x < w / 2 - 0.02:
        if r.random() < 0.05: x += r.uniform(0.02, 0.08); continue
        n = r.choice([1, 1, 1, 2, 3, 4, 6]) ; c = r.choice(LEATHER); t = r.uniform(0.018, 0.055); hh = h * r.uniform(0.68, 0.97); d = r.uniform(0.7, 0.95) * 0.2
        for _ in range(n):
            if x + t > w / 2: break
            tilt = r.uniform(-0.01, 0.01) if r.random() > 0.07 else r.uniform(-0.18, 0.18)
            rot = Matrix.Rotation(tilt, 3, 'Y'); pv = Vector((x + t / 2, 0, 0)); y = -r.uniform(0.0, 0.02)
            b.box(x + 0.001, x + t - 0.001, -d + y, 0, 0, hh, 'book', c, rot, pv)
            if r.random() < 0.6:
                for k in (0.18, 0.8): b.box(x + 0.0012, x + t - 0.0012, -d + y - 0.0015, -d + y, hh * k, hh * k + 0.012, 'brass', (1, 1, 1), rot, pv)
                b.box(x + 0.0012, x + t - 0.0012, -d + y - 0.001, -d + y, hh * 0.62, hh * 0.74, 'book', (0.16, 0.02, 0.015), rot, pv)
            x += t
    return b.mesh('books')


POTC = [(0.62, 0.58, 0.50), (0.55, 0.50, 0.42), (0.30, 0.20, 0.12), (0.20, 0.28, 0.38), (0.10, 0.14, 0.08), (0.45, 0.30, 0.12), (0.62, 0.62, 0.60)]


def m_pots(w, h, r):
    b = MB(); x = -w / 2 + 0.05
    while x < w / 2 - 0.05:
        k = r.random(); rr = r.uniform(0.03, 0.07); hh = h * r.uniform(0.45, 0.95); c = r.choice(POTC); y = -r.uniform(0.07, 0.14)
        if k < 0.25:
            b.lathe([(0.001, 0), (0.09, 0), (0.115, 0.012), (0.11, 0.016), (0.085, 0.006), (0.001, 0.005)], 'pot', (0.62, 0.62, 0.6), 28, (x + 0.06, -0.05, 0.115), 'Y'); x += 0.14
        elif k < 0.55:
            b.lathe([(0.001, 0), (rr, 0), (rr * 1.02, hh * 0.7), (rr * 0.8, hh * 0.86), (rr * 0.85, hh), (rr * 0.7, hh), (rr * 0.68, hh * 0.8), (0.001, hh * 0.5)], 'pot', c, 20, (x + rr, y, 0)); x += rr * 2.2
        elif k < 0.8:
            b.lathe([(0.001, 0), (rr * 0.6, 0), (rr * 0.62, hh * 0.55), (rr * 0.22, hh * 0.75), (rr * 0.24, hh), (0.001, hh)], 'pot', c, 18, (x + rr * 0.7, y, 0)); x += rr * 1.6
        else:
            b.lathe([(0.001, 0), (rr * 0.5, 0), (rr * 1.3, hh * 0.5), (rr * 1.25, hh * 0.5), (rr * 0.4, 0.01)], 'pot', c, 22, (x + rr * 1.3, y, 0)); x += rr * 2.8
    return b.mesh('pots')


def m_unit(w, h, d, shelves, wood, back=True, cornice=0, open_=True, doors=0, r=rng):
    b = MB(); t = 0.022
    b.box(-w / 2, -w / 2 + t, -d, 0, 0, h, wood); b.box(w / 2 - t, w / 2, -d, 0, 0, h, wood)
    if back: b.box(-w / 2, w / 2, -0.012, 0, 0, h, wood)
    for z in shelves: b.box(-w / 2 + t, w / 2 - t, -d + 0.005, 0, z - t, z, wood)
    b.box(-w / 2, w / 2, -d, 0, h - t, h, wood)
    if cornice:
        for i, (a, z0, z1) in enumerate(((0.01, 0.0, 0.03), (0.03, 0.03, 0.05), (0.055, 0.05, 0.09))):
            b.box(-w / 2 - a * 0.4, w / 2 + a * 0.4, -d - a, 0, h + z0, h + z1, wood)
        for s in (-1, 1): b.box(s * w / 2 - 0.035, s * w / 2 + 0.035, -d - 0.018, -d, 0, h, wood)
    if doors:
        z0, z1 = 0.03, doors
        for s in (-1, 1):
            xa, xb = (-w / 2 + 0.01, -0.003) if s < 0 else (0.003, w / 2 - 0.01)
            b.box(xa, xb, -d - 0.02, -d, z0, z1, wood)
            fr = 0.055
            for q in ((xa, xb, z0, z0 + fr), (xa, xb, z1 - fr, z1), (xa, xa + fr, z0, z1), (xb - fr, xb, z0, z1)): b.box(q[0], q[1], -d - 0.032, -d - 0.02, q[2], q[3], wood)
            b.lathe([(0.001, 0.022), (0.012, 0.018), (0.013, 0.01), (0.005, 0.004), (0.005, 0)], 'brass', at=((xb - 0.03) if s < 0 else (xa + 0.03), -d - 0.054, (z0 + z1) / 2), axis='Y', n=12)
    return b.mesh('unit')


def m_dial(R0, case='mahog', r=rng):
    b = MB()
    b.lathe([(0.001, 0.06), (R0 * 1.16, 0.06), (R0 * 1.18, 0.02), (R0 * 1.1, -0.0), (R0 * 1.0, 0.0), (R0, 0.02)], case, axis='Y', n=48, at=(0, -0.06, 0))
    b.lathe([(R0 * 1.03, 0.01), (R0 * 1.03, -0.006), (R0 * 0.985, -0.006), (R0 * 0.98, 0.012)], 'brass', axis='Y', n=48, at=(0, -0.062, 0))
    b.lathe([(0.0005, 0), (R0, 0)], 'dial', axis='Y', n=48, at=(0, -0.047, 0), sm=False)
    for i in range(60):
        a = i * math.pi / 30; big = i % 5 == 0; ro = Matrix.Rotation(a, 3, 'Y'); w = 0.018 * R0 if big else 0.004 * R0
        b.box(-w, w, -0.0485, -0.048, R0 * (0.70 if big else 0.86), R0 * 0.90, 'ink', (1, 1, 1), ro, Vector((0, 0, 0)))
    for a, L_, w in ((r.uniform(0, 6.28), 0.5, 0.022), (r.uniform(0, 6.28), 0.8, 0.013)):
        b.box(-w * R0, w * R0, -0.052, -0.0505, -0.12 * R0, L_ * R0, 'ink', (1, 1, 1), Matrix.Rotation(a, 3, 'Y'), Vector((0, 0, 0)))
    return b.mesh('dial')


def m_longcase(wood='mahog', r=rng):
    b = MB(); W1, W2, W3 = 0.50, 0.36, 0.48
    b.box(-W1 / 2, W1 / 2, -0.25, 0, 0, 0.42, wood); b.box(-W1 / 2 - 0.02, W1 / 2 + 0.02, -0.27, 0, 0, 0.08, wood)
    for s in (-1, 1): b.box(s * W2 / 2 - 0.03, s * W2 / 2 + 0.03, -0.22, 0, 0.42, 1.45, wood)
    b.box(-W2 / 2, W2 / 2, -0.02, 0, 0.42, 1.45, 'black'); b.box(-W2 / 2, W2 / 2, -0.22, -0.2, 0.42, 0.52, wood); b.box(-W2 / 2, W2 / 2, -0.22, -0.2, 1.36, 1.45, wood)
    b.box(-W3 / 2, W3 / 2, -0.24, 0, 1.45, 1.5, wood)
    for s in (-1, 1): b.lathe([(0.018, 0), (0.014, 0.02), (0.014, 0.42), (0.018, 0.44)], wood, at=(s * (W3 / 2 - 0.02), -0.235, 1.5), n=14)
    b.box(-W3 / 2 + 0.03, W3 / 2 - 0.03, -0.215, 0, 1.5, 1.95, wood)
    for i, (a, z) in enumerate(((0.0, 1.95), (0.03, 1.99), (0.05, 2.02), (0.02, 2.06), (-0.06, 2.10))): b.box(-W3 / 2 - a, W3 / 2 + a, -0.24 - a, 0, z, z + 0.04, wood)
    R0 = 0.155; cz = 1.72
    b.box(-0.165, 0.165, -0.222, -0.215, cz - 0.17, cz + 0.17, 'brass')
    b.lathe([(R0 * 0.72, 0), (R0, 0)], 'dial', axis='Y', n=48, at=(0, -0.224, cz), sm=False)
    for i in range(12):
        a = i * math.pi / 6; b.box(-0.006, 0.006, -0.226, -0.2245, R0 * 0.76, R0 * 0.96, 'ink', (1, 1, 1), Matrix.Rotation(a, 3, 'Y').to_4x4().to_3x3(), Vector((0, 0, 0)))
    n0 = len(b.v) - 12 * 8
    for i in range(n0, len(b.v)): v = b.v[i]; b.v[i] = (v[0], v[1], v[2] + cz)
    for a, L_ in ((r.uniform(0, 6.28), 0.09), (r.uniform(0, 6.28), 0.135)):
        k = len(b.v); b.box(-0.004, 0.004, -0.232, -0.23, -0.02, L_, 'ink', (1, 1, 1), Matrix.Rotation(a, 3, 'Y'), Vector((0, 0, 0)))
        for i in range(k, len(b.v)): v = b.v[i]; b.v[i] = (v[0], v[1], v[2] + cz)
    return b.mesh('longcase')


def m_pend(L_=0.95, rb=0.07):
    b = MB(); b.box(-0.004, 0.004, -0.003, 0.003, -L_, 0, 'brass')
    b.lathe([(0.001, 0.014), (rb * 0.8, 0.008), (rb, 0), (rb * 0.8, -0.008), (0.001, -0.014)], 'brass', axis='Y', n=36, at=(0, 0, -L_)); return b.mesh('pend')


def m_lamp():
    b = MB()
    b.lathe([(0.001, 0), (0.062, 0), (0.064, 0.008), (0.05, 0.018), (0.022, 0.03), (0.014, 0.05), (0.018, 0.075), (0.013, 0.095), (0.03, 0.108), (0.056, 0.125), (0.06, 0.145), (0.05, 0.168), (0.022, 0.18), (0.02, 0.195), (0.034, 0.2), (0.034, 0.215), (0.012, 0.217)], 'brass', n=36); return b.mesh('lamp')


def m_chim():
    b = MB(); b.lathe([(0.03, 0.212), (0.032, 0.235), (0.040, 0.262), (0.034, 0.30), (0.024, 0.34), (0.022, 0.42)], 'glass', n=32); return b.mesh('chim')


def m_flame(ball=False):
    b = MB()
    if ball: b.lathe([(0.0005 + 0.009 * math.sin(i * math.pi / 12), 0.232 - 0.009 * math.cos(i * math.pi / 12)) for i in range(13)], 'flameb', n=16)
    else: b.lathe([(0.001, 0.218), (0.006, 0.222), (0.0085, 0.232), (0.007, 0.244), (0.003, 0.256), (0.0004, 0.264)], 'flame', n=16)
    return b.mesh('flame')


def m_frame(w, h, r):
    b = MB(); f = 0.04; c = r.choice(['brass', 'black', 'mahog'])
    b.box(-w / 2, w / 2, -0.012, -0.002, -h, 0, 'paper')
    for q in ((-w / 2 - f, w / 2 + f, 0, f), (-w / 2 - f, w / 2 + f, -h - f, -h), (-w / 2 - f, -w / 2, -h, 0), (w / 2, w / 2 + f, -h, 0)): b.box(q[0], q[1], -0.03, 0, q[2], q[3], c)
    b.lathe([(0.001, 0.0), (w * 0.22, 0.0)], 'ink', axis='Y', n=30, at=(0, -0.0135, -h * 0.45), sm=False)
    b.box(-0.003, 0.003, -0.01, 0, f, f + 0.12, 'ink'); return b.mesh('frame')


# ---------------------------------------------------------------- placing
def obj(me, mw, name='o'):
    o = bpy.data.objects.new(name, me); o.matrix_world = mw; sc.collection.objects.link(o); return o


def wall_mw(a, Rw, z, tilt=0.0, roll=0.0):
    """a: angle around the shaft (rad). The piece's back is on the wall, its front looks at the axis."""
    p = Vector((math.cos(a) * Rw, math.sin(a) * Rw, z))
    return Matrix.Translation(p) @ Matrix.Rotation(a - math.pi / 2, 4, 'Z') @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Rotation(tilt, 4, 'X')


BOOKS = {h: [m_books(w, h, random.Random(100 + i + int(h * 1000))) for i, w in enumerate((0.45, 0.6, 0.8, 1.0, 1.0, 0.95))] for h in (0.2, 0.27, 0.34)}
POTS = [m_pots(w, h, random.Random(300 + i)) for i, (w, h) in enumerate(((0.8, 0.2), (0.9, 0.24), (0.7, 0.16), (0.95, 0.28), (0.6, 0.2), (0.85, 0.22)))]
UN = {}


def unit(kind):
    if kind in UN: return UN[kind]
    r = random.Random(hash(kind) % 1000)
    if kind.startswith('lib'):
        i = int(kind[3:]); sh = [[0.12, 0.52, 0.86, 1.2, 1.5, 1.8, 2.08], [0.7, 1.04, 1.36, 1.66, 1.96], [0.12, 0.56, 0.98, 1.32, 1.62, 1.88, 2.12]][i % 3]
        UN[kind] = (m_unit(1.12, 2.4, 0.32, sh, 'mahog', cornice=1, doors=0.66 if i % 3 == 1 else 0), 1.2, 2.5, 0.32, sh, 2.4)
    elif kind.startswith('pan'):
        i = int(kind[3:]); w = [1.0, 0.85, 1.15, 0.9, 0.8, 0.95][i % 6]; wd = ['pine', 'sage', 'pine', 'cream', 'blue', 'pine'][i % 6]
        sh = [[0.04, 0.38, 0.72], [0.04], [0.04, 0.36, 0.66], [0.04, 0.40, 0.74], [0.04], [0.04, 0.5]][i % 6]; dr = [0, 0.95, 0, 0, 0.95, 0.44][i % 6]
        UN[kind] = (m_unit(w, 1.0, 0.27, sh, wd, doors=dr), w + 0.03, 1.06, 0.27, [s for s in sh if s >= dr], 1.0)
    elif kind.startswith('oak'):
        w = [0.8, 1.0][int(kind[3:]) % 2]; UN[kind] = (m_unit(w, 2.35, 0.3, [0.02] if w == 0.8 else [0.02, 0.8, 1.6], 'oak', cornice=1), w + 0.04, 2.5, 0.3, [], 2.35)
    return UN[kind]


def fill_shelves(kind, mw, r, pots=False):
    me, w, h, d, sh, top = unit(kind)
    zs = sorted(sh) + [top]
    for z0, z1 in zip(zs[:-1], zs[1:]):
        c = z1 - z0 - 0.03
        if r.random() < 0.04: continue
        if pots: me2 = r.choice(POTS); s = min(1, c / 0.3)
        else:
            hh = max([k for k in BOOKS if k <= c] or [0.2]); me2 = r.choice(BOOKS[hh]); s = 1
        sx = min(1.0, (w - 0.1) / 1.0)
        obj(me2, mw @ Matrix.Translation((r.uniform(-0.01, 0.01), -0.035 - (0 if pots else r.uniform(0, 0.04)), z0)) @ Matrix.Diagonal((sx, 1, s, 1)), 'row')


ZF = Z[-1] - 1.02  # floor


def radius(z):
    if OPT == 'A':
        ks = [(0, 0.55), (-1.2, 0.8), (-5, 1.6), (-46, 1.6), (-90, 1.6)]
    elif OPT == 'B':
        ks = [(0, 0.55), (-1.2, 0.8), (-5, 1.6), (-14, 1.75), (-17.5, 5.6), (-20, 7.0), (-39.5, 2.05), (-60, 1.95), (-90, 1.7)]
    else:
        ks = [(0, 0.55), (-1.2, 0.8), (-5, 1.6), (-14, 1.7), (-17, 3.2), (-38, 3.2), (-41, 2.0), (-60, 2.0), (-90, 1.7)]
    ks = sorted(ks); return float(np.interp(z, [k[0] for k in ks], [k[1] for k in ks]))


def shell():
    """soil, brick and stone behind the furniture"""
    b = MB(); n = 72; zs = np.concatenate([np.linspace(0.05, -6, 90), np.arange(-6.2, ZF - 0.3, -0.25)])
    rr = np.random.default_rng(2); ph = rr.uniform(0, 6.28, (12,))
    v = []
    for z in zs:
        for i in range(n):
            a = 2 * math.pi * i / n
            amp = 0.10 if z > -7 else 0.03
            d = amp * (math.sin(3 * a + z * 1.7 + ph[0]) * 0.5 + math.sin(7 * a - z * 3.1 + ph[1]) * 0.35 + math.sin(13 * a + z * 5.3 + ph[2]) * 0.25 + rr.uniform(-.3, .3))
            Rz = radius(z) + (0.0 if z > -5 else 0.12) + d
            if OPT == 'C' and z < -6:
                k = min(1, (-6 - z) / 3); sq = 1 / max(abs(math.cos(a)), abs(math.sin(a))); Rz *= (1 - k) + k * sq
            v.append((math.cos(a) * Rz, math.sin(a) * Rz, float(z)))
    F = {'soil': [], 'brick': [], 'stone': []}
    for j in range(len(zs) - 1):
        k = 'soil' if zs[j] > -8 else ('brick' if zs[j] > -46 else 'stone')
        for i in range(n):
            an = 2 * math.pi * (i + 0.5) / n
            if zs[j] < ZF + 1.95 and math.sin(an) > 0.86: continue
            a = j * n + i; c = j * n + (i + 1) % n; F[k].append((a, a + n, c + n, c))
    for k, f in F.items():
        used = sorted({i for q in f for i in q}); mp = {i: q for q, i in enumerate(used)}
        b.add([v[i] for i in used], [[mp[i] for i in q] for q in f], k, (1, 1, 1), True)
    obj(b.mesh('shell'), Matrix.Identity(4), 'shell')


def ring_angles(Rw, widths_fn):
    """angles for flat pieces side by side around the shaft"""
    out = []; a = 0
    while True:
        k, w = widths_fn(); da = 2 * math.atan(w / 2 / Rw)
        if a + da > 2 * math.pi + 0.05: break
        out.append((k, a + da / 2)); a += da
    slack = (2 * math.pi - a) / max(1, len(out))
    return [(k, x + slack * i) for i, (k, x) in enumerate(out)]


def build_well():
    shell(); r = random.Random(11)
    # pantry
    z = -6.3
    top = {'A': -44.5, 'B': -13.6, 'C': -14.2}[OPT]
    zz = z
    while zz > (-14.0 if OPT != 'A' else -17):
        Rw = radius(zz - 0.5); off = r.uniform(0, 6)
        for k, a in ring_angles(Rw - 0.0, lambda: (lambda kk: (kk, unit(kk)[1]))('pan%d' % r.randrange(6))):
            if zz > -7.4 and r.random() < 0.45: continue
            mw = wall_mw(a + off, Rw + 0.02, zz - 1.05 + r.uniform(-0.05, 0.05), roll=r.uniform(-0.03, 0.03) * (2 if zz > -9 else 1))
            obj(unit(k)[0], mw, 'unit'); fill_shelves(k, mw, r, pots=True)
        zz -= 1.12
    # library
    z1 = {'A': -39, 'B': -39.4, 'C': -39}[OPT]
    while zz - 2.5 > z1:
        Rw = radius(zz - 1.3); off = r.uniform(0, 6) if OPT != 'B' else r.choice([0, 0.09])
        if OPT == 'C':
            pl = []
            nper = int(2 * Rw // 1.2)
            for s in range(4):
                for i in range(nper):
                    x = (i - (nper - 1) / 2) * 1.2; pl.append((s, x))
            for s, x in pl:
                k = 'lib%d' % r.randrange(3); q = Matrix.Rotation(s * math.pi / 2, 4, 'Z') @ Matrix.Translation((x, Rw, zz - 2.5))
                # gravity slips: a few bays hang sideways or upside down
                if r.random() < 0.16: q = q @ Matrix.Translation((0, 0, 1.2)) @ Matrix.Rotation(r.choice([math.pi / 2, math.pi, -math.pi / 2]), 4, 'Y') @ Matrix.Translation((0, 0, -1.2))
                obj(unit(k)[0], q, 'unit'); fill_shelves(k, q, r)
        else:
            for k, a in ring_angles(Rw, lambda: (lambda kk: (kk, unit(kk)[1]))('lib%d' % r.randrange(3))):
                mw = wall_mw(a + off, Rw, zz - 2.5); obj(unit(k)[0], mw, 'unit'); fill_shelves(k, mw, r)
        zz -= 2.56
    # clocks
    LC = [m_longcase('mahog', random.Random(1)), m_longcase('oak', random.Random(2)), m_longcase('black', random.Random(3))]; PD = m_pend(); PS = m_pend(0.45, 0.05)
    DI = [m_dial(q, c, random.Random(20 + i)) for i, (q, c) in enumerate(((0.17, 'mahog'), (0.24, 'black'), (0.13, 'brass'), (0.3, 'black'), (0.19, 'oak')))]
    zc = zz
    while zc > -55:
        Rw = radius(zc - 1.2); off = r.uniform(0, 6)
        if OPT == 'C':
            lst = [('oak%d' % r.randrange(2), s * math.pi / 2 + math.atan(x / Rw), s, x) for s in range(4) for x in (-1.0, 0, 1.0)]
        else: lst = [(k, a, None, None) for k, a in ring_angles(Rw, lambda: (lambda kk: (kk, unit(kk)[1]))('oak%d' % r.randrange(2)))]
        for k, a, s, x in lst:
            mw = wall_mw(a + off, Rw + 0.02, zc - 2.5) if s is None else Matrix.Rotation(s * math.pi / 2, 4, 'Z') @ Matrix.Translation((x, Rw, zc - 2.5))
            obj(unit(k)[0], mw, 'unit')
            swing = lambda: r.uniform(-0.35, 0.35)
            if k == 'oak0':
                obj(r.choice(LC), mw @ Matrix.Translation((0, -0.05, 0.03)), 'lc'); obj(PD, mw @ Matrix.Translation((0, -0.17, 1.42)) @ Matrix.Rotation(swing() * 0.5, 4, 'Y'), 'pd')
            else:
                for zq in (0.42, 1.2, 1.98):
                    for xq in (-0.24, 0.24):
                        if r.random() < 0.85:
                            obj(r.choice(DI), mw @ Matrix.Translation((xq, -0.2, zq + r.uniform(-0.04, 0.04))) @ Matrix.Diagonal((0.8, 1, 0.8, 1)), 'dl')
                            if r.random() < 0.5: obj(PS, mw @ Matrix.Translation((xq, -0.17, zq - 0.05)) @ Matrix.Rotation(swing(), 4, 'Y') @ Matrix.Diagonal((0.7, 1, 0.7, 1)), 'ps')
        zc -= 2.62
    # frames on pegs in the pantry
    for i in range(26):
        zq = r.uniform(-5.6, -13); a = r.uniform(0, 6.28); Rw = radius(zq) - 0.31
        obj(m_frame(r.uniform(0.16, 0.3), r.uniform(0.2, 0.36), r), wall_mw(a, Rw, zq, tilt=-0.06, roll=r.uniform(-.06, .06)), 'fr')


def add_light(p, e, col=(1.0, 0.50, 0.20), rad=0.013):
    L = bpy.data.lights.new('l', 'POINT'); L.energy = e; L.color = col; L.shadow_soft_size = rad
    o = bpy.data.objects.new('l', L); o.location = p; sc.collection.objects.link(o); return o


LAMP, CHIM, FL, FB = m_lamp(), m_chim(), m_flame(), m_flame(True)


def lamp(p, rot=(0, 0, 0), e=9, ball=False):
    mw = Matrix.Translation(p) @ Euler(rot).to_matrix().to_4x4()
    obj(LAMP, mw, 'lamp'); obj(CHIM, mw, 'chim'); f = obj(FB if ball else FL, mw, 'fl'); f.visible_shadow = False
    add_light(mw @ Vector((0, 0, 0.236)), e * (0.4 if ball else 1), (0.3, 0.5, 1.0) if ball else (1.0, 0.50, 0.20))


# ---------------------------------------------------------------- Alice
def alice(eye, yaw, lean, state='billow'):
    """yaw deg (0 faces +Y). Everything in eye coordinates, facing -Y, then turned."""
    mw = Matrix.Translation(eye) @ Matrix.Rotation(math.radians(yaw) + math.pi, 4, 'Z') @ Matrix.Rotation(math.radians(lean), 4, 'X')
    b = MB(); n = 220; r = random.Random(3)
    def cone(prof, m, fold, nf, squash=0.8, ph=0.0, oy=0.02):
        v = []; f = []
        for j, (rad, z, k) in enumerate(prof):
            for i in range(n):
                a = 2 * math.pi * i / n
                w = math.sin(nf * a + ph + 0.6 * math.sin(3 * a)) * 0.6 + math.sin(nf * 1.7 * a + 1.3 + ph) * 0.4
                rr = rad * (1 + fold * k * w)
                v.append((rr * math.cos(a), rr * math.sin(a) * (squash + (1 - squash) * k) + oy, z + 0.02 * k * math.sin(4 * a + ph)))
        for j in range(len(prof) - 1):
            for i in range(n):
                a = j * n + i; c = j * n + (i + 1) % n; f.append((a, c, c + n, a + n))
        b.add(v, f, m, (1, 1, 1), True)
    # closed bodice: shoulders and chest are solid, nothing hollow
    b.lathe([(0.0005, -0.150), (0.030, -0.151), (0.045, -0.156)], 'dress', n=60, at=(0, 0.045, 0))
    cone([(0.045, -0.156, 0), (0.085, -0.170, 0), (0.118, -0.195, 0), (0.128, -0.24, 0), (0.122, -0.33, 0), (0.108, -0.42, 0.1), (0.105, -0.45, 0.2)], 'dress', 0.05, 26, 0.78, oy=0.045)
    cone([(0.106, -0.445, 0.3), (0.21, -0.462, 0.5), (0.32, -0.515, 0.7), (0.405, -0.60, 0.9), (0.455, -0.70, 1), (0.470, -0.775, 1), (0.462, -0.81, 1)], 'dress', 0.055, 24, 0.86, oy=0.045)
    cone([(0.25, -0.60, 0.7), (0.38, -0.68, 1), (0.42, -0.80, 1), (0.428, -0.862, 1.2)], 'white', 0.07, 30, 0.86, 1.0, oy=0.045)
    # pinafore
    v = []; f = []; ni = 120; prof = [(0.112, -0.436), (0.215, -0.452), (0.328, -0.505), (0.412, -0.588), (0.452, -0.660), (0.466, -0.700)]
    for rad, z in prof:
        for i in range(ni + 1):
            a = -math.pi / 2 + math.radians(47) * (2 * i / ni - 1); k = min(1, (rad - 0.1) / 0.35)
            w = math.sin(17 * a) * 0.6 + math.sin(29 * a + 1) * 0.4; rr = rad * (1 + 0.045 * k * w) + 0.010
            v.append((rr * math.cos(a), rr * math.sin(a) * (0.86 + 0.14 * k) + 0.045, z + 0.02 * k * math.sin(4 * a)))
    for j in range(len(prof) - 1):
        for i in range(ni): a = j * (ni + 1) + i; f.append((a, a + 1, a + ni + 2, a + ni + 1))
    b.add(v, f, 'white', (1, 1, 1), True)
    # bib and straps
    v = []; f = []
    for j in range(12):
        z = -0.185 - 0.262 * j / 11; rad = float(np.interp(-z, [0.17, 0.195, 0.24, 0.33, 0.42, 0.45], [0.085, 0.118, 0.128, 0.122, 0.108, 0.105]))
        for i in range(25):
            x = 0.080 * (2 * i / 24 - 1); y = 0.045 - 0.78 * math.sqrt(max(0, rad * rad - x * x)) - 0.006; v.append((x, y, z))
    for j in range(11):
        for i in range(24): a = j * 25 + i; f.append((a, a + 1, a + 26, a + 25))
    b.add(v, f, 'white', (1, 1, 1), True)
    b.lathe([(0.111, -0.455), (0.116, -0.45), (0.116, -0.425), (0.111, -0.42)], 'white', n=60, at=(0, 0.045, 0))
    def tube(p0, p1, r0, r1, m):
        d = Vector(p1) - Vector(p0); q = d.to_track_quat('Z', 'Y').to_matrix(); vs = []; fs = []
        for j in range(9):
            t = j / 8; rr = r0 + (r1 - r0) * t
            for i in range(20): a = i * math.pi / 10; vs.append(Vector(p0) + q @ Vector((rr * math.cos(a), rr * math.sin(a), d.length * t)))
        for j in range(8):
            for i in range(20): a = j * 20 + i; c = j * 20 + (i + 1) % 20; fs.append((a, c, c + 20, a + 20))
        b.add(vs, fs, m, (1, 1, 1), True)
    # only stockinged shins and boots, reaching out past the hem
    for sd, fwd, dz in ((1, 0.80, 0.0), (-1, 0.66, -0.06)):
        shin = (sd * 0.07, -fwd + 0.26, -0.80 + dz); ank = (sd * 0.085, -fwd, -0.925 + dz)
        tube(shin, ank, 0.040, 0.030, 'white'); tube((ank[0], ank[1] + 0.075, ank[2] + 0.036), ank, 0.040, 0.034, 'boot')
        toe = (ank[0] + sd * 0.022, ank[1] - 0.115, ank[2] - 0.015); tube((ank[0], ank[1] + 0.02, ank[2] - 0.012), toe, 0.036, 0.029, 'boot'); b.lathe([(0.001, -0.029), (0.02, -0.022), (0.029, 0), (0.02, 0.022), (0.001, 0.029)], 'boot', at=toe, n=16)
    obj(b.mesh('alice'), mw, 'alice')
    return mw


def hand(mw, side, curl=0.25, spread=0.2, scale=0.72):
    """capsule hand, fingers along +Z, palm facing -Y. side: +1 left"""
    mb = bpy.data.metaballs.new('mb'); mb.resolution = 0.004; mb.render_resolution = 0.004; mb.threshold = 0.06
    ob = bpy.data.objects.new('mb%d' % rng.randrange(10 ** 6), mb); sc.collection.objects.link(ob)
    def cap(p0, p1, r0, r1):
        n = max(2, int((Vector(p1) - Vector(p0)).length / 0.006))
        for i in range(n + 1):
            t = i / n; e = mb.elements.new(); e.co = Vector(p0).lerp(Vector(p1), t); e.radius = (r0 + (r1 - r0) * t) * 1.45; e.stiffness = 2
    for x in (-0.026, -0.009, 0.009, 0.026): cap((x * 0.7, 0, 0.0), (x, 0, 0.082), 0.015, 0.011)
    L = [(-0.03, 0.036, 0.023, 0.018), (-0.0105, 0.043, 0.028, 0.02), (0.0105, 0.04, 0.026, 0.02), (0.029, 0.031, 0.019, 0.017)]
    for i, (x, a, b_, c) in enumerate(L):
        d = Vector((math.sin((i - 1.5) * spread * 0.55), 0, 1)).normalized(); p = Vector((x, 0, 0.084)); an = 0; r0 = 0.0092 if i < 3 else 0.0078
        for ln, cu in ((a, curl * 0.7), (b_, curl), (c, curl * 0.8)):
            an += cu; q = p + ln * (Matrix.Rotation(an, 3, 'X') @ d); cap(p, q, r0, r0 * 0.92); p = q; r0 *= 0.92
    th = Vector((-0.032, -0.006, 0.022)); q = th + Vector((-0.030, -0.012, 0.030)); cap((-0.012, 0, 0.008), th, 0.015, 0.0125); cap(th, q, 0.0115, 0.0100); cap(q, q + Vector((-0.012, -0.010, 0.026)), 0.0100, 0.0085)
    ob.matrix_world = mw @ Matrix.Diagonal((scale * side, scale, scale, 1))
    mb.materials.append(M['skin'])
    # sleeve
    s = MB(); s.lathe([(0.023, -0.012), (0.027, -0.02), (0.025, -0.040), (0.034, -0.055), (0.037, -0.12), (0.040, -0.25), (0.046, -0.42)], 'dress', n=40)
    s.lathe([(0.024, -0.008), (0.030, -0.004), (0.028, -0.022)], 'white', n=40)
    obj(s.mesh('sleeve'), mw @ Matrix.Diagonal((scale * 1.25, scale * 1.25, scale * 1.15, 1)), 'sleeve')


def basis(zd, yd, p):
    zd = Vector(zd).normalized(); yd = Vector(yd); yd = (yd - zd * yd.dot(zd)).normalized(); xd = yd.cross(zd)
    return Matrix(((xd.x, yd.x, zd.x, p[0]), (xd.y, yd.y, zd.y, p[1]), (xd.z, yd.z, zd.z, p[2]), (0, 0, 0, 1)))


# ---------------------------------------------------------------- mouth and landing
def mouth():
    r = random.Random(5); b = MB()
    for i in range(1900):
        a = r.uniform(0, 6.283); rr = 0.60 + abs(r.gauss(0, 0.16)); h = r.uniform(0.05, 0.17); lean = r.uniform(0.2, 1.1); w = r.uniform(0.002, 0.004)
        p = Vector((rr * math.cos(a), rr * math.sin(a), 0.03)); inn = Vector((-math.cos(a), -math.sin(a), 0)); t = Vector((-inn.y, inn.x, 0)); pts = []
        for j in range(5):
            q = j / 4; pts.append(p + Vector((0, 0, h * q)) + inn * h * lean * q * q)
        vs = []
        for j, q in enumerate(pts): ww = w * (1 - j / 4.3); vs += [q - t * ww, q + t * ww]
        b.add(vs, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(4)], 'grass')
    for i in range(26):
        a = r.uniform(0, 6.283); rr = 0.60 + r.uniform(0, 0.10); h = r.uniform(0.1, 0.19); inn = Vector((-math.cos(a), -math.sin(a), 0)); p = Vector((rr * math.cos(a), rr * math.sin(a), 0.02)); top = p + Vector((0, 0, h)) + inn * h * 0.7
        t = Vector((-inn.y, inn.x, 0)); b.add([p - t * .0012, p + t * .0012, top + t * .001, top - t * .001], [(0, 1, 2, 3)], 'grass')
        nrm = (Vector((0, 0, 1)) + inn * 0.7).normalized(); q = nrm.to_track_quat('Z', 'Y').to_matrix()
        for k in range(14):
            an = k * 6.283 / 14; d = q @ Vector((math.cos(an), math.sin(an), 0.15)); e = q @ Vector((-math.sin(an), math.cos(an), 0)); c = top
            b.add([c + d * .004 - e * .0015, c + d * .004 + e * .0015, c + d * .017 + e * .0022, c + d * .017 - e * .0022], [(0, 1, 2, 3)], 'petal')
        b.lathe([(0.001, 0.003), (0.004, 0.001), (0.0045, -0.001)], 'brass', at=top, n=8)
    obj(b.mesh('rim'), Matrix.Identity(4), 'rim')
    for i in range(46):
        a = r.uniform(0, 6.283); z = -r.uniform(0.15, 7.5); cu = bpy.data.curves.new('root', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r.uniform(0.004, 0.022) * (1 if z < -0.8 else 0.6); cu.bevel_resolution = 3
        s = cu.splines.new('NURBS'); n = 9; s.points.add(n - 1); an = a; zz = z
        for j in range(n):
            Rz = radius(zz) - 0.06 * math.sin(j * 1.1) - 0.02; s.points[j].co = (math.cos(an) * Rz, math.sin(an) * Rz, zz, 1); s.points[j].radius = 1 - 0.75 * j / n; an += r.uniform(-0.16, 0.22); zz -= r.uniform(0.02, 0.22)
        s.use_endpoint_u = True; cu.materials.append(M['root']); o = bpy.data.objects.new('root', cu); sc.collection.objects.link(o)


def leaf_mesh(r):
    b = MB(); L_, w = r.uniform(0.06, 0.11), r.uniform(0.02, 0.035); vs = []; fs = []; cu = r.uniform(-7, 9); tw = r.uniform(-0.6, 0.6)
    for j in range(8):
        t = j / 7; ww = w * math.sin(math.pi * min(1, t * 0.93 + 0.05)) ** 0.8 * (1 + 0.12 * (j % 2))
        for k in (-1, -0.5, 0, 0.5, 1):
            x = k * ww; y = (t - 0.5) * L_; vs.append((x, y, cu * y * y * 0.5 + abs(k) * 0.012 * math.cos(tw * 4) + tw * x * y * 6))
    for j in range(7):
        for k in range(4): a = j * 5 + k; fs.append((a, a + 1, a + 6, a + 5))
    b.add(vs, fs, 'leaf', (1, 1, 1), True); return b.mesh('leaf')


def landing():
    r = random.Random(9); LF = [leaf_mesh(r) for _ in range(12)]
    b = MB(); b.box(-3, 3, -3, 20, ZF - 0.1, ZF, 'stone')
    # passage: arch of ribs, hall, doors
    for j in range(20):
        y = 1.6 + j * 0.95; wd = 0.86 if y < 5 else 1.5; hh = 1.95 if y < 5 else 2.3
        pts = [(-wd, 0), (-wd, hh * 0.62), (-wd * 0.72, hh * 0.86), (0, hh), (wd * 0.72, hh * 0.86), (wd, hh * 0.62), (wd, 0)]
        for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
            d = Vector((x1 - x0, 0, z1 - z0)); nrm = Vector((d.z, 0, -d.x)).normalized() * 0.10
            v = [Vector((x0, y, z0)), Vector((x1, y, z1)), Vector((x1, y + 0.16, z1)), Vector((x0, y + 0.16, z0))]; v2 = [p - nrm for p in v]
            q = [p + Vector((0, 0, ZF)) for p in v + v2]; b.add(q, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7)], 'oak')
            vv = [Vector((x0, y, z0)) - nrm * .9, Vector((x1, y, z1)) - nrm * .9, Vector((x1, y + 0.96, z1)) - nrm * .9, Vector((x0, y + 0.96, z0)) - nrm * .9]; b.add([p + Vector((0, 0, ZF)) for p in vv], [(0, 1, 2, 3)], 'stone')
    for j in range(7):
        for s in (-1, 1): y = 6 + j * 1.9; x = s * 1.56; b.box(min(x, x - s * .05), max(x, x - s * .05), y, y + 0.8, ZF, ZF + r.uniform(1.2, 1.85), 'mahog')
    obj(b.mesh('hall'), Matrix.Identity(4), 'hall')
    for i in range(5200):
        a = r.uniform(0, 6.283); q = abs(r.gauss(0, 0.62)); zq = 0.52 * math.exp(-(q / 0.75) ** 2) + r.uniform(0, 0.03)
        obj(r.choice(LF), Matrix.Translation((q * math.cos(a), q * math.sin(a), ZF + zq)) @ Euler((r.gauss(0, 0.5), r.gauss(0, 0.5), r.uniform(0, 6.28))).to_matrix().to_4x4() @ Matrix.Scale(r.uniform(0.8, 1.35), 4), 'lf')
    for i in range(70):
        a = r.uniform(0, 6.283); q = abs(r.gauss(0, 0.6)); s = MB(); L_ = r.uniform(0.2, 0.7); s.lathe([(0.003, -L_ / 2), (0.007, 0), (0.004, L_ / 2)], 'root', n=8)
        obj(s.mesh('stick'), Matrix.Translation((q * math.cos(a), q * math.sin(a), ZF + 0.52 * math.exp(-(q / 0.75) ** 2) + 0.03)) @ Euler((math.pi / 2 + r.gauss(0, 0.2), r.gauss(0, 0.2), r.uniform(0, 6.28))).to_matrix().to_4x4(), 'stick')
    for j in range(8):
        y = 3.2 + j * 1.8; lamp((0, y, ZF + (1.35 if y < 5 else 1.6)), e=7); s = MB(); s.box(-0.003, 0.003, -0.003, 0.003, 0, 0.45, 'ink'); obj(s.mesh('rod'), Matrix.Translation((0, y, ZF + (1.35 if y < 5 else 1.6) + 0.40)), 'rod')
    lamp((-0.42, 0.75, ZF + 0.33), (0.25, 0.3, 0), 6)
    mb = MB(); mb.lathe([(0.001, 0), (0.021, 0.001), (0.024, 0.004), (0.024, 0.009), (0.021, 0.011)], 'brass', n=40); mb.lathe([(0.0005, 0.0105), (0.0205, 0.0105)], 'dial', n=40, sm=False)
    obj(mb.mesh('watch'), Matrix.Translation((0.10, 0.62, ZF + 0.36)) @ Euler((0.75, 0.15, 0.3)).to_matrix().to_4x4(), 'watch')


# ---------------------------------------------------------------- build
build_well(); mouth(); landing()
r = random.Random(21)
STATIC = set(o.name for o in sc.collection.objects)
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']
sky = wd.node_tree.nodes.new('ShaderNodeRGB'); bg.inputs[0].default_value = (0.42, 0.62, 1.0, 1); bg.inputs[1].default_value = 3.5
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 9; sun.angle = 0.01; so = bpy.data.objects.new('sun', sun); so.rotation_euler = (math.radians(33), math.radians(8), 0); sc.collection.objects.link(so); STATIC.add('sun')
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co; STATIC.add('cam')
cam.lens = 27; cam.clip_start = 0.02; cam.clip_end = 200; cam.dof.use_dof = True; cam.dof.aperture_fstop = 2.8

sc.render.engine = 'CYCLES'; cy = sc.cycles
if os.environ.get('CUDA_VISIBLE_DEVICES'):
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    cy.device = 'GPU'; cy.denoising_use_gpu = True
cy.samples = SPP; cy.adaptive_threshold = 0.03; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transparent_max_bounces = 12; cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 3
sc.render.use_persistent_data = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.use_white_balance = True
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print(e)
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.image_settings.file_format = 'PNG'


def camera_at(t):
    i = min(tl.N, tl.frame(t)); eye = Vector((0.0, 0.0, Z[i]))
    if OPT == 'C' and False: eye.x = 0.3
    # yaw 0 looks along +Y
    q = Matrix.Rotation(math.radians(-Y[i]), 4, 'Z') @ Matrix.Rotation(math.radians(90 + P[i]), 4, 'X') @ Matrix.Rotation(math.radians(R[i]), 4, 'Z')
    return eye, q, -Y[i]


for t in TIMES:
    for o in list(sc.collection.objects):
        if o.name not in STATIC: bpy.data.objects.remove(o)
    eye, q, yaw = camera_at(t); zone = eye.z
    # drift off the axis, towards what she looks at in the narrow parts
    fw = (q @ Vector((0, 0, -1))); flat = Vector((fw.x, fw.y, 0)); flat = flat.normalized() if flat.length > 0.1 else Vector((0, 1, 0))
    if 5.5 < t < 12: eye += flat * 0.45
    co.matrix_world = Matrix.Translation(eye) @ q
    foc = 2.0; e2w = Matrix.Translation(eye)
    yy = Matrix.Rotation(math.radians(yaw), 4, 'Z')
    A = lambda x, y, z: eye + yy @ Vector((x, y, z))   # x right, y ahead, z up in her body frame
    bg.inputs[1].default_value = 3.5 if t < 5 else 0.0; sun.energy = 9 if t < 5 else 0
    cy.film_exposure = 1.0
    if t < 5:
        cy.film_exposure = 0.55 if t < 3 else 1.1; foc = 0.55
        for sd in (1, -1):   # +1 right side of frame
            m = Matrix.Translation(eye) @ q @ basis((-sd * 0.30, 0.42, -0.80), (0, 0.75, 0.6), (sd * 0.150, -0.075 + 0.02 * sd, -0.36))
            hand(m, -sd, 0.16, 0.55)
        for k in range(16):
            p = eye + q @ Vector((r.uniform(-0.6, 0.6), r.uniform(-0.35, 0.35), -r.uniform(0.6, 1.6))); b = MB(); s = r.uniform(0.004, 0.02); b.lathe([(0.001, -s), (s * .8, -s * .5), (s, 0), (s * .7, s * .6), (0.001, s)], 'soil', n=7, sm=False); obj(b.mesh('clod'), Matrix.Translation(p) @ Euler((r.random() * 6, r.random() * 6, 0)).to_matrix().to_4x4(), 'clod')
        lamp(Vector((0.9, 0.5, -6.6)), e=6)
    elif t < 12.4:
        foc = 0.55 if 7 < t < 11 else 1.0
        lamp(A(-0.62, 0.42, -0.22 + 0.05), (0.12, -0.10, 0), 9); lamp(A(0.9, 0.25, -1.3), (0.1, 0.1, 0), 9); lamp(A(-0.5, -0.4, 1.0), (0.1, 0.1, 0), 7); lamp(A(0.2, 0.4, -3.0), (0, 0, 0), 9)
        if 6.8 < t < 11.3:
            jm = Matrix.Translation(eye + q @ Vector((0.065, -0.055, -0.40))) @ yy @ Matrix.Rotation(-0.42, 4, 'X') @ Matrix.Rotation(0.12, 4, 'Y')
            j = MB(); j.lathe([(0.001, 0), (0.039, 0), (0.041, 0.004), (0.041, 0.082), (0.037, 0.090), (0.041, 0.096), (0.041, 0.105), (0.035, 0.105), (0.035, 0.008), (0.001, 0.007)], 'pot', (0.60, 0.56, 0.48), 48)
            obj(j.mesh('jar'), jm, 'jar')
            for i_, (txt, zz, sz) in enumerate((('ORANGE', 0.054, 0.0165), ('MARMALADE', 0.036, 0.0118))):
                cu = bpy.data.curves.new('tx', 'FONT'); cu.body = txt; cu.size = sz; cu.align_x = 'CENTER'; to = bpy.data.objects.new('tx', cu); sc.collection.objects.link(to); cu.materials.append(M['ink'])
                bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(to.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(to)
                for v in me.vertices:
                    a = v.co.x / 0.0414; v.co = Vector((0.0414 * math.sin(a), -0.0414 * math.cos(a), v.co.y + zz))
                obj(me, jm, 'tx')
            hand(jm @ basis((-0.42, 0.82, 0.34), (1, 0, 0), (0.066, -0.052, 0.040)), -1, 0.62, 0.12)
    elif t < 22.5:
        bw = alice(eye, yaw, 8 if t < 16.8 else 40)
        if t < 16.8:
            for sd in (1, -1):
                hand(bw @ basis((-sd * 0.30 * -1 * 0 + sd * 0.10, -0.85, -0.45), (0, 0.45, -0.85), (sd * 0.265, -0.27, -0.375 - 0.02 * sd)) , sd, 0.32, 0.45)
        foc = 1.0 if t < 16.8 else 6
        rad = radius(eye.z)
        near = [(-0.62, 0.15, -0.42), (0.72, 0.55, -0.95), (-0.95, 1.15, -1.9), (0.35, 1.25, -2.4)]
        for x, y, z in near: lamp(A(x, y, z), (r.uniform(-.3, .3), r.uniform(-.3, .3), 0), 10)
        for k in range(70):
            a = r.uniform(0, 6.283); q_ = math.sqrt(r.random()) * 0.82; z = eye.z - r.uniform(2.0, 34) if k > 12 else eye.z + r.uniform(0, 5)
            rr = radius(z) * q_;
            if z < -55: continue
            lamp(Vector((rr * math.cos(a), rr * math.sin(a), z)), (r.uniform(-.4, .4), r.uniform(-.4, .4), 0), 34 if radius(z) > 3 else 12)
    elif t < 29.4:
        foc = 1.2
        lamp(A(-0.55, 0.62, -0.05), (0.15, 0.1, 0), 9); lamp(A(0.75, 0.3, 0.55), (0.1, -0.1, 0), 9); lamp(A(0.4, 0.4, -1.5), (0, 0.1, 0), 9); lamp(A(-0.6, -0.5, -0.4), (0, 0, 0), 8)
    elif t < 33.6:
        foc = 0.8
        lamp(A(-0.34, 0.75, -0.13), (0.7, 0.5, 0), 26, ball=True); lamp(A(0.62, 1.05, 0.16), (-0.5, 1.4, 0), 26, ball=True); lamp(A(0.2, 1.3, -0.75), (2.4, 0.4, 0), 26, ball=True); lamp(A(-1.0, 1.0, 0.75), (0.4, 0.4, 0), 9); lamp(A(0.55, 0.9, -0.95), (0.3, 0.4, 0), 6)
        gm = bpy.data.materials.get('tea')
        if not gm:
            gm = bpy.data.materials.new('tea'); gm.use_nodes = True; pb = gm.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = (0.85, 0.35, 0.06, 1); pb.inputs['Transmission Weight'].default_value = 1; pb.inputs['Roughness'].default_value = 0; pb.inputs['IOR'].default_value = 1.33
        for k in range(9):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r.choice([0.012, 0.02, 0.034, 0.008]), location=A(r.uniform(-0.3, 0.45), r.uniform(0.55, 0.9), r.uniform(-0.25, 0.25))); o = bpy.context.object; o.scale = (1, r.uniform(0.85, 1.1), r.uniform(0.8, 1.05)); o.data.materials.append(gm); bpy.ops.object.shade_smooth()
        for k in range(16):
            m = Matrix.Translation(A(r.uniform(-0.8, 0.8), r.uniform(0.7, 1.4), r.uniform(-0.5, 0.5))) @ Euler((r.random() * 6, r.random() * 6, r.random() * 6)).to_matrix().to_4x4()
            if k % 3 == 0: obj(m_books(0.045, 0.2, random.Random(k + 40)), m, 'bk')
            else:
                b = MB(); vs = []; cu = r.uniform(4, 10)
                for j in range(9):
                    for i_ in range(2): y = (j / 8 - 0.5) * 0.2; vs.append(((i_ - .5) * 0.13, y, cu * y * y))
                b.add(vs, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(8)], 'paper', (1, 1, 1), True); obj(b.mesh('pg'), m, 'pg')
        for s in (1, -1):
            m = Matrix.Translation(eye + q @ Vector((-s * 0.17, -0.14 + 0.03 * s, -0.36))) @ q @ Matrix.Rotation(math.radians(-62), 4, 'X') @ Matrix.Rotation(s * 0.25, 4, 'Y') @ Matrix.Rotation(math.pi * 0, 4, 'Z'); hand(m, -s, 0.42, 0.25)
        cy.film_exposure = 1.9
    else:
        foc = 1.1; co.matrix_world = Matrix.Translation(Vector((0.0, -0.25, ZF + 0.95))) @ q
    cam.dof.focus_distance = foc
    sc.view_settings.white_balance_temperature = 6500 if t < 3 else 4700
    if t > 5: cy.film_exposure *= 1.6
    f = f'{OUT}/{OPT}_{t:05.2f}.png'; sc.render.filepath = os.path.abspath(f)
    bpy.ops.render.render(write_still=True); print('WROTE', f, flush=True)
