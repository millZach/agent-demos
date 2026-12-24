"""The things people live with. Every function returns a list of (material, Part) in its own small frame, or adds to a Pile."""
import bpy, math
import numpy as np
from shapes import *
import mats as M


def put(pile, items, m, seed=0):
    g = np.random.default_rng(seed)
    for mat, p in items:
        p = p.move(m); pile.add(mat, p if "id" in p.at else p.put(id=g.random()))


def book(d, h, t, cover, seed=0):
    """spine at x = 0 looking to -x, depth d along +x, height h along y, thickness t along z, middle at 0"""
    pages = M.paper("book pages", None, (.62, .56, .44)); a = np.linspace(-math.pi / 2, math.pi / 2, 9); sp = np.stack([np.stack([-.35 * t * np.cos(a), np.full(9, y), t / 2 * np.sin(a)], 1) for y in np.linspace(-h / 2, h / 2, 5)]); s = shell(sp, .0022); e = np.zeros(len(s.V)); e[np.abs(np.abs(s.V[:, 1]) - h / 2) < 1e-4] = 1; s.put(edge=e)
    return [(cover, rbox(d, h, .0028, .0011, 2).move(move(d / 2, 0, t / 2 - .0012))), (cover, rbox(d, h, .0028, .0011, 2).move(move(d / 2, 0, -t / 2 + .0012))), (cover, s), (pages, rbox(d - .006, h - .008, t - .005, .0012, 2).move(move(d / 2 - .001, 0, 0)))]


def pencil(col, L=.16, r=.0036):
    p = M.paint("pencil %d%d%d" % tuple(int(c * 99) for c in col), col, under=(.42, .28, .17), primer=(.42, .28, .17), chips=.6, rough=.35); w = M.flat("pencil wood", (.46, .32, .20)); lead = M.flat("lead %d%d%d" % tuple(int(c * 99) for c in col), tuple(c * .8 for c in col), .6)
    return [(p, lathe([(0, -L / 2), (r, -L / 2, .8), (r, L / 2 - .02, .3)], 6)), (w, lathe([(r, L / 2 - .02), (r * .30, L / 2 - .004)], 12)), (lead, lathe([(r * .30, L / 2 - .004), (0, L / 2)], 8))]


def mug(body, lid):
    """axis z, bottom at 0"""
    o = soften([(0, 0), (.036, 0), (.040, .004), (.041, .088), (.0415, .092), (.039, .093), (.0385, .088)], 2, .22); q = lathe(np.concatenate([o, ((o[:, 1:] > .088) | (o[:, 1:] < .004)) * .8], 1), 48); h = tube(spline([(.040, 0, .074), (.062, 0, .076), (.071, 0, .055), (.064, 0, .030), (.0405, 0, .018)], 30), .0048, 10, flat=1.5)
    return [(body, q), (body, h), (lid, lathe(np.array([(0, .100, 0), (.030, .100, 0), (.041, .098, .6), (.0428, .094, .8), (.0425, .086, .6)])[::-1], 48)), (lid, rbox(.016, .010, .008, .002, 2).move(move(-.024, 0, .103)))]


def can(mat, r=.034, h=.095):
    z = np.linspace(.004, h - .004, 36); rr = r + .0006 * np.sin(z * 900) * (np.abs(z - h / 2) < h * .28); o = np.stack([np.concatenate([[0, r - .001], rr, [r + .0012, r - .0004, r - .0012, r - .0015]]), np.concatenate([[0, 0], z, [h - .001, h, h - .003, .01]]), np.zeros(len(z) + 6)], 1); return [(mat, lathe(o, 48))]


def sock(main, toe, seed=0, bend=100, L1=.15, L2=.13, w=.036):
    """a loose sock: leg up, heel, foot. Middle about 0"""
    g = np.random.default_rng(seed); n = 70; s = np.linspace(0, 1, n); a = np.radians(np.interp(s, [0, .42, .62, 1], [0, 6, bend - 8, bend])); d = np.stack([np.sin(a), 0 * a, -np.cos(a)], 1) * (L1 + L2) / n; C = np.cumsum(d, 0); C[:, 1] = .012 * np.sin(s * 5 + seed) + .02 * (s - .5) ** 2; C -= C.mean(0); r = np.interp(s, [0, .02, .10, .3, .5, .60, .75, .92, .97, 1], [.95, .98, .86, .92, 1.05, 1.22, .98, .92, .72, .25]) * w; m = 40
    T, N = frames(C, (0, 1, 0)); B = np.cross(T, N); t = np.arange(m) / m * TAU; ph = g.uniform(0, 6, 4); wr = 1 + .05 * np.sin(s * 44 + ph[0])[:, None] * np.cos(t + ph[1]) * np.clip((s - .1) * 8, 0, 1)[:, None] + .04 * np.sin(s * 23 + ph[2])[:, None] * np.sin(2 * t + ph[3]); rib = 1 + .035 * np.sin(t * 20) * np.clip((.13 - s) * 60, 0, 1)[:, None]; P = C[:, None] + (r[:, None] * wr * rib)[..., None] * (.30 * np.cos(t)[None, :, None] * N[:, None] + np.sin(t)[None, :, None] * B[:, None]); L = s * (L1 + L2); u = np.stack(np.meshgrid(L, t / TAU * .2, indexing="ij"), -1); k = [0, int(.10 * n), int(.50 * n), int(.63 * n), int(.86 * n), n - 1]; out = []
    for i in range(5): out.append((toe if i % 2 == 0 else main, grid(P[k[i]:k[i + 1] + 1], wrap=True, uv=u[k[i]:k[i + 1] + 1]).flip()))
    return out


def hairbrush(body, pad, hair):
    """long along x, bristles to +z, middle 0"""
    s = np.linspace(-1, 1, 60); w = np.interp(s, [-1, -.96, -.6, -.15, 0, .15, .6, .92, 1], [.004, .009, .0085, .0075, .012, .026, .030, .024, .004]); h = np.interp(s, [-1, -.95, -.2, .1, .9, 1], [.004, .0085, .008, .0075, .0065, .003]); P = np.stack([s * .115, 0 * s, .004 * np.cos(s * 2)], 1); a = np.arange(24) / 24 * TAU; V = P[:, None] + np.stack([np.zeros((60, 24)), w[:, None] * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8, h[:, None] * np.sin(a)], -1); out = [(body, grid(V, wrap=True).put(edge=.2).flip())]; g = np.random.default_rng(1); b = []
    for i in range(13):
        for j in range(-4, 5):
            x, y = .018 + i * .0064, j * .0052 * (1 - .04 * abs(i - 6));
            if g.random() < .96: q = np.array([x, y, .006]); b.append(tube([q, q + (g.normal(0, .0009), g.normal(0, .0009), .010), q + (g.normal(0, .0025), g.normal(0, .0025), .0175)], [.0006, .0005, .0004], 4))
    return out + [(pad, join(b)), (hair, join([tube(spline(np.array([.055, 0, .016]) + g.normal(0, 1, (7, 3)) * (.026, .016, .005), 40), .00012, 3, False) for _ in range(12)]))]


def rabbit(fur, patch, eye, thread):
    """a worn cloth rabbit, sitting, looks along +y, up z. Height about .26 with ears"""
    B = [((0, 0, .062), (.050, .042, .062), 0), ((0, .008, .146), (.040, .038, .037), 0), ((0, .036, .138), (.022, .020, .018), 0), ((-.026, .040, .020), (.021, .044, .019), 12), ((.028, .038, .018), (.021, .046, .019), -16), ((-.050, .022, .082), (.014, .016, .038), 0), ((.050, .018, .080), (.014, .016, .039), 0), ((0, -.042, .034), (.016, .016, .016), 0)]
    def ball(c, r, z, tilt=0, tx=0):
        a = np.linspace(-math.pi / 2, math.pi / 2, 17); return lathe(np.stack([np.cos(a), np.sin(a)], 1), 24).move(move(*c) @ turn("z", z) @ turn("y", tilt) @ turn("x", tx) @ size(*r))
    def merge(parts, vox):
        p = join(parts); me = bpy.data.meshes.new("t"); me.from_pydata(p.V.tolist(), [], p.Q.tolist()); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = vox; s = o.modifiers.new("s", "SMOOTH"); s.factor = .5; s.iterations = 7; dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg).to_mesh(); V = np.array([v.co[:] for v in e.vertices]); Q = np.array([f.vertices[:] for f in e.polygons if len(f.vertices) == 4]); T = np.array([f.vertices[:] for f in e.polygons if len(f.vertices) == 3]).reshape(-1, 3).astype(int); bpy.data.objects.remove(o); return Part(V, Q, T, UQ=V[Q][..., [0, 2]])
    arms = [ball(c, r, z, (18 if c[0] > 0 else -18) if abs(c[0]) > .045 else 0) for c, r, z in B]; body = merge(arms, .0026); n = np.random.default_rng(4); V = body.V; body.V = V + .0012 * np.stack([np.sin(V[:, 2] * 160 + 3 * np.sin(V[:, 0] * 90)), np.sin(V[:, 0] * 170), np.sin(V[:, 1] * 150)], 1); out = [(fur, body.put(seam=np.exp(-(V[:, 0] / .0012) ** 2) * .9))]
    for k, m, tip in ((-1, fur, (-.034, -.012, .10)), (1, patch, (.060, .026, .062))):
        c = spline([(k * .016, .000, .172), (k * .018 + tip[0] * .35, tip[1] * .3, .172 + tip[2] * .62), (k * .018 + tip[0], tip[1], .172 + tip[2])], 30); s = np.linspace(0, 1, 30); T, N = frames(c, (0, 1, 0)); S = np.cross(T, N); w = .0155 * np.clip(np.sin(np.pi * (.12 + .86 * s)), .02, 1) ** .6; a = np.arange(20) / 20 * TAU; P = c[:, None] + w[:, None, None] * (np.cos(a)[None, :, None] * S[:, None] + .34 * np.sin(a)[None, :, None] * N[:, None]); out.append((m, grid(P, wrap=True, uv=np.stack(np.meshgrid(s * .1, np.arange(20) / 20 * .07, indexing="ij"), -1)).flip()))
    for k in (-1, 1): out.append((eye, lathe(soften([(0, -.001), (.0052, -.001), (.0055, .0008), (.0040, .0022), (0, .0016)], 2, .3), 20).move(aim((k * .0175, .0425, .1545), (k * .42, .9, .15)))))
    out.append((thread, tube(spline([(-.006, .0565, .143), (0, .0575, .1395), (.006, .0565, .143)], 10), .0009, 5))); out.append((thread, tube(spline([(0, .0575, .1395), (0, .0562, .132), (-.006, .054, .1285)], 10), .0007, 5)))
    p = rbox(.030, .034, .0012, .0005, 1, (6, 6, 1)).move(aim((.030, .034, .074), (.62, .75, .1))); out.append((patch, p)); return out


def net(cord, w, h, bulge, gap=.040, r=.0011, seed=0, lump=None):
    """a net over a bulging heap. x, y in the wall, middle 0, z out. lump(x, y) = height of what lies behind"""
    g = np.random.default_rng(seed); H = lambda x, y: bulge * np.clip(1 - np.abs(2 * x / w) ** 3.5, 0, 1) * np.clip(1 - np.abs(2 * y / h) ** 3.5, 0, 1) if lump is None else np.maximum(lump(x, y), .004); out = []; d = (w + h) / 2
    for s in (1, -1):
        for c in np.arange(-d + gap * .6, d, gap):
            t = np.linspace(-d, d, 90); x, y = t, s * t + c * 1.0; k = (np.abs(x) < w / 2) & (np.abs(y) < h / 2)
            if k.sum() > 4: x, y = x[k], y[k]; z = H(x, y); q = .0025 * np.sin(np.pi * (x + s * y) / gap); out.append((cord, tube(np.stack([x + q * .3, y, z + .0012 * s], 1), r, 5, False)))
    e = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]); c = soften(np.concatenate([e, e[:2]]), 3, .10); out.append((cord, tube(np.concatenate([c, np.full((len(c), 1), .008)], 1), .0032, 8, False))); return out


def louver(frame, slat, w, h, n=9):
    out = [(frame, rbox(w + .05, .024, .016, .004).move(move(0, s * (h / 2 + .012), 0))) for s in (-1, 1)] + [(frame, rbox(.024, h, .016, .004).move(move(s * (w / 2 + .012), 0, 0))) for s in (-1, 1)]; g = np.random.default_rng(3)
    for i in range(n): out.append((slat, rbox(w, h / n * 1.05, .0018, .0007, 1).move(move(0, (i + .5) / n * h - h / 2, -.002) @ turn("x", 38 + g.normal(0, 3) + (22 if i == 5 else 0)))))
    return out


def hose(path, r, n=700, pitch=.021):
    """a ribbed cloth air duct over a wire spiral"""
    C = spline(path, n); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); f = np.abs(np.sin(np.pi * L / pitch)); return tube(C, r * (.93 + .09 * (1 - f) ** 2.0), 28, True, seam=np.repeat((1 - f) ** 6, 28) * .7)
