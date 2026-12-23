"""Build assets/books.blend + books.json.  bl src/books/build.py [out.blend] [--only prefix,prefix]"""
import sys, os, json, math, importlib, traceback
sys.path.insert(0, '/root/work/alice/src/books')
import bpy
import numpy as np
from geo import *
import plan

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FINAL = not argv or argv[0].startswith('--')
OUT = '/root/work/alice/assets/books.blend' if FINAL else argv[0]
only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
bpy.ops.wm.read_factory_settings(use_empty=True)
MT = materials(); INFO = {}


def asset(name, objs, kind, note=''):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); tris = 0; lo = np.full(3, 1e9); hi = -lo
    for o in objs:
        c.objects.link(o); me = o.data; me.calc_loop_triangles(); tris += len(me.loop_triangles); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
        lo = np.minimum(lo, V.min(0)); hi = np.maximum(hi, V.max(0))
    d = hi - lo; INFO[name] = dict(name=name, w=round(float(d[0]), 3), d=round(float(d[1]), 3), h=round(float(d[2]), 3), tris=tris, kind=kind, moving=[], note=note, zmin=round(float(lo[2]), 3), zmax=round(float(hi[2]), 3))


def obj(name, me): return bpy.data.objects.new(name, me)


# ------------------------------------------------------------------ choosing books
class Shelf:
    """hands out whole sets and single books, every design once before any repeats"""
    def __init__(s):
        s.pool = {c: [] for c in 'SML'}; s.rng = np.random.default_rng(7)

    def refill(s, c):
        d = {}
        for D in DES:
            if D['cls'] == c: d.setdefault(D['set'], []).append(D)
        k = list(d.values()); s.rng.shuffle(k); s.pool[c] += k

    def take(s, c, single=False, maxw=9.):
        for t in range(3):
            for i, k in enumerate(s.pool[c]):
                if (not single or len(k) == 1) and sum(thick(D) for D in k) < maxw: return s.pool[c].pop(i)
            s.refill(c)
        return [min(s.pool[c][0], key=thick)]


SH = Shelf()
DR = {'S': (.092, .118), 'M': (.128, .165), 'L': (.185, .235)}


def depth_of(D, r):
    lo, hi = DR[D['cls']]; q = np.random.default_rng(D['set'] * 31 + r); return float(np.clip(D['h'] * MM * q.uniform(.60, .70), lo * .9, hi))


# ------------------------------------------------------------------ rows
BOOK = book; ORDER = {}      # which sets stand side by side, for the colour plan in spines.py


def row(i, W, cls):
    def book(g, D, *a, **k): ORDER.setdefault(i, []).append(D['set']); return BOOK(g, D, *a, segs=9 if i == 23 else 10, **k)      # row 23 is the fullest: keep it under 60k
    rng = np.random.default_rng(1000 + i); g = Geo(); H, dep = plan.H[cls], plan.D[cls]; name = 'BK_row_%02d' % i
    tidy = rng.random(); used = 0.; items = []      # each item: list of designs with a manner
    reserve = 0. if W < .3 else rng.uniform(.02, .06) * W
    low = {'S': 'S', 'M': 'S', 'L': 'M'}[cls]
    if W > .5 and rng.random() < .30:      # a small pile lying among the standing books
        c2 = 'S' if cls != 'L' else 'M'; pile = [SH.take(c2, True)[0] for _ in range(int(rng.integers(2, 5)))]; items.append(('pile', pile)); used += max(D['h'] for D in pile) * MM + .004
    while True:
        left = W - reserve - used
        c = cls if rng.random() < .84 else low
        s = SH.take(c, single=left < .12, maxw=max(left, .012)); s = list(s)
        if len(s) > 4 and rng.random() < .35: s = s[:int(rng.integers(3, len(s)))] if rng.random() < .5 else s[int(rng.integers(1, 3)):]
        if len(s) > 2 and rng.random() < .30: s.pop(int(rng.integers(1, len(s) - 1)))                       # a volume is out
        if len(s) > 3 and rng.random() < .25: k = int(rng.integers(0, len(s) - 1)); s[k], s[k + 1] = s[k + 1], s[k]   # put back in the wrong order
        w = sum(thick(D) + .0006 for D in s)
        if w > left: break
        items.append(('up', s)); used += w
        if W - reserve - used < .014: break
    rng.shuffle(items); left = W - used
    ups = [k for k, it in enumerate(items) if it[0] == 'up']
    # give the free width away: one leaning group, sometimes two, the rest as small gaps
    lean = {}
    if left > .010:
        up = lambda q: 0 <= q < len(items) and items[q][0] == 'up'
        cand = [(q, 'L') for q in ups if up(q - 1) or len(items[q][1]) > 2] + [(q, 'R') for q in ups if up(q + 1)] or [(ups[-1], 'L')]
        k, side = cand[int(rng.integers(len(cand)))]
        if rng.random() < .35 and left > .05:
            c2 = [c for c in cand if abs(c[0] - k) > 1]
            if c2: k2, s2 = c2[int(rng.integers(len(c2)))]; lean[k2] = (s2, left * .4); left *= .6
        lean[k] = (side, left)
    x = -W / 2; tops = []; dust = float(rng.uniform(.45, 1.)); front = -dep / 2 + .004
    for k, (mode, s) in enumerate(items):
        if mode == 'pile':
            z = 0; wm = max(D['h'] for D in s) * MM
            for D in sorted(s, key=lambda D: -D['h']):
                m = g.mark(); T0, B, h = book(g, D, depth_of(D, i), rng, dust * (1 if D is s[-1] else .4), .0)
                # lay on its side, spine still to the front, title reading up or down
                sg = 1 if rng.random() < .8 else -1; M = tr(x + wm / 2 + rng.normal() * .004, front + rng.uniform(0, .012), z + T0 / 2 + .0006) @ rot('z', rng.normal() * .03) @ rot('y', sg * math.pi / 2) @ tr(0, 0, -h / 2); g.xform(m, M); z += T0 + .0008
            x += wm + .004; tops.append((x - wm, x, z)); continue
        L = lean.get(k); grp = []
        if L:
            n = min(len(s) if L[0] == 'R' or up(k - 1) else len(s) - 1, int(rng.integers(1, 4))); grp = s[-n:] if L[0] == 'R' else s[-n:]; s = s[:-n]
        push = 0.
        for D in s:
            y = front + abs(rng.normal()) * .0035 + (rng.uniform(.010, .035) if rng.random() < .05 else 0) - (rng.uniform(.004, .010) if rng.random() < .03 else 0)
            m = g.mark(); B0 = min(depth_of(D, i), dep / 2 - y - .001); T0, B, h = book(g, D, B0, rng, dust, .07)
            g.xform(m, tr(x + T0 / 2 + .0003, y, 0) @ rot('y', rng.normal() * .003) @ rot('z', rng.normal() * .010)); x += T0 + .0006; tops.append((x - T0, x, h))
        if L:
            h0 = min(D['h'] for D in grp) * MM; hn = (items[k + 1][1][0]['h'] if L[0] == 'R' else (s[-1] if s else items[k - 1][1][-1])['h']) * MM
            th = math.asin(min(.42, L[1] / h0))
            if hn < h0 * math.cos(th): th = min(.42, math.atan(L[1] / hn))
            c, sn = math.cos(th), math.sin(th); T_all = sum(thick(D) for D in grp)
            if L[0] == 'R':       # feet at the left, heads resting on the next book to the right
                for D in grp:
                    m = g.mark(); T0, B, h = book(g, D, depth_of(D, i), rng, dust, .05); g.xform(m, tr(x + T0 * c + (T0 * sn * math.tan(th)), front + abs(rng.normal()) * .004, 0) @ rot('y', th) @ tr(-T0 / 2, 0, 0)); x += T0 / c
                x += min(h0 * sn, hn * sn / c)
            else:                 # leaning back on the book to the left
                x += min(h0 * sn, hn * sn / c)
                for D in grp:
                    m = g.mark(); T0, B, h = book(g, D, depth_of(D, i), rng, dust, .05); g.xform(m, tr(x, front + abs(rng.normal()) * .004, 0) @ rot('y', -th) @ tr(T0 / 2, 0, 0)); x += T0 / c
            tops.append((-9, -9, 0))
    # books laid flat along the tops where there is headroom
    for _ in range(2):
        if rng.random() > .55 or W < .4: continue
        D = SH.take(low if cls != 'S' else 'S', True)[0]; Lh = D['h'] * MM; T0 = thick(D); best = None
        for a in range(len(tops)):
            b = a; mx = 0
            while b < len(tops) and tops[b][0] > -5 and tops[b][2] > .4 * H:
                mx = max(mx, tops[b][2])
                if tops[b][1] - tops[a][0] >= Lh * .8:
                    if mx + T0 < H + .018 and abs(max(t[2] for t in tops[a:(a + b) // 2 + 1]) - max(t[2] for t in tops[(a + b + 1) // 2:b + 1])) < .0012 + .10 * (tops[b][1] - tops[a][0]) * .5 and (best is None or rng.random() < .4): best = (tops[a][0], tops[b][1], mx, a, b, math.atan((max(t[2] for t in tops[(a + b + 1) // 2:b + 1]) - max(t[2] for t in tops[a:(a + b) // 2 + 1])) / (.8 * Lh)))
                    break
                b += 1
        if not best: continue
        m = g.mark(); book(g, D, min(depth_of(D, i), dep - .012), rng, dust, 0.); cx = float(np.clip((best[0] + best[1]) / 2, -W / 2 + Lh / 2, W / 2 - Lh / 2))
        g.xform(m, tr(cx, front + rng.uniform(.004, .02), best[2] + T0 / 2 + .001 - abs(math.sin(best[5])) * Lh * .4) @ rot('y', -best[5]) @ rot('z', rng.normal() * .035) @ rot('y', math.pi / 2 * (1 if rng.random() < .8 else -1)) @ tr(0, 0, -Lh / 2)); tops = tops[:best[3]] + [(-9, -9, 0)] + tops[best[4] + 1:]
    lo, hi = g.bounds(); n = sum(1 for _ in g.v)
    asset(name, [obj(name, g.mesh(name, MT))], 'standing', 'row, height class %s (books up to %.2f m); free width planned %.2f m' % (cls, H, W)); INFO[name]['cls'] = cls


# ------------------------------------------------------------------ singles and stacks
def singles():
    rng = np.random.default_rng(77); want = ['calf', 'half', 'morocco', 'vellum', 'cloth', 'sheep', 'half', 'calf', 'boards', 'morocco', 'half', 'cloth']
    cl = ['M', 'M', 'S', 'M', 'S', 'S', 'L', 'S', 'M', 'M', 'S', 'M']; seen = set()
    for i, (k, c) in enumerate(zip(want, cl)):
        cand = [D for D in DES if D['kind'] == k and D['cls'] == c and D['set'] not in seen and D['w'] > 22] or [D for D in DES if D['kind'] == k and D['set'] not in seen]; D = cand[int(rng.integers(len(cand)))]; seen.add(D['set'])
        g = Geo(); T0, B, h = book(g, D, depth_of(D, 5), rng, .3, .35, segs=14, splay=.8); g.xform(0, tr(0, -B / 2, 0)); n = 'BK_single_%02d' % (i + 1); asset(n, [obj(n, g.mesh(n, MT))], 'standing', 'closed book, spine to -Y: ' + ' '.join(D['lines']).replace('~', '').replace('- ', '').title())


def stacks():
    rng = np.random.default_rng(99)
    for i in range(4):
        g = Geo(); z = 0; n = [4, 6, 3, 8][i]; cl = ['M', 'M', 'L', 'S'][i]; P = []
        for q in range(n): P.append(SH.take(cl if q < n * .6 else {'L': 'M', 'M': 'S', 'S': 'S'}[cl], True)[0])
        P.sort(key=lambda D: -D['h'] - rng.normal() * 14)
        for q, D in enumerate(P):
            m = g.mark(); T0, B, h = book(g, D, depth_of(D, i), rng, .8 if q == n - 1 else .35, 0, segs=12, splay=.3); a = rng.normal() * .10 + (math.pi if rng.random() < .12 else 0)
            g.xform(m, tr(rng.normal() * .008, rng.normal() * .008, z + T0 / 2) @ rot('z', a) @ tr(0, -B / 2, 0) @ rot('y', math.pi / 2 * (1 if rng.random() < .75 else -1)) @ tr(0, 0, -h / 2)); z += T0 + .0008
        nm = 'BK_stack_%02d' % (i + 1); asset(nm, [obj(nm, g.mesh(nm, MT))], 'standing', '%d books lying flat' % n)


def go(tag, f, *a):
    if only and not any(tag.startswith(o) or o.startswith(tag) for o in only): return
    try: f(*a)
    except Exception: print('FAILED', tag); traceback.print_exc()


for i, (w, c) in enumerate(plan.ROWS): go('BK_row_%02d' % (i + 1), row, i + 1, w, c)
go('BK_single', singles); go('BK_stack', stacks)
for mod in ('hung', 'open_'):
    if os.path.exists('/root/work/alice/src/books/%s.py' % mod):
        try: importlib.import_module(mod).build(globals(), go)
        except Exception: print('FAILED', mod); traceback.print_exc()
# library orphans out, write, move into place
for m in list(bpy.data.materials):
    if not m.users: bpy.data.materials.remove(m)
tmp = OUT.replace('.blend', '.tmp.blend'); bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=False, relative_remap=False); os.replace(tmp, OUT)
if ORDER: json.dump(ORDER, open('/root/work/alice/tex/books/order.json', 'w'))
if FINAL:
    P = {p['name']: p for p in plan.planned()}
    for k, v in INFO.items(): P[k] = v
    j = '/root/work/alice/assets/books.json'; json.dump(list(P.values()), open(j + '.tmp', 'w'), indent=1); os.replace(j + '.tmp', j)
for v in INFO.values(): print(v['name'], v['w'], v['d'], v['h'], v['tris'], v['zmin'])
print('BUILT', OUT, len(INFO))
