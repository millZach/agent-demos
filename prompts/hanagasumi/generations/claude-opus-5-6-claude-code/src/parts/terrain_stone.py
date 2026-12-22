"""Built stone: terrace walls, castle hill and moat walls, canal, stairs, streets, landing, field stones."""
import math
from kit import *
from terrain_lib import *
import terrain_map as T, terrain_mat as MT
R0, RW, RN, Z0, DZ = L.R0, L.RW, L.RN, L.Z0, L.DZ
COARSE = (1, 1, 1.2, 1.9)      # stones grow a little with distance, where one stone is only a few points wide
DETAIL = [(15, 20, (1, 1, .93, 0, .5)), (48, 12, (1, 1, .9, .8)), (105, 8, (1, 1, .86)), (1e9, 7, (1, 1))]      # up to this distance: points round a stone, rings across it
def lv(d): return next(i for i, q in enumerate(DETAIL) if d < q[0])
def level_ok(k, a, back=2.6):
    """True where terrace k really reaches its outer wall at polar angle a (the temple hill and the rim eat some of it)."""
    r = R0 + RW * (k + 1) - back; a = np.asarray(a, float); off = canal_off(a, r); w = L.river_width(r) / 2 + 1.2; a2 = np.where(np.abs(off) < w, L.river_angle(r) + np.degrees(w / r) * np.where(off < 0, -1, 1), a); x, y = L.from_polar(r, a2); z = T.ground(x, y); return (L.in_town(a) > .93) & (L.edge(*L.from_polar(r + back, a)) > 5) & (np.abs(z + (.35 if back < 7 and back > 1.7 else 0) - (Z0 - DZ * k)) < .7)
def in_stair(a, r, pad=0.0): return np.any([np.abs(L.adiff(a, s)) * math.pi / 180 * r < w / 2 + pad for s, w in L.STAIRS], axis=0)
def canal_off(a, r): return L.adiff(a, L.river_angle(r)) * math.pi / 180 * r
def merge(W, name, items, mat, gapm=None, backing=None):
    """items: (V, Q, T, A) pieces already in world place, in one mesh."""
    g = Pile()
    for it in items: g.add(*it)
    V, F, A = g.get(); return put(W, name, V, F, [mat], W.shot in ('canal', 'free'), A)
class Blocks:
    """Loose blocks gathered up and placed in one go as copies."""
    def __init__(s, W, name, mat, protos): s.W, s.name, s.mat, s.protos, s.P, s.S, s.R = W, name, mat, protos, [], [], []
    def add(s, pos, scale, rot): s.P.append(np.atleast_2d(pos)); n = len(s.P[-1]); s.S.append(np.broadcast_to(np.asarray(scale, float), (n, 3))); s.R.append(np.broadcast_to(np.asarray(rot, float), (n, 3)))
    def done(s, seed=1):
        if not s.P: return
        P, S, R = np.vstack(s.P), np.vstack(s.S), np.vstack(s.R); rg = np.random.default_rng(seed); n = len(P); pr = [put(s.W, f'{s.name}{i}', *g[:1], list(g[1:3]), [s.mat], True, g[3], proto=True) for i, g in enumerate(s.protos)]; s.W.instances(s.name, pr, P, S, R + rg.normal(0, .006, (n, 3)), rg.integers(0, len(pr), n), rg.random(n))

def ring_walls(W, wall, gapm, cap, quoin):
    H, B = 7.3, 4.0; NP = 12; ins = lambda v: .95 * (1 - (1 - np.clip(v / H, 0, 1)) ** 1.25); at = [[], [], [], []]; S = [fitted(100 + i, NP * B, H, .74, .56, wrap=True, small=.22, grow=.32, jit=.42) for i in range(2)]
    for k in range(RN):
        rf = R0 + RW * (k + 1) + .05; z = Z0 - DZ * k; da = math.degrees(B / rf); a0 = float(L.river_angle(rf)); hw = float(L.river_width(rf)) / 2 + .15; h = math.degrees(hw / rf); n = int(170 / da); n1 = int(110 / da); A = np.r_[a0 + h + da * (np.arange(n) + .5), a0 - h - da * (np.arange(n1) + .5)]; J = np.r_[np.arange(n) % NP, (-1 - np.arange(n1)) % NP]; ok = level_ok(k, A); A, J = A[ok], J[ok]; x, y = L.from_polar(rf, A); d = near(W, np.c_[x, y, np.full(len(x), z - 3)])
        for x_, y_, a_, j, dd in zip(x, y, A, J, d): at[lv(dd)].append((x_, y_, z, math.radians(a_ + 90), j + NP * (k % 2)))
        low = T.ground(*L.from_polar(rf + .6, A)) < z - H + .5; xl, yl = L.from_polar(rf + .90, A)
        for x_, y_, a_, j, dd in zip(xl[low], yl[low], A[low], J[low], d[low]): at[lv(dd)].append((x_, y_, z - H + .05, math.radians(a_ + 90), (j + 5) % NP + NP * (k % 2)))      # a footing course where the shore is lower
        n = int(200 * math.pi / 180 * rf / 1.3); a = np.linspace(a0 - 100, a0 + 160, int(260 * math.pi / 180 * rf / 1.3)); rc = R0 + RW * (k + 1) - 1.27; a = a[level_ok(k, a) & (np.abs(canal_off(a, rc)) > hw + .5) & ~in_stair(a, rc, .15)]; x, y = L.from_polar(rc, a); cap.add(np.c_[x, y, np.full(len(x), z + .085)], (1.3, 1, 1), np.c_[np.zeros((len(x), 2)), np.radians(a + 90)])
        for sd in (-1, 1):      # long corner stones where the canal breaks through
            for i in range(15): v = i * .48; r = rf - ins(v) - .32; aa = float(L.river_angle(r)) + sd * math.degrees((hw + .36) / r); q = L.from_polar(r, aa); cap2 = quoin; cap2.add((q[0], q[1], z - H + .47 + v + .02), (1.25 if i % 2 else .8, .85 if i % 2 else 1.3, 1), (0, 0, math.radians(aa + 90)))
        s = fitted(300 + k, 2 * hw + 2.4, 6.12, .62, .5, small=.08); V, Q, F, A_ = carve(s, M=20 if near(W, [[*L.from_polar(rf, a0), z]])[0] < 40 else 9); u = V[:, 0] - hw - 1.2; r = rf - ins(V[:, 1]) + V[:, 2] - .3 * ss(hw - .1, hw + .1, np.abs(u)); aa = np.radians(a0) + u / rf; wall[1].append((np.c_[L.C[0] + r * np.cos(aa), L.C[1] + r * np.sin(aa), z - H + V[:, 1]], Q, F, A_)); m = int(2 * hw / 1.1); u = ((np.arange(m) + .5) / m - .5) * 2 * hw; aa = a0 + np.degrees(u / rf); q = L.from_polar(rf - .95 - .28, aa); cap.add(np.c_[q[0], q[1], np.full(m, z - 1.13)], (2 * hw / m, 1.15, 1.0), np.c_[np.zeros((m, 2)), np.radians(aa + 90)])      # masonry behind the corner stones, and the sill the water pours over
    for q in range(4):
        if not at[q]: continue
        E = np.array(at[q]); pr = []; used, E[:, 4] = np.unique(E[:, 4].astype(int), return_inverse=True)      # only the panels that are really placed
        for i_s, s in enumerate(S):
            for j in range(NP):
                if i_s * NP + j not in used: continue
                p = s.pick((s.c[:, 0] >= j * B) & (s.c[:, 0] < (j + 1) * B)); V, Q, F, A_ = carve(p, M=DETAIL[q][1], rings=DETAIL[q][2]); v = np.linspace(-.2, H - .02, 6); bx = np.array([(u, ins(t) + .17, t - H) for t in v for u in (-B / 2 - .5, B / 2 + .5)]); n = len(V); V = np.r_[np.c_[V[:, 0] - (j + .5) * B, ins(V[:, 1]) - V[:, 2], V[:, 1] - H], bx]; F2 = sheet(2, 6) + n; pr.append(put(W, f'panel{q}_{len(pr):02d}', V, [Q, F, F2], [wall[0], gapm], q == 0, dict(tint=np.r_[A_['tint'], np.zeros(12)], edge=np.r_[A_['edge'], np.ones(12)]), np.r_[np.zeros(len(Q) + len(F)), np.ones(len(F2))].astype(int), proto=True))
        W.instances(f'walls{q}', pr, E[:, :3], 1.0, E[:, 3], E[:, 4].astype(int), np.random.default_rng(q).random(len(E)))
def hill_walls(W, mat, gapm, cap):
    """The castle hill in three great battered walls, and the outer wall of the moat."""
    ph = np.linspace(0, 2 * np.pi, 2881); sqn = (np.abs(np.cos(ph)) ** 6 + np.abs(np.sin(ph)) ** 6) ** (1 / 6); light = near(W, [[*L.C, 70]])[0] > 140 or not seen(W, [[*L.C, 74]], 45)[0]; g = Pile(); b = Pile()
    for i, (top, foot, zt, zb) in enumerate(((23.95, 26.55, 92.0, 77.9), (36.95, 39.55, 78.0, 64.9), (50.0, 51.05, 65.0, 49.6), (0, 0, 52.0, 49.6))):
        H = zt - zb
        if i < 3: rf, rt = foot / sqn, top / sqn; sg = 1
        else: rf = np.minimum(58.75 / sqn, T.MOAT_R - .3); rt = np.minimum(59.15 / sqn, T.MOAT_R + .1); sg = -1
        P = np.c_[np.cos(ph) * rf, np.sin(ph) * rf]; ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; U = ln[-1]; s = fitted(400 + i, U, H, (1.02 if i < 3 else .7) * (1.5 if light else 1), (.76 if i < 3 else .55) * (1.5 if light else 1), wrap=True, small=.12, grow=.30 if i < 3 else 0, jit=.3)
        if i == 3: am = np.degrees(np.interp(s.c[:, 0], ln, ph)); s = s.pick(np.abs(L.adiff(am, L.river_angle(62.0))) * math.pi / 180 * 62 > 2.75)
        def place(u, v, w): a = np.interp(u % U, ln, ph); t = 1 - (1 - np.clip(v / H, 0, 1)) ** 1.8; r = np.interp(a, ph, rf) + (np.interp(a, ph, rt) - np.interp(a, ph, rf)) * t + sg * w; return np.c_[L.C[0] + r * np.cos(a), L.C[1] + r * np.sin(a), zb + v]
        cp = place(s.c[:, 0], s.c[:, 1], np.zeros(len(s.c))); away = cp[:, :2] - L.C; away = away / np.linalg.norm(away, axis=1)[:, None] * sg; face = np.zeros(len(cp), bool)
        turned = facing(W, cp, np.c_[away, np.zeros(len(cp))], .12); face = turned.copy()      # stones that never face the camera are left to the solid backing
        face &= near(W, cp) < 80; face &= seen(W, cp, 1.0)      # walls that turn their back to the camera stay simple
        for part, lt in ((face, light), (turned & ~face, True)):
            if part.any(): V, Q, F, A = carve(s.pick(part), gap=.025, M=7 if lt else 9, rings=(1, 1) if lt else (1, 1, .9), bulge=.03, rough=.035, step=.05, tilt=.05, edge=.05); g.add(place(V[:, 0], V[:, 1], V[:, 2]), Q, F, A)
        uu, vv = np.meshgrid(np.linspace(0, U, 400, endpoint=False), np.linspace(-.3, H - .05, 8)); q = place(uu.ravel(), vv.ravel(), np.full(uu.size, -.2)); b.add(q, sheet(400, 8, True), np.zeros((0, 3)), dict(edge=np.zeros(len(q))))
        n = int(U / 1.35); u = (np.arange(n) + .5) * U / n; a = np.interp(u, ln, ph); k = np.ones(n, bool) if i < 3 else np.abs(L.adiff(np.degrees(a), L.river_angle(62.0))) * math.pi / 180 * 62 > 3.2; rc = np.interp(a, ph, rt) - sg * .55; x, y = L.C[0] + rc * np.cos(a), L.C[1] + rc * np.sin(a); tx, ty = np.gradient(x), np.gradient(y); yaw = np.arctan2(ty, tx) + (0 if sg > 0 else math.pi); cap.add(np.c_[x, y, np.full(n, zt + .12)][k], (1.36, 1.35, 1.2), np.c_[np.zeros((n, 2)), yaw][k])
    V, F, A = g.get(); put(W, 'hill_walls', V, F, [mat], False, A); V, F, A = b.get(); put(W, 'hill_backs', V, F, [gapm], True)
def canal(W, wall, gapm, cap, quoin):
    seg = [(59.4, R0 - .6, 52.0, 48.0)] + [(R0 + RW * k - (.75 if k else .6), R0 + RW * (k + 1) - .75, Z0 - DZ * k, Z0 - DZ * k - 1.95) for k in range(RN)] + [(R0 + RW * RN - .75, T.HEAD_R, T.BANK_Z, 11.0)]; backs = Pile()
    for i, (ra, rb, zt, zb) in enumerate(seg):
        U, H = rb - ra, zt - zb
        for sd in (-1, 1):
            def at(u, w): r = ra + u; a = np.radians(L.river_angle(r)) + sd * (L.river_width(r) / 2 + .04 + w) / r; return L.C[0] + r * np.cos(a), L.C[1] + r * np.sin(a)
            u = np.linspace(0, U, 9); m = near(W, np.c_[(*at(u, 0), np.full(9, zt))]).min(); q = lv(m); s = fitted(500 + i * 2 + (sd > 0), U, H, .62 * COARSE[q], .46 * COARSE[q], small=.1, grow=.1); V, Q, F, A = carve(s, M=DETAIL[q][1], rings=DETAIL[q][2]); x, y = at(V[:, 0], .13 * (V[:, 1] / H) - V[:, 2]); wall[1].append((np.c_[x, y, zb + V[:, 1]], Q, F, A))
            uu, vv = np.meshgrid(np.linspace(0, U, 9), [zb - .4, zt - .03]); x, y = at(uu.ravel(), .28); backs.add(np.c_[x, y, vv.ravel()], sheet(9, 2), np.zeros((0, 3)), dict(edge=np.zeros(18)))
            n = max(int(U / 1.05), 1); u = (np.arange(n) + .5) * U / n; x, y = at(u, .40); x2, y2 = at(u + .1, .40); yaw = np.arctan2(y2 - y, x2 - x); cap.add(np.c_[x, y, np.full(n, zt + .06)], (U / n * 1.0, .96, .8), np.c_[np.zeros((n, 2)), yaw])
    V, F, _ = backs.get(); put(W, 'canal_backs', V, F, [gapm], False)
    a = float(L.river_angle(T.HEAD_R)); hw = float(L.river_width(T.HEAD_R)) / 2; o = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); t = np.array([-o[1], o[0]]); c = np.array(L.from_polar(T.HEAD_R, a)); q = lv(near(W, [[*c, 10]])[0])      # the headwall where the canal falls into the lake
    for j, (u0, u1, zt) in enumerate(((-hw - 3.4, -hw, T.BANK_Z), (-hw, hw, 11.15), (hw, hw + 3.4, T.BANK_Z))):
        s = fitted(560 + j, u1 - u0, zt - 6.4, .8, .6, small=.1, grow=.25); V, Q, F, A = carve(s, M=DETAIL[q][1], rings=DETAIL[q][2]); h = .5 * (1 - V[:, 1] / 6.6); p = c + t * (u0 + V[:, :1]) + o * (h + V[:, 2])[:, None]; wall[1].append((np.c_[p, 6.4 + V[:, 1]], Q, F, A)); p = np.array([(*(c + t * uu - o * .1), zz) for zz in (6, zt - .04) for uu in (u0, u1)]); put(W, f'head_back{j}', p, sheet(2, 2), [gapm], False)
        if j != 1:
            for i in range(3): p = c + t * (u0 + (i + .5) * 3.4 / 3) - o * .25; cap.add((*p, zt + .1), (1.13, .9, 1), (0, 0, math.atan2(t[1], t[0])))
    for sd in (-1, 1):
        for i in range(13): p = c + t * sd * (hw + .42) - o * .28; quoin.add((*p, 6.9 + i * .485), (1.1 if i % 2 else .75, .8 if i % 2 else 1.2, 1.03), (0, 0, math.atan2(t[1], t[0])))
def flights():
    """Every stair of the town: angle, clear width, radius of its top edge, top level, foot level, number of steps, tread."""
    out = []
    for s, w in L.STAIRS:
        for k in range(RN):
            if not level_ok(k, np.array([s]))[0]: continue
            z = Z0 - DZ * k; rt = R0 + RW * (k + 1) - .95; f = 9.2 if (k == RN - 1 and s == L.GRAND_STAIR) else float(T.ground(*L.from_polar(rt + (10.0 if k < RN - 1 else 5.5), s))[0]); n = int(round((z - f) / .178))
            if n > 3: out.append((s, w, rt, z, f, n, .345 if w > 5 else .325))
    return out
def stairs(W, wall, step, cap):
    pale = MT.stone(W, 'gate_step', .16, 1.12, [(0, '99958a'), (.3, 'b5b0a2'), (.6, 'c6c0b0'), (1, 'a8a295')], .4, .05, .6, -.4); gst = Blocks(W, 'gate_steps', pale, [slab(80 + i, 1.0, .4, .2, .032, 11, 6, .009) for i in range(6)]); side = Blocks(W, 'gate_sides', pale, [slab(90 + i, 1.0, .95, .2, .045, 12, 7, .014) for i in range(5)])
    for s, w, rt, z, f, n, tr in flights():
        o = np.array([math.cos(math.radians(s)), math.sin(math.radians(s))]); t = np.array([-o[1], o[0]]); c = L.C + o * rt; h = (z - f) / n; cw = 8.5 if w > 5 else 3.05; yaw = math.atan2(t[1], t[0]); rg = np.random.default_rng(int(abs(s) * 10 + z)); mm = 7 if w > 5 else 3; mm = mm if near(W, [[*(c + o * tr * n / 2), z]])[0] < 120 else (3 if w > 5 else 1); i = np.arange(0, n + 1)
        for a in i:
            e = np.r_[0, np.cumsum(rg.uniform(.75, 1.3, mm))]; e = (e / e[-1] - .5) * cw; m = (e[1:] + e[:-1]) / 2; p = c + o * (tr * (a - .5) + .02) + t * m[:, None]; step.add(np.c_[p, z - h * a + rg.normal(0, .004, mm) + .004], np.c_[np.diff(e) - .012, np.full(mm, 1.0), np.full(mm, 1.0)], (0, 0, yaw))
        run, rise = tr * n, z - f + .15; ner = lv(near(W, [[*(c + o * run / 2), z - rise / 2]])[0]); e = np.linspace(0, 1, 5)[:, None]; ner = ner if seen(W, np.vstack([np.c_[c + o * run * e + t * q * cw / 2, z - rise * e] for q in (-1, 1)]), 4).any() else 3; L_ = math.hypot(run, rise)
        s_ = fitted(700 + int(rise * 10), run, rise, .55 * COARSE[ner], .42 * COARSE[ner], small=.1); s_ = s_.cut((rise / L_, run / L_), rise * run / L_ - .03); V, Q, F, A = carve(s_, M=DETAIL[ner][1], rings=DETAIL[ner][2], deep=.22)
        for sd in (-1, 1):
            p = c + o * V[:, :1] + t * (sd * (cw / 2 + .42 + V[:, 2]))[:, None]; wall[1].append((np.c_[p, f - .15 + V[:, 1]], Q, F, A)); m = max(int(L_ / 1.15), 1); u = (np.arange(m) + .5) / m; p = c + o * (u * run)[:, None] + t * sd * (cw / 2 + .24); cap.add(np.c_[p, z - u * (rise - .15) + .36], (L_ / m, .60, 1.7), np.c_[np.zeros(m), np.full(m, math.atan2(rise, run)), np.full(m, math.atan2(o[1], o[0]))]); p = c + o * (run + .12) + t * sd * (cw / 2 + .24); cap.add((*p, f + .62), (.62, .72, 4.4), (0, 0, yaw)); p = c - o * .5 + t * sd * (cw / 2 + .24); cap.add((*p, z + .55), (.62, .72, 3.2), (0, 0, yaw))
    P = L.TORII_PATH; ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, 1, 4000); z = 11.5 + (L.TEMPLE_Z - 11.5) * L.ss(.12, .98, u); st = [0]; zl = z[0]
    for j in range(1, len(u)):      # the hill stair under the red gates: a new step for every 17 cm of climb, or every 60 cm where it is flat
        if z[j] - zl > .168 or (u[j] - u[st[-1]]) * ln[-1] > .62: st.append(j); zl = z[j]
    u, z = u[st] * ln[-1], z[st]; x, y = np.interp(u, ln, P[:, 0]), np.interp(u, ln, P[:, 1]); dx, dy = np.gradient(np.convolve(np.r_[[x[0]] * 6, x, [x[-1]] * 6], np.ones(13) / 13, 'valid')), np.gradient(np.convolve(np.r_[[y[0]] * 6, y, [y[-1]] * 6], np.ones(13) / 13, 'valid')); yaw = np.arctan2(dy, dx); dp = np.r_[np.diff(u), .4]; rg = np.random.default_rng(77)
    for m in range(3): e = (m - 1) * 1.06 + rg.normal(0, .03, len(x)); gst.add(np.c_[x - np.sin(yaw) * e + np.cos(yaw) * .2, y + np.cos(yaw) * e + np.sin(yaw) * .2, z + rg.normal(0, .008, len(x)) + .02], np.c_[np.full(len(x), 1.05), np.clip(dp + .16, .36, .72) / .4, np.full(len(x), 1.5)], np.c_[np.zeros((len(x), 2)), yaw - math.pi / 2])
    k = np.arange(0, len(x), 2)
    q = np.searchsorted(u, np.arange(.16, .97, 7.5 / ln[-1]) * ln[-1])      # every 7.5 m a broad stone reaches out past the gate posts on both sides and rests on the rib
    for sd in (-1, 1): side.add(np.c_[x - sd * np.sin(yaw) * 2.42, y + sd * np.cos(yaw) * 2.42, z + .10][q], (1.35, 1.25, 7.0), np.c_[np.zeros((len(q), 2)), yaw[q] - math.pi / 2])
    for sd in (-1, 1): side.add(np.c_[x - sd * np.sin(yaw) * 1.72, y + sd * np.cos(yaw) * 1.72, z + .10][k], (.95, .28, 1.4), np.c_[np.zeros(len(k)), -np.arctan2(np.gradient(z), np.gradient(u))[k], yaw[k]])
    gst.done(); side.done()
    s = math.radians(L.GRAND_STAIR); o = np.array([math.cos(s), math.sin(s)]); t = np.array([-o[1], o[0]])      # stone landing and steps down into the lake
    for r in np.arange(198.2, 201.2, .82):
        e = np.arange(-6, 5.2, 1.22) + rg.uniform(-.2, .2) + .6; step.add(np.c_[L.C + o * r + t * e[:, None], 9.2 + rg.normal(0, .008, len(e))], (1.2, .81 / .4, 1.6), (0, 0, s + math.pi / 2))
    for i in range(1, 13): e = np.arange(-6, 5.2, 1.22) + rg.uniform(-.3, .3) + .6; step.add(np.c_[L.C + o * (201.2 + .33 * i) + t * e[:, None], 9.2 - .165 * i + rg.normal(0, .006, len(e))], (1.2, 1.15, 1.2), (0, 0, s + math.pi / 2))
def streets(W, slabm, gapm, far, drain, kerb):
    """Paved terrace streets: small setts, a run of big worn slabs in the middle, a drain along the houses."""
    A0, A1 = T.STREET0, T.STREET1; slabs = Pile(); beds = Pile(); fars = Pile(); wets = Pile(); bands = ((10.98, 12.25, .36, .25, .22), (12.25, 13.95, .98, .565, .3), (13.95, 15.33, .36, .25, .22))
    for k in range(RN):
        z = Z0 - DZ * k; rm = R0 + RW * k + 13; step = 6.0; a = np.arange(-215, 40, math.degrees(step / rm)); m = a + math.degrees(step / 2 / rm); ok = level_ok(k, m, 6) & level_ok(k, m, 3)
        for a0 in a[ok]:
            u = np.linspace(0, step, 5); off = canal_off(a0 + np.degrees(u / rm), rm); hw = float(L.river_width(rm)) / 2 + .55; lo, hi = 0.0, step
            if np.abs(off).min() < hw + .1 or off[0] * off[-1] < 0:
                if off[0] < 0: hi = np.interp(-hw, off, u)
                else: lo = np.interp(hw, off, u)
                if hi - lo < .4 or (off[0] < 0 and off[0] > -hw) or (off[0] > 0 and off[-1] < hw): continue
            c = L.from_polar(rm, a0 + math.degrees(step / 2 / rm)); d = float(near(W, [[*c, z]])[0]); see = bool(seen(W, [[*c, z]], 6)[0]); pt = lambda uu, v, w: np.c_[(*L.from_polar(R0 + RW * k + v, a0 + np.degrees(uu / rm)), np.broadcast_to(z + np.asarray(w, float), np.shape(uu)))]
            def quad(pile, v0, v1, w0, w1, nu=5): uu, vv = np.meshgrid(np.linspace(lo, hi, nu), [0, 1]); q = pt(uu.ravel(), v0 + (v1 - v0) * vv.ravel(), w0 + (w1 - w0) * vv.ravel()); pile.add(q, sheet(nu, 2), np.zeros((0, 3)), dict(uvm=np.c_[uu.ravel() + a0 * math.pi / 180 * rm, v0 + (v1 - v0) * vv.ravel(), np.zeros(q.shape[0])]))
            if d < 52 and see:
                q = 0 if d < 14 else 1 if d < 34 else 2; M, R = ((20, (1, 1, .9, 0, .5)), (10, (1, 1, .85, 0)), (6, (1, 1)))[q]
                for b, (v0, v1, su, sv, vr) in enumerate(bands):
                    s = coursed(int(1000 * k + (a0 + 400) * 13 + b * 7), hi - lo, v1 - v0, su, sv, vary=vr); V, Q, F, A = carve(s, gap=.016 if b != 1 else .02, M=M, rings=R, deep=.10, bulge=.002, rough=.005, step=.005, tilt=.012, split=.02, corner=40, edge=.012 if b != 1 else .016); slabs.add(pt(V[:, 0] + lo, V[:, 1] + v0, V[:, 2] - .012), Q, F, A)
                quad(beds, 10.9, 15.45, -.034, -.034); quad(beds, 10.46, 10.80, -.30, -.30)
            else: quad(fars, 10.9, 15.45, -.012, -.012); quad(fars, 10.46, 10.80, -.25, -.25)
            quad(wets, 10.47, 10.79, -.215, -.215)
            n = max(int((hi - lo) / (.95 if d < 110 and see else 2.4)), 1); uu = lo + (np.arange(n) + .5) * (hi - lo) / n; yaw = np.radians(a0 + np.degrees(uu / rm) + 90)
            for v, wd in ((10.36, .24), (10.88, .22)): kerb.add(pt(uu, v, .012), (np.full((n, 3), ((hi - lo) / n, wd / .4, 2.0))), np.c_[np.zeros((n, 2)), yaw])
    for p, nm, m in ((slabs, 'slabs', slabm), (beds, 'street_bed', gapm), (fars, 'street_far', far), (wets, 'drain', MT.paddy(W))):
        if p.V: V, F, A = p.get(); put(W, nm, V, F, [m], nm == 'slabs', A)
def stones(W, mat):
    """Loose field stones: lake shore, foot of the falls, islet, slopes, banks."""
    rg = np.random.default_rng(61); P = []
    x, y = rg.uniform(-150, 125, 60000), rg.uniform(-165, -25, 60000); l = L.lake(x, y); k = (l > -1.6) & (l < 1.7) & (n3(x / 9, y / 9, 0, 95) + .35 * rg.normal(size=len(x)) > .12); r, a = L.polar(x, y); k &= (np.abs(L.adiff(a, L.GRAND_STAIR)) * r * math.pi / 180 > 6.6) | (y < -80); k &= np.min([np.hypot(x - d[0], y - d[1]) for d in L.DOCKS], axis=0) > 2.2; P.append(np.c_[x, y, .16 + .95 * rg.random(len(x)) ** 3.5][k][:3600])
    for i in range(RN + 1):      # at the foot of every fall, to the sides
        r = R0 + RW * (i + 1) + rg.uniform(.6, 2.6, 7) if i < RN else np.full(7, T.HEAD_R) + rg.uniform(.8, 3.2, 7); r = np.where(r > T.HEAD_R + 4, T.HEAD_R, r); hw = L.river_width(r) / 2; o = rg.choice([-1, 1], 7) * hw * rg.uniform(.5, .92, 7); x, y = L.from_polar(r, L.river_angle(r) + np.degrees(o / r)); P.append(np.c_[x, y, rg.uniform(.5, 1.25, 7)])
    r = rg.uniform(70, 198, 260); o = rg.choice([-1, 1], 260) * L.river_width(r) / 2 * rg.uniform(.1, .95, 260); x, y = L.from_polar(r, L.river_angle(r) + np.degrees(o / r)); P.append(np.c_[x, y, rg.uniform(.2, .6, 260)])
    a = rg.uniform(0, 6.28, 120); q = rg.uniform(9.3, 11.8, 120); P.append(np.c_[L.SHRINE_ISLET[0] + q * np.cos(a), L.SHRINE_ISLET[1] + q * np.sin(a), rg.uniform(.6, 2.1, 120)])
    x, y = rg.uniform(-330, 330, 26000), rg.uniform(-260, 270, 26000); ok = L.free(x, y, .5); x, y = x[ok], y[ok]; s = np.abs(T.ground(x + 1, y) - T.ground(x - 1, y)) + np.abs(T.ground(x, y + 1) - T.ground(x, y - 1)); p = (.012 + .30 * L.ss(1.0, 2.4, s)) * (.35 + 1.5 * (n3(x / 13, y / 13, 0, 96) > .1)); p *= T.samp('earth', x, y) < .2; k = rg.random(len(x)) < p; P.append(np.c_[x, y, rg.uniform(.35, 1.3, len(x)) * (1 + 3.4 * L.ss(1.2, 2.6, s) * rg.random(len(x)) ** 2)][k])
    for t in (0, 1):
        Q = L.OUTFALLS[t]; n = 260; u = rg.uniform(0, 1, n); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; x, y = np.interp(u * ln[-1], ln, Q[:, 0]), np.interp(u * ln[-1], ln, Q[:, 1]); e = np.interp(u * ln[-1] + 1, ln, Q[:, 0]) - x, np.interp(u * ln[-1] + 1, ln, Q[:, 1]) - y; o = rg.choice([-1, 1], n) * (L.OUT_W[t] / 2 + rg.uniform(-.8, 1.1, n)); h = np.hypot(*e) + 1e-6; x, y = x - e[1] / h * o, y + e[0] / h * o; k = L.edge(x, y) > -.5; P.append(np.c_[x, y, rg.uniform(.35, 1.5, n)][k])
    x, y = rg.uniform(-345, 345, 90000), rg.uniform(-285, 290, 90000); e = L.edge(x, y); k = (e > -.6) & (e < 7.5) & (n3(x / 8, y / 8, 0, 97) + .3 * rg.normal(size=len(x)) > .02) & (L.outfall(x, y) > 1); x, y = x[k], y[k]; k = seen(W, np.c_[x, y, np.full(len(x), 9.0)], 3); P.append(np.c_[x, y, .3 + 2.1 * rg.random(len(x)) ** 3][k])
    P = np.vstack(P); z = T.ground(P[:, 0], P[:, 1]); q = np.c_[P[:, :2], z]; k = P[:, 2] > np.where(seen(W, q, 3), np.minimum(near(W, q) * .0021, .9), 1.1); P, z = P[k], z[k]; n = len(P); pr = [put(W, f'stone{i}', *(lambda b: (b[0], [b[1]], [mat], True, b[3]))(boulder(i, *((26, 17) if W.shot in ('canal', 'lake', 'picnic', 'free') else (14, 9)))), proto=True) for i in range(12)]; W.instances('stones', pr, np.c_[P[:, :2], z - .06 * P[:, 2]], np.c_[P[:, 2], P[:, 2], P[:, 2] * rg.uniform(.6, 1.1, n)], np.c_[rg.normal(0, .14, (n, 2)), rg.uniform(0, 6.28, n)], rg.integers(0, 12, n), rg.random(n))
def weeds(W):
    """Grass and small ferns growing out of the joints of the walls near the camera."""
    import terrain_ground as TG; rg = np.random.default_rng(33); P, Y = [], []
    for k in range(RN): n = 9000; a = rg.uniform(-205, 25, n); v = 6.0 * rg.random(n) ** .8; r = R0 + RW * (k + 1) + .05 - .95 * (1 - (1 - np.clip((v + 1.3) / 7.3, 0, 1)) ** 1.25); x, y = L.from_polar(r, a); q = level_ok(k, a) & (np.abs(canal_off(a, r)) > L.river_width(r) / 2 + .7) & ~in_stair(a, r, .7); P.append(np.c_[x, y, Z0 - DZ * k - 6 + v][q]); Y.append(np.radians(a)[q])
    n = 3000; r = rg.uniform(60, T.HEAD_R, n); sd = rg.choice([-1, 1], n); a = np.radians(L.river_angle(r)) + sd * (L.river_width(r) / 2 + .02) / r; kk = np.clip(np.floor((r + .7 - R0) / RW), -1, RN); zt = np.where(kk < 0, 52.0, np.where(kk >= RN, T.BANK_Z, Z0 - DZ * kk)); P.append(np.c_[L.C[0] + r * np.cos(a), L.C[1] + r * np.sin(a), zt - .85 * rg.random(n) - .05]); Y.append(a - sd * math.pi / 2)
    P, Y = np.vstack(P), np.concatenate(Y); d = near(W, P); k = (d < 75) & seen(W, P, .5) & (n3(P[:, 0] / 5, P[:, 1] / 5, P[:, 2] / 3, 161) > -.15); P, Y = P[k], Y[k]; N = len(P)
    if N: m = MT.blade(W, 'ledge', [(.2, '305030'), (.45, '4d6e3c'), (.65, '738b49'), (.9, 'a4a862')], .38); pr = [put(W, f'weed{i}', *(lambda q: (q[0], q[1], [m], False, q[2]))(TG.droop(20 + i)), proto=True) for i in range(5)]; W.instances('weeds', pr, P, .16 + .42 * rg.random(N) ** 2, np.c_[rg.normal(0, .2, (N, 2)), Y + rg.normal(0, .5, N)], rg.integers(0, 5, N), rg.random(N))
def pave_far(W):
    def b(n):
        uv = n.attr('uvm', out='Vector'); P = MT.pos(n); w = n('ShaderNodeVectorMath', {0: uv, 1: MT.vmul(n, n('ShaderNodeTexNoise', {'Vector': P, 'Scale': 1.2}).outputs['Color'], (.05, .05, 0))}, operation='ADD').outputs[0]; t = n('ShaderNodeTexBrick', {'Vector': w, 'Color1': (0, 0, 0, 1), 'Color2': (1, 1, 1, 1), 'Mortar': (.5, .5, .5, 1), 'Scale': 1.0, 'Mortar Size': .014, 'Brick Width': .62, 'Row Height': .36}); c = n.ramp(t.outputs[0], [(0, '6f6a61'), (.35, '8d8577'), (.7, '9d9483'), (1, '7b7a75')]); c = n.mix(t.outputs[1], c, srgb('3d3629')); c = MT.mul(n, c, n.math('MULTIPLY_ADD', MT.noise(n, P, .9, 5, .65), 1.1, .45)); c = n.mix(n.math('MULTIPLY', MT.step(n, .56, .7, MT.noise(n, P, .4, 5, .65)), .45), c, srgb('4b5228')); return MT.pbr(n, c, .8, None, .35)
    return W.mat('pave_far', b)
def build(W):
    wallm, gapm = MT.stone(W, 'wall', .5), MT.gap(W); capm = MT.stone(W, 'cap', .42, 1.05); slabm = MT.stone(W, 'slab', .16, 1.0, [(0, '77726a'), (.25, '8b8478'), (.5, '9c9384'), (.75, '827c74'), (1, 'a59c8b')], .35, .12, .7); fieldm = MT.stone(W, 'field', .62, .95)
    wall = (wallm, []); cap = Blocks(W, 'caps', capm, [slab(i, 1.0, .95, .2, .045, 12, 9, .012) for i in range(8)]); quoin = Blocks(W, 'quoins', wallm, [slab(20 + i, 1.0, .8, .46, .06, 12, 10, .022) for i in range(8)]); step = Blocks(W, 'steps', MT.stone(W, 'step', .20, 1.0, [(0, '6f706c'), (.3, '8d8c85'), (.6, '9c9a91'), (1, '7d7d78')], .5, .05, .7, -.5), [slab(40 + i, 1.0, .4, .2, .032, 11, 6, .009) for i in range(10)]); kerb = Blocks(W, 'kerbs', slabm, [slab(60 + i, 1.0, .4, .2, .03, 9, 4, .008) for i in range(5)])
    ring_walls(W, wall, gapm, cap, quoin); hill_walls(W, wallm, gapm, cap); canal(W, wall, gapm, cap, quoin); stairs(W, wall, step, cap); streets(W, slabm, gapm, pave_far(W), gapm, kerb); merge(W, 'masonry', wall[1], wallm)
    for b in (cap, quoin, step, kerb): b.done()
    stones(W, fieldm); weeds(W)
