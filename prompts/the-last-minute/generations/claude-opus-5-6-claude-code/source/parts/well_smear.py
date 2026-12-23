"""The Well at a thousand meters a second. Owner: well.
Faster than one row per picture, lamps and drums would strobe. So the light of every age is averaged over whole rows once (bake(), run by well/bake.py), and in the dive and the
ride up the old rows are exchanged for smooth walls that carry those averages, with the lamps drawn out into unbroken lines. No noise, no lights, quick to render."""
from stage import *; import timeline as tl
FILE = f'{ROOT}/assets/well/smear.npz'
DECS = [1880, 1800, 1740, 1680, 1630, 1500, 1200, 600, -570, -640, -1500, -2600, -3270]      # one average each; the style changes between 1680 and 1630 and between -570 and -640
TILT = 66.; PX = .05; HALF = 45.; ROWS = 3
VIEWS = dict(N=(0, 1), E=(1, 0), S=(0, -1), W=(-1, 0))
SEGS = ('dive', 'rise'); V0, V1 = 110., 640.      # meters a second: below V0 only real rows, above V1 only the smooth walls. Half a row per picture is 240
def speed(t): return abs(tl.lift(t + .01) - tl.lift(t - .01)) / .02
def fade(t): k = clamp((speed(t) - V0) / (V1 - V0)); return k * k * k * (k * (k * 6 - 15) + 10)

# ------------------------------------------------------------------ the dust in the deep: walls sink into it, and far down thousands of lamps make it glow
DUST = 80.; FAR = 170.; NEAR_ = 60.      # metres: walls 63 % gone at DUST in the dive, at FAR elsewhere; the glow lies behind everything closer than about NEAR_
HALO = ((.42, .105), (.33, .26), (.25, .60))      # (share, sine of the angle round the straight-down direction): bright round core, soft edge, long faint veil
GLOWC = [(-4300, (.230, .132, .066)), (-2300, (.350, .222, .122)), (-1200, (.410, .275, .160)), (-300, (.380, .262, .160))]      # by the height of the camera
def dust(t): a = clamp((t - 32.25) / .85); b = clamp((t - 34.10) / 1.02); e = lambda k: k * k * k * (k * (k * 6 - 15) + 10); return e(a) * (1 - e(b)) if t < 36 else 0.
def halo(s2): return sum(k * np.exp(-s2 / w ** 2) for k, w in HALO)      # s2: square of that sine
def dustgroup():
    """node group 'hazenow': the haze of stage.haze() with the glowing dust of the dive laid over it. Outputs Fac and Color. stage.haze() uses it when it exists"""
    g = bpy.data.node_groups.new('hazenow', 'ShaderNodeTree'); N, L = g.nodes, g.links; g.interface.new_socket('Fac', in_out='OUTPUT', socket_type='NodeSocketFloat'); g.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor'); go = N.new('NodeGroupOutput')
    def put(v, s_):
        if isinstance(v, (int, float)): s_.default_value = v
        elif isinstance(v, tuple): s_.default_value = v
        else: L.new(v, s_)
    def m(op, a, b=None): n = N.new('ShaderNodeMath'); n.operation = op; put(a, n.inputs[0]); None if b is None else put(b, n.inputs[1]); return n.outputs[0]
    def vm(op, a, b=None, k=None): n = N.new('ShaderNodeVectorMath'); n.operation = op; put(a, n.inputs[0]); None if b is None else put(b, n.inputs[1]); None if k is None else put(k, n.inputs['Scale']); return n.outputs[0]
    def ramp(z, R): r = N.new('ShaderNodeValToRGB'); q = N.new('ShaderNodeMapRange'); q.inputs[1].default_value, q.inputs[2].default_value = R[0][0], R[-1][0]; L.new(z, q.inputs[0]); L.new(q.outputs[0], r.inputs[0]); e = r.color_ramp.elements; [e.new(.5) for _ in range(len(R) - len(e))]; [(setattr(e[i], 'position', (zz - R[0][0]) / (R[-1][0] - R[0][0])), setattr(e[i], 'color', (*c, 1))) for i, (zz, c) in enumerate(R)]; return r.outputs[0]
    lp = N.new('ShaderNodeLightPath'); d = lp.outputs['Ray Length']; geo = N.new('ShaderNodeNewGeometry'); xyz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], xyz.inputs[0]); inc = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Incoming'], inc.inputs[0]); up = inc.outputs[2]; v = N.new('ShaderNodeValue'); v.name = 'k'; v.outputs[0].default_value = 0.; k = v.outputs[0]
    T = m('EXPONENT', m('MULTIPLY', m('MULTIPLY', d, -1.), m('ADD', 1 / FAR, m('MULTIPLY', k, 1 / DUST - 1 / FAR)))); fac = m('SUBTRACT', 1., T); s2 = m('SUBTRACT', 1., m('MULTIPLY', up, up)); h = 0.
    for q, w in HALO: h = m('ADD', h, m('MULTIPLY', m('EXPONENT', m('MULTIPLY', s2, -1 / w ** 2)), q))
    a = m('MULTIPLY', m('MULTIPLY', h, m('GREATER_THAN', up, 0.)), m('MULTIPLY', k, m('SUBTRACT', 1., m('EXPONENT', m('MULTIPLY', d, -1 / NEAR_)))))
    col = vm('ADD', vm('SCALE', ramp(xyz.outputs[2], WELL), k=m('MULTIPLY', fac, m('SUBTRACT', 1., k))), vm('SCALE', ramp(m('ADD', xyz.outputs[2], m('MULTIPLY', up, d)), GLOWC), k=a)); L.new(vm('SCALE', col, k=m('DIVIDE', 1., m('MAXIMUM', fac, 1e-4))), go.inputs['Color']); L.new(fac, go.inputs['Fac']); return g

def bake(todo=None):
    """scene = build('dive'), no haze. Looks at each wall along parallel rays, TILT degrees down or up, over exactly ROWS rows"""
    sc = setup((int(2 * HALF / PX), int(round(ROWS * ROW_P * math.cos(math.radians(TILT)) / PX))), 48, blur=False, bounces=3, noise=.01); sc.render.use_persistent_data = True; w, h = sc.render.resolution_x, sc.render.resolution_y; sc.render.image_settings.color_depth = '32'
    o = camera((0, 0, 0), (0, 1, 0)); o.data.type = 'ORTHO'; o.data.ortho_scale = 2 * HALF; R = {}
    for ud in (-1, 1):
        for k, (dx, dy) in VIEWS.items():
            for dec in DECS:
                key = f'{"du"[ud > 0]}_{k}_{dec}'
                if todo and key not in todo: continue
                c = math.cos(math.radians(TILT)); s = math.sin(math.radians(TILT)); d = Vector((dx * c, dy * c, ud * s)); p = Vector((dx * 41.5, dy * 41.5, row_z(dec))); o.location = p - d * 60; o.rotation_quaternion = (d).to_track_quat('-Z', 'Y'); f = f'/tmp/well_smear_{os.getpid()}'
                sc.render.filepath = f + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f + '.exr'); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4)[..., :3]; R[key] = a.mean(0); print('[smear]', key, a.mean((0, 1)).round(4), flush=True)
    os.makedirs(os.path.dirname(FILE), exist_ok=True); np.savez_compressed(FILE, **{k: v.astype(np.float32) for k, v in R.items()}); os.remove(f + '.exr')

GAP = 43.3
def lane(fine):
    """one column of drums from above, (sideways, depth): column, gap, flank of the drums, their fronts, and back"""
    a = np.arange(0, 2.44, fine); f = [(-x, 40.95 + .42 * (x / 2.45) ** 5) for x in a[::-1]]; fl = [(-2.47 - .03 * k, 41.42 + (GAP - .1 - 41.42) * k) for k in np.linspace(1, 0, int(1.8 / fine))]; g = [(x, GAP) for x in np.arange(-2.93, -2.51, fine)]; c = [(x, 42.85) for x in np.arange(-3.25, -2.95, fine)]
    h = c + g + fl + f; return h + [(-x, y) for x, y in h[::-1]][1:-1]
def outline(fine=.0125, side=.04):
    """once round the Well: (x, y, view, coordinate along that view's picture)"""
    L = lane(fine); P = [(x, 42.6, 'N', x) for x in np.arange(-35.5, -35.45, fine)]
    for i in range(10): cx = -32.25 + 6.5 * i if i < 5 else 6.25 + 6.5 * (i - 5); P += ([(x, 44.6, 'N', x) for x in np.arange(-2.98, 2.98, fine)] if i == 5 else []) + [(cx + x, y, 'N', cx + x) for x, y in L]
    c = np.arange(side, 9., side); w = np.arange(35.5 - side, -35.45, -side)
    P += [(35.5 + u, 44.5 - u, 'N', 35.5 + u) for u in c]; P += [(44.5, y, 'E', -y) for y in w]; P += [(44.5 - u, -35.5 - u, 'S', -(44.5 - u)) for u in c]
    P += [(x, -44.5, 'S', -x) for x in w]; P += [(-35.5 - u, -44.5 + u, 'S', 35.5 + u) for u in c]; P += [(-44.5, -y, 'W', -y) for y in w]; P += [(-44.5 + u, 35.5 + u, 'N', -44.5 + u) for u in c]; return P

# ------------------------------------------------------------------ what runs down the wall: hundreds of lines of every width, different in every age
AGE = [ # light on the walls, lamps themselves, surface of the drums, surface between them, (how bright each), strands: lines per metre, share of soft ones, widest, colours and how often
    dict(lamp=(1., .87, .69), flame=(1., .77, .47), drum=(.86, .84, .80), gap=(.70, .60, .54), k=(.95, .42), lines=16, soft=.40, wide=.16, pal=[((.84, .86, .88), .34), ((.48, .39, .33), .30), ((.20, .19, .18), .24), ((.90, .82, .68), .12)]),       # iron, brick, gaslight: grey-brown
    dict(lamp=(1., .81, .59), flame=(1., .67, .35), drum=(.86, .75, .61), gap=(.62, .54, .47), k=(.80, .40), lines=14, soft=.50, wide=.20, pal=[((.60, .68, .58), .16), ((.94, .84, .66), .24), ((.28, .24, .19), .30), ((.74, .64, .54), .30)]),       # bronze, timber, cut stone, oil lamps: brown
    dict(lamp=(1., .80, .59), flame=(1., .60, .27), drum=(.82, .80, .76), gap=(.52, .50, .48), k=(.80, .36), lines=11, soft=.70, wide=.34, pal=[((.92, .91, .88), .30), ((.26, .25, .24), .38), ((.62, .57, .50), .32)])]        # hewn stone, fire: grey-beige
CALM = .5; GAPS = .27; SKIRT = .55       # contrast of the fine lines on the walls; brightness of the gaps against the drums; light of a lamp line on the wall beside it
def lanes(a):
    """brightness of the ten columns of drums (left to right) in age a, and which gaps are filled"""
    g = rng('lanes of the deep', a); k = 1 + .4 * g.uniform(-1, 1, 10); dark = ((1, 7), (3, 8, 0), (2, 6))[a]; k[list(dark)] = g.uniform(.24, .34, len(dark)); return k, ((3, 4) if a == 1 else (5, 6) if a == 0 else (8, 9),)
LX = np.array([-32.25 + 6.5 * i if i < 5 else 6.25 + 6.5 * (i - 5) for i in range(10)])
def ages(zs, w=170.):
    """how much of each age at each depth: they melt into each other over about 2 w metres"""
    e = lambda q: (lambda k: k * k * (3 - 2 * k))(np.clip(q / (2 * w) + .5, 0, 1)); a = e(row_z(1650) - 20 - zs); b = e(row_z(-600) - zs); return np.stack([1 - a, a * (1 - b), b])
def low(zs, least=0.): k = np.clip((zs - Z_BOTTOM - 3) / 82., 0, 1); return least + (1 - least) * k * k * (3 - 2 * k)      # the foot of the wall sinks into the dark
def truth(zs):
    """1 where the smooth wall must be exactly the average of the real rows it takes over from, 0 where it has its own style"""
    k = np.clip((zs + 660) / 400., 0, 1); return k * k * (3 - 2 * k)
def table(z, R): zz = [q[0] for q in R]; return np.stack([np.interp(z, zz, [q[1][n] for q in R]) for n in range(3)], -1)
def reallamp(zs, flame, R):
    """brightness of a line that carries the light of one real lamp in every row of 8 m. Gas bulbs: 20 x 25 cm, side flames: 12 x 24 cm (well.glow_z, well.m_flame, well.faces)"""
    if flame: return (np.array((1., .50, .16)) * 26 / .9)[None] * (1 + np.clip((-60 - zs) * .01, 0, 4))[:, None] * (.019 / 8 / (2 * LINE))
    return table(zs, R) * WARM * 22 * 1.2 * (1 + np.clip((-60 - zs) * .02, 0, 7))[:, None] * (.045 / 8 / (2 * LINE))
LINE = .05      # radius of such a line
WARM = np.array((.80, .66, .47))      # the flame inside the glass makes the dashes warmer than the glass alone; measured in the dive at 32.43 s
def lamps():
    """every lamp line: x, y, radius, strength, how cool (0..1), key of its waves, place of the real lamp it grows out of or None, is that a flame. Uneven, some in pairs"""
    g = rng('lamps of the deep'); L = []
    def put(x, y, d=(1, 0), pair=.3, home=None, flame=False):
        for q in ([0] if g.random() > pair else [-.5, .5]): w = q * float(g.uniform(.28, .5)); L.append((x + d[0] * w, y + d[1] * w, float(g.uniform(.020, .042)), float(g.uniform(.45, 1.15)), 0., len(L), home, flame)); home = None
    for sx in (-1, 1):
        for i in range(5): put(sx * (6.25 + 6.5 * i) + float(g.uniform(-.7, .7)), 39.75 + float(g.uniform(-.25, .3)), home=(sx * (6.25 + 6.5 * i), 39.75 + .1 + LINE))
    put(-1.9, 43.4, pair=0.)
    for xy, rot, us in SIDES:
        at = lambda u, d: (xy[0] + math.cos(rot) * u + math.sin(rot) * d, xy[1] + math.sin(rot) * u - math.cos(rot) * d)
        for u in us: put(*at(u + float(g.uniform(-1.6, 1.6) if len(us) > 2 else g.uniform(-.6, .6)), .6), (math.cos(rot), math.sin(rot)), home=at(u, .5 - .06 - LINE), flame=True)
    for i in g.choice(len(L), 4, replace=False): L[int(i)] = L[int(i)][:3] + (2.4, .75) + L[int(i)][5:]      # four that burn white
    for xy, rot, u in (((40, -40), -.75 * math.pi, 3.89), ((-40, -40), .75 * math.pi, -2.12)): h = (xy[0] + math.cos(rot) * u + math.sin(rot) * .39, xy[1] + math.sin(rot) * u - math.cos(rot) * .39); L.append((*h, .03, 0., 0., len(L), h, True))      # real lamps without a line of their own further down
    return L
SIDES = (((45, 0), -math.pi / 2, (-28, -14.2, 2.2, 14, 27)), ((-45, 0), math.pi / 2, (-28, -14.2, 2.2, 14, 27)), ((0, -45), math.pi, (-28, -14.2, 2.2, 14, 27)), ((40, 40), -math.pi / 4, (-2.12, 3.89)), ((-40, 40), math.pi / 4, (-2.12, 3.89)), ((40, -40), -.75 * math.pi, (-2.12,)), ((-40, -40), .75 * math.pi, (3.89,)))
def wave(key, zs, much=.18, step=300.): return 1 + much * (2 * wander(rng('wave', key), zs, step, 1)[0] - 1) * 1.6      # slow swells, 500 to 800 m long: they rush outward and show the speed
def lampcol(L, age):
    f = np.tensordot(age.T, np.array([A['flame'] for A in AGE]), 1); lane = np.argmin(np.abs(LX - L[0])) if L[1] > 39 and abs(L[0]) < 35.5 else None
    if lane is not None and abs(LX[lane] - L[0]) < 2: f = f * (age.T @ np.array([max(lanes(a)[0][lane], .25) for a in range(3)]))[:, None]      # the lamps of an empty column are mostly out
    return f * (1 - L[4]) + np.array((1., .93, .80)) * L[4]
def wander(g, zs, step, n=1):
    """smooth random curves over the depth, about 0 to 1, that never change faster than `step` metres"""
    k = np.arange(zs.min() - 2 * step, zs.max() + 3 * step, step); v = g.random((n, len(k))); i = np.clip(((zs - k[0]) / step).astype(int), 0, len(k) - 2); f = (zs - k[0]) / step - i; f = f * f * (3 - 2 * f); return v[:, i] * (1 - f) + v[:, i + 1] * f
def strands(g, u, zs, A, side, lo, hi):
    """(levels, points) factor and (levels, points, 3) colour share for the lines between lo and hi on one stretch of wall"""
    n = int((hi - lo) * A['lines'] * (.45 if side else 1)); F = np.zeros((len(zs), len(u))); T = np.zeros((len(zs), len(u), 3)); W = np.full((len(zs), len(u)), 1e-6); env = wander(g, zs, 300., n); pal = [q for q, _ in A['pal']]; pw = np.array([q for _, q in A['pal']]); wmin = .045 if side else .009
    for i in range(n):
        p = g.uniform(lo, hi); w = wmin * (A['wide'] / wmin) ** (g.random() ** 1.35); c = int(g.choice(len(pal), p=pw)); L = .3 * pal[c][0] + .6 * pal[c][1] + .1 * pal[c][2]; a = math.log(max(L, .08) / .52) * g.uniform(.5, 1.25) + g.normal(0, .22)
        if w < 2.6 * wmin and L > .6: a += g.uniform(.2, 1.5)        # hair-thin and bright: an edge that catches every lamp
        i0, i1 = np.searchsorted(u, (p - 3.2 * w, p + 3.2 * w)); 
        if i1 - i0 < 1: continue
        d = np.abs(u[i0:i1] - p) / w; s = np.exp(-d * d * 1.2) if g.random() < A['soft'] else np.clip((1.08 - d) / .22, 0, 1); e = np.clip(env[i] * 1.7 - .35, 0, 1)[:, None] * s[None]
        F[:, i0:i1] += a * e; T[:, i0:i1] += e[..., None] * np.array(pal[c]); W[:, i0:i1] += e
    return np.exp(np.clip(F * CALM, -1.3, .95)), T / W[..., None], np.clip(W, 0, 1)

def levels():
    """depths of the rings of points, and which measured average belongs to each"""
    top = row_z(1910) - 4.7; cut = [row_z(1650) - 4, row_z(-600) - 4]; z = [top, cut[0] + 18, cut[0] - 18, cut[1] + 25, cut[1] - 25, Z_BOTTOM + 3.]; z = sorted(set(z) | {q for q in np.arange(-150, Z_BOTTOM + 60, -80.) if min(abs(q - r) for r in z) > 35} | {Z_BOTTOM + q for q in (9., 18., 32., 60.)}, reverse=True)
    return np.array(z), ages(np.array(z))
def blur(b, u, w):
    """soft along the wall: running mean, twice, over w metres of outline"""
    for _ in range(2): c = np.concatenate([np.zeros((len(b), 1)), np.cumsum((b[:, 1:] + b[:, :-1]) / 2 * np.diff(u), 1)], 1); lo, hi = np.maximum(u - w, u[0]), np.minimum(u + w, u[-1]); f = lambda q: np.stack([np.interp(q, u, r) for r in c]); b = (f(hi) - f(lo)) / np.maximum(hi - lo, 1e-6)
    return b
def paint(Z, ud, R0=None, R1=None):
    """colour of the smooth walls: outline, depths, (depths, points, 3)"""
    P = outline(); xs = -HALF + PX * (np.arange(int(2 * HALF / PX)) + .5); zs, age = levels(); col = np.zeros((len(zs), len(P), 3)); view = np.array([p[2] for p in P]); q = np.array([p[3] for p in P]); X = np.array([p[0] for p in P]); Y = np.array([p[1] for p in P]); lum = np.array([.30, .59, .11])
    own = [[d for d in DECS if (0 if d >= 1650 else 1 if d >= -600 else 2) == a] for a in range(3)]; true = np.zeros((len(zs), len(P), 3)); wr = truth(zs); base = np.zeros((3, len(zs), len(P))); band = np.zeros((3, len(zs)))
    for v in VIEWS:
        ix = np.nonzero(view == v)[0]
        for a in range(3):
            m = np.arange(len(zs)); B = np.stack([np.interp(q[ix], xs, (Z[f'd_{v}_{d}'] if ud == 'd' else .55 * Z[f'd_{v}_{d}'] + .75 * Z[f'u_{v}_{d}']) @ lum) for d in own[a]]); dz = np.array([row_z(d) for d in own[a]])
            if a == 0 and R0:       # the measured colour itself, moved from the light it was measured in to the light of the film
                C3 = np.stack([np.stack([np.interp(q[ix], xs, (Z[f'd_{v}_{d}'] if ud == 'd' else .55 * Z[f'd_{v}_{d}'] + .75 * Z[f'u_{v}_{d}'])[:, n]) for n in range(3)], -1) * (table(row_z(d) + 1., R1) / table(row_z(d) + 1., R0)) for d in own[a]])
                for r in np.nonzero(wr > 0)[0]: f = np.clip(np.interp(-zs[r], -dz, np.arange(len(dz))), 0, len(dz) - 1); i = min(int(f), len(dz) - 2); true[r, ix] = C3[i] * (1 - f + i) + C3[i + 1] * (f - i)
            for r in m: f = np.clip(np.interp(-zs[r], -dz, np.arange(len(dz))), 0, len(dz) - 1); i = min(int(f), len(dz) - 2); base[a, r, ix] = B[i] * (1 - f + i) + B[i + 1] * (f - i)
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]); wall = (view == 'N') & (np.abs(X) <= 35.5); front = wall & (Y < GAP - .08) & (np.abs(Y - 42.85) > 1e-6) & (np.abs(Y - 42.6) > 1e-6); deep = np.where(front, 1 - .70 * np.clip((Y - 41.0) / (GAP - 41.0), 0, 1) ** .8, 1.)
    parts = [('N', wall, arc, None, None, False)] + [(v, (view == v) & ~wall, arc, None, None, True) for v in VIEWS]
    for a in range(3):
        A = AGE[a]; lamp = np.array(A['lamp']); m = np.nonzero(age[a] > 0)[0]; lk, fill = lanes(a); gx = np.interp(X, LX, np.arange(10)); full = np.zeros(len(X))
        for i, j in fill: full = np.where(wall & (X > LX[i]) & (X < LX[j]), np.minimum(1, np.minimum(X - LX[i], LX[j] - X) / 1.6), full)      # two neighbours melt into one wide band
        xl = np.array([-35.5, -29., -22.5, -16., -9.5, -3., 3., 9.5, 16., 22.5, 29., 35.5]); lanek = np.where(wall, sum(lk[i] * np.interp(X, [LX[i] - 3.6, LX[i] - 2.7, LX[i] + 2.7, LX[i] + 3.6], [0, 1, 1, 0]) for i in range(10)) + .7 * (np.abs(X) < 3), 1.)
        for nm, mask, u, lo, hi, side in parts:
            ix = np.nonzero(mask)[0]; ix = ix[np.argsort(u[ix], kind='stable')]; uu = u[ix]; g = rng('strands', nm, a, ud); F, T, W = strands(g, uu, zs[m], A, side, uu[0], uu[-1])
            fr = front[ix][None, :, None] if not side else np.zeros((1, len(ix), 1), bool); tint = np.where(fr, np.array(A['drum']), np.array(A['gap'])); k = np.where(fr[..., 0], A['k'][0] * (1. if ud == 'd' else 1.25), A['k'][1] * ((3.0 if ud == 'd' else 5.5) if side else 1. if ud == 'd' else 3.0))
            tint = tint * (1 - .7 * W[..., None]) + T * .7 * W[..., None]; tint = tint / (tint @ lum)[..., None] ** .6
            b = base[a][np.ix_(m, ix)] * k * deep[ix]; b = blur(b, uu, .22); band[a, m] = b[:, front[ix]].mean(1) if not side else band[a, m]; q = band[a, m][:, None]; b = (np.sqrt(b ** 2 + (GAPS * q) ** 2) * (1 - full[ix]) + 1.05 * q * full[ix]) * np.maximum(lanek[ix], .8 * full[ix])
            cols = np.stack([wave((nm, a, int(q)), zs[m]) for q in np.arange(14)]); w = np.interp(uu, np.linspace(uu[0], uu[-1], 14), np.arange(14)); i = np.minimum(w.astype(int), 12); f = w - i; f = f * f * (3 - 2 * f); lane_ = cols[i] * (1 - f)[:, None] + cols[i + 1] * f[:, None]
            if a == 0: soft = F ** .6; soft /= soft.mean(1)[:, None]; true[np.ix_(m, ix)] *= soft[..., None]
            col[np.ix_(m, ix)] += (b * F * lane_.T * age[a, m][:, None])[..., None] * tint * lamp
    for q in lamps():       # every lamp line lights the wall beside it
        r2 = (X - q[0]) ** 2 + (Y - q[1]) ** 2; near = np.nonzero(r2 < 64)[0]; e = (.5 / (r2[near] + .5)) * np.clip(1 - r2[near] / 64, 0, 1) ** 2; col[:, near] += ((band * age).sum(0) * wave(('lamp', q[5]), zs) * q[3] * SKIRT * 3)[:, None, None] * e[None, :, None] * lampcol(q, age)[:, None]
    if R0: col = col * (1 - wr)[:, None, None] + true * wr[:, None, None]
    return P, zs, age, col * low(zs, .05)[:, None, None]

def round_(d): return .22 + 1.5 * np.maximum(np.cos(d), 0) ** 3      # a round pipe: one soft highlight, dark flanks
def floorlight(x, y): d = np.minimum(np.maximum(43.3 - y, 0), 70.); return (.0025 + .003 * np.exp(-d / 20.))[..., None] * np.array((1., .74, .50))      # rock floor: light from the foot of the wall of years
GLOW = 2.5     # how bright the drawn-out lamps are; everything else stays under a third of it
def lines(zs, age, near=0, R1=None):
    """lamps and pipes that stand in front of the walls: (x, y, radius, (depths, 3) light, angle of the highlight or None for lamps, how solid). x, y, radius: numbers or one per depth"""
    L = []; wr = truth(zs)
    for q in lamps():
        lt = lampcol(q, age) * (GLOW * q[3] * low(zs) * wave(('lamp', q[5]), zs))[:, None]
        if q[6] is None or R1 is None: L.append((q[0], q[1], q[2], lt, None, 1 - wr)); continue
        L.append((q[0] + (q[6][0] - q[0]) * wr, q[1] + (q[6][1] - q[1]) * wr, q[2] + (LINE - q[2]) * wr, lt * (1 - wr)[:, None] + reallamp(zs, q[7], R1) * wr[:, None], None, np.ones(len(zs)) if q[3] else np.minimum(1, wr * 3)))
    g = rng('lamplines'); lamp = np.tensordot(age.T, np.array([A['lamp'] for A in AGE]), 1)
    def pipe(x, y, r, k, face=-math.pi / 2, pal=None, most=9.):
        P_ = [[np.array(c) for c, _ in A['pal']] for A in AGE]; pick = [int(g.choice(len(A['pal']), p=[q for _, q in A['pal']])) for A in AGE]; b = [min(k * float(g.lognormal(-.2, .6)), most) for _ in AGE]; L.append((x, y, r, np.tensordot(age.T, np.array([(P_[a][pick[a]] if pal is None else np.array(pal)) * b[a] for a in range(3)]), 1) * lamp * low(zs)[:, None] * wave(('pipe', len(L)), zs, .25)[:, None], face + float(g.uniform(-.9, .9)), 1 - wr))
    for sx in (-1, 1):
        for i in range(6):
            for _ in range(4): pipe(sx * (3 + 6.5 * i) + float(g.uniform(-.62, .62)), float(g.uniform(41.7, 42.9)), .012 * float(g.uniform(1, 8)) ** 1.1, .13)
            pipe(sx * (3 + 6.5 * i) + float(g.uniform(-.6, .6)), 42.05, .018, .28); pipe(sx * (3 + 6.5 * i) + float(g.uniform(-2.2, 2.2)), 40.6, .012, .20)
        for q in (1.45, 1.45, 2.94, .78): pipe(sx * q + float(g.uniform(-.1, .1)), 44.3, .02 * float(g.uniform(1, 5)), .18)
    for xy, rot, us in SIDES:
        at = lambda u, d: (xy[0] + math.cos(rot) * u + math.sin(rot) * d, xy[1] + math.sin(rot) * u - math.cos(rot) * d)
        for u in g.uniform(-34 if len(us) > 2 else -6.5, 34 if len(us) > 2 else 6.5, 16 if len(us) > 2 else 5): pipe(*at(u, float(g.uniform(.6, 1.5))), .03 * float(g.uniform(1, 9)), .085, rot - math.pi / 2)
    # close to the camera, so that they slide against the wall when it sways: rails and chain of the counterweight, a cable, two pipes
    for x, y, r, k, c in NEAR[near:]: pipe(x, y, r, k, -math.pi / 2 - .5 * (x > 0) + .5 * (x < 0), c)
    return L
NEAR = [(2.34, 32.28, .095, .34, (.78, .75, .70)), (6.06, 32.28, .095, .28, (.78, .75, .70)), (4.20, 33.0, .10, .16, (.46, .36, .28)), (-1.75, 34.6, .022, .30, (.80, .78, .72)), (-3.55, 35.6, .085, .22, (.52, .46, .40)), (-3.86, 35.75, .045, .30, (.70, .66, .60))]

def material(line, colour):
    m = bpy.data.materials.new('smearline' if line else 'smear'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear(); m.cycles.emission_sampling = 'NONE'
    def mm(op, a, b):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'light'; k = N.new('ShaderNodeValue'); k.name = 'gain'; st = k.outputs[0]
    e = N.new('ShaderNodeEmission'); L.new(at.outputs['Color'], e.inputs[0]); L.new(st, e.inputs[1]); t = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeMixShader'); f = N.new('ShaderNodeValue'); f.name = 'fade'; L.new(mm('MULTIPLY', f.outputs[0], at.outputs['Alpha']), x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); dg = N.new('ShaderNodeGroup'); dg.node_tree = bpy.data.node_groups['hazenow']; de = N.new('ShaderNodeEmission'); L.new(dg.outputs['Color'], de.inputs[0]); dx = N.new('ShaderNodeMixShader'); L.new(dg.outputs['Fac'], dx.inputs[0]); L.new(e.outputs[0], dx.inputs[1]); L.new(de.outputs[0], dx.inputs[2]); L.new(dx.outputs[0], x.inputs[2]); m['nohaze'] = 1; o = N.new('ShaderNodeOutputMaterial'); L.new(x.outputs[0], o.inputs[0]); return m

def sheet(name, xy, zs, col, mat, c, closed=True, solid=None):
    """a strip pulled along z. xy: n points, zs: m heights, col: m x n x 3"""
    xy = np.asarray(xy, float); xy = np.repeat(xy[None], len(zs), 0) if xy.ndim == 2 else xy; m, n = xy.shape[:2]; V = np.concatenate([xy, np.repeat(np.asarray(zs, float)[:, None, None], n, 1)], 2).reshape(-1, 3); i = np.arange(m - 1)[:, None] * n; j = np.arange(n if closed else n - 1)[None]; k = (j + 1) % n; F = np.stack([i + j, i + k, i + n + k, i + n + j], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.materials.append(mat); a = me.attributes.new('light', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([np.asarray(col, np.float32).reshape(-1, 3), np.ones((n * m, 1), np.float32) if solid is None else np.repeat(np.asarray(solid, np.float32), n)[:, None]], 1).ravel()); return add(name, me, c)

def make(seg, c, R0, R1):
    """returns pose(t, gain) or None when the averages do not exist yet"""
    if not os.path.exists(FILE): print('[well] no smear.npz: run well/bake.py'); return None
    ud = 'u' if seg == 'rise' else 'd'; P, zs, age, col = paint(np.load(FILE), ud, R0, R1)
    dg = dustgroup(); dynval(dg, 'nodes["k"].outputs[0].default_value'); ms, ml = material(0, None), material(1, None); objs = [sheet('smear', [p[:2] for p in P], zs, col, ms, c)]
    q = np.linspace(-60, 60, 61); X, Y = np.meshgrid(q, q[::-1]); fl = sheet('smearfloor', [(x, 0) for x in q], q, floorlight(X, Y), ms, c, False); co = np.stack([X, Y, np.full(X.shape, Z_BOTTOM - 2.5)], -1).reshape(-1, 3); fl.data.vertices.foreach_set('co', co.astype(np.float32).ravel()); fl.data.update(); objs.append(fl)
    w = np.arange(12) * math.pi / 6
    for i, (x, y, r, lt, hi, al) in enumerate(lines(zs, age, 3 if ud == 'u' else 2, R1)):
        x, y, r = [np.broadcast_to(np.asarray(q, float), len(zs))[:, None] for q in (x, y, r)]; objs.append(sheet(f'smearline{i}', np.stack([x + r * np.cos(w)[None], y + r * np.sin(w)[None]], -1), zs, lt[:, None] * (np.ones(12) if hi is None else round_(w - hi))[None, :, None], ml, c, True, al))
    real = [o for o in c.objects if o.name.split('_')[0] in ('cells', 'far', 'slot', 'cornR', 'cornL', 'sideR', 'sideL') and o.name.split('_')[-1][:1] in 'DEF'] + [o for o in c.objects if o.name.startswith('opp_') and any(f'{w_}{k}' in o.name for w_ in ('sideR', 'cornL', 'cornR') for k in 'DEF')]
    if ud == 'd':       # the counterweight's own rails have no light on them down here: a lit rail of the same size closes over each
        n = 14; e = (np.arange(n) + .5) / n; front = np.interp(e, [0, .10, .16, .36, .44, .50, .78, .86, 1.], [.50, .62, .30, .22, .34, 1.15, 1.30, .60, .40]); g = rng('lit rails')
        for sx, x in ((-1, 2.34), (1, 6.06)):
            x0, x1 = sorted((x + sx * .16, x - sx * .11)); y0, y1 = 32.12, 32.48; f = front if sx < 0 else front[::-1]; pts = [(x0 + (x1 - x0) * q, y0) for q in e] + [(x1, y0 + (y1 - y0) * q) for q in (.02, .5, .98)] + [(x1 - (x1 - x0) * q, y1) for q in (.05, .95)] + [(x0, y1 - (y1 - y0) * q) for q in (.02, .3, .6, .98)]; sh = np.concatenate([f, [.4, .25, .2], [.1, .1], [.2, .32, .42, .55]])
            warm = np.tensordot(age.T, np.array([A['lamp'] for A in AGE]), 1); lt = warm * np.array((.78, .75, .70)) * (.26 * low(zs) * wave(('rail', sx), zs, .25))[:, None]; objs.append(sheet(f'smearrail{sx}', pts, zs, lt[:, None] * sh[None, :, None], ml, c, True, 1 - truth(zs)))
    print(f'[well] smear: {len(P)} x {len(zs)}, {len(real)} objects give way to it', flush=True); nodes = []
    for m in (ms, ml): nt = m.node_tree; [dynval(nt, f'nodes["{k}"].outputs[0].default_value') for k in ('fade', 'gain')]; nodes.append((nt.nodes['fade'].outputs[0], nt.nodes['gain'].outputs[0]))
    [dynval(o, 'hide_render') for o in objs + real]
    def pose(t, g):
        k = fade(t); dg.nodes['k'].outputs[0].default_value = dust(t)
        for i, (f, q) in enumerate(nodes): f.default_value = k; q.default_value = g
        for o in objs: o.hide_render = k <= 0
        for o in real: o.hide_render = k >= 1
    return pose
