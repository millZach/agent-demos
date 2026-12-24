"""All pictures the others need, from the stored weather.   WHO=planck gpu env PYTHONPATH=lib py/bin/python giant/maps.py run=n [near=<name of close-ups>|0] [round=<name of the surroundings>] [only=all,wind] [fine=1] [into=out/giant/try]
only: globe = all*.png and height_all, height_1..3; near = the close-ups w1, w2, with round= also w0, and their heights; all = both; wind. fine=0: colours without the finer treatment of the close-ups
The globe in out/giant is accepted and stays as it is: it was made by the scripts in giant/as_of_1615. The close-ups: near=a1 round=i only=near (giant/all.sh)
-> out/giant/all.png (16384 x 8192, sRGB) and all_1..5.png (each 4 times coarser), height_all.png and height_1..3.png (16 bit), wind.png + wind.json; w1.png, w2.png, height_w1.png, height_w2.png (8192 x 8192)
Everything is written under another name first and then renamed, all.png last: who reads while this runs gets the old set or the new one, never half a picture."""
import json, os, sys, time, cv2, numpy as np, cupy as cp
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paint import *
A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); O = f"{ROOT}/out/giant"; O = f"{ROOT}/{A['into']}" if "into" in A else O; os.makedirs(O, exist_ok=True); t0 = time.time(); ONLY = A.get("only", "all,wind").split(","); W, H = 16384, 8192; TODO = []; POOL = ThreadPoolExecutor(4)
def put(name, a, bits=8):
    """a = numpy, 0 to 1, colour or grey. A trace of noise hides the steps between two brightness values"""
    n = 255 if bits == 8 else 65535; a = np.clip(a * n + (np.random.default_rng(1).random(a.shape[:2], np.float32) if a.ndim == 2 else np.random.default_rng(1).random(a.shape[:2], np.float32)[..., None]), 0, n).astype(np.uint8 if bits == 8 else np.uint16); cv2.imwrite(f"{O}/new_{name}.png", a[..., ::-1] if a.ndim == 3 else a, [cv2.IMWRITE_PNG_COMPRESSION, 1]); return name
def later(*a): TODO.append(POOL.submit(put, *a))
def done(last="all"):
    names = [t.result() for t in TODO]
    for n in sorted(names, key=lambda n: (n == last, n.startswith("all"))): os.replace(f"{O}/new_{n}.png", f"{O}/{n}.png")
    print(f"{', '.join(names)}: {time.time() - t0:.0f} s", flush=True)
half = lambda a, k: cv2.resize(a, (max(a.shape[1] // k, 1), max(a.shape[0] // k, 1)), interpolation=cv2.INTER_AREA)
s_ = lambda c: np.where(c < .0031308, 12.92 * c, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
class Finer:
    """a finished close-up, made as coarse as the picture it is laid into"""
    def __init__(s, wide, col, hgt, px): k = max(int(round(px / (wide / col.shape[0]) / 1.5)), 1); s.wide, s.a = wide, [cp.asarray(np.ascontiguousarray(half(z, k))) for z in (col[..., 0], col[..., 1], col[..., 2], hgt)]; s.n = s.a[0].shape[0]
    def into(s, a, b, c, h):
        m = cp.maximum(cp.abs(a), cp.abs(b)); w = S(m, .49 * s.wide, .46 * s.wide)
        if float(w.max()) == 0: return c, h
        X, Y = cp.clip((a / s.wide + .5) * s.n - .5, 0, s.n - 1), cp.clip((.5 - b / s.wide) * s.n - .5, 0, s.n - 1); r = [look(z, X, Y) for z in s.a]; return c * (1 - w[..., None]) + cp.stack(r[:3], -1) * w[..., None], h * (1 - w) + r[3] * w
globe_, near_ = "all" in ONLY or "globe" in ONLY, "all" in ONLY or "near" in ONLY
if globe_ or near_:
    N = 8192; last = None; ROWS = 256 if "round" in A else 512; who, ROUND = {"0": False}.get(A.get("near"), A.get("near", True)), A.get("round")
    if ROUND:                                                    # round the storm the weather of round.py (o1, w0), the storm itself from near.py (s1, s2). All together would not fit into 8 GB of the card, so they wait in the main memory
        G = Weather(A["run"], near=False, round_=ROUND, parts=()); rest = lambda l: ({k: cp.asnumpy(v) for k, v in l[0].items()}, *l[1:]); free = cp.get_default_memory_pool().free_all_blocks; P = {}
        for k, make in (("w0", lambda: G.surroundings(f"{ROUND}_w0")), ("o1", lambda: G.surroundings(f"{ROUND}_o1")), ("s1", lambda: G.storm(f"{who}_w1")), ("s2", lambda: G.storm(f"{who}_w2"))): P[k] = rest(make()); free()
        call = lambda names: [({k: cp.asarray(v) for k, v in P[n][0].items()}, *P[n][1:]) for n in names]; G.near = call(("s1", "s2")); G.calm(); near = [("w0", 2., ("w0",)), ("w1", 1., ("w0", "o1", "s1")), ("w2", .24, ("o1", "s1", "s2"))]          # w1 needs w0 as well: at its rim it goes over into it
    else: G = Weather(A["run"], near=who, fine=A.get("fine", "1") == "1"); G.calm(); call = lambda l: l; near = [(f"w{i + 1}", w, G.near[:i + 1]) for i, (_, w, _) in enumerate(G.near)]
    print(f"loaded {time.time() - t0:.0f} s", flush=True)
    G.near = []; print("pictures:", [k for k, _, _ in near], flush=True)
    for i in range(len(near) - 1, -1, -1):                       # the finest first; each is then laid into the next coarser one
        name, wide, G.near = near[i]; near[i] = (name, wide, None); G.near = call(G.near); col, hgt = np.empty((N, N, 3), np.float32), np.empty((N, N), np.float32); x = ((cp.arange(N, dtype=F4) + .5) / N - .5) * wide
        for y in range(0, N, ROWS):
            a, b = cp.meshgrid(x, -x[y:y + ROWS]); L, B = to_globe(a, b); c, h = G.colour(L.astype(F4), B.astype(F4)); c, h = last.into(a, b, c, h) if last else (c, h); col[y:y + ROWS], hgt[y:y + ROWS] = cp.asnumpy(c), cp.asnumpy(h); del a, b, L, B, c, h
        last = Finer(wide, col, hgt, near[i - 1][1] / N if i else 2 * np.pi / W); near_ and (later(name, s_(col)), later(f"height_{name}", hgt, 16)); print(f"{name}: {time.time() - t0:.0f} s, card {cp.get_default_memory_pool().total_bytes() / 1e9:.1f} GB", flush=True); G.near = []; cp.get_default_memory_pool().free_all_blocks()
    if globe_:
        G.near = []; col, hgt = np.empty((H, W, 3), np.float32), np.empty((H, W), np.float32); L = (cp.arange(W, dtype=F4) + .5) / W * 2 * np.pi - np.pi
        for y in range(0, H, 512):
            l, b = cp.meshgrid(L, np.pi / 2 - (cp.arange(y, y + 512, dtype=F4) + .5) / H * np.pi); c, h = G.colour(l, b)
            if last: p, q = to_plane(l, b); front = cp.cos(b) * cp.cos(l - np.radians(LC)) > 0; c, h = last.into(cp.where(front, p, 9.), q, c, h)
            col[y:y + 512], hgt[y:y + 512] = cp.asnumpy(c), cp.asnumpy(h)
        print(f"coloured {time.time() - t0:.0f} s", flush=True); later("height_all", hgt, 16)
        for i in range(1, 6): later(f"all_{i}", s_(half(col, 4 ** i)))
        for i in (1, 2, 3): later(f"height_{i}", half(hgt, 4 ** i), 16)
        later("all", s_(col))
    done()
if "wind" in ONLY:
    # u, v are speeds in the plane of the Mercator map; times cos(latitude) they are radii per unit of time on the globe. SLOW: how many seconds of film one unit takes, so that the rim of the great storm moves with about .015 radii a second
    SLOW = float(A.get("slow", 23.)); G = Weather(A["run"], ("u", "v")); l, b = cp.meshgrid((cp.arange(2048, dtype=F4) + .5) / 2048 * 2 * np.pi - np.pi, np.pi / 2 - (cp.arange(1024, dtype=F4) + .5) / 1024 * np.pi)
    for k in "uv": G.f[k] = haze(G.f[k], .0016 / G.dx, 2.); G.cap[k] = haze(G.cap[k], .0016 / G.cx, 2.)          # nothing finer than this picture can hold
    X, Y = G.at(l, b); c = cp.cos(b); e, n = look(G.f["u"], X, Y) * c, look(G.f["v"], X, Y) * c; ab = cp.abs(b); cap = S(ab, np.radians(62.5), np.radians(68.5)); up = cp.where(b > 0, 1., -1.).astype(F4)
    k = 2 * cp.tan((np.pi / 2 - ab) / 2); X = (k * cp.cos(l) + CAP * cp.where(b > 0, 1.5, .5)) / G.cx - .5; Y = (k * cp.sin(l) + CAP / 2) / G.cx - .5; f = 1 / (1 + k * k / 4); u, v = look(G.cap["u"], X, Y) * f, look(G.cap["v"], X, Y) * f          # the poles: turned from their own plane into east and north
    e, n = e * (1 - cap) + (-cp.sin(l) * u + cp.cos(l) * v) * cap, n * (1 - cap) - up * (cp.cos(l) * u + cp.sin(l) * v) * cap; e, n = cp.asnumpy(e) / SLOW, cp.asnumpy(n) / SLOW; top = float(max(np.abs(e).max(), np.abs(n).max())) * 1.001
    p = np.stack([.5 + e / top / 2, .5 + n / top / 2, np.full_like(e, .5)], -1); TODO.clear(); later("wind", p, 16); done(); json.dump(dict(vmax=top, seconds_per_unit=SLOW), open(f"{O}/wind.json", "w")); q = np.hypot((np.linspace(-np.pi, np.pi, 2048) - np.radians(LC))[None] / STORM[0], (np.linspace(np.pi / 2, -np.pi / 2, 1024) - np.radians(BC))[:, None] / STORM[1]); w = np.hypot(e, n)
    print(f"wind: fastest {top:.4f} radii per second of film; at the rim of the great storm {w[(q > .8) & (q < 1.1)].mean():.4f}, everywhere on average {w.mean():.4f}")
