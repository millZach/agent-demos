"""How the moth moves. numpy only, every function takes a second and nothing else.

Body: a few targets with corners rounded off (steps), then a weight on a spring follows them (track). That gives late starts, a small overshoot and a settling
without hand-drawn curves. All tracks are worked out once for the whole stretch 6 s .. 21 s, 480 values a second, then only read.
Feet: a list of places where a foot stands and the times it is under way. While it stands it does not move at all in the frame of what it stands on (room, key, lid).
"""
import functools
import os

import numpy as np

from common import film, post

T0, T1, HZ = 6.0, 21.0, 480
TT = np.arange(int((T1 - T0) * HZ) + 1) / HZ + T0
CLICK, SHUT = film.CLICK["moth"], film.LID["moth"]


def ease(t, a, b):
    x = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1)
    r = x * x * x * (x * (6 * x - 15) + 10)
    return float(r) if np.ndim(r) == 0 else r


def glide(x, a=.30, b=.42):
    """0..1 over 0..1 with a soft start (a) and a soft end (b), even speed between: calmer than ease"""
    x = min(max(float(x), 0.), 1.)
    S = lambda u: u ** 3 - .5 * u ** 4                       # integral of the smooth step
    y = S(min(x / a, 1.)) * a + max(min(x, 1 - b) - a, 0.) + (.5 - S(min((1 - x) / b, 1.))) * b
    return y / (1 - .5 * a - .5 * b)


_EX = np.linspace(0, 1, 4001)
_EK = ease(_EX, 0, 1)


def bump(t, a, b, c):
    """0 at a, 1 at b, 0 at c, smooth"""
    return ease(t, a, b) * (1 - ease(t, b, c))


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def lerp(a, b, k):
    return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


def wander(t, seed, f=.35):
    """slow drift -1..1 without a visible loop: waves whose lengths never meet"""
    r = np.random.default_rng(seed)
    w = f * np.array([1., 1.618, 2.718, .577]) * r.uniform(.85, 1.15, 4)
    p = r.uniform(0, 6.2832, 4)
    a = np.array([.45, .28, .14, .30])
    return sum(a_ * np.sin(6.2832 * w_ * np.asarray(t, float) + p_) for a_, w_, p_ in zip(a, w, p))


class Track:
    def __init__(self, v):
        self.v = np.asarray(v, float)

    def __call__(self, t):
        """cubic between the values: speed and acceleration stay smooth"""
        x = np.clip((np.asarray(t, float) - T0) * HZ, 1, len(self.v) - 3)
        i = np.floor(x).astype(int)
        u = x - i
        u = u.reshape(u.shape + (1,) * (self.v.ndim - 1)) if self.v.ndim > 1 else u
        a, b, c, d = self.v[i - 1], self.v[i], self.v[i + 1], self.v[i + 2]
        return b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))


def steps(*k):
    """target: (a, b, value): between second a and b it goes over to the value"""
    v = None
    for a, b, x in k:
        x = np.asarray(x, float)
        if v is None:
            v = np.broadcast_to(x, TT.shape + x.shape).copy()
        else:
            e = ease(TT, a, b).reshape(TT.shape + (1,) * x.ndim)
            v = v + (x - v) * e
    return v


def spring(u, f, z):
    """a weight hangs on the target with a spring of f beats a second, z = how much it is damped (1: no overshoot)"""
    w = 6.2832 * f
    x, v = np.array(u[0], float), np.zeros_like(u[0])
    out = np.empty_like(u)
    n = 2
    h = 1 / HZ / n
    for i in range(len(u)):
        for _ in range(n):
            v = v + h * (w * w * (u[i] - x) - 2 * z * w * v)
            x = x + h * v
        out[i] = x
    return out


def soften(v, sec):
    n = int(sec * HZ) | 1
    k = np.hanning(n + 2)[1:-1]
    k /= k.sum()
    p = np.pad(v, [(n // 2, n // 2)] + [(0, 0)] * (v.ndim - 1), mode="edge")
    return np.apply_along_axis(lambda a: np.convolve(a, k, "valid"), 0, p)


STILL = os.environ.get("MOTH_POSE") == "approved"           # only for the two stills: legs at 12.3 where they were when Zach said yes (left front leg still on the keys), nothing moves at 14.2
LIVE = not STILL and os.environ.get("MOTH_LIVE", "1") != "0"    # since 12-30: hind legs that carry her, hidden stool, light on these legs, hind wings that close in one go, stiff piece of the left front foot, foot clear of the lid. MOTH_LIVE=0 is the way back to the clip move3c that Zach said yes to


# run.py searches the text of our files for names like these and writes their values into the recipe of a folder:
# environ.get("MOTH_STANCE" environ.get("MOTH_HINDTHICK" environ.get("MOTH_TUCKAT" environ.get("MOTH_FANWAY" environ.get("MOTH_STIFFFOOT" environ.get("MOTH_STOOL" environ.get("MOTH_LEGLIGHT" environ.get("MOTH_FLATFOOT" environ.get("MOTH_LEGLAMP" environ.get("MOTH_SOFTSHUTTER"


def switch(name, new, old=None):
    """a value that the environment may set; without it the new one, or the old one with MOTH_LIVE=0"""
    v = os.environ.get(name, new if LIVE else old)
    return v or None

# ------------------------------------------------------------ the two approved stills: at these seconds the pose is exactly the one of the picture
DESK, WINGS = 12.3, 14.2
WIDTH = {DESK: .26, WINGS: .34}                           # so far around the second the curve is bent towards it


def _near(t, at):
    x = np.clip((np.asarray(t, float) - at) / WIDTH[at], -1, 1)
    return (1 - x * x) ** 4


def pin(v, **at):
    """bends a curve so that it goes exactly through the approved value: desk= at 12.3, wings= at 14.2"""
    for k, x in at.items():
        if k == "desk" and not STILL:                          # in the film the lid is half shut at 12.3, nothing has to be bent there
            continue
        t0 = dict(desk=DESK, wings=WINGS)[k]
        x = np.asarray(x, float)
        off = x - Track(v)(t0)
        v = v + _near(TT, t0).reshape(TT.shape + (1,) * x.ndim) * off
    return v


def free(t):
    """0 at the approved seconds, 1 elsewhere: for everything small that only makes it alive. In the film it does not stand still at 14.2: it looked like a pinned specimen there"""
    return float((1 - _near(t, DESK)) * (1 - _near(t, WINGS))) if STILL else 1.


def peak(t):
    """0..1..0 the stretch itself, while the wings stand open"""
    return 0. if STILL else bump(t, 13.70, 14.10, 14.62)


def strain(t):
    """how much the muscles quiver at the peak of the stretch"""
    return 0. if STILL else float(ease(t, 13.78, 14.02) * (1 - ease(t, 14.20, 14.58)))


def heave(t):
    """two visible breaths with open wings, -1..1"""
    return 0. if STILL else float(np.sin(6.2832 * (t - 13.74) / .64) * bump(t, 13.60, 14.02, 14.95))


# ------------------------------------------------------------ the lid
HL = .1475                                                # height of the lid from the hinge line to the middle of its upper edge
HOOK, PULL = (12.25, 12.33) if STILL else (12.05, 12.08)   # the claws lie on the upper edge of the lid, from the second time on they pull (the two stills keep the older times: there the lid is still open at 12.3)
CUP = np.array([-.470, -.010])                            # the tea stands to the left of the dolls, nothing comes near it


def _lid():
    x = np.clip((TT - PULL) / (SHUT - .003 - PULL), 0, 1)
    v = (x ** .8 * (1.10 - x) ** .75 if STILL else x ** .75 * (1.03 - x) ** .80) * (x < 1)      # the leg draws it down all the way: starts slowly, fastest in the middle, laid down softly
    p = soften(np.minimum(np.cumsum(v) / v.sum(), 1.), .026)
    s = TT - (SHUT + .012)
    p = p - .0075 * np.where(s > 0, np.exp(-np.maximum(s, 0) / .035) * np.sin(np.clip(s / .075, 0, 1) * np.pi) ** 2, 0)     # one tiny bounce on the keys
    p = p - .0048 * (ease(TT, HOOK - .015, HOOK + .015) - ease(TT, PULL - .01, PULL + .05))                                                # the foot lands: the lid gives half a degree to the back
    return Track(p)


lid = _lid()
RISE = .0185
_C, _U, _V, _N, _ = post.frame("moth")
HINGE = _C - _V * HL - _N * .004


def rotx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def lid_frame(t):
    """4x4: from the open lid (as it is built) to where it is now"""
    p = float(lid(t))
    M = np.eye(4)
    R = rotx(np.radians(108 * p))
    M[:3, :3] = R
    M[:3, 3] = HINGE + (0, 0, RISE * max(p, 0)) - R @ HINGE
    return M


def on_lid(t, u, v, n):
    P = _C + _U * u + _V * v + _N * n
    M = lid_frame(t)
    return M[:3, :3] @ P + M[:3, 3]


def lid_dir(t, u, v, n):
    return lid_frame(t)[:3, :3] @ (_U * u + _V * v + _N * n)


def knock(t, t0, f, tau=.10):
    """something light that was pushed at t0: swings f times a second and comes to rest. Starts from nothing, not with a jerk"""
    s = max(float(t) - t0, 0.)
    return np.exp(-s / tau) * np.sin(6.2832 * f * s) * (1 - np.exp(-s / .02))


# ------------------------------------------------------------ keys and pad
Y1 = HINGE[1] - .008
TOP = .8205                                               # upper side of the keys
PAD = .8164
BASE = .8155
PITCH = .0268


def key(r, c):
    """middle of a key's upper side. r = row from the hinge, c = column"""
    return np.array([(c - 7) * PITCH + (r % 2 - .5) * .006, Y1 - .026 - r * .0262, TOP])


# which foot presses which key: the last word of the caption, nine letters
TYPED = film.EDGE["moth"] + post.KEYS
TAPS = [("fl", (1, 3)), ("fr", (0, 8)), ("fl", (2, 2)), ("fl", (1, 1)), ("fr", (1, 9)), ("fl", (2, 3)), ("fr", (0, 7)), ("fr", (1, 7)), ("fl", (2, 1))]
DOWN = .0022                                              # how far a key goes down


def press(t, k):
    """0..1 how far the key of letter k is down"""
    a = TYPED[k]
    return ease(t, a - .012, a + .016) * (1 - ease(t, a + .055, a + .11))


def click(t):
    return ease(t, CLICK - .012, CLICK + .014) * (1 - ease(t, CLICK + .10, CLICK + .16))


# ------------------------------------------------------------ body
def _body():
    st = steps((0, 0, 0.), (12.76, 12.90, -.050), (12.90, 13.76, 1.), (14.93, 15.80, .12), (15.9, 16.4, .07), (16.46, 16.86, .135), (16.90, 17.34, .035))
    st = spring(st, 2.1, .72)
    st = st - .012 * ease(TT, 14.3, 14.6) * (1 - ease(TT, 14.7, 15.0))               # after the stretch it sinks back a little
    lean = spring(steps((0, 0, .165), (11.55, 11.95, .172), (12.0, 12.30, .163), (12.38, 12.72, .150), (12.80, 13.56, -.085), (14.98, 15.9, .120)), 1.9, .75)
    yaw = spring(steps((0, 0, 4.), *(((11.95, 12.25, 4.6), (12.36, 12.72, 1.5)) if STILL else ((11.62, 12.02, 4.6), (12.12, 12.70, 1.5))), (12.84, 13.62, -12.5), (15.0, 15.9, 1.), (16.12, 16.72, 5.2)), 1.9, .75)
    # forwards and back: leans away after the click to look at what it has done, comes back to the lid, leans into it, pulls with its whole weight
    fwd = spring(steps((0, 0, 0.), (10.98, 11.22, .016), (11.32, 11.72, -.034), *(((11.80, 12.14, .004), (12.26, 12.44, .034), (12.44, 12.72, -.034)) if STILL else ((11.60, 12.02, .030), (12.10, 12.70, -.034))), (12.76, 12.92, .018), (12.92, 13.6, 0.), (15.0, 15.8, .02)), 2.6, .78)
    st, lean, yaw, fwd = pin(st, desk=0., wings=1.), pin(lean, desk=.165, wings=-.085), pin(yaw, desk=4., wings=-12.5), pin(fwd, desk=0., wings=0.)
    return dict(st=Track(st), lean=Track(lean), yaw=Track(yaw), fwd=Track(fwd))


BODY = _body()


def st(t, late=0.):
    return BODY["st"](np.asarray(t, float) - late) + .008 * heave(float(t)) + .016 * peak(float(t))


def _breath():
    """pumping of the hind body: about 1.1 s, never twice the same; a deep one for the stretch, held while the wings stand open, let out when they fold"""
    f = .92 + .14 * wander(TT, 5, .21)
    ph = np.cumsum(f) / HZ
    b = .5 - .5 * np.cos(6.2832 * ph)
    deep = spring(steps((0, 0, 0.), (12.9, 13.9, 1.5), (14.2, 14.9, 1.25), (14.95, 15.8, -.2), (15.9, 16.4, 0.), (16.46, 16.86, 1.2), (16.90, 17.34, -.1)), 2., .9)
    calm = 1 - .72 * bump(TT, 13.0, 13.9, 15.2)
    return Track(b * calm + deep)


_BR = _breath()


def breath(t):
    return _BR(t) + 1.7 * heave(t)


# ------------------------------------------------------------ head
def _head():
    """gaze: a place in the room. Follows the point of light, then the clip, then the foot at the lid, then down with it"""
    S = lambda u, v: _C + _U * u + _V * v
    P = np.array([post.pointer("moth", min(max(t - .035, 8.63), 12.99)) for t in TT[::8]])
    P = np.stack([np.interp(TT, TT[::8], P[:, k]) for k in (0, 1)], 1)
    G = _C + P[:, :1] * _U + P[:, 1:] * _V
    rest = np.array([.0124, .0549, 1.0354])                                       # where it looks in the still at 12.3
    G = rest + (G - S(.048, .0216)) * np.array([.95, .95, .95]) + np.array([-.03, 0, -.01])
    k = lambda a, b: ease(TT, a, b)[:, None]
    G = G + (S(-.02, .045) - G) * k(11.44, 11.76)                               # looks at the clip and its caption
    G = G + (rest - G) * (k(11.90, 12.18) if STILL else k(11.62, 11.98))                                        # at the upper edge of the lid, where the foot will take hold
    E = on_lid(12.8, -.10, -.069, 0)
    G = G + (E - G) * (k(12.40, 13.02) if STILL else k(12.16, 12.92))                                           # follows the lid down, slowly and only to the middle of it, so that head and feelers stay well in front of the chest
    G = G + (np.array([*CUP, .885]) - G) * k(16.10, 16.52)                # after the work: over to the cup
    return Track(pin(spring(G, 3.2, .75), desk=rest))


gaze = _head()
_up = pin(spring(steps((0, 0, 0.), (12.92, 13.62, 1.)), 2.3, .62), desk=0., wings=1.) * (1 - spring(steps((0, 0, 0.), (15.04, 16.10, 1.)), 2.3, .80))
_up = Track(_up)                                                             # 0 looks at gaze, 1 looks up and ahead as in the stretch. It comes down slowly, together with the feelers
_roll = Track(spring(steps((0, 0, 0.), (11.40, 11.62, 7.), (11.95, 12.2, 0.), (12.4, 12.8, 2.), (12.9, 13.5, -2.), (13.8, 14.15, 0.), (14.3, 14.7, 2.5), (15.1, 15.7, 0.)), 2.6, .6))
_nod = Track(spring(steps((0, 0, 0.), (11.19, 11.25, .010), (11.27, 11.38, 0.), (12.68, 12.755, .010), (12.80, 12.92, 0.)), 5.0, .55))


def head_up(t):
    return float(_up(t))


def head_roll(t):
    return float(_roll(t)) * free(t) + 1.6 * wander(t, 31, .3) * free(t)


def head_nod(t):
    return float(_nod(t)) * free(t)


# ------------------------------------------------------------ feelers: 1 hangs forward as at work, 0 stands spread as in the stretch
_droop = {s: Track(pin(spring(steps((0, 0, 1.), (11.27 + d, 11.42 + d, .72), (11.62, 12.0, 1.0), (12.45, 13.0, 1.06), (13.0 + d, 13.62 + d, 0.), (15.06 + d, 16.12 + d, .95), (16.24 + 3 * d, 16.52 + 3 * d, .56 if s < 0 else .74), (16.66 + 2 * d, 17.02 + 2 * d, 1.03)), 2.6, .42), desk=1., wings=0.)) for s, d in ((-1, .0), (1, .035))}


def droop(s, t):
    return _droop[s](t)


def tremble(t):
    """how much everything trembles: the shiver before the wings open and the end of the stretch"""
    return ease(t, 13.45, 13.85) * (1 - ease(t, 14.15, 14.75))


def shiver(t):
    """envelope of the shiver: starts weak, .3 s, and is swallowed by the opening"""
    return ease(t, 12.79, 13.04) ** 1.3 * (1 - ease(t, 13.05, 13.17))


BEAT = 20.


# ------------------------------------------------------------ wings
def _wings():
    r = {}
    for w, d in (("F", 0.), ("H", .10)):
        for s, e in ((1, .014), (-1, 0.)):
            a = d + e
            c = e if w == "F" else .034 * (s < 0)               # closing: the right hind wing first, the left one lies down on it
            u = steps((0, 0, 0.), (12.955 + a, 13.10 + a, -.012), (12.99 + a, 13.80 + a * .6, 1.040), (13.86, 14.16, 1.0), (14.24, 14.6, .985), (14.95 - d + c, 15.60 - d * 1.6 + c, 0.), (15.98 + 5 * e + d * .3, 16.14 + 5 * e + d * .3, .085 if w == "F" else .050), (16.17 + 5 * e - d * .2, 16.46 + 5 * e - d * .2, -.015 if w == "F" else 0.))      # and further in than before: the front wings close over the hind ones, left over right
            v = spring(u, 2.7, .80)
            r[w, s] = pin(v, desk=0., wings=1.)
    return r


_WV = _wings()
OPEN = {k: Track(v) for k, v in _WV.items()}


def op(w, s, t):
    a = .0075 if w == "F" else .0045
    hold = ease(t, 14.1, 14.5) * (1 - ease(t, 14.8, 15.0))
    more = (.046 if w == "F" else .030) * peak(t) - (.022 if w == "F" else .012) * (0. if STILL else ease(t, 14.30 + .05 * s, 14.72 + .05 * s) * (1 - ease(t, 14.86, 15.1)))      # further back at the peak, then they sink, the left one first
    return float(OPEN[w, s](t)) + more + a * shiver(t) * np.sin(6.2832 * BEAT * t + (0 if w == "F" else .9)) + free(t) * (.0035 * hold * np.sin(6.2832 * .72 * (t - 14.1) + .3 * s) + .0009 * tremble(t) * np.sin(6.2832 * 11.3 * t + s))


def roof(w, op):
    """degrees a folded wing stands off the back like a roof, so that it lies on the hind body and not in it"""
    return 15.8 * (1 - ease(op, .74, 1.)) if w == "H" else 11.6 * (1 - ease(op, .62, 1.))


def lift(w, s, t):
    """degrees the wing turns about its own leading edge. The front wing leaves the back before it swings out, the hind one comes up less"""
    o = float(OPEN[w, s](t))
    return roof(w, o) + (5.0 * bump(t, 12.96, 13.18, 13.62) if w == "F" else 3.9 * bump(t, 12.78, 13.10, 14.20) + 2.6 * bump(t, 13.30, 13.68, 14.25)) + ((4.0 if w == "F" else 3.0) * bump(t, 14.72 if w == "H" else 14.95, 15.30 if w == "F" else 15.06, 15.85)) + (2.4 if w == "F" else 1.0) * bump(t, 16.48, 16.90, 17.42)     # last: they ride on the deep breath


# ------------------------------------------------------------ feet
UP = np.array([0, 0, 1.])


class Foot:
    """toe = root of the claws, via = two places the foot passes before (p1 far, p2 near), D = direction from p1 to the end of the shin, grab = where the claws curve to, pole = where the knee points"""
    def __init__(self, toe, via, D, grab, pole):
        self.toe, self.via, self.D, self.grab, self.pole = np.asarray(toe, float), np.asarray(via, float), unit(D), unit(grab), unit(pole)

    def mix(self, o, k):
        return Foot(lerp(self.toe, o.toe, k), lerp(self.toe + (self.via - self.toe), o.via, k), unit(lerp(self.D, o.D, k)), unit(lerp(self.grab, o.grab, k)), unit(lerp(self.pole, o.pole, k)))

    def move(self, d):
        return Foot(self.toe + d, self.via + d, self.D, self.grab, self.pole)


def flat(p, back, D, pole, h=.0083):
    """foot that stands on a level place p: the last links lie, the claws just touch. back = direction from the toe towards the heel (level)"""
    p = np.asarray(p, float)
    b = unit(np.array([back[0], back[1], 0.]))
    toe = p + UP * h
    return Foot(toe, [toe + b * .044 + UP * .0005, toe + b * .020 - UP * .0016], D, -UP, pole)


POLE = dict(fl=(-.35, -.30, .95), fr=(.70, -.10, .85), ml=(-1.0, -.05, .42), mr=(.42, .62, .45))
BACK = dict(fl=(.42, -.88), fr=(.38, -.90), mr=(.60, -.80), ml=(.2, -1.))
DIR = dict(fl=(.36, -.66, .62), fr=(.40, -.66, .60), mr=(.52, -.70, .36), ml=(.35, -.75, .50))


def on_key(leg, k):
    """standing on key k = (row, column)"""
    j = [i for i, (l, q) in enumerate(TAPS) if l == leg and q == k]

    def f(t):
        d = sum(press(t, i) for i in j) * DOWN
        return flat(key(*k) - UP * d + (0, .002, 0), BACK[leg], DIR[leg], POLE[leg])
    return f


def on_pad(t):
    """the foot on the pad goes where the light goes"""
    p = post.pointer("moth", float(np.clip(t, 8.63, 12.99)))
    q = np.array([-.058, -.262, PAD]) + np.array([(p[0] - .123) * .34, (p[1] + .107) * .34, -.0009 * click(t)])
    up = .0105 * bump(t, 11.105, 11.195, 11.243)                                # lifts and comes down for the click
    f = flat(q, BACK["mr"], DIR["mr"], POLE["mr"])
    return Foot(f.toe + UP * up, f.via + UP * np.array([[up * .35], [up * .8]]), f.D, f.grab, f.pole)


def at_rim(x, leg, D=(0, -.72, .70), z=BASE, y=-.359, pole=None):
    """claws over the front edge of the laptop or the desk"""
    toe = np.array([x, y, z + .0083])
    return lambda t: Foot(toe, [toe + (D[0] * .04, -.034, .010), toe + (D[0] * .02, -.017, .0015)], D, -UP, pole or POLE[leg])


def beside(x, y, D, pole, leg):
    """on the desk, to the right of the laptop"""
    p = np.array([x, y, .8003])
    return lambda t: flat(p, (D[0], D[1]), D, pole)


def at_lid(t):
    """hooked over the upper edge of the lid: the claws do not move in the frame of the lid. Open, the foot bends around the edge from the front, shut, it lies on the lid from above"""
    u = -.118
    E = lambda n, v: on_lid(t, u, v, n)
    q = float(np.clip(lid(t), 0, 1))
    k = ease(q, .02, .62)
    p1 = lerp(E(.0035, .1545), on_lid(t, u - .012, .1640, -.0190), k)
    p2 = lerp(E(-.0135, .1505), on_lid(t, u - .005, .1485, -.0168), k)
    D = unit(lerp((.20, -.90, .38), (-.06, .16, .95), ease(q, 0, .9)))
    return Foot(E(-.0187 + (0. if STILL else .0007 * (1 - ease(q, .02, .30))), .1310), [p1, p2], D, lid_dir(t, 0, -.10, 1.), (-.72, -.40, .62))


def on_back(u, v, leg):
    """standing on the shut lid"""
    def f(t):
        return flat(on_lid(t, u, v, -.0105), BACK[leg], DIR[leg], POLE[leg])
    return f


def tucked(t):
    """after the lid the left front leg hangs folded in front of the chest for a moment, before it stretches out with the wings"""
    toe = np.array(TUCK)
    b = unit((.30, -.55, .55))
    return Foot(toe, [toe + b * .042 + UP * .003, toe + b * .020 + UP * .001], (.30, -.70, .55), (.1, .3, -1.), (-.70, .10, .60))


TUCK = [float(x) for x in switch("MOTH_TUCKAT", "-.28 -.255 1.01", "-.215 -.255 .930").split()]      # folded higher than before, so that the claws do not lie on the edge of the shut lid in the picture


def aloft(leg):
    """stretched out in the air like an arm"""
    s = -1 if leg == "fl" else 1

    def f(t):
        a = np.array([.021 * wander(t, 40 + s, .5), .012 * wander(t, 50 + s, .5), .016 * wander(t, 60 + s, .5)]) * .5
        a = a + .0022 * tremble(t) * np.array([np.sin(71 * t + s), np.cos(64 * t), np.sin(77 * t + 2 * s)])
        k = ease(t, 13.5, 14.0) * (1 - ease(t, 14.3, 14.9))                       # the last bit of the stretch: reaches a little further, then lets go
        toe = np.array([.31 * s, -.215, 1.215]) + a + np.array([.012 * s, .012, .020]) * k + (0, 0, -.03 * ease(t, 14.4, 15.0))
        b = unit((-.55 * s, -.80, -.35))
        return Foot(toe, [toe + b * .042 + UP * .006, toe + b * .020 + UP * .003], (-.35 * s, -.72, -.45), (-.2 * s, .5, -1.), (.62 * s, .15, .75))
    return f


# leg -> list of (lands, leaves, where, height of the way there, lean of the way in time: <1 leaves fast and arrives slowly)
def _plan():
    P = {k: [] for k in ("fl", "fr", "ml", "mr")}
    for leg in ("fl", "fr"):
        mine = [(TYPED[i], q) for i, (l, q) in enumerate(TAPS) if l == leg]
        for j, (a, q) in enumerate(mine):
            b = mine[j + 1][0] if j + 1 < len(mine) else None
            P[leg].append([a - .012 if j else -1e9, None if b is None else max(a + .10, b - .17), on_key(leg, q), .022])
    P["fl"][-1][1] = 11.92 if STILL else 11.54
    P["fl"] += [[HOOK, 12.86 if STILL else 12.96, at_lid, .0]] + ([] if STILL else [[13.36, 13.46, tucked, .0]]) + [[13.72, 14.98, aloft("fl"), .0], [15.86, 1e9, on_back(-.11, .02, "fl"), .03]]
    P["fr"][-1][1] = 11.60 if STILL else 11.44
    P["fr"] += [[11.92 if STILL else 12.00, 12.80, beside(.340, -.185, (-.62, -.52, .60), (.80, .35, .55), "fr"), .080 if STILL else .075], [13.74, 15.03, aloft("fr"), .0], [15.96, 1e9, beside(.330, -.170, (-.62, -.52, .60), (.80, .35, .55), "fr"), .04]]
    P["mr"] += [[-1e9, 12.31 if STILL else 12.12, on_pad, 0], [12.60 if STILL else 12.52, 13.04, beside(.400, -.200, (.50, -.62, .55), (1.0, -.05, .60), "mr"), .040], [13.33, 1e9, beside(.345, -.275, (.12, -.62, .70), (1.0, -.05, .60), "mr"), .045]]
    P["ml"] += [[-1e9, 12.95, beside(-.290, -.205, (-.30, -.70, .60), (-1.0, -.05, .60), "ml"), 0], [13.37, 1e9, beside(-.365, -.225, (-.50, -.62, .55), (-1.0, -.05, .60), "ml"), .040]]
    return P


PLAN = _plan()
if STILL:
    PLAN["fl"][-3][0], PLAN["fl"][-4][1] = 12.60, 12.40
    PLAN["fr"][-3][0], PLAN["fr"][-4][1] = 12.60, 12.40
    PLAN["mr"][0][1] = 12.40
    # fitted to the meshes of the approved still: thigh, shin, length of the foot, direction of the knee, direction of the foot (within 1.6 mm)
    FIT = dict(fl=(.1487, .1357, .1426, -.4283, (.3478, -.6550, .6709)), fr=(.1751, .2011, .1100, 1.0206, (.3117, -.7369, .5999)), mr=(.2335, .2399, .1229, 1.6198, (.5953, -.6363, .4906)), ml=(.2495, .2650, .1273, -.9522, (.5102, -.8423, -.1739)))


ARC = [.056 if STILL else .060, .74, .012]
PADW = [.115, .40, .30, .75]


def _heel(leg, F, t):
    """the right front foot lands last (15.96): with the heel a little higher and further back, so that it stands clear over the shin of the middle leg"""
    if leg != "fr" or t < 15.755:
        return F
    return Foot(F.toe, F.via + np.array([[0, .015, .012], [0, .0045, .003]]) * ease(t, 15.755, 15.95), F.D, F.grab, F.pole)


def foot(leg, t):
    t = float(t)
    L = PLAN[leg]
    for i, (a, b, f, h) in enumerate(L):
        if t < a:
            pa, pb, pf, _ = L[i - 1]
            A, B = pf(t), f(t)
            x = (t - pb) / (a - pb)
            if not STILL and (f is at_lid or (leg == "fr" and pf.__qualname__.startswith("on_key") and f.__qualname__.startswith("beside"))):                                       # calm: most of the way at an even speed, soft only at both ends
                x = float(np.interp(glide(x), _EK, _EX))                        # the same way through the air, only the speed along it is another one
            k = ease(x, 0, 1)
            F = A.mix(B, k)
            d = UP * h * 4 * k * (1 - k)
            if (pf, f) == (L[i - 1][2], at_lid):                                # up in front of the screen, over the edge from above, down behind it
                d = np.array([.012, -.055, .0]) * bump(x, .0, .45, .93) + UP * (.024 * bump(x, .05, .45, .95) + ARC[0] * bump(x, .35, ARC[1], 1.0)) + np.array([0, ARC[2], 0]) * bump(x, .55, .90, 1.0)
            elif pf is at_lid:
                d = np.array([.015, .030, .085]) * bump(x, .0, .28, .85)
            elif pf is on_pad:                                                  # in front of the body to the other side, the end of the shin stands over the claws
                w = bump(x, .0, .48, 1.)
                d = d + np.array([0, PADW[0], 0]) * w
                F = Foot(F.toe, F.via, F.D + np.array([PADW[1], PADW[2], PADW[3]]) * w, F.grab, F.pole + np.array([.75, -.70, .25]) * w)
            elif pf.__qualname__.startswith("beside") and leg == "fr":                          # out to the side and round the head
                d = np.array([.085, .0, .0]) * bump(x, .0, .5, 1.) + UP * .03 * bump(x, .0, .3, .9)
                F = Foot(F.toe, F.via, F.D + np.array([.55, 0, .1]) * bump(x, .0, .5, 1.), F.grab, F.pole + np.array([.7, 0, -.3]) * bump(x, 0., .45, 1.))
            elif f.__qualname__.startswith("aloft"):
                d = np.array([0, -.05, .02]) * bump(x, .0, .45, 1.)
            F = _heel(leg, F.move(d), t)
            F.air = True
            return F
        if b is None or t <= b:
            F = _heel(leg, f(t), t)
            if STILL and leg in FIT:
                F.D = np.array(FIT[leg][4])
            F.air = False
            return F
    raise ValueError((leg, t))


def _knees():
    """angle of each knee round the line from the hip to the shin's end, worked out by knees.py so that no leg passes through the body, the head, the lid or another leg"""
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "knees.npz")
    if not os.path.exists(f):
        return {}
    d = np.load(f)
    return {k: np.interp(TT, d["t"], d[k]) for k in d.files if k != "t"}


def _hold(k, v):
    """knees.py looks only at the film up to 15.75 s. After that the two right knees stay where they are, otherwise the front one swings through the middle leg while the foot lands"""
    return v + (v[int((15.77 - T0) * HZ)] - v) * ease(TT, 15.755, 15.86) if k in ("fr", "mr") else v


_KN = {k: Track(_hold(k, soften(v, .06))) for k, v in _knees().items()} if not STILL else {}


def knee(leg, t):
    if STILL:
        return FIT[leg][3] if leg in FIT else None
    return float(_KN[leg](t)) if leg in _KN else None


STANCE = switch("MOTH_STANCE", ".33 -.80")                     # "x y": the hind feet stand this far beside and behind, so that they are seen left and right of the hind body

HKNEE = {-1: -.18, 1: -.60}                               # the right knee points outwards and back, clear of the middle leg, the left one only outwards, clear of the hind wing
FLAT = [float(x) for x in (switch("MOTH_FLATFOOT", ".105 .006 .75", "") or "").split()]      # "length height rise": this much of the hind foot lies on the floor, how high its heel is, how steep the rest goes up. Empty: only the last 5 cm lie
STRONG = float(switch("MOTH_HINDTHICK", "2.1", "1.25"))    # how thick the hind legs are then


def hind(s, t, rest=False):
    """on the floor. When the body rises the heels come up"""
    k = float(np.clip(st(t), 0, 1.1))
    if STANCE:
        x, y = (float(q) for q in STANCE.split())
        toe = np.array([.02 + x * s, y, .0089])
        b = unit(np.array([-.75 * s, .45, 0.]))
        if FLAT and not rest:                                                 # more of the foot lies on the floor, so that one sees that she stands on it
            n_, h_, u_ = FLAT
            return Foot(toe, [toe + b * n_ + UP * h_, toe + b * n_ * .5 + UP * .0004], b * (1 - u_) + UP * u_, -UP, (.95 * s, HKNEE[s], .30))
        return Foot(toe, [toe + b * .050 + UP * (.001 + .012 * k), toe + b * .024 + UP * (-.001 + .002 * k)], b * .30 + UP * .92, -UP, (.95 * s, HKNEE[s], .30))
    toe = np.array([.02 + .235 * s, -.285, .0125])
    return Foot(toe, [toe + (-.012 * s, -.050, .001 + .012 * k), toe + (-.006 * s, -.024, -.001 + .002 * k)], lerp((-.18 * s, -.80, .58), (-.14 * s, -.42, .90), k), -UP, (.72 * s, .50, .5))


if __name__ == "__main__":
    np.set_printoptions(precision=3, suppress=True, linewidth=160)
    print("  t     st   lean   yaw   fwd   lid   opF   opH  drp  breath")
    for t in np.arange(10.75, 15.80, .1):
        print(f"{t:6.2f} {st(t):5.2f} {BODY['lean'](t):6.3f} {BODY['yaw'](t):6.1f} {BODY['fwd'](t):6.3f} {lid(t):5.3f} {op('F', 1, t):6.3f} {op('H', 1, t):6.3f} {droop(1, t):5.2f} {breath(t):5.2f}  up {head_up(t):5.2f} fl {foot('fl', t).toe} {'air' if foot('fl', t).air else ''}")
