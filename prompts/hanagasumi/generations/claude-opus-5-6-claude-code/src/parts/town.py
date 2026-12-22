"""Every ordinary building of the city, the street furniture, the market and the docks. Helpers: town_kit (meshes, copies, materials), town_protos (small models), town_house (buildings), town_street (streets, docks)."""
import time, gc, ctypes
from town_street import *
import town_village as TV
# the houses of the street shot are picked by hand; everything else by lot
HAND = {131: ('udatsu', 'pottery'), 130: ('inn', None), 129: ('mushiko', None), 128: ('sudare', None), 127: ('cross', 'cloth'), 178: ('mushiko', 'fish'), 177: ('vent', 'tea'), 176: ('mushiko', None), 175: ('shingle', None), 174: ('gable', 'umbrella'), 173: ('deck', None), 172: ('udatsu', None), 219: ('bath', None), 90: ('kura', None), 126: ('gable', None)}
def style(i, w, kind, seed):
    if i in HAND: return HAND[i]
    rg = np.random.default_rng(seed + 5); q = rg.random(); C = [('mushiko', .19), ('sudare', .13), ('gable', .10), ('udatsu', .09), ('cross', .09), ('hip', .07), ('deck', .06), ('vent', .06), ('inn', .05), ('shingle', .05), ('tall', .04), ('kura', .10), ('bath', .03)]
    for n, p in C:
        q -= p
        if q < 0: break
    if (n in ('inn', 'bath', 'udatsu') and w < 8) or (n == 'tall' and w > 9.5): n = 'sudare'
    if n in ('kura', 'bath') and kind == 1: n = 'gable'
    return n, None
class Store: pass
def build(W):
    t0 = time.time(); S = Store(); S.W, S.near, S.far, S.P, S.cloth, S.bulbs, S.buried = W, MB(1, .006), MB(2, 0), Put(W, MAKERS), Cloth(), [], []; H = L.houses(); C = np.c_[H['x'], H['y'], H['z'] + 3.5]; D, V = W.near(C), W.seen(C, 9.0); cnt = {}; u, v = np.meshgrid([-.62, -.3, 0, .3, .62], [-.6, -.3, 0, .3, .6]); u, v = u.ravel()[None] * H['d'][:, None], v.ravel()[None] * H['w'][:, None]; c, s = np.cos(H['yaw'])[:, None], np.sin(H['yaw'])[:, None]; low = (gnd(H['x'][:, None] + c * u - s * v, H['y'][:, None] + s * u + c * v) - H['z'][:, None]).min(1)      # how far the ground falls away under each plot
    for i in range(len(H['x'])):
        lvl = 0 if D[i] < 48 else 1 if D[i] < 135 else 2; lvl = lvl if V[i] or D[i] < 14 else 2; k = int(H['kind'][i]); h = House(S, i, *(float(H[q][i]) for q in ('x', 'y', 'z', 'yaw', 'w', 'd')), k, int(H['seed'][i]), lvl); h.low = float(low[i])
        if float(L.height(H['x'][i], H['y'][i])) - H['z'][i] > 5: S.buried.append(i); continue           # a plot the map puts inside the temple hill
        if k < 2: st, g = style(i, h.w, k, int(H['seed'][i])); townhouse(h, st, g); cnt[st] = cnt.get(st, 0) + 1
        else: TV.village(h, k == 3)
    t1 = time.time(); S.P.frame(0, (0, 0, 0)); street(S); docks(S); TV.yards(S); t2 = time.time(); S.near.obj(W, 'near'); S.far.obj(W, 'far'); S.cloth.done(W); G = S.P.flush()
    if 'swing' in G:                                            # lanterns and signs sway a little
        sw, _, E0 = G['swing']; ph = np.random.default_rng(3).uniform(0, 6.28, (len(E0), 2))
        def sway(fr): t = fr['t']; E = E0.copy(); E[:, 0] += .045 * np.sin(1.75 * t + ph[:, 0]) + .02 * np.sin(2.9 * t + ph[:, 1]); E[:, 1] += .04 * np.sin(1.6 * t + ph[:, 1]) + .02 * math.sin(.55 * t); W.move_instances(sw, rot=E)
        W.tick.append(sway)
    B = np.array(S.bulbs) if S.bulbs else np.zeros((0, 3))      # a real warm lamp inside the nearest open shops
    if len(B):
        o = np.argsort(W.near(B))[:7]
        for j, p in enumerate(B[o]): q = bpy.data.lights.new(f'town_bulb{j}', 'POINT'); q.energy, q.color, q.shadow_soft_size = 75, (1, .60, .29), .14; lo = bpy.data.objects.new(q.name, q); lo.location = p; W.link(lo)
    try: gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)   # hand the build's scratch memory back before rendering starts
    except OSError: pass
    print(f'TOWN {cnt} buried plots {S.buried} stalls {S.stalls}; {S.P.count} copies of {len(S.P.obs)} models ({sum(len(o.data.polygons) for o in S.P.obs if o) / 1e3:.0f}k faces), walls near {S.near.n / 1e3:.0f}k far {S.far.n / 1e3:.0f}k verts, cloth {S.cloth.m.n / 1e3:.0f}k; houses {t1 - t0:.1f}s street {t2 - t1:.1f}s rest {time.time() - t2:.1f}s', flush=True)
