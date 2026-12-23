"""The bottom of time (stone, lamp, niche, counterweight) and the hatch shaft under the road. Owner: deep.
build(seg) for 'stone' 'rise' 'dive' (bottom) and 'fall' 'up' (shaft); pose(t) moves chain, counterweight, flames, falling grit.
Everything at the bottom hangs on one empty, 'deep_root', whose height is the rock floor; all numbers below are metres above that floor."""
from stage import *
import timeline as tl
ZB = Z_BOTTOM; S = {}
V3 = lambda *a: np.array(a, np.float32)

# ================================================================== noise in numpy (repeatable, works on millions of points)
def _h(i, s):
    """integer cells (n,3) -> random number 0..1"""
    with np.errstate(over='ignore'):
        h = i[:, 0].astype(np.uint32) * np.uint32(374761393) + i[:, 1].astype(np.uint32) * np.uint32(668265263) + i[:, 2].astype(np.uint32) * np.uint32(2246822519) + np.uint32((s * 3266489917) & 0xffffffff)
        h ^= h >> np.uint32(15); h *= np.uint32(2246822519); h ^= h >> np.uint32(13); h *= np.uint32(3266489917); h ^= h >> np.uint32(16)
    return h.astype(np.float32) * np.float32(1 / 4294967296.)
def vn(p, s=0):
    """smooth value noise, -1..1"""
    i = np.floor(p); f = (p - i).astype(np.float32); i = i.astype(np.int32); f = f * f * f * (f * (f * 6 - 15) + 10); g = 1 - f; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + (f[:, 0] if a else g[:, 0]) * (f[:, 1] if b else g[:, 1]) * (f[:, 2] if c else g[:, 2]) * _h(i + np.array([a, b, c], np.int32), s)
    return r * 2 - 1
def fbm(p, freq, octaves=4, s=0, gain=.5):
    q = np.asarray(p, np.float32) * freq; r = 0; g = 1.
    for o in range(octaves): r = r + g * vn(q + 13.7 * o, s + o); q = q * 2.03; g *= gain
    return r
def facet(p, size, s=0, slope=.3, stretch=(1, 1, 1)):
    """broken or hewn stone: every cell is its own tilted plane. Returns an offset in metres"""
    q = np.asarray(p, np.float32) / (size * V3(*stretch)); i = np.floor(q).astype(np.int32); n = len(q); near = np.full(n, 9e9, np.float32); num = np.zeros(n, np.float32); den = np.full(n, 1e-12, np.float32)
    for turn in (0, 1):
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for c in (-1, 0, 1):
                    k = i + np.array([a, b, c], np.int32); d = q - k - np.stack([_h(k, s + 1), _h(k, s + 2), _h(k, s + 3)], 1); r = (d * d).sum(1)
                    if not turn: near = np.minimum(near, r); continue
                    m = np.nonzero(r < near + .22)[0]
                    if not len(m): continue
                    k, d = k[m], d[m]; w = np.exp(-42 * (r[m] - near[m])); off = d[:, 0] * (_h(k, s + 4) * 2 - 1) + d[:, 1] * (_h(k, s + 5) * 2 - 1) + d[:, 2] * (_h(k, s + 6) * 2 - 1) + (_h(k, s + 7) - .5) * .7; num[m] += w * off; den[m] += w
    return num / den * size * slope
def sst(x, a, b): k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def sd_box(p, c, half, r=0., rz=0.):
    q = p - V3(*c)
    if rz: cs, sn = math.cos(rz), math.sin(rz); q = np.stack([q[:, 0] * cs + q[:, 1] * sn, -q[:, 0] * sn + q[:, 1] * cs, q[:, 2]], 1)
    q = np.abs(q) - V3(*half) + r; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def sd_ell(p, c, rad): q = (p - V3(*c)) / V3(*rad); k0 = np.linalg.norm(q, axis=1); k1 = np.linalg.norm(q / V3(*rad), axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)

# ================================================================== meshes
def attr(me, name, v): a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, np.float32).ravel()); return a
def vnormals(V, F):
    n = np.zeros_like(V, dtype=np.float64); a, b, c, d = (V[F[:, k]] for k in (0, 1, 2, -1)); fn = np.cross(c - a, d - b) if F.shape[1] == 4 else np.cross(b - a, c - a)
    for k in range(F.shape[1]):
        for j in range(3): n[:, j] += np.bincount(F[:, k], fn[:, j], len(V))
    return (n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]).astype(np.float32)
def subdiv(V, F, extra=None):
    """each quad into four; also interpolates extra columns"""
    if extra is not None: V = np.concatenate([V, extra], 1)
    n = len(V); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e.sort(1); key = e[:, 0].astype(np.int64) * n + e[:, 1]; u, inv = np.unique(key, return_inverse=True); a, b = u // n, u % n
    m = (V[a] + V[b]) / 2; c = V[F].mean(1); E = (inv.reshape(4, -1) + n).T; C = np.arange(len(F)) + n + len(u); q = [np.stack([F[:, k], E[:, k], C, E[:, k - 1]], 1) for k in range(4)]
    V = np.concatenate([V, m, c]).astype(np.float32); return (V, np.concatenate(q)) if extra is None else (V[:, :3], np.concatenate(q), V[:, 3:])
def used(V, F): u, i = np.unique(F, return_inverse=True); return u, i.reshape(F.shape)
def iso(fn, lo, hi, h):
    """surface of a distance function in a box, as quads that face outwards"""
    import openvdb as vdb
    ax = [np.arange(lo[k], hi[k] + h / 2, h, dtype=np.float32) for k in range(3)]; X = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); d = np.concatenate([fn(X[i:i + 400000]) for i in range(0, len(X), 400000)]).reshape([len(a) for a in ax])
    g = vdb.FloatGrid(3 * h); g.copyFromArray(np.clip(d, -3 * h, 3 * h).astype(np.float32)); P, Q = g.convertToQuads(0.0); V = (np.asarray(P, np.float32) * h + V3(*lo)).astype(np.float32); F = np.asarray(Q).astype(np.int32)
    n = vnormals(V, F); e = h * .5; k = np.linspace(0, len(V) - 1, 400).astype(int)
    if np.mean(fn(V[k] + n[k] * e) - fn(V[k] - n[k] * e)) < 0: F = F[:, ::-1]
    return V, F
def disc_grid(n):
    """square grid folded onto the unit disc: rho, angle, quads"""
    a = np.linspace(-1, 1, n); x, y = np.meshgrid(a, a, indexing='ij'); x, y = x.ravel(), y.ravel(); m = np.abs(x) > np.abs(y); r = np.where(m, x, y); s = np.where(m, y, x); r_ = np.where(np.abs(r) < 1e-9, 1e-9, r); ph = np.where(m, math.pi / 4 * s / r_, math.pi / 2 - math.pi / 4 * s / r_); ph = np.where(r < 0, ph + math.pi, ph)
    i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel(); return np.abs(r), ph, np.stack([i, i + n, i + n + 1, i + 1], 1)
def tube(P, r, seg=10, close=False, cap=True):
    P = np.asarray(P, float); n = len(P); T = np.gradient(P, axis=0) if not close else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T[0], (0, 0, 1.)); u = u if np.linalg.norm(u) > 1e-3 else np.cross(T[0], (0, 1., 0)); U = []
    for t in T: u = u - t * (u @ t); u /= np.linalg.norm(u); U.append(u)
    U = np.array(U); W = np.cross(T, U); a = np.arange(seg) * 2 * math.pi / seg; r = np.broadcast_to(np.asarray(r, float), (n,))
    V = (P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None])).reshape(-1, 3); m = n if close else n - 1; i, j = np.arange(m)[:, None], np.arange(seg)[None]; i2, j2 = (i + 1) % n, (j + 1) % seg
    F = [tuple(q) for q in np.stack(np.broadcast_arrays(i * seg + j, i * seg + j2, i2 * seg + j2, i2 * seg + j), -1).reshape(-1, 4)]
    if cap and not close: F += [tuple(range(seg - 1, -1, -1)), tuple(range((n - 1) * seg, n * seg))]
    return V, F
def rot(rx=0, ry=0, rz=0): return np.array(Euler((rx, ry, rz)).to_matrix())
def put(part, loc=(0, 0, 0), R=None): v = np.asarray(part[0], float); return (v @ np.asarray(R).T if R is not None else v) + np.asarray(loc, float), part[1]
def rock(key, size=1.0, flat=(1, 1, 1), n=26, sub=3, rough=1.0):
    """one broken piece of rock: the space inside a few random planes, with chipped edges. About 6*4^sub points"""
    g = rng('rock', key); N = g.normal(size=(n, 3)); N /= np.linalg.norm(N, axis=1)[:, None]; d = g.uniform(.62, 1.0, n)
    v, f = box(2, 2, 2); V, F = v.astype(np.float32), f.astype(np.int32)
    for _ in range(sub): V, F = subdiv(V, F)
    V = V / np.linalg.norm(V, axis=1)[:, None]; dot = np.maximum(V @ N.T, 1e-3); r = -np.log(np.exp(-22 * d[None] / dot).sum(1)) / 22; r = np.clip(r, .3, 1.35); V = V * r[:, None]; n0 = vnormals(V, F)
    V = V + n0 * (facet(V + 7.7 * (sum(map(ord, str(key))) % 13), .42, 3, .16 * rough) + .020 * rough * fbm(V, 6, 3, 5))[:, None]; return (V * V3(*flat) * size).astype(np.float32), F

# ================================================================== materials
class Mt:
    """short way to write a node tree"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); s.out = s.n('OutputMaterial'); s.tc = s.n('TexCoord'); s.P = s.tc.outputs['Object']; s.h = None; s.m.cycles.emission_sampling = 'NONE'
    def n(s, kind, **kw):
        nd = s.nt.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(nd, k, v)
        return nd
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        elif isinstance(v, tuple) and sock.type == 'RGBA': sock.default_value = (*v, 1)[:4]
        else: sock.default_value = v
    def m2(s, op, a, b=0., c=None, clamp=False):
        nd = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None: s.set(nd.inputs[i], v)
        return nd.outputs[0]
    def mul(s, a, b): return s.m2('MULTIPLY', a, b)
    def add(s, a, b): return s.m2('ADD', a, b)
    def sub(s, a, b): return s.m2('SUBTRACT', a, b)
    def inv(s, a): return s.m2('SUBTRACT', 1., a)
    def at(s, name, inst=False): return s.n('Attribute', attribute_name=name, attribute_type='INSTANCER' if inst else 'GEOMETRY').outputs['Fac']
    def vec(s, scale, v=None, off=(0, 0, 0)):
        nd = s.n('Mapping'); s.set(nd.inputs[0], v or s.P); nd.inputs['Scale'].default_value = (scale,) * 3 if isinstance(scale, (int, float)) else scale; nd.inputs['Location'].default_value = off; return nd.outputs[0]
    def noise(s, scale, detail=3., rough=.55, v=None, warp=0., color=False):
        nd = s.n('TexNoise'); s.set(nd.inputs['Vector'], v or s.P)
        for k, x in (('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', warp)): nd.inputs[k].default_value = x
        return nd.outputs[1 if color else 0]
    def vor(s, scale, v=None, feature='F1', out=0, rnd=1.):
        nd = s.n('TexVoronoi', feature=feature); s.set(nd.inputs['Vector'], v or s.P); nd.inputs['Scale'].default_value = scale; nd.inputs['Randomness'].default_value = rnd; return nd.outputs[out]
    def ss(s, x, a, b, lo=0., hi=1.):
        nd = s.n('MapRange', interpolation_type='SMOOTHSTEP')
        for i, v in enumerate((x, a, b, lo, hi)): s.set(nd.inputs[i], v)
        return nd.outputs[0]
    def mix(s, f, a, b):
        nd = s.n('Mix', data_type='RGBA'); s.set(nd.inputs[0], f); s.set(nd.inputs[6], a); s.set(nd.inputs[7], b); return nd.outputs[2]
    def lerp(s, f, a, b): return s.ss2(f, a, b)
    def ss2(s, f, a, b):
        nd = s.n('Mix', data_type='FLOAT'); s.set(nd.inputs[0], f); s.set(nd.inputs[2], a); s.set(nd.inputs[3], b); return nd.outputs[0]
    def bump(s, h, depth, strength=1.):
        """depth in metres for height 0..1; several calls add up"""
        nd = s.n('Bump'); nd.inputs['Strength'].default_value = strength; nd.inputs['Distance'].default_value = depth; s.set(nd.inputs['Height'], h)
        if s.h: s.nt.links.new(s.h, nd.inputs['Normal'])
        s.h = nd.outputs[0]
    def done(s, col, rough, metal=0., coat=None, spec=None, sheen=None):
        b = s.n('BsdfPrincipled'); s.set(b.inputs['Base Color'], col); s.set(b.inputs['Roughness'], rough); s.set(b.inputs['Metallic'], metal)
        if s.h: s.nt.links.new(s.h, b.inputs['Normal'])
        if coat is not None: s.set(b.inputs['Coat Weight'], coat); b.inputs['Coat Roughness'].default_value = .09; b.inputs['Coat IOR'].default_value = 1.33
        if spec is not None: s.set(b.inputs['Specular IOR Level'], spec)
        s.b = b; s.nt.links.new(b.outputs[0], s.out.inputs[0]); return s.m
MATS = {}
def M(name):
    m = MATS.get(name)
    if m is None or m.name not in bpy.data.materials: MATS[name] = m = globals()['m_' + name]()
    return m

def m_rock(gain=1.):
    """bedrock: black, damp, sooty above the lamp, pale dust where the scratching happens. Attributes: cav (hollows), wet, soot, dust"""
    s = Mt('deep_rock'); cav, wet, soot, dust = (s.at(k) for k in ('cav', 'wet', 'soot', 'dust')); a, b, c = s.noise(1.3, 4, .6, warp=.6), s.noise(11., 5, .62), s.noise(75., 4, .65); grain = s.vor(420.)
    col = s.mix(s.ss(a, .38, .64), (.0165, .0156, .0148), (.044, .040, .036)); col = s.mix(s.ss(b, .52, .70), col, (.070, .064, .057)); col = s.mix(s.mul(s.ss(b, .30, .44, 1., 0.), .7), col, (.0105, .0100, .0095)); col = s.mix(s.mul(s.ss(grain, .10, .32, 1., 0.), .32), col, (.125, .112, .095))
    if gain != 1: h = s.n('HueSaturation'); h.inputs['Value'].default_value = gain; s.set(h.inputs['Color'], col); col = h.outputs[0]
    wv = s.mul(s.sub(s.noise(2.6, 5, .6), .5), .34); vein = 0.
    for nx, ny, nz, d, w in ((.38, .30, .87, .93, .0035), (-.62, .25, .74, 1.62, .005), (.80, -.2, .56, .41, .0022)):
        dt = s.n('VectorMath', operation='DOT_PRODUCT'); s.set(dt.inputs[0], s.P); dt.inputs[1].default_value = (nx, ny, nz); q = s.m2('PINGPONG', s.add(s.sub(dt.outputs['Value'], d), wv), 1.15); vein = s.m2('MAXIMUM', vein, s.ss(q, w * .4, w * 1.6, 1., 0.))
    vein = s.mul(vein, s.ss(b, .40, .56)); col = s.mix(s.mul(vein, .8), col, (.30, .27, .225))      # thin quartz veins
    rust = s.mul(s.ss(s.noise(3.3, 5, .6, warp=.8), .60, .75), .45); col = s.mix(rust, col, (.078, .046, .027)); col = s.mix(s.mul(s.ss(cav, -.2, -.9), .75), col, (.010, .009, .0085))
    w = s.ss(s.add(wet, s.mul(s.sub(b, .5), .9)), .35, .62); col = s.mix(s.mul(w, .62), col, s.mix(.5, col, (.004, .0035, .003)))
    so = s.ss(s.add(soot, s.mul(s.sub(b, .5), .8)), .18, .75); col = s.mix(s.mul(so, .93), col, (.0062, .0056, .0052)); du = s.ss(s.add(dust, s.mul(s.sub(c, .5), .9)), .30, .85); col = s.mix(s.mul(du, .8), col, (.285, .262, .228))
    r = s.ss2(w, s.ss2(b, .60, .88), s.ss(c, .3, .75, .13, .34)); r = s.ss2(so, r, .82); r = s.ss2(du, r, .95)
    s.bump(s.noise(38., 5, .62), .0050); s.bump(c, .0016); s.bump(grain, .00035); return s.done(col, r, 0., spec=.5)
DRIP = (-.215, 32.695); DRIPS = (36.0, 37.0)      # where and when a drop lands in the puddle: on the second, like the clock
def m_pool():
    """the puddle in front of the lamp: rings run out from each drop. 'tau' is the time since the last one"""
    s = Mt('deep_pool'); v = s.n('Value'); v.name = 'tau'; v.outputs[0].default_value = 9.; tau = v.outputs[0]; d = s.n('VectorMath', operation='DISTANCE'); s.set(d.inputs[0], s.P); d.inputs[1].default_value = (*DRIP, 0); sp = s.n('SeparateXYZ'); s.set(sp.inputs[0], s.P); xy = s.n('CombineXYZ'); s.set(xy.inputs[0], sp.outputs[0]); s.set(xy.inputs[1], sp.outputs[1]); s.set(d.inputs[0], xy.outputs[0]); r = d.outputs['Value']
    front = s.mul(tau, .26); wave = s.m2('SINE', s.mul(s.sub(r, front), 520.)); env = s.mul(s.ss(s.m2('ABSOLUTE', s.sub(r, s.mul(front, .82))), .0, .030, 1., 0.), s.m2('EXPONENT', s.mul(tau, -3.2))); s.bump(s.mul(wave, env), .0011); s.bump(s.noise(9., 2), .0004); return s.done((.0025, .0022, .002), .03, 0., spec=.20)      # almost black: only the flame is bright enough to show in it
def m_water(): s = Mt('deep_water'); s.bump(s.noise(9., 2), .0006); return s.done((.006, .005, .0045), .035, 0., spec=.55)
def m_slab():
    """the river stone. Attributes: dep (how deep in a scratch), fre (how fresh it is), rim"""
    s = Mt('deep_slab'); dep, fre, pol = s.at('dep'), s.at('fre'), s.at('pol'); a, b, c = s.noise(6., 5, .6, warp=.5), s.noise(42., 5, .62), s.noise(260., 3, .6); band = s.noise(1., 5, .55, v=s.vec((5., 5., 46.), off=(1.3, .2, .7)))
    col = s.mix(s.ss(a, .34, .66), (.118, .113, .104), (.215, .206, .188)); col = s.mix(s.mul(s.ss(band, .52, .66), .45), col, (.120, .111, .100)); col = s.mix(s.mul(s.ss(b, .60, .74), .40), col, (.30, .28, .245)); col = s.mix(s.mul(s.ss(s.vor(520.), .05, .24, 1., 0.), .45), col, (.060, .054, .048))
    wv = s.mul(s.sub(s.noise(13., 5, .62), .5), .030)
    for nx, nz, d, w, k in ((.42, .91, .049, .0011, .62), (.50, .87, -.071, .0006, .5), (-.88, .47, .066, .0005, .4)):      # quartz veins: straight, as they are in river stones
        dt = s.n('VectorMath', operation='DOT_PRODUCT'); s.set(dt.inputs[0], s.P); dt.inputs[1].default_value = (nx, 0, nz); q = s.m2('ABSOLUTE', s.add(s.sub(dt.outputs['Value'], d), wv)); col = s.mix(s.mul(s.ss(q, w * .5, w * 1.5, 1., 0.), s.ss(b, .36, .52, 0., k)), col, (.40, .375, .33))
    stain = s.mul(s.ss(s.noise(3.6, 5, .62, v=s.vec(1., off=(5, 5, 2))), .52, .72), .55); col = s.mix(stain, col, (.115, .078, .048)); col = s.mix(s.mul(pol, .35), col, (.105, .090, .072))      # hands have darkened it
    old = s.mix(s.ss(c, .35, .7), (.040, .034, .028), (.115, .100, .084)); new = s.mix(s.ss(c, .3, .7), (.42, .395, .350), (.60, .57, .515)); g = s.ss(dep, .05, .42); f2 = s.ss(s.add(fre, s.mul(s.sub(b, .5), .5)), .1, .9); col = s.mix(g, col, s.mix(f2, old, new))
    r = s.ss2(b, .46, .66); r = s.ss2(pol, r, .40); r = s.ss2(g, r, .88); s.bump(b, .0011); s.bump(c, .00042); s.bump(s.vor(330.), .00020); return s.done(col, r, 0., spec=.42)
def m_flint():
    s = Mt('deep_flint'); a = s.noise(16., 5, .6, warp=1.); cort = s.at('cort'); b = s.noise(120., 4, .6); col = s.mix(s.ss(a, .36, .68), (.016, .015, .0155), (.075, .066, .058)); col = s.mix(s.ss(s.add(cort, s.mul(s.sub(b, .5), .7)), .45, .65), col, (.44, .40, .33)); s.bump(b, .00012); s.bump(s.noise(1., 3, .5, v=s.vec((210, 210, 60))), .00012); return s.done(col, s.ss2(cort, .20, .85), 0., spec=.6)
def m_clay():
    """pinched by hand, fired in a wood fire, soaked with oil, black at the spout. Attributes: soot, oil"""
    s = Mt('deep_clay'); soot, oil = s.at('soot'), s.at('oil'); a, b, c = s.noise(22., 5, .6), s.noise(110., 5, .65), s.vor(700.); col = s.mix(s.ss(a, .35, .66), (.125, .066, .040), (.185, .108, .066)); col = s.mix(s.mul(s.ss(a, .54, .70), .6), col, (.090, .058, .042)); col = s.mix(s.mul(s.ss(c, .05, .2, 1., 0.), .5), col, (.24, .19, .145))
    o = s.ss(s.add(oil, s.mul(s.sub(b, .5), .7)), .3, .7); col = s.mix(s.mul(o, .62), col, (.030, .0145, .0075)); k = s.ss(s.add(soot, s.mul(s.sub(a, .5), .9)), .25, .75); col = s.mix(s.mul(k, .95), col, (.0032, .0028, .0026)); s.bump(b, .0007); s.bump(a, .0016)
    return s.done(col, s.ss2(o, s.ss2(k, .74, .62), .24), 0., spec=.5)
def m_oil(): s = Mt('deep_oil'); return s.done((.0085, .0030, .0008), .015, 0., spec=.6)
def m_wick(): s = Mt('deep_wick'); a = s.noise(1., 3, .6, v=s.vec((900, 900, 200))); h = s.at('hot'); s.bump(a, .0006); m = s.done(s.mix(h, (.16, .11, .065), (.004, .004, .004)), .9); s.set(s.b.inputs['Emission Color'], (1., .20, .03)); s.set(s.b.inputs['Emission Strength'], s.mul(s.m2('POWER', h, 4.), 2.2)); return m
def flame_mat(name, col0, col1, col2, gain, power, lo, hi, tip):
    """thin glowing shell: brightness follows the length of the view ray through it, so it looks like a volume but has no noise"""
    s = Mt(name); s.m['nohaze'] = 1; z = s.at('up'); lw = s.n('LayerWeight'); lw.inputs[0].default_value = .5; k = s.m2('POWER', s.inv(lw.outputs['Facing']), power); k = s.mul(k, s.inv(s.n('NewGeometry').outputs['Backfacing'])); k = s.mul(k, s.mul(s.ss(z, lo, hi), s.ss(z, tip, 1.0, 1., 0.)))
    c = s.mix(s.ss(z, .08, .34), col0, s.mix(s.ss(z, .45, .97), col1, col2)); e = s.n('Emission'); s.set(e.inputs[0], c); s.set(e.inputs[1], s.mul(k, gain)); t = s.n('BsdfTransparent'); a = s.n('AddShader'); s.nt.links.new(e.outputs[0], a.inputs[0]); s.nt.links.new(t.outputs[0], a.inputs[1]); s.nt.links.new(a.outputs[0], s.out.inputs[0]); return s.m
def m_fl_body(): return flame_mat('deep_fl_body', (1., .34, .06), (1., .60, .22), (1., .36, .075), 24., 1.7, .04, .36, .50)
def m_fl_halo(): return flame_mat('deep_fl_halo', (1., .30, .05), (1., .34, .07), (1., .22, .035), 2.6, 1.2, .05, .40, .30)
def m_fl_blue(): return flame_mat('deep_fl_blue', (.09, .20, 1.), (.16, .24, 1.), (.2, .25, 1.), .55, .9, -.1, .12, .16)
def m_chip():
    s = Mt('deep_chip'); a, b = s.noise(9., 4, .6), s.noise(90., 4, .6); i = s.n('ObjectInfo').outputs['Random']; col = s.mix(s.ss(a, .35, .65), (.050, .045, .040), (.15, .135, .115)); col = s.mix(s.ss(i, .55, .60), col, (.27, .25, .215)); s.bump(b, .0008); return s.done(col, s.ss2(b, .55, .85))
def m_rubble():
    s = Mt('deep_rubble'); i = s.n('ObjectInfo').outputs['Random']; a, b, c = s.noise(2.2, 5, .62), s.noise(9., 5, .64), s.noise(46., 4, .62); col = s.mix(s.ss(a, .36, .64), (.026, .0235, .0215), (.070, .060, .050)); col = s.mix(s.ss(b, .54, .72), col, (.125, .108, .090)); col = s.mix(s.mul(s.ss(i, .55, .9), .5), col, (.105, .088, .070)); w = s.ss(s.add(b, s.mul(i, .25)), .62, .72)
    s.bump(b, .05); s.bump(c, .014); return s.done(s.mix(s.mul(w, .5), col, (.012, .011, .010)), s.ss2(w, .80, .24), 0., spec=.5)
def m_iron():
    """old cast and forged iron: scale, rust, soot, grease; bright only where it rubs. Attributes: edge, rub, cav"""
    s = Mt('deep_iron'); edge, rub = s.at('edge'), s.at('rub'); a, b, c = s.noise(.9, 5, .62, warp=.5), s.noise(6.5, 6, .66), s.noise(48., 5, .65); st = s.noise(1., 5, .6, v=s.vec((5., 5., .9)))
    col = s.mix(s.ss(a, .36, .64), (.034, .032, .031), (.074, .069, .064)); rst = s.ss(s.add(s.add(s.mul(b, .52), s.mul(st, .20)), s.mul(a, .42)), .56, .70); col = s.mix(s.mul(rst, .80), col, s.mix(s.ss(c, .32, .68), (.058, .025, .013), (.135, .060, .027)))
    lime = s.mul(s.ss(s.noise(1., 4, .6, v=s.vec((11., 11., .8), off=(4, 1, 2))), .63, .76), s.ss(a, .42, .58)); col = s.mix(s.mul(lime, .40), col, (.27, .24, .20))
    wear = s.ss(s.add(edge, s.mul(s.sub(b, .5), 1.5)), .66, .98); br = s.m2('MAXIMUM', s.mul(wear, .65), s.ss(s.add(rub, s.mul(s.sub(c, .5), .8)), .3, .7)); col = s.mix(br, col, (.20, .18, .16)); r = s.ss2(rst, s.ss2(b, .42, .62), .86); r = s.ss2(br, r, .32)
    s.bump(b, .0035); s.bump(c, .0011); s.bump(s.vor(130.), .0005); met = s.ss2(rst, .85, .10); return s.done(col, r, s.ss2(br, s.mul(met, s.inv(lime)), 1.), spec=.5)
def m_link():
    s = Mt('deep_link'); w = s.at('rub'); i = s.n('ObjectInfo').outputs['Random']; v = s.n('VectorMath', operation='ADD'); s.set(v.inputs[0], s.P); cx = s.n('CombineXYZ'); s.set(cx.inputs[0], s.mul(i, 37.)); s.set(v.inputs[1], cx.outputs[0]); P = v.outputs[0]; b, c = s.noise(7., 5, .64, v=P), s.noise(55., 4, .62, v=P)
    col = s.mix(s.ss(b, .42, .62), (.045, .040, .037), s.mix(s.ss(c, .3, .7), (.066, .029, .015), (.150, .070, .035))); br = s.ss(s.add(w, s.mul(s.sub(b, .5), .8)), .35, .75); col = s.mix(br, col, (.38, .35, .31)); s.bump(b, .004); s.bump(c, .0012); return s.done(col, s.ss2(br, .62, .30), s.ss2(br, .5, 1.))

# ================================================================== helpers for objects
def cut_above(m, z):
    """makes a material end at a height"""
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs['Surface'].links[0].from_socket; g, sp, th, tr, mx = (nt.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'SeparateXYZ', 'Math', 'BsdfTransparent', 'MixShader')); th.operation = 'GREATER_THAN'; th.inputs[1].default_value = z; th.name = 'cut'
    nt.links.new(g.outputs['Position'], sp.inputs[0]); nt.links.new(sp.outputs[2], th.inputs[0]); nt.links.new(th.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
def ob(name, V, F, mat, loc=(0, 0, 0), R=None, smooth=True, at=None, sharp=None, parent=None):
    F = np.asarray(F) if isinstance(F, np.ndarray) else F
    me = mesh('deep_' + name, V, F, smooth)
    for k, v in (at or {}).items(): attr(me, k, v)
    if sharp: me.set_sharp_from_angle(angle=sharp)
    o = add('deep_' + name, me, S['c'], loc, R, None, M(mat) if isinstance(mat, str) else mat); o.parent = parent or S['root']; return o
def copies(name, src, mats, props=None): o = scatter('deep_' + name, src, mats, S['c'], props); o.parent = S['root']; return o
def light(name, pos, **k): o = lamp('deep_' + name, S['c'], pos, **k); o.parent = S['root']; return o
def cached(fn, *a):
    """heavy meshes are kept in out/cache under a name made from the code that builds them"""
    import inspect, zlib
    src = ''.join(inspect.getsource(f) for f in (fn, _h, vn, fbm, facet, iso, subdiv, rock_sdf, disp)) + repr(a) + repr((SH, FLAME)); p = f'{ROOT}/out/cache/deep_{fn.__name__}_{zlib.crc32(src.encode()):08x}.npz'
    if os.path.exists(p):
        with np.load(p) as z: return [z[k] for k in z.files]
    r = fn(*a); os.makedirs(os.path.dirname(p), exist_ok=True); q = f'{p}.{os.getpid()}.npz'; np.savez(q, *r); os.replace(q, p); return r
def tick(w, _t=[0]): print(f'[deep] {w} {time.time() - _t[0] if _t[0] else 0:.1f} s', flush=True); _t[0] = time.time()

# ================================================================== the place: shelf, niche, ground
SH = .90                                   # height of the shelf
FLAME = (-.292, 32.835, .9340)              # foot of the flame
CW = (4.2, 33.0)
def rock_sdf(p):
    w = p + V3(.17, .17, .12) * np.stack([fbm(p, .85, 3, 11), fbm(p, .85, 3, 21), fbm(p, .85, 3, 31)], 1); x, y, z = p.T; calm = 1 - sst(np.maximum(np.abs(x - CW[0]) - 1.6, np.abs(y - CW[1]) - 1.6), 0, .8)
    d = z - (.13 * fbm(p * V3(1, 1, .2), .5, 3, 41) + .02) * (1 - calm)
    for c, h, r, rz in (((0, 41., 1.5), (60, 6.0, 2.5), .4, 0), ((-.12, 34.15, -.1), (1.62, 1.58, SH + .085), .10, .05), ((-1.98, 34.35, 1.2), (.62, 1.2, 1.75), .3, .18), ((1.50, 34.7, .8), (.44, .85, 1.0), .25, -.22), ((-.3, 34.85, 3.15), (2.3, 1.15, .72), .35, .06)): d = smin(d, sd_box(w, c, h, r, rz), .20)
    cave = smax(sd_ell(w, (.08, 33.95, 1.72), (1.34, 1.16, 1.0)), SH + .012 * fbm(p, 1.7, 2, 45) - z, .03); top = SH + .010 * fbm(p, 1.7, 2, 45) * sst(np.hypot(p[:, 0] + .12, (p[:, 1] - 32.9) * 1.6), .28, .75); work = np.maximum(sd_box(p, (-.02, 33.05, SH + .75), (1.02, 1.05, .80), .10), top - z); return smax(smax(d, -cave, .07), -work, .035)
def disp(p, n):
    """relief on top of the rough shape: layers, breaks, chisel marks; smoother where people worked for a year"""
    x, y, z = p.T; q = (p - V3(-.03, 32.90, .92)) * V3(1, 1.25, 1.2); worn = np.exp(-(q * q).sum(1) / .50 ** 2) * sst(n[:, 2], .5, .85); steep = 1 - sst(np.abs(n[:, 2]), .5, .9)
    hew = np.clip(1.25 - np.linalg.norm((p - V3(.08, 33.95, 1.72)) / V3(1.5, 1.3, 1.15), axis=1), 0, .35) / .35 * sst(n[:, 2], .9, .6)
    t = (p @ V3(.10, -.22, .97) + .06 * fbm(p, 1.1, 2, 51)) / .125; k = np.floor(t); f = t - k; lay = lambda j: _h(np.stack([j, j * 0 + 3, j * 0], 1).astype(np.int32), 52) - .5
    lam = lay(k) * sst(f, 0, .14) + lay(k - 1) * (1 - sst(f, 0, .14)); a, b, e = facet(p, .34, 61, .46), facet(p, .105, 62, .30), facet(p @ rot(.5, .9, .2).T.astype(np.float32), .060, 63, .24, (1, 1, 2.2)) * sst(z, 1.0, 1.25); fine = fbm(p, 24, 3, 71)
    pool = np.exp(-(((x + .20) / .17) ** 2 + ((y - 32.70) / .062) ** 2) ** 1.5) * sst(n[:, 2], .6, .8)
    level = np.maximum.reduce([np.exp(-(((x - FLAME[0] + .053) ** 2 + (y - FLAME[1] - .024) ** 2) / .080 ** 2) ** 2), np.exp(-((x / .10) ** 2 + ((y - 32.93) / .07) ** 2) ** 2), np.exp(-(((x - .205) / .062) ** 2 + ((y - 32.845) / .05) ** 2) ** 2)]) * sst(n[:, 2], .5, .8)
    d = .085 * lam * steep * (1 - .8 * hew) + a * (1 - .6 * worn) * (1 - .4 * hew) + b * (1 - .55 * worn) * (1 - .6 * hew) + e * hew + (facet(p, .036, 64, .34) + facet(p, .0145, 66, .26)) * (1 - .55 * worn) + .0035 * fine * (1 - .55 * worn) - .013 * pool; d = d * (1 - level) - .001 * level
    cav = np.clip((b * (1 - hew) + e * hew) / .012 + fine * .5, -2, 2); return d, cav
def niche_mesh(q):
    V, F = iso(rock_sdf, (-4.4, 30.4, -.5), (7.8, 36.6, 4.8), .046); N = vnormals(V, F); c = V[F].mean(1); lo, hi = V.min(0) + .08, V.max(0) - .08; keep = ((c > lo) & (c < hi)).all(1); F, c = F[keep], c[keep]
    r = np.linalg.norm((c - V3(-.05, 32.9, .95)) * V3(1, 1, 1.0), axis=1); lev = np.digitize(-r, [-3.0, -1.45, -.72, -.36]) + 1 - q; lev = np.where((c[:, 1] > 35.3) | (c[:, 2] > 3.4) & (c[:, 1] > 34.6), 0, lev); Vs, Fs, Ns, n = [], [], [], 0
    for l in np.unique(lev):
        u, f = used(V, F[lev == l]); v, nn = V[u], N[u]
        for _ in range(max(int(l), 0)): v, f, nn = subdiv(v, f, nn)
        Vs.append(v); Fs.append(f + n); Ns.append(nn); n += len(v)
    V, F, N = np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns); k = np.ascontiguousarray(V).view(np.dtype((np.void, 12))).ravel(); _, i, inv = np.unique(k, return_index=True, return_inverse=True); V, N, F = V[i], N[i], inv.ravel()[F].astype(np.int32); N /= np.linalg.norm(N, axis=1)[:, None]
    out = [disp(V[j:j + 300000], N[j:j + 300000]) for j in range(0, len(V), 300000)]; d = np.concatenate([o[0] for o in out]); cav = np.concatenate([o[1] for o in out]); V = V + N * d[:, None]; x, y, z = V.T
    big = fbm(V, .9, 3, 81); st = fbm(V * V3(5, 5, .5), 1, 3, 82); up = z - FLAME[2]; h = np.hypot(x - FLAME[0], (y - FLAME[1] - .35 * np.clip(up, 0, 1.6)))
    soot = np.exp(-(h / (.13 + .42 * np.maximum(up, 0))) ** 2) * sst(up, .02, .25) * 1.1 + .55 * sst(z, 1.7, 2.5) * np.exp(-((x + .1) / 1.2) ** 2) * (y > 33.2); near = np.exp(-(((x - .01) / .23) ** 2 + ((y - 32.895) / .10) ** 2) ** 1.2) * sst(z, .80, .86) * (z < 1.02)
    wet = .32 + .45 * big + .30 * st * (1 - sst(np.abs(N[:, 2]), .5, .9)) + .75 * np.exp(-(((x + .20) / .30) ** 2 + ((y - 32.63) / .16) ** 2)) - .9 * near - .35 * np.exp(-((x + .05) ** 2 + (y - 33.0) ** 2) / .30 ** 2)
    return V.astype(np.float32), F, cav, wet, soot, near * 1.15
def far_mesh():
    def fn(p):
        w = p + .5 * np.stack([fbm(p, .22, 3, 91), fbm(p, .22, 3, 92), fbm(p, .22, 3, 93)], 1); d = p[:, 2] - .35 * fbm(p * V3(1, 1, .2), .3, 3, 94) + .05; return smin(d, sd_box(w, (0, 41., 1.5), (60, 6.0, 2.7), .5), .5)
    V, F = iso(fn, (-46, -8, -1.2), (46, 45.5, 5.6), .30); N = vnormals(V, F); c = V[F].mean(1); inn = (c[:, 0] > -4.1) & (c[:, 0] < 7.5) & (c[:, 1] > 30.7) & (c[:, 1] < 36.6); ok = ~inn & (c[:, 2] > -1.0) & (c[:, 1] < 45.2); F = F[ok]; u, F = used(V, F); V, N = V[u], N[u]; V, F, N = subdiv(V, F, N); d = facet(V, .9, 95, .34) + facet(V, .30, 96, .34) + .02 * fbm(V, 5, 2, 97)
    return (V + N * d[:, None]).astype(np.float32), F, np.clip(d / .05, -2, 2), .3 + .6 * fbm(V, .5, 3, 98)
def skirt():
    """dive only: the fine rock of the niche ends at y = 36.5 and the coarse rock behind it begins there. From above one looked through the joint into nothing: a black line across the picture.
    The same coarse rock once more, .22 m lower, lies under the joint and closes it. It keeps away from the hollow of the niche, so nothing of it is seen from the front"""
    def fn(p):
        w = p + .5 * np.stack([fbm(p, .22, 3, 91), fbm(p, .22, 3, 92), fbm(p, .22, 3, 93)], 1); d = p[:, 2] - .35 * fbm(p * V3(1, 1, .2), .3, 3, 94) + .05; return smin(d, sd_box(w, (0, 41., 1.5), (60, 6.0, 2.7), .5), .5)
    V, F = iso(fn, (-5.6, 29.6, -1.2), (9.0, 38.6, 5.6), .20); N = vnormals(V, F); c = V[F].mean(1); x, y, z = c.T; ok = (x > -5.3) & (x < 8.7) & (y > 29.9) & (y < 38.2) & (z > -1.) & ((z > 2.9) | (y > 35.9) | (x < -3.2) | (x > 6.6)); F = F[ok]; u, F = used(V, F); V, N = V[u], N[u]; V, F, N = subdiv(V, F, N); d = facet(V, .9, 95, .34) + facet(V, .30, 96, .34) + .02 * fbm(V, 5, 2, 97)
    return (V + N * (d - .22)[:, None]).astype(np.float32), F, np.clip(d / .05, -2, 2), .3 + .6 * fbm(V, .5, 3, 98)
def foot():
    """dive only: bare rock behind the lowest rows, all round the Well. The streaks of the wall fade out at 34.9 and there are no real rows so far down: one looked into nothing, a black band with a straight edge over the ground.
    It stands 1.8 m behind the face of the wall, is hardly lit and takes the same haze as the ground"""
    a, c = 46.8, 36.8; P = np.array([(c, a), (-c, a), (-a, c), (-a, -c), (-c, -a), (c, -a), (a, -c), (a, c), (c, a)], float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, L[-1], 176); xy = np.stack([np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1])], 1); zs = np.r_[np.arange(-1.6, 40, 1.2), np.arange(40, 201, 4.)]; n, m = len(q), len(zs)
    V = np.concatenate([np.repeat(xy[None], m, 0), np.repeat(zs[:, None, None], n, 1)], 2).reshape(-1, 3).astype(np.float32); d = fbm(V, .22, 3, 121); V[:, :2] *= (1 + .016 * np.clip(d, -1, 1))[:, None]; i, j = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing='ij'); k = (i * n + j).ravel(); return V, np.stack([k, k + 1, k + n + 1, k + n], 1), np.clip(d, -2, 2), .3 + .6 * fbm(V, .5, 3, 98)
def front_ground():
    """the floor goes on to the front wall of the Well: the same ground as far_mesh(), but only a sheet. Without it one looks into nothing there during the dive"""
    X, Y = np.meshgrid(np.arange(-60, 60.1, .6), np.arange(-66, -6.9, .6), indexing='ij'); n, m = X.shape; V = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1).astype(np.float32)
    for _ in range(3): V[:, 2] = .35 * fbm(V * V3(1, 1, .2), .3, 3, 94) - .05
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); k = (i * m + j).ravel(); d = facet(V, .9, 95, .34); V[:, 2] += d - .10 * sst(V[:, 1], -9.5, -7.5); return V, np.stack([k, k + m, k + m + 1, k + 1], 1), np.clip(d / .05, -2, 2), .3 + .6 * fbm(V, .5, 3, 98)
def spark():
    """the oil lamp seen from kilometres above: a small warm light in the dust. It is a soft disc that always faces the camera, adds light only to the picture and lights nothing"""
    s = Mt('deep_spark'); s.m['nohaze'] = 1; r = s.at('r'); v = []
    for n in ('amp', 'glow', 'tight'): x = s.n('Value'); x.name = n; x.outputs[0].default_value = 0.; v.append(x.outputs[0])
    r2 = s.mul(r, r); g = s.mul(s.m2('EXPONENT', s.mul(s.mul(r2, v[2]), -1.)), v[0]); h = s.mul(s.m2('POWER', s.m2('SUBTRACT', 1., r2, clamp=True), 4.), v[1]); e = [s.n('Emission'), s.n('Emission')]; s.set(e[0].inputs[0], (1., .64, .28)); s.set(e[0].inputs[1], g); s.set(e[1].inputs[0], (1., .40, .11)); s.set(e[1].inputs[1], h)
    t = s.n('BsdfTransparent'); a = [s.n('AddShader'), s.n('AddShader')]; s.nt.links.new(e[0].outputs[0], a[0].inputs[0]); s.nt.links.new(e[1].outputs[0], a[0].inputs[1]); s.nt.links.new(a[0].outputs[0], a[1].inputs[0]); s.nt.links.new(t.outputs[0], a[1].inputs[1]); s.nt.links.new(a[1].outputs[0], s.out.inputs[0]); MATS['spark'] = s.m
    q, ph, f = disc_grid(41); o = ob('spark', np.stack([q * np.cos(ph), q * np.sin(ph), 0 * q], 1), f, 'spark', at=dict(r=q)); o.parent = None; ghost(o); dyn(o); [dynval(s.nt, f'nodes["{n}"].outputs[0].default_value') for n in ('amp', 'glow', 'tight')]; S['spark'] = (o, *v)
def pose_spark(t):
    """a bright point 3 to 4 pixels wide at 33.0 (1080p) that hardly grows, and round it a wide faint glow as big as the lit ground. Both give way to the real light between 34.5 and 35.1.
    The disc hangs on the line from the camera to the lamp, 25 m in front of the camera: there it is small and no wall can cut a piece out of it"""
    import cam
    o, amp, glow_, tight = S['spark']; p, _, fov = cam.state(t); at = Vector((FLAME[0], FLAME[1], ZB + FLAME[2])); v = p - at; d = v.length; v /= d; up = d - min(25., .6 * d); f = 960 / math.tan(math.radians(fov) / 2); R = math.hypot(8., 3.4 * f / d); c = 1.35 + 1.15 * ease(t, 33.2, 34.8)      # radius of the glow and half width of the point, in pixels
    k = R * (d - up) / f; o.location = at + v * up; o.rotation_quaternion = v.to_track_quat('Z', 'Y'); o.scale = (k, k, k); tight.default_value = .5 * (R / c) ** 2; b = ease(t, 32.2, 33.0) * (1 - ease(t, 34.5, 35.15)); amp.default_value = .24 * math.exp(2.1 * ease(t, 32.9, 34.6)) * b; glow_.default_value = .012 * math.exp(2.6 * ease(t, 33.2, 34.6)) * b
def shore(lev):
    """the edge of the puddle: the rock there is broken up a little so that the water line wanders, a lip holds the water, a dark wet rim runs round it and grains lie half in it. Farther than 5 cm from the water nothing changes"""
    me = bpy.data.objects['deep_niche'].data; n = len(me.vertices); V = np.empty(3 * n, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); k = np.nonzero((np.abs(V[:, 0] + .20) < .42) & (np.abs(V[:, 1] - 32.70) < .20) & (np.abs(V[:, 2] - lev) < .06))[0]; W = V[k]; N = np.empty(3 * n, np.float32); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)[k]
    rho = np.hypot((W[:, 0] + .20) / .225, (W[:, 1] - 32.70) / .090) + .16 * fbm(W, 13, 3, 612); lampfree = sst(np.hypot(W[:, 0] + .315, W[:, 1] - 32.865), .062, .085); m = (1 - sst(rho, 1.15, 1.5)) * (1 - sst(np.abs(W[:, 2] - lev), .018, .042)) * lampfree
    W = W + N * ((.017 * fbm(W, 15, 3, 610) + .008 * fbm(W, 48, 3, 611)) * m)[:, None]; lip = lev + .007 * sst(rho, .84, 1.0) + .004 * fbm(W, 30, 3, 613); a = sst(rho, .82, .96) * (1 - sst(rho, 1.2, 1.5)) * lampfree; W[:, 2] = np.where(W[:, 2] < lip, W[:, 2] * (1 - a) + lip * a, W[:, 2]); V[k] = W; me.vertices.foreach_set('co', V.ravel()); me.update()
    rim = (1 - sst(W[:, 2] - lev, .004, .010 + .007 * np.clip(.5 + fbm(W, 26, 3, 614), 0, 1))) * (1 - sst(rho, 1.12, 1.35)) * lampfree
    for nm, to in (('wet', 1.25), ('dust', 0.), ('cav', -1.2)): at = me.attributes[nm].data; v = np.empty(n, np.float32); at.foreach_get('value', v); v[k] = v[k] * (1 - rim) + to * rim; at.foreach_set('value', v)
    g = rng('shore'); e = W[(np.abs(W[:, 2] - lev) < .0035) & (rho < 1.2)]; b = W[(lev - W[:, 2] > .002) & (lev - W[:, 2] < .009) & (rho < 1.)]; src = [ob(f'grain{i}', *rock(('grain', i), 1, (1, .8, .65), 12, 2, .8), 'rubble' if i < 2 else 'chip', sharp=.7) for i in range(3)]; G = [[], [], []]
    for pts, cnt, lo in ((e, 110, .0022), (b, 16, .0045)):
        for i in g.integers(0, max(len(pts), 1), cnt if len(pts) else 0): z = float(np.clip(lo * math.exp(abs(g.normal(0, .75))), .002, .013)); G[int(g.choice(3, p=(.45, .40, .15)))].append(Matrix.Translation(tuple(pts[i] + (g.normal(0, .002), g.normal(0, .002), z * .15))) @ Euler(tuple(g.uniform(0, 6.28, 3))).to_matrix().to_4x4() @ Matrix.Scale(z, 4))
    [copies(f'shore{i}', src[i], G[i]) for i in range(3)]; print(f'[deep] shore: water at {lev:.3f}, {len(e)} points on the water line, {sum(map(len, G))} grains')
def place(q=0):
    V, F, cav, wet, soot, dust = cached(niche_mesh, q); ob('niche', V, F, 'rock', at=dict(cav=cav, wet=wet, soot=soot, dust=dust)); tick(f'niche {len(V) / 1e6:.2f} M')
    V, F, cav, wet = cached(far_mesh); z = np.zeros(len(V)); ob('ground', V, F, 'rock', at=dict(cav=cav, wet=wet, soot=z, dust=z)); tick(f'ground {len(V) / 1e6:.2f} M'); V, F, cav, wet = front_ground(); z = np.zeros(len(V)); ob('ground2', V, F, 'rock', at=dict(cav=cav, wet=wet, soot=z, dust=z))
    if S['seg'] == 'dive':
        for nm, (V, F, cav, wet) in (('skirt', cached(skirt)), ('foot', foot())): z = np.zeros(len(V)); ob(nm, V, F, 'rock', at=dict(cav=cav, wet=wet, soot=z, dust=z))
        tick(f'skirt {len(V) / 1e6:.2f} M')
    if S['seg'] == 'dive': spark()
    a = np.linspace(0, 2 * math.pi, 40); g = np.array([h for h, _ in ground_z([(-.20 + .215 * math.cos(q), 32.70 + .085 * math.sin(q), 1.2) for q in a])]); lev = float(np.percentile(g, 12)) - .001; print('[deep] pool level', round(lev, 4), 'rock', g.min().round(4), g.max().round(4))
    shore(lev); r, ph, f = disc_grid(24); ob('pool', np.stack([-.20 + .27 * r * np.cos(ph), 32.70 + .108 * r * np.sin(ph), np.full(len(r), lev)], 1), f, 'pool'); nt = M('pool').node_tree; S['tau'] = nt.nodes['tau'].outputs[0]; dynval(nt, 'nodes["tau"].outputs[0].default_value'); S['drops'] = []
    for i, th in enumerate(DRIPS): v, f = revolve([(.0001, -.0034), (.0021, -.0024), (.0029, -.0004), (.0022, .0018), (.0010, .0044), (.0001, .0070)], 14, 'Z'); o = dyn(ob(f'drop{i}', v, f, 'water', (*DRIP, 9.))); S['drops'].append((o, th, lev))

# ================================================================== the stone with 365 scratches
STONE = dict(at=(0., 32.985, 1.0255), lean=.40, yaw=.02, roll=-.10, R=.147)
def outline(ph): return STONE['R'] * (1 + .040 * np.cos(2 * ph + .5) + .020 * np.cos(3 * ph + 1.9) + .010 * np.cos(5 * ph + .4) + .006 * np.cos(7 * ph + 2.2))
def scratches():
    """365 strokes, one for every day, in rows that follow the shape of the stone. A moon (29 or 30 days) ends with a longer stroke and a gap"""
    g = rng('scratch'); ends = np.cumsum([29, 30] * 6)[:12]; rows = np.linspace(.1105, -.1120, 12) + g.normal(0, .0011, 12); wob = lambda i, k, f: float(vn(np.array([[i * f, k * 7.3, 1.7]]), 400 + k)[0])
    def run(sc):
        out = []; r = 0; x = None; i = 0; g = rng('scratch', 'x')
        while i < 365:
            z0 = rows[r]; hw = math.sqrt(max(.128 ** 2 - z0 ** 2, 1e-5)); lo, hi = -hw + g.uniform(.001, .009), hw - g.uniform(.001, .009); x = lo
            while x < hi and i < 365:
                last = i + 1 in ends; z = z0 * (1 - .20 * (x / .128) ** 2) + .0022 * wob(i, 1, .11) + .0009 * g.normal(); L = .0138 * (1 + .16 * wob(i, 2, .16) + .09 * g.normal()) * (1.34 if last else 1.0); lean = .10 + .16 * wob(i, 3, .07) + .055 * g.normal() + 1.1 * x * z0 / .0164 * .06
                out.append((x, z, L, lean, .00088 * (1 + .30 * wob(i, 4, .21) + .17 * g.normal()) * (1.25 if last else 1), float(np.clip(.72 + .26 * wob(i, 5, .19) + .17 * g.normal(), .30, 1.15)), i)); x += sc * .0066 * (1 + .20 * wob(i, 6, .3) + .13 * g.normal()) * (2.1 if last else 1.35 if (i % 7 == 6 and g.random() < .55) else 1); i += 1
            r += 1
            if r >= len(rows): return out, i, 9.
        return out, i, r - 1 + (x - lo) / (hi - lo)
    lo, hi = .5, 1.6
    for _ in range(24):
        sc = (lo + hi) / 2; out, i, pos = run(sc)
        if i < 365 or pos > 11.62: hi = sc
        else: lo = sc
    return run(lo)[0]
def stone_mesh(n):
    rho0, ph, F = disc_grid(n); T = .0215; hh = lambda r: T * (1 - np.clip(r, 0, 1) ** 3.0) ** .52; g = np.linspace(0, 1, 4001) ** .5; g = 1 - (1 - np.linspace(0, 1, 4001)) ** 2; al = np.concatenate([[0], np.cumsum(np.hypot(np.diff(g) * STONE['R'], np.diff(hh(g))))]); rho = np.interp(rho0 * al[-1], al, g)
    R = outline(ph); x, z = rho * R * np.cos(ph), rho * R * np.sin(ph); P0 = np.stack([x, 0 * x, z], 1).astype(np.float32); y = -hh(rho) - .0026 * fbm(P0, 8, 3, 201) * (1 - rho ** 6) - .00022 * fbm(P0, 90, 3, 205); dep = np.zeros(len(x), np.float32); fre = np.zeros(len(x), np.float32); cut = np.zeros(len(x), np.float32)
    order = np.argsort(x, kind='stable'); xs = x[order]
    for (cx, cz, L, lean, w0, d0, i) in scratches():
        gg = rng('stroke', i); age = sst(np.array(i), 296, 364); fr = float(np.clip(age * gg.uniform(.75, 1.15) + (.35 if gg.random() < .05 else 0) * gg.random(), 0, 1))
        for k in range(int(gg.integers(2, 4))):      # nobody cuts stone in one stroke
            le = lean + gg.normal(0, .035); l = L * gg.uniform(.80, 1.06); ox, oz = cx + gg.normal(0, .00030), cz + gg.normal(0, .0006); w = w0 * gg.uniform(.62, 1.0); d = d0 * gg.uniform(.6, 1.0); bow = gg.normal(0, .0006)
            a, b = np.searchsorted(xs, (ox - .007, ox + .007)); j = order[a:b]; j = j[np.abs(z[j] - oz) < l * .62]
            if not len(j): continue
            dx, dz = x[j] - ox, z[j] - oz; s, c = math.sin(le), math.cos(le); u = (-dz * c + dx * s) / l + .5; v = dx * c + dz * s - bow * (1 - (2 * u - 1) ** 2) * 1.0; tp = sst(u, -.04, .13) * (1 - sst(u, .60, 1.05)) ** .8; e = np.stack([u * 9 + i * 3.1, v * 0 + k, v * 0], 1)
            ww = w * (.35 + .65 * tp) * (1 + .34 * vn(e.astype(np.float32), 210) + .22 * vn(P0[j] * 900, 211)); m = np.clip(1 - (np.abs(v) / np.maximum(ww, 1e-5)) ** 1.35, 0, 1) * np.clip(tp, 0, 1) * (u > -.05) * (u < 1.06) * (.80 + .35 * vn(P0[j] * 420, 212)); m = np.clip(m, 0, 1.1)
            new = m * d > cut[j]; cut[j] = np.where(new, m * d, cut[j]); dep[j] = np.maximum(dep[j], m); fre[j] = np.where(new & (m > .02), fr, fre[j])
    y = y + cut * .0021; pol = np.exp(-((rho - .93) / .10) ** 2) * .7 + .4 * np.clip(fbm(P0, 7, 3, 220), 0, 1); return np.stack([x, y, z], 1).astype(np.float32), F.astype(np.int32), dep, fre, pol
def stone(q=0):
    R = Quaternion((0, 0, 1), STONE['yaw']) @ Quaternion((1, 0, 0), -STONE['lean']) @ Quaternion((0, 1, 0), STONE['roll'])
    import inspect; global _stone_src; V, F, dep, fre, pol = cached_stone(720 if q == 0 else 420); o = ob('stone', V, F, 'slab', STONE['at'], R, at=dict(dep=dep, fre=fre, pol=pol)); S['stone'] = o
    r, ph, f = disc_grid(90); T = .0175; rr = 1 - (1 - r) ** 1.6; x, z = rr * outline(ph) * np.cos(ph), rr * outline(ph) * np.sin(ph); y = T * (1 - rr ** 3) ** .52; zz = np.zeros(len(x)); ob('stoneb', np.stack([x, y, z], 1), f[:, ::-1], 'slab', STONE['at'], R, at=dict(dep=zz, fre=zz, pol=zz + .3)); tick(f'stone {len(V) / 1e6:.2f} M')
def cached_stone(n):
    import inspect, zlib; p = f"{ROOT}/out/cache/deep_stone_{zlib.crc32((inspect.getsource(stone_mesh) + inspect.getsource(scratches) + inspect.getsource(outline) + inspect.getsource(disc_grid) + repr((STONE, n))).encode()):08x}.npz"
    if os.path.exists(p):
        with np.load(p) as z: return [z[k] for k in z.files]
    r = stone_mesh(n); os.makedirs(os.path.dirname(p), exist_ok=True); q = f'{p}.{os.getpid()}.npz'; np.savez(q, *r); os.replace(q, p); return r

# ================================================================== flame, lamp, flint, chips, the first wheel
def flame(name, foot, H, W, watt=None, parent=None, key=0, color=(1., .53, .20), near=()):
    """a small oil flame: warm body, faint halo, blue foot. The point light rides in it"""
    P = np.array([(0, .42), (.06, .66), (.16, .93), (.28, 1.), (.44, .87), (.60, .63), (.74, .40), (.86, .21), (.95, .08), (1, .004)]); u = np.linspace(0, 1, 30); r = np.interp(u, P[:, 0], P[:, 1]); r = np.convolve(np.pad(r, 2, 'edge'), [.1, .2, .4, .2, .1], 'valid'); r[-1] = .003; base = None; objs = []
    for nm, h, w, lo in (('body', 1., 1., 0.), ('halo', 1.13, 1.55, -.05), ('blue', .40, 1.12, -.03)):
        v, f = revolve(np.stack([r * W * w, (u * h + lo) * H], 1), 28, 'Z'); v = v.astype(np.float32); o = ob(f'{name}_{nm}', v, f, 'fl_' + nm, foot, parent=parent, at=dict(up=np.repeat(u, 28))); ghost(o, glossy=True, transmission=True); o.shape_key_add(name='Basis')
        z = np.clip(v[:, 2] / H, 0, 1.2)
        for kn, d in (('x', V3(1, 0, 0)), ('y', V3(0, 1, 0)), ('s', V3(.0, 0, .0)), ('w', V3(0, 0, 0))):
            k = o.shape_key_add(name=kn); e = v + d * (z ** 1.7)[:, None] * H * .30
            if kn == 's': e[:, 2] += (z ** 1.3) * H * .22
            if kn == 'w': e[:, 0] += H * .05 * np.sin(z * 7) * z; e[:, 1] += H * .04 * np.cos(z * 6) * z
            k.data.foreach_set('co', e.astype(np.float32).ravel()); k.slider_min = -2; k.slider_max = 2; dynval(o.data.shape_keys, f'key_blocks["{kn}"].value')
        objs.append(o)
    L = None
    if watt: L = light(name + '_light', (foot[0], foot[1], foot[2] + .5 * H), kind='POINT', watt=watt, size=W * 1.1, color=color); dynval(L.data, 'energy'); dyn(L); L.parent = parent or S['root']; pool = bpy.data.objects.get('deep_pool'); near = [*near, pool] if pool else near      # the puddle must mirror the flame itself, not the round light in it; the wet rock keeps its warm glints
    if watt and near:      # what touches the flame would burn out: it gets a small share of the light
        for nm, state in (('far', 'EXCLUDE'), ('near', 'INCLUDE')):
            c = bpy.data.collections.new(f'deep_{name}_{nm}'); [c.objects.link(o) for o in near]
            for co in c.collection_objects: co.light_linking.link_state = state
            if nm == 'far': L.light_linking.receiver_collection = c
            else: l2 = light(name + '_near', (foot[0], foot[1], foot[2] + .5 * H), kind='POINT', watt=watt * .11, size=W * 1.1, color=color); l2.parent = parent or S['root']; l2.visible_glossy = False; l2.light_linking.receiver_collection = c
    S['flames'].append((objs, L, watt, Vector(foot) + Vector((0, 0, .5 * H)), H, key))
def oil_lamp():
    """a pinch pot with a spout: shaped by thumbs, not by a wheel"""
    n = 150; prof = np.array([(0, .0035), (.018, .0025), (.028, .000), (.034, .003), (.0405, .012), (.0445, .022), (.0460, .0300), (.0452, .0325), (.0432, .0322), (.0415, .029), (.0385, .021), (.032, .013), (.020, .0095), (0, .009)]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]); u = np.linspace(0, d[-1], 80); p = np.stack([np.interp(u, d, prof[:, k]) for k in (0, 1)], 1)
    for _ in range(3): p[1:-1] = p[:-2] * .25 + p[1:-1] * .5 + p[2:] * .25
    def shape(r, a, z):
        g = np.exp(-(np.angle(np.exp(1j * (a - 0.0))) / .36) ** 2); hi = sst(z, .004, .030); r2 = r * (1 + .42 * g * hi + .035 * np.sin(2 * a + 1) + .02 * np.sin(5 * a)) ; z2 = z - .0045 * g * hi + .0016 * np.sin(3 * a + .7) * hi; x, y = r2 * np.cos(a), r2 * np.sin(a) * (1 - .34 * g * hi * (r > .02)); v = np.stack([x, y, z2], -1)
        q = v.reshape(-1, 3).astype(np.float32); dent = .0014 * fbm(q, 55, 2, 301) + .0006 * fbm(q, 190, 2, 302); rad = q * V3(1, 1, 0); rad /= np.maximum(np.linalg.norm(rad, axis=1), 1e-6)[:, None]; return (q + rad * dent[:, None])
    a = np.arange(n) * 2 * math.pi / n; V = shape(p[:, 0][:, None] * np.ones(n), a[None] * np.ones((len(p), 1)), p[:, 1][:, None] * np.ones(n)); i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(n), indexing='ij'); j2 = (j + 1) % n; F = np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], -1).reshape(-1, 4)[:, ::-1]
    tip = V3(.062, 0, .029); dd = np.linalg.norm(V - tip, axis=1); soot = np.exp(-(dd / .027) ** 2) * 1.35; ins = np.repeat(np.arange(len(p)) > 44, n); oil = .75 * ins + .55 * np.exp(-(np.linalg.norm((V - V3(.052, 0, .012)) * V3(1, 1, .4), axis=1) / .020) ** 2)
    ang = -.42; loc = V3(FLAME[0], FLAME[1], SH - .001) - np.array([math.cos(ang) * .0585, math.sin(ang) * .0585, 0]); R = Quaternion((0, 0, 1), ang); S['clay'] = [ob('lamp', V, F, 'clay', loc, R, at=dict(soot=soot, oil=oil))]
    r, ph, f = disc_grid(40); lev = .0215; rin = np.interp(lev, [.0095, .013, .021, .029], [.020, .032, .0385, .0415]) * 1.01; v = shape(r * rin, ph, np.full(len(r), lev)); v[:, 2] = lev + .0011 * np.exp(-(1 - r) / .05) ; S['clay'].append(ob('oil', v, f, 'oil', loc, R))
    P = [(.010, .008, .0195), (.022, .004, .0212), (.034, -.001, .0235), (.045, 0, .0275), (.0530, 0, .0305), (.0580, 0, .0335), (.0590, 0, .0385)]; P = np.array(P); t = np.linspace(0, 1, 40); T = np.linspace(0, 1, len(P)); P = np.stack([np.interp(t, T, P[:, k]) for k in range(3)], 1); V, f = tube(P, .0026 * (1 - .25 * t), 14); V = np.asarray(V); a2 = np.arctan2(V[:, 1], V[:, 2]); V += (.0005 * np.sin(np.repeat(np.arange(40), 14) * .9 + np.tile(np.arange(14), 40) * .9))[:, None] * V3(0, 1, .6); hot = sst(np.repeat(t, 14), .78, .99); S['clay'].append(ob('wick', V, f, 'wick', loc, R, at=dict(hot=hot)))
def flint():
    g = rng('flint'); V, F = rock('flint', 1, (1, 1, 1), 15, 5, 1.6); z = V[:, 0]; V = V * V3(.036, .021, .0135) * (1 - .35 * sst(z, .1, 1.1))[:, None] ** V3(0, 1, 1); q = V * V3(1, 1.4, 1.8); V = V + vnormals(V, F) * (facet(V, .0105, 331, .42) * .9)[:, None]; cort = sst(-V[:, 0], .012, .024) * .9
    def lay(name, V, F, x, y, R, cort): w = V @ np.array(Euler(R).to_matrix()).T; z = np.array([h for h, _ in ground_z([(x + a, y + b, 1.3) for a, b in ((0, 0), (.012, 0), (-.012, 0), (0, .01), (0, -.01))])]); ob(name, V, F, 'flint', (x, y, float(z.max()) - float(w[:, 2].min()) - .0012), R, at=dict(cort=cort), sharp=.5)
    lay('flint', V, F, .205, 32.845, (.12, -.06, .75), cort); V, F = rock('flint2', 1, (1, 1, .28), 14, 3, 1.3); lay('flake1', V * .0115, F, .150, 32.805, (.1, .1, 1.2), V[:, 0] * 0); lay('flake2', V * .0075, F, .262, 32.865, (.0, .2, 2.9), V[:, 0] * 0)
def ground_z(xy):
    """height of the built rock under points (looks at the finished mesh)"""
    from mathutils.bvhtree import BVHTree
    if 'bvh' not in S:
        T = []
        for n in ('deep_niche', 'deep_ground'):
            me = bpy.data.objects[n].data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); f = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', f); v = v.reshape(-1, 3); f = f.reshape(-1, 4); k = v[f[:, 0]]; m = (k[:, 1] < 35.2) & (k[:, 2] < 2.7) & (k[:, 1] > 24) & (np.abs(k[:, 0]) < 14); u, f = used(v, f[m]); T.append((v[u], f))
        n0 = len(T[0][0]); S['bvh'] = BVHTree.FromPolygons(np.concatenate([T[0][0], T[1][0]]).tolist(), np.concatenate([T[0][1], T[1][1] + n0]).tolist())
    r = []
    for x, y, z0 in xy: h = S['bvh'].ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)), 6); r.append((h[0].z, h[1]) if h[0] else (0., Vector((0, 0, 1))))
    return r
def rubble():
    g = rng('rubble'); srcs = [ob(f'chip{i}', *rock(('chip', i), 1, (1, .75, (.34, .5, .8, .28)[i % 4]), 16, 3, 1.2), 'chip', sharp=.6) for i in range(8)]; big = [ob(f'rub{i}', *rock(('rub', i), 1, (1, .8, .62), 20, 4, 1.1), 'rubble', sharp=.6) for i in range(5)]; L = {}
    def drop(kind, x, y, z0, s, sink=.25):
        k = int(g.integers(len(kind))); L.setdefault(kind[k].name, (kind[k], []))[1].append((x, y, z0, s, sink, g.uniform(0, 6.28), g.normal(0, .25), g.normal(0, .25)))
    for i in range(260): a, r = g.uniform(math.pi, 2 * math.pi) if i % 3 else g.uniform(0, 6.28), .02 + abs(g.normal(0, .11)); drop(srcs, .01 + r * 1.35 * math.cos(a), 32.945 + r * .9 * math.sin(a), 1.02 if r * math.sin(a) < 0 else 1.0, float(np.clip(.0016 * math.exp(g.normal(0, .65)), .0007, .008)))      # what 365 days of scratching leave
    for i in range(130): drop(srcs, g.uniform(-1.2, 1.1), g.uniform(32.7, 34.4), 1.5, float(np.clip(.008 * math.exp(g.normal(0, .7)), .003, .035)))
    for i in range(16): a = g.uniform(0, 6.28); drop(big, *(((-.95 + g.normal(0, .25)), 33.75 + g.normal(0, .3)) if i % 2 else (1.0 + g.normal(0, .14), 33.9 + g.normal(0, .3))), 1.6, g.uniform(.04, .13), .35)
    for i in range(420):      # around the foot of the counterweight and of the shelf
        side = g.integers(4); t = g.uniform(-1.75, 1.75); o = 1.52 + abs(g.normal(0, .28)); x, y = (CW[0] + t, CW[1] - o) if side == 0 else (CW[0] - o, CW[1] + t) if side == 1 else (CW[0] + o, CW[1] + t) if side == 2 else (g.uniform(-2, 2), 32.35 - abs(g.normal(0, .5))); s = float(np.clip(.035 * math.exp(g.normal(0, .65)), .01, .24)); drop(big if s > .05 else srcs, x, y, .8, s, .3)
    for i in range(330):
        x, y, s = g.uniform(-13, 13), g.uniform(24.5, 34), float(np.clip(.09 * math.exp(g.normal(0, .7)), .03, .7))
        if not (abs(x) < 2.1 and y > 31.6) and not (1.6 < x < 6.9 and y > 30.4): drop(big, x, y, 1.2, s, .35)
    for nm, (src, P) in L.items():
        mats = []
        for (x, y, z0, s, sink, a, b, c), (z, n) in zip(P, ground_z([(p[0], p[1], p[2]) for p in P])): q = Vector((0, 0, 1)).rotation_difference(n) @ Euler((b, c, a)).to_quaternion(); mats.append(Matrix.Translation((x, y, z + s * sink)) @ q.to_matrix().to_4x4() @ Matrix.Scale(s, 4))
        copies('heap_' + nm, src, mats)
def wheel():
    """the first wheel: hammered out of one block of stone, as high as a child, with a hole worn round"""
    R, T, h = .52, .10, .075; pr = [(h, T), (h, -T)] + [(r, -T) for r in np.linspace(h + .004, R - .03, 64)] + [(R - .012, -T + .012)] + [(R, y) for y in np.linspace(-T + .035, T - .035, 24)] + [(R - .012, T - .012)] + [(r, T) for r in np.linspace(R - .03, h, 12)]; v, f = revolve(pr, 560, 'Y'); v = v.astype(np.float32); f = np.asarray(f)[:, ::-1]
    n = vnormals(v, f); ph = np.arctan2(v[:, 2], v[:, 0]); r = np.hypot(v[:, 0], v[:, 2]); hole = np.exp(-((r - h) / .05) ** 2); d = facet(v, .15, 351, .15, (1, 2, 1)) + facet(v @ rot(0, .7, 0).T.astype(np.float32), .034, 352, .13, (1, 1, 2.6)) + .009 * fbm(v, 4, 3, 353) + .0010 * fbm(v, 45, 2, 354); d *= 1 - .8 * hole; d -= .05 * np.exp(-(((ph - 2.2) * .52 / .10) ** 2 + ((r - R) / .07) ** 2)) + .035 * np.exp(-(((ph - .35) * .52 / .07) ** 2 + ((r - R) / .05) ** 2))
    for k in range(12): a = k * math.pi / 6 + .06 * math.sin(k * 2.3); u = -v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a); w = v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a); d -= .011 * np.clip(1 - np.abs(u + .004 * np.sin(w * 60 + k)) / .011, 0, 1) * sst(w, .33, .35) * (1 - sst(w, .44, .47)) * (v[:, 1] < 0)
    if np.mean((n * v)[r > R - .005][:, [0, 2]].sum(1)) < 0: f = f[:, ::-1]; n = -n
    v = v + n * d[:, None]; cav = np.clip(d / .010, -2, 2); wt = .22 + .5 * fbm(v, 2.2, 3, 356); z = np.zeros(len(v)); ob('wheel', v, f, 'rock2', (.24, 33.86, SH + R * .90), Quaternion((0, 0, 1), -.16) @ Quaternion((1, 0, 0), -.17) @ Quaternion((0, 1, 0), .5), at=dict(cav=cav, wet=wt, soot=.45 * sst(v[:, 2], .1, .7), dust=.35 * hole))
def m_rock2(): m = m_rock(1.45); m.name = 'deep_rock2'; return m
def prop():
    V, F = rock('prop3', 1, (.165, .10, .105), 30, 5, .8); z = np.zeros(len(V)); ob('prop', V, F, 'rock2', (.02, 33.150, SH + .055), (.1, .05, .2), at=dict(cav=z, wet=z + .25, soot=.5 * sst(-V[:, 0], .0, .15), dust=z), sharp=.7)

# ================================================================== the counterweight, its rails and its chain
def rbox(sx, sy, sz, h, r, key=0, rough=0.):
    """box with worn round edges, evenly divided; also returns how close each point is to an edge (0..1)"""
    H = np.array([sx, sy, sz]) / 2; V, F, n = [], [], 0
    for ax in range(3):
        b, c = (ax + 1) % 3, (ax + 2) % 3; nb, nc = max(2, int(math.ceil(2 * H[b] / h)) + 1), max(2, int(math.ceil(2 * H[c] / h)) + 1); e = lambda k, m: np.concatenate([[-H[k], -H[k] + r * .35], np.linspace(-H[k] + r, H[k] - r, m), [H[k] - r * .35, H[k]]])
        ub, uc = np.meshgrid(e(b, nb), e(c, nc), indexing='ij'); m, q = ub.shape
        for sg in (-1, 1):
            v = np.empty((m * q, 3)); v[:, ax] = sg * H[ax]; v[:, b] = ub.ravel(); v[:, c] = uc.ravel(); i = (np.arange(m - 1)[:, None] * q + np.arange(q - 1)[None]).ravel(); f = np.stack([i, i + q, i + q + 1, i + 1], 1); V.append(v); F.append((f if sg > 0 else f[:, ::-1]) + n); n += len(v)
    V, F = np.concatenate(V), np.concatenate(F); inn = np.clip(V, -H + r, H - r); d = V - inn; l = np.linalg.norm(d, axis=1); k = (np.abs(d) > r * .3).sum(1); V = inn + d / np.maximum(l, 1e-9)[:, None] * r; near = np.sort((H - np.abs(V)) / np.maximum(r, .012), axis=1)[:, 1]; edge = np.exp(-np.maximum(near, 0) / 1.6)
    if rough: p = V + key * 3.37; nn = d / np.maximum(l, 1e-9)[:, None]; V = V + nn * (rough * fbm(p, 2.2, 4, 401) + rough * .35 * fbm(p, 14, 3, 402) - rough * 3.0 * edge * np.clip(fbm(p, 4.5, 3, 403) - .15, 0, 1))[:, None]
    return V.astype(np.float32), F.astype(np.int32), edge
class Pile:
    """collects pieces with attributes into one mesh"""
    def __init__(s): s.V, s.F, s.E, s.R, s.n = [], [], [], [], 0
    def box(s, size, at, h=.10, r=.012, R=None, rough=.0, rub=0., key=0):
        V, F, e = rbox(*size, h, r, key, rough); s.raw(V, F, at, R, e, rub)
    def raw(s, V, F, at=(0, 0, 0), R=None, edge=None, rub=0.):
        V = np.asarray(V, float); F = np.asarray(F); V = (V @ np.asarray(R).T if R is not None else V) + np.asarray(at, float); F = np.concatenate([F, F[:, 2:3]], 1) if F.shape[1] == 3 else F
        s.V.append(V); s.F.append(F + s.n); s.E.append(np.zeros(len(V)) if edge is None else edge); s.R.append(np.full(len(V), rub) if np.isscalar(rub) else rub); s.n += len(V)
    def ob(s, name, mat='iron', loc=(0, 0, 0), sharp=.55, parent=None):
        V = np.concatenate(s.V); print(f'[deep] {name}: {len(V)} points'); return ob(name, V, np.concatenate(s.F), mat, loc, at=dict(edge=np.concatenate(s.E), rub=np.concatenate(s.R)), sharp=sharp, parent=parent)
def dome(r=.05, h=.032, n=14): a = np.linspace(0, math.pi / 2, 5); v, f = revolve([(r * 1.0, 0)] + [(r * math.cos(x), h * math.sin(x) + .004) for x in a[:-1]] + [(.0008, h + .004)], n, 'Y'); v[:, 1] *= -1; return v.astype(np.float32), f
def rivets(rows, name, parent):
    """rows: (from, to, outward normal, spacing, radius)"""
    if 'dome' not in S: v, f = dome(1., .62); n = vnormals(v, f); f = f[:, ::-1] if (n * v).sum() < 0 else f; S['dome'] = ob('dome', v, f, 'iron', at=dict(edge=.55 * sst(-v[:, 1], .2, .6), rub=0 * v[:, 0]))
    g = rng('rivets', name); Ms = []
    for a, b, n, sp, r in rows:
        a, b = Vector(a), Vector(b); m = max(1, round((b - a).length / sp)); q = Vector((0, -1, 0)).rotation_difference(Vector(n))
        for i in range(m + 1):
            if g.random() < .012: continue
            s = r * g.uniform(.93, 1.07); Ms.append(Matrix.Translation(a.lerp(b, i / m) + Vector(g.normal(0, .003, 3))) @ (q @ Quaternion((0, 1, 0), g.uniform(0, 6))).to_matrix().to_4x4() @ Matrix.Scale(s, 4))
    o = scatter('deep_' + name, S['dome'], Ms, S['c']); o.parent = parent; return o
PITCH, NL, S0 = .60, 40, 19.8      # link pitch, links that are simulated, metres of slack
EYE = 5.62; BED = -6.05      # height of the eye over the foot of the block; underside of the machine's bed above it
PULL = (36.38, 37.29, 37.46)      # the slack starts to run, runs fastest, and is gone: the chain is tight .02 s before the block begins to move (tl.counterweight, 37.48)
def slack(t):
    """metres of loose chain left. The speed swells for .9 s and dies away in .17 s, both ends without a jerk"""
    a, b, c = PULL; V = S0 / ((c - a) / 2); up = lambda x, d: d * (x ** 3 - x ** 4 / 2)      # integral of the smooth step
    if t <= a: return S0
    if t >= c: return 0.
    return S0 - V * (up((t - a) / (b - a), b - a) if t < b else (b - a) / 2 + (c - b) / 2 - up((c - t) / (c - b), c - b))
def counterweight():
    cx, cy = CW; root = add('deep_cw', None, S['c'], (cx, cy, 0)); root.parent = S['root']; dyn(root); S['cw'] = root; k = Pile(); g = rng('cw'); z = .12
    k.box((3.0, 3.0, .24), (0, 0, .12), .12, .02, rough=.006); z = 4.40; riv = []; k.box((2.78, 2.78, 4.2), (0, 0, 2.3), .3, .02); rows = (.24, 1.62, 3.02, 4.40)
    for f in range(4):      # every side is six buckled plates
        A = f * math.pi / 2; Rz = rot(0, 0, A)
        for a in range(2):
            for b in range(3):
                h = rows[b + 1] - rows[b] - .014; at = Rz @ np.array([-.715 + 1.43 * a, -1.425 - g.uniform(0, .012), (rows[b] + rows[b + 1]) / 2]); V, F, e = rbox(1.41, .05, h, .035, .012, f * 6 + a * 2 + b, .002); bk = (1 - (V[:, 0] / .705) ** 2) * (1 - (V[:, 2] / h * 2) ** 2); q = V + 5.1 * f + 1.7 * a + 2.9 * b; V = V + V3(0, 1, 0) * (np.where(V[:, 1] < 0, 1, 0) * (.022 * bk * np.clip(g.normal(.5, .6), -.6, 1.4) + .010 * fbm(q, 1.6, 3, 431) + .0022 * fbm(q, 9, 3, 432)))[:, None]; k.raw(V, F, at, Rz @ rot(g.normal(0, .003), 0, g.normal(0, .003)), e)
        k.box((.24, .035, 4.1), Rz @ np.array([0, -1.462, 2.32]), .08, .010, R=Rz, rough=.0025); n_ = Rz @ np.array([0, -1., 0])
        for q in (-.075, .075): riv.append((tuple(Rz @ np.array([q, -1.480, .36])), tuple(Rz @ np.array([q, -1.480, 4.3])), tuple(n_), .145, .030))
    top = z; k.box((3.0, 3.0, .10), (0, 0, top + .05), .10, .02, rough=.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((.36, .045, top - .1), (sx * 1.335, sy * 1.482, top / 2 + .08), .09, .010, rough=.003); k.box((.045, .36, top - .1), (sx * 1.482, sy * 1.335, top / 2 + .08), .09, .010, rough=.003)
            for q in (1.24, 1.42): riv += [((sx * q, sy * 1.505, .35), (sx * q, sy * 1.505, top - .12), (0, sy, 0), .19, .036), ((sx * 1.505, sy * q, .35), (sx * 1.505, sy * q, top - .12), (sx, 0, 0), .19, .036)]
    for zz in (.40, 1.62, 3.02, 4.26):
        for sg in (-1, 1):
            k.box((3.06, .05, .30), (0, sg * 1.528, zz), .09, .010, rough=.003); k.box((.05, 3.06, .30), (sg * 1.528, 0, zz), .09, .010, rough=.003)
            for q in (-.09, .09): riv += [((-1.42, sg * 1.553, zz + q), (1.42, sg * 1.553, zz + q), (0, sg, 0), .158, .036), ((sg * 1.553, -1.42, zz + q), (sg * 1.553, 1.42, zz + q), (sg, 0, 0), .158, .036)]
    k.box((.30, 2.9, .42), (-.27, 0, top + .31), .08, .02, rough=.004); k.box((.30, 2.9, .42), (.27, 0, top + .31), .08, .02, rough=.004)      # crosshead of two beams, pin and eye
    for sy in (-1, 1): k.box((1.1, .06, .55), (0, sy * 1.2, top + .30), .08, .012, rough=.003); riv += [((-.45, sy * 1.235, top + .16 + .12 * j), (.45, sy * 1.235, top + .16 + .12 * j), (0, sy, 0), .15, .030) for j in range(3)]
    v, f = revolve([(.0, -.62), (.105, -.62), (.115, -.60), (.115, .60), (.105, .62), (.0, .62)], 28, 'X'); k.raw(v, np.asarray(f)[:, ::-1], (0, 0, top + .40), rub=.35); a = np.linspace(0, 2 * math.pi, 57)[:-1]; lo, hi = top + .40 - .205, EYE + .02; q = (hi - lo) / 2; P = np.stack([.0 * a, .20 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .75, q * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .9], 1); v, f = tube(P, .088 + .014 * np.cos(a * 2), 14, True); k.raw(v, np.array(f), (0, 0, (lo + hi) / 2), rub=.25)      # the ring hangs round the pin; its upper end holds the chain
    for sx in (-1, 1):      # guide shoes, bright where they slide
        for zz in (.62, 4.4): k.box((.10, .62, .56), (sx * 1.58, -.70, zz), .07, .012); [k.box((.22, .13, .50), (sx * 1.72, -.70 + q, zz), .06, .012, rub=.6 if abs(q) < .2 else 0.) for q in (-.185, .185)]; riv += [((sx * 1.63, -.70 + q, zz - .2), (sx * 1.63, -.70 + q, zz + .2), (sx, 0, 0), .2, .026) for q in (-.27, .27)]
    k.ob('cwblock', parent=root); rivets(riv, 'cwriv', root); S['top'] = top + .10
    # rails: from the floor to where nobody can see; braces to the wall every 8 m, like the rows
    # in the dive the track begins at z = -130.6, just over a brace: the piece before (`years`) does not have it, so nothing of it may be in the picture at 31.9 (lowest point seen there: -109 at the rails, -124 at the wall). It comes in from below at 32.2, at 84 m/s
    r = Pile(); zt, nb = (4169.6, 521) if S['seg'] == 'dive' else (4293.8, 535)
    for sx in (-1, 1):
        x = cx + sx * 1.86
        for (w, d, dx) in ((.05, .30, .10), (.17, .055, 0.)):
            zs = np.concatenate([np.arange(0, 14, .25), np.arange(14, 200, 6.), np.arange(200, zt - 10, 60.), [zt]]); c = np.array([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]); v = np.stack([np.tile(c[:, 0], len(zs)) + x + sx * dx, np.tile(c[:, 1], len(zs)) + cy - .70, np.repeat(zs, 4) - .2], 1); i, j = np.meshgrid(np.arange(len(zs) - 1), np.arange(4), indexing='ij'); f = np.stack([i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j], -1).reshape(-1, 4); r.raw(v, f, rub=.72 if w > .1 else 0.)
        for zz in np.arange(.55, 14, 1.9): r.box((.09, .52, .30), (x + sx * .16, cy - .70, zz), .1, .012)
        r.box((.62, .9, .16), (x + sx * .12, cy - .70, .06), .1, .02, rough=.004)
    S['rails'] = r.ob('rails', sharp=.6); b = Pile()
    # 3.2 m under the middle of each drum: .5 m of air to the drum, clear of its lamp. The left beam runs through the open slot to the wall, the right one ends with a plate at the front edge of the shelf (y = 42)
    for sx, q in ((-1, 12.6), (1, 9.65)): x, y = cx + sx * 2.06, cy - .7 + q / 2; b.box((.12, q, .30), (x, y, 0), .5, .01); b.box((.22, q, .03), (x, y, .16), .5, .008); b.box((.22, q, .03), (x, y, -.16), .5, .008)
    b.box((.30, .03, .44), (cx + 2.06, 41.955, 0), .3, .006)
    b.box((4.2, .12, .26), (cx, cy + 3.2, 0), .4, .01); src = b.ob('brace'); src.parent = None; copies('braces', src, [Matrix.Translation((0, 0, 8.8 + 8 * i)) for i in range(nb)])
    if S['seg'] in ('rise', 'new'):      # under the machine's bed the chain runs into an iron guide and is gone
        g_ = Pile(); v, f = revolve([(.40, .10), (.40, -.42), (.46, -.50), (.62, -.50), (.66, -.44), (.66, -.12), (.98, -.10), (1.0, -.07), (1.0, .10)], 40, 'Z'); g_.raw(v, np.asarray(f), (cx, cy, BED - ZB)); [g_.box((.20, 3.6, .34), (cx + sx * .92, cy, BED - ZB + .02), .2, .01, rough=.003) for sx in (-1, 1)]
        for i in range(12): a = i * math.pi / 6; v, f = revolve([(.0, -.17), (.030, -.17), (.036, -.16), (.036, -.09)], 6, 'Z'); g_.raw(v, np.asarray(f), (cx + .82 * math.cos(a), cy + .82 * math.sin(a), BED - ZB))
        g_.ob('guide')
    chain(); lantern('riding', (-1.24, -1.22, S['top']), root, 60., .10); lantern('riding2', (.95, .1, S['top']), root, 45., .10)
    k = Pile(); k.box((.05, .40, .05), (.66, -1.70, 4.02), .1, .006, rough=.002); k.box((.16, .03, .22), (.66, -1.565, 4.02), .06, .005, rough=.002); a_ = np.linspace(-.4, math.pi, 12); v, f = tube(np.stack([.66 + 0 * a_, -1.86 + .035 * np.cos(a_), 3.985 - .035 * np.sin(a_)], 1), .010, 8); k.raw(v, np.array([x for x in f if len(x) == 4])); k.ob('bracket', parent=root); lantern('riding3', (.66, -1.86, 3.555), root, 62., .10, [bpy.data.objects['deep_bracket']])      # it hangs from an arm on the front of the block, so that this side is never black
def link_mesh():
    n, m = 60, 18; L, W, r = .90, .56, .072; hs, R = (L - W) / 2, W / 2 - r; a = np.arange(n) * 2 * math.pi / n; per = 4 * hs + 2 * math.pi * R; P = []
    for q in np.arange(n) / n * per:
        if q < 2 * hs: P.append((R, 0, -hs + q))
        elif q < 2 * hs + math.pi * R: b = (q - 2 * hs) / R; P.append((R * math.cos(b), 0, hs + R * math.sin(b)))
        elif q < 4 * hs + math.pi * R: P.append((-R, 0, hs - (q - 2 * hs - math.pi * R)))
        else: b = (q - 4 * hs - math.pi * R) / R; P.append((-R * math.cos(b), 0, -hs - R * math.sin(b)))
    P = np.array(P); weld = np.exp(-((P[:, 2] - .02) / .028) ** 2) * (P[:, 0] > 0); rr = r * (1 + .16 * weld) - .007 * sst(np.abs(P[:, 2]), hs + R * .6, hs + R); v, f = tube(P, rr, m, True); v = np.asarray(v, np.float32); f = np.array(f); nn = vnormals(v, f)
    if np.mean((nn * (v - np.repeat(P, m, 0))).sum(1)) < 0: f = f[:, ::-1]; nn = -nn
    v = v + nn * (.0035 * fbm(v, 9, 3, 421) + .0014 * fbm(v, 40, 2, 422) + .004 * np.repeat(weld, m) * vn(v * 60, 423))[:, None]; ins = sst(np.abs(v[:, 2]), hs + .05, hs + R) * sst(-(nn * np.stack([v[:, 0], 0 * v[:, 0], v[:, 2] - np.sign(v[:, 2]) * hs], 1)).sum(1) / R, .1, .7); return v, f, ins
def simulate():
    """the slack chain is pulled up: beads on a string with weight, against the block and the floor. The same every time"""
    dt = 1 / 480; e = V3(CW[0], CW[1], EYE).astype(float); n = NL + 1; H = lambda t: EYE + NL * PITCH - slack(t); T0, T1 = PULL[0] - .05, PULL[2]
    way = np.array([e, (3.3, 33.35, 5.45), (2.45, 33.75, 5.2), (2.15, 33.8, 3.2), (2.05, 33.75, .8), (1.9, 33.2, .25), (2.2, 32.6, .25), (1.8, 32.9, .3), (2.3, 33.5, .3), (1.75, 33.9, .3), (2.0, 34.3, .3), (1.95, 34.0, .8), (2.12, 33.95, 3.0), (2.3, 33.9, 5.5), (e[0], e[1], H(T0))]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]); u = np.linspace(0, d[-1], n); X = np.stack([np.interp(u, d, way[:, k]) for k in range(3)], 1); O = X.copy(); out, ts = [], []
    def step(t, damp):
        nonlocal X, O
        v = (X - O) * damp; O = X.copy(); X = X + v; X[1:-1, 2] -= 9.81 * dt * dt; lo, hi = np.array([CW[0] - 1.62, CW[1] - 1.62]), np.array([CW[0] + 1.62, CW[1] + 1.62])
        for _ in range(40):
            X[0] = e; X[-1] = (e[0], e[1], H(t))
            for odd in (0, 1): a = X[odd:-1:2]; b = X[odd + 1::2]; D = b - a; l = np.linalg.norm(D, axis=1)[:, None]; c = D * (1 - PITCH / np.maximum(l, 1e-6)) / 2; X[odd:-1:2] = a + c; X[odd + 1::2] = b - c
        P = X[1:-1]; low = P[:, 2] < .20; P[low, 2] = .20; O[1:-1][low] = P[low] * .35 + O[1:-1][low] * .65; ins = (P[:, 0] > lo[0]) & (P[:, 1] > lo[1]) & (P[:, 0] < hi[0]) & (P[:, 1] < hi[1]) & (P[:, 2] < 5.08)
        for i in np.nonzero(ins)[0]:
            dz, dx = 5.08 - P[i, 2], P[i, 0] - lo[0]
            if dx < dz: P[i, 0] = lo[0]
            else: P[i, 2] = 5.08; O[1 + i, :2] = P[i, :2] * .5 + O[1 + i, :2] * .5
        P[:, 0] = np.where((P[:, 0] < 1.62) & (P[:, 2] < 1.7), np.maximum(P[:, 0], 1.62 - .0), P[:, 0])
    for i in range(150): step(T0, 0.)
    for i in range(3600): step(T0, .994)
    t = T0; j = 0
    while t < T1 + 1e-9:
        step(t, .9985)
        if j % 4 == 0: out.append(X.copy()); ts.append(t)
        t += dt; j += 1
    return np.array(out, np.float32), np.array(ts)
def chain():
    v, f, rub = link_mesh(); me = ob('link', v, f, 'link', at=dict(rub=rub)); me.hide_render = True; cut_above(M('link'), BED - .2) if S['seg'] in ('rise', 'new') else None; S['links'] = []; S['sim'] = cached_sim(); g = rng('links')
    for i in range(NL): o = add(f'deep_l{i}', me.data, S['c']); o.parent = S['root']; dyn(o); S['links'].append((o, (i % 2) * math.pi / 2 + g.normal(0, .05)))
    up = scatter('deep_chainup', me, [Matrix.Translation((0, 0, (i + .5) * PITCH)) @ Matrix.Rotation(((i + NL) % 2) * math.pi / 2 + g.normal(0, .05), 4, 'Z') for i in range(420)], S['c']); up.parent = S['root']; dyn(up); S['up'] = up; turns()
def cached_sim():
    import inspect, zlib; p = f'{ROOT}/out/cache/deep_sim_{zlib.crc32((inspect.getsource(simulate) + inspect.getsource(slack) + repr((PITCH, NL, S0, EYE, CW, PULL))).encode()):08x}.npz'
    if os.path.exists(p):
        with np.load(p) as z: return z['x'], z['t']
    x, t = simulate(); print('[deep] chain', x.shape, np.isfinite(x).all(), x[0].min(0), x[0].max(0), x[-1].min(0), x[-1].max(0)); os.makedirs(os.path.dirname(p), exist_ok=True); np.savez(p, x=x, t=t); return x, t
def nodes_at(t):
    """places of the chain nodes. While the last metre of slack runs out the links line up; then the chain hums, softly in and softly out, and carries the block"""
    X, T = S['sim']; h = tl.counterweight(t); l = slack(t); s = np.linspace(0, 1, NL + 1); u = t - PULL[2]
    st = np.stack([np.full(NL + 1, CW[0]), np.full(NL + 1, CW[1]), EYE + h + (NL * PITCH - l) * s], 1)
    if u > 0: a = .055 * (1 - math.exp(-u * 22)) * math.exp(-u * 5.5); st[:, 0] -= a * math.sin(u * 44) * np.sin(s * math.pi * 2); st[:, 1] += .5 * a * math.sin(u * 57) * np.sin(s * math.pi * 3)
    k = 1 - ease(l, 0., 1.4)
    if k >= 1: return st
    i = max(min(int(np.searchsorted(T, t, 'right')) - 1, len(T) - 2), 0); f = clamp((t - T[i]) / (T[i + 1] - T[i])); return (X[i] * (1 - f) + X[i + 1] * f) * (1 - k) + st * k
def turns():
    """how every link is turned at every moment of the pull. The tight chain fixes it (each link a quarter turn from its neighbour); from there it is carried back through time by the shortest turn between two moments, so no link can flip,
    not even when the loop runs through and a link changes from pointing down to pointing up"""
    T = S['sim'][1]; Z = Vector((0, 0, 1)); X = np.array([nodes_at(t) for t in T]); D = np.diff(X, axis=1); Q = np.zeros((len(T), NL, 4)); S['turnD'], S['turnQ'], S['turnT'] = D, Q, T
    for j, (_, tw) in enumerate(S['links']):
        d = Vector(D[-1, j]); q = Z.rotation_difference(d) @ Quaternion(Z, tw); Q[-1, j] = q
        for i in range(len(T) - 2, -1, -1): e = Vector(D[i, j]); q = d.rotation_difference(e) @ q; q.normalize(); Q[i, j] = q; d = e
def turn_at(t, j, d):
    T = S['turnT']; i = int(clamp(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 1)); return Vector(S['turnD'][i, j]).rotation_difference(d) @ Quaternion(S['turnQ'][i, j])
def lantern(name, at, parent, watt, size, near=()):
    """iron oil lantern: foot, four posts, hood with a ring; the flame stands free behind the bars"""
    k = Pile(); s = size; at = np.array(at, float); k.box((s * 1.7, s * 1.7, s * .22), (0, 0, s * .11), .05, .006, rough=.0015); v, f = revolve([(0, s * .22), (s * .42, s * .22), (s * .50, s * .40), (s * .40, s * .62), (s * .16, s * .70), (s * .12, s * .82), (0, s * .82)], 20, 'Z'); k.raw(v, np.asarray(f))
    for a in (-1, 1):
        for b in (-1, 1): k.box((s * .09, s * .09, s * 2.3), (a * s * .74, b * s * .74, s * 1.3), .06, .003)
    v, f = revolve([(s * .22, s * 3.25), (s * .26, s * 3.05), (s * 1.0, s * 2.55), (s * 1.2, s * 2.42), (s * 1.18, s * 2.38), (s * .98, s * 2.48), (s * .2, s * 2.98)], 4, 'Z', True); R = rot(0, 0, math.pi / 4); k.raw(v * 1.0, np.asarray(f), R=R); a = np.linspace(0, 2 * math.pi, 21)[:-1]; v, f = tube(np.stack([s * .5 * np.cos(a), 0 * a, s * 3.6 + s * .5 * np.sin(a)], 1), s * .05, 8, True); k.raw(v, np.array(f)); o = k.ob('lan_' + name, loc=at, parent=parent)
    flame('lan_' + name, tuple(at + (0, 0, s * .84)), s * 1.05, s * .19, watt, parent, key=sum(map(ord, name)), near=[o, *near])
def grit():
    """what shakes loose when the chain pulls tight and the block lifts"""
    src = bpy.data.objects['deep_chip0']; g = rng('grit'); S['grit'] = []
    for i in range(22):
        kind = i % 3; n = 46; P = g.normal(size=(n, 3)) * V3(.20, .20, .45); sz = .0035 * np.exp(g.normal(0, .55, n)); o = copies(f'grit{i}', src, [Matrix.Translation(tuple(p)) @ Euler(tuple(g.uniform(0, 6, 3))).to_matrix().to_4x4() @ Matrix.Scale(float(s), 4) for p, s in zip(P, sz)]); dyn(o)
        if kind == 0: p0, v0, t0 = (CW[0] + g.normal(0, .1), CW[1] + g.normal(0, .1), g.uniform(5.6, 9)), g.normal(0, .35, 3), 37.43 + g.uniform(0, .16)
        elif kind == 1: a = g.uniform(-1.5, 1.5); p0, v0, t0 = ((CW[0] - 1.6, CW[1] + a, g.uniform(3.5, 5.1)) if g.random() < .6 else (CW[0] + a, CW[1] - 1.6, g.uniform(3.5, 5.1))), g.normal(0, .3, 3) + (-.3, -.2, 0), 37.50 + g.uniform(0, .20)
        else: a = g.uniform(-1.5, 1.5); p0, v0, t0 = ((CW[0] - 1.58, CW[1] + a, .15) if g.random() < .6 else (CW[0] + a, CW[1] - 1.58, .15)), g.normal(0, .3, 3) + (-.7, -.5, 1.3), 37.53 + g.uniform(0, .14)
        S['grit'].append((o, Vector(p0), Vector(v0), t0))

# ================================================================== the hatch shaft: everything a city has buried, cut open (z = 92 to 60)
TC = THROAT; ZT, ZL = 92.0, 60.0
def vattr(me, name, v): a = me.attributes.new(name, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(v, np.float32).ravel())
def m_strata():
    """cut ground. Attributes: tcol (colour of the layer), brk (brickwork), con (concrete), wet, su (metres along the wall)"""
    s = Mt('deep_strata'); g = s.n('NewGeometry').outputs['Position']; s.P = g; col = s.n('Attribute', attribute_name='tcol').outputs['Vector']; brk, con, wet, su = s.at('brk'), s.at('con'), s.at('wet'), s.at('su'); a, b, c = s.noise(.55, 5, .62), s.noise(3.2, 6, .66), s.noise(15., 5, .64)
    sp = s.n('SeparateXYZ'); s.set(sp.inputs[0], g); uv = s.n('CombineXYZ'); s.set(uv.inputs[0], su); s.set(uv.inputs[1], sp.outputs[2]); u = uv.outputs[0]
    h = s.n('HueSaturation'); s.set(h.inputs['Color'], col); s.set(h.inputs['Value'], s.ss(b, .28, .74, .48, 1.65)); s.set(h.inputs['Saturation'], s.ss(a, .3, .7, .80, 1.12)); c0 = s.mix(s.mul(s.ss(c, .60, .72), .5), h.outputs[0], (.26, .24, .21)); c0 = s.mix(s.mul(s.ss(c, .28, .40, 1., 0.), .5), c0, (.014, .012, .010))
    bt = s.n('TexBrick'); s.set(bt.inputs['Vector'], u); bt.inputs['Scale'].default_value = 1.; bt.inputs['Brick Width'].default_value = .235; bt.inputs['Row Height'].default_value = .078; bt.inputs['Mortar Size'].default_value = .007; bt.inputs['Mortar Smooth'].default_value = .3; bt.inputs['Bias'].default_value = -.1; bt.inputs['Color1'].default_value = (.155, .062, .040, 1); bt.inputs['Color2'].default_value = (.075, .038, .030, 1); bt.inputs['Mortar'].default_value = (.20, .185, .165, 1)
    bc = s.mix(s.ss(b, .50, .68), bt.outputs['Color'], (.035, .028, .024)); bc = s.mix(s.mul(s.ss(a, .54, .66), .5), bc, (.30, .285, .26)); c1 = s.mix(brk, c0, bc)
    bd = s.n('TexBrick'); s.set(bd.inputs['Vector'], u); bd.inputs['Scale'].default_value = 1.; bd.inputs['Brick Width'].default_value = 3.0; bd.inputs['Row Height'].default_value = .19; bd.inputs['Mortar Size'].default_value = .006; bd.inputs['Color1'].default_value = (.120, .115, .108, 1); bd.inputs['Color2'].default_value = (.165, .158, .148, 1); bd.inputs['Mortar'].default_value = (.06, .056, .05, 1)
    dr = s.noise(1., 5, .6, v=s.vec((1.7, 1.7, .11), v=g)); cc = s.mix(s.ss(b, .48, .7), bd.outputs['Color'], (.085, .080, .074)); cc = s.mix(s.mul(s.ss(dr, .55, .70), .7), cc, (.045, .034, .026)); cc = s.mix(s.mul(s.ss(dr, .24, .38, 1., 0.), .5), cc, (.33, .315, .285)); c2 = s.mix(con, c1, cc)
    w = s.ss(s.add(wet, s.mul(s.sub(b, .5), .9)), .38, .66); c3 = s.mix(s.mul(w, .58), c2, (.010, .0085, .007)); f = s.m2('SUBTRACT', 1., s.m2('MULTIPLY', s.m2('ADD', brk, con), .8), clamp=True)
    s.bump(s.mul(b, f), .10); s.bump(s.mul(c, f), .028); s.bump(s.mul(bt.outputs['Fac'], brk), -.014); s.bump(s.mul(bd.outputs['Fac'], con), -.012); s.bump(c, .006); return s.done(c3, s.ss2(w, .86, .20), 0., spec=.45)
def m_tint():
    """pipes, cables, timber, steel: colour from the piece (tcol, rst = how rusty, met = metal)"""
    s = Mt('deep_tint'); col = s.n('Attribute', attribute_name='tcol').outputs['Vector']; rst, met, edge = s.at('rst'), s.at('met'), s.at('edge'); b, c = s.noise(3.4, 6, .66), s.noise(22., 5, .64); k = s.ss(s.add(b, s.mul(s.sub(rst, .5), .7)), .48, .62); k = s.mul(k, s.ss(rst, .02, .12)); h = s.n('HueSaturation'); s.set(h.inputs['Color'], col); s.set(h.inputs['Value'], s.ss(c, .3, .7, .62, 1.3)); cr = s.mix(s.ss(c, .33, .67), (.055, .022, .011), (.175, .074, .030)); q = s.mix(k, h.outputs[0], cr); mud = s.mul(s.ss(s.noise(1.1, 4, .6), .50, .66), .55); q = s.mix(mud, q, (.060, .045, .032))
    br = s.mul(s.ss(s.add(edge, s.mul(s.sub(b, .5), 1.4)), .7, 1.), s.ss(met, .2, .5)); q = s.mix(s.mul(br, .6), q, (.33, .31, .28)); s.bump(b, .010); s.bump(c, .003); return s.done(q, s.ss2(k, s.ss(b, .3, .7, .32, .6), .88), s.mul(met, s.inv(s.m2('MAXIMUM', k, mud))), spec=.5)
def m_ice(): s = Mt('deep_ice'); b = s.noise(9., 4); s.bump(b, .012); return s.done(s.mix(s.ss(b, .4, .7), (.34, .38, .43), (.60, .64, .69)), .10, 0., spec=.6)
def m_cob(): s = Mt('deep_cob'); i = s.n('ObjectInfo').outputs['Random']; b = s.noise(7., 5, .62); s.bump(b, .03); return s.done(s.mix(s.ss(b, .35, .68), s.mix(i, (.055, .053, .052), (.13, .122, .112)), (.030, .028, .027)), s.ss(b, .3, .7, .35, .75), 0., spec=.5)
def m_brickp(): s = Mt('deep_brickp'); i = s.n('ObjectInfo').outputs['Random']; b = s.noise(11., 5, .62); s.bump(b, .02); return s.done(s.mix(s.mul(s.ss(b, .50, .66), .7), s.mix(i, (.070, .034, .027), (.185, .078, .048)), (.16, .145, .125)), .85)
class Tint(Pile):
    """pile whose pieces carry a colour"""
    def __init__(s): super().__init__(); s.C, s.T, s.M = [], [], []
    def col(s, c, rst=.3, met=0.):
        n = s.n - sum(len(x) for x in s.C)
        if n: s.C.append(np.tile(np.asarray(c, np.float32), (n, 1))); s.T.append(np.full(n, rst)); s.M.append(np.full(n, met))
    def ob(s, name, mat='tint', **k): o = super().ob(name, mat, **k); vattr(o.data, 'tcol', np.concatenate(s.C)); attr(o.data, 'rst', np.concatenate(s.T)); attr(o.data, 'met', np.concatenate(s.M)); return o
def oct_r(ph, post=.55): a = (ph + math.pi / 8) % (math.pi / 4) - math.pi / 8; r = THROAT_R / np.cos(a); return r - post * np.exp(-((np.abs(a) - math.pi / 8) / .055) ** 2)
# top of the layer (m), colour, how far it stands back, how uneven it is
LAYERS = [(92.0, (.040, .040, .043), .07, .02), (91.42, (.055, .050, .046), .10, .04), (91.08, (.120, .115, .108), .07, .02), (90.36, (.285, .240, .172), .30, .18), (89.35, (.11, .05, .035), -.12, .05), (87.55, (.150, .102, .062), .30, .34), (85.30, (.026, .021, .017), .46, .14), (84.75, (.098, .094, .084), .36, .42), (80.70, (.165, .140, .106), .28, .36), (78.75, (.060, .058, .058), .10, .40), (72.0, (.14, .135, .125), .0, .02), (64.0, (.10, .095, .09), .10, .03)]
TUN = ((math.pi / 2, 0., 83.4, 2.35), (math.radians(225), 0., 75.2, 1.35), (math.pi / 2, -5.9, 86.6, .95))      # old brick tunnels cut by the shaft: which way they run, how far beside the middle, height, radius
PX, PY, PIT = 12.15, 12.65, (90.65, 90.35, 78.95, 77.85)      # under the road slab the shaft is a square pit, so that the two leaves of the road can hang down in it (x = 9.8 to 11.45, y up to 11 m from the middle, and everything between on their way down); below the bench it is eight-sided again
ZS = np.concatenate([np.linspace(91.93, PIT[0], 16)[:-1], np.linspace(PIT[0], PIT[1], 56)[:-1], np.linspace(PIT[1], PIT[2], 142)[:-1], np.linspace(PIT[2], PIT[3], 60)[:-1], np.linspace(PIT[3], ZL, 220)])
def tun_axis(t): a, o, h, R = TUN[t]; n = np.array([math.cos(a), math.sin(a), 0.]); return np.array([TC[0], TC[1], h]) + np.array([-n[1], n[0], 0.]) * o, n, R
def shaft_mesh():
    NS, NZ = 880, len(ZS); ph = np.arange(NS) * 2 * math.pi / NS; Z, A = np.meshgrid(ZS, ph, indexing='ij'); Z, A = Z.ravel(), A.ravel(); pit = sst(Z, PIT[3], PIT[2]) * (1 - sst(Z, PIT[1], PIT[0])); q = 14.; sq = ((np.abs(np.cos(A)) / PX) ** q + (np.abs(np.sin(A)) / PY) ** q) ** (-1 / q); r0 = np.where(Z > 85, oct_r(A, 0), oct_r(A)) * (1 - pit) + sq * pit; X = np.stack([TC[0] + r0 * np.cos(A), TC[1] + r0 * np.sin(A), Z], 1).astype(np.float32)
    e = X.reshape(NZ, NS, 3)[:, :, :2]; su = np.concatenate([np.zeros((NZ, 1)), np.cumsum(np.linalg.norm(np.diff(e, axis=1), axis=2), 1)], 1); su = (su - su[:, NS // 4:NS // 4 + 1]).ravel()      # metres along the wall, counted from the middle of the back wall
    wav = .55 * fbm(X * V3(1, 1, 0), .16, 3, 501) + .12 * fbm(X * V3(1, 1, 0), .9, 2, 502); lz = np.array([l[0] for l in LAYERS]); soft = np.where((Z < 90.3) & (Z > 73.5), sst(Z, 90.3, 89.9) if False else np.clip((90.36 - Z) / .5, .0, 1.), .0) + .0; zz = Z + wav * soft * np.where((Z < 89.8) & (Z > 87.0), .25, 1.); i = np.clip(np.searchsorted(-lz, -zz, 'right') - 1, 0, len(LAYERS) - 1); up = np.where(i > 0, lz[i] - zz, 9.); k = sst(up, 0, .16); pick = lambda j: np.array([l[j] for l in LAYERS]); mixl = lambda q: q[i] * k + q[np.maximum(i - 1, 0)] * (1 - k)
    soil = np.isin(i, (3, 5, 6, 7, 8)).astype(float); rk = (i == 9).astype(float); con = np.isin(i, (2, 10, 11)).astype(float); d = mixl(pick(2)) + mixl(pick(3)) * (fbm(X, .42, 4, 503) + .35 * fbm(X, 1.7, 3, 504))
    # the soil was cut with a digger: bites with the marks of the bucket's teeth, beds that stand out a little, places where it slid
    wu, wz = su + 1.1 * fbm(X, .35, 2, 520), Z + .8 * fbm(X, .4, 2, 521); cu, cz = np.floor(wu / 2.3 + .5 * (np.floor(wz / 2.9) % 2)), np.floor(wz / 2.9); cell = np.stack([cu, cz, cu * 0], 1).astype(np.int32); h1, h2, h3 = _h(cell, 522), _h(cell, 523), _h(cell, 524); teeth = (.5 + .5 * np.cos(2 * math.pi * (wu + (h2 - .5) * .7 * wz) / .36)) ** .7 * (h3 > .35); slid = sst(fbm(X, .5, 3, 525), .10, .40); beds = fbm(X * V3(.22, .22, 3.4), 1., 4, 526)
    d = d + soil * ((1 - slid) * (.085 * teeth + .34 * (h1 - .5)) + .13 * beds + slid * (.26 + .30 * fbm(X, 1.3, 4, 527)) + .06 * fbm(X, 4.5, 3, 508)); d = d + rk * (1.25 * facet(X, 1.5, 505, .50, (1, 1, .5)) + facet(X, .55, 506, .42, (1, 1, .55)) + .10 * beds); sp = sst(fbm(X, .7, 3, 509), .34, .5); d = d + con * (Z < 80) * (.02 * fbm(X, .5, 2, 510) + .13 * sp * (1 + .5 * fbm(X, 4, 2, 511)))
    brk = (i == 4).astype(float); q = np.floor(np.stack([su / .235, Z / .078, Z * 0], 1)); gone = (_h(q.astype(np.int32), 512) < .10 + .5 * sst(fbm(X, .8, 2, 513), .15, .5)); d = d + brk * gone * .11
    col = np.stack([mixl(np.array([l[1][c] for l in LAYERS])) for c in range(3)], 1); band = 1 + soil * (.34 * fbm(X * V3(.18, .18, 4.2), 1., 4, 528) + .22 * (h1 - .5) + .30 * fbm(X, .9, 3, 530)); rust = (soil * sst(fbm(X * V3(.25, .25, 2.6), 1., 3, 529), .18, .42) * (i > 4))[:, None]; col = col * np.clip(band, .35, 1.8)[:, None]; col = col * (1 - .30 * rust) + np.array([.17, .092, .042]) * .30 * rust
    wet = .30 + .55 * fbm(X * V3(1, 1, .22), .8, 4, 514) + .12 * rk + .1 * (Z > 91.0) - .20 * soil; hide = np.zeros(len(A), bool)
    for t in range(len(TUN)): c, n, R = tun_axis(t); rel = X - c; l = rel @ n; e = np.linalg.norm(rel - l[:, None] * n, axis=1); e = np.where(l > 0, e, 99.); hide |= e < R * .985; m = np.exp(-(np.maximum(e - R, 0) / .30) ** 2); brk = np.maximum(brk, m * (e >= R * .9)); d = d * (1 - m) - .02 * m; con = con * (1 - m)
    d = d + .55 * sst(np.abs(np.cos(A)), .915, .93) * (1 - sst(Z, 90.95, 91.10)) * (Z > PIT[1])      # room for the hinges
    d = np.where((np.abs(r0 * np.cos(A)) > 11.3) & (pit > .6), np.maximum(d, -.25), d); X[:, 0] += d * np.cos(A); X[:, 1] += d * np.sin(A); bench = 4 * pit * (1 - pit); X[:, 2] += (bench * (.5 * d if True else 0) * (Z < 80)).astype(np.float32); a, b = np.meshgrid(np.arange(NZ - 1), np.arange(NS), indexing='ij'); b2 = (b + 1) % NS; F = np.stack([a * NS + b, (a + 1) * NS + b, (a + 1) * NS + b2, a * NS + b2], -1).reshape(-1, 4); F = F[~hide[F].any(1)]; return X.astype(np.float32), F.astype(np.int32), col.astype(np.float32), brk, con, wet, su, d
def wall_at(a, z):
    """point on the cut wall at an angle and height, and the direction into the shaft"""
    X = S['wallX']; j = int(round(a / (2 * math.pi) * 880)) % 880; i = int(np.abs(ZS - z).argmin()); c, s_ = math.cos(a), math.sin(a)
    if PIT[2] <= z <= PIT[1]: n = (-math.copysign(1, c), 0., 0.) if abs(c) / PX > abs(s_) / PY else (0., -math.copysign(1, s_), 0.)
    else: b = round(a / (math.pi / 4)) * math.pi / 4; n = (-math.cos(b), -math.sin(b), 0.)
    return X[i * 880 + j].astype(float), np.array(n)
def in_tunnel(p, m=.25):
    for t in range(len(TUN)):
        c, n, R = tun_axis(t); rel = np.asarray(p) - c; l = rel @ n
        if l > 0 and np.linalg.norm(rel - l * n) < R + m: return True
    return False
def under_leaf(p): return abs(p[0]) > 9.2 and 79.2 < p[2] < 91.2      # here the two halves of the road hang when the hatch is open
def basis(n): n = np.asarray(n, float); u = np.cross((0, 0, 1.), n); u /= np.linalg.norm(u); return np.stack([u, np.cross(n, u), n], 1)      # local z looks along n
def pipe(k, a, z, r, out, col, rst=.5, met=.6, wall=None, kind='plain', tilt=0., inn=1.6):
    p, n = wall_at(a, z); n = n + np.array([0, 0, tilt]); n /= np.linalg.norm(n); R = basis(n); w = wall or max(.012, r * .12); prof = [(r, -inn), (r, out - .01), (r - .01, out), (r - w, out), (r - w, out - .7)]
    if kind == 'flange': prof = [(r, -inn), (r, out - .06), (r * 1.42, out - .06), (r * 1.42, out), (r - w, out), (r - w, out - .7)]
    if kind == 'bell': prof = [(r, -inn), (r, out - .32), (r * 1.10, out - .27), (r * 1.24, out - .22), (r * 1.24, out), (r * 1.10, out), (r * 1.06, out - .18), (r - w, out - .2), (r - w, out - .7)]
    v, f = revolve(prof, 40 if r > .15 else 18, 'Z'); k.raw(v, np.asarray(f), p, R); k.col(col, rst, met)
    if kind == 'flange':
        for q in range(12): e = q * math.pi / 6; v, f = revolve([(.0, .035), (.026, .035), (.030, .028), (.030, 0)], 6, 'Z'); k.raw(v, np.asarray(f)[:, ::-1], p + R @ np.array([r * 1.24 * math.cos(e), r * 1.24 * math.sin(e), out]), R); k.col(col, rst, met)
    return p, n
def shaft_place():
    X, F, col, brk, con, wet, su, d = cached_shaft(); o = ob('strata', X, F, 'strata', at=dict(brk=brk, con=con, wet=wet, su=su)); vattr(o.data, 'tcol', col); S['wallX'] = X; tick(f'shaft wall {len(X) / 1e6:.2f} M'); g = rng('shaft'); k = Tint(); C = np.array([TC[0], TC[1], 0.]); deg = math.radians
    # tunnels: brick barrels with water on the floor, two rings of standing bricks round the mouth
    ring = []
    for t in range(len(TUN)):
        c0, n, R = tun_axis(t); B = basis(n); c0 = c0 + n * (10.95 if TUN[t][2] < 78 else PY - .05); h = c0[2]; L = 8.; ns, nl = 72, 40; q, l = np.meshgrid(np.arange(ns) * 2 * math.pi / ns, np.linspace(0, L, nl), indexing='ij'); v = c0 + (np.stack([R * np.cos(q), R * np.sin(q), l], -1).reshape(-1, 3)) @ B.T; i, j = np.meshgrid(np.arange(ns), np.arange(nl - 1), indexing='ij'); i2 = (i + 1) % ns; f = np.stack([i * nl + j, i * nl + j + 1, i2 * nl + j + 1, i2 * nl + j], -1).reshape(-1, 4); o = ob(f'barrel{t}', v, f, 'strata', at=dict(brk=np.ones(len(v)), con=np.zeros(len(v)), wet=.25 + .5 * (np.sin(q.ravel()) < -.3), su=q.ravel() * R)); vattr(o.data, 'tcol', np.full((len(v), 3), .05))
        w = R * .80; v = c0 + np.array([(-w, -R * .60, -.05), (w, -R * .60, -.05), (w, -R * .60, L), (-w, -R * .60, L)]) @ B.T; ob(f'brook{t}', v, np.array([(0, 1, 2, 3)]), 'water'); light(f'tun{t}', c0 + n * 2.6 + (0, 0, R * .45), kind='POINT', watt=(900, 260, 120)[t], size=.12, color=(1., .62, .30))
        for lay in range(2):
            m = int(2 * math.pi * (R + .06 + .12 * lay) / .085)
            for e in range(m):
                if g.random() < .06: continue
                w_ = e * 2 * math.pi / m; rr = R + .065 + .125 * lay; D = B @ np.array([math.cos(w_), math.sin(w_), 0]); T = B @ np.array([-math.sin(w_), math.cos(w_), 0]); M4 = np.eye(4); M4[:3, 0] = D * .115; M4[:3, 1] = T * .074; M4[:3, 2] = n * .235; M4[:3, 3] = c0 + D * rr - n * g.uniform(.0, .10); ring.append(M4)
    bs = ob('brick1', *rbox(1, 1, 1, .5, .06, 3, .02)[:2], 'brickp')
    for _ in range(420):      # loose and standing bricks where the old foundation broke
        a, z = g.uniform(0, 6.28), g.choice([g.uniform(87.5, 89.4), g.normal(89.35, .05), g.normal(87.5, .06)]); p, n = wall_at(a, z)
        if in_tunnel(p): continue
        B = basis(n) @ rot(g.normal(0, .12), g.normal(0, .12), g.normal(0, .12)); M4 = np.eye(4); M4[:3, 0] = B[:, 0] * .235; M4[:3, 1] = B[:, 1] * .074; M4[:3, 2] = B[:, 2] * .115; M4[:3, 3] = p + n * g.uniform(-.02, .09); ring.append(M4)
    copies('bricks', bs, [Matrix(m.tolist()) for m in ring]); cs, cob = ob('cobble', *rbox(1, 1, 1, .2, .16, 5, .05)[:2], 'cob'), []
    for row in range(2):
        for e in range(430): a = e * 2 * math.pi / 430 + row * .007; p, n = wall_at(a, 91.33 - .16 * row); B = basis(n) @ rot(g.normal(0, .06), g.normal(0, .06), g.normal(0, .06)); M4 = np.eye(4); M4[:3, 0] = B[:, 0] * .15; M4[:3, 1] = B[:, 1] * .135; M4[:3, 2] = B[:, 2] * .22; M4[:3, 3] = p + n * (g.uniform(-.05, .10) if row == 0 else g.uniform(-.14, .03)); g.random() < (.96 if row == 0 else .5) and cob.append(M4)
    copies('cobbles', cs, [Matrix(m.tolist()) for m in cob]); st = [ob(f'gst{i}', *rock(('gst', i), 1, (1, .85, .7), 16, 3, .7), 'rubble', sharp=.7) for i in range(4)]; G = [[], [], [], []]
    for _ in range(4200):
        z = float(g.choice([g.uniform(84.8, 87.4), g.uniform(81.0, 84.7), g.uniform(79.0, 80.8), g.normal(80.3, .35), g.uniform(77.95, 78.9)])); a = g.uniform(0, 6.28); p, n = wall_at(a, z)
        if in_tunnel(p): continue
        s_ = float(np.clip(.055 * math.exp(g.normal(0, .65)), .02, .42)) * (.6 if z > 90 else 1); G[int(g.integers(4))].append(Matrix.Translation(p - n * s_ * .25) @ Euler(tuple(g.uniform(0, 6.28, 3))).to_matrix().to_4x4() @ Matrix.Scale(s_, 4))
    for i in range(4): copies(f'gravel{i}', st[i], G[i])
    ic, IM = ob('icicle', *revolve([(.0008, -1.), (.10, -.80), (.24, -.5), (.40, -.22), (.62, -.05), (.9, .0), (.9, .04)], 10, 'Z'), 'ice'), []
    for e in range(330): a = g.uniform(0, 6.28) if e % 3 else g.choice([.3, 1.1, 2.2, 3.4, 4.4, 5.3]) + g.normal(0, .07); hi = abs(math.cos(a)) > .92; L = float(np.clip(.22 * math.exp(g.normal(0, .6)), .06, .5 if hi else 1.1)); r_ = float(oct_r(np.array(a))) - g.uniform(.15, .25); IM.append(Matrix.Translation((TC[0] + r_ * math.cos(a), TC[1] + r_ * math.sin(a), 91.45)) @ Euler((g.normal(0, .03), g.normal(0, .03), g.uniform(0, 6))).to_matrix().to_4x4() @ Matrix.Diagonal((.055 * L ** .4, .055 * L ** .4, L, 1)))
    copies('icicles', ic, IM); tick('bricks and stones')
    # tram rails and sleepers
    for sg in (-1, 1):
        for x0 in (-3.2, 3.2):
            for q in (-.72, .72):
                a = math.atan2(sg * 11, x0 + q); p, _ = wall_at(a, 91.42); L = g.uniform(.5, .8); at = np.array([TC[0] + x0 + q, TC[1] + sg * (10.98 + L / 2 - .08 * g.random()), 91.36]); [k.box(b, at + (0, 0, o_), .4, .008) for b, o_ in (((.070, L, .045), .055), ((.018, L, .11), -.02), ((.15, L, .018), -.085))]; k.col((.20, .17, .15), .55, .8)
            for j in range(3): k.box((2.3, .26, .16), (TC[0] + x0 + g.normal(0, .05), TC[1] + sg * (11.20 + .55 * j + g.normal(0, .02)), 91.12), .12, .02, R=rot(0, g.normal(0, .02), g.normal(0, .03)), rough=.012); k.col((.075, .054, .038), 0.)
    # pipes of three ages: new coated steel high up, riveted and cast iron below, clay and hollowed logs at the bottom. (metres to the right on the back wall (+) or the front wall (-), height ...)
    iron, clay_, log, new = (.082, .076, .072), (.20, .100, .058), (.080, .056, .038), (.06, .08, .11)
    P = [(1, -8.3, 89.8, .055, 1.2, new, .05, .1, 'plain'), (1, -7.9, 89.85, .04, .8, (.17, .13, .03), .05, 0, 'plain'), (1, 2.6, 89.7, .11, .9, new, .15, .2, 'flange'), (-1, 5.1, 89.9, .07, 1.5, (.10, .11, .11), .2, .5, 'plain'), (-1, 4.6, 89.7, .07, 1.1, (.10, .11, .11), .3, .5, 'plain'), (1, -7.1, 85.3, .36, 1.5, iron, .62, .7, 'flange'), (1, -5.7, 84.9, .16, .8, iron, .7, .7, 'flange'), (-1, -6.6, 86.7, .30, 1.2, iron, .6, .7, 'bell'), (-1, -4.8, 86.0, .21, 1.7, iron, .75, .7, 'bell'), (-1, 3.2, 86.6, .13, 1.2, (.11, .115, .11), .35, .6, 'flange'), (1, 7.0, 83.2, .52, 1.2, iron, .68, .7, 'flange'), (1, 5.0, 81.9, .26, .9, iron, .7, .7, 'bell'), (1, 4.3, 80.0, .30, 1.0, clay_, 0, 0, 'bell'), (1, -5.4, 80.6, .22, .8, clay_, 0, 0, 'bell'), (1, -6.2, 80.1, .22, 1.2, clay_, 0, 0, 'bell'), (-1, .9, 81.6, .34, 1.1, clay_, 0, 0, 'bell'), (1, 7.4, 79.6, .19, .9, log, 0, 0, 'plain'), (-1, -.6, 79.5, .19, .7, log, 0, 0, 'plain'), (-1, 6.4, 82.4, .42, 1.6, iron, .7, .7, 'flange'), (-1, -8.0, 89.6, .09, 1.3, (.06, .06, .065), .2, .3, 'plain')]
    ang = lambda sd, x: math.atan2(sd * PY, x)
    for sd, x, z, r, out, c, rst, met, kind in P: pipe(k, ang(sd, x) % (2 * math.pi), z, r, out, c, rst, met, kind=kind, tilt=g.normal(0, .04))
    for sd, x0, x1, z, r, c, rst, met in ((1, -8.7, 3.9, 87.05, .25, iron, .6, .7), (1, -9.0, 8.9, 88.95, .075, (.17, .13, .035), .25, .3), (-1, -8.8, 8.6, 84.1, .38, iron, .65, .7), (-1, -8.2, 8.9, 83.2, .11, new, .2, .4), (-1, -5.6, 7.2, 88.8, .17, iron, .7, .7)):      # lines that were dug free and hang along the wall, both ends go back into the ground
        y = sd * (PY - .32 - r); q = np.linspace(0, math.pi / 2, 7); R_ = r * 2.6; pts = [(x0, sd * (PY + 1.4))] + [(x0 + R_ - R_ * math.cos(e), y + sd * (R_ - R_ * math.sin(e))) for e in q] + [(x, y) for x in np.linspace(x0 + R_, x1 - R_, 12)[1:-1]] + [(x1 - R_ + R_ * math.sin(e), y + sd * (R_ - R_ * math.cos(e))) for e in q] + [(x1, sd * (PY + 1.4))]; sag = g.normal(0, .03, len(pts)); v, f = tube([(TC[0] + a, TC[1] + b, z + w) for (a, b), w in zip(pts, sag)], r, 28 if r > .15 else 12, cap=False); k.raw(v, np.array(f)); k.col(c, rst, met)
        for x in np.arange(x0 + .9, x1 - .6, 2.4 if r > .15 else 1.7):
            v, f = revolve([(r * .98, -.055), (r * 1.36, -.055), (r * 1.40, -.045), (r * 1.40, .045), (r * 1.36, .055), (r * .98, .055)], 28, 'Z'); r > .15 and k.raw(v, np.asarray(f), (TC[0] + x, TC[1] + y, z), basis((1, 0, 0))); k.col(c, rst, met)
            k.box((.06, .60 + r, .012), (TC[0] + x + .5, TC[1] + y + sd * .25, z - r - .02), .3, .003); k.box((.06, .012, r * 2 + .3), (TC[0] + x + .5, TC[1] + y - sd * (r + .02), z), .3, .003); k.col((.13, .12, .11), .6, .5)
    # steel beams that carry the four corners of the road slab over the pit
    def beam(p, q, h=.46, w=.24):
        p, q = np.asarray(p, float), np.asarray(q, float); e = q - p; L = np.linalg.norm(e); e /= L; t = np.array([-e[1], e[0], 0]); B = np.stack([e, t, (0, 0, 1)], 1); m = (p + q) / 2
        for sz, dz in (((L, .018, h), 0), ((L, w, .028), h / 2), ((L, w, .028), -h / 2)): k.box(sz, m + (0, 0, dz), .6, .005, R=B)
        for x in np.arange(-L / 2 + .6, L / 2 - .3, 1.4): k.box((.014, w * .92, h - .03), m + e * x, .3, .003, R=B)
        k.col((.115, .110, .102), .55, .5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = lambda x, y, z=90.08: (TC[0] + sx * x, TC[1] + sy * y, z); beam(c(9.3, 6.75), c(4.6, 11.45)); beam(c(9.3, 8.3), c(6.15, 11.45), .34, .18); [beam(c(a - .25, 16.05 - a + .25 - .0, 90.10), c(a + o, 16.05 - a + o, 90.10), .30, .16) for a, o in ((5.6, .9), (7.0, 2.2), (8.4, .9))]
    # what lies on the bench in the four corners
    for e in range(22):
        a = math.radians(45 + 90 * (e % 4) + g.normal(0, 8)); p, _ = wall_at(a, 78.75); L = g.uniform(1.6, 3.6); k.box((L, g.uniform(.12, .28), g.uniform(.05, .2)), p + (g.normal(0, .5), g.normal(0, .5), .12 + .11 * (e // 4)), .3, .012, R=rot(g.normal(0, .05), g.normal(0, .06), a + math.pi / 2 + g.normal(0, .25)), rough=.012); k.col((.115, .080, .050) if e % 3 else (.12, .11, .10), 0. if e % 3 else .7, 0.)
    # cable ducts, cut cables, roots
    for a, z in ((98, 90.0), (268, 89.9), (238, 88.3)):
        p, n = wall_at(deg(a), z); B = basis(n); k.box((1.5, .8, 1.2), p - n * .35, .15, .03, R=B, rough=.02); k.col((.15, .145, .135), 0)
        for i in range(5):
            for j in range(2):
                if g.random() < .15: continue
                q = p + B @ np.array([-.56 + .28 * i, -.16 + .32 * j, .2]); r = g.uniform(.03, .055); L = g.uniform(.3, 1.5); t = np.linspace(0, 1, 9); w = np.outer(t, n) * min(L, .7) + np.outer(t ** 2.2, (g.normal(0, .15), g.normal(0, .15), -L)); v, f = tube(q + w, r, 8); k.raw(v, np.array([x for x in f if len(x) == 4])); k.col((.022, .021, .022) if g.random() < .7 else (.07, .025, .018), 0)
    for i in range(46):
        a, z = g.uniform(0, 6.28), g.uniform(85.5, 90.2); p, n = wall_at(a, z)
        if in_tunnel(p) or in_tunnel(p - (0, 0, 1.2)) or under_leaf(p + n * .5): continue
        L = g.uniform(.6, 2.6); t = np.linspace(0, 1, 16); side = np.array([-n[1], n[0], 0]); w = np.cumsum(g.normal(0, .05, (16, 2)), 0) * L; v, f = tube(p - n * .1 + np.outer(np.sin(t * 2.2) * .32, n) + np.outer(w[:, 0], side) + np.outer(w[:, 1] * .4, n) + np.outer(t ** 1.3, (0, 0, -L)), (.030 * (1 - t) + .004) * g.uniform(.4, 1.3), 6); k.raw(v, np.array([x for x in f if len(x) == 4])); k.col((.075, .055, .038), 0)
    for i in range(7):      # work cables in loops round the wall
        z = (88.4, 85.0, 79.6, 76.2, 73.0, 70.0, 66.8)[i]; a = np.linspace(0, 2 * math.pi, 145); q = np.array([wall_at(x, z)[0] + wall_at(x, z)[1] * .16 for x in a]); q[:, 2] = z - .30 * np.abs(np.sin(a * 7 + i)); [q.__setitem__((slice(1, -1), slice(0, 2)), (q[:-2, :2] + q[1:-1, :2] * 2 + q[2:, :2]) / 4) for _ in range(4)]; v, f = tube(q, .022, 6); k.raw(v, np.array([x for x in f if len(x) == 4])); k.col((.020, .020, .021), 0)
    # ladder with cage, all the way down
    for a, z1, z0, sh, r_ in ((deg(90), 90.3, 78.6, 3.75, PY - .42), (deg(90), 78.9, 60.2, 2.6, 10.42), (deg(-45), 77.6, 60.2, 0, 10.42)):
        n = np.array([-math.cos(a), -math.sin(a), 0]); t = np.array([-n[1], n[0], 0]); b = C - n * r_ - t * sh
        for q in (-.23, .23): k.box((.06, .018, z1 - z0), b + t * q + (0, 0, (z0 + z1) / 2), .5, .004, R=np.stack([n, t, (0, 0, 1)], 1)); k.col((.26, .25, .24), .35, .6)
        for z in np.arange(z0 + .2, z1, .30): v, f = tube([b + t * -.23 + (0, 0, z), b + t * .23 + (0, 0, z)], .014, 6); k.raw(v, np.array([x for x in f if len(x) == 4]))
        k.col((.30, .29, .27), .25, .8)
        for z in np.arange(z0 + 2.4, z1, 1.1): w = np.linspace(0, math.pi, 12); v, f = tube([b + t * .38 * math.cos(x) + n * (.05 + .72 * math.sin(x)) + (0, 0, z) for x in w], .017, 5); k.raw(v, np.array([x for x in f if len(x) == 4])); [k.box((.05, .05, .5), b + t * q - n * .22 + (0, 0, z), .3, .004, R=np.stack([(0, 0, 1), t, n], 1)) for q in (-.23, .23)]
        for x in np.linspace(.35, math.pi - .35, 5): k.box((.035, .008, z1 - z0 - 2.4), b + t * .38 * math.cos(x) + n * (.05 + .72 * math.sin(x)) + (0, 0, (z0 + z1) / 2 + 1.2), .6, .002)
        k.col((.27, .20, .06), .35, .3)
    # two ring walks with rails, steel ribs in the concrete, the collar at the bottom
    for z, wd in ((72.05, 1.05), (64.2, .95)):
        for e in range(8):
            a = e * math.pi / 4; n = np.array([-math.cos(a), -math.sin(a), 0]); t = np.array([-n[1], n[0], 0]); w = 2 * (THROAT_R - wd / 2) * math.tan(math.pi / 8); B = np.stack([t, n, (0, 0, 1)], 1); b = C - n * (THROAT_R - wd / 2); wi = 2 * (THROAT_R - wd) * math.tan(math.pi / 8)
            if z > 70 and e in (3,): continue
            for q in np.arange(-w / 2 + .1, w / 2, .11): k.box((.012, wd, .05), b + t * q + (0, 0, z), 1., .002, R=B)
            for q in (-wd / 2, wd / 2): k.box((wi, .012, .10), b + n * q + (0, 0, z), 1., .002, R=B)
            for q in (0, .55, 1.1): v, f = tube([b + n * wd / 2 - t * wi / 2 + (0, 0, z + q), b + n * wd / 2 + t * wi / 2 + (0, 0, z + q)], .024 if q else .01, 8); k.raw(v, np.array([x for x in f if len(x) == 4]))
            for q in np.linspace(-wi / 2, wi / 2, 6): v, f = tube([b + n * wd / 2 + t * q + (0, 0, z), b + n * wd / 2 + t * q + (0, 0, z + 1.1)], .022, 8); k.raw(v, np.array([x for x in f if len(x) == 4])); k.box((.08, wd, .16), b + t * q + (0, 0, z - .12), .5, .006, R=B); v, f = tube([b - n * wd / 2 + t * q + (0, 0, z - .9), b + n * (wd / 2 - .1) + t * q + (0, 0, z - .15)], .03, 6); k.raw(v, np.array([x for x in f if len(x) == 4]))
        k.col((.23, .22, .21), .5, .6)
    for e in range(8):
        a = e * math.pi / 4; n = np.array([-math.cos(a), -math.sin(a), 0]); t = np.array([-n[1], n[0], 0]); w = 2 * 10.95 * math.tan(math.pi / 8); B = np.stack([t, n, (0, 0, 1)], 1); b = C - n * 10.95
        for z0, h in ((60.65, 1.3), (62.0, 1.3), (63.3, 1.2)): k.box((w, .10, h - .02), b + n * g.uniform(0, .015) + (0, 0, z0), .5, .012, R=B, rough=.004)
        k.col((.115, .125, .12), .42, .3)
        for z0 in (60.05, 61.34, 62.65, 63.92): k.box((w + .1, .26, .10), b + n * .10 + (0, 0, z0), .5, .012, R=B)
        for q in np.linspace(-w / 2, w / 2, 6): k.box((.09, .22, 3.8), b + n * .09 + t * q + (0, 0, 62.), .5, .01, R=B)
        k.col((.105, .11, .108), .5, .3)
        for i in range(13):      # hazard stripes on the lowest band, half worn off
            if g.random() < .12: continue
            q = -w / 2 + (i + .5) * w / 13; k.box((w / 27, .012, .62), b + n * .062 + t * q + (0, 0, 60.72), .3, .003, R=B @ rot(0, .5, 0)); k.col((.42, .27, .035) if i % 2 == 0 else (.03, .03, .03), .30, .1)
        cn = C + np.array([math.cos(a + math.pi / 8), math.sin(a + math.pi / 8), 0]) * (THROAT_R / math.cos(math.pi / 8) - .32)
        for q in (-1, 1): k.box((.34, .05, 8.), cn + (0, 0, 68.), .5, .01, R=rot(0, 0, a + math.pi / 8 + math.pi / 2)); k.box((.05, .30, 8.), cn + (0, 0, 68.), .5, .01, R=rot(0, 0, a + math.pi / 8 + math.pi / 2))
        k.col((.12, .115, .11), .6, .4)
    for i in range(70): a, z = g.uniform(0, 6.28), g.choice([72.1, g.uniform(64.5, 72)]); p, n = wall_at(a, z); L = g.uniform(.2, .8); v, f = tube([p - n * .1, p + n * L * .6 + (0, 0, L * .1), p + n * L + (0, 0, L * g.uniform(-.3, .7))], .012, 6); k.raw(v, np.array([x for x in f if len(x) == 4]))      # bars that stick out of the concrete
    k.col((.10, .06, .04), .9, .4); lamps = Tint(); glass = Tint(); n_l = 0
    for a, z, w in ((60, 85.0, 900), (124, 82.6, 900), (72, 88.3, 420), (127, 88.2, 420), (238, 89.2, 420), (291, 85.6, 800), (258, 80.6, 900), (306, 80.2, 900), (9, 85.4, 380), (187, 84.2, 380), (250, 75.8, 1100), (75, 75.4, 1100), (0, 73.8, 900), (180, 73.8, 900), (270, 69.6, 1200), (90, 69.6, 1200), (45, 66.4, 1100), (225, 66.4, 1100)):      # caged work lamps
        p, n = wall_at(deg(a), z); R = basis(n); lamps.box((.26, .26, .12), p + n * .10, .2, .02, R=R); v, f = revolve([(.0, .16), (.13, .16), (.13, .12)], 16, 'Z'); lamps.raw(v, np.asarray(f), p, R)
        for q in range(4): e = q * math.pi / 4; w_ = np.linspace(-1.35, 1.35, 9); v, f = tube([p + R @ np.array([.12 * math.sin(x) * math.cos(e), .12 * math.sin(x) * math.sin(e), .18 + .20 * math.cos(x)]) for x in w_], .006, 5); lamps.raw(v, np.array([x for x in f if len(x) == 4]))
        lamps.col((.10, .10, .095), .4, .5); v, f = revolve([(.001, .325), (.045, .31), (.075, .26), (.075, .18), (.05, .16)], 14, 'Z'); glass.raw(v, np.asarray(f), p, R); glass.col((1, 1, 1)); light(f'sh{n_l}', p + n * .42, kind='POINT', watt=w * (.68 if z > 79 else 1.), size=.10, color=(1., .70, .42) if z < 79 else (1., .78, .55)); n_l += 1
    lamps.ob('worklamps'); b = glass.ob('bulbs', glow('deep_bulb', (1., .66, .34), 34.)); ghost(b, glossy=True); k.ob('buried'); light('below', (TC[0], TC[1], 61.), kind='AREA', aim=(TC[0], TC[1] + .001, 92.), watt=5200., size=13., color=(1., .66, .36), spread=150); tick('pipes and steel')
def cached_shaft():
    import inspect, zlib; p = f'{ROOT}/out/cache/deep_shaft_{zlib.crc32((inspect.getsource(shaft_mesh) + inspect.getsource(facet) + inspect.getsource(fbm) + repr((LAYERS, TUN, PX, PY, PIT, len(ZS)))).encode()):08x}.npz'
    if os.path.exists(p):
        with np.load(p) as z: return [z[q] for q in z.files]
    r = shaft_mesh(); os.makedirs(os.path.dirname(p), exist_ok=True); q = f'{p}.{os.getpid()}.npz'; np.savez(q, *r); os.replace(q, p); return r

# ================================================================== light, build, pose
def bottom_lights(seg):
    light('fill', (-2.6, 29.6, 5.2), kind='AREA', aim=(.1, 33.5, 1.2), watt=88., size=2.6, color=(1., .80, .62)); light('side', (-1.35, 32.2, 1.62), kind='AREA', aim=(.02, 33, 1.05), watt=.9, size=.34, color=(1., .60, .28))
    light('side2', (-1.7, 30.2, 3.6), kind='AREA', aim=(2.8, 33.1, 2.6), watt=95., size=1.6, color=(1., .74, .50), spread=52)
    light('far', (5.2, 27.0, 12.), kind='SPOT', aim=(4.9, 32.6, 3.2), watt=9000., size=.9, color=(1., .72, .45), angle=34, blend=.8)
def ride_lights():
    """while the block shoots up, thousands of lamps in the wall fly past it. Together they are one soft light from the wall's side; it travels with the block and swells and fades with the speed"""
    S['ride'] = []
    if 'cw' not in S: return
    for n, at, aim, w, size, col in (('key', (-3.1, .9, 7.4), (.1, 0, 5.4), 620., 2.4, (1., .70, .42)), ('fill', (-2.2, -5.4, 8.6), (0, 0, 5.2), 210., 3., (1., .80, .60)), ('back', (2.9, 2.6, 9.0), (-.2, 0, 5.8), 260., 1.6, (1., .62, .33)), ('front', (3.4, -5.6, 5.6), (.2, -1.5, 2.9), 230., 2.2, (1., .74, .48))):
        L = lamp('deep_ride_' + n, S['c'], at, kind='AREA', aim=aim, watt=w, size=size, color=col, spread=140); L.parent = S['cw']; L.visible_camera = False; dynval(L.data, 'energy'); S['ride'].append((L, w))
def sink():
    """dive only: seen from far above, the ground sinks into the same dark as the foot of the wall, so that no outline of the floor is left. Only a soft glow round the lamp stays.
    63 % at 45 m, 97 % at 100 m, 2 % at 4 m: at the change to the next piece (35.4) nothing is left of it. film.py lays its haze over this, as over the wall"""
    g = bpy.data.node_groups.new('deep_sink', 'ShaderNodeTree'); N, L = g.nodes, g.links; [g.interface.new_socket('S', in_out=k, socket_type='NodeSocketShader') for k in ('INPUT', 'OUTPUT')]; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); lp = N.new('ShaderNodeLightPath'); xyz = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], xyz.inputs[0])
    def m(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            elif v is not None: L.new(v, n.inputs[i])
        return n.outputs[0]
    f = m('MULTIPLY', m('SUBTRACT', 1., m('EXPONENT', m('MULTIPLY', m('POWER', m('DIVIDE', lp.outputs['Ray Length'], 45.), 1.6), -1.))), lp.outputs['Is Camera Ray']); dx, dy = m('SUBTRACT', xyz.outputs[0], FLAME[0]), m('SUBTRACT', xyz.outputs[1], FLAME[1]); h = m('EXPONENT', m('MULTIPLY', m('SQRT', m('ADD', m('MULTIPLY', dx, dx), m('MULTIPLY', dy, dy))), -1 / 9.))
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (1., .56, .25, 1); L.new(m('MULTIPLY', h, .030), e.inputs[1]); x = N.new('ShaderNodeMixShader'); L.new(f, x.inputs[0]); L.new(gi.outputs[0], x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); L.new(x.outputs[0], go.inputs[0]); done = []
    for o in S['c'].objects:
        for mat in (o.data.materials if o.type == 'MESH' else ()):
            if mat is None or mat.get('nohaze') or mat.name in done: continue
            for out in [n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.inputs['Surface'].links]: k = mat.node_tree.nodes.new('ShaderNodeGroup'); k.node_tree = g; L2 = mat.node_tree.links; s = out.inputs['Surface'].links[0].from_socket; L2.new(s, k.inputs[0]); L2.new(k.outputs[0], out.inputs['Surface'])
            done.append(mat.name)
    print('[deep] sinks into the dark:', *done)
def build(seg='stone', q=0, parts=None):
    S.clear(); MATS.clear(); S.update(seg=seg, c=coll('deep'), flames=[]); S['root'] = r = add('deep_root', None, S['c'], (0, 0, ZB)); tick('start'); want = lambda n: not parts or n in parts
    if seg in ('stone', 'rise', 'dive', 'all'):
        place(q if seg == 'stone' else max(q, 1)); stone(q) if want('stone') else None; oil_lamp(); flame('oil', FLAME,   .043, .0062, 7.6, near=S['clay']); flint(); wheel(); prop(); tick('small things'); rubble(); tick('rubble')
        if want('cw'): counterweight(); zl = ground_z([(1.42, 33.92, 2.6)])[0][0]; print('[deep] lantern stands at', round(zl, 2)); lantern('rock', (1.42, 33.92, zl - .01), S['root'], 11., .07); lantern('rail', (1.93, 32.56, 2.16), S['root'], 84., .085, [S['rails']]); grit(); tick('counterweight')
        bottom_lights(seg); ride_lights()
    if seg == 'dive': sink()
    if seg == 'new': counterweight(); ride_lights()      # the block hangs under the machine and is seen until 40.9
    if seg in ('fall', 'up', 'all'):
        S['root'] = add('deep_shaft_root', None, S['c']); shaft_place()
def pose(t):
    for objs, L, watt, p, H, key in S['flames']:      # a living flame: slow sway and breathing, never a flicker
        k = key * 1.7; sx = .16 * math.sin(2.1 * t + k) + .10 * math.sin(3.7 * t + 1 + k) + .05 * math.sin(6.3 * t + k); sy = .13 * math.sin(1.7 * t + 2 + k) + .08 * math.sin(4.3 * t + k); st = .30 * math.sin(1.3 * t + k) + .22 * math.sin(3.1 * t + .5 + k); w = .6 * math.sin(4.9 * t + k)
        for o in objs:
            b = o.data.shape_keys.key_blocks; b['x'].value, b['y'].value, b['s'].value, b['w'].value = sx, sy, st, w
        if L: L.location = p + Vector((sx * H * .10, sy * H * .10, st * H * .10)); L.data.energy = watt * (1 + .05 * st + .015 * sx)
    if 'spark' in S: pose_spark(t)
    if 'tau' in S:
        S['tau'].default_value = next((t - th for th in reversed(DRIPS) if t >= th), 9.)
        for o, th, lev in S['drops']: u = clamp(t - th, -.6, .06); o.location.z = lev - 6.4 * u - (4.905 * u * u if u < 0 else 0.)      # it comes from far above and is already fast
    if 'cw' in S:
        h = tl.counterweight(t); S['cw'].location.z = h; X = nodes_at(t)
        for i, (o, tw) in enumerate(S['links']): a, b = Vector(X[i].tolist()), Vector(X[i + 1].tolist()); o.location = (a + b) / 2; o.rotation_quaternion = turn_at(t, i, b - a)
        S['up'].location = Vector(X[-1].tolist())
        for L, w in S.get('ride', []): L.data.energy = w * ease(t, 37.62, 38.15) * (1 - ease(t, 39.6, 41.2)) + 1e-3
        for o, p0, v0, t0 in S.get('grit', []): u = max(0., t - t0); o.location = p0 + v0 * (u - .07 * (1 - math.exp(-u / .07))) + Vector((0, 0, -4.905 * u * u)); s = max(1e-3, ease(u, 0, .09)); o.scale = (s, s, s)      # every grain starts from rest
def rebase(dz=-ZB):
    """call after bake() and haze(), only for 'stone': moves the whole world up so that the floor is at z = 0. At z = -4300 the graphics card rounds positions to half a millimetre,
    which is as big as a scratch. Nothing else changes."""
    for o in bpy.data.objects:
        if o.parent: continue
        o.location.z += dz; ad = o.animation_data
        if ad and ad.action:
            for l in ad.action.layers:
                for st in l.strips:
                    for bag in st.channelbags:
                        for fc in bag.fcurves:
                            if fc.data_path == 'location' and fc.array_index == 2:
                                n = len(fc.keyframe_points); co = np.empty(2 * n); fc.keyframe_points.foreach_get('co', co); co[1::2] += dz; fc.keyframe_points.foreach_set('co', co); fc.update()
    for m in bpy.data.materials:
        if m.node_tree and 'cut' in m.node_tree.nodes: m.node_tree.nodes['cut'].inputs[1].default_value += dz
    g = bpy.data.node_groups.get('haze')
    if g:
        mr = next(n for n in g.nodes if n.type == 'MAP_RANGE'); mr.inputs['From Min'].default_value += dz; mr.inputs['From Max'].default_value += dz
