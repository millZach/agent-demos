"""What people do: every action is a function of time that gives a pose, and where the things they hold are. Pure numpy."""
import math
import numpy as np
from people_fig import unit, rot, ss
S1, C1 = math.sin, math.cos
def wob(t, seed, f=1.0, n=3):
    """Slow smooth wandering, about -1..1."""
    r = np.random.default_rng(int(seed)); return float(sum(math.sin(t * f * w + p) * a for w, p, a in zip(r.uniform(.5, 1.9, n), r.uniform(0, 6.283, n), (.5, .32, .25)[:n])))
def frame(x, z):
    """Rotation whose local X is along x and local Z is close to z."""
    x = unit(x); z = np.asarray(z, float); z = unit(z - (z @ x) * x); return np.stack([x, np.cross(z, x), z], 1)
def frame_z(z, x): z = unit(z); x = np.asarray(x, float); x = unit(x - (x @ z) * z); return np.stack([x, np.cross(z, x), z], 1)
class Path:
    """A walk along points (x, y, z) at even speed. foot(x, y, z) may give the height feet stand on (stairs)."""
    def __init__(s, P, foot=None): s.foot = foot; s.set(P)
    def set(s, P): s.P = np.array(P, float); s.P = s.P if s.P.shape[1] == 3 else np.c_[s.P, np.zeros(len(s.P))]; d = np.linalg.norm(np.diff(s.P[:, :2], axis=0), axis=1); s.L = np.r_[0, np.cumsum(d)]
    def at(s, q):
        f = lambda v: np.array([np.interp(v, s.L, s.P[:, c]) for c in range(3)]); lo, hi = max(q - .25, -1e3), q + .25
        def g(v):      # carry on straight past the ends
            if v < 0: d = s.P[1] - s.P[0]; return s.P[0] + d * (v / s.L[1])
            if v > s.L[-1]: d = s.P[-1] - s.P[-2]; return s.P[-1] + d * ((v - s.L[-1]) / (s.L[-1] - s.L[-2]))
            return f(v)
        a, b = g(lo), g(hi); return (*g(q), math.atan2(b[1] - a[1], b[0] - a[0]))
def arm_swing(f, sd, a, bend=.35, out=.0):
    """Hand place for an arm hanging from the shoulder and swung forward by angle a (radians)."""
    H = f.H; L = .172 * H; sh = np.array([0, sd * f.sho, f.hipz + .80 * .335 * H]); u = np.array([S1(a), sd * (.10 + out), -C1(a)]); e = sh + L * unit(u); b = a + bend; return e + .150 * H * unit([S1(b), sd * (.02 - .1 * bend), -C1(b)])
def walk(f, t, path, v=1.05, s0=0.0, step=.325, swing=.42, lift=.055, stance=.62, lean=4, toe=8, wide=.045, run=False, bob=1.0):
    """One moment of a walk with planted feet. Returns (pose, root)."""
    H = f.H; s = s0 + v * t; l2 = 2 * step * H; root = path.at(s); cy, sy = C1(root[3]), S1(root[3]); pl = s / l2; P = {}
    z0 = f.ankle + f.sole; ball, heel = np.array([.105 * f.k, 0, -z0]), np.array([-.050 * f.k, 0, -z0])
    for n, sd, ph in (('l', 1, 0.0), ('r', -1, .5)):
        c = pl + ph; k = math.floor(c); g = c - k
        def planted(kk, pitch):
            q = l2 * (kk - ph + stance / 2) - (.032 * H if not run else .0); x, y, z, yw = path.at(q); z = path.foot(x, y, z) if path.foot else z; w = sd * wide * H; o = np.array([x - S1(yw) * w, y + C1(yw) * w, z + z0]); yy = yw + math.radians(sd * toe); piv = ball if pitch > 0 else heel; R = rot((math.degrees(yy), pitch, 0)); R0 = rot((math.degrees(yy), 0, 0)); return o + R0 @ piv - R @ piv, yy
        push, land = (34, -13) if not run else (52, -4)
        if g < stance: pitch = land * (1 - ss(0, .10, g)) + push * float(ss(stance - .24, stance, g)) ** 1.3; a, yy = planted(k, pitch)
        else: e = (g - stance) / (1 - stance); pitch = push + (land - push) * float(ss(.05, .80, e)); a0, y0 = planted(k, push); a1, y1 = planted(k + 1, land); q = e * e * (3 - 2 * e) * .55 + e * .45; a = a0 + (a1 - a0) * q; a[2] += lift * H * S1(math.pi * e ** .85); d = (y1 - y0 + math.pi) % (2 * math.pi) - math.pi; yy = y0 + d * q
        d = a - np.array(root[:3]); P[n + 'a'] = np.array([d[0] * cy + d[1] * sy, -d[0] * sy + d[1] * cy, d[2]]); P[n + 'f'] = (math.degrees(yy - root[3]), pitch); P[n + 'kn'] = (1, sd * .10, .1)
    w = 2 * math.pi; mid = stance / 2; up = C1(2 * w * (pl - mid)); 
    if run: up = C1(2 * w * (pl - (stance + .5) / 2))
    P['hip'] = np.array([.004 * H * S1(2 * w * pl), .011 * H * C1(w * (pl - mid)), f.hipz - (.0105 if not run else .030) * H + (.0085 if not run else .020) * bob * H * up]); ty = 5.0 * C1(w * (pl - .03)); P['prot'] = (-ty, lean * .6, 2.0 * C1(w * (pl - mid))); P['crot'] = (ty * .9, lean, -1.2 * C1(w * (pl - mid))); P['hrot'] = (0, 3, 0)
    for n, sd in (('l', 1), ('r', -1)): a = -swing * C1(w * (pl - .04)) * sd * .5 + .05; P[n + 'h'] = arm_swing(f, sd, a, .22 + .30 * max(a, 0) if not run else 1.35 + .3 * a); P[n + 'el'] = (-1, sd * .30, -.15)
    P['breath'] = S1(t * 1.6 + f.seed); P['pl'] = pl; P['s'] = s; return P, root
def stand(f, t, sway=1.0):
    """Quiet standing with the weight on one leg, breathing."""
    sd = 1 if f.seed % 2 else -1; w = wob(t * .5, f.seed) * sway; H = f.H; z = f.ankle + f.sole
    return dict(hip=np.array([.004 * w, sd * .020 * H + .006 * w, f.hipz - .012 * H]), prot=(3 * w, 2, sd * 2.4), crot=(-2 * w, 3 + w, -sd * 1.8 + .6 * w), hrot=(14 * wob(t * .55, f.seed + 5), 5 + 3 * wob(t * .7, f.seed + 9), 2 * w), la=np.array([.02 * H * (sd < 0), .058 * H, z]), ra=np.array([.02 * H * (sd > 0), -.058 * H, z]), lf=(12, 0), rf=(-12, 0), breath=S1(t * 1.5 + f.seed))
def look(P, yaw, pitch=5, roll=0): P['hrot'] = (yaw, pitch, roll); return P
def seiza(f, t, lean=4):
    """Sitting on the heels."""
    H = f.H; w = wob(t * .6, f.seed); y = .050 * H; return dict(hip=np.array([0, .003 * w, .098 * H]), prot=(0, -2, 0), crot=(3 * w, lean + w, w), hrot=(10 * wob(t * .6, f.seed + 3), lean + 4, 0), la=np.array([-.020 * H, y * .7, .030 * H]), ra=np.array([-.020 * H, -y * .7, .030 * H]), lkn=(1, .16, .30), rkn=(1, -.16, .30), lf=(0, 168), rf=(0, 168), lh=np.array([.125 * H, .050 * H, .142 * H]), rh=np.array([.125 * H, -.050 * H, .142 * H]), lhd=(1, -.35, -.25), rhd=(1, .35, -.25), lhn=(.1, 0, -1), rhn=(.1, 0, -1), breath=S1(t * 1.5 + f.seed))
def agura(f, t, lean=9):
    """Cross-legged."""
    H = f.H; w = wob(t * .6, f.seed); return dict(hip=np.array([0, .004 * w, .075 * H]), prot=(0, -8, 0), crot=(4 * w, lean + 2 * w, 1.5 * w), hrot=(12 * wob(t * .6, f.seed + 3), lean, 0), la=np.array([.135 * H, -.045 * H, .036 * H]), ra=np.array([.100 * H, .060 * H, .034 * H]), lkn=(.25, 1, .12), rkn=(.25, -1, .12), lf=(-70, 0, -40), rf=(70, 0, 40), lh=np.array([.150 * H, .125 * H, .150 * H]), rh=np.array([.150 * H, -.125 * H, .150 * H]), lhd=(1, .1, -.4), rhd=(1, -.1, -.4), lhn=(.2, 0, -1), rhn=(.2, 0, -1), lel=(-.3, 1, -.4), rel=(-.3, -1, -.4), breath=S1(t * 1.4 + f.seed))
def seat(f, t, h=.42, lean=7, feet=.0, x=.215):
    """On a bench or boat thwart of height h; feet at height 'feet'."""
    H = f.H; w = wob(t * .6, f.seed); z = f.ankle + f.sole + feet; return dict(hip=np.array([0, .003 * w, h + .052 * H]), prot=(0, -5, 0), crot=(4 * w, lean + w, w), hrot=(12 * wob(t * .5, f.seed + 3), lean, 0), la=np.array([x * H, .060 * H, z]), ra=np.array([(x + .02) * H, -.066 * H, z]), lf=(8, 0), rf=(-8, 0), lkn=(1, .10, .8), rkn=(1, -.10, .8), lh=np.array([.170 * H, .060 * H, h + .125 * H]), rh=np.array([.170 * H, -.060 * H, h + .125 * H]), lhd=(1, -.2, -.45), rhd=(1, .2, -.45), lhn=(0, 0, -1), rhn=(0, 0, -1), breath=S1(t * 1.4 + f.seed))
def crouch(f, t, lean=20):
    H = f.H; w = wob(t * .7, f.seed); z = f.ankle + f.sole; return dict(hip=np.array([-.075 * H, .003 * w, .175 * H]), prot=(0, 8, 0), crot=(3 * w, lean, 0), hrot=(8 * w, lean + 6, 0), la=np.array([-.005 * H, .060 * H, z + .015 * H]), ra=np.array([.015 * H, -.060 * H, z]), lf=(10, 14), rf=(-10, 8), lkn=(1, .25, .7), rkn=(1, -.25, .7), lh=np.array([.21 * H, .05 * H, .27 * H]), rh=np.array([.21 * H, -.05 * H, .27 * H]), breath=S1(t * 1.6 + f.seed))
def bend(f, t, deg=62, knees=.06):
    """Bent over at the hips with feet apart, as when planting rice."""
    H = f.H; z = f.ankle + f.sole; w = wob(t, f.seed); return dict(hip=np.array([-.075 * H, 0, f.hipz - knees * H]), prot=(0, deg * .62, 0), crot=(3 * w, deg, 0), hrot=(4 * w, deg * .80, 0), la=np.array([.03 * H, .085 * H, z]), ra=np.array([-.03 * H, -.085 * H, z]), lf=(10, 0), rf=(-10, 0))
def feet_at(f, P, hf=(.09, -.05), wide=.075): H = f.H; z = f.ankle + f.sole; P['la'], P['ra'] = np.array([hf[0] * H, wide * H, z]), np.array([hf[1] * H, -wide * H, z]); return P
def grip(P, n, G, A, hint, k=1.0):
    """Close a hand (n = 'l' or 'r') round a stick at point G with direction A (thumb side); the fingers point roughly along hint."""
    A = unit(A); h = np.asarray(hint, float); hd = unit(h - (h @ A) * A); hn = np.cross(hd, A) if n == 'l' else np.cross(A, hd); P[n + 'hd'], P[n + 'hn'] = hd, hn; P[n + 'h'] = np.asarray(G, float) - .072 * k * hd - .026 * k * hn; return P
def palm(P, n, G, hd, hn, k=1.0): hd, hn = unit(hd), unit(hn); P[n + 'hd'], P[n + 'hn'] = hd, hn; P[n + 'h'] = np.asarray(G, float) - .070 * k * hd - .022 * k * hn; return P
def ease(a, b, x): return float(ss(a, b, x))
def pulse(t, a, b, up=.25): return float(ss(a, a + up, t) * (1 - ss(b - up, b, t)))
