"""A cheap stand-in of the room for working on the air alone: boards, mats, posts, roof, seated dummies, cup, forearms, river, trees, sun."""
import math, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, bmesh, mathutils
import numpy as np
import look
from nodes import material, finish


def mesh(name, v, f, mat, smooth=False):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(int(i) for i in q) for q in f]); m.materials.append(mat)
    if smooth:
        m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o


def lathe(rings, n=24, caps=True):
    """rings: [(centre, radius a, radius b)] in z order"""
    v, f = [], []
    for c, a, b in rings:
        for k in range(n):
            w = 2 * math.pi * k / n; v.append((c[0] + a * math.cos(w), c[1] + b * math.sin(w), c[2]))
    for i in range(len(rings) - 1):
        for k in range(n):
            f.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    if caps:
        f.append(tuple(range(n))[::-1]); f.append(tuple((len(rings) - 1) * n + k for k in range(n)))
    return v, f


def tube(p, r, n=14):
    p = np.asarray(p, float); v, f = [], []
    for i, q in enumerate(p):
        d = p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]; d /= np.linalg.norm(d); a = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a); rr = r[i] if hasattr(r, "__len__") else r
        v += [q + rr * (math.cos(2 * math.pi * k / n) * a + math.sin(2 * math.pi * k / n) * b) for k in range(n)]
    for i in range(len(p) - 1):
        f += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    f += [tuple(range(n)), tuple((len(p) - 1) * n + k for k in range(n))[::-1]]; return v, f


def join(parts):
    v, f = [], []
    for a, b in parts:
        n = len(v); v += list(a); f += [tuple(i + n for i in q) for q in b]
    return v, f


def simple(name, c0, c1, rough=.6, scale=(1, 1, 1), sss=0, island=.25):
    m, g = material(name); p = g.geo("Position") * tuple(scale); n = g.noise(p, 1.0, 5, .6)
    c = g.mix(tuple(c0), tuple(c1), g.step(.3, .7, n)) * (1 - island + 2 * island * g.geo("Random Per Island"))
    s = g.surface("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=rough - .2 * n, Normal=g.bump(n, .002, .6), Subsurface_Weight=sss, Subsurface_Scale=.01); finish(g, s); return m


def build(sun_t=4.0, people=True):
    r = np.random.default_rng(3); S = {}
    wood = simple("stand floor", (.10, .052, .024), (.26, .145, .07), .55, (40, 1.6, 40)); post = simple("stand post", (.09, .05, .028), (.2, .12, .065), .7, (30, 30, 1.5)); thatch = simple("stand thatch", (.07, .05, .025), (.17, .12, .055), .9, (30, 30, 30))
    straw = simple("stand mat", (.35, .25, .11), (.5, .37, .18), .8, (260, 40, 60)); cloth = simple("stand cloth", (.55, .5, .42), (.7, .65, .55), .9, (60, 60, 60)); skin = simple("stand skin", (.4, .2, .11), (.5, .27, .16), .5, (90, 90, 90), .3); dark = simple("stand jungle", (.008, .018, .006), (.03, .05, .015), .9, (.4, .4, .4))
    v, f, w = [], [], .145
    for k in range(int(-7.4 / w), int(7.4 / w) + 1):
        x = k * w; L = math.sqrt(max(0, 7.4 ** 2 - x * x)); y = -L
        while y < L - .05:
            e = min(L, y + r.uniform(2.2, 4.2)); z = r.uniform(-.002, .001); n = len(v); a, b = x + .002, x + w - .002
            v += [(a, y + .002, z), (b, y + .002, z), (b, e - .002, z), (a, e - .002, z), (a, y + .002, -.03), (b, y + .002, -.03), (b, e - .002, -.03), (a, e - .002, -.03)]
            f += [tuple(n + i for i in q) for q in ((0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]; y = e
    S["floor"] = mesh("stand floor", v, f, wood); S["mats"] = []; S["posts"] = []; S["people"] = []; S["cloth"] = []
    for k in range(10):
        a = math.radians(-90 + 36 * k); x, y = 1.85 * math.cos(a), 1.85 + 1.85 * math.sin(a); g = np.linspace(-.5, .5, 60); u, q = np.meshgrid(g, g); z = .012 + .003 * np.sin(u * 190) * np.sin(q * 60)
        vv = np.stack([u, q * .8, z], -1).reshape(-1, 3); ff = [(i * 60 + j, i * 60 + j + 1, i * 60 + j + 61, i * 60 + j + 60) for i in range(59) for j in range(59)]
        o = mesh(f"stand mat {k}", vv, ff, straw, True); o.location = (x, y, 0); o.rotation_euler[2] = a + math.pi / 2; S["mats"].append(o)
        if k and people:
            s = r.uniform(.92, 1.06); body = lathe([((0, 0, z * s), a_, b_) for z, a_, b_ in ((.015, .36, .26), (.08, .42, .30), (.16, .34, .24), (.22, .2, .16), (.35, .165, .115), (.5, .19, .12), (.58, .2, .11), (.63, .12, .08), (.66, .055, .055))], 32)
            o = mesh(f"stand cloth {k}", *body, cloth, True); o.location = (x, y, .01); o.rotation_euler[2] = a + math.pi / 2; S["cloth"].append(o)
            hd = lathe([((0, 0, .66 * s + .27 * h), .088 * q, .1 * q) for h, q in ((0, .55), (.12, .75), (.3, .95), (.5, 1.02), (.7, .98), (.85, .75), (.96, .4), (1, .1))], 28); o = mesh(f"stand head {k}", *hd, skin, True); o.location = (x, y, .01); S["people"].append(o)
    def ring(n, off, rad, top, a0):
        for k in range(n):
            a = math.radians(off + k * 360 / n); x, y = rad * math.cos(a), rad * math.sin(a); zz = np.linspace(-1.2 if rad > 5 else 0, top, 30)
            o = mesh(f"stand post {rad} {k}", *lathe([((x + .012 * math.sin(z * 2 + k), y, z), a0 * (1 + .05 * math.sin(z * 5 + k)), a0) for z in zz], 28), post, True); S["posts"].append(o)
    ring(8, 22.5, 4.4, 5.0, .10); ring(14, 0, 6.8, 3.3, .08)
    raf = [tube([(R * math.cos(a), R * math.sin(a), 8.4 - (R - .75) * 6.2 / 7.45) for R in np.linspace(.75, 8.2, 6)], .055, 10) for a in np.radians(np.arange(28) * 360 / 28)]
    S["rafters"] = mesh("stand rafters", *join(raf), post, True)
    n = 112; v = [(R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n), 8.52 - (R - .75) * 6.2 / 7.45 + (r.uniform(-.05, .03) if R > 8 else 0)) for R in (.75, 3, 5.5, 8.35) for k in range(n)]
    S["roof"] = mesh("stand thatch", v, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(3) for k in range(n)], thatch)
    # cup and forearms
    S["cup"] = mesh("stand cup", *lathe([((0, 0, z), a, a) for z, a in ((-.065, .02), (-.06, .035), (-.03, .052), (0, .056), (.018, .058), (.018, .053), (-.004, .051))], 40, False), post, True); S["cup"].location = (0, .355, .5)
    brew, g = material("stand brew"); finish(g, g.surface("ShaderNodeBsdfPrincipled", Base_Color=(.03, .012, .004), Roughness=.05)); S["brew"] = mesh("stand brew", [(.0525 * math.cos(k * math.pi / 24), .355 + .0525 * math.sin(k * math.pi / 24), .5) for k in range(48)], [tuple(range(48))], brew)
    arms = []
    for s in (-1, 1):
        arms.append(tube([(s * .30, -.02, .50), (s * .24, .12, .47), (s * .15, .27, .47), (s * .095, .33, .475)], [.05, .045, .034, .03], 20))
        for j in range(4):
            z = .505 - j * .02; arms.append(tube([(s * .10, .325, z), (s * .085, .385, z), (s * .05, .415, z), (s * .012, .42, z)], [.012, .0105, .0095, .008], 14))
        arms.append(tube([(s * .095, .315, .49), (s * .07, .305, .515), (s * .045, .31, .518)], [.013, .012, .01], 14))
    S["hands"] = mesh("stand hands", *join(arms), skin, True)
    S["lap"] = mesh("stand lap", *join([tube([(s * .10, -.05, .10), (s * .30, .22, .13), (s * .36, .34, .11), (s * .1, .42, .07)], [.10, .085, .07, .05], 20) for s in (-1, 1)]), cloth, True)
    # outside
    water, g = material("stand river"); n_ = g.noise(g.geo("Position") * (1.0, 3.0, 1.0), .8, 4); finish(g, g.surface("ShaderNodeBsdfPrincipled", Base_Color=(.05, .04, .025), Roughness=.08, Normal=g.bump(n_, .06, .5)))
    mesh("stand river", [(-300, -300, -1.6), (300, -300, -1.6), (300, 300, -1.6), (-300, 300, -1.6)], [(0, 1, 2, 3)], water)
    tr = []; n = 200
    for k in range(n):
        a = math.radians(k * 200 / n - 10); h = 9 + 4 * math.sin(k * .7) * math.sin(k * .23) + r.uniform(0, 3); R = 95; tr += [(R * math.cos(a), R * math.sin(a), -1.6), (R * math.cos(a), R * math.sin(a), h - 1.6)]
    mesh("stand jungle", tr, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n - 1)], dark)
    return S


def V_tex(g):
    from nodes import V
    return V(g, g.new("ShaderNodeTexCoord").outputs["Generated"], "v")
