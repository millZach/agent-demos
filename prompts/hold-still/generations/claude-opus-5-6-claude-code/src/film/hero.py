"""Hold Still: the simulated fire at the foot of the tree (hero_sim.py) for the pictures: its light as lamps, its flames and smoke as a layer over the finished picture, and how strongly the wood glows."""
import numpy as np, json, math, os
DIR = os.environ.get("HS_HERO", "/root/work/holdstill/share/hero"); A, B = 12.7, 18.3; _L = {}
sm = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(min(max((v - a) / (b - a), 0.), 1.))
WATT = 8.                                                                   # strength of the lamps per cubic metre of glowing gas, on the scale of fire.lamps
LOOK = json.loads(os.environ.get("HS_FLAME", "[3.6, 3.4, 1.0, [1.0, 0.15, 0.008], [1.0, 0.455, 0.072]]"))          # depth, strength, fall with age, colour of thin and of thick flames
FIRES = (15.95, 16.40, 16.85, 17.30, 17.80)


def lamps(t):
    """rows x, y, z, power, radius"""
    if not A < t < B: return np.zeros((0, 5))
    if "l" not in _L:
        try: _L["l"] = {int(k): np.array(v, float) for k, v in json.load(open(f"{DIR}/lamps.json")).items()}
        except OSError: print("hero: no lamps.json in", DIR, flush=True); _L["l"] = {}
    n = t * 60; i = int(n); a, b = _L["l"].get(i), _L["l"].get(i + 1)
    if a is None: return np.zeros((0, 5))
    if b is None: b = a
    u = n - i; w = a[:, 3] * (1 - u) + b[:, 3] * u; p = (a[:, :3] * (a[:, 3:] * (1 - u)) + b[:, :3] * (b[:, 3:] * u)) / np.maximum(w, 1e-9)[:, None] + np.array([0., -.25, .45]); k = w > 2e-3; r = np.hypot(p[:, 0], p[:, 1])
    return np.concatenate([p, (w * WATT)[:, None], np.full((len(p), 1), .9)], 1)[k]


def glow(t):
    """how strongly the charred wood glows: it takes hold while the flames stand in the wound, breathes, and dies down after each fire"""
    g = sm(14.0, 14.8, t) * (1 - .72 * sm(15.5, 16.0, t))
    for c in FIRES[1:]: g += .45 * sm(c - .12, c + .10, t) * (1 - sm(c + .12, c + .45, t))
    return g * (1 - sm(17.95, 18.4, t)) * (1 + .10 * math.sin(t * 5.1) + .06 * math.sin(t * 11.3 + 1.))


def layer(a, depth, V, t, stop):
    """lay flames and smoke over the linear picture"""
    import cv2                                                                # not in the Python of Blender
    n = int(round(t * 60)); f = f"{DIR}/{n:06d}.npz"
    if not A < t < B or not os.path.exists(f): return a
    q = np.load(f); h, w = depth.shape; E, H, T, D = (cv2.resize(q[k].astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC if k in "EHT" else cv2.INTER_NEAREST) for k in ("E", "H", "T", "D")); E, H = (cv2.GaussianBlur(q_, (0, 0), w / 1500.) for q_ in (E, H)); E = np.maximum(E, 0); H = np.clip(H, 0, E); T = np.clip(T, 0, 1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); z = D / np.sqrt(((xx - w / 2 + .5) / V.f) ** 2 + ((yy - h / 2 + .5) / V.f) ** 2 + 1); free = np.where(E > 1e-3, np.clip((depth - z + .35) / .5, 0, 1), np.clip((depth - 9.) / 1.5, 0, 1)); free = cv2.GaussianBlur(free.astype(np.float32), (0, 0), max(w / 1600., .5)); e = (E * free)[..., None]; heat = (H / np.maximum(E, 1e-5))[..., None]
    amb = np.float32([.055, .050, .046]) * 2. ** -stop * 3.; T = (1 - (1 - T) * free)[..., None]
    # thin gas glows deep orange, thick young gas yellow; the light grows with depth and heat, so the tongues keep their folds
    k, gain, pw, c0, c1 = LOOK; body = 1 - np.exp(-e * 5.); lum = (1 - np.exp(-e * k)) * (.18 + .95 * heat ** pw); u = np.clip(lum * 1.15, 0, 1) ** .9; col = np.float32(c0) * (1 - u) + np.float32(c1) * u; light_ = col * lum * (.45 + 2.2 * lum) * gain; glow_ = cv2.GaussianBlur(light_, (0, 0), w / 90.) * .10
    return a * T * (1 - .75 * body) + amb * (1 - T) * (1 - body) * .30 + (light_ + glow_) * 2. ** -stop
