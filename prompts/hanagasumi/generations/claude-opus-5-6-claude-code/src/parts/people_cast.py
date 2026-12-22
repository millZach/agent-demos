"""Who is where and what they do. Everybody is a Person: how the figure looks, an action (figure, film time) -> pose, place and the things held."""
import math
import numpy as np
import layout as L
import people_fig as G
import people_props as Q
from people_act import *
from people_fig import OUTFITS as W_, unit, rot, ss
try:
    import terrain_map as _T; ground = lambda x, y: np.asarray(_T.ground(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))), float)
    ground(0.0, -30.0)
except Exception: ground = lambda x, y: np.atleast_1d(L.height(np.atleast_1d(x), np.atleast_1d(y)))
gz = lambda x, y: float(ground(x, y)[0]); D2 = math.degrees
class Person:
    def __init__(s, look, act, at, props=None, tag='', smax=0): s.look, s.act, s.at, s.props, s.tag, s.smax = look, act, np.array(at, float), props, tag, smax

# ---------------------------------------------------------------- wardrobe
MEN = ['3a4a68', '2f3d58', '4b5762', '5a4638', '74483a', '59634a', '35363d', 'a89c84', '6f6b66', '2f4a4b', '6b5a48', '47506e']; WOM = ['6d4862', '94605f', '7a8462', '435a7c', 'bba98c', '925a42', '776f90', '9c6444', '3f6463', '8a7a68', '5b4a66', 'a3787a']
FEST = ['9a3a30', 'a85868', '3c5f8a', 'b98a3c', '6f4a86', '4e7a5c']; OBI = ['b39250', '3a3340', '8c3b32', '4a5f52', 'c9bda0', '2f3c58', '7d5a72', 'a06a3a']; SKM = ['d2a07a', 'c79168', 'bd865e', 'd8a884']; SKF = ['e2b896', 'dcae8a', 'd6a580', 'e6c0a2']
def mixc(a, b, t):      # blend of two sRGB hex colours
    A, B = (np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)]) for c in (a, b)); return ''.join(f'{int(round(v)):02x}' for v in A + (B - A) * t)
def man(rg, fit='kimono_m', **k):
    m = rg.choice(MEN); face = rg.choice(['man', 'man2', 'laugh_m', 'man']); w = dict(W_[fit], pat=rg.choice(['plain', 'stripe', 'check', 'dots', 'plain', 'kasuri', 'stripe'])); w['skfold'] *= rg.uniform(.8, 1.25)
    d = dict(sex='m', H=rg.uniform(1.56, 1.71), face=face, hair=rg.choice(['mage', 'mage', 'topbun', 'sohatsu']), wear=w, build=rg.uniform(.94, 1.12), seed=int(rg.integers(1, 1 << 20)), skin=rg.choice(SKM), col=dict(main=m, main2=mixc(m, 'cfc4ac', rg.uniform(.28, .5)), obi=rg.choice(['23232b', '4a3428', '2f3d3a', '7a6a4c']), legs=rg.choice(['2a3040', '33353a', '4a4238']), under=rg.choice(['d8d0bf', 'c9bfa8', '8d8a86'])))
    if fit in ('work', 'farmer', 'porter'): d['hair'] = rg.choice(['topbun', 'topbun', 'mage']); d['col']['collar'] = rg.choice(['23262e', mixc(m, '1c1c20', .5)]); d['hat'] = rg.choice([None, 'band', 'band', 'kasa', 'flat'])
    if fit == 'hakama': d['col']['skirt'] = rg.choice(['3a3d46', '4a4436', '2f3a4a', '55504a']); d['col']['skirt2'] = '6e6a62'; w['skpat'] = rg.choice(['stripe', 'plain'])
    return merge(d, k)
def woman(rg, fit='kimono_f', fest=.25, **k):
    fe = rg.random() < fest; m = rg.choice(FEST if fe else WOM); w = dict(W_[fit], pat=rg.choice(['flower', 'flower', 'seigaiha'] if fe else ['plain', 'stripe', 'asanoha', 'dots', 'flower', 'seigaiha', 'kasuri', 'plain']), obi_pat=rg.choice(['plain', 'asanoha', 'seigaiha', 'stripe', 'flower'])); w['skfold'] *= rg.uniform(.8, 1.2); o = rg.choice(OBI)
    d = dict(sex='f', H=rg.uniform(1.45, 1.57), face=rg.choice(['woman', 'woman2', 'down_w', 'laugh_w']), hair=rg.choice(['shimada', 'shimada', 'bun']), wear=w, build=rg.uniform(.93, 1.06), seed=int(rg.integers(1, 1 << 20)), skin=rg.choice(SKF), hands=('soft', 'soft'), col=dict(main=m, main2=mixc(m, rg.choice(['e8d9c0', 'e6c3bb', 'dfe0cf']), rg.uniform(.45, .75)), obi=o, obi2=mixc(o, 'e6d8b4', .45), under=rg.choice(['e2dccd', 'd9a9a4', 'cfd6cf']), cord=rg.choice(['c9beaa', '9c3a34', '5f7a6a'])))
    if fit == 'workwoman': d['hair'] = rg.choice(['scarf', 'bun']); d['face'] = rg.choice(['woman2', 'laugh_w', 'woman']); w['pat'] = rg.choice(['kasuri', 'stripe', 'check', 'plain']); d['col']['apron'] = rg.choice(['3b4d68', '56604c', '8f8672', '6d4a3a']); w['obi_pat'] = 'plain'
    return merge(d, k)
def old(rg, sex='m', **k): d = (man if sex == 'm' else woman)(rg, **({'fest': 0} if sex == 'f' else {})); d.update(face='old_' + ('m' if sex == 'm' else 'w'), hair='sohatsu' if sex == 'm' else 'bun', beard=sex == 'm', H=d['H'] - .05); return merge(d, k)
def child(rg, girl=None, **k):
    girl = rg.random() < .5 if girl is None else girl; m = rg.choice(['a8483a', 'b0606e', 'c08a4a', '6a7fa0', '8a5c8c'] if girl else ['8a4f34', '3f5678', '5f7350', '9a7a44']); w = dict(W_['girl' if girl else 'boy'], pat=rg.choice(['flower', 'dots', 'asanoha'] if girl else ['stripe', 'kasuri', 'check', 'plain']))
    return merge(dict(sex='c', H=rg.uniform(1.02, 1.25), face=rg.choice(['child', 'child2']), hair='bob' if girl else 'boy', wear=w, seed=int(rg.integers(1, 1 << 20)), skin=rg.choice(SKF), hands=('soft', 'soft'), col=dict(main=m, main2=mixc(m, 'eedfc6', .55), obi=rg.choice(['c9a24a', '31435f', '8c3b32', '4a6a5a']))), k)
def merge(d, k):
    for q, v in k.items(): d[q] = dict(d[q], **v) if isinstance(v, dict) and isinstance(d.get(q), dict) else v
    return d
indoors = dict(shoes=None, legs=None)

# ---------------------------------------------------------------- actions with things in the hands
def still(fn, at, yaw): """Put a standing or sitting pose at a place."""; r = (*map(float, at), float(yaw)); return lambda f, t: (fn(f, t), r, {})
def on_path(act, path, s0, v): act.trk = (path, s0, v); return act      # so that everybody's way can be known without posing anyone
def a_walk(path, s0, **k): return on_path(lambda f, t: (*walk(f, t, path, s0=s0, **k), {}), path, s0, k.get('v', 1.05))
def a_hold(path, s0, n, v, step=.24, z=.765):
    """Walking hand in hand: hand n (l or r) meets the other one 25 cm to the side."""
    def act(f, t): P, r = walk(f, t, path, s0=s0, v=v, step=step, lift=.034, toe=0, wide=.032, swing=.18); sg = 1 if n == 'l' else -1; w = 2 * math.pi * .9 * t; palm(P, n, (.035 + .035 * S1(w), sg * .25, z + .008 * C1(2 * w)), (.2, .35 * sg, -.9 if f.H > 1.3 else -.1), (.2, -sg, .1), f.k); P['hrot'] = (sg * (16 * pulse(t, 5.6, 7.0, .5) + 5), 9 if f.H > 1.3 else -8 * pulse(t, 5.9, 7.3, .5), 0); return P, r, {}
    return on_path(act, path, s0, v)
def hands_front(f, P, bob=0): H, z = f.H, P['hip'][2] - f.hipz; palm(P, 'l', (.125 * H, .012 * H, .585 * H + z), (.25, -1, -.12), (-1, -.2, .1), f.k); palm(P, 'r', (.140 * H, -.010 * H, .575 * H + z), (.25, 1, -.12), (-1, .2, .1), f.k); P['lel'], P['rel'] = (-.5, 1, -.5), (-.5, -1, -.5); return P
def hands_back(f, P): H, z = f.H, P['hip'][2] - f.hipz; palm(P, 'l', (-.125 * H, -.005 * H, .515 * H + z), (-.3, -1, -.1), (-1, .2, 0), f.k); palm(P, 'r', (-.140 * H, .015 * H, .500 * H + z), (-.3, 1, -.1), (-1, -.2, 0), f.k); P['lel'], P['rel'] = (-.6, 1, -.2), (-.6, -1, -.2); return P
def a_umbrella(path, s0, tilt=(-.24, -.10, 1), **k):
    def act(f, t):
        P, r = walk(f, t, path, s0=s0, **k); H = f.H; z = P['hip'][2] - f.hipz; g = np.array([.140 * H, -.070 * H, .690 * H + z]); A = unit(np.array(tilt) + (.02 * S1(t * 2.1), .025 * S1(t * 1.7), 0)); grip(P, 'r', g, A, (.9, .45, 0), f.k); palm(P, 'l', (.150 * H, .030 * H, .600 * H + z), (.5, -.85, .1), (-.9, -.3, .2), f.k); P['lel'] = (-.5, 1, -.5); P['rel'] = (-.4, -1, -.8); P['hrot'] = (7 * wob(t * .7, f.seed), 5, 1); return P, r, {'umbrella': (frame_z(A, (1, .2, 0)), g)}
    return on_path(act, path, s0, k.get('v', 1.05))
def a_bundle(path, s0, **k):
    def act(f, t): P, r = walk(f, t, path, s0=s0, **k); H = f.H; z = P['hip'][2] - f.hipz; B = np.array([.195 * H, .0, .600 * H + z]); palm(P, 'l', B + (-.01, .055 * H, -.062 * H), (.75, -.65, .1), (.1, -.15, 1), f.k); palm(P, 'r', B + (.0, -.055 * H, -.062 * H), (.75, .65, .1), (.1, .15, 1), f.k); P['lel'], P['rel'] = (-.7, .7, -.5), (-.7, -.7, -.5); return P, r, {'bundle': (rot((8, 4, 0)), B)}
    return on_path(act, path, s0, k.get('v', 1.05))
def pole_mesh(x0, x1, n=17): return Q.rod(np.c_[np.linspace(x0, x1, n), 0 * np.arange(n), 0 * np.arange(n)], np.interp(np.linspace(0, 1, n), [0, .5, 1], [.013, .021, .013]), 8, 'wood', '9a8050')
def a_carry(path, s0, **k):
    """Shoulder pole that springs with the step, two baskets."""
    def act(f, t):
        P, r = walk(f, t, path, s0=s0, swing=.5, **k); H = f.H; z = P['hip'][2] - f.hipz; pl = P['pl']; w = 4 * math.pi; b = .020 * C1(w * (pl - .40)); c = np.array([.015 * H, -.080 * H, f.hipz + .335 * H * .985 + z * .7]); x = np.linspace(-.93, .93, 17); Pn = np.c_[x, 0 * x, -(.050 + b) * (x / .93) ** 2 + .004] + c; v = G.tube3(Pn, np.interp(np.linspace(0, 1, 17), [0, .5, 1], [.013, .021, .013]), 8)[0]; g = Pn[12]; grip(P, 'r', g + (0, 0, -.004), (1, 0, -.1), (0, .25, 1), f.k); P['rel'] = (-.2, -.8, -1); P['crot'] = (P['crot'][0] * .5, 7, 3); P['prot'] = (P['prot'][0], 4, 1); P['hrot'] = (4, 9, -2)
        sw = lambda q: rot((0, 3.4 * C1(w * .5 * (pl - q)) , 2.0 * S1(w * .5 * (pl - q)))); return P, r, {'pole': v, 'b1': (sw(.1), Pn[15]), 'b2': (sw(.45), Pn[1])}
    return on_path(act, path, s0, k.get('v', 1.05))
def p_carry(kinds, sd): return lambda lod: dict(pole=[pole_mesh(-.93, .93)], b1=Q.basket(.24, .20, kinds[0], np.random.default_rng(sd), lod), b2=Q.basket(.24, .20, kinds[1], np.random.default_rng(sd + 1), lod))
def a_sweep(at, yaw):
    r = (*map(float, at), float(yaw))
    def act(f, t):
        w = 2 * math.pi * .72 * t + f.seed; q = S1(w); H = f.H; P = feet_at(f, stand(f, t, .5), (.10, -.06), .080); P['hip'] = P['hip'] + np.array([.0, .012 * q, -.012 * H]); P['crot'] = (9 * q - 6, 17, 2 * q); P['prot'] = (3 * q, 6, 0); P['hrot'] = (8 * q, 27, 0); lift = max(C1(w), 0) * .05; B = np.array([.56 + .05 * C1(w), .30 * q - .02, .03 + lift]); g1 = np.array([.17 * H, .055 * H + .03 * q, .665 * H]); A = unit(g1 - B); g2 = g1 - A * .36; grip(P, 'l', g1, A, (.8, -.5, .1), f.k); grip(P, 'r', g2, A, (.8, .6, .1), f.k); P['lel'], P['rel'] = (-.3, 1, -.6), (-.5, -1, -.5); L_ = 1.31; o = B + A * L_; return P, r, {'broom': (frame_z(A, (C1(.5 * q), .9 * C1(w), 0) if 0 else (1, .25 * C1(w), 0)), o)}
    return act
def a_run(path, s0, wheel=False, arms=False, v=2.3, **k):
    def act(f, t):
        P, r = walk(f, t, path, v=v, s0=s0, step=.50, swing=.95, lift=.10, stance=.37, lean=12, wide=.030, run=True, toe=4); H = f.H; X = {}; z = P['hip'][2] - f.hipz; P['hrot'] = (12 * wob(t * 1.3, f.seed), 4, 4 * wob(t, f.seed + 1))
        if wheel: A = unit((.45, -.12, 1)); g = np.array([.225 * H, -.13 * H, .80 * H + z]); grip(P, 'r', g, A, (.95, .2, -.3), f.k); P['rel'] = (-.3, -1, -.5); R = frame_z(A, (1, 0, 0)); hub = g + A * .26 + np.array([.012, 0, 0]); X = {'stick': (R, g), 'wheel': (rot((-6, -8, 0)) @ rot((0, 0, D2(17 * t) % 360)), hub)}
        if arms: s = P['pl'] * 6.283; P['lh'] = np.array([.24 * H, .10 * H + .02 * S1(s), .86 * H + z + .03 * C1(s)]); P['rh'] = np.array([.20 * H, -.14 * H + .02 * S1(s), .93 * H + z - .03 * C1(s)]); P['lhd'], P['rhd'] = (.5, .1, .9), (.4, -.1, .9); P['lhn'], P['rhn'] = (.8, -.3, -.4), (.8, .3, -.4); P['hrot'] = (6, -16, 0)
        return P, r, X
    return on_path(act, path, s0, v)
def a_monk(at, yaw):
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; P = stand(f, t, .4); P['hrot'] = (3 * wob(t * .5, f.seed), 11 + 1.5 * S1(t * .9), 0); b = np.array([.215 * H, .035 * H, .600 * H + .004 * S1(t * 1.5)]); palm(P, 'l', b + (.0, 0, -.005), (.75, -.62, .05), (0, -.05, 1), f.k); P['lel'] = (-.5, .8, -.7); A = unit((.02 + .006 * S1(t), 0, 1)); g = np.array([.185 * H, -.165 * H, .670 * H]); grip(P, 'r', g, A, (.9, .4, 0), f.k); P['rel'] = (-.4, -.9, -.7); return P, r, {'bowl': (rot((0, -3, 0)), b + (.0, .0, .003)), 'staff': (frame_z(A, (1, 0, 0)), np.array([g[0] - .02 * g[2], g[1], 0]))}
    return act
def a_talk(at, yaw, face=0, side=1, gest=1.0, off=0.0):
    """Standing in talk: face is the direction of the other one (degrees from straight ahead)."""
    r = (*map(float, at), float(yaw))
    def act(f, t):
        H = f.H; P = stand(f, t); q = t + off; g = gest * (.5 + .5 * S1(1.9 * q)) * (.6 + .4 * S1(.7 * q + 1)); P = hands_front(f, P); P['hrot'] = (face + 4 * S1(.8 * q), 5 + 3.5 * S1(2.3 * q) * (.4 + .6 * (1 - gest)), 3 * S1(.6 * q)); P['crot'] = (face * .35, 4 + S1(q), 0); n = 'l' if side > 0 else 'r'
        if gest: a = np.array([.185 * H, side * .115 * H, .590 * H]); b = np.array([.245 * H, side * .150 * H, .705 * H]); palm(P, n, a + (b - a) * g, (.85, -.10 * side, .15 + .5 * g), (-.2, -.45 * side, .8), f.k); P[n + 'el'] = (-.5, .5 * side, -.9)
        return P, r, {}
    return act
def a_bow(at, yaw, t0, dur=1.7):
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; b = pulse(t, t0, t0 + dur, .65); P = stand(f, t, .3); P['hip'] = P['hip'] + np.array([-.045 * b * H, 0, 0]); P['prot'] = (0, 2 + 20 * b, 0); P['crot'] = (0, 4 + 34 * b, 0); P['hrot'] = (0, 5 + 38 * b, 0); c, s = C1(math.radians(28 * b)), S1(math.radians(28 * b)); B = np.array([.02, 0, f.hipz]); q = lambda p: np.array([(p[0]) * c + (p[2] - f.hipz) * s, p[1], f.hipz - p[0] * s + (p[2] - f.hipz) * c]); palm(P, 'l', q(np.array([.115 * H, .030 * H, .535 * H])), (.25, -.75, -.65), (-1, -.1, .1), f.k); palm(P, 'r', q(np.array([.125 * H, -.025 * H, .530 * H])), (.25, .75, -.65), (-1, .1, .1), f.k); return P, r, {}
    return act
def a_rail(at, yaw, top=.90, point=0, turn=0):
    """Leaning on a railing whose top is .30 m in front."""
    r = (*map(float, at), float(yaw))
    def act(f, t):
        H = f.H; P = stand(f, t, .7); P['crot'] = (turn * .3 + 2 * wob(t * .5, f.seed), 15, 0); P['prot'] = (0, 8, P['prot'][2]); P['hip'] = P['hip'] + np.array([-.02, 0, -.004]); P['hrot'] = (turn + 9 * wob(t * .45, f.seed), 5 + 3 * wob(t * .6, f.seed + 1), 0); x = .285
        for n, s in (('l', 1), ('r', -1)): palm(P, n, (x + .02, s * .085 * H, top + .024), (.55, -.85 * s, -.05), (0, 0, -1), f.k); P[n + 'el'] = (-.55, s * 1.0, -.25)
        if point: g = .5 + .5 * S1(t * .9 + 1); P['rh'] = np.array([.36 * H, -.09 * H, (.80 + .035 * g) * H]); P['rhd'] = unit((1, -.1, .18)); P['rhn'] = (0, .3, -1); P['rel'] = (-.2, -.8, -.8)
        return P, r, {}
    return act
def a_cane(at, yaw, h=.42):
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; P = seat(f, t, h, 13); g = np.array([.285 * H, 0, .455 * H]); P['lh'] = P['rh'] = None; palm(P, 'l', g + (0, .004, .034), (.5, -.85, -.1), (0, 0, -1), f.k); palm(P, 'r', g + (.004, -.004, .010), (.5, .85, -.1), (0, 0, -1), f.k); P['lel'], P['rel'] = (-.3, 1, -.4), (-.3, -1, -.4); P['hrot'] = (28 + 16 * wob(t * .5, f.seed), 6, 0); return P, r, {'cane': (np.eye(3), g - (0, 0, 0))}
    return act
p_cane = lambda lod: dict(cane=[Q.rod([(.02, 0, -.715), (.005, 0, -.3), (0, 0, -.01)], .0115, 7, 'wood', '4d3524'), (*G.superbox((0, 0, .0), (.034, .017, .014), 5, 3), 'wood', '5a3e2a', None, None)])
def a_shop(at, yaw, reach=1, t0=0):
    """Customer picking over what lies in front of a shop."""
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; q = .5 + .5 * S1(1.3 * t + t0); P = feet_at(f, stand(f, t, .5), (.05, -.03), .055); P['crot'] = (-6 * reach, 19 + 3 * q, 0); P['prot'] = (0, 8, 0); P['hip'] = P['hip'] + np.array([-.03, 0, 0]); P['hrot'] = (-8 * reach + 8 * S1(.7 * t + t0), 24, 0); n, m, s = ('r', 'l', -1) if reach > 0 else ('l', 'r', 1); palm(P, n, (.300 * H + .03 * q, s * (.05 + .05 * q) * H, (.535 + .03 * q) * H), (1, -.1 * s, -.35), (0, -.2 * s, -1), f.k); palm(P, m, (.150 * H, -s * .045 * H, .590 * H), (.4, .85 * s, 0), (-1, .1, .2), f.k); P[m + 'el'] = (-.5, -s, -.6); return P, r, {}
    return act

# ---- on the picnic cloths
def sip(f, t, base, n, s, per=5.2, off=0, mouth=(.105, .012, .455)):
    """Cup hand going to the mouth now and then: returns grip point and tilt."""
    H = f.H; q = ((t + off) % per) / per; u = float(ss(.12, .28, q) * (1 - ss(.48, .66, q))); a = np.array(base); b = np.array([mouth[0] * H, s * mouth[1] * H, mouth[2] * H]); m = a + (b - a) * u; m[0] += .03 * H * math.sin(math.pi * u); return m, u
def s_drink(at, yaw, sit=seiza, side=-1, off=0, laugh=0, turn=0, per=5.2, drink=True):
    r = (*map(float, at), float(yaw))
    def act(f, t):
        H = f.H; P = sit(f, t); n, s = ('l', 1) if side > 0 else ('r', -1); hip = P['hip'][2] / H; zm = hip + .335 + .058
        g, u = sip(f, t, (.185 * H, s * .080 * H, (hip + .130) * H), n, s, per, off, (.125, .018, zm)); palm(P, n, g, (.62, -.75 * s, .10 + .15 * u), (-.45, -.25 * s, .75 - .5 * u), f.k); P[n + 'el'] = (-.35, 1.0 * s, -.7); lg = laugh * (.5 + .5 * S1(t * .9 + off)); j = lg * abs(S1(t * 9.5)) * .006 * H; P['hip'] = P['hip'] + np.array([0, 0, j * .4]); P['crot'] = (turn * .4 + 3 * S1(t * .7 + off), P['crot'][1] - 3 * lg - 3 * u, 2 * S1(t * .5)); P['hrot'] = (turn + 7 * S1(t * .6 + off), 4 - 9 * lg - 12 * u, 3 * S1(t * .8)); return P, r, {'cup': (rot((0, -38 * u, 0)), g + (.012, 0, .006))}
    return act
p_cup = lambda lod: dict(cup=Q.cup())
def s_pour(at, yaw, sit=seiza, off=0, turn=0, reach=(.30, -.03)):
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; q = ((t + off) % 6.0) / 6.0; u = float(ss(.08, .26, q) * (1 - ss(.62, .80, q))); P = sit(f, t); hip = P['hip'][2] / H; P['crot'] = (turn * .5, P['crot'][1] + 14 * u, 0); P['hrot'] = (turn, 14 + 8 * u, 0); a = np.array([.190 * H, -.050 * H, (hip + .115) * H]); b = np.array([reach[0] * H, reach[1] * H, (hip + .185) * H]); g = a + (b - a) * u; A = unit((-.0 + .9 * u, .15 * u, 1 - .45 * u)); grip(P, 'r', g, A, (.8, .6, -.2), f.k); palm(P, 'l', g - A * .035 + (0, .012, -.01), (.6, -.75, .1), (0, -.3, 1), f.k); P['rel'], P['lel'] = (-.4, -1, -.6), (-.4, 1, -.6); return P, r, {'flask': (frame_z(A, (1, 0, 0) if u < .5 else (0, 0, -1)), g - A * .055)}
    return act
p_flask = lambda lod: dict(flask=Q.flask())
def s_clap(at, yaw, sit=seiza, turn=0, off=0):
    r = (*map(float, at), float(yaw)); w = 2 * math.pi * 96 / 60
    def act(f, t): H = f.H; P = sit(f, t); hip = P['hip'][2] / H; q = .5 + .5 * C1(w * t + .4 * off); o = .012 + .055 * q; sw = S1(w / 2 * t + off); zc = (hip + .235) * H; P['crot'] = (turn * .4 + 2 * sw, P['crot'][1], 2.5 * sw); P['hrot'] = (turn + 3 * sw, 2, 4 * sw); palm(P, 'l', (.205 * H, o * H * .7 + .008, zc), (.75, -.25, .65), (.1, -1, 0), f.k); palm(P, 'r', (.205 * H, -o * H * .7 - .008, zc), (.75, .25, .65), (.1, 1, 0), f.k); P['lel'], P['rel'] = (-.4, .8, -.8), (-.4, -.8, -.8); return P, r, {}
    return act
def s_shamisen(at, yaw):
    r = (*map(float, at), float(yaw)); w = 2 * math.pi * 96 / 60
    def act(f, t):
        H = f.H; P = seiza(f, t, 5); b = np.array([.165 * H, -.070 * H, .222 * H]); N = unit((.16, .80, .56)); R = frame(N, (1, 0, .18)); st = S1(w * t) + .4 * S1(2 * w * t); P['crot'] = (-5, 6, 1.5 * S1(w / 2 * t)); P['hrot'] = (10 + 4 * S1(w / 4 * t), 14, 3 * S1(w / 2 * t)); g = b + R @ np.array([.50 + .05 * S1(1.7 * t), 0, .022]); grip(P, 'l', g, -N, (.55, 0, .85) if 0 else (.9, -.2, .3), f.k); P['lel'] = (-.2, 1, -.8); c = b + R @ np.array([.030, .118 + .016 * st, .084 + .004 * S1(2 * w * t + 1)]); palm(P, 'r', c + R @ np.array([.004, -.034, .016]), R @ np.array([.22, -.93, -.18]), R @ np.array([.42, .0, -.9]), f.k); P['rel'] = (-.35, -1, .10); return P, r, {'shamisen': (R, b), 'plectrum': (frame(R @ np.array([.04, -.97, -.17]), R[:, 0]), c)}
    return act
p_shamisen = lambda lod: dict(shamisen=Q.shamisen(), plectrum=Q.plectrum())
def s_eat(at, yaw, sit=seiza, off=0, turn=0):
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; P = sit(f, t); hip = P['hip'][2] / H; g, u = sip(f, t, (.190 * H, -.055 * H, (hip + .135) * H), 'r', -1, 4.4, off, (.130, .010, hip + .372)); palm(P, 'r', g, (.7, .6, .25), (-.3, .3, .85), f.k); P['rel'] = (-.4, -1, -.7); palm(P, 'l', (.175 * H, .050 * H, (hip + .150) * H), (.75, -.6, 0), (0, 0, 1), f.k); P['lel'] = (-.4, 1, -.6); P['crot'] = (turn * .4, P['crot'][1] + 4, 0); P['hrot'] = (turn + 5 * S1(t * .7 + off), 12 - 8 * u, 0); return P, r, {'ball': (rot((20, -70, 0)), g + (.018, .004, .012)), 'plate': (np.eye(3), np.array([.215 * H, .020 * H, (hip + .158) * H]))}
    return act
p_eat = lambda lod: dict(ball=Q.rice_ball(), plate=Q.plate())
def a_dance(at, yaw, off=0.0):
    """Slow fan dance, one bar of music to a gesture (2.5 s)."""
    r0 = (*map(float, at), float(yaw)); w = 2 * math.pi / 5.0
    def act(f, t):
        H = f.H; q = w * t + off; a, b = S1(q), C1(q); step = max(S1(2 * q), 0); P = feet_at(f, stand(f, t, .3), (.055, -.05), .055); P['la'] = P['la'] + np.array([.03 * H * max(a, 0), 0, .020 * H * max(S1(2 * q), 0) * (a > 0)]); P['hip'] = np.array([.010 * H * b, .022 * H * a, f.hipz - .030 * H - .012 * H * b]); P['prot'] = (14 * a, 3, 3 * a); P['crot'] = (26 * a, 7 + 3 * b, -5 * a); P['hrot'] = (34 * a, 4 + 5 * b, 9 * a); z = P['hip'][2] - f.hipz
        g = np.array([(.24 + .06 * a) * H, (-.20 - .12 * b) * H, (.70 + .17 * b) * H + z]); A = unit((.5 + .3 * a, -.5 - .4 * b, .55 + .35 * b)); palm(P, 'r', g, A, unit((-.35, .35 + .2 * b, -.7)), f.k); P['rel'] = (-.3, -1, -.35); l = np.array([(.22 - .05 * a) * H, (.20 - .13 * b) * H, (.62 - .10 * b) * H + z]); palm(P, 'l', l, (.7, .25 - .5 * b, .35), (.1, -.35, -.9 + .5 * b), f.k); P['lel'] = (-.3, 1, -.4); hd = np.array(P['rhd']); R = frame(unit(hd + .2 * np.array([0, 0, S1(q * 2)])), np.array([-.5 - .4 * b, .1, .8])); return P, r0, {'fan': (R, g + hd * .045)}
    return act
def a_jump(at, yaw, off=0.0):
    """A child leaping after falling petals."""
    x0, y0, z0 = map(float, at)
    def act(f, t):
        H = f.H; q = ((t + off) % 1.15) / 1.15; up = max(0.0, 1 - ((q - .52) / .26) ** 2); cr = float(ss(0, .16, q) * (1 - ss(.20, .30, q)) + ss(.74, .82, q) * (1 - ss(.86, 1, q))); P = stand(f, t, .3); h = .16 * up; P['hip'] = np.array([0, 0, f.hipz - .012 * H - .085 * H * cr]); d = .05 * up; z = f.ankle + f.sole; P['la'] = np.array([-.05 * H * up, .055 * H, z + d * .4]); P['ra'] = np.array([-.10 * H * up, -.055 * H, z + d]); P['lf'], P['rf'] = (8, 30 * up), (-8, 38 * up); P['crot'] = (6 * S1(t * 2), 12 * cr - 4 * up, 0); P['hrot'] = (8 * S1(t * 1.3), -14 - 14 * up, 0); k = .35 + .65 * max(up, cr * .3); P['lh'] = np.array([(.20 + .02 * S1(t * 7)) * H, .10 * H, (.70 + .26 * k) * H]); P['rh'] = np.array([.17 * H, -.12 * H, (.72 + .28 * k) * H]); P['lhd'], P['rhd'] = (.35, 0, 1), (.35, 0, 1); P['lhn'], P['rhn'] = (.9, -.3, -.3), (.9, .3, -.3); return P, (x0, y0, z0 + h, yaw + .5 * S1(t * .8 + off)), {}
    return act

# ---- on the water
def rod_curve(g, d, L_, bendy, n=22): u = np.linspace(0, 1, n); d = unit(d); s = unit(np.array([d[0], d[1], 0]) + 1e-6); dn = np.array([0, 0, -1.0]) - (np.array([0, 0, -1.0]) @ d) * d; return g + d * ((u - .10) * L_)[:, None] * (1 - .10 * bendy * u[:, None] ** 2) + unit(dn) * (L_ * .42 * bendy * np.clip(u - .05, 0, 1) ** 2.4)[:, None]
RR = np.interp(np.linspace(0, 1, 22), [0, .1, .5, 1], [.0145, .0135, .0085, .0022])
def with_rod(f, P, t, g, d, bendy, end, L_=3.3, sag=.10):
    """Rod in both hands, line from its tip to the point 'end'."""
    A = unit(d); grip(P, 'r', g + A * .22, A, (.2, .9, .3), f.k); grip(P, 'l', g - A * .06, A, (.2, -.9, .3), f.k); C = rod_curve(g, A, L_, bendy); v = G.tube3(C, RR, 7)[0]; u = np.linspace(0, 1, 14)[:, None]; Ln = C[-1] + (np.asarray(end) - C[-1]) * u; Ln[:, 2] -= sag * 4 * (u * (1 - u))[:, 0]; return {'rod': v, 'line': G.tube3(Ln, .0022, 4, (.3, .9, .1))[0]}, C[-1]
p_rod = lambda lod: dict(rod=[Q.rod(np.c_[np.linspace(0, 3, 22), 0 * RR, 0 * RR], RR, 7, 'wood', 'a98a52')], line=[(*G.tube3(np.c_[np.linspace(0, 1, 14), np.zeros((14, 2))], .0022, 4), 'paper', 'd9d4c4', None, None)], float=[(*G.superbox((0, 0, .02), (.016, .016, .045), 5, 2), 'lacquer', 'b0402c', None, None)])
def a_fish(root, h=.285, low=0.0, water=-.25, out=2.7, side=0.0, off=0.0, dangle=False, bow=.42):
    """Sitting with a rod. root(t) -> place; h seat height over the figure's floor, water level in the same frame."""
    def act(f, t):
        H = f.H; P = seat(f, t, h, 11); 
        if dangle: P['la'], P['ra'] = np.array([.235 * H, .055 * H, -.215 * H + .008 * S1(t * 1.6 + off)]), np.array([.240 * H, -.055 * H, -.205 * H + .010 * S1(t * 1.3 + off)]); P['lf'], P['rf'] = (6, 16), (-6, 20)
        tw = .5 + .5 * S1(t * 1.1 + off); nib = max(0.0, S1(t * 2.3 + off * 2)) ** 6; g = np.array([.200 * H, -.030 * H, h + .150 * H]); d = unit((1, side, .50 + .05 * tw)); e = np.array([out, side * out + .06 * S1(t * .5 + off), water]); X, tip = with_rod(f, P, t, g, d, bow + .05 * tw + .06 * nib, e); P['lel'], P['rel'] = (-.4, 1, -.6), (-.4, -1, -.6); P['hrot'] = (D2(math.atan(side)) + 5 * wob(t * .5, f.seed), 12, 0); X['float'] = (rot((0, 6 * S1(t * 2 + off), 6 * S1(t * 1.7))), e + (0, 0, -.012 - .03 * nib + .008 * S1(t * 2.4 + off))); return P, root(t), X
    return act
def a_land(root, water=-1.2, off=0.0, t0=2.9):
    """Standing, landing a fish: the rod bends hard, then the fish comes out of the water shaking."""
    def act(f, t):
        H = f.H; q = float(ss(t0, t0 + .8, t)) * (1 - float(ss(t0 + 3.2, t0 + 4.4, t))); sh = S1(t * 23) * .6 + S1(t * 31 + 1) * .4; P = feet_at(f, stand(f, t, .2), (.10, -.11), .085); P['hip'] = P['hip'] + np.array([-.045 * H * (1 + .4 * q), 0, -.045 * H]); P['prot'] = (0, -4, 0); P['crot'] = (6 + 2 * S1(t * 3), -8 - 7 * q, 2); P['hrot'] = (0, 10 - 6 * q, 0); g = np.array([.150 * H, -.02 * H, .600 * H + .02 * q]); d = unit((1, .06 * S1(t * 2.1), .75 + .55 * q)); p0 = np.array([2.3 + .25 * S1(t * 2.7), .35 * S1(t * 3.1), water - .02]); lift = np.array([1.95 + .10 * S1(t * 4.4), .22 * S1(t * 4.4 + 1), water + 1.05 + .10 * S1(t * 3)]); e = p0 + (lift - p0) * q; X, tip = with_rod(f, P, t, g, d, 1.35 - .25 * q + .05 * sh, e, 3.4, .0); P['lel'], P['rel'] = (-.3, 1, -.7), (-.3, -1, -.7); fx = frame_z((-.9, .10 * sh, .15 * sh), (.0, .2, 1.0)); R = np.stack([np.array([.12 * sh, .10, .98]), np.array([.9, .3 * sh, 0]), np.array([0, 0, 1.0])], 1); x = unit(np.array([.25 * sh, .18 * S1(t * 17), 1.0])); y = unit(np.cross((0, 0, 1.0) if abs(x[2]) < .9 else (1.0, 0, 0), x)); R = np.stack([x, y, np.cross(x, y)], 1); X['fish'] = (R, e - x * .17); return P, root(t), X
    return act
p_land = lambda lod: {**{k: v for k, v in p_rod(lod).items() if k != 'float'}, 'fish': Q.fish(.36)}
def net_shape(t, tr, H):
    """Cast net at film time t, thrown at tr from a standing hand at the origin of the figure: points (rings, spokes, 3)."""
    nr, ns = 15, 60; u = np.linspace(0, 1, nr)[:, None]; a = np.linspace(0, 2 * np.pi, ns, endpoint=False)[None]; fl = np.clip((t - tr) / 1.15, 0, 1); op = float(ss(.02, .62, fl)); c0, c1 = np.array([.62, .02, 1.22]), np.array([5.1, .6, -.05]); c = c0 + (c1 - c0) * fl; c[2] += 2.3 * 4 * fl * (1 - fl) * .5; Rm = .16 + 2.35 * op; tilt = (1 - fl) ** 1.5 * .95; w = 1 + .05 * np.sin(5 * a + 6 * t) * op + .06 * np.sin(3 * a + 1); x, y = Rm * u ** (1.0) * np.cos(a) * w, Rm * u * np.sin(a) * w; drop = (.95 * (1 - op) + .34) * u ** 1.6; z = -drop + .10 * np.sin(4 * a + 9 * t) * u * op
    X = np.stack([x * math.cos(tilt) - z * math.sin(tilt), y, x * math.sin(tilt) + z * math.cos(tilt)], -1) + c; return X
def net_mesh(X):
    """Threads as thin flat ribbons."""
    nr, ns = X.shape[:2]; T1 = np.concatenate([X, X[:, :1]], 1); w = .0032 + .0048 * float(ss(.35, 1.7, np.linalg.norm(X[-1, 0] - X[-1, ns // 2]) / 2)); N = np.array([.3, .5, .8]); 
    def rib(P, wd): d = np.gradient(P, axis=1); s = np.cross(d, N); s /= np.maximum(np.linalg.norm(s, axis=-1, keepdims=True), 1e-9); return np.stack([P - s * wd, P + s * wd], 2).reshape(-1, 3)
    A = rib(T1[1:], w); A[-2 * (ns + 1):] += 0; B = rib(np.transpose(X, (1, 0, 2)), w); d = X[:-1].copy(); D1 = np.stack([X[:-1], np.roll(X[1:], -1, 1)], 2).reshape(-1, 2, 3); C = rib(D1, w * .8); return np.vstack([A, B, C])
def net_faces():
    nr, ns = 15, 60; F = []; n = 0
    for rows, cols in ((nr - 1, ns + 1), (ns, nr), ((nr - 1) * ns, 2)): i = (np.arange(rows)[:, None] * cols + np.arange(cols - 1)[None]).ravel() * 2 + n; F.append(np.stack([i, i + 1, i + 3, i + 2], -1)); n += rows * cols * 2
    return np.vstack(F)
def a_net(root, tr, water=-.25):
    """Stand in the bow, wind up and throw: the net opens in the air, falls, and spreads on the water."""
    def act(f, t):
        H = f.H; w = float(ss(tr - .95, tr - .42, t)) * (1 - float(ss(tr - .38, tr + .04, t))); th = float(ss(tr - .36, tr + .08, t)); re = float(ss(tr + .9, tr + 2.0, t)); P = feet_at(f, stand(f, t, .2), (.10, -.09), .080); P['hip'] = P['hip'] + np.array([-.02 * H * w + .03 * H * th * (1 - re), 0, -.055 * H + .02 * H * th]); P['prot'] = (-22 * w + 10 * th * (1 - re), 4, 0); P['crot'] = (-62 * w + 30 * th * (1 - re), 14 + 8 * th * (1 - re) + 12 * re, 0); P['hrot'] = (-20 * w, 8 + 10 * re, 0)
        a = np.array([.15 * H, -.10 * H, .55 * H]); b = np.array([-.12 * H, -.26 * H, .60 * H]); c = np.array([.33 * H, .02 * H, .80 * H]); d = np.array([.25 * H, -.03 * H, .56 * H]); g = a * (1 - w) + b * w; g = g + (c - g) * th; g = g + (d - g) * re; P['rh'] = g; P['lh'] = g + np.array([.02, .16 * H * (1 - .3 * re), .02]) if w + th > .01 else np.array([.16 * H, .06 * H, .57 * H]); P['rel'], P['lel'] = (-.4, -1, -.4), (-.4, 1, -.4)
        q = max(t, tr); X = net_shape(q, tr, H)
        if t < tr: X0 = net_shape(tr, tr, H); k = X0 - X0[0].mean(0); q0 = th; sw_ = math.radians(-38 * w + 0 * q0); k = np.stack([k[..., 0] * (q0 * 1.0 + (1 - q0) * .35), k[..., 1] * .9 + k[..., 2] * math.sin(sw_) * .3, k[..., 2] * (1.0 - .25 * (1 - q0))], -1); X = k + g + (X0[0].mean(0) - np.array([.33 * H, .02 * H, .80 * H])) * q0 + np.array([.07, .02, -.02]) * (1 - q0); 
        X[..., 2] = np.maximum(X[..., 2], water + .012); under = float(ss(tr + 1.5, tr + 2.6, t)); X[..., 2] -= .35 * under * np.linspace(1, .4, X.shape[0])[:, None]
        e = X[0].mean(0); u = np.linspace(0, 1, 14)[:, None]; Ln = P['lh'] + (.05, 0, 0) + (e - P['lh']) * u; Ln[:, 2] -= .35 * th * 4 * (u * (1 - u))[:, 0]; Ln[:, 2] = np.maximum(Ln[:, 2], water); return P, root(t), {'net': net_mesh(X), 'cord': G.tube3(Ln, .006, 5, (.3, .9, .1))[0]}
    return act
p_net = lambda lod: dict(net=[(np.zeros((sum(r * c * 2 for r, c in ((14, 61), (60, 15), (14 * 60, 2))), 3)), net_faces(), 'plain', 'd8ccab', None, None)], cord=[(*G.tube3(np.c_[np.linspace(0, 1, 14), np.zeros((14, 2))], .006, 5), 'straw', 'a08c5c', None, None)])
def a_scull(root, pivot, off=0.0, rate=.62):
    """Standing at the stern, working the long oar from side to side. pivot: the peg, in the frame of the figure."""
    pivot = np.array(pivot, float)
    def act(f, t):
        H = f.H; q = 2 * math.pi * rate * t + off; a, b = S1(q), C1(q); P = feet_at(f, stand(f, t, .2), (.12, -.12), .085); P['hip'] = P['hip'] + np.array([.022 * H * a, .012 * H * a, -.030 * H]); P['prot'] = (6 * a, 5, 0); P['crot'] = (12 * a, 12 + 6 * a, -3 * a); P['hrot'] = (-6 * a, 8, 0); g = np.array([.215 * H + .045 * H * b * .3, (.02 + .135 * a) * H, .600 * H + .018 * H * b]); ax = unit(g - pivot); grip(P, 'r', g - ax * .10, ax, (.6, .7, -.2), f.k); grip(P, 'l', g + ax * .12, ax, (.6, -.7, -.2), f.k); P['lel'], P['rel'] = (-.4, 1, -.5), (-.4, -1, -.5); return P, root(t), {'oar': (frame(ax, (0, .35 * b, 1)), pivot + ax * .02)}
    return act
p_oar = lambda lod: dict(oar=Q.paddle())
def a_pole(root, side=-1, off=0.0, water=-.25):
    """Pushing a barge along with a bamboo pole."""
    def act(f, t):
        H = f.H; q = ((t + off) % 4.0) / 4.0; u = float(ss(.10, .55, q) - ss(.65, .98, q)); P = feet_at(f, stand(f, t, .2), (.10, -.12), .085); P['crot'] = (-14 * side * u, 8 + 18 * u, 0); P['prot'] = (0, 4 + 6 * u, 0); P['hip'] = P['hip'] + np.array([.02 * H * u, 0, -.03 * H - .02 * H * u]); P['hrot'] = (10 * side, 8 + 6 * u, 0); e = np.array([.35 - 1.5 * u, side * 1.25, water - 1.0]); g = np.array([(.24 - .05 * u) * H, side * .14 * H, (.72 - .16 * u) * H]); A = unit(g - e); hi, lo = ('r', 'l') if side < 0 else ('l', 'r'); grip(P, hi, g + A * .16, A, (.8, -.3 * side, 0), f.k); grip(P, lo, g - A * .22, A, (.8, .3 * side, 0), f.k); return P, root(t), {'sao': (frame_z(A, (1, 0, 0)), e)}
    return act
p_sao = lambda lod: dict(sao=[Q.rod(np.c_[0 * np.arange(12), .015 * np.sin(np.linspace(0, 3, 12)), np.linspace(0, 4.4, 12)], np.linspace(.021, .014, 12), 8, 'wood', '9c9055')])
def a_feed(at, yaw, off=0):
    """A child crouching, throwing crumbs."""
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; P = crouch(f, t); q = ((t + off) % 2.1) / 2.1; u = float(ss(.30, .48, q) * (1 - ss(.60, .9, q))); a, b = np.array([.16 * H, -.10 * H, .33 * H]), np.array([.36 * H, -.09 * H, .44 * H]); P['rh'] = a + (b - a) * u + (0, 0, .06 * H * S1(math.pi * u)); P['rhd'] = unit((1, .2, -.3 + .6 * u)); P['rhn'] = (0, .2, 1); palm(P, 'l', (.17 * H, .05 * H, .30 * H), (.8, -.6, 0), (0, 0, 1), f.k); return P, r, {}
    return act
def a_plant(at, yaw, off=0.0):
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; q = ((t + off) % 1.9) / 1.9; u = .5 - .5 * C1(2 * math.pi * q); P = bend(f, t, 66 - 5 * u); P['rh'] = np.array([(.34 + .05 * u) * H, -.03 * H - .05 * H * q, (.07 + .22 * (1 - u)) * H]); P['rhd'] = (.35, .1, -1); P['lh'] = np.array([.27 * H, .09 * H, .30 * H]); P['lhd'] = (.8, -.5, -.3); P['lhn'] = (0, -.3, 1); return P, r, {'tuft': (rot((0, 30, 0)), P['lh'] + (.05, -.02, .01))}
    return act
p_tuft = lambda lod: dict(tuft=Q.tuft(np.random.default_rng(3), 22 if lod < 2 else 9, .25))
def a_guard(at, yaw):
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; P = stand(f, t, .3); g = np.array([.12 * H, -.20 * H, .74 * H]); grip(P, 'r', g, (0, 0, 1), (.8, .5, 0), f.k); P['rel'] = (-.4, -1, -.6); return P, r, {'spear': (np.eye(3), np.array([g[0], g[1], 0]))}
    return act
p_spear = lambda lod: dict(spear=Q.spear())
def a_pray(at, yaw):
    r = (*map(float, at), float(yaw))
    def act(f, t): H = f.H; P = stand(f, t, .3); b = .5 + .5 * S1(t * .5 + f.seed); P['crot'] = (0, 8 + 10 * b, 0); P['hrot'] = (0, 18 + 10 * b, 0); palm(P, 'l', (.17 * H, .010, .72 * H), (.35, 0, 1), (0, -1, 0), f.k); palm(P, 'r', (.17 * H, -.010, .72 * H), (.35, 0, 1), (0, 1, 0), f.k); P['lel'], P['rel'] = (-.4, 1, -.6), (-.4, -1, -.6); return P, r, {}
    return act

# ---------------------------------------------------------------- the places
Z4 = 28.0
RISE = dict(canal=.62, moat=.35, islet=1.5, long=3.0, path=.35)      # the same arches as castle_bridges.py
def deck(b, x):
    """Walking height of a bridge x metres from end a. The long bridge runs on down to the cliff edge, 24.6 m before end a."""
    a, e = np.array(b['a'], float), np.array(b['b'], float); ln = np.hypot(*(e - a)[:2]); r = 4 * RISE[b['kind']]; x = np.asarray(x, float); u = x / ln
    return a[2] + np.where(x < 0, ((e[2] - a[2] + r) * u) if b['kind'] == 'long' else 0.0, (e[2] - a[2]) * np.minimum(u, 1) + r * np.clip(u * (1 - u), 0, None))
CANAL = [(np.array(b['a'][:2]), (np.array(b['b']) - b['a'])[:2] / math.dist(b['a'][:2], b['b'][:2]), math.dist(b['a'][:2], b['b'][:2]), b) for b in L.bridges() if b['kind'] == 'canal']
def over(x, y, z, pad=.25):
    """The small red bridge at this point of a terrace street, if there is one: (bridge, metres from its end a)."""
    for a, d, ln, b in CANAL:
        if abs(z - b['a'][2]) < 1.2:
            q = (x - a[0]) * d[0] + (y - a[1]) * d[1]
            if -pad < q < ln + pad and abs((y - a[1]) * d[0] - (x - a[0]) * d[1]) < b['w'] / 2 + pad: return b, q
def street_z(x, y, z): o = over(x, y, z); return float(deck(*o)) if o else float(z)
def st(a, r): x, y = L.from_polar(r, a); return float(x), float(y), Z4
def inw(a): return math.radians(a + 180)
def out(a): return math.radians(a)
def lane(r, a, west, v, t=6.25, z=Z4):
    """Walk along a terrace street, being at angle a at film time t."""
    A = a + (-1 if west else 1) * np.linspace(-14, 14, 57); x, y = L.from_polar(r, A); p = Path(np.c_[x, y, 0 * x + z]); return p, p.L[28] - v * t
def street():
    rg = np.random.default_rng(101); C = []; add = lambda look, act, at, props=None, tag='': C.append(Person(look, act, at, props, tag))
    # right hand, along the shops
    add(man(rg, 'work', H=1.62, face='man2', hair='topbun', hat='band', col=dict(main='3d5168', scarf='d4d0c4', legs='2b2f38', apron='7d7360'), wear=dict(apron=.40, pat='stripe'), hands=('grip', 'grip'), seed=21), a_sweep(st(-89.6, 147.0), out(-89.6) - .9), st(-89.6, 147.0), lambda lod: dict(broom=Q.broom(np.random.default_rng(5))), 'sweeper')
    add(man(rg, 'monk', face='monk', hair=None, hat='monk', H=1.66, hands=('hold', 'grip'), col=dict(main='2b2a2f', main2='3a3940', obi='6e5a34', legs='cfc8b6', under='d8d2c4'), wear=dict(pat='plain'), seed=33), a_monk(st(-95.55, 147.05), out(-95.55) + .35), st(-95.55, 147.05), lambda lod: dict(bowl=Q.bowl(.070, .058), staff=Q.staff()), 'monk')
    add(woman(rg, face='down_w', H=1.50, col=dict(main='55708a', main2='c9d3cf', obi='a8553c'), wear=dict(pat='asanoha'), seed=44), a_shop(st(-92.45, 147.45), inw(-92.45) + .1, 1), st(-92.45, 147.45), None, 'customer')
    add(old(rg, 'f', col=dict(main='6f6a60', obi='3a3340')), a_talk(st(-93.55, 146.95), out(-93.55) + 1.75, 0, -1, .8), st(-93.55, 146.95), None, 'umbrella seller')
    p, s = lane(147.75, -97.6, False, 1.12); add(man(rg, 'porter', face='man2', hair='topbun', hat='kasa', H=1.64, hands=('relax', 'grip'), skin='bd865e', col=dict(main='4a5566', main2='8a8f92', obi='2a2a30', collar='23262e'), wear=dict(pat='kasuri'), seed=52), a_carry(p, s, v=1.12, step=.29), st(-97.6, 147.75), p_carry(('daikon', 'fruit'), 7), 'carrier')
    # left hand, along the railing
    p, s = lane(150.55, -92.75, True, .98); add(man(rg, 'hakama', H=1.68, face='man', hair='mage', col=dict(main='56564f', main2='77756a', skirt='343a48', skirt2='59606c'), wear=dict(pat='plain', skpat='stripe'), seed=61), on_path(lambda f, t, w=a_walk(p, s, v=.98, step=.31): (lambda q: (hands_back(f, q[0]), q[1], {}))(w(f, t)), p, s, .98), st(-92.75, 150.55), None, 'gentleman')
    add(woman(rg, H=1.51, col=dict(main='8f5a62', main2='e3c9b8', obi='4a5f52', obi2='a3a888'), wear=dict(pat='flower', obi_pat='seigaiha'), seed=72), a_rail(st(-93.40, 151.43), out(-93.40), turn=16), st(-93.40, 151.43), None, 'rail woman')
    add(man(rg, H=1.65, hair='mage', col=dict(main='34465f', main2='7e8894'), wear=dict(pat='stripe'), seed=73), a_rail(st(-93.77, 151.43), out(-93.77), point=1, turn=-14), st(-93.77, 151.43), None, 'rail man')
    bx, by, _ = st(-91.6, 150.95); yb = inw(-91.6); ob = np.array([-math.sin(yb), math.cos(yb)]) * -.34; add(old(rg, 'm', H=1.56, col=dict(main='6b6458', main2='8f8878', obi='3a342c'), wear=dict(pat='check')), a_cane((bx + ob[0], by + ob[1], Z4), yb), (bx, by, Z4), p_cane, 'bench')
    p, s = lane(150.35, -99.9, False, .88); add(woman(rg, H=1.49, face='woman2', hair='bun', col=dict(main='7c7a56', main2='c6bf98', obi='5d3f52'), wear=dict(pat='stripe'), seed=81), a_bundle(p, s, v=.88, step=.27, lift=.032, toe=-3, wide=.03), st(-99.9, 150.35), lambda lod: dict(bundle=Q.bundle('7a3f38', .150, 'seigaiha', 'd3bfa2')), 'bundle')
    # ahead, in the middle: the paper umbrella, the running children
    p, s = lane(149.95, -97.9, True, .80); add(woman(rg, H=1.53, face='woman', hair='shimada', hands=('soft', 'grip'), col=dict(main='4c5f86', main2='dfd6cc', obi='b5703a', obi2='e3c68c', cord='d8cfbd'), wear=dict(pat='flower', obi_pat='asanoha'), seed=92), a_umbrella(p, s, v=.80, step=.255, lift=.030, toe=-4, wide=.028, swing=.1), st(-97.9, 149.95), lambda lod: dict(umbrella=Q.umbrella('9e2f24', 'e2d3b4', .56, lod)), 'umbrella')
    p, s = lane(148.55, -98.5, False, 2.35); add(child(rg, False, H=1.18, hands=('soft', 'grip'), face='child2', col=dict(main='a2552f', main2='dcc79c', obi='2f4260'), wear=dict(pat='check'), seed=101), a_run(p, s, wheel=True, v=2.35), st(-98.5, 148.55), lambda lod: dict(stick=Q.pinwheel(), wheel=Q.wheel()), 'boy')
    p, s = lane(149.05, -99.2, False, 2.35); add(child(rg, True, H=1.08, face='child2', col=dict(main='b8505c', main2='f0dcc8', obi='c79a42'), wear=dict(pat='flower'), seed=102), a_run(p, s, v=2.35), st(-99.2, 149.05), None, 'girl')
    # a mother with her little son, hand in hand
    p, s = lane(150.15, -95.6, True, .72); add(woman(rg, H=1.52, hair='shimada', col=dict(main='7f6a86', main2='dccfd2', obi='4f6a5a', obi2='b9c4a0'), wear=dict(pat='seigaiha', obi_pat='stripe'), seed=95), a_hold(p, s, 'r', .72, step=.235), st(-95.6, 150.15), None, 'mother'); p, s = lane(149.65, -95.6, True, .72); add(child(rg, False, H=1.06, col=dict(main='4d6f8a', main2='d5d2c0', obi='a4472f'), wear=dict(pat='kasuri'), seed=96), a_hold(p, s, 'l', .72, step=.27), st(-95.6, 149.65), None, 'son')
    # near the camera's start: choosing pots, and looking out over the roofs
    add(man(rg, H=1.63, face='man2', hair='topbun', col=dict(main='7d5a42', main2='bba284', obi='26303f'), wear=dict(pat='check'), seed=97), a_shop(st(-87.5, 147.2), inw(-87.5) - .15, -1, 2.0), st(-87.5, 147.2), None, 'pot buyer')
    add(woman(rg, H=1.50, hair='bun', face='woman2', col=dict(main='6f7f5c', main2='d2d3b2', obi='7a3f4a', obi2='c99a94'), wear=dict(pat='dots'), seed=98), a_rail(st(-89.5, 151.43), out(-89.5), turn=-24), st(-89.5, 151.43), None, 'roof gazer')
    # further on
    add(woman(rg, seed=111), a_bow(st(-101.3, 147.0), out(-101.3) - 1.5, 5.9), st(-101.3, 147.0)); add(man(rg, seed=112), a_bow(st(-100.72, 147.05), out(-100.72) + 1.6, 6.15), st(-100.72, 147.05))
    add(woman(rg, 'workwoman', seed=113), a_shop(st(-102.3, 147.5), inw(-102.3), -1, 1), st(-102.3, 147.5)); add(woman(rg, seed=114), a_shop(st(-102.95, 147.55), inw(-102.95), 1, 3), st(-102.95, 147.55))
    add(child(rg, True, seed=115), still(stand, st(-103.2, 147.75), inw(-103.2)), st(-103.2, 147.75)); add(man(rg, seed=116), a_rail(st(-100.1, 151.43), out(-100.1)), st(-100.1, 151.43)); add(woman(rg, seed=117), a_rail(st(-104.35, 151.43), out(-104.35), turn=-20), st(-104.35, 151.43)); add(old(rg, 'f', seed=118), a_talk(st(-104.72, 151.2), out(-104.72) + .8, 20, 1, .4), st(-104.72, 151.2))
    for i, (r, a, w, v, kind) in enumerate(((150.4, -104.0, True, .95, 'm'), (148.55, -105.6, False, 1.05, 'work'), (149.5, -106.6, False, .85, 'f'), (149.95, -107.0, False, .85, 'f'), (148.6, -108.7, True, 1.0, 'hak'), (149.2, -110.6, False, .95, 'm'), (148.4, -111.6, True, .85, 'f'), (149.9, -114.5, False, 1.0, 'work'), (148.2, -87.2, True, 0.0, None))):
        if kind is None: continue
        p, s = lane(r, a, w, v); k = dict(v=v, step=.27 if kind == 'f' else .31, lift=.032 if kind == 'f' else .05, toe=-3 if kind == 'f' else 8, wide=.03 if kind == 'f' else .045, swing=.15 if kind == 'f' else .42)
        p.P[:, 2] = [street_z(*q) for q in p.P]
        look = woman(rg) if kind == 'f' else man(rg, {'m': 'kimono_m', 'work': 'work', 'hak': 'hakama'}[kind]); add(look, a_walk(p, s, **k), st(a, r))
    return C

def picnic():
    """Five cloths under the old tree. Returns people and the still things on the cloths."""
    rg = np.random.default_rng(202); C, S = [], []; add = lambda look, act, at, props=None, tag='': C.append(Person(look, act, at, props, tag))
    def spot(i, u, v): x, y, a = L.PICNIC[i]; c, s = math.cos(a), math.sin(a); X, Y = x + u * c - v * s, y + u * s + v * c; return X, Y, gz(X, Y) + .034
    def toward(i, u, v, U=0.0, V=0.0): a = L.PICNIC[i][2]; return a + math.atan2(V - v, U - u)
    ind = lambda k: merge(k, dict(wear=indoors, floor=0.0))
    # 1: by the path the camera takes: friends with sake
    c = 4
    add(ind(man(rg, seed=301, H=1.62, face='laugh_m', hair='mage', hands=('relax', 'hold'), col=dict(main='4a5f74', main2='a9b0ad'), wear=dict(pat='stripe'))), s_drink(spot(c, -.95, .55), toward(c, -.95, .55), agura, -1, 1.0, 1), spot(c, -.95, .55), p_cup)
    add(ind(woman(rg, seed=302, face='laugh_w', hands=('hold', 'hold'), col=dict(main='a86a5c', main2='edd9c0', obi='3f4f46', obi2='93a08a'), wear=dict(pat='flower'))), s_pour(spot(c, .10, .85), toward(c, .10, .85, -.35, 0), seiza, 0, -24, (.30, -.09)), spot(c, .10, .85), p_flask)
    add(ind(man(rg, seed=303, face='man2', hair='topbun', hands=('relax', 'hold'), col=dict(main='7a4c38', main2='c0a184'), wear=dict(pat='check'))), s_drink(spot(c, 1.10, .25), toward(c, 1.10, .25), agura, -1, 3.1, .7, 20), spot(c, 1.10, .25), p_cup)
    add(ind(woman(rg, seed=304, hair='shimada', col=dict(main='6a7f63', main2='d6d9bd', obi='9a4a3c', obi2='dcb98a'), wear=dict(pat='seigaiha', obi_pat='asanoha'))), s_eat(spot(c, .55, -.85), toward(c, .55, -.85), seiza, 1.2, 25), spot(c, .55, -.85), p_eat)
    add(ind(child(rg, True, seed=305, H=1.05, col=dict(main='c06a5c', main2='f2e2cc'))), s_eat(spot(c, -.40, -.80), toward(c, -.40, -.80), seiza, 2.6, -20), spot(c, -.40, -.80), p_eat)
    # 2: the shamisen
    c = 1
    add(ind(woman(rg, seed=311, face='down_w', hair='shimada', hands=('hold', 'hold'), col=dict(main='3f5a7c', main2='d3d8d2', obi='b88c44', obi2='efdcae', cord='a83f34'), wear=dict(pat='flower', obi_pat='seigaiha'))), s_shamisen(spot(c, .30, .55), toward(c, .30, .55, -.2, -1.6)), spot(c, .30, .55), p_shamisen, 'shamisen')
    add(ind(man(rg, seed=312, face='laugh_m', hands=('flat', 'flat'), col=dict(main='5f6a50', main2='a6ab8c'))), s_clap(spot(c, -1.15, .30), toward(c, -1.15, .30, .3, .4), agura, 10, .3), spot(c, -1.15, .30)); add(ind(old(rg, 'f', seed=313, hands=('flat', 'flat'))), s_clap(spot(c, -.75, -.75), toward(c, -.75, -.75, .3, .5), seiza, 0, 1.0), spot(c, -.75, -.75)); add(ind(old(rg, 'm', seed=314, hands=('relax', 'hold'))), s_drink(spot(c, 1.30, -.10), toward(c, 1.30, -.10, .2, .3), agura, -1, 2.0, .3, 15), spot(c, 1.30, -.10), p_cup)
    # 3: a family
    c = 2
    add(ind(man(rg, seed=321, hands=('relax', 'hold'))), s_drink(spot(c, -.95, .40), toward(c, -.95, .40), agura, -1, .4, .5), spot(c, -.95, .40), p_cup); add(ind(woman(rg, seed=322, hands=('hold', 'hold'))), s_pour(spot(c, .05, .90), toward(c, .05, .90), seiza, 2.4), spot(c, .05, .90), p_flask); add(ind(child(rg, False, seed=323)), s_eat(spot(c, .85, .45), toward(c, .85, .45), seiza, .3), spot(c, .85, .45), p_eat); add(ind(old(rg, 'm', seed=324, hands=('relax', 'hold'))), s_drink(spot(c, .65, -.80), toward(c, .65, -.80), agura, -1, 4.4, 1), spot(c, .65, -.80), p_cup)
    # 4: four men laughing
    c = 0
    for j, (u, v, o) in enumerate(((-1.10, .10, 0.0), (-.10, .90, 1.7), (1.05, .30, 2.9), (.20, -.90, 4.0))): add(ind(man(rg, seed=331 + j, face=['laugh_m', 'man2', 'laugh_m', 'man'][j], hands=('relax', 'hold'))), s_drink(spot(c, u, v), toward(c, u, v), agura, -1, o, 1), spot(c, u, v), p_cup)
    # 5: three women at tea
    c = 3
    for j, (u, v, o) in enumerate(((-.90, .30, .5), (.60, .75, 2.2), (.50, -.75, 3.5))): add(ind(woman(rg, seed=341 + j, hands=('soft', 'hold'), fest=.6)), s_drink(spot(c, u, v), toward(c, u, v), seiza, -1, o, .3), spot(c, u, v), p_cup)
    # dancers between the cloths, two children after the petals, two people strolling in
    for (x, y), yw, o, m, m2, ob in (((155.9, -191.6), -1.15, 0.0, 'b04a44', 'f0d9bd', 'c49a48'), ((157.9, -192.6), -1.55, .35, '5b6f9c', 'e6dccb', 'b8604a')): add(woman(rg, seed=351 + int(o * 10), face='woman2', hair='shimada', hands=('soft', 'hold'), col=dict(main=m, main2=m2, obi=ob, obi2='f0e2bc'), wear=dict(pat='flower', sleeve=(0, .90, .30, .041, .039))), a_dance((x, y, gz(x, y) + .01), yw, o), (x, y, gz(x, y)), lambda lod, q=o: dict(fan=Q.fan('b7402f' if q == 0 else 'd0a040', 'efe0bc')), 'dancer')
    a = np.linspace(0, 2 * np.pi * 2.2, 90); cx, cy = 157.0, -186.1; P = np.c_[cx + 1.55 * np.cos(a), cy + 1.85 * np.sin(a)]; p = Path(np.c_[P, ground(P[:, 0], P[:, 1]) + .01]); add(child(rg, True, seed=361, H=1.10, face='child2', col=dict(main='c25a56', main2='f4e4ce', obi='d0a848')), a_run(p, -7.5 * 1.7 + 4, arms=True, v=1.75), (cx, cy, gz(cx, cy)), None, 'petal girl')
    x, y = 152.6, -191.4; add(child(rg, False, seed=362, H=1.16, face='child2'), a_jump((x, y, gz(x, y) + .01), -1.9), (x, y, gz(x, y)), None, 'petal boy'); x, y = 164.3, -186.2; add(child(rg, True, seed=363, H=1.0, face='child'), a_jump((x, y, gz(x, y) + .01), -2.3, .5), (x, y, gz(x, y)))
    for (a0, b0), (a1, b1), v, kind, o in (((170.7, -174.6), (150.7, -164.6), .8, 'f', 9.0), ((171.4, -173.8), (151.4, -163.8), .8, 'm', 9.0), ((139, -186), (152, -199), .85, 'f', 4.0), ((172, -193), (163, -180), .9, 'm', 2.0)):
        q = np.linspace(0, 1, 40)[:, None]; P = np.array([a0, b0]) + (np.array([a1, b1]) - (a0, b0)) * q; p = Path(np.c_[P, ground(P[:, 0], P[:, 1]) + .01]); add(woman(rg) if kind == 'f' else man(rg), a_walk(p, o - v * 8.75, v=v, step=.27, lift=.035), p.at(o)[:3])
    # still things
    for i in range(5):
        def put(L_, u, v, a=0.0, dz=0.0): x, y, z = spot(i, u, v); S.extend(Q.move(L_, rot((D2(L.PICNIC[i][2]) + a, 0, 0)), (x, y, z - .012 + dz)))
        r2 = np.random.default_rng(40 + i); put(Q.lunchbox(r2, True, 2), -.18, .02, 8 + 5 * i); put(Q.lunchbox(r2, True, 1, '6e1d17', '1b1310'), .16, -.14, -12); put(Q.lunchbox(r2, False, 1), .42, .18, 25) if i % 2 else put(Q.kettle(), .46, .18, 40); put(Q.flask(), .05, .30); put(Q.flask('5d6f78'), -.42, .24)
        for j in range(5): a = r2.uniform(0, 6.28); q = r2.uniform(.38, .60); put(Q.cup(['d6cfbd', '6f8078', '8a4a34'][j % 3]), q * math.cos(a), q * .8 * math.sin(a))
        for j in range(3): a = 2.1 * j + r2.uniform(0, 1); u, v = .56 * math.cos(a), .42 * math.sin(a); put(Q.plate(['53313a', '2b1c18', 'a8a290'][j]), u, v); put(Q.dango() if j else Q.rice_ball(), u - .02, v, r2.uniform(0, 360), .020)
        for j in range(4): sd = 1 if j % 2 else -1; e = (-1.95 if i in (0, 2) else 1.95); vv = -.9 + .52 * j; [S.extend(Q.move([(q[0], q[1], q[2], q[3], None, None) for q in G.sandal('zori' if j % 2 else 'geta', sg, .98, 1, .021 if j % 2 else .048)], rot((D2(L.PICNIC[i][2]) + 180 * (e < 0) + r2.uniform(-9, 9), 0, 0)), np.array(spot(i, e, vv + sg * .055)) + (0, 0, .073 + (.012 if j % 2 else .042) - .02))) for sg in (-1, 1)]
    return C, S

def on_boat(i, p, yaw=0.0, moored=False):
    """Follow boat i: place p (x forward, y left, height over the floor boards) and heading in the boat."""
    p = np.array([p[0], p[1], .25 + p[2]]); Ry = rot((D2(yaw), 0, 0))
    def root(t): x, y, z, h, pt, ro = L.boat_pose(i, t, moored); R = rot((D2(h), D2(pt), D2(ro))); return R @ Ry, R @ p + np.array([x, y, z])
    return root
def lake():
    rg = np.random.default_rng(303); C = []; add = lambda look, act, at, props=None, tag='': C.append(Person(look, act, at, props, tag)); b0 = lambda i, m=False, t=3.75: L.boat_pose(i, t, m)[:3]
    fm = lambda hat='kasa', **k: merge(man(rg, 'work', hands=('grip', 'grip'), hair='topbun'), dict(hat=hat, **k))
    add(fm(face='man2', col=dict(main='4d6076', main2='98a0a0', legs='2c3038', collar='23262e'), wear=dict(pat='kasuri')), a_fish(on_boat(0, (1.13, 0, 0)), .285, water=-.262, out=2.9, side=-.10, off=.4), b0(0), p_rod, 'fisher')
    for i, tr in ((1, 2.95), (8, 3.6)): add(fm('band', wear=dict(pat='plain'), col=dict(main='7a4f3a' if i == 1 else '3f5a5c', legs='2c3038')), a_net(on_boat(i, (1.75, 0, .02), -.62 if i == 1 else -.4), tr), b0(i), p_net, 'net')
    for i in (2, 6, 9):
        add(fm('flat' if i == 2 else 'kasa', face='man'), a_scull(on_boat(i, (-2.62, .02, 0)), (-.70, .42 * (1 if i != 6 else 1), .565), i), b0(i), p_oar, 'sculler'); add(merge(woman(rg, seed=400 + i, hands=('soft', 'grip') if i != 9 else ('soft', 'soft')), dict(wear=indoors, floor=0.0)) if i != 6 else merge(old(rg, 'm', seed=406, hands=('relax', 'hold')), dict(wear=indoors, floor=0.0)), s_drink((0, 0, 0), 0, seiza if i != 6 else agura, -1, i, .4), b0(i), p_cup); C[-1].act = (lambda act, root: lambda f, t: (act(f, t)[0], root(t), act(f, t)[2]))(C[-1].act, on_boat(i, (.30, 0, .055), 0 if i != 9 else math.pi))
    for i, h in ((5, 0), (7, 0)): add(fm(), a_fish(on_boat(i, (1.13, 0, 0)), .285, water=-.262, out=2.8, side=.12 * (1 if i == 7 else -1), off=i), b0(i), p_rod)
    xs = np.linspace(-3.2, 2.4, 7)
    for j, (k, s, kind) in enumerate(((0, 1, 'm'), (1, 1, 'f'), (2, 1, 'm'), (4, 1, 'f'), (5, 1, 'o'), (0, -1, 'f'), (2, -1, 'm'), (3, -1, 'f'), (4, -1, 'm'), (6, -1, 'c'))):
        lk = dict(m=lambda: man(rg, hands=('relax', 'hold')), f=lambda: woman(rg, fest=.5, hands=('soft', 'hold')), o=lambda: old(rg, 'm', hands=('relax', 'hold')), c=lambda: child(rg))[kind](); sit = agura if kind in 'mo' else seiza; q = s_drink((0, 0, 0), 0, sit, -1, j * 1.3, .8 if j % 2 else .3, (18 if j % 2 else -18)); add(merge(lk, dict(wear=indoors, floor=0.0)), (lambda act, root: lambda f, t: (lambda z: (z[0], root(t), z[2]))(act(f, t)))(q, on_boat(3, (xs[k], s * .80, .055), -math.pi / 2 * s)), b0(3), p_cup)
    add(fm('flat', wear=dict(pat='stripe')), a_pole(on_boat(3, (-5.35, -.25, 0)), -1), b0(3), p_sao); add(fm('kasa'), a_pole(on_boat(4, (-3.15, -.45, 0)), -1, 1.4), b0(4), p_sao); add(fm('band'), (lambda root: lambda f, t: (lambda P: (P, root(t), {}))(dict(seat(f, t, 0.0, 6), la=np.array([.20 * f.H, .06 * f.H, -.20 * f.H]), ra=np.array([.215 * f.H, -.05 * f.H, -.19 * f.H]))))(on_boat(4, (2.05, -.15, 1.03))), b0(4))
    # docks: rods at the ends, one with a fish on
    def dock(i, s, y, dz=0.0): x0, y0, a, l = L.DOCKS[i]; s = l + s if s <= 0 else s; c, q = math.cos(a), math.sin(a); return (x0 + s * c - y * q, y0 + s * q + y * c, L.DOCK_Z + dz), a
    for i, yy in ((0, -.36), (1, -.38), (1, .30), (2, .28), (2, -.40), (3, -.30), (4, .05)): p, a = dock(i, -.10, yy); add(fm(['kasa', 'flat', 'kasa', None][int(rg.integers(4))]) if yy < .2 or i == 4 else merge(old(rg, 'm', hands=('grip', 'grip')), dict(hat='kasa')), a_fish(lambda t, r=(*p, a): r, 0.0, water=-1.215, out=2.5, side=.10 * np.sign(yy), off=i + yy, dangle=True), p, p_rod, 'dock fisher')
    p, a = dock(0, -.55, .38); add(fm('band', col=dict(main='8a5238', legs='2c3038'), wear=dict(pat='stripe')), a_land(lambda t, r=(*p, a + .15): r), p, p_land, 'landing')
    p, a = dock(0, -1.75, .25); add(child(rg, False), lambda f, t, r=(*p, a): (lambda P: (dict(P, lh=np.array([.10, .16, .93]) * f.H, rh=np.array([.12, -.15, .95 + .03 * S1(8 * t)]) * f.H, hrot=(0, 0, 0)), (r[0], r[1], r[2] + .05 * abs(S1(5 * t)), r[3]), {}))(stand(f, t)), p)
    p, a = dock(1, 13.5, -.62); add(child(rg, True, face='child'), a_feed(p, a - math.pi / 2), p); p, a = dock(1, 12.6, -.45); add(woman(rg, 'workwoman'), a_talk(p, a - math.pi / 2 - .3, 25, 1, .3), p); p, a = dock(4, 8.0, .60); add(child(rg, False, face='child'), a_feed(p, a + math.pi / 2, 1), p); p, a = dock(4, 7.0, .45); add(old(rg, 'm'), still(lambda f, t: hands_back(f, stand(f, t)), p, a + math.pi / 2), p)
    for i, y in ((0, .05), (1, .38), (2, .1), (3, 0)): e = L.DOCKS[i][3] - 5.0; pa = Path([dock(i, e, y)[0], dock(i, .5, y)[0]]); add(man(rg, 'porter', hands=('relax', 'grip')), a_carry(pa, 0.0, v=.55, step=.22), dock(i, e - 3, y)[0], p_carry(('fish', 'fish'), 60 + i))
    for i, p, yw, a in ((0, (-1.6, .05, 0), .4, 0), (3, (-3.6, 0, 0), 0, 1), (4, (.2, 0, 0), 2.8, 0)):      # work on the moored boats
        root = on_boat(i, p, yw, True); add(fm(), (lambda root, b: lambda f, t: (lambda P: (P, root(t), {}))(dict(crouch(f, t, 26), lh=np.array([.20, .06 + .02 * S1(3 * t), .20]) * f.H, rh=np.array([.21, -.05, .22 + .02 * S1(3.4 * t)]) * f.H) if not b else stand(f, t)))(root, a), b0(i, True))
    return C

def far(rgseed=404):
    """Everyone else in the city, light and simple."""
    rg = np.random.default_rng(rgseed); C = []; add = lambda look, act, at, props=None, tag='': C.append(Person(look, act, at, props, tag, 1)); H = L.houses()
    anyone = lambda: (lambda q: man(rg, rg.choice(['kimono_m', 'kimono_m', 'work', 'hakama'])) if q < .45 else woman(rg, rg.choice(['kimono_f', 'kimono_f', 'workwoman'])) if q < .86 else child(rg))(rg.random())
    def gait(look): f = look['sex'] == 'f'; c = look['sex'] == 'c'; return dict(v=float(rg.uniform(.7, .9) if f else rg.uniform(.85, 1.15)), step=.27 if f else .31, lift=.032 if f else .05, toe=-3 if f else 8, wide=.03 if f else .045, swing=.15 if f else .42)
    def stroll(P, s=None, foot=None, look=None, props=None, act=None, fit=None):
        p = Path(P, foot); look = look or anyone(); k = gait(look); t0 = 10.0; s = p.L[-1] * .5 if s is None else s
        if fit is not None: top = (p.L[-1] - .6) / 20; k['step'] *= min(top / k['v'], 1) ** .5; k['v'] = min(k['v'], top); m = 10 * k['v'] + .3; s = m + (p.L[-1] - 2 * m) * fit      # twenty seconds of walking without leaving the path
        add(look, (act or a_walk)(p, s - k['v'] * t0, **k), p.at(s)[:3], props)
    busy = [(q[0], q[1]) for q in ()]
    # terrace streets
    S = L.street_points(150, 5); r, a = L.polar(S[:, 0], S[:, 1]); taken = []
    for (x, y, z, yw), ri, ai in zip(S, r, a):
        k = int(round((L.Z0 - z) / L.DZ)); t = ri - L.R0 - L.RW * k
        if (k == 4 and -116 < ai < -80) or min(abs(L.adiff(ai, s)) * math.pi / 180 * ri - w / 2 for s, w in L.STAIRS) < .8 or L.edge(x, y) < 13 or any(abs(x - q[0]) + abs(y - q[1]) < 1.7 for q in taken) or len(taken) > 104: continue
        taken.append((x, y)); u = rg.random(); t = np.clip(t, 11.3, 13.8)
        if u < .62: west = rg.random() < .5; q = ai + (-1 if west else 1) * np.linspace(-1, 1, 41) * D2(12 / ri); X, Y = L.from_polar(L.R0 + L.RW * k + t, q); way = np.c_[X, Y, [street_z(a_, b_, z) for a_, b_ in zip(X, Y)]]; lk = anyone(); stroll(way, None, None, lk) if rg.random() < .8 or lk['sex'] != 'm' else stroll(way, None, None, man(rg, 'porter', hands=('relax', 'grip')), p_carry(('greens', 'fruit'), int(rg.integers(99))), lambda p, s, **g: a_carry(p, s, v=g['v'], step=.27))
        elif u < .78: X, Y = L.from_polar(L.R0 + L.RW * k + 15.43, ai); lk = anyone(); over(X, Y, z, 1.6) or add(lk, a_rail((X, Y, z), math.radians(ai), .87), (X, Y, z))
        else: X, Y = L.from_polar(L.R0 + L.RW * k + t, ai); z1 = street_z(X, Y, z); add(anyone(), a_talk((X, Y, z1), math.radians(ai + 90), 0, 1, .8, rg.uniform(0, 9)), (X, Y, z1)); X, Y = L.from_polar(L.R0 + L.RW * k + t, ai + D2(.95 / ri)); z1 = street_z(X, Y, z); add(anyone(), a_talk((X, Y, z1), math.radians(ai - 90), 0, 1, .2, rg.uniform(0, 9)), (X, Y, z1))
    # stairs: the grand stair and the side stairs
    for s, w in L.STAIRS:
        o = np.array([math.cos(math.radians(s)), math.sin(math.radians(s))]); tt = np.array([-o[1], o[0]]); big = s == L.GRAND_STAIR
        for k in range(L.RN):
            z0 = L.Z0 - L.DZ * k; rt = L.R0 + L.RW * (k + 1) - .95; X, Y = L.from_polar(rt - 3, s)
            if L.in_town(np.array(s)) < .97 or L.edge(X, Y) < 14 or (k == L.RN - 1 and not big): continue
            tr = .345 if w > 5 else .325; zf = z0 - 6.0 if k < L.RN - 1 else 9.2; n = int(round((z0 - zf) / .178)); h = (z0 - zf) / n
            for _ in range(7 if big else int(rg.random() < .55)):
                y = rg.uniform(-.40, .40) * (w - 1.4); up = rg.random() < .5; q = np.linspace(-6, n * tr + 5, 60); zz = z0 - h * np.clip(q / tr, 0, n); P = np.c_[L.C + o * (rt + q)[:, None] + tt * y, zz]; c = L.C + o * rt
                foot = lambda x, y_, z, c=c, o=o, z0=z0, h=h, tr=tr, n=n: z0 - h * float(np.clip(math.ceil(((x - c[0]) * o[0] + (y_ - c[1]) * o[1]) / tr + 1e-6), 0, n)); lk = anyone(); p = Path(P[::-1] if up else P, foot); g = gait(lk); g.update(v=.55, step=.215 if lk['sex'] != 'c' else .30, lift=.075 if up else .05); s0 = rg.uniform(5, p.L[-1] - 5); add(lk, a_walk(p, s0 - .55 * 10, **g), p.at(s0)[:3])
    # bridges
    for b in L.bridges():
        A, B = np.array(b['a']), np.array(b['b']); ln = float(np.linalg.norm(B - A)); rise = RISE[b['kind']]; m = dict(canal=2, islet=4, long=8, moat=4, path=2)[b['kind']]; d = (B - A)[:2] / np.hypot(*(B - A)[:2]); nn = np.array([-d[1], d[0]])
        if b['kind'] == 'canal' and abs(b['a'][2] - 28) < .1: continue
        for j in range(m):
            sd = -1 if b['kind'] == 'canal' else 1; y = rg.uniform(.2, .42) * (b['w'] - 1.0) * (1 if j % 2 else -1) * sd; x0, x1 = dict(canal=(-.35 * ln, 1.35 * ln), islet=(.2, ln - .2), long=(-24.2, ln - .3), moat=(-3.6, ln - .4), path=(.2, ln - .2))[b['kind']]; q = np.linspace(x0, x1, 70); P = np.c_[A[:2] + d * q[:, None] + nn * y, deck(b, q)]
            if j == 1 and b['kind'] in ('canal', 'islet', 'long'): x = A + (B - A) * .5; e = (b['w'] / 2 - .42) * sd; X = x[:2] + nn * e; add(woman(rg), a_rail((*X, x[2] + rise), math.atan2(nn[1] * sd, nn[0] * sd), .92), (*X, x[2] + rise)); continue
            u = rg.uniform(.25, .75); stroll(P if j % 2 else P[::-1], u * ln * 1.35 if b['kind'] == 'canal' else None, fit=None if b['kind'] == 'canal' else (u - .25) * 2)
    # castle: guards at the gate and in the baileys
    d = np.array([math.cos(math.radians(L.GRAND_STAIR)), math.sin(math.radians(L.GRAND_STAIR))]); nn = np.array([-d[1], d[0]])
    G_ = [(L.C + d * 66.2 + nn * y, None, math.radians(L.GRAND_STAIR)) for y in (2.75, -2.75)] + [(L.C + (x, y), z, -math.pi / 2) for x, y, z in ((29.3, -51.2, 65.0), (32.7, -51.2, 65.0), (7.4, -39.7, 78.0), (4.0, -39.7, 78.0), (-13.8, -26.8, 92.0), (-17.2, -26.8, 92.0))] + [(L.C + (x, y), z, a) for x, y, z, a in ((-18, -44.6, 65.0, -2.2), (-6, -45.4, 65.0, .4), (15, -46.2, 65.0, -1.2), (44.6, -8, 65.0, 0.2), (-20.5, -32.6, 78.0, -1.9), (12, -31.6, 78.0, .1), (31.8, -6, 78.0, 0.0), (5, -20.9, 92.0, -1.57))]
    for x, z, yw in G_: z = float(L.height(*x)) if z is None else z; add(man(rg, 'hakama', hands=('relax', 'grip'), hat='flat', col=dict(main='3a3f4c', skirt='2f333d')), a_guard((*x, z), yw), (*x, z), p_spear)
    # temple hill: priest, worshippers, strollers
    T = L.TEMPLE; P0 = T + (0, 8); hall = T + (16.5, -10.8); td = L.TORII_PATH[-1] - L.TORII_PATH[-2]; td = td / np.hypot(*td); gate = L.TORII_PATH[-1] + td * 6.5      # as castle.py places them
    def ok(x, y):      # clear of the pagoda, the hall with its stone base (drawn at .93), its steps and canopy posts, and the big gate
        u, v = abs(x - hall[0]), y - hall[1]; e = np.array([x, y]) - gate; return np.hypot(x - T[0], y - T[1]) < 30 and max(abs(x - P0[0]), abs(y - P0[1])) > 6.8 and not (u < 10.7 and abs(v) < 8.0) and not (u < 3.4 and -10.3 < v < 0) and not (abs(e @ td) < 3.8 and abs(e[0] * td[1] - e[1] * td[0]) < 5.7)
    n = 0
    while n < 26:
        x, y = T + rg.uniform(-29, 29, 2)
        if not ok(x, y): continue
        n += 1; yw = math.atan2(P0[1] - y, P0[0] - x); u = rg.random()
        if n == 1: x, y = P0 + (2.4, -9.0); add(man(rg, 'monk', face='monk', hair=None, hands=('hold', 'grip'), col=dict(main='c9c0a8', obi='7a3a22', under='e8e2d4', legs='e0dac8')), a_monk((x, y, 62.0), -1.3), (x, y, 62.0), lambda lod: dict(bowl=Q.bowl(), staff=Q.staff()))
        elif u < .4: add(anyone(), a_pray((x, y, 62.0), yw), (x, y, 62.0))
        elif u < .6: add(anyone(), a_talk((x, y, 62.0), rg.uniform(0, 6), 0, 1, 1, rg.uniform(0, 9)), (x, y, 62.0))
        else: q = rg.uniform(0, 6.28); e = np.array([math.cos(q), math.sin(q)]); a_, b_ = np.array([x, y]) - e * 9, np.array([x, y]) + e * 9; all(ok(*(a_ + (b_ - a_) * h)) for h in np.linspace(0, 1, 37)) and stroll(np.array([(*a_, 62.0), (*b_, 62.0)]), fit=.5)
    p = np.array(L.TORII_PATH); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for j in range(12):
        s = rg.uniform(.05, .95) * ln[-1]; q = np.linspace(max(min(s, ln[-1] - 12) - 12, 0), min(max(s, 12) + 12, ln[-1]), 60); X = np.stack([np.interp(q, ln, p[:, 0]), np.interp(q, ln, p[:, 1])], 1); tn = np.gradient(X, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; X = X + np.c_[-tn[:, 1], tn[:, 0]] * rg.uniform(-.8, .8); P = np.c_[X, 11.5 + (L.TEMPLE_Z - 11.5) * L.ss(.12, .98, q / ln[-1]) + .03]; stroll(P if j % 2 else P[::-1], fit=.5)
    # rice: rows of planters along the contours
    rows = 0; tries = 0
    while rows < 7 and tries < 900:
        tries += 1; x, y = L.RICE + rg.uniform(-1, 1, 2) * (46, 62)
        if np.hypot((x - L.RICE[0]) / 58, (y - L.RICE[1]) / 78) > .85: continue
        P = [(x, y)]; g = lambda p: np.array([L.height(p[0] + 1.5, p[1]) - L.height(p[0] - 1.5, p[1]), L.height(p[0], p[1] + 1.5) - L.height(p[0], p[1] - 1.5)], float).ravel()
        qx, qy = np.meshgrid(np.linspace(-2, 2, 5), np.linspace(-2, 2, 5)); Z = L.height(x + qx.ravel(), y + qy.ravel())
        if np.ptp(Z) > .25: continue
        dr = min(np.arange(0, math.pi, .13), key=lambda a: np.ptp(L.height(x + np.arange(-5, 6) * .9 * math.cos(a), y + np.arange(-5, 6) * .9 * math.sin(a)))); e = np.array([math.cos(dr), math.sin(dr)]); pts = [np.array([x, y]) + e * (j - 2.5) * 1.35 for j in range(6)]; Zs = np.array([float(L.height(*q)) for q in pts])
        if np.ptp(Zs) > .3: continue
        rows += 1; yw = math.atan2(e[0], -e[1]) + (math.pi if rg.random() < .5 else 0)
        for j, q in enumerate(pts): add((man if rg.random() < .5 else woman)(rg, **(dict(wear='farmer') if 0 else {})) | dict(wear=dict(W_['farmer'], pat=str(rg.choice(['kasuri', 'plain', 'stripe']))), hat='kasa', hair='topbun', hands=('hold', 'hold')), a_plant((*q, Zs[j] - .06), yw, rg.uniform(0, 2)), (*q, Zs[j]), p_tuft)
    # market by the lake: buyers and sellers between the stalls
    n = 0; tries = 0
    while n < 34 and tries < 4000:
        tries += 1; r_, a_ = rg.uniform(193.0, 196.0), rg.uniform(-79, -58); x, y = L.from_polar(r_, a_)
        if L.lake(x, y) < 3.0 or L.edge(x, y) < 12 or any(math.hypot(x - q[0], y - q[1]) < 1.25 for q in taken) or np.min(np.hypot(H['x'] - x, H['y'] - y) - H['w'] * .62) < .9: continue
        taken.append((x, y)); n += 1; z = gz(x, y); u = rg.random(); tn = 0 if r_ > 194.5 else math.pi
        if u < .45: add(anyone(), a_shop((x, y, z), math.radians(a_) + tn, 1, rg.uniform(0, 6)), (x, y, z))
        elif u < .7: add(anyone(), a_talk((x, y, z), rg.uniform(0, 6.28), 0, 1, .9, rg.uniform(0, 9)), (x, y, z))
        else: A = a_ + (1 if rg.random() < .5 else -1) * np.linspace(-1, 1, 30) * D2(6 / r_); X, Y = L.from_polar(194.6, A); stroll(np.c_[X, Y, ground(X, Y) + .02]) if np.all(L.lake(X, Y) > 1.5) else add(anyone(), still(stand, (x, y, z), rg.uniform(0, 6)), (x, y, z))
    # paths of the lower town and the village
    try: seg = np.load(__file__.replace('people_cast.py', 'terrain_paths.npy')).astype(float)
    except Exception: seg = np.zeros((0, 5))
    n = 0; tries = 0
    while len(seg) and n < 74 and tries < 3000:
        tries += 1; x0, y0, x1, y1, w = seg[rg.integers(len(seg))]; m = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); e = np.array([x1 - x0, y1 - y0]); e /= max(np.hypot(*e), 1e-6)
        if L.lake(*m) < 3.5 or L.edge(*m) < 10 or L.river(*m) < 6 or L.outfall(*m) < 2.5 or L.polar(*m)[0] < 190 or any(math.hypot(m[0] - q[0], m[1] - q[1]) < 2.2 for q in taken) or np.hypot(*(m - L.HERO_TREE)) < 8: continue
        taken.append(tuple(m)); n += 1; q = np.linspace(-3.2, 3.2, 16)[:, None] * (1 if rg.random() < .5 else -1); P = m + e * q; Zp = ground(P[:, 0], P[:, 1]); u = rg.random()
        if u < .72 and np.ptp(Zp) < 2.5: lk = anyone(); k = gait(lk); p = Path(np.c_[P, Zp + .01]); s = 3.2; k['v'] = .30; k['step'] = .20; add(lk, a_walk(p, s - .3 * 10, **k), (*m, float(Zp[8])))
        elif u < .86: z = gz(*m); add(anyone(), a_talk((*m, z), rg.uniform(0, 6), 0, 1, 1, rg.uniform(0, 9)), (*m, z))
        else: z = gz(*m); add(woman(rg, 'workwoman', hands=('grip', 'grip')), a_sweep((*m, z), rg.uniform(0, 6)), (*m, z), lambda lod: dict(broom=Q.broom(np.random.default_rng(5))))
    return C

# ---------------------------------------------------------------- nobody walks through anybody
TT = np.arange(0, 20.01, .2)
_t = L.TEMPLE; OBST = [(_t[0], _t[1] - 8.6, 1.5), (_t[0] + 9.5, _t[1] + 21.5, 4.6)] + [(_t[0] + s * 2.7, y, .75) for y in np.arange(_t[1] - 27, _t[1] - 7, 4.2) for s in (-1, 1)] + [(_t[0] + a, _t[1] + 8 + b, .75) for a in (-8.3, 8.3) for b in (-8.3, 8.3)] + [(_t[0] + 16.5 + s * 4.4, _t[1] - 22.4, .75) for s in (-1, 1)]      # incense burner, bell tower and stone lanterns of the temple (from castle.py)
def track(p):
    a = getattr(p.act, 'trk', None)
    if a is None: return np.repeat(p.at[None, :3], len(TT), 0)
    q, s0, v = a; s = s0 + v * TT; e = np.clip(s, 0, q.L[-1]); X = np.stack([np.interp(e, q.L, q.P[:, c]) for c in range(3)], 1); return X + np.outer(np.minimum(s, 0), (q.P[1] - q.P[0]) / q.L[1]) + np.outer(np.maximum(s - q.L[-1], 0), (q.P[-1] - q.P[-2]) / (q.L[-1] - q.L[-2]))      # past the ends they carry on straight, as in Path.at
def everyone():
    """The whole cast (and the picnic things) without those extras who would bump into somebody, a house or a tree in the twenty seconds of the film."""
    pc, things = picnic(); near = street() + pc + lake(); ex = far(); H = L.houses(); T = L.trees(); K = [track(p) for p in near]; A = np.stack(K); keep = []; B = np.array(OBST); cy, sy = np.cos(H['yaw']), np.sin(H['yaw'])
    for p in ex:
        k = track(p); lo, hi = k[:, :2].min(0) - 1, k[:, :2].max(0) + 1; m = ((A[:, :, :2] > lo) & (A[:, :, :2] < hi)).all(2).any(1); q = k[::5]; z = np.abs(H['z'] - k[0, 2]) < 5; dx, dy = q[:, :1] - H['x'][z], q[:, 1:2] - H['y'][z]
        if ((np.abs(dx * cy[z] + dy * sy[z]) < H['d'][z] / 2 + .25) & (np.abs(-dx * sy[z] + dy * cy[z]) < H['w'][z] / 2 + .25)).any(): continue
        if (np.hypot(q[:, :1] - B[:, 0], q[:, 1:2] - B[:, 1]) < B[:, 2]).any() and k[0, 2] > 58: continue
        if (np.hypot(q[:, :1] - T['x'], q[:, 1:2] - T['y']) < .75).any() or (m.any() and np.linalg.norm(A[m] - k, axis=2).min() < .62): continue
        keep.append(p); A = np.concatenate([A, k[None]])
    return near + keep, things
