"""picks the path of the first crack in the whole lid: from bolt 0 along edges of L pieces over about two thirds of the glass, with one fork. Writes crack_path.json. Needs shapely"""
import json, math, heapq, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import geo, broken_glass as G
from shapely.geometry import LineString, Polygon
from shapely import node, union_all, MultiLineString
O = [o for o in json.load(open('outlines.json')) if o['name'][0] == 'L']; L = []
for o in O:
    P = np.array(o['outer']); Q = np.roll(P, -1, 0); m = (P + Q) / 2; ins = G.machined_distance('L', m[:, 0], m[:, 1]) > 2e-5
    L += [LineString([a, b]) for a, b, k in zip(np.round(P, 6), np.round(Q, 6), ins) if k and np.linalg.norm(a - b) > 2e-6]
net = node(MultiLineString(L)); net = union_all(net, grid_size=2e-6); E = {}
for g in net.geoms:
    c = [tuple(np.round(p, 6)) for p in g.coords]
    for a, b in zip(c[:-1], c[1:]):
        if a != b: E.setdefault(a, set()).add(b); E.setdefault(b, set()).add(a)
V = list(E); X = np.array(V); print('points', len(V))
t = geo.THETA_GATE + math.radians(15); b0 = np.array([geo.BOLT_CIRCLE * math.cos(t), geo.BOLT_CIRCLE * math.sin(t)])
near = np.linalg.norm(X - b0, axis=1); S = [V[i] for i in np.nonzero(near < G.BOLT_HOLE_R + .0002)[0]]; print('starts at bolt 0:', len(S))
def search(starts, heading, block=set(), turn=.012):
    """cheapest way when every bend costs something; state = (point, came from)"""
    D = {}; H = []; n = 0
    for s in starts:
        for v in E[s]:
            if v in block: continue
            d = np.subtract(v, s); l = np.linalg.norm(d); c = l + (turn * (1 - d @ heading / l) if heading is not None else 0); heapq.heappush(H, (c, n, v, s, None)); n += 1
    while H:
        c, _, v, u, back = heapq.heappop(H)
        if (v, u) in D: continue
        D[(v, u)] = (c, back); a = np.subtract(v, u); a /= np.linalg.norm(a)
        for w in E[v]:
            if w == u or w in block: continue
            d = np.subtract(w, v); l = np.linalg.norm(d); k = 1 - a @ d / l
            if k < 1.0: heapq.heappush(H, (c + l + turn * k * 2.2, n, w, v, (v, u))); n += 1
    return D
def track(D, s):
    P = [s[0]]
    while s is not None: P.append(s[1]); s = D[s][1]
    return P[::-1]
length = lambda P: float(np.linalg.norm(np.diff(np.array(P), axis=0), axis=1).sum())
D = search(S, None); best = None
for (v, u), (c, _) in D.items():
    r = math.dist(v, b0)
    if .255 < r < .30 and math.hypot(*v) < .19:
        P = track(D, (v, u)); q = length(P); side = abs(np.cross(np.append(np.subtract(v, b0), 0), np.append(-b0, 0))[2]) / r; s = c - q + abs(r - .28) * .3 + max(0, side - .12)
        if best is None or s < best[0]: best = (s, P)
main = best[1]; print('main length %.3f' % length(main), 'end', main[-1])
C = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(main), axis=0), axis=1))]; fork = None
for i in range(1, len(main) - 1):
    if not .35 < C[i] / C[-1] < .72: continue
    a = np.subtract(main[i], main[i - 1]); a /= np.linalg.norm(a)
    for w in E[main[i]]:
        d = np.subtract(w, main[i]); l = np.linalg.norm(d); d = d / l; f = np.subtract(main[i + 1], main[i]); f = f / np.linalg.norm(f)
        if w in main or not math.radians(7) < math.acos(min(1, d @ f)) < math.radians(50): continue
        B = search([main[i]], d, set(main) - {main[i]}); 
        for (v, u), (c, _) in B.items():
            P = track(B, (v, u))
            if P[1] != w: continue
            q = length(P); s = abs(q - .098) + (c - q) * 2
            if .045 < q < .11 and (fork is None or s < fork[0]): fork = (s, i, P)
i, F = fork[1], fork[2]; print('fork at %.2f of the way, length %.3f' % (C[i] / C[-1], length(F)))
json.dump(dict(main=main, fork=F, fork_at=C[i]), open('crack_path.json', 'w'))
from PIL import Image, ImageDraw
im = Image.new('RGB', (900, 900), 'white'); dr = ImageDraw.Draw(im); f = lambda p: (450 + p[0] * 2050, 450 - p[1] * 2050)
for a in E:
    for b in E[a]: dr.line([f(a), f(b)], fill=(190, 205, 200))
dr.line([f(p) for p in main], fill=(200, 0, 0), width=4); dr.line([f(p) for p in F], fill=(0, 0, 200), width=4); im.save('shots/crack2d.png')
