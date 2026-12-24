"""When her face does what: numpy only, so that Blender (face_move.py) and the fast viewer (face_film.py) use the same numbers. Everything is a function of film time.
  values(t) -> how much of every face (names: see face_move.py)      look(t) -> the place her eyes hang on (room metres)"""
import math, os, sys
import numpy as np
ROOT = os.environ.get("PLANCK", ".")
sys.path[:0] = [p for p in (f"{ROOT}/src", f"{ROOT}/skin", f"{ROOT}/girl") if p not in sys.path]
from events import WHEN
from dims import GAZE, SCALE, KE
FREE, GRIN = WHEN["bubble_free"], WHEN["grin"]; LAUGH = (GRIN + .40, GRIN + .71); BLINK = 24.90


def S(t, a, b):
    """from 0 to 1 without any jerk"""
    u = min(max((t - a) / (b - a), 0.), 1.); return u * u * u * (u * (6 * u - 15) + 10)


def drift(seed, period, n=4):
    """a slow wandering round 0, usual size 1"""
    g = np.random.default_rng(seed); f = np.exp(np.linspace(-.5, .5, n)) / period * g.uniform(.95, 1.05, n); a = g.uniform(.7, 1., n); a /= math.sqrt((a ** 2).sum() / 2); p = g.uniform(0, 2 * math.pi, n); return lambda t: float((a * np.sin(2 * math.pi * f * t + p)).sum())


N_ = {k: drift(s, p) for k, s, p in (("puff", 201, .31), ("puff2", 202, 1.3), ("nose", 203, .45), ("brow", 204, 1.7), ("lip", 205, .9), ("sq", 206, 1.4))}


def shake(t, late=0., w=.088):
    r = 0.
    for q, a in zip(LAUGH, (1., .72)):
        u = (t - q - late) / w
        if u > 0: r += a * u * u * math.exp(2 - 2 * u)
    return r


def blink(t, at=BLINK):
    """0 open, 1 shut: down in 100 ms, a moment shut, up in 180 ms, slower at the end"""
    if t < at or t > at + .31: return 0.
    u = t - at
    if u < .100: return S(u, 0., .100)
    if u < .130: return 1.
    k = (u - .130) / .180; return max(0., 1 - S(min(k, 1.) ** .80, 0., 1.))


TEETH = GRIN + .14                                     # from here on teeth stand behind her lips: at this moment the lips lie on each other, so nobody sees them come


def values(t):
    """how much of every face, at film time t.
    22.5 the bubble is free: the lips let go and close softly (1.4 mm), she wonders. 23.15 the corners of the closed mouth begin to rise, then cheeks and lids, last the lips open over the teeth: 23.9 the whole grin. After 24.4 it sinks into a smile"""
    blow = 1 - S(t, FREE - .02, FREE + .10); push = S(t, 21.90, 22.40) * blow; open_ = S(t, FREE - .01, FREE + .30); up = S(t, GRIN - .27, GRIN + .36); wide = S(t, GRIN + .14, GRIN + .52); m = S(t, 24.42, 25.45); q = shake(t); v = {}
    v["puff"] = blow * (.10 * N_["puff"](t) + .07 * N_["puff2"](t) + .10 * push); v["nose"] = blow * (.12 * N_["nose"](t) + .10 * push) + .8 * S(t, FREE + .03, FREE + .20) * (1 - S(t, FREE + .45, FREE + .95)); v["tight"] = .22 * push
    alive = 1 + .035 * N_["lip"](t) * S(t, 24.05, 24.5) + .025 * q                                                  # the grin is never quite still
    v["soft"] = open_ * (1 - up) * (1 + .02 * N_["lip"](t)); v["shy"] = open_ * up * (1 - wide); v["grin"] = wide * (1 - .80 * m) * alive; v["smile"] = wide * .80 * m * alive
    v["squint"] = S(t, GRIN - .02, GRIN + .46) * (1 - .38 * S(t, 24.5, 25.7)) * (1 + .03 * q + .03 * N_["sq"](t) * S(t, 24.0, 24.5)); v["brow"] = .22 * push + 2.4 * S(t, FREE + .03, FREE + .36) - 1.10 * S(t, GRIN - .12, GRIN + .45) - .75 * S(t, 24.5, 25.8) + .07 * N_["brow"](t) * S(t, FREE, FREE + .5)
    v["lift"] = .55 * S(t, FREE + .05, FREE + .26) * (1 - S(t, GRIN - .10, GRIN + .38)) - .333 * S(t, GRIN + .0, GRIN + .45); b = blink(t); v["lift"] *= 1 - b
    for i in (1, 2, 3, 4): v[f"shut{i}"] = max(0., 1 - abs(4 * b - i))
    return v


# ---------------------------------------------------------------- where she looks
def _middle():
    """middle(t) of skin/film.py: where the bubble is. Only these few lines are read from there, because the file itself needs Blender"""
    from types import SimpleNamespace
    s = open(f"{ROOT}/skin/film.py", encoding="utf-8").read(); w = open(f"{ROOT}/src/world.py", encoding="utf-8").read(); ln = lambda q, src=s: next(l for l in src.split("\n") if l.startswith(q)); smooth = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(min(max((x - a) / (b - a), 0.), 1.)); Vector = lambda q: SimpleNamespace(y=q[1]); g = dict(math=math, np=np, S=smooth, FREE=FREE, Vector=Vector)
    exec(ln("BUBBLE_R", w).split("#")[0].strip(), g); exec(ln("LOOP_C", w).split("#")[0].strip(), g); g["RING_Y"], g["RING_R"] = g["LOOP_C"].y, g["LOOP_R"]; exec(ln("def radius(t)"), g); exec(ln("PUSH, GO").split("#")[0].strip(), g); k = s.index("def middle(t):"); exec(s[k:s.index("def holds(t):")], g); return g["middle"]


middle = _middle()
bubble = lambda t: np.asarray(middle(t), float)


def target(t):
    """the place in the bubble her eyes hang on: while she blows as in the still, then they follow it"""
    return np.array(GAZE) + bubble(t)


HOLD = (20.0, 20.62, 21.18, 21.77, 22.24, 22.63, 22.88, 23.17, 23.47, 23.80, 24.16, 24.56, 25.03, 25.38, 25.83, 26.31, 26.84, 27.4, 28.1, 28.9, 29.8, 30.9, 32.)          # the eyes stand still, then jump; between two jumps they glide along a little
G_ = np.random.default_rng(77); OFF = [np.zeros(3)] * 4 + [G_.normal(0, 1, 3) * [.0011, .0004, .0009] for _ in HOLD[4:]]; OFF[5] = np.array([.0016, 0, -.0012])                                                                  # never quite in the middle; the first jump falls a little short


def look(t):
    def held(i): a = HOLD[i]; return target(a) + (.86 * (target(t) - target(a)) if t > a else 0) + OFF[i]
    i = max(0, int(np.searchsorted(HOLD, t, "right")) - 1); p = held(i)
    if i and t < HOLD[i] + .034: k = S(t, HOLD[i] - .001, HOLD[i] + .034); p = held(i - 1) * (1 - k) + p * k
    return p
