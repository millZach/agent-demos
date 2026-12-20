# Four names, four logos: the flat outlines, worked out here and turned into real objects by blender/logos.py.
# usage: uv run --no-project --with fonttools --with shapely --with numpy --with scipy --with pillow python tools/logo_shapes.py      writes work/logos/shapes.json
import json, math
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from shapely import affinity as A
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union
F = 'work/fonts/'; out = {}

def glyphs(text, font, size=1.0, track=0.0):
    """Each letter as its own shape, set on one line, kerned. Height of a capital = size."""
    f = TTFont(F + font); gs, cmap, upm = f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm; hmtx = f['hmtx']; x = 0; made = []; cap = None
    def shape(ch):
        pen = DecomposingRecordingPen(gs); gs[cmap[ord(ch)]].draw(pen); rings = []; cur = []
        for op, a in pen.value:
            if op == 'moveTo': cur = [a[0]]
            elif op == 'lineTo': cur.append(a[0])
            elif op in ('qCurveTo', 'curveTo'):
                if a[-1] is None: a = a[:-1]; m = ((a[-1][0] + a[0][0]) / 2, (a[-1][1] + a[0][1]) / 2); cur = [m]; a = (*a, m) # a ring with no corner points at all
                p0 = cur[-1]
                if op == 'qCurveTo':
                    pts = list(a); seg = []
                    for i in range(len(pts) - 1):
                        c = pts[i]; e = pts[-1] if i == len(pts) - 2 else ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2); seg.append((c, e))
                    for c, e in seg:
                        for t in np.linspace(0, 1, 9)[1:]: cur.append(((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * c[0] + t * t * e[0], (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * c[1] + t * t * e[1]))
                        p0 = e
                else:
                    c1, c2, e = a
                    for t in np.linspace(0, 1, 13)[1:]: cur.append(tuple((1 - t) ** 3 * p0[k] + 3 * t * (1 - t) ** 2 * c1[k] + 3 * t * t * (1 - t) * c2[k] + t ** 3 * e[k] for k in (0, 1)))
            elif op in ('closePath', 'endPath') and len(cur) > 2: rings.append(cur); cur = []
        # overlapping contours: the winding says what is hole and what is ink
        area = lambda r: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1])) / 2
        if not rings: return Polygon()
        big = math.copysign(1, area(max(rings, key=lambda r: abs(area(r))))); ink = unary_union([Polygon(r).buffer(0) for r in rings if area(r) * big > 0]); hole = unary_union([Polygon(r).buffer(0) for r in rings if area(r) * big < 0])
        return ink.difference(hole)
    cap = shape('H').bounds[3]
    for ch in text:
        g = cmap.get(ord(ch)); s = shape(ch); made.append(A.affine_transform(s, [size / cap, 0, 0, size / cap, x * size / cap, 0])); x += hmtx[g][0] + track * cap
    return made

def polys(g): return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if isinstance(p, Polygon) and p.area > 1e-4]
def layer(shape, z, depth, bevel, mat, **kw):
    rings = []
    for p in polys(shape):
        p = p.simplify(0.0012); rings.append([[list(c) for c in p.exterior.coords[:-1]]] + [[list(c) for c in h.coords[:-1]] for h in p.interiors])
    return dict(kind='flat', polys=rings, z=z, depth=depth, bevel=bevel, mat=mat, **kw)
def bend(shape, fn): # move every point of a shape, after cutting long edges into short ones
    from shapely import segmentize, transform
    return transform(segmentize(shape, 0.04), lambda a: np.array([fn(x, y) for x, y in a]))
def spline(P, n=40, closed=False):
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]; t0, t1, t2, t3 = np.cumsum([0] + [max(1e-6, np.linalg.norm(q - p)) ** 0.5 for p, q in ((a, b), (b, c), (c, d))])
        for t in np.linspace(t1, t2, n, endpoint=False):
            A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b; A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c; A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3; o.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    return np.array(o + [P[-1]])
def open_bends(c, least, step=.045): # a track .58 wide folds over itself where the bend is tighter than half its width: move the line as little as possible until no bend is
    from scipy.optimize import least_squares; from scipy.sparse import lil_matrix
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c[:, :2], axis=0), axis=1))]; n = int(L[-1] / step); q = np.stack([np.interp(np.linspace(0, L[-1], n), L, c[:, k]) for k in range(3)], 1); z = q[:, :2]
    def radius(p): a, b = p[1:-1] - p[:-2], p[2:] - p[1:-1]; return np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)) / ((np.linalg.norm(a, axis=1) + np.linalg.norm(b, axis=1)) / 2)
    def miss(v): p = v.reshape(-1, 2); k = radius(p); return np.r_[.12 * (p - z).ravel(), 3 * np.maximum(0, np.abs(k) * least - 1), 8 * (np.linalg.norm(np.diff(p, axis=0), axis=1) / step - 1) * .2, .25 * np.diff(k) * least]
    m = len(miss(z.ravel())); J = lil_matrix((m, 2 * n), dtype=int)
    for i in range(2 * n): J[i, i] = 1
    for i in range(n - 2): J[2 * n + i, 2 * i:2 * i + 6] = 1
    for i in range(n - 1): J[3 * n - 2 + i, 2 * i:2 * i + 4] = 1
    for i in range(n - 3): J[4 * n - 3 + i, 2 * i:2 * i + 8] = 1
    p = least_squares(miss, z.ravel(), jac_sparsity=J, max_nfev=200).x.reshape(-1, 2); print('tightest bend', round(1 / np.abs(radius(z)).max(), 3), '->', round(1 / np.abs(radius(p)).max(), 3), 'moved at most', round(np.linalg.norm(p - z, axis=1).max(), 3))
    h = q[:, 2]; g = np.exp(-.5 * (np.arange(-9, 10) / 4) ** 2); g /= g.sum(); return np.c_[p, np.convolve(np.pad(h, 9, 'edge'), g, 'valid')]
def brush(P, widths, n=40): # a stroke whose width changes along the way
    c = spline(P, n); w = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths); return unary_union([LineString([c[i], c[i + 1]]).buffer(w[i] / 2) for i in range(len(c) - 1)])

# ---- A. Mind the Cat: a chrome script from the wing of a hot rod. The C has ears, the t throws its tail underneath.
g = glyphs('Mind the Cat', 'Yellowtail-Regular.ttf', 1.7, 0.01); C, word = g[9], unary_union(g)
x0, y0, x1, y1 = C.bounds
ears = unary_union([Polygon([(x0 + .62, y1 - .22), (x0 + .80, y1 + .42), (x0 + 1.10, y1 - .06)]), Polygon([(x1 - .42, y1 - .10), (x1 - .04, y1 + .40), (x1 + .06, y1 - .26)])]).buffer(.03)
X0, Y0, X1, Y1 = word.bounds
tail = brush([(X1 - .25, .10), (X1 + .30, -.12), (X1 - .10, -.52), (X1 - 2.2, -.62), (X0 + 2.6, -.66), (X0 + .9, -.86), (X0 + .12, -.74), (X0 - .02, -.42), (X0 + .26, -.36)], [.13, .16, .2, .25, .27, .25, .21, .17, .13])
word = unary_union([word, ears, tail]); tilt = lambda s: A.rotate(s, 5, origin=(0, 0)); word = tilt(word)
out['a'] = dict(name='Mind the Cat', layers=[layer(word.buffer(.20).buffer(.1).buffer(-.1), 0, .10, .035, 'chrome'), layer(word.buffer(.155).buffer(.1).buffer(-.1), .08, .06, .01, 'enamel_red'), layer(word.buffer(.012), .14, .16, .055, 'chrome')])

# ---- B. Bedroom 500: an enamel badge from a race car's nose
g = glyphs('500', 'RacingSansOne-Regular.ttf', 2.3, .02); num = A.scale(unary_union(g), .94, .97, origin=(0, 0)); num = A.translate(num, -(num.bounds[0] + num.bounds[2]) / 2 - .08, -1.5)
W, H = 3.55, 2.05; plate = Polygon([(math.copysign(abs(math.cos(a)) ** .62, math.cos(a)) * W, math.copysign(abs(math.sin(a)) ** .74, math.sin(a)) * H) for a in np.linspace(0, 2 * math.pi, 240, endpoint=False)]); field = plate.buffer(-.13)
arch = lambda x, y: (x, y + .34 * (1 - (x / 2.9) ** 2)); top = unary_union(glyphs('BEDROOM', 'BowlbyOne-Regular.ttf', .62, .05)); top = A.translate(top, -(top.bounds[0] + top.bounds[2]) / 2, 0); top = bend(A.translate(top, 0, .83), arch)
band = field.intersection(bend(box(-4, .72, 4, 3.2), arch)); k = .235; chk = unary_union([box(i * k, -1.92 + j * k, (i + 1) * k, -1.92 + (j + 1) * k) for i in range(-16, 16) for j in range(0, 1 + 1) if (i + j) % 2]); strip = field.intersection(box(-4, -2.2, 4, -1.92 + 2 * k)).difference(num.buffer(.2))
out['b'] = dict(name='Bedroom 500', layers=[layer(plate, 0, .16, .06, 'chrome'), layer(field.difference(band.buffer(.05)), .14, .05, .008, 'enamel_navy'), layer(band, .14, .06, .01, 'enamel_red'), layer(strip.difference(chk), .18, .03, .004, 'enamel_white'), layer(strip.intersection(chk), .18, .03, .004, 'enamel_black'),
    layer(num.buffer(.11), .18, .12, .035, 'chrome'), layer(num.buffer(.045), .29, .05, .008, 'enamel_yellow'), layer(top, .19, .07, .02, 'enamel_white')])

# ---- C. Loose Marbles: fat moulded letters, glass where the letter o should be, one marble getting away
cols = ['red', 'yellow', 'blue', 'green']; layers = []; whole = []; marbles = []
def line(text, size, y, x, lean, off):
    k = 0
    for i, (ch, s) in enumerate(zip(text, glyphs(text, 'TitanOne-Regular.ttf', size, .035))):
        if s.is_empty: continue
        a, b, c, d = s.bounds; r = [4, -5, 3, -3, 5, -4, 3][(i + off) % 7]; up = [.04, -.05, .06, -.02, .05, -.04, .02][(i + off) % 7]
        if ch in 'oO' and text.startswith('L'): rad = (d - b) / 2 * 1.0; marbles.append([x + (a + c) / 2, y + up + (b + d) / 2, rad * 1.0, [0, 1][k % 2]]); whole.append(Point(x + (a + c) / 2, y + up + (b + d) / 2).buffer(rad)); k += 1; continue
        s = A.translate(A.rotate(s, r, origin='center'), x, y + up); whole.append(s); layers.append(layer(s, .16, .34, .09, 'plastic_' + cols[(i + off) % 4]))
line('LOOSE', 1.55, .12, .55, 0, 0); line('MARBLES', 1.28, -1.55, 0, 0, 2)
u = unary_union(whole); X1 = u.bounds[2]; marbles.append([X1 + .78, -1.17, .40, 2]); u = unary_union([u, Point(X1 + .78, -1.17).buffer(.40)]); back = u.buffer(.27).buffer(.2).buffer(-.2)
out['c'] = dict(name='Loose Marbles', layers=[layer(Polygon(polys(back)[0].exterior) if len(polys(back)) == 1 else back, 0, .18, .06, 'plastic_navy')] + layers, marbles=marbles)

# ---- D. Loop the Room: the first word written in one go with the game's own track
def ring(x, y, r, a, b, z0, z1, n): return [(x + r * math.cos(math.radians(t)), y + r * math.sin(math.radians(t)), z0 + (z1 - z0) * k / (n - 1)) for k, t in enumerate(np.linspace(a, b, n))]
O1, O2, R = 2.98, 5.12, .80 # each o is a loop the track really drives round: in from the left or along the top, once about, and out along the top
P = [(-1.50, .62, .0), (-.45, .66, .0), (.62, 1.62, .0), (1.36, 3.10, .12), (1.22, 4.02, .24), (.76, 3.98, .28), (.50, 3.10, .28), (.48, 1.70, .28), (.66, .62, .20), (1.26, .20, .06), (1.86, .46, .0)] \
  + ring(O1, 1.0, R, 168, -90, .0, .02, 11) + ring(O1, 1.0, R, -112, -146, .05, .24, 2) + ring(O1, 1.0, R, -170, -262, .27, .27, 4) + [(O1 + .55, 1.74, .26), (O1 + 1.07, 1.62, .15), (O1 + 1.62, 1.72, .05)] \
  + ring(O2, 1.0, R, 92, -90, .0, .02, 8) + ring(O2, 1.0, R, -112, -146, .06, .32, 2) + ring(O2, 1.0, R, -170, -262, .40, .38, 4) + [(O2 + .55, 1.74, .30), (O2 + 1.10, 1.66, .16)] \
  + [(7.02, 1.30, .04), (7.06, .40, .0), (6.92, -.90, .0), (6.62, -1.62, .02), (6.22, -1.62, .06), (6.16, -1.05, .14), (6.62, -.05, .27), (7.12, 1.02, .27), (7.72, 1.74, .16), (8.48, 1.66, .06), (8.86, 1.00, .04), (8.50, .34, .16), (7.72, .14, .44), (6.98, .10, .48), (6.66, -.22, .50), (6.96, -.58, .48), (7.80, -.62, .28), (9.0, -.50, .12), (10.2, .02, .08), (11.1, .80, .20)]
HALF = .27; c = open_bends(spline(P, 26), HALF + .06); path = LineString(c[:, :2]); body = path.buffer(HALF + .02, cap_style='flat')
small = unary_union(glyphs('THE ROOM', 'TitanOne-Regular.ttf', .80, .045)); small = A.translate(small, -small.bounds[0] - .70, -1.28); back = unary_union([body, small]).buffer(.17).buffer(.16).buffer(-.16); back = unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > .09]) for p in polys(back)])
out['d'] = dict(name='Loop the Room', layers=[layer(back, -.16, .14, .05, 'plastic_navy'), layer(small, 0, .22, .06, 'plastic_white')], track=dict(path=c.tolist(), half=HALF), car=dict(at=.95, scale=.40))
json.dump(out, open('work/logos/shapes.json', 'w')); print({k: [l['mat'] + ':' + str(len(l['polys'])) for l in v['layers']] for k, v in out.items()})
# a quick flat look, so mistakes show before anything is rendered
from PIL import Image, ImageDraw
COL = dict(chrome='#c9d2dc', enamel_red='#b01218', enamel_navy='#101d46', enamel_white='#f3f1ea', enamel_black='#111', enamel_yellow='#f7b512', plastic_navy='#14214d', plastic_white='#fff', plastic_red='#e0281e', plastic_yellow='#ffc414', plastic_blue='#1f6fe0', plastic_green='#33b041')
sheet = Image.new('RGB', (1600, 900), '#7aa7bd'); d = ImageDraw.Draw(sheet)
for i, (k, v) in enumerate(out.items()):
    P = np.array([q for l in v['layers'] for p in l['polys'] for q in p[0]]); lo, hi = P.min(0), P.max(0); s = min(740 / (hi[0] - lo[0]), 400 / (hi[1] - lo[1])); m = (lo + hi) / 2; cx, cy = 400 + 800 * (i % 2), 225 + 450 * (i // 2); T = lambda q: (cx + (q[0] - m[0]) * s, cy - (q[1] - m[1]) * s)
    for l in v['layers']:
        im = Image.new('L', sheet.size, 0); e = ImageDraw.Draw(im)
        for p in l['polys']:
            e.polygon([T(q) for q in p[0]], fill=255)
            for h in p[1:]: e.polygon([T(q) for q in h], fill=0)
        sheet.paste(Image.new('RGB', sheet.size, COL[l['mat']]), (0, 0), im)
    for x, y, r, _ in v.get('marbles', []): a, b = T((x - r, y + r)), T((x + r, y - r)); d.ellipse([*a, *b], fill='#7fe0e8', outline='#fff')
    if 'track' in v: d.line([T(q) for q in v['track']['path']], fill='#ff6a10', width=int(.58 * s), joint='curve')
sheet.save('work/logos/flat.jpg', quality=90)
