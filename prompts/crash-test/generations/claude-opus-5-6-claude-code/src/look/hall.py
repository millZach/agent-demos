"""Crash Test: the crash hall and its light, world space. import hall; hall.build(collection)   or   blender -b -P look/hall.py -- save   writes parts/hall.blend
Objects of interest: 'H tow cable' (own object along y = 0), lights 'L ...' (area lights, seen by the camera and in reflections), LIGHT = one number for the brightness of all lamps."""
import sys; sys.path[:0] = ['/work/crash/src', '/work/crash/look']
from kit import *; import mats
from mats import T, V
LIGHT = 0.66; WALL = os.environ.get('WALL', 'paint'); TEX = ROOT + '/look/tex/'
# ------------------------------------------------------------------ geometry: everything goes into one mesh per material
class M:
    def __init__(s): s.v, s.f, s.n = [], [], 0
    def add(s, v, f): v = np.asarray(v, np.float32); s.v.append(v); s.f += [tuple(int(i) + s.n for i in q) for q in f]; s.n += len(v)
    def box(s, x0, x1, y0, y1, z0, z1, c=.004, R=None, o=None):
        """box with chamfered edges, optionally turned by the 3x3 matrix R about the point o"""
        lo, hi = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float); c = min(c, (hi - lo).min() * .3); v = []; f = []; ix = {}
        for i in range(8):
            b = np.array([(i >> k) & 1 for k in range(3)])
            for a in range(3): p = np.where(b, hi, lo); q = np.where(b, hi - c, lo + c); w = q.copy(); w[a] = p[a]; ix[i, a] = len(v); v.append(w)
        for a in range(3):
            j, k = (a + 1) % 3, (a + 2) % 3
            for b in (0, 1): q = [ix[(b << a) | (m << j) | (n << k), a] for m, n in ((0, 0), (1, 0), (1, 1), (0, 1))]; f.append(q if b else q[::-1])
            for m in (0, 1):                                      # edges parallel to a
                for n in (0, 1): A, B = (m << j) | (n << k), (1 << a) | (m << j) | (n << k); q = [ix[A, j], ix[B, j], ix[B, k], ix[A, k]]; f.append(q if (m ^ n) == 0 else q[::-1])
        for i in range(8): q = [ix[i, 0], ix[i, 1], ix[i, 2]]; f.append(q if bin(i).count('1') % 2 else q[::-1])
        v = np.array(v)
        if R is not None: o = np.array(o if o is not None else (lo + hi) / 2); v = (v - o) @ np.array(R).T + o
        s.add(v, f)
    def tube(s, pts, r, n=12, cap=True):
        """round bar through points; r may be a list"""
        P = np.asarray(pts, float); k = len(P); r = np.broadcast_to(r, k); t = np.gradient(P, axis=0) if k > 2 else np.repeat((P[1:] - P[:1]), 2, 0); t = t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); u = np.cross(t[0], [0, 0, 1] if abs(t[0][2]) < .9 else [1, 0, 0]); v = []
        for i in range(k): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); a = np.arange(n) * 2 * np.pi / n; v.append(P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
        if cap: f += [tuple(range(n))[::-1], tuple((k - 1) * n + j for j in range(n))]
        s.add(np.concatenate(v), f)
    def cyl(s, x, y, z0, z1, r, n=20): e = min(.003, r * .2); s.tube([(x, y, z0), (x, y, z0 + 1e-5), (x, y, z0 + e), (x, y, z1 - e), (x, y, z1 - 1e-5), (x, y, z1)], [r - e, r - e, r, r, r - e, r - e], n)
    def sheet(s, P):
        """grid of points (n, m, 3)"""
        P = np.asarray(P, np.float32); n, m = P.shape[:2]; i = np.arange(n * m).reshape(n, m); s.add(P.reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4))
    def quad(s, *p): s.add(p, [tuple(range(len(p)))])
# ------------------------------------------------------------------ surfaces
def new(name):
    m = bpy.data.materials.get('H ' + name) or bpy.data.materials.new('H ' + name); m.use_nodes = True; m.node_tree.nodes.clear(); t = T(m.node_tree); return m, t, t.geo('Position')
def img(t, name, uv):
    n = t.node('TexImage', interpolation='Cubic', extension='CLIP'); i = bpy.data.images.load(TEX + name, check_existing=True); i.colorspace_settings.name = 'Non-Color'; n.image = i; t.set(n.inputs[0], uv); return t.sep(V(t, n.outputs[0]))
def worn(col, rough, scr=.3, dirt=.3, metal=0., spec=.5, dirtcol=(.06, .055, .05), edge=0., bump=.0004, scale=1.):
    """painted steel, plastic, bare metal: scratches, grime, uneven gloss"""
    def f(t, p):
        g = t.step(.45, .8, t.noise(p, 3.5 * scale, 6, .65)) * dirt; s = t.step(.66, .70, t.noise(p * (1, 1, .22), 45 * scale, 4, .7)) * scr
        c = t.mix(g, t.mix(s, col, tuple(.5 * a + .28 for a in col)), dirtcol); return t.pbr(Base_Color=c, Metallic=metal, Roughness=rough + g * .25 + s * .2 + (t.noise(p, 9, 3) - .5) * .12, Specular_IOR_Level=spec, Normal=t.bump(t.noise(p, 240, 2) * bump, 1.))
    return f
def floor(t, p):
    u, v = (p.x + 1) / 20, (p.y + 6) / 12; uv = t.xyz(u, v, 0); ty, st, we = img(t, 'floor_a.png', uv); nu, ye, _ = img(t, 'floor_b.png', uv)
    big = t.noise(p, .55, 4, .6); mid = t.noise(p, 3.2, 5, .62); fin = t.noise(p, 60, 4, .65); grit = t.noise(p, 700, 2, .6)
    paint = t.mix(mid, (.275, .280, .272), (.385, .385, .37)) * (.84 + .32 * big) * (.965 + .07 * fin)
    bare = t.mix(t.step(.3, .7, fin), (.150, .143, .130), (.27, .258, .238)); off = t.step(.665, .69, mid * .55 + big * .25 + fin * .26).max(we * t.step(.30, .5, we + (fin - .5) * .4))
    lost = t.step(.56, .60, t.noise(p, 26, 5, .7) * .75 + mid * .25); c = t.mix(off, paint, bare); keep = (1 - lost * .75) * (1 - off * .8)
    c = t.mix(nu * keep * .92, c, (.030, .032, .036)); c = t.mix(ye * keep * .92, c, (.56, .34, .018))
    c = t.mix((ty * 1.5 * (.55 + .9 * fin)).min(.93), c, (.022, .021, .021)); c = t.mix((st * .95).min(.8), c, (.060, .050, .040)); c = c * (1 - t.step(.5, .85, t.noise(p * (1, 1.6, 1), 1.3, 6, .68)) * .34)
    ro = .30 + (mid - .5) * .22 + off * .35 + ty * .22 - st * .10 + (fin - .5) * .16 + t.step(.55, .75, t.noise(p, 7, 5, .7)) * .12
    h = grit * .00012 + fin * .0006 + t.noise(p, 1.6, 2) * .0045 - off * .0004 - st * .0003 + (nu + ye).min(1) * keep * .0002
    return t.pbr(Base_Color=c, Roughness=ro.max(.12), Specular_IOR_Level=.45, Normal=t.bump(h, 1.))
def ply(t, p):
    uv = t.xyz((p.y + 2) / 4, p.z / 2.2, 0); sc, se, go = img(t, 'ply.png', uv); sh = t.hash(t.math('GREATER_THAN', p.y, -.78) + t.math('GREATER_THAN', p.y, .44) * 2 + t.math('GREATER_THAN', p.z, 1.62) * 5 + 3)
    q = t.xyz(p.y * 2.6 + sh * 9, p.z * .50 + sh * 31, sh * 7); w = t.noise(q, 1.25, 2, .45); band = (w * 15 + t.noise(p, 40, 2) * .10).frac(); late = t.step(.25, .85, band) * t.step(1, .93, band)
    fib = t.noise(t.xyz(p.x, p.y * 230, p.z * 5), 1, 3, .7); blot = t.noise(p * (1, 1.8, 1), 2.1, 4, .6); tone = (late * .42 + (fib - .5) * .6 + (blot - .5) * .8 + sh * .22 + .08).clamp()
    c = t.mix(tone, (.365, .235, .118), (.175, .096, .041)); c = t.mix(go, c, t.mix(fib, (.62, .44, .25), (.36, .22, .11))); fin = t.noise(p, 55, 4, .7)
    c = t.mix((sc * 1.15).min(.88), c, (.040, .035, .031)); c = t.mix(se * .9, c, (.028, .022, .017)); lowd = t.step(.38, .0, p.z + (blot - .5) * .4) * .5; c = t.mix(lowd * (.4 + .6 * fin), c, (.085, .070, .055)); c = t.mix(t.step(.50, .74, t.noise(p, 1.7, 5, .65)) * .55, c, (.095, .068, .045)); c = t.mix(t.step(.60, .66, t.noise(t.xyz(p.x, p.y * 3.2, p.z * 1.1), 3, 6, .72)) * .5 * t.step(1.7, .3, p.z), c, (.05, .042, .036))
    return t.pbr(Base_Color=c, Roughness=.62 + (fib - .5) * .2 - sc * .12, Specular_IOR_Level=.35, Normal=t.bump(fib * .0004 - late * .0002 - go * .0025 - se * .0020 + fin * .0004, 1.))
def ply_paint(t, p):
    """the same boards rolled with matte dark grey paint, hit every week: bare wood where it tore off, chalky scrapes, thin smears of other cars, dust"""
    uv = t.xyz((p.y + 2) / 4, p.z / 2.2, 0); sc, se, go = img(t, 'ply.png', uv); sh = t.hash(t.math('GREATER_THAN', p.y, -.78) + t.math('GREATER_THAN', p.y, .44) * 2 + t.math('GREATER_THAN', p.z, 1.62) * 5 + 3)
    q = t.xyz(p.y * 2.6 + sh * 9, p.z * .50 + sh * 31, sh * 7); w = t.noise(q, 1.25, 2, .45); band = (w * 15 + t.noise(p, 40, 2) * .10).frac(); late = t.step(.25, .85, band) * t.step(1, .93, band); fib = t.noise(t.xyz(p.x, p.y * 230, p.z * 5), 1, 3, .7); fin = t.noise(p, 55, 4, .7); blot = t.noise(p * (1, 1.8, 1), 2.1, 4, .6)
    wood = t.mix((late * .45 + (fib - .5) * .6 + .2).clamp(), (.31, .208, .120), (.150, .092, .048)); hit = (-(p.y * p.y * 1.25 + (p.z - .62) * (p.z - .62) * 3.4)).exp()
    chip = t.noise(t.xyz(p.x, p.y * 1.15, p.z * .55), 7, 6, .70) * .62 + t.noise(t.xyz(p.x, p.y * 60, p.z * 7), 1, 3, .6) * .20 + hit * .165; torn = t.step(.590, .600, chip); ed = lambda v, k: t.step(.013, .003, (v - k).abs())
    seam = ed(p.y, -.78).max(ed(p.y, .44)).max(ed(p.z, 1.62) * t.math('LESS_THAN', p.y, -.78)).max(ed(p.z, .52) * t.math('GREATER_THAN', p.y, .44)).max(ed(p.y.abs(), 2.)).max(ed(p.z, 2.194)); seam = seam * t.step(.47, .55, t.noise(p, 16, 5, .7)); bare = torn.max(seam).max(t.step(.45, .75, go) * .9)
    c = t.mix(blot, (.056, .054, .051), (.088, .085, .080)) * (.88 + .24 * fin) * (1 - late * .14); c = t.mix(t.step(.50, .80, t.noise(p, 2.6, 6, .68)) * .30, c, (.16, .150, .135)); c = t.mix(t.step(.35, .0, p.z + (blot - .5) * .3) * .35, c, (.17, .158, .138))
    streak = lambda k, a, b: t.step(a, b, t.noise(t.xyz(k * 7.3, p.y * 2.3 + k, p.z * 34 + p.y * k * 1.7), 1, 4, .62)) * hit * t.step(.42, .60, t.noise(p + t.xyz(k, 0, 0), 24, 4, .7))
    c = t.mix((sc * .85).min(.6), c, (.235, .225, .205)); c = t.mix(streak(1., .60, .66) * .75, c, (.42, .41, .38)); c = t.mix(streak(2.6, .64, .68) * .8, c, (.055, .105, .175)); c = t.mix(streak(4.1, .65, .69) * .75, c, (.215, .022, .018))
    c = t.mix(bare, c, wood * (.75 + .4 * fin)); c = t.mix(se * .9, c, (.014, .012, .011))
    return t.pbr(Base_Color=c, Roughness=.75 + (fin - .5) * .16 - sc * .10, Specular_IOR_Level=.35, Normal=t.bump(fib * .0003 - late * .0002 - go * .0025 - se * .0020 + fin * .0004 - bare * .0004 + t.noise(p, 330, 2) * .0002, 1.))
def concrete(col=(.30, .295, .28)):
    def f(t, p):
        big = t.noise(p, 1.1, 5, .62); fin = t.noise(p, 34, 5, .7); hole = t.step(.17, .10, t.voro(p, 24)[0]) * t.math('GREATER_THAN', t.sep(t.voro(p, 24)[1])[0], .62); run = t.step(.52, .78, t.noise(t.xyz(p.x * 7, p.y * 7, p.z * .55), 1, 4, .65)); brd = ((p.z * 4).frac() - .5).abs()
        c = t.mix(big, tuple(a * .72 for a in col), tuple(a * 1.25 for a in col)) * (.88 + .24 * fin); c = t.mix(run * .45, c, (.095, .088, .078)); c = t.mix(hole * .8, c, (.05, .047, .042)); return t.pbr(Base_Color=c, Roughness=.85, Specular_IOR_Level=.3, Normal=t.bump(fin * .002 - hole * .004 + t.step(.485, .5, brd) * .002 + big * .004, 1.))
    return f
def cladding(t, p):
    d = t.step(.42, .75, t.noise(t.xyz(p.x * 3, p.y * 3, p.z * .25), 1, 5, .65)); g = t.step(1.4, 0, p.z) * .35; c = t.mix(d * .30 + g * t.noise(p, 2.2, 4), (.36, .375, .385), (.13, .125, .118)); return t.pbr(Base_Color=c, Roughness=.42 + d * .2, Specular_IOR_Level=.4)
def pane(t, p):
    fr = t.node('Fresnel'); fr.inputs[0].default_value = 1.5; sm = t.step(.55, .8, t.noise(p, 4, 5, .65)); g = t.bsdf('Glossy', Color=(1, 1, 1), Roughness=.004); s = t.mixs((V(t, fr.outputs[0]) * 1.7).min(1) * (1 - t.light('Is Shadow Ray')), t.bsdf('Transparent', Color=(.86, .915, .89)), g); return t.mixs(.012 + sm * .022, s, t.bsdf('Diffuse', Color=(.6, .62, .6)))
def screen(t, p): return t.pbr(Base_Color=(.006, .007, .009), Roughness=.12)
def lamp_panel(t, p): return t.pbr(Base_Color=(.75, .75, .74), Roughness=.4)
def cable(t, p): a = ((p.x * 70 + t.geo('Normal').y * .8 + t.geo('Normal').z * .8) * 6.283).sin(); return t.pbr(Base_Color=t.mix(a * .5 + .5, (.05, .048, .045), (.30, .29, .27)), Metallic=.9, Roughness=.42, Normal=t.bump(a * .0008, 1.))
MATS = dict(floor=floor, ply=ply_paint if WALL == 'paint' else ply, concrete=concrete(), kick=concrete((.24, .245, .245)), cladding=cladding, glass=pane, screen=screen, lampbox=lamp_panel, cable=cable, steel=worn((.115, .130, .150), .42, .35, .45), column=worn((.21, .235, .25), .45, .25, .4), alu=worn((.52, .53, .54), .36, .3, .25, 1.), galv=worn((.40, .41, .42), .42, .4, .4, .9), bare=worn((.33, .325, .32), .34, .6, .5, 1.), roof=worn((.10, .105, .11), .7, 0, .2),
    yellow=worn((.60, .37, .02), .42, .3, .45), black=worn((.018, .018, .020), .46, .3, .3), rubberb=worn((.02, .02, .021), .68, .1, .4), blue=worn((.030, .085, .19), .38, .35, .35), doorg=worn((.22, .27, .29), .45, .2, .3), white=worn((.62, .62, .60), .5, .2, .35), extred=worn((.36, .012, .012), .3, .2, .2), wood=ply, lensg=lambda t, p: t.pbr(Base_Color=(.004, .004, .008), Roughness=.03, Coat_Weight=1.), hazard=None, orange=worn((.60, .16, .015), .5, .3, .4))
def hazard(t, p):
    k = ((p.y + p.z) * 5.2).frac(); w = t.step(.50, .60, t.noise(p, 24, 5, .7) * .8 + .1); c = t.mix(t.step(.49, .51, k), (.60, .38, .02), (.02, .02, .021)); return t.pbr(Base_Color=t.mix(w, c, (.12, .115, .11)), Roughness=.45 + w * .2)
MATS['hazard'] = hazard
# ------------------------------------------------------------------ the tow cable. pose(t) sets it for film second t
ROPE, NR, NP, ND, LAY, END = .0115, 48, 900, 60000, .13, .075; FOOT = np.array([.045, 0, -.010]); SNAP = 45.9; GONE = 3.7          # GONE: from here on the wreck covers the cable, until the car stands again
def towline(t, p):
    """laid steel rope: six strands with their wires, old grease between them, some rust, bright where it runs over sheaves"""
    n = t.node('UVMap', uv_map='u'); u, v, _ = t.sep(V(t, n.outputs[0])); a = ((v + u / LAY) * 6.2832 * 6 + 1.5708).sin(); q = t.xyz(u, v * .06, 0); g = t.noise(q, 60, 4, .6); wires = ((v * 42 - u * 160) * 6.2832).sin() * .5 + .5; rust = t.step(.50, .66, t.noise(q, 11, 5, .65)) * t.step(-.6, .5, a)
    worn_ = t.step(.35, .9, a) * t.step(.50, .66, t.noise(q, 7, 3)) * (.45 + .55 * wires); c = t.mix(g, (.012, .010, .009), (.045, .040, .034)); c = t.mix(rust * .75, c, (.115, .044, .016)); c = t.mix(worn_, c, (.60, .585, .55))
    return t.pbr(Base_Color=c, Metallic=t.mix(worn_, .3, 1.), Roughness=(.44 - worn_ * .14 + rust * .3 + (g - .5) * .3).clamp(), Specular_IOR_Level=.6, Normal=t.bump(wires * .0006 + g * .0003, 1.))
def forged(t, p):
    g = t.noise(p, 40, 4, .65); ru = t.step(.48, .62, t.noise(p, 26, 5, .7)); w = t.step(.58, .66, t.noise(p, 55, 4, .7)); c = t.mix(ru, (.060, .056, .052), (.125, .048, .018)); c = t.mix(w, c, (.42, .41, .39)); return t.pbr(Base_Color=c, Metallic=t.mix(ru, .8, .1), Roughness=.42 + ru * .35, Normal=t.bump(g * .0016, 1.))
def hook_parts():
    """(eye and ferrule on the rope, hook on the car) around the point where the rope meets the car. -x = towards the block"""
    A, B = M(), M(); a = np.linspace(0, 2 * np.pi, 49); A.tube(np.stack([-.034 + .034 * np.cos(a), 0 * a, .030 * np.sin(a)], -1), .0095, 14, False); A.tube([(-.064, 0, 0), (-.0641, 0, 0), (-.072, 0, 0), (-.150, 0, 0), (-.158, 0, 0), (-.1581, 0, 0)], [.006, .015, .020, .020, .015, .008], 20)
    for x in (-.090, -.110, -.130): A.tube([(x, 0, 0), (x - .0005, 0, 0), (x - .0055, 0, 0), (x - .006, 0, 0)], [.020, .0215, .0215, .020], 20)
    k = np.linspace(np.pi / 2, 1.5 * np.pi, 22); arc = np.stack([.016 + .038 * np.cos(k), .038 * np.sin(k), 0 * k], -1); P = np.concatenate([[(.20, .038, 0), (.12, .038, 0), (.05, .038, 0)], arc, [(.034, -.040, 0), (.052, -.046, 0)]]); r = np.concatenate([[.012] * 3, np.full(22, .013), [.010, .005]]); B.tube(P, r, 16); B.box(.185, .205, -.05, .09, -.06, .09, .004)
    for y, z in ((-.03, .07), (.07, .07), (-.03, -.04), (.07, -.04)): B.tube([(.186, y, z), (.176, y, z)], .012, 6)
    return A, B
def me_uv(me, n):
    """u = metres along the rope, v = 0..1 round it, for each corner of a tube made of rings with n points"""
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); j = (vi % n).reshape(-1, 4).astype(float); w = (j.max(1) == n - 1) & (j.min(1) == 0); j[w] = np.where(j[w] == 0, n, j[w]); return np.stack([vi // n * (4.1 / NP), j.ravel() / n], -1)
_laid = None
def laid():
    """how the slack rope lies on the floor once the car has rolled away: world curve with two lazy loops, x from the slot to the car"""
    global _laid
    if _laid is None:
        s = np.linspace(0, 1, 1500); x = .10 + 3.62 * s; y = (.20 * np.sin(s * 7.0 + .3) + .035 * np.sin(s * 19)) * np.clip(s * 5, 0, 1) * (1 - .55 * s); z = np.full_like(s, ROPE + .001)
        for c, w, R, sg in ((.27, .075, .22, 1),): a = 2 * np.pi * mats.clock.smoother((s - c + w) / (2 * w)); x = x + R * np.sin(a); y = y + sg * R * (1 - np.cos(a)); z = z + .019 * np.exp(-((a - 5.4) / .5) ** 2) * (np.abs(s - c) < w)
        y -= y[0]; _laid = np.stack([x, y, z], -1)
    return _laid
def even(P, n):
    k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); q = np.linspace(0, k[-1], n); return np.stack([np.interp(q, k, P[:, i]) for i in range(3)], -1)
def rope(t):
    """centre line of the rope at film second t, NP points from the foot of the block to the hook of the car"""
    t = float(t); C = mats.clock; hook = np.array([.35 + float(C.drive(t)), 0, .19 + (C.hop(t) if t < 41.5 else 0)]); s = np.linspace(0, 1, NP); line = FOOT + (hook - FOOT) * s[:, None]
    if t < 1.5: line[:, 2] -= .02 * np.sin(np.pi * s) * min(1, hook[0] / 8); return line
    if t < 10:          # impact: the hook comes closer to the block and the rope, as long as before, sags to the floor and to the side
        hook[0] = max(hook[0], .075); full = np.linalg.norm(np.array([.35, 0, .19]) - FOOT); c = np.linalg.norm(hook - FOOT); bow = 2 / np.pi * np.sqrt(max(c * (full - c), 0)) * np.sin(np.pi * s); Q = FOOT + (hook - FOOT) * s[:, None] + bow[:, None] * np.array([0, -.8, -.6]); Q[:, 2] = np.maximum(Q[:, 2], np.where(Q[:, 0] < .12, -.01, ROPE * .9)); return Q
    if t < SNAP + .13:
        L = laid(); k = np.clip((hook[0] - .30 - L[0, 0]) / (L[-1, 0] - L[0, 0]), .02, 1); m = int(k * (len(L) - 1)) + 1; P = L[:m]; a = P[-1]; d = P[-1] - P[max(0, m - 12)]; d = d / max(np.linalg.norm(d), 1e-6); q = np.linspace(0, 1, 60)[1:, None]; b1 = a + d * .16; b2 = hook + np.array([-.10, 0, -.12]); lift = (1 - q) ** 3 * a + 3 * q * (1 - q) ** 2 * b1 + 3 * q * q * (1 - q) * b2 + q ** 3 * hook
        slack = even(np.concatenate([[FOOT], P, lift]), NP); slack[:, 2] = np.maximum(slack[:, 2], np.where(slack[:, 0] < .12, -.01, ROPE * .9))
        if t <= SNAP: return slack
    w = t - SNAP; tau = max(0., w - .10); a = .085 * np.exp(-tau * 8.) * np.clip(w / .10, 0, 1); f = 2 * np.pi * 13
    vib = a * (np.sin(np.pi * s) * np.cos(f * tau) + .45 * np.sin(2 * np.pi * s) * np.cos(2 * f * tau + .6) + .22 * np.sin(3 * np.pi * s) * np.cos(3 * f * tau + 1.4)); Q = line.copy(); Q[:, 2] += vib; Q[:, 1] += .45 * a * np.sin(np.pi * s) * np.sin(f * tau * .93)
    if w < .12: k = np.clip(w / .12, 0, 1) ** 2.2; Q = slack + (Q - slack) * k; Q[:, 2] += .12 * np.sin(np.pi * k) * np.sin(np.pi * s)
    Q[:, 2] = np.maximum(Q[:, 2], np.where(Q[:, 0] < .12, -.01, ROPE * .9)); return Q
def rings(P):
    """skin of the rope: six strands wound round the centre line. It ends inside the ferrule of the eye"""
    k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); q = np.linspace(0, k[-1] - END, NP); P = np.stack([np.interp(q, k, P[:, i]) for i in range(3)], -1)
    t = np.gradient(P, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); u = np.cross(t, [0, 0, 1.]); n = np.linalg.norm(u, axis=1, keepdims=True); u = np.where(n > 1e-3, u / np.maximum(n, 1e-9), [0, 1., 0]); w = np.cross(u, t); a = np.arange(NR) * 2 * np.pi / NR
    R = ROPE * (.80 + .20 * np.abs(np.cos(3 * (a[None] + np.arange(NP)[:, None] * (4.1 / NP) / LAY * 2 * np.pi))) ** .7); return (P[:, None] + R[..., None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None])).reshape(-1, 3).astype(np.float32)
_hook = None
def hook_at(t):
    global _hook
    if _hook is None: A, B = hook_parts(); _hook = np.concatenate(A.v), np.concatenate(B.v)
    P = rope(t); p = P[-1]; k = max(1, int(.12 / max(np.linalg.norm(P[-1] - P[-2]), 1e-4))); x = P[-1] - P[-1 - min(k, NP - 1)]; x /= max(np.linalg.norm(x), 1e-9); y = np.cross([0, 0, 1.], x); y /= max(np.linalg.norm(y), 1e-9); z = np.cross(x, y); return np.concatenate([_hook[0] @ np.stack([x, y, z]) + p, _hook[1] + p]).astype(np.float32)
_dust = None
def pose(t, fps=60):
    """tow cable for the picture at film second t: call it once per picture. Motion blur works through the 'velocity' attribute (metres per second at 60 pictures per second)"""
    global _dust
    o = bpy.data.objects.get('H tow line'); d = bpy.data.objects.get('H cable dust')
    if not o: return
    t = float(t); hide = GONE <= t < 42.2
    for x in (o, bpy.data.objects['H tow hook']):
        if x.hide_render != hide: x.hide_render = x.hide_viewport = hide
    if not hide:
        e = .25 / fps; a, b, c = (rings(rope(k)) for k in (t - e, t, t + e)); me = o.data; me.vertices.foreach_set('co', b.ravel()); me.attributes['velocity'].data.foreach_set('vector', ((c - a) / (2 * e)).ravel()); me.update()
        a, b, c = (hook_at(k) for k in (t - e, t, t + e)); me = bpy.data.objects['H tow hook'].data; me.vertices.foreach_set('co', b.ravel()); me.attributes['velocity'].data.foreach_set('vector', ((c - a) / (2 * e)).ravel()); me.update()
    dh = not (SNAP + .03 < t < 47.2)
    if d.hide_render != dh: d.hide_render = d.hide_viewport = dh
    if not dh:
        if _dust is None:
            r = rng('dust'); s = r.uniform(.02, .97, ND); P = rope(SNAP + .06); i = (s * (NP - 1)).astype(int); p0 = P[i] + r.normal(0, .012, (ND, 3)); clump = .4 + .6 * (np.sin(s * 37 + 1) * np.sin(s * 91) > -.2); v = np.stack([r.normal(0, .22, ND), r.normal(0, .55, ND), r.gamma(2., .46, ND)], -1) * clump[:, None]; _dust = p0, v, r.uniform(.0005, .0015, ND) * (1 + 2 * (r.random(ND) < .02)), r.uniform(2.5, 7, ND), r.uniform(0, .10, ND)
        p0, v, R, k, t0 = _dust; w = np.maximum(t - SNAP - .03 - t0, 0)[:, None]; q = p0 + v * (1 - np.exp(-w * k[:, None])) / k[:, None]; q[:, 1] += .04 * np.sin(q[:, 0] * 9 + w[:, 0] * 2) * w[:, 0]; q[:, 2] = np.maximum(q[:, 2] - .10 * w[:, 0], .001); g = d.data; g.attributes['position'].data.foreach_set('vector', q.astype(np.float32).ravel()); g.attributes['radius'].data.foreach_set('value', (R * (w[:, 0] > 0)).astype(np.float32)); g.update_tag()
# ------------------------------------------------------------------ the place
def build(c, light=LIGHT):
    r = rng('hall'); G = {k: M() for k in MATS}; X0, X1, YN, YF, ZT = -7., 30., -8.5, 9.5, 8.6
    # floor with the slot of the tow cable
    def strip(x0, x1, y0, y1): nx, ny = max(2, int((x1 - x0) / 1.)), 2; g = np.stack([*np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'), np.zeros((nx, ny))], -1); G['floor'].sheet(g)
    strip(X0, X1, .075, YF); strip(X0, X1, YN, -.075); strip(X0, -1.7, -.075, .075)
    for s in (-1, 1): G['bare'].box(0.0, X1, min(s * .024, s * .075), max(s * .024, s * .075), -.012, .0015, .0015)
    for i in range(44):
        for s in (-1, 1): G['black'].cyl(.25 + i * .5, s * .052, .0010, .0022, .0075, 10)
    G['black'].box(0, X1, -.03, .03, -.16, -.15); G['black'].box(0, X1, -.04, -.03, -.15, -.012); G['black'].box(0, X1, .03, .04, -.15, -.012); G['steel'].box(-.02, .0, -.075, .075, -.15, -.001)
    # the block: concrete, steel frame, plywood
    G['concrete'].box(-1.66, -.16, -2., 2., 0, 2.2, .018)
    for y in (-2., -1.0, 0, 1.0, 2.): a = np.clip(y, -1.94, 1.94); G['steel'].box(-.16, -.040, a - .06, a + .06, .0, 2.2, .005)
    for z in (.05, 1.10, 2.14): G['steel'].box(-.158, -.042, -2., 2., z - .05, z + .05, .005)
    for s in (-1, 1):
        G['hazard'].box(-.17, -.035, min(s * 2.0, s * 2.012), max(s * 2.0, s * 2.012), 0, 2.2, .003)
        for z in (.2, .7, 1.3, 1.9): G['galv'].tube([(-.10, s * 2.0, z), (-.10, s * 2.035, z)], .016, 6)
        for x in (-1.45, -.45): G['steel'].tube([(x, s * 1.2, 2.2), (x, s * 1.2, 2.26), (x + .05, s * 1.2, 2.31), (x + .10, s * 1.2, 2.26), (x + .10, s * 1.2, 2.2)], .012, 10)
    ny, nz = 270, 150; Y, Z = np.meshgrid(np.linspace(-2., 2., ny), np.linspace(.006, 2.194, nz), indexing='ij'); d = np.zeros_like(Y)
    for i in range(34): y, z, s, a = r.normal(0, .62), abs(r.normal(.58, .28)), r.uniform(.03, .16), r.uniform(.002, .009); d += a * np.exp(-((Y - y) ** 2 + ((Z - z) * r.uniform(.6, 1.6)) ** 2) / s ** 2)
    d += .0022 * np.sin(Y * 3.1 + 1) * np.sin(Z * 2.2); d *= np.clip((2 - abs(Y)) / .05, 0, 1); d = np.minimum(d, .022); P = np.stack([-d, Y, Z], -1); G['ply'].sheet(P)
    b = [(-2., .006, 1), (2., .006, 0)]; G['ply'].box(-.040, -.024, -2., 2., .006, 2.194, .001); G['ply'].quad((0, -2, .006), (0, -2, 2.194), (-.03, -2, 2.194), (-.03, -2, .006)); G['ply'].quad((0, 2, .006), (-.03, 2, .006), (-.03, 2, 2.194), (0, 2, 2.194)); G['ply'].quad((0, -2, 2.194), (0, 2, 2.194), (-.03, 2, 2.194), (-.03, -2, 2.194))
    # walls: trapezoid sheets above a concrete base
    def clad(a, b, z0, z1, axis, at, sgn):
        n = int((b - a) / .24); u = np.array([0, .30, .42, .88, 1.0]); q = np.array([0, 0, 1, 1, 0]) * .038; s = np.concatenate([a + (i + u[:-1]) * .24 for i in range(n)]); w = np.tile(q[:-1], n); P = np.zeros((len(s), 2, 3)); P[:, :, 2] = [z0, z1]
        if axis == 'x': P[:, :, 0] = s[:, None]; P[:, :, 1] = at + sgn * w[:, None]
        else: P[:, :, 1] = s[:, None]; P[:, :, 0] = at + sgn * w[:, None]
        G['cladding'].sheet(P)
    clad(X0, X1, 1.15, ZT, 'x', YF, -1); clad(X0, X1, 1.15, ZT, 'x', YN, 1); clad(YN, YF, 0, ZT, 'y', X0, 1); clad(YN, YF, 0, ZT, 'y', X1, -1)
    G['kick'].box(X0, X1, YF - .10, YF + .1, 0, 1.15, .012); G['kick'].box(X0, X1, YN - .1, YN + .10, 0, 1.15, .012); G['galv'].box(X0, X1, YF - .115, YF - .02, 1.15, 1.17)
    G['roof'].box(X0, X1, YN, YF, ZT, ZT + .05)
    for x in np.arange(X0 + .5, X1, 5.0):
        for y in (YF - .22, YN + .22):
            for k in (-.13, .13): G['column'].box(x - .12, x + .12, y + k - .009, y + k + .009, 0, ZT, .002)
            G['column'].box(x - .006, x + .006, y - .13, y + .13, 0, ZT, .001); G['column'].box(x - .19, x + .19, y - .19, y + .19, 0, .025); [G['galv'].cyl(x + a * .15, y + b_ * .15, .025, .055, .014, 6) for a in (-1, 1) for b_ in (-1, 1)]
        for z in (ZT - .15, ZT - .95): G['column'].box(x - .07, x + .07, YN, YF, z - .06, z + .06)
        n = 18; ys = np.linspace(YN, YF, n + 1); [G['column'].tube([(x, ys[i], ZT - (.9 if i % 2 else .2)), (x, ys[i + 1], ZT - (.2 if i % 2 else .9))], .035, 6) for i in range(n)]
    # cable trays, pipes, ducts
    for y, z in ((YF - .55, 3.55), (YN + .5, 4.2)):
        for k in (-.15, .15): G['galv'].box(X0, X1, y + k - .003, y + k + .003, z, z + .07, .001)
        for x in np.arange(X0, X1, .30): G['galv'].box(x, x + .03, y - .15, y + .15, z, z + .006, .001)
        for i in range(9): xs = np.linspace(X0, X1, 60); G['rubberb'].tube(np.stack([xs, y - .12 + i * .028 + .010 * np.sin(xs * 1.7 + i), np.full(60, z + .02 + (i % 2) * .018)], -1), .011, 6, False)
        for x in np.arange(X0 + .5, X1, 2.5): G['galv'].box(x - .02, x + .02, y - .17, (YF if y > 0 else YN) if y > 0 else y + .17, z - .045, z - .004)
    G['galv'].tube([(X0, YF - .45, 5.4), (X1, YF - .45, 5.4)], .24, 28); [G['galv'].tube([(x, YF - .45, 5.4), (x + .05, YF - .45, 5.4)], .255, 28) for x in np.arange(X0 + 1, X1, 1.5)]
    for k, m in ((0, 'blue'), (.16, 'galv')): G[m].tube([(X0, YF - .22, 4.35 + k), (X1, YF - .22, 4.35 + k)], .038, 12)
    # safety glass wall on the far side with the cameras behind it
    yg = 5.0; bays = np.arange(-1.1, 11.6, 1.55)
    for i, x in enumerate(bays):
        G['alu'].box(x - .04, x + .04, yg - .04, yg + .04, 0, 2.75, .006); G['alu'].box(x - .11, x + .11, yg - .16, yg + .30, 0, .014); G['alu'].tube([(x, yg + .04, 1.3), (x, yg + .55, .03)], .018, 8); G['alu'].box(x - .05, x + .05, yg + .48, yg + .62, 0, .012)
        for s in (-1, 1): G['black'].box(x + s * .010, x + s * .026, yg - .042, yg - .038, .1, 2.7, .001)
    for x0, x1 in zip(bays[:-1], bays[1:]):
        for z0, z1 in ((.10, .16), (.92, .97), (2.68, 2.75)): G['alu'].box(x0 + .04, x1 - .04, yg - .03, yg + .03, z0, z1, .005)
        G['glass'].quad((x0 + .04, yg, .97), (x1 - .04, yg, .97), (x1 - .04, yg, 2.68), (x0 + .04, yg, 2.68)); G['glass'].quad((x0 + .04, yg, .16), (x1 - .04, yg, .16), (x1 - .04, yg, .92), (x0 + .04, yg, .92))
    def rig(x, y, z, aim, tall=False):
        """high-speed camera on a stand, looking at aim"""
        d = np.array(aim, float) - (x, y, z); d /= np.linalg.norm(d); q = Vector(d).to_track_quat('X', 'Z').to_matrix(); R = np.array(q); o = np.array([x, y, z]); at = lambda a, b, c_: o + R @ np.array([a, b, c_])
        G['black'].box(x - .13, x + .11, y - .055, y + .055, z - .06, z + .06, .008, R, o); G['alu'].box(x - .10, x + .05, y - .058, y + .058, z + .058, z + .068, .003, R, o); G['black'].tube([at(.11, 0, 0), at(.13, 0, 0), at(.131, 0, 0), at(.21, 0, 0), at(.211, 0, 0), at(.25, 0, 0)], [.036, .036, .044, .044, .050, .052], 24); G['lensg'].tube([at(.244, 0, 0), at(.246, 0, 0)], [.046, .040], 24)
        G['black'].tube([at(-.05, 0, .07), at(-.05, 0, .115), at(.03, 0, .115), at(.03, 0, .07)], .009, 8); G['galv'].box(x - .05, x + .05, y - .04, y + .04, z - .10, z - .062, .004); G['black'].cyl(x, y, z - .16, z - .10, .032)
        if tall: G['alu'].box(x - .03, x + .03, y - .03, y + .03, .02, z - .15, .005); [G['alu'].tube([(x, y, .30), (x + .42 * np.cos(a), y + .42 * np.sin(a), .02)], .014, 8) for a in (.6, 2.1, 3.7, 5.3)]; G['alu'].box(x - .22, x + .22, y - .22, y + .22, 0, .02)
        else:
            G['black'].cyl(x, y, z - .55, z - .15, .022)
            for a in (.4, 2.5, 4.6): p1 = np.array([x + .40 * np.cos(a), y + .40 * np.sin(a), .015]); p0 = np.array([x + .03 * np.cos(a), y + .03 * np.sin(a), z - .42]); m = p0 + (p1 - p0) * .52; G['black'].tube([p0, m], .016, 8); G['alu'].tube([m, p1], .011, 8); G['rubberb'].tube([p1 - (0, 0, .014), p1 + (0, 0, .02)], .018, 8)
        s = np.linspace(0, 1, 14); e = np.array([x + r.uniform(-.6, .6), y + r.uniform(.5, 1.1), .012]); b = at(-.13, .02, 0); P = b + (e - b) * s[:, None]; P[:, 2] = np.maximum(.012, b[2] * (1 - s) ** 2.2 + .012); G['rubberb'].tube(P, .0055, 6)
    for i, (x, y, z, tall) in enumerate(((.5, 5.75, 1.25, 0), (1.35, 5.9, .75, 0), (2.4, 5.7, 1.45, 1), (3.6, 5.85, 1.15, 0), (5.2, 5.75, 1.35, 1), (6.9, 5.9, 1.0, 0), (8.6, 5.7, 1.4, 1))): rig(x, y, z, (min(x, 3) * .7 + .6, 0, .75), tall)
    for x, y, z in ((.30, 3.75, .50), (-.9, 3.3, 1.75)): rig(x, y, z, (1.0, 0, .7), z > 1)
    # work lamps on stands behind the glass, desk with screens, stools
    for x, y in ((4.4, 6.6), (9.8, 6.4), (-.6, 6.3)):
        G['black'].cyl(x, y, .25, 2.05, .017); [G['black'].tube([(x, y, .5), (x + .5 * np.cos(a), y + .5 * np.sin(a), .02)], .011, 8) for a in (.3, 2.4, 4.5)]; G['black'].box(x - .30, x + .30, y - .05, y + .05, 1.98, 2.38, .01); G['lampbox'].box(x - .27, x + .27, y - .056, y - .05, 2.01, 2.35, .001)
    G['white'].box(5.6, 8.0, 7.1, 7.85, .72, .75); [G['black'].box(a, a + .05, b_, b_ + .05, 0, .72) for a in (5.65, 7.9) for b_ in (7.15, 7.75)]; G['blue'].box(5.75, 6.2, 7.2, 7.8, .1, .70, .006); [G['alu'].box(5.80, 6.15, 7.185, 7.2, z, z + .02) for z in (.25, .42, .59)]
    for x, a in ((6.05, .1), (6.75, 0), (7.45, -.12)): R = np.array(Matrix.Rotation(a, 3, 'Z')); G['black'].box(x - .30, x + .30, 7.5, 7.53, .88, 1.23, .006, R); G['screen'].box(x - .285, x + .285, 7.495, 7.501, .895, 1.215, .001, R, (x, 7.515, 1.05)); G['black'].box(x - .025, x + .025, 7.53, 7.56, .76, 1.0); G['black'].box(x - .12, x + .12, 7.42, 7.62, .75, .762)
    for x, y in ((6.4, 6.8), (7.3, 6.7)): G['rubberb'].cyl(x, y, .50, .56, .18, 28); G['alu'].cyl(x, y, .10, .50, .025); [G['black'].tube([(x, y, .10), (x + .27 * np.cos(a), y + .27 * np.sin(a), .05)], .014, 8) for a in np.arange(5) * 1.2566]
    # flight cases, tool cart, stack of plywood, barrier, bin, extinguishers
    def case(x, y, z, w, d, h, m='black'):
        G[m].box(x, x + w, y, y + d, z, z + h, .006)
        for a in (0, w): [G['alu'].box(x + a - .012, x + a + .012, y + b_ - .012, y + b_ + .012, z, z + h, .004) for b_ in (0, d)]
        for b_ in (0, d): [G['alu'].box(x, x + w, y + b_ - .012, y + b_ + .012, z + k - .012, z + k + .012, .004) for k in (0, h * .68, h)]
        for k in (.25, .75): G['galv'].box(x + w * k - .05, x + w * k + .05, y - .016, y - .004, z + h * .60, z + h * .76, .003)
    case(3.0, 7.6, .12, 1.1, .6, .62); case(3.1, 7.62, .76, .8, .55, .42); case(.4, 7.7, .12, 1.2, .7, .8); case(9.4, 7.5, .12, .9, .6, .55); [G['rubberb'].cyl(a, 7.8, 0, .10, .05, 14) for a in (3.12, 3.95, .55, 1.45, 9.5, 10.2)]
    G['blue'].box(10.9, 11.7, 6.5, 7.0, .18, .92, .01); [G['alu'].box(10.94, 11.66, 6.488, 6.5, .24 + i * .13, .26 + i * .13) for i in range(5)]; G['rubberb'].box(10.88, 11.72, 6.48, 7.02, .92, .95); [G['rubberb'].cyl(a, b_, 0, .16, .06, 16) for a in (11.0, 11.6) for b_ in (6.56, 6.94)]
    for i in range(9): G['wood'].box(-5.2 + r.uniform(-.02, .02), -2.8 + r.uniform(-.02, .02), 5.6, 6.82, .12 + i * .021, .12 + i * .021 + .019, .001)
    for y in (5.7, 6.2, 6.7): G['wood'].box(-5.2, -2.8, y, y + .09, 0, .12, .003)
    for i in range(3):                                          # concrete barriers by the far wall
        x = 12.6 + i * 2.6; pr = np.array([(-.30, 0), (-.30, .10), (-.12, .30), (-.08, .85), (.08, .85), (.12, .30), (.30, .10), (.30, 0)]); a = np.column_stack([np.full(8, x), 4.9 + pr[:, 0], pr[:, 1]]); b_ = a + (2.4, 0, 0); G['concrete'].add(np.concatenate([a, b_]), [(j, (j + 1) % 8, (j + 1) % 8 + 8, j + 8) for j in range(8)] + [tuple(range(8))[::-1], tuple(range(8, 16))])
        G['hazard'].box(x + .02, x + 2.38, 4.815, 4.822, .55, .80, .001)
    G['galv'].cyl(2.35, 9.0, 0, .85, .27, 30); G['black'].cyl(2.35, 9.0, .85, .87, .28, 30)
    for x in (4.75, 14.7): G['extred'].cyl(x, 9.26, .75, 1.25, .075, 24); G['black'].cyl(x, 9.26, 1.25, 1.31, .028); G['rubberb'].tube([(x, 9.24, 1.30), (x + .09, 9.22, 1.22), (x + .10, 9.22, .95)], .010, 8); G['white'].box(x - .13, x + .13, 9.38, 9.39, 1.5, 1.8, .002); G['extred'].box(x - .11, x + .11, 9.372, 9.381, 1.52, 1.78, .002)
    # doors in the far wall, switch cabinets
    def door(x, w, h, m='doorg'):
        G['column'].box(x - .07, x, 9.33, 9.42, 0, h + .07); G['column'].box(x + w, x + w + .07, 9.33, 9.42, 0, h + .07); G['column'].box(x - .07, x + w + .07, 9.33, 9.42, h, h + .07); G[m].box(x, x + w, 9.355, 9.40, .01, h, .003); G['alu'].box(x + .05, x + .09, 9.34, 9.356, .98, 1.16); G['alu'].tube([(x + .07, 9.345, 1.06), (x + .07, 9.30, 1.06), (x + .20, 9.30, 1.06)], .010, 10); G['galv'].box(x + .02, x + w - .02, 9.35, 9.356, .03, .25, .001); [G['galv'].cyl(x + w, 9.35, z, z + .1, .012, 10) for z in (.25, 1.0, h - .3)]
    door(8.0, .95, 2.1); door(8.95 + .01, .95, 2.1); door(-3.9, 1.0, 2.1)
    G['column'].box(14.9, 15.05, 9.2, 9.42, 0, 4.4); G['column'].box(19.0, 19.15, 9.2, 9.42, 0, 4.4); G['column'].box(14.9, 19.15, 9.1, 9.42, 4.3, 4.7)
    for i in range(43): G['doorg'].box(15.05, 19.0, 9.33, 9.36, i * .10, i * .10 + .092, .012)
    for x, w, h in ((.9, .7, 1.7), (1.62, .5, 1.7), (11.2, .8, 1.9)): G['white'].box(x, x + w, 9.02, 9.30, .10, h, .006); G['black'].box(x + .04, x + .07, 9.012, 9.02, h * .5, h * .5 + .12); G['black'].box(x + w * .35, x + w * .75, 9.012, 9.02, h - .32, h - .12, .002); [G['galv'].tube([(x + k, 9.18, h), (x + k, 9.18, 3.5)], .018, 8) for k in (.12, .2, .28)]
    # steel stair to a gallery with a yellow rail
    sx, sy, n, ri, go_ = 12.2, 8.2, 16, .185, .26; zt = n * ri
    for i in range(n): G['galv'].box(sx + i * go_, sx + i * go_ + .28, sy, sy + .9, (i + 1) * ri - .03, (i + 1) * ri, .003)
    for y in (sy - .02, sy + .92): a = np.arctan2(ri, go_); L = np.hypot(n * go_, zt); G['column'].box(sx, sx + L, y - .02, y + .02, -.10, .12, .003, np.array(Matrix.Rotation(-a, 3, 'Y')), (sx, y, 0))
    for k in (.5, 1.0): G['yellow'].tube([(sx, sy, ri + k), (sx + n * go_, sy, zt + k), (28., sy, zt + k)], .021, 12)
    for i in range(0, n + 1, 4): G['yellow'].tube([(sx + i * go_, sy, i * ri), (sx + i * go_, sy, i * ri + 1.0 + (ri if i == 0 else 0))], .019, 10)
    G['galv'].box(sx + n * go_, 28., sy - .03, YF - .05, zt - .06, zt, .003); G['column'].box(sx + n * go_, 28., sy - .06, sy - .02, zt - .22, zt); [G['yellow'].tube([(x, sy, zt), (x, sy, zt + 1.0)], .019, 10) for x in np.arange(sx + n * go_ + 1.5, 28, 1.5)]
    # yellow safety rail in front of the glass, open where the cameras look through
    for x0, x1 in ((-5.5, -1.9), (12.2, 24.)):
        for z in (.55, 1.05): G['yellow'].tube([(x0, 4.35, z), (x1, 4.35, z)], .024, 12)
        for x in np.arange(x0, x1 + .1, 1.2): G['yellow'].tube([(x, 4.35, 0), (x, 4.35, 1.05)], .024, 12); G['yellow'].box(x - .08, x + .08, 4.27, 4.43, 0, .012)
    for i in range(5): x, y = (-1.3, 2.75, 3.1, 11.8, 12.1)[i], (2.9, 7.1, 7.3, 3.6, 3.9)[i]; G['orange'].box(x - .16, x + .16, y - .16, y + .16, 0, .03, .008); G['orange'].tube([(x, y, .03), (x, y, .25), (x, y, .251), (x, y, .36), (x, y, .361), (x, y, .50)], [.115, .072, .073, .050, .049, .022], 24)
    # near side: what the bodywork reflects from behind the camera
    for x in (2, 6.5): G['black'].box(x, x + 1.4, -8.0, -7.3, .1, 1.1, .01)
    door_y = -8.4; G['doorg'].box(10, 14, door_y, door_y + .03, 0, 4.2)
    # lamps: rows along X. Each lamp is a steel box with a bright matt face
    L = []; wd, ln, gap = .42, 1.62, .14; z = 5.35
    rows = [(-5.6, z, .50), (-3.1, z, .18), (-.9, z, .0), (1.5, z, .0), (3.9, z, -.22)]; xs = np.arange(-1.2, 19.0, ln + gap)
    for j, (y, zz, tilt) in enumerate(rows):
        R = np.array(Matrix.Rotation(tilt, 3, 'X')); G['galv'].box(xs[0] - .5, xs[-1] + 2.2, y - .02, y + .02, zz + .20, zz + .24)
        for i, x in enumerate(xs):
            o = (x + ln / 2, y, zz); G['white'].box(x - .015, x + ln + .015, y - wd / 2 - .02, y + wd / 2 + .02, zz + .006, zz + .12, .008, R, o)
            for k in (-1, 1): G['white'].box(x - .015, x + ln + .015, y + k * (wd / 2 + .016) - .006, y + k * (wd / 2 + .016) + .006, zz - .045, zz + .03, .002, R, o)
            L.append((f'L row{j} {i}', o, (tilt, 0, 0), ln, wd, 1.0)); [G['galv'].tube([(x + k * ln, y, zz + .12), (x + k * ln, y, ZT - 1.0)], .004, 5) for k in (.2, .8)]
    # two banks on the near side at an angle: the long reflection in the doors
    for j, (y, zz) in enumerate(((-7.3, 3.55), (-7.45, 3.0))):
        for i, x in enumerate(xs): o = (x + ln / 2, y, zz); R = np.array(Matrix.Rotation(1.15, 3, 'X')); G['white'].box(x - .015, x + ln + .015, y - wd / 2 - .02, y + wd / 2 + .02, zz + .006, zz + .10, .008, R, o); L.append((f'L side{j} {i}', o, (1.15, 0, 0), ln, wd, .55))
    for x in np.arange(-1, 19.5, 2.5): G['column'].box(x - .03, x + .03, -7.75, -7.69, 0, 4.0)
    # ---- write
    for k, g in G.items():
        if not g.v: continue
        me = mesh('H ' + k, np.concatenate(g.v), g.f, True); o = bpy.data.objects.new('H ' + k, me); c.objects.link(o); m, t, p = new(k); mats.out(t, MATS[k](t, p)); me.materials.append(m)
        if k not in ('floor',): me.set_sharp_from_angle(angle=math.radians(38))
    g = M(); q = np.linspace(.02, X1, 400); g.tube(np.stack([q, 0 * q, np.full(400, -.0105)], -1), ROPE, 12); me = mesh('H tow cable', np.concatenate(g.v), g.f); o = bpy.data.objects.new('H tow cable', me); c.objects.link(o); m, t, p = new('cable'); mats.out(t, cable(t, p)); me.materials.append(m)
    g = M(); g.tube(rope(46.6), ROPE, NR, False); me = mesh('H tow line', np.concatenate(g.v), g.f); me.uv_layers.new(name='u'); uv = me_uv(me, NR); me.uv_layers['u'].data.foreach_set('uv', uv.astype(np.float32).ravel()); me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); o = bpy.data.objects.new('H tow line', me); c.objects.link(o); m, t, p = new('towline'); mats.out(t, towline(t, p)); me.materials.append(m)
    A, B = hook_parts(); n = A.n; me = mesh('H tow hook', np.concatenate(A.v + B.v), A.f + [tuple(i + n for i in q) for q in B.f]); me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); me.set_sharp_from_angle(angle=.7); o = bpy.data.objects.new('H tow hook', me); c.objects.link(o); m, t, p = new('forged'); mats.out(t, forged(t, p)); me.materials.append(m)
    d = bpy.data.pointclouds.new('H cable dust'); d.resize(ND); o = bpy.data.objects.new('H cable dust', d); c.objects.link(o); d.attributes.new('radius', 'FLOAT', 'POINT') if 'radius' not in d.attributes else 0; m, t, p = new('puff'); mats.out(t, t.mixs(.45, t.bsdf('Transparent', Color=(1, 1, 1)), t.bsdf('Diffuse', Color=(.68, .66, .62)))); d.materials.append(m); o.hide_render = True
    pose(48.)
    for n, o, ro, a, b_, e in L: l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = a, b_; l.energy = 62 * e * light * a * b_ / .68; l.color = (1., .985, .96); x = bpy.data.objects.new(n, l); c.objects.link(x); x.location = o; x.rotation_euler = ro
    w = bpy.data.worlds.get('hall') or bpy.data.worlds.new('hall'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1); bpy.context.scene.world = w
    print('hall', sum(len(o.data.vertices) for o in c.objects if o.type == 'MESH'), 'vertices', len(L), 'lamps'); return c
CAMS = dict(film1=((2.4, -4.6, .75), (1.4, 0, .75), 35), film2=((5.2, -3.6, 2.2), (.6, .4, .5), 32), film3=((3.5, -5, 1.2), (3.5, 5, 1.2), 28), last=((4.7, -3.4, 1.16), (5.7, -.35, .92), 34), rope=((3.3, -2.6, .9), (2.6, 0, .1), 28), film4=((-.2, -3.2, .5), (6, 1.5, .9), 28), face=((3.2, -1.8, 1.1), (0, -.3, .9), 32), wide=((9, -6.5, 2.5), (.5, 2.5, 1.4), 20))
if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--') + 1:]; sc = fresh(); c = coll('hall'); build(c)
    if 'save' in A: save(c, 'hall')
    v = [a for a in A if a in CAMS]
    if v:
        gpu(48, (1280, 720)); C = coll('T')
        for p in ('body', 'mech', 'cabin', 'dummy'):
            if 'car' in A and os.path.exists(f'{ROOT}/parts/{p}.blend'):
                for o in load(p).all_objects: mats.dress(o); o.location.x = .6
        if 'rope' in v:
            v.remove('rope')
            for k in (42.5, 44.5, 45.95, 45.99, 46.03, 46.12, 46.5, 46.9): pose(k); shot(f'out/look/rope_{k:.2f}.jpg', CAMS['rope'], (960, 540), 48)
        for a in v: shot(f'out/look/hall_{a}.jpg', CAMS[a], (1280, 720), 64)
