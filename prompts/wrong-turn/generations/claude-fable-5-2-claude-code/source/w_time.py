"""TIME: one long porcelain body, from baby to very old. Every moment of a life stacked behind the last.
blender -b --factory-startup -P w_time.py -- out.png [samples] [scale]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figs import *
from film import *
sm, sc = SAMPLES, SCALE
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
setup(samples=sm, scale=sc, bloom=.16); s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.006, .009, .022, 1)

def porcelain():
    m = Mat('porcelain', rough=.10, Subsurface_Weight=.22, Subsurface_Radius=(.6, .45, .35), Subsurface_Scale=.10, Coat_Weight=1., Coat_Roughness=.03, Specular_IOR_Level=.6); co = m.obj(); col = m.n('ShaderNodeAttribute', 0, attribute_name='paint'); pt = m.n('ShaderNodeNewGeometry', 7)
    pool = m.ramp(pt, [(.42, 1.), (.50, 0.)]); thin = m.ramp(pt, [(.52, 0.), (.60, 1.)]); c = m.mix(m.math('MULTIPLY', pool, .45), col, m.n('ShaderNodeHueSaturation', Color=col, Saturation=1.35, Value=.45)); c = m.mix(m.math('MULTIPLY', thin, .22), c, '#F6F0E6')  # glaze pools in the folds and thins over the edges
    cr = m.ramp(m.n('ShaderNodeTexVoronoi', 0, Vector=m.n('ShaderNodeMapping', Vector=co, Scale=(1, 1, 1)), Scale=7.5, feature='DISTANCE_TO_EDGE'), [(.0, 1.), (.012, 0.)]); c = m.mix(m.math('MULTIPLY', cr, .20), c, '#5C4A3C'); m.set(**{'Base Color': c}); m.bump(m.noise(3., 3, co), .05, .05); return m.m
PO = porcelain()
# where each age sits: x, y (towards the camera is negative), z, size
U_ = [0., .07, .17, .27, .38, .47, .60, .70, .80, .90, 1.]
PX = [-2.75, -1.75, .85, 2.30, 3.15, 2.10, -.95, -2.75, -2.10, .15, 2.15]; PY = [-3.6, -1.6, -2.3, -.6, -.9, 1.2, -2.2, 1.0, 2.2, 2.0, .2]; PZ = [.55, .45, 1.15, 1.45, 3.10, 4.55, 5.35, 6.95, 8.75, 9.80, 9.65]; PS = [.74, .66, .72, .80, .86, .92, 1.18, 1.0, .98, .98, 1.06]
def smooth(u, K):
    i = np.clip(np.searchsorted(U_, u, 'right') - 1, 0, len(U_) - 2); h = np.diff(U_); sl = np.diff(K) / h; m = np.concatenate([[sl[0]], (sl[:-1] * h[1:] + sl[1:] * h[:-1]) / (h[1:] + h[:-1]), [sl[-1]]]); t = (u - np.array(U_)[i]) / h[i]
    a, b = np.array(K)[i], np.array(K)[i + 1]; return float((2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * b + (t ** 3 - t ** 2) * h[i] * m[i + 1])
where = lambda u: ((smooth(u, PX), smooth(u, PY), smooth(u, PZ)), smooth(u, PS))
KEY = {0.: ((.30, .06), .10), .17: ((.2, .1), .30), .38: ((-.25, .0), .40), .60: ((-.35, -.25), .18), 1.: ((-.30, -.25), .34)}
LO, HI = (-2.0, -1.75, -3.3), (2.0, 1.35, 1.5)
us = np.linspace(0, 1, 93); SL, BE, AGE = [], [], {}
for i, u in enumerate(us):
    (x, y, z), k = where(u); near = min(abs(u - q) for q in KEY)
    if near < .014 and not any(abs(u - q) < 1e-9 for q in KEY): continue
    if u in KEY: continue
    a = round(float(u), 4); o = paint_mesh('slice', lambda p, a=a: person(p, a), LO, HI, .042, PO, key=('slice', a), bare=.30 + .45 * min(1, near / .05)); o.location = (x, y + .28 + .55 * math.exp(-(near / .035) ** 2), z); o.scale = (k * .985,) * 3; o.rotation_euler = (0, .05 * math.sin(u * 19), .22 * math.sin(u * 13)); SL.append((o, float(u), near))
ROT = {0.: (.10, .06, .30), .17: (0, -.06, .22), .38: (0, .05, -.30), .6: (.10, .07, .16), 1.: (.06, -.08, -.22)}
# replacement faces, one sculpt per expression: (look, lid, mouth, brow, pacifier)
FACE = {0.: [((.30, .06), .10, 0., 0., True), ((.30, .06), .95, 0., 0., True), ((.45, .0), -.12, .05, .06, True), ((.05, .12), -.16, .20, .10, False)],
        .17: [((.2, .1), .30, 0., 0., True), ((.2, .1), .95, 0., 0., True), ((-.45, -.25), .12, .05, .05, True)], .38: [((-.25, .0), .40, 0., 0., True), ((-.25, .0), .95, 0., 0., True), ((-.4, -.3), .10, .10, .06, True)],
        .60: [((-.35, -.25), .30, 0., 0., True), ((0., 0.), .95, 0., -.02, True), ((.0, .02), .24, 0., 0., True), ((0., .12), -.22, .34, .16, True), ((-.05, -.50), .16, .10, -.05, True), ((0., 0.), .02, 0., .05, True)], 1.: [((-.30, -.25), .34, 0., 0., True), ((-.3, -.25), .95, 0., 0., True), ((-.2, -.2), .70, .22, .06, True)]}
for u, V_ in FACE.items():
    (x, y, z), k = where(u); AGE[u] = []
    for lk, ld, mo, bw, gm in V_: o = paint_mesh('age%.2f' % u, lambda p, u=u, lk=lk, ld=ld, mo=mo, bw=bw, gm=gm: person(p, u, ld, lk, mouth=mo, brow=bw, gum=gm), LO, HI, .017, PO, key=('age', u, lk, ld, mo, bw, gm, 2), soft=.003); AGE[u].append(o)
# Dot's own lifetime: a string of beads braided round his
for i, u in enumerate(np.linspace(.045, 1.02, 58)):
    r = .20 + .09 * math.sin(u * 40) ** 2; b = lathe('bead', [(r * math.sin(q), -r * math.cos(q)) for q in np.linspace(0, math.pi, 30)], PO, None, 48); at = b.data.attributes.new('paint', 'FLOAT_COLOR', 'POINT'); c = np.array(hexc('#12908B')) * (1 - .55 * u) + np.array(hexc('#7A4A2C')) * .55 * u; at.data.foreach_set('color', np.tile(np.float32(c), len(b.data.vertices))); BE.append((b, float(u)))
RA = ([(1.05, 0, -.05), (1.5, -.2, -.45), (1.2, -.6, -.8)], (1.16, -.66, -.84), (-.4, -.6, -.3)); DOT = []
for key, lk, ld, LA, R2 in (('idle', (.02, .16), .20, ([(-1.05, 0, -.05), (-1.45, -.25, -.50), (-1.15, -.65, -.80)], (-1.10, -.70, -.84), (.4, -.6, -.3)), RA), ('look', (-.20, .10), .16, ([(-1.05, 0, -.05), (-1.50, -.30, -.25), (-1.45, -.60, .10)], (-1.50, -.64, .16), (-1, -.1, .55)), RA), ('reach', (-.18, .10), .12, ([(-1.05, 0, -.05), (-1.5, -.35, .05), (-1.85, -.55, .38)], (-1.92, -.58, .44), (-1, -.1, .55)), RA), ('poke', (-.18, .08), .06, ([(-1.05, 0, -.05), (-1.55, -.30, .16), (-2.12, -.42, .44)], (-2.20, -.44, .48), (-1, .05, .35)), RA), ('recoil', (.0, .24), -.02, ([(-1.05, 0, -.05), (-1.50, -.30, .30), (-1.30, -.50, .85)], (-1.28, -.52, .92), (-.1, -.2, 1)), ([(1.05, 0, -.05), (1.5, -.3, .30), (1.30, -.50, .85)], (1.28, -.52, .92), (.1, -.2, 1)))):
    o = paint_mesh('dot_' + key, lambda p: dot(p, lk, ld, [LA, R2]), (-2.9, -1.45, -1.45), (1.95, 1.15, 1.75), .017, PO, key=('dot', key, 7), soft=.003); o.scale = (.86,) * 3; DOT.append(o)
SKY = empty('sky', (-1., 17, 7.))
# long-exposure sky: time draws circles
for i in range(150):
    r = 1.2 + i * .115 + rng.uniform(-.05, .05); a0 = rng.uniform(0, TAU); l = rng.uniform(.25, 1.7); c = ('#8FB4FF', '#FFE2A6', '#BDA0FF', '#7FE3E0')[int(rng.integers(0, 4))]; nm = 'trail%s%d' % (c, int(rng.integers(0, 3))); m = bpy.data.materials.get(nm) or glow(nm, c, (.35, .8, 1.7)[int(nm[-1])]); tube('trail', [(r * math.cos(a0 + l * q), 0, r * math.sin(a0 + l * q)) for q in np.linspace(0, 1, 24)], rng.uniform(.010, .026), m, SKY, 90, 8)
c = Vector((0, 0, 5)); light('key', (-7.5, -10, 12), (0, 0, 5), 4.2, 1900, '#FFE3C2'); light('fill', (8, -10, 3), (0, 0, 4), 6, 420, '#8FB8FF'); light('rimL', (-7, 6, 8), (0, 0, 5), 3, 1900, '#FF9A55', spread=130); light('rimR', (7.5, 5, 7), (0, 0, 5), 3, 2300, '#5CC8FF', spread=130); light('low', (0, -8, -5), (0, -1, 3), 4, 420, '#FF8C5A')
AIM = camera(56, .36); DUR = 8.0; POKE = 3.55
def alive(u, t):  # the whole life breathes, and a ripple runs through it when the baby is poked
    (x, y, z), k = where(u); x += .07 * math.sin(t * 1.1 + u * 9); z += .06 * math.sin(t * 1.4 + u * 11 + 1); front = kf(t, (POKE, -.05), (POKE + .25, .02, 'lin'), (POKE + 1.45, .60, 'io'), (POKE + 2.35, 1.10, 'lin')); w = math.exp(-((u - front) / .040) ** 2) if t > POKE else 0.; tail = math.exp(-((u - front + .07) / .06) ** 2) * .35 if t > POKE else 0.
    n = (where(min(1, u + .01))[0][0] - where(max(0, u - .01))[0][0], where(min(1, u + .01))[0][2] - where(max(0, u - .01))[0][2]); q = math.hypot(*n) + 1e-6; return (x - n[1] / q * .42 * w, y - .30 * w, z + n[0] / q * .42 * w), k * (1 + .17 * w - .07 * tail), w
def pose(t):
    for o, u, near in SL: (x, y, z), k, w = alive(u, t); o.location = (x, y + .28 + .55 * math.exp(-(near / .035) ** 2), z); o.scale = (k * .985,) * 3; o.rotation_euler = (0, .05 * math.sin(u * 19) + .04 * math.sin(t * 1.2 + u * 14), .22 * math.sin(u * 13))
    for b, u in BE: v = min(u, 1.); (x, y, z), k, w = alive(v, t); a = u * 15.5 + .6 + .22 * math.sin(t * .9 + u * 5); b.location = (x + 1.75 * k * math.cos(a), y - 1.15 * k * math.sin(a) - .1, z - 1.15 * k + .7 * math.sin(a * .5))
    jaw = t - POKE; yelp = POKE + 1.42
    F = {0.: 3 if .06 < jaw < 1.9 else 2 if -.75 < jaw <= .06 or jaw >= 1.9 else 1 if blink(t, 1.1) > .5 else 0, .17: 2 if .35 < jaw < 1.6 else 1 if blink(t, .5, 2.6) > .5 else 0, .38: 2 if .8 < jaw < 2.0 else 1 if blink(t, 2.1) > .5 else 0,
         .60: 1 if blink(t, .62, yelp + 1.95) > .5 else 2 if t < .95 else 0 if t < yelp - .04 else 3 if t < yelp + .72 else 4 if t < yelp + 1.9 else 5, 1.: 2 if yelp + .75 < t < yelp + 2.2 else 1 if blink(t, 2.9) > .5 else 0}
    for u, V_ in AGE.items():
        show(V_, F[u]); (x, y, z), k, w = alive(u, t); o = V_[F[u]]; r = ROT[u]; j = 0.
        if u == .6: j = .40 * ring(t, yelp, 17, .20) + .05 * math.sin(t * 40) * (yelp < t < yelp + .7); r = (r[0] - .16 * seg(t, yelp, yelp + .1) * (1 - seg(t, yelp + .7, yelp + .95)) + .22 * seg(t, yelp + .75, yelp + .95) * (1 - seg(t, yelp + 1.8, yelp + 2.1)) - .08 * seg(t, yelp + 1.9, yelp + 2.2), r[1], r[2] * (1 - seg(t, yelp + 1.9, yelp + 2.3)))
        if u == 0.: j = .18 * ring(t, POKE, 20, .22); r = (r[0], r[1] - .10 * seg(t, POKE, POKE + .08) * (1 - seg(t, POKE + .2, POKE + .9)), r[2])
        if u == 1. and F[u] == 2: j = .06 * abs(math.sin(t * 15))
        o.location = (x, y - .15, z + abs(j)); o.scale = (k * (1 - .25 * j), k * (1 - .25 * j), k * (1 + .5 * j)); o.rotation_euler = r
    d = 0 if t < 2.15 else 1 if t < 2.75 else 2 if t < POKE - .08 else 3 if t < POKE + .16 else 4 if t < POKE + 2.1 else 0; show(DOT, d); o = DOT[d]; creep = kf(t, (2.0, .42), (2.9, .10), (POKE - .30, .16), (POKE - .05, -.05, 'in2'), (POKE + .12, -.05), (POKE + .40, .40, 'out2')); o.location = (-.10 + creep, -4.6, -.36 + .05 * math.sin(t * 2.2) + .10 * abs(ring(t, POKE + .1, 13, .3))); o.rotation_euler = (-.05 - .10 * (d == 4), .06 + .08 * math.sin(t * 1.7) - .12 * (d == 3), .05 + .12 * (d == 0) * (t < 2))
    SKY.rotation_euler = (0, t * .10 + 2.2 * EASE['in3'](seg(t, 6.2, DUR)), 0)
    # camera: his face, then his whole life, then the baby, up with the ripple, and into his eye
    W = ((.1, -23, 5.2), (.1, 0, 4.25), 56., 20.5); (ax, ay, az), ak, _ = alive(.60, t); ey = (ax + .37 * ak, ay - .15 - .92 * ak, az + .10 * ak)
    at = kf(t, (0., (-.6, -8.2, 5.9)), (.85, (-.5, -8.6, 5.9)), (2.25, W[0]), (2.55, W[0]), (3.15, (-.9, -14.2, 1.6)), (POKE + .30, (-.9, -13.9, 1.5)), (POKE + 1.50, (-.3, -14.0, 5.5)), (POKE + 2.0, (-.35, -13.4, 5.8)), (POKE + 2.75, (-.5, -11.4, 6.0)), (6.9, (-.5, -11.0, 5.95)))
    to = kf(t, (0., (-.75, -2.2, 5.45)), (.85, (-.7, -2.2, 5.4)), (2.25, W[1]), (2.55, W[1]), (3.15, (-1.1, -4, .75)), (POKE + .30, (-1.1, -4, .75)), (POKE + 1.50, (-.5, -2, 5.5)), (POKE + 2.0, (-.4, -2, 5.6)), (POKE + 2.75, (-.5, -2, 5.6)), (6.9, (-.5, -2, 5.5))); sh = .12 * decay(t, yelp, .25) + .05 * decay(t, POKE, .2)
    dk = seg(t, 6.45, 7.90)
    if dk > 0: e0 = Vector(ey); away = Vector(at) - e0; L0 = away.length; dirn = away.normalized().lerp(Vector((.0, -1, .05)).normalized(), io(dk)).normalized(); at = tuple(e0 + dirn * math.exp(math.log(L0) + (math.log(.045) - math.log(L0)) * dk ** 1.6)); to = tuple(Vector(to).lerp(e0, io(min(1, dk * 1.9))))
    fo = kf(t, (0., 5.4), (.85, 5.6), (2.25, 20.5), (2.55, 20.5), (3.15, 9.9), (POKE + .3, 9.8), (POKE + 1.5, 11.3), (POKE + 2.0, 10.6), (POKE + 2.75, 8.6), (7., 8.2)); at = (at[0] + shake(t, 1) * sh, at[1], at[2] + shake(t, 2) * sh); AIM(at, to, None, .03 * shake(t, 3, 1.) + ring(t, yelp, 12, .25) * .05, fstop=.36 if t < 7.2 else 1.2); cd = bpy.context.scene.camera.data; cd.dof.focus_distance = fo if t < 6.6 else min(fo, max(.04, (Vector(ey) - Vector(at)).length))
run(pose, 2.4)
