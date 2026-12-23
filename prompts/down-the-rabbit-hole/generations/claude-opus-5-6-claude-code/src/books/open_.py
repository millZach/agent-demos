"""Open books adrift with fanned leaves, and loose curled sheets. Centre of mass at the origin."""
import math, os
import numpy as np
import bpy
from geo import *
IX = {}


def mats(MT):
    for s in 'AB':
        if not os.path.exists(T + 'pages%s_c.png' % s): continue
        k = N('BK_pages' + s); c = k.img(T + 'pages%s_c.png' % s); a = k.attr(); col = k.mix(c.outputs[0], a.outputs['Color'], 1., 'MULTIPLY'); col = k.scale(col, .92); n = k.bump(k.noise(70., 3.), .0008, .25)
        # thin paper lets a little lamplight through
        m = k.set(color=col, rough=.88, spec=.2, normal=n); tl = k.n('BsdfTranslucent'); k.l(k.mix(col, (1., .80, .55, 1), 1., 'MULTIPLY'), tl.inputs[0]); mx = k.n('MixShader'); mx.inputs[0].default_value = .22; k.l(k.b.outputs[0], mx.inputs[1]); k.l(tl.outputs[0], mx.inputs[2]); k.l(mx.outputs[0], k.out.inputs[0]); IX[s] = len(MT); MT.append(m)


def cell(c, u, v):
    """u left to right, v foot to head on the printed page"""
    x, y = c % 6, c // 6; u, v = .008 + .984 * u, .006 + .988 * v; return np.stack([(x + u) * 682 / 4096, 1 - (y + 1 - v) * 1024 / 4096], -1)


def leaf(g, prof, H, recto, verso, mat, rng, tone=1., torn=0., skew=0.):
    """prof: (n,2) curve in x-z from gutter to fore-edge. Page stands along y. recto = cell on the +normal side"""
    n = len(prof); m = 7; v = np.linspace(0, 1, m); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]); s = s / s[-1]; t = np.gradient(prof, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; nn = np.stack([-t[:, 1], t[:, 0]], -1)
    P = np.zeros((m, n, 3)); w = (v[:, None] - .5) * 2; wav = .0016 * np.sin(s * 5 + rng.random() * 6)[None] * np.sin(w * 2.2 + rng.random() * 6) * s[None]; P[..., 0] = prof[None, :, 0] + nn[None, :, 0] * (wav + skew * w * s[None] ** 1.5); P[..., 2] = prof[None, :, 1] + nn[None, :, 1] * (wav + skew * w * s[None] ** 1.5); P[..., 1] = (v[:, None] - .5) * H * (1 - .004 * rng.random())
    if torn: P[..., 0] -= (torn * np.exp(-((v[:, None] - rng.random()) / .15) ** 2) * (s[None] > .97)) * t[None, :, 0]
    S = np.broadcast_to(s[None], (m, n)); V = np.broadcast_to(v[:, None], (m, n)); col = np.ones((m, n, 4)) * tone; col[..., :3] *= (1 - .30 * np.exp(-S / .05))[..., None]; col[..., 3] = 0; e = .00006; N3 = np.stack([np.broadcast_to(nn[None, :, 0], (m, n)), np.zeros((m, n)), np.broadcast_to(nn[None, :, 1], (m, n))], -1)
    g.grid(P + N3 * e, cell(recto, S, V), mat, col); g.grid(P - N3 * e, cell(verso, 1 - S, V), mat, col, flip=True)


def opened(G, i, spec, MT):
    """A book lying open: boards in the x-y plane, spine along y, pages up (+z), head toward +y"""
    rng = np.random.default_rng(300 + i); g = Geo(); D = [d for d in DES if d['kind'] == spec['kind'] and d['cls'] == 'S' and d['w'] > 24]; D = D[int(rng.integers(len(D)))]; W, H, th = spec['w'], spec['h'], spec['th']; aL, aR = [math.radians(q) for q in spec['boards']]; fl = spec['split']; tb = .0026; ct = np.append(np.clip(lin(D['color']) / .6, 0, 1), 0.); cc = cover_cell(D, rng)
    hs = th * .5      # half width of the back
    # spine, seen from behind when the book turns: a shallow curve below the leaves
    a = np.linspace(-1, 1, 11); m = 15; vv = np.linspace(0, 1, m); X_ = a * hs; Zs = -.0035 - .0045 * (1 - a ** 2); P = np.stack([np.broadcast_to(X_[None], (m, 11)), np.broadcast_to((vv[:, None] - .5) * (H + .005), (m, 11)), np.broadcast_to(Zs[None], (m, 11))], -1).copy()
    for z in D['bands']: P[..., 2] -= .0017 * np.exp(-((vv[:, None] - z / D['h']) / .035) ** 2) * (1 - a ** 8)
    U = (D['x'] + (a * .5 + .5) * D['w'] * 4) / SHEET; V = 1 - (D['y'] + (1 - vv.clip(.004, .996)) * D['h'] * 4) / SHEET; UV = np.stack(np.broadcast_arrays(U[None], V[:, None]), -1); g.grid(P, UV, D['sheet'], (1, 1, 1, 0), flip=True); Q = P.copy(); Q[..., 2] += .0012; Q[..., 0] *= (hs + .002) / hs; g.grid(Q[::2, ::2], np.zeros((8, 6, 2)), PAPER, np.append(np.clip(lin(D['color']) * .75, .012, 1), 0))      # leather lining, carried over the joints
    for sg, an in ((-1, aL), (1, aR)):      # boards, hinged at the edge of the back
        L = W + .004; b = .0006; ring = np.array([(0, 0), (L - b, 0), (L, b), (L, tb - b), (L - b, tb), (0, tb)]); lv = np.array([-.5, -.5 + b / H, 0, .5 - b / H, .5]); q = np.zeros((5, 7, 3)); rg = np.vstack([ring, ring[:1]]); warp = .004 * rng.normal()
        for j, y in enumerate(lv):
            ins = b if abs(y) == .5 else 0; z = rg[:, 1].clip(ins, tb - ins) - .0035 - tb + warp * (rg[:, 0] / L) ** 2; q[j] = np.stack([rg[:, 0], np.full(7, y * (H + .006)), z], -1)
        c, s = math.cos(an), math.sin(an); x = q[..., 0] * c - q[..., 2] * s; z = q[..., 0] * s + q[..., 2] * c; Pb = np.stack([sg * (hs + x), q[..., 1], z], -1); u = np.broadcast_to((rg[:, 0] / L)[None], (5, 7)); UVb = cover_uv(cc, u, np.broadcast_to((lv[:, None] + .5), (5, 7))); g.grid(Pb, UVb, COVER, ct, flip=sg < 0); g.cap(Pb[0, :6], UVb[0, :6], COVER, ct, flip=sg > 0); g.cap(Pb[-1, :6], UVb[-1, :6], COVER, ct, flip=sg < 0)
        ins = np.array([(.003, tb + .0002), (L * .5, tb + .0002), (L - .004, tb + .0002)]); xx = ins[:, 0] * c - (ins[:, 1] - .0035 - tb) * s; zz = ins[:, 0] * s + (ins[:, 1] - .0035 - tb) * c + warp * (ins[:, 0] / L) ** 2; yy = np.array([-.5, 0, .5]) * (H - .004); Pp = np.stack([np.broadcast_to(sg * (hs + xx)[None], (3, 3)), np.broadcast_to(yy[:, None], (3, 3)), np.broadcast_to(zz[None], (3, 3))], -1); g.grid(Pp, cell(19, *np.meshgrid([.02, .5, .98], [.02, .5, .98])), IX['A'], (.94, .92, .88, 0), flip=sg < 0)
    # two swelling blocks of leaves
    n = 15
    def curve(sg, base, ang, L, rise, tip=0.):
        """from the gutter: rises over the rounded back, then runs out along the board"""
        t = np.linspace(0, 1, n); a0 = math.radians(88); an = ang + (a0 - ang) * np.exp(-t * L / max(rise, .002)) + tip * t ** 2; d = np.stack([np.cos(an), np.sin(an)], -1); p = np.vstack([[0, 0], np.cumsum((d[1:] + d[:-1]) / 2 * L / (n - 1), axis=0)]); p[:, 0] = p[:, 0] * sg; return p + base
    cells = spec['cells']; blocks = []
    for sg, an, f, pg in ((-1, aL, fl, cells[0]), (1, aR, 1 - fl, cells[1])):
        T_ = th * f; bx = sg * hs * .15; top = curve(sg, np.array([bx * .3, -.001]), an + .01, W, T_ * .95 + .0015); bot = np.stack([sg * (hs * .75 + np.linspace(0, W - .003, n) * math.cos(an)), -.0032 + np.linspace(0, W - .003, n) * math.sin(an)], -1); bot[0] = (bx * .3, -.003); off = np.array([-math.sin(an) * sg, math.cos(an)]); lay = np.linspace(0, 1, 5)
        S = np.linspace(0, 1, n); strip = 1; y = (H - .006) / 2
        for ed in (-1, 1):      # head and tail of the block show the leaf edges
            B = np.zeros((5, n, 3));
            for j, q in enumerate(lay): pxy = bot * (1 - q) + top * q; B[j] = np.stack([pxy[:, 0], np.full(n, ed * y), pxy[:, 1]], -1)
            UVe = np.stack([np.broadcast_to((strip + .08 + lay[:, None] * min(.8, T_ / .06)) / 8, (5, n)), np.broadcast_to(.05 + S[None] * W / .31, (5, n))], -1); g.grid(B, UVe, EDGES, (.95, .93, .9, 0), flip=(ed * sg > 0))
        fe = np.stack([np.stack([np.full(3, (bot[-1] * (1 - q) + top[-1] * q)[0]), np.linspace(-y, y, 3), np.full(3, (bot[-1] * (1 - q) + top[-1] * q)[1])], -1) for q in lay]); g.grid(fe, np.stack([np.broadcast_to((strip + .1 + lay[:, None] * min(.8, T_ / .06)) / 8, (5, 3)), np.broadcast_to(np.linspace(.05, .6, 3)[None], (5, 3))], -1), EDGES, (.95, .93, .9, 0), flip=sg < 0)
        v = np.linspace(0, 1, 7); Pt = np.stack([np.broadcast_to(top[None, :, 0], (7, n)), np.broadcast_to((v[:, None] - .5) * 2 * y, (7, n)), np.broadcast_to(top[None, :, 1], (7, n))], -1).copy(); Pt[..., 2] += .0006 * np.sin(v[:, None] * 5 + i) * S[None]; ss_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(top, axis=0).T))]); ss_ /= ss_[-1]; SS_ = np.broadcast_to(ss_[None], (7, n)); uv = cell(pg, SS_ if sg > 0 else 1 - SS_, np.broadcast_to(v[:, None], (7, n))); col = np.ones((7, n, 4)); col[..., :3] *= (1 - .45 * np.exp(-ss_ / .045))[None, :, None]; col[..., 3] = 0; g.grid(Pt, uv, IX['A'], col, flip=sg < 0)
    # leaves lifted off, fanned between the two halves
    k = spec['fan']; AL, AR = math.pi - aL, aR; loose = np.sort(rng.beta(*spec['ab'], k)); prs = spec['pairs']
    for j, q in enumerate(loose):
        an = AR + .13 + (AL - AR - .26) * q + rng.normal() * .015; bend = rng.normal() * .30 + .75 * (q - .5) * -1 * spec.get('droop', 1.); t = np.linspace(0, 1, n); A = math.pi / 2 + (an - math.pi / 2) * (1 - np.exp(-t * 7)) + bend * t ** 1.6; d = np.stack([np.cos(A), np.sin(A)], -1); L = W * rng.uniform(.975, 1.0); p = np.vstack([[0, 0], np.cumsum((d[1:] + d[:-1]) / 2 * L / (n - 1), axis=0)]) + np.array([(.5 - q) * hs * .35, .0 + th * .12]); rc, vc = prs[j % len(prs)]
        leaf(g, p, (H - .006) * rng.uniform(.992, 1), rc, vc, IX['A'], rng, rng.uniform(.90, 1.02), .004 if rng.random() < .3 else 0, rng.normal() * .006)
    lo, hi = g.bounds(); vol = np.array([0, 0, .25 * hi[2] * .5]); g.xform(0, rot('x', math.pi / 2 - .0) @ tr(-(lo[0] + hi[0]) / 2 * .5, 0, -vol[2]))      # pages face -Y, head up
    nme = 'BK_open_%02d' % i; G['asset'](nme, [G['obj'](nme, g.mesh(nme, MT, 50))], 'floating', 'open book, pages to -Y, head up, %d loose leaves; origin at centre of mass; ' % k + spec['note'])


def sheet(G, i, front, back, w, h, MT):
    rng = np.random.default_rng(60 + i); g = Geo(); n, m = 11, 9; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m)); a, b = (u - .5) * w, (v - .5) * h; th = rng.uniform(-.6, .6) + (0 if i % 2 else 1.3); r = [.055, .09, .045, .12, .07, .038, .10, .06][i - 1]; s = a * math.cos(th) + b * math.sin(th); q = -a * math.sin(th) + b * math.cos(th)
    k = 1 / r * (.30 + .70 * np.abs(s) / (abs(s).max())); f = np.sign(s) * (np.abs(s) / r * .6 + .4 * (s / r) ** 2 * r / abs(s).max()); f = np.clip(f, -2.6, 2.6)
    # roll the sheet about an axis lying across it: a developable curl plus a slight ripple and a turned corner
    ss_ = np.linspace(s.min(), s.max(), 200); K = 1 / r * (.25 + .75 * np.abs(ss_ / abs(ss_).max()) ** 1.3) * np.where(ss_ > 0, 1, [.5, -.7, .8, .2, -.5, .9, -.9, .4][i - 1]); A = np.cumsum(K) * (ss_[1] - ss_[0]); A -= np.interp(0, ss_, A); X_, Z_ = np.cumsum(np.cos(A)) * (ss_[1] - ss_[0]), np.cumsum(np.sin(A)) * (ss_[1] - ss_[0]); X_ -= np.interp(0, ss_, X_); Z_ -= np.interp(0, ss_, Z_)
    xs, zs = np.interp(s, ss_, X_), np.interp(s, ss_, Z_); P = np.stack([xs * math.cos(th) - q * math.sin(th), zs + .0016 * np.sin(q * 60 + i) * (1 + s / abs(s).max()), xs * math.sin(th) + q * math.cos(th)], -1); P -= P.reshape(-1, 3).mean(0); gx, gy = np.gradient(P, axis=1), np.gradient(P, axis=0); nn = np.cross(gx, gy); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); e = .00007
    g.grid(P + nn * e, cell(front, u, v), IX['B'], (1, 1, 1, 0)); g.grid(P - nn * e, cell(back, 1 - u, v), IX['B'], (.98, .97, .95, 0), flip=True)
    nme = 'BK_page_%02d' % i; G['asset'](nme, [G['obj'](nme, g.mesh(nme, MT, 60))], 'floating', 'loose sheet, front to -Y; origin at centre of mass')


def build(G, go):
    MT = G['MT']; mats(MT)
    if 'A' in IX:
        ch = [(2, 1), (4, 3), (6, 5), (8, 7), (20, 9), (22, 21)]; sp = [
            dict(kind='calf', w=.112, h=.172, th=.026, boards=(9, 6), split=.16, cells=(19, 0), pairs=ch, fan=7, ab=(7, 1.3), note='the 1865 first chapter, opened at its beginning'),
            dict(kind='half', w=.118, h=.180, th=.034, boards=(4, 14), split=.55, cells=(10, 12), pairs=[(17, 18), (12, 16), (11, 19)], fan=9, ab=(1.3, 6), note='natural history, plate of a hare'),
            dict(kind='morocco', w=.105, h=.165, th=.022, boards=(18, 22), split=.5, cells=(1, 2), pairs=ch, fan=14, ab=(.45, .45), droop=.6, note='first chapter, pages 2 and 3'),
            dict(kind='sheep', w=.100, h=.158, th=.030, boards=(28, 3), split=.40, cells=(14, 13), pairs=[(15, 14), (13, 12), (15, 14)], fan=6, ab=(1.2, 7), note='arithmetic: logarithms and the multiplication table'),
            dict(kind='cloth', w=.122, h=.186, th=.028, boards=(-6, -10), split=.62, cells=(16, 17), pairs=[(17, 18), (3, 16), (5, 4), (7, 6)], fan=20, ab=(1.1, 1.1), droop=1.5, note='botanical plate; leaves standing in a fan')]
        for i, s in enumerate(sp): go('BK_open_%02d' % (i + 1), opened, G, i + 1, s, MT)
    if 'B' in IX:
        for i, (f, b, w, h) in enumerate([(0, 1, .112, .168), (8, 9, .115, .178), (2, 3, .112, .168), (14, 15, .125, .188), (16, 17, .120, .180), (10, 11, .105, .160), (4, 5, .112, .168), (20, 21, .128, .192)]): go('BK_page_%02d' % (i + 1), sheet, G, i + 1, f, b, w, h, MT)
