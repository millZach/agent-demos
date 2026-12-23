"""Grass Stains: the whole sound track, from the movement.
python src/sound_bank.py            once (cuts the real recordings into bank.npz)
python src/sound_mix.py             after every change of the movement or the phone: reads cache/events.json, camera.npz, motion.npz -> mix.wav, stems/*.wav, cues.json
Everything is a real recording, placed where and when the robot or the friend makes that sound, heard from where the phone is. Then one chain does what a phone does."""
import sys, os, json, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sound_lib import *
import skeleton as S, terrain, wind
from timeline import T
OUT = sys.argv[1] if len(sys.argv) > 1 else HOME
B = np.load(HOME + "bank.npz"); COUNT = {}
for k in B.files:
    if "/" in k and not k.startswith("at/"): COUNT[k.split("/")[0]] = COUNT.get(k.split("/")[0], 0) + 1
BANK = {k: B[k].astype(np.float64) for k in B.files if "/" in k and not k.startswith("at/")}; AT = {k[3:]: int(B[k]) for k in B.files if k.startswith("at/")}
C = dict(np.load(CACHE + "camera.npz")); MO = np.load(CACHE + "motion.npz"); M = MO["M"].astype(float); EV = json.load(open(CACHE + "events.json")); F = len(M); t30 = np.arange(F) / 30; tt = np.arange(N) / SR
I = S.INDEX; pos = lambda p: M[:, I[p], :, 3]; vel = lambda x: np.gradient(x, axis=0) * 30
up = lambda a: np.interp(tt, t30 + 1 / 60, a)                                    # 30 fps curve -> samples
def smooth(a, sec): from scipy.ndimage import gaussian_filter1d as g; return g(np.asarray(a, float), sec * 30, axis=0, mode="nearest")
def ramp(t, a, b): x = np.clip((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
cam, R = C["pos"].astype(float), C["R"].astype(float); camv = smooth(vel(cam), .07)
STEMS = ("wind", "grass_wind", "place", "robot_feet", "robot_grass", "robot_wood_cord", "fall", "robot_close", "friend_feet", "friend_cloth_hand"); X = {k: np.zeros((N + SR, 2)) for k in STEMS}; CUES = []

# ---------------------------------------------------------------- placing one sound
def rng(*a): return np.random.default_rng(zlib.crc32(repr(a).encode()))             # the same choice every time for the same event
_last = {}
def pick(kind, key, lo=0, hi=None):
    n = hi or COUNT[kind]; r = rng(kind, key); i = int(r.integers(lo, n)); i = i if _last.get(kind) != i or n - lo < 2 else lo + (i - lo + 1) % (n - lo); _last[kind] = i; return f"{kind}/{i}"
def speed_(x, r):                                                                  # played faster or slower, as with tape
    if abs(r - 1) < .004: return x
    n = int(len(x) / r); return np.interp(np.arange(n) * r, np.arange(len(x)), x if r < 1 else (lp(x, min(23000, SR * .48 / r)) if len(x) > 60 else x))
def where(t): f = np.clip(t * 30 - .5, 0, F - 1); a = int(f); b = min(a + 1, F - 1); w = f - a; return cam[a] * (1 - w) + cam[b] * w, R[a]
def put(stem, name, t, level, at=None, rate=1.0, low=None, high=None, cue=None, tail=None, near=.45, wide=1.0):
    """level: dB of the loudest 10 ms as it would be one metre away (at = place in the world) or at the phone (at None)"""
    x = speed_(BANK[name], rate); a = int(AT[name] / rate); lv = level; pan = 0.0; dl = 0.0
    if tail: n = int(tail * SR); x = x[:a + n].copy(); k = min(len(x) // 2, int(.6 * n)); x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
    if at is not None:
        c, Rm = where(t); d = np.asarray(at, float) - c; r = float(np.linalg.norm(d)); lv -= 20 * np.log10(max(r, near)); dl = r / 343.0; q = Rm.T @ d / max(r, 1e-6); pan = float(np.clip(q[0], -1, 1)); far = 19500 / (1 + (r / 26.0) ** 1.5) * (1 if q[2] < .3 else .75); low = min(low or 20000, far)   # behind the phone is a little duller
    if low and low < 19000: x = lp(x, low, 1)
    if high: x = hp(x, high)
    s = int(round((t + dl) * SR)) - a; g = float(lin(lv)); e = s + len(x)
    if s < 0: x = x[-s:]; s = 0
    if s >= N or len(x) < 2: return
    x = x[:N + SR - s - 40]; h = pan * wide; dt = int(round(abs(h) * .00040 * SR)); gl, gr = lin(-1.7 * h), lin(1.7 * h)
    Y = X[stem]; Y[s + (dt if h > 0 else 0):s + (dt if h > 0 else 0) + len(x), 0] += x * g * gl; Y[s + (dt if h < 0 else 0):s + (dt if h < 0 else 0) + len(x), 1] += x * g * gr
    if cue: CUES.append(dict(t=round(t, 3), arrives=round(t + dl, 3), stem=stem, cue=cue, level=round(lv, 1)))
def track(p): return lambda t: np.array([np.interp(t, t30, p[:, i]) for i in range(3)])
AT_ = {p: track(pos(p)) for p in ("pelvis", "chest", "head", "foot_R", "foot_L", "shin_R", "shin_L", "thigh_R", "thigh_L", "hand_R", "hand_L", "index3_R", "forearm_L", "forearm_R", "upperarm_L", "upperarm_R")}

# ---------------------------------------------------------------- long textures
def flat(x, sec=1.6, power=.8): e = np.sqrt(np.maximum(lp(x * x, 1 / sec, 1), 1e-12)); e = np.maximum(e, np.percentile(e, 5)); return x / e ** power * np.median(e) ** (power - 1)
def bed(files, seed, xf=1.2, power=.8, f=(20, 20000), seg=9.0, skip=()):
    """48 s made of long pieces of real recordings that melt into each other; RMS 1"""
    key = HOME + f"beds/{zlib.crc32(repr((files, seed, xf, power, f, seg)).encode())}.npy"
    if os.path.exists(key): return np.load(key).astype(np.float64)
    r = rng("bed", seed); src = []
    for n in files:
        x = read(RAW + n + ".wav"); x = x[int(.35 * SR):len(x) - int(.35 * SR)]; x = hp(x, f[0]); x = lp(x, f[1]) if f[1] < 19000 else x; x = flat(x, 1.6, power); src.append(x / np.sqrt((x * x).mean()))
    y = np.zeros(N + 4 * SR); q = int(xf * SR); p = 0; w = np.sin(np.linspace(0, np.pi / 2, q)); j = 0
    while p < N + SR:
        x = src[j % len(src)]; L = min(len(x), int((seg * r.uniform(.8, 1.2) + xf) * SR)); o = int(r.integers(0, len(x) - L + 1)); z = x[o:o + L].copy(); rt = r.uniform(.84, 1.16); z = np.interp(np.arange(0, L - 1, rt), np.arange(L), z); L = len(z); q0 = z[:q].copy(); z[:q] *= w; z[-q:] *= w[::-1]   # never the same gust twice
        if p == 0: z[:q] = q0
        e = min(p + L, len(y)); y[p:e] += z[:e - p]; p += L - q; j += 1
    y = y[:N] / np.sqrt((y[:N] ** 2).mean()); os.makedirs(HOME + "beds", exist_ok=True); np.save(key, y.astype("f4")); return y
def pair(files, seed, width=.35, **k): a, b, c = (bed(files, (seed, i), **k) for i in range(3)); return np.stack([a * (1 - width) + b * width, a * (1 - width) + c * width], 1) / np.sqrt((1 - width) ** 2 + width ** 2)

# ================================================================ WIND: the project's own wind at the phone, plus the friend's running
h = np.maximum(cam[:, 2] - terrain.height(cam[:, 0], cam[:, 1]), .15); prof = np.log(h / .03) / np.log(1.5 / .03)
W = np.stack([wind.wind(cam[i, 0], cam[i, 1], t30[i]) for i in range(F)]); rel = np.sqrt((W[:, 0] * prof - camv[:, 0]) ** 2 + (W[:, 1] * prof - camv[:, 1]) ** 2 + (1.3 * camv[:, 2]) ** 2); rel = np.maximum(smooth(np.r_[rel[3:], rel[-3:]], .06), .5) ** .6 * np.maximum(smooth(rel, .16), .5) ** .4      # a gust leans on the phone, it does not switch on
hush = np.interp(t30, [0, 2.4, 3.6, 5.0, 8.6, 10, 14, 19, 19.7, 21.3, 23.0, 26.5, 28, 39.6, 42.2, 45.0, 48], [0, 1.0, -1.5, -8, -9.5, -11, -10, -6.5, -9.5, -13, -19, -25, -20, -17, -9, -4, 0])   # how open the air is: calmer after the gust, rising with the run, still among the seeds, back at the end
buff = np.maximum(34 * np.log10(np.maximum(rel, .4) / 9.3) + hush, -29 + 3 * smooth(np.random.default_rng(5).normal(0, 1, F), .5) * 4)                             # dB against the gust at 2.2 s
a1, a2, a3 = (np.sqrt(np.clip(np.interp(rel, k, v), 0, 1)) for k, v in (([0, 3.5, 6], [1, 1, .15]), ([2.5, 4.5, 7.5, 10], [0, 1, .9, .55]), ([5.5, 8.5, 12], [0, .75, 1])))
soft, mid, hard = pair(["f17140", "f415286"], 1, seg=12, f=(28, 9000)), pair(["f424740", "f380941"], 2, seg=8, power=.4, f=(35, 14000)), pair(["f382591", "f152980", "f424740"], 3, seg=5, power=.35, f=(25, 9000))
g = lin(up(buff) - 17)[:, None]; X["wind"][:N] += g * (up(a1)[:, None] * soft * .8 + up(a2)[:, None] * mid * .75 + up(a3)[:, None] * hard * 1.15)
# the grass answering the wind: every patch around the phone, near ones louder; the gust comes up the hill towards us
gx, gy = np.meshgrid(np.arange(-14, 15, 4.0), np.r_[np.arange(-6, 12, 2.0), np.arange(12, 44, 4.0)]); ar = np.where(gy < 12, 8.0, 16.0)
U = np.stack([wind.speed(cam[i, 0] + gx, cam[i, 1] + gy, t30[i]) for i in range(0, F, 2)]); D2 = gx ** 2 + gy ** 2 + np.clip(h[::2, None, None], .8, 1.5) ** 2; E = ((np.maximum(U - 1.2, .05) / 6) ** 3.2 * ar / D2); near = E.sum((1, 2)); dist = (E * np.sqrt(D2)).sum((1, 2)) / near; near, dist = (np.interp(t30, t30[::2], v) for v in (near, dist))
hiss = pair(["f380941", "f323629"], 4, width=.5, seg=6, power=.55, f=(700, 14000)); far = lp(hiss, 2200, 1); w = np.clip(up(np.interp(dist, [3, 14], [1, .12])), 0, 1)[:, None]; lv = 10 * np.log10(near); lv = 1.35 * (lv - np.percentile(lv, 99))
X["grass_wind"][:N] += lin(np.clip(up(np.maximum(lv + np.minimum(hush, 0) * .3, -17 + 2.5 * smooth(np.sin(t30 * 1.7) + np.sin(t30 * .63 + 1), .5))), -30, 2) - 33.5)[:, None] * (hiss * np.sqrt(w) + far * np.sqrt(1 - w) * 1.5)

# ================================================================ PLACE: one skylark high up, the valley far away
def lark():
    a, b = read(RAW + "f159374.wav"), read(RAW + "f244357.wav"); a, b = (bp(clean_(x), 1500, 9500) for x in (a[int(.3 * SR):-int(.5 * SR)], b[int(.2 * SR):-int(.4 * SR)])); a, b = a / np.sqrt((a * a).mean()), b / np.sqrt((b * b).mean()); q = int(2.5 * SR); w = np.sin(np.linspace(0, np.pi / 2, q)); y = np.zeros(len(a) + len(b) - q); y[:len(b)] = b; y[len(b) - q:len(b)] *= w[::-1]; a[:q] *= w; y[len(b) - q:] += a; return np.pad(y, (0, max(0, N - len(y))))[:N]
def clean_(x): from sound_bank import clean; return clean(x, 1.6, .08, 20)
lk = lark(); yaw = np.unwrap(np.arctan2(-R[:, 0, 2], -R[:, 1, 2])); lp_ = up(.75 * np.sin(.6 - yaw)); X["place"][:N, 0] += lk * lin(-52.5 - 1.6 * lp_); X["place"][:N, 1] += lk * lin(-52.5 + 1.6 * lp_)
val = pair(["f204522"], 6, width=.45, seg=18, f=(110, 1500), power=.4); X["place"][:N] += val * lin(-50)

# ================================================================ THE ROBOT'S FEET, one real step for every footfall
steps = [e for e in EV if e["kind"] == "footfall"]; gait = {}
for n, e in enumerate(steps):
    t, v, p = e["t"], max(e["speed"], .3), (e["x"], e["y"], e["z"] + .05); s = e["part"][-1]; r = rng("step", n); climb = t > 40; L = -18.5 + 15 * np.log10(v / .8) + (3 if climb else 0); fast = ramp(v, 1.6, 4.5)
    put("robot_feet", pick("thump", n), t, L + 2.5 * fast, p, rate=1.12 - .22 * fast + r.uniform(-.04, .04), low=1500 + 3000 * fast, cue=f"footfall {s} {v}")
    if v > 2: put("robot_feet", pick("thump", (n, 2)), t + .012, L - 3, p, rate=.74 + r.uniform(-.03, .03), low=900)     # the hill under 38 kg
    put("robot_feet", pick("swish", n), t - .01, L - 5 + 2 * fast + (3 if climb else 0), p, rate=1 + .12 * fast + r.uniform(-.06, .06))
    if v > 1.6 or climb: put("robot_feet", pick("swish", (n, 3)), t + .10 + .06 * (1 - fast), L - 9, p, rate=1.1 + r.uniform(-.05, .1), high=500)      # torn grass as the toes let go
    # wood takes the load, cord takes it up: soft and exact at first, ringing when it is too fast
    q = AT_["shin_" + s](t); k = L - 6.5 - 1.5 * fast
    put("robot_wood_cord", f"knock/{(0, 3, 6)[n % 3] if s == 'R' else (1, 4, 7)[n % 3]}", t + .006, k, q, rate=(.92 if s == "R" else 1.0) + .10 * fast, low=2600 + 3500 * fast, tail=.16, cue="wood takes the step")
    if v < 2.6: put("robot_wood_cord", pick("creak", n, 4, 13), t + .05, L - 6 + (1 if climb else 0), AT_["pelvis"](t), rate=1.18 + r.uniform(-.1, .15), low=6500, tail=.30, cue="creak")
    if v > 2.0 or climb:                                                           # a braided cord snapping tight: slap and rope, never a note
        for d, nm, dl_ in ((0, ("twang/0", "twang/2", "twang/3", "twang/1")[int(r.integers(4))], 0), (.004, ("twang/3", "twang/0", "twang/1", "twang/2")[int(r.integers(4))], -2)): put("robot_wood_cord", nm, t + .018 + d, L - 10.5 + 5 * fast - (4 if climb else 0) + dl_, AT_["thigh_" + s](t), rate=r.uniform(1.15, 1.9), tail=.045 + .05 * fast, high=520, low=7000, cue="cord rings" if d == 0 else None)
        put("robot_wood_cord", pick("rope", ("c", n), 0, 2), t + .03, L - 12 + 3 * fast, AT_["thigh_" + s](t), rate=r.uniform(1.3, 1.8), tail=.10 + .08 * fast, high=250)
    if v > 3.4: put("robot_wood_cord", pick("rope", n), t + .10, L - 13, AT_["chest"](t), rate=1.1 + r.uniform(-.1, .1), tail=.2)

# ================================================================ GRASS along the robot's legs: how fast each foot really goes through it
tex = {"R": bed(["m1925", "f395562"], 7, power=.95, seg=6, f=(420, 16000)), "L": bed(["f395562", "m1925"], 8, power=.95, seg=6, f=(420, 16000))}
def far_gain(p): return 1 / np.maximum(np.linalg.norm(p - cam, axis=1), .5)
for s in "RL":
    p = pos("toes_" + s); g_ = p[:, 2] - terrain.height(p[:, 0], p[:, 1]); v = np.linalg.norm(vel(p)[:, :2], axis=1); e = np.clip(1 - np.maximum(g_ - .05, 0) / .27, 0, 1) ** .7 * np.clip(v / 8, 0, 2) ** 2.6; e[(t30 > 19.0) & (t30 < 40.3)] = 0; e = smooth(e, .018) * far_gain(p) * lin(-18.5); d = np.linalg.norm(p - cam, axis=1); y = tex[s] * up(e); k = up(np.clip((d - 6) / 26, 0, .7)); y = y * (1 - k) + lp(y, 3200, 1) * k; X["robot_grass"][:N] += y[:, None]
# arms going round: the cords cut the air
hv = {s: np.linalg.norm(vel(pos("hand_" + s)) - .8 * vel(pos("chest")), axis=1) for s in "RL"}
for s in "RL":
    v = hv[s]
    for f in range(4, F - 4):
        if v[f] > 4.2 and v[f] >= v[max(0, f - 8):f + 9].max() and t30[f] < 19.3: put("robot_grass", pick("swoosh", (s, f)), t30[f], -34 + 26 * np.log10(v[f] / 5), pos("hand_" + s)[f], rate=1.25 + .06 * v[f], high=160, cue="arm swings")

# ================================================================ EARS, NECK, HANDS, WAIST: from how fast they really turn
def turning(a, b): Q = np.einsum("fji,fjk->fik", M[:, I[a], :, :3], M[:, I[b], :, :3]); D = np.einsum("fji,fjk->fik", Q[:-1], Q[1:]); return np.r_[0, np.degrees(np.arccos(np.clip((np.trace(D, axis1=1, axis2=2) - 1) / 2, -1, 1)))] * 30
def peaks(v, lo, gap): return [f for f in range(2, F - 2) if v[f] > lo and v[f] >= v[max(0, f - gap):f + gap + 1].max()]
ear = np.abs(np.diff(MO["ear"], axis=0, prepend=MO["ear"][:1])).max(2) * 30
for j, s in enumerate("RL"):
    for f in peaks(ear[:, j], 2.2, 5):
        t = t30[f]; v = ear[f, j]; q = AT_["head"](t) + np.array([0, 0, .16]); L = -40 + 13 * np.log10(v / 3) + (4 if .7 < t < 1.4 else 0)
        if t > 22.6 and v < 4.2 or t > 41.5: continue
        put("robot_close", pick("flap", (s, f), 0, 8), t, L, q, rate=1.05 + .02 * v + .1 * j, tail=.10 + .5 / (v + 4), low=6000, cue=f"ear {s} {v:.0f} rad/s")
        if v > 4 and (t < 4.2 or t > 23): put("robot_close", pick("tick", (s, f), 8, 14), t - .02, L - 7, q, rate=.8, low=7000)
quiet = lambda t: t < 4.3 or 22.8 < t < 40.2
JO = dict(neck=("chest", "head", 14, "chest"), waist=("pelvis", "chest", 9, "chest"), hipR=("pelvis", "thigh_R", 16, "pelvis"), hipL=("pelvis", "thigh_L", 16, "pelvis"), kneeR=("thigh_R", "shin_R", 20, "shin_R"), kneeL=("thigh_L", "shin_L", 20, "shin_L"), shR=("chest", "upperarm_R", 25, "upperarm_R"), shL=("chest", "upperarm_L", 25, "upperarm_L"), elR=("upperarm_R", "forearm_R", 28, "forearm_R"), elL=("upperarm_L", "forearm_L", 28, "forearm_L"))
used = []
for n, (a, b, lo, at) in JO.items():
    v = smooth(turning(a, b), .06)
    for f in peaks(v, lo, 9):
        t = t30[f]
        if not quiet(t) or any(abs(t - u) < .16 for u in used): continue
        used.append(t); r = rng(n, f); big = n in ("waist", "hipR", "hipL"); L = -43 + 9 * np.log10(v[f] / lo) + (3 if big else 0); q = pos(at)[f]
        put("robot_close", pick("creak", (n, f), 4), t - .08, L, q, rate=(1.05 if big else 1.35) + r.uniform(-.12, .12), low=7000, tail=.42 if big else .26, cue=f"{n} turns {v[f]:.0f} deg/s")
        if r.random() < .45: put("robot_close", pick("rope", (n, f)), t + .03, L - 4, q, rate=.95 + r.uniform(-.1, .1), low=5000, tail=.3)
# the arm lifts for the look at it (2.7 s), the coat moves in the gust
for k, t in enumerate(np.arange(T["gust_hits"], T["gust_hits"] + 1.5, .17)): put("robot_close", pick("coat", k, 1, 28), t, -47 - 3.0 * k * .5, AT_["chest"](t), rate=.8, low=5200, cue="gust in the coat")

# ================================================================ THE FALL
WOOD = dict(head=1.0, forearm=1.0, upperarm=.9, hand=.8, shin=1.0, thigh=.8, foot=.35, toes=.2, chest=.55, pelvis=.5); BULK = dict(chest=1.0, pelvis=1.0, thigh=.7, upperarm=.6, head=.5, shin=.45, forearm=.4, hand=.25, foot=.4, toes=.2)
hits = [e for e in EV if e["kind"] == "hit"]; groups = []
for e in hits:
    if groups and e["t"] - groups[-1][0]["t"] < .045: groups[-1].append(e)
    else: groups.append([e])
for n, G_ in enumerate(groups):
    t = G_[0]["t"]; r = rng("hit", n); P = np.mean([(e["x"], e["y"], e["z"]) for e in G_], 0) + (0, 0, .08); part = lambda e: e["part"].split("_")[0]
    kb = sum(BULK[part(e)] * e["speed"] ** 1.3 for e in G_); kw = max(WOOD[part(e)] * e["speed"] for e in G_); L = -7.5 + 16 * np.log10(kb / 3 + .02)
    put("fall", f"body/{n % 3}", t, L + 4, P, rate=.92 + r.uniform(-.06, .06), low=3500, cue=f"hit {'+'.join(e['part'] for e in G_)} {max(e['speed'] for e in G_)}")
    put("fall", pick("thump", ("h", n)), t + .004, L + 1, P, rate=.78, low=1400); put("fall", pick("swish", ("h", n)), t - .015, L - 3, P, rate=.95 + r.uniform(-.1, .1))
    for j, e in enumerate(sorted(G_, key=lambda e: -WOOD[part(e)] * e["speed"])[:3]):
        w_ = WOOD[part(e)] * e["speed"]
        if w_ < .5: continue
        put("fall", pick("knock", ("h", n, j)), e["t"] + .004 * j, -14.5 + 13 * np.log10(w_ / 1.5), (e["x"], e["y"], e["z"]), rate={"head": .72, "thigh": .8, "upperarm": .88, "chest": .66, "pelvis": .66}.get(part(e), 1.0) + r.uniform(-.05, .05), low=6500, tail=.22, cue="wood knock")
    if kb > 4: put("fall", f"body_wood/{n % 4}", t + .003, L - 5, P, rate=1.35 + r.uniform(-.1, .1), low=3000, tail=.2, cue="chest box")
    if kw > 1.8: put("fall", ("twang/2", "twang/0", "twang/3", "twang/1")[n % 4], t + .02, -23 + 12 * np.log10(kw / 2), P, rate=1.5 + r.uniform(-.3, .4), high=450, tail=.12, cue="cords")
    if n % 2 == 0: put("fall", pick("creak", ("h", n), 4), t + .06, L - 12, P, rate=1.1, tail=.35)
# the body ploughing through the stems, by how fast the parts near the ground really move
crush = bed(["f395564", "m1925"], 9, power=.9, seg=4, f=(160, 15000)); e = np.zeros(F)
for p in ("chest", "pelvis", "thigh_R", "thigh_L", "upperarm_R", "upperarm_L", "shin_R", "shin_L", "head"):
    q = pos(p); g_ = q[:, 2] - terrain.height(q[:, 0], q[:, 1]); e += np.clip(1.25 - g_ / .4, 0, 1) * np.clip(np.linalg.norm(vel(q), axis=1) / 6, 0, 1.6) ** 1.9
e *= np.clip((t30 - 18.95) / .15, 0, 1) * (1 - ramp(t30, 22.3, 22.8)); X["fall"][:N] += (lp(crush, 8500, 1) * up(smooth(e, .03) * far_gain(pos("chest"))) * lin(-18.5))[:, None]
# lying, sitting up, scrambling: slow grass under the weight
e = np.zeros(F)
for p in ("chest", "pelvis", "thigh_R", "thigh_L", "forearm_R", "forearm_L", "shin_L", "shin_R", "hand_L", "hand_R"):
    q = pos(p); g_ = q[:, 2] - terrain.height(q[:, 0], q[:, 1]); e += np.clip(1.4 - g_ / .28, 0, 1) * np.clip((np.linalg.norm(vel(q), axis=1) - .12) / 1.2, 0, 2) ** 1.3
e *= ramp(t30, 22.4, 23.0) * (1 - ramp(t30, 41.3, 41.8)); slow = bed(["m1925", "f395562"], 10, power=.8, seg=5, f=(260, 13000)); X["robot_close"][:N] += (slow * up(smooth(e, .05) * far_gain(pos("pelvis"))) * lin(-34))[:, None]
for e in EV:
    P = (e["x"], e["y"], e["z"])
    if e["kind"] in ("settle", "push_up", "sit_up", "seated"):
        L = -34 + 10 * np.log10(e["speed"] / .5 + .2); put("robot_close", pick("thump", e["t"]), e["t"], L, P, rate=.85, low=1600, cue=e["kind"]); put("robot_close", pick("creak", e["t"], 0, 6), e["t"] + .03, L - 5, P, rate=1.15, low=6000, tail=.6); put("robot_close", pick("knock", e["t"], 0, 9), e["t"] + .05, L - 6, P, rate=.8, low=3500, tail=.15); put("robot_close", pick("swish", e["t"]), e["t"], L - 2, P)

# ================================================================ CLOSE: fingers, stain, aperture, ears up
for n, e in enumerate(EV):
    t, P = e["t"], (e["x"], e["y"], e["z"]); q = AT_["index3_R"](t)
    if e["kind"] == "touch_knee": put("robot_close", "tick/9", t, -40, q, rate=.55, low=2600, cue="finger touches the knee"); put("robot_close", pick("palm", n), t + .05, -45, q, rate=.8, low=8000)
    if e["kind"] == "rub_knee": put("robot_close", "coat/0", t, -40.5, q, rate=.78 + .05 * (n % 3), low=6500, tail=.34, cue="rubs the stain"); put("robot_close", pick("leather", n), t + .02, -42, q, rate=.8, low=4800, tail=.3); put("robot_close", pick("palm", n), t + .13, -46, q, rate=.75, low=8000)
    if e["kind"] == "rub_fingers": put("robot_close", pick("palm", n), t, -43, q, rate=.92, low=12000, cue="rubs two fingers"); put("robot_close", pick("palm", (n, 2)), t + .13, -46, q, rate=.85, low=11000)
    if e["kind"] == "hand": put("robot_close", pick("thump", n), t, -30, P, rate=.95, low=1800, cue="hand on the ground"); put("robot_close", pick("swish", n), t, -31, P); put("robot_close", pick("knock", n, 0, 9), t + .01, -38, P, low=4000)
iris = np.abs(np.diff(MO["iris"], axis=0, prepend=MO["iris"][:1])).max(1) * 30; acc = 0.0; k = 0
eye = lambda t: AT_["head"](t) + np.array([0, .08, .09])
for f in range(1, F):                                                              # one blade tick for each bit the aperture opens or closes
    acc += iris[f] / 30
    if acc > .075:
        r = rng("iris", f); acc = r.uniform(-.075, .03); k += 1; t = t30[f] + r.uniform(-.02, .02)          # blades do not let go evenly
        if t < 4.2 or 30 < t < 40.6: put("robot_close", f"tick/{k % 8}", t, -44 + min(6 * np.log2(max(iris[f], .1) / 1.2), 3) + r.uniform(-5, 2), eye(t), rate=1.25 + .1 * (k % 3), low=11000, cue="aperture blade")
for f in peaks(iris, 1.0, 12):
    if 30 < t30[f] < 40.6: put("robot_close", "blade/1", t30[f] - .10, -45, eye(t30[f]), rate=1.15, low=12000, cue="aperture slides")
# 38.9 to 40: instead of a word. Both ears spring up, then the cords take the load.
early = [f for f in range(int(38.6 * 30), int(39.9 * 30)) if ear[f].max() > 1.5 and ear[f].max() >= ear[max(0, f - 5):f + 6].max()]; up_t = t30[early[0]] if early else 39.5; up_t = min(max(up_t, 38.9), 39.55)
q = AT_["head"](up_t) + np.array([0, 0, .15])
for d, nm, L, rt, lo_, tl in ((0, "flap/1", -32, 1.15, 7000, .12), (.012, "coat/3", -38, .95, 8000, .16), (.055, "flap/2", -33, 1.28, 7500, .12), (.07, "coat/8", -39, 1.05, 8000, .15), (.10, "tick/10", -35, .9, 9000, .05), (.15, "tick/12", -39, 1.1, 9000, .05)): put("robot_close", nm, up_t + d, L, q, rate=rt, low=lo_, tail=tl, cue="both ears spring up")
for d, nm, L, rt, tl in ((.24, "rope/0", -35, 1.1, .5), (.30, "creak/6", -35, 1.25, .5), (.42, "creak/0", -37, 1.45, .45), (.52, "twang/0", -42, 1.7, .07), (.57, "twang/3", -43, 1.9, .06)): put("robot_close", nm, up_t + d, L, AT_["chest"](up_t + d), rate=rt, tail=tl, low=6500, cue="cords take up the load")
for t in np.arange(40.05, 41.5, .21): i_ = int(t * 100); put("robot_wood_cord", pick("creak", i_, 4), t, -39, AT_["pelvis"](t), rate=1.2, tail=.28, low=7000, cue="scramble"); put("robot_wood_cord", pick("knock", i_, 0, 9), t + .08, -37, AT_["thigh_R"](t), rate=.9, tail=.12, low=4500)
# the coat brushes the phone: hair right over the microphone, then the wood going by
t = next((e["t"] for e in EV if e["kind"] == "brush_phone"), T["passes_camera"]); a_ = int((t - .6) * 30); t = t30[a_ + np.argmin(np.min([np.linalg.norm(pos(p) - cam, axis=1)[a_:a_ + 36] for p in ("upperarm_R", "upperarm_L", "head", "chest")], 0))]
for d, nm, L, rt, lo_, tl in ((-.20, "coat/29", -23, .8, 5000, .3), (-.11, "coat/5", -16, .62, 5500, .3), (-.04, "coat/0", -13, .9, 6500, .30), (.03, "coat/30", -15, .75, 4500, .3), (.10, "coat/9", -16, .66, 6000, .25), (.19, "coat/16", -21, .72, 5000, .3), (.02, "handle/3", -16, .6, 900, .2), (.09, "handle/7", -17, .7, 1200, .2)): put("robot_close", nm, t + d, L + 4, None, rate=rt, low=lo_, tail=tl, cue="coat brushes the phone")

# ================================================================ THE FRIEND: shoes, clothes, the hand on the phone
fr = C["friend"].astype(float); sp = C["speed"].astype(float); ph = C["phase"].astype(float); fp = lambda f: np.array([fr[f, 0], fr[f, 1] - .05, fr[f, 2] + .03])
put("friend_feet", "walk/3", .56, -30, fp(16), rate=.78, low=7500, cue="the friend shifts a foot"); put("friend_feet", "walk/9", .78, -29, fp(22), rate=.85, low=7500, cue="the friend shifts a foot"); put("friend_cloth_hand", "cloth/4", .62, -41, fp(18) + (0, 0, .9), rate=.9, low=5000)
fst = [f for f in range(1, F) if int(ph[f]) != int(ph[f - 1])]
for n, f in enumerate(fst):
    t = t30[f - 1] + (np.ceil(ph[f - 1]) - ph[f - 1]) / max(ph[f] - ph[f - 1], 1e-6) / 30; v = sp[f]; r = rng("friend", n); run = ramp(v, 1.8, 4.5); L = -27.5 + 11 * np.log10(max(v, .3)) + 2 * run; q = fp(f) + np.array([.09 if n % 2 else -.09, 0, 0]); nm = pick("shoe", n) if run > .5 else pick("walk", n)
    put("friend_feet", nm, t, L, q, rate=1 + r.uniform(-.06, .06), low=9000, cue=f"friend's step {v:.1f}")
    if v > 1.5: put("friend_feet", pick("thump", ("f", n)), t, L - 1, q, rate=.8 + r.uniform(-.04, .04), low=700)
    if v > 2.2: put("friend_cloth_hand", pick("cloth", n, 0, 17), t + .10, -39 + 8 * run + r.uniform(-1.5, 1.5), fp(f) + (0, .1, 1.0), rate=1.05 + r.uniform(-.08, .08), low=6500, cue="jacket"); put("friend_cloth_hand", pick("handle", ("s", n), 0, 40), t + .02, -45 + 8 * run, None, rate=.55, low=420, cue="step comes up the arm")
    elif v > .25: put("friend_cloth_hand", pick("cloth", n, 0, 17), t + .15, -43, fp(f) + (0, .1, 1.0), rate=.9, low=5000)
fwd = -R[:, :, 2]; yawr = np.abs(np.gradient(np.unwrap(np.arctan2(fwd[:, 0], fwd[:, 1])))) * 30; acc = 0
for f in range(F):                                                                 # turning on the spot: a shoe has to move
    if sp[f] < .8 and t30[f] > 23: acc += yawr[f] / 30
    if acc > .95: acc = 0; put("friend_feet", pick("walk", ("turn", f)), t30[f], -31, fp(f), rate=.85, low=8000, cue="friend turns a foot"); put("friend_cloth_hand", pick("cloth", ("turn", f), 0, 17), t30[f] - .08, -37, fp(f) + (0, .1, 1.0), rate=.9, low=6000, cue="jacket")
wob = np.r_[0, 0, np.linalg.norm(np.diff(fwd, 2, axis=0), axis=1)] * 900; lastt = -9
for f in peaks(smooth(wob, .03), np.percentile(wob, 82), 20):                       # the grip gives a little when the phone jerks
    if t30[f] - lastt > 1.3: lastt = t30[f]; put("friend_cloth_hand", pick("handle", f, 0, 40), t30[f], -42 if 23 < t30[f] < 40 else -38, None, rate=.8, low=2400, cue="hand shifts on the phone")
acc = 0; cv = smooth(vel(cam), .15); cv = np.abs(cv[:, 2]) + np.linalg.norm(cv[:, :2], axis=1) * (sp < .15)
for f in range(F):                                                                 # crouching, leaning in, getting up: the jacket moves as far as the phone does
    if sp[f] < .9 and t30[f] > 4.2: acc += max(cv[f] - .10, 0) / 30
    if acc > .20: acc = 0; r = rng("lean", f); put("friend_cloth_hand", pick("cloth", ("lean", f), 0, 17), t30[f] - .06, -43 + min(9 * np.log10(cv[f] / .4), 5) + r.uniform(-2, 1), cam[f] + np.array([0, -.35, -.1]), rate=.88 + r.uniform(-.06, .08), low=6000, cue="friend leans or gets up")
low_ = [f for f in range(int(26 * 30), int(38 * 30)) if h[f] < .42 <= h[f - 1]][:1]; high_ = [f for f in range(int(39 * 30), int(44 * 30)) if h[f] > .85 >= h[f - 1]][:1]
for f in low_: put("friend_feet", pick("thump", ("knee", f)), t30[f], -34, fp(f), rate=.8, low=1100, cue="friend's knee comes down"); put("friend_feet", pick("swish", ("knee", f)), t30[f] - .03, -36, fp(f), rate=.85, low=7000)
for f in high_: put("friend_feet", pick("walk", ("up", f)), t30[f], -31, fp(f), rate=.85, low=8000, cue="friend gets up")

# ================================================================ THE PHONE: one chain for everything, as gains, so the stems still add up to the mix
X = {k: v[:N] for k, v in X.items()}
def chain(X):
    keys = list(X); A = np.stack([X[k] for k in keys]).astype(np.float32); tot = lambda: A.sum(0); s = tot().astype(np.float64)
    log = {}; r = {}
    # 1 the capsule overloads on wind and knocks
    c = .42; m = s.mean(1); g = np.where(np.abs(m) > 1e-6, c * np.tanh(m / c) / np.where(np.abs(m) > 1e-6, m, 1), 1.0); A *= g[None, :, None].astype(np.float32); log["overload"] = float((g < .8).mean())
    # 2 small microphones in a case: little below 110 Hz, a lift around 4 kHz, nothing above 15 kHz, both sides nearly the same
    hs, ls = sg.butter(2, 105, "highpass", fs=SR, output="sos"), sg.butter(4, 16500, "lowpass", fs=SR, output="sos"); w0 = 2 * np.pi * 4200 / SR; al = np.sin(w0) / 1.6; Ag = 10 ** (3 / 40); pk = np.array([[1 + al * Ag, -2 * np.cos(w0), 1 - al * Ag, 1 + al / Ag, -2 * np.cos(w0), 1 - al / Ag]]); pk = pk / pk[0, 3]; chain_ = np.vstack([hs, ls, pk])
    from concurrent.futures import ThreadPoolExecutor as TP
    def eq(i): A[i] = sg.sosfilt(chain_, A[i], axis=0)
    with TP(8) as ex: list(ex.map(eq, range(len(A))))
    mm = A.mean(2, keepdims=True); A = mm + (A - mm) * .7
    # 3 automatic gain: quick to duck, slow to come back
    s = tot().mean(1).astype(np.float64); hop = 240; k = sg.sosfilt(sg.butter(1, 250, "highpass", fs=SR, output="sos"), s); e = np.sqrt((k[:N // hop * hop].reshape(-1, hop) ** 2).mean(1)); a_, b_ = np.exp(-hop / SR / .07), np.exp(-hop / SR / 3.0); L = np.empty(len(e)); y = lin(-34)
    for i, v in enumerate(e): y = v + (y - v) * (a_ if v > y else b_); L[i] = y
    G = np.clip(-(db(L) + 27) * .42, -12, 6); G = np.interp(np.arange(N), np.arange(len(G)) * hop + hop, G); A *= lin(G)[None, :, None].astype(np.float32); log["agc"] = [round(float(x), 1) for x in G[::SR]]
    # 4 light noise reduction: the steady floor goes down a little, the same mask for every stem
    s = tot().mean(1).astype(np.float64); f, t, Z = sg.stft(s, SR, nperseg=1024, noverlap=768); mg = np.abs(Z); from scipy.ndimage import minimum_filter1d as mn, gaussian_filter as gs; fl = mn(gs(mg, (1.5, 6)), 260, axis=1); mask = gs(np.clip(1 - 1.1 * fl / np.maximum(mg, 1e-9), .50, 1), (1, 1.2))
    from concurrent.futures import ThreadPoolExecutor as TP
    def nr(j): i, c_ = j; A[i, :, c_] = sg.istft(sg.stft(A[i, :, c_], SR, nperseg=1024, noverlap=768)[2] * mask, SR, nperseg=1024, noverlap=768)[1][:N]
    with TP(8) as ex: list(ex.map(nr, [(i, c_) for i in range(len(A)) for c_ in (0, 1)]))
    # 5 to -16 LUFS with a fast limiter
    for it in range(4):
        s = tot(); lu = loud(s); A *= np.float32(lin(-16.0 - lu)); s = tot(); pk_ = peak4(s); th = lin(-2.1); need = np.minimum(1, th / np.maximum(pk_, 1e-9)); n_ = int(.0025 * SR); from scipy.ndimage import minimum_filter1d as mf; q = mf(need, 2 * n_ + 1); q = rel_(q, .09); q = np.convolve(np.pad(q, n_ // 2, mode="edge"), np.ones(n_ // 2 * 2 + 1) / (n_ // 2 * 2 + 1), "valid")[:N]; A *= q[None, :, None].astype(np.float32); log["limit"] = round(float(db(q.min())), 1)
        if abs(loud(tot()) + 16) < .15: break
    return dict(zip(keys, A)), log
def rel_(g, sec):                                                                   # limiter release, block by block
    n = 24; m = g[:len(g) // n * n].reshape(-1, n).min(1); k = np.exp(-n / SR / sec); o = np.empty_like(m); y = 1.0
    for i, v in enumerate(m): y = min(v, 1 - (1 - y) * k); o[i] = y
    return np.minimum(np.interp(np.arange(len(g)), np.arange(len(o)) * n + n / 2, o), g)
def peak4(s):                                                                       # true peak for each sample; only where the level comes near the ceiling
    o = np.abs(s).max(1); b = 4800; n = len(s)
    for i in range(0, n, b):
        if o[i:i + b].max() > .45: a, e = max(0, i - 64), min(n, i + b + 64); u = np.abs(sg.resample_poly(s[a:e], 4, 1, axis=0)).max(1)[:(e - a) * 4].reshape(-1, 4).max(1); o[i:i + b] = u[i - a:i - a + min(b, n - i)]
    return o
def loud(s):                                                                        # ITU BS.1770
    z = sg.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], s, axis=0); z = sg.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], z, axis=0); b = int(.4 * SR); h_ = int(.1 * SR); c = np.cumsum(np.vstack([np.zeros((1, 2)), z * z]), 0); E = ((c[b::h_] - c[:-b:h_]) / b).sum(1); l = -.691 + 10 * np.log10(np.maximum(E, 1e-12)); k = E[l > -70]; g_ = -.691 + 10 * np.log10(k.mean()) - 10; return -.691 + 10 * np.log10(E[(l > -70) & (l > g_)].mean())
if __name__ == "__main__":
    Y, log = chain(X); mix = sum(Y.values()); os.makedirs(OUT + "stems", exist_ok=True)
    from concurrent.futures import ThreadPoolExecutor as TP
    with TP(6) as ex: list(ex.map(lambda q: write(*q), [(OUT + "mix.wav", mix)] + [(OUT + f"stems/{k}.wav", v) for k, v in Y.items()]))
    json.dump(sorted(CUES, key=lambda c: c["t"]), open(OUT + "cues.json", "w"), indent=0); np.savez(OUT + "curves.npz", rel=rel, buff=buff, near=near, dist=dist, agc=np.array(log["agc"]))
    print("mix", mix.shape, "LUFS", round(loud(mix), 2), "true peak", round(float(db(peak4(mix).max())), 2), {k: v for k, v in log.items() if k != "agc"}); print("agc dB each second", log["agc"]); print("cues", len(CUES), "wind at phone m/s", [round(float(rel[i]), 1) for i in range(0, F, 60)])
