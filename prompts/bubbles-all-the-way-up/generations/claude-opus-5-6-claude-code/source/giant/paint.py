"""From the stored weather to colour. Tuned without a new simulation: everything here takes a second or two.
Weather(run) loads out/giant/run_<run>; .colour(L, B) -> linear light 0 to 1 and height 0 to 1 at any longitudes, latitudes (radians, cupy)."""
import gc, json, os, sys, numpy as np, cupy as cp
from cupyx.scipy import fft as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from belts import *
F4 = cp.float32; _pool = cp.get_default_memory_pool(); _pool.set_limit(size=int(float(os.environ.get("CARD_GB", 7.3)) * 1e9))          # a place on a card is 8 GB (CARD_GB=0: no limit)
def _alloc(size):
    """when it gets tight, first give back what is only kept in reserve"""
    try: return _pool.malloc(size)
    except cp.cuda.memory.OutOfMemoryError: cp.fft.config.get_plan_cache().clear(); gc.collect(); _pool.free_all_blocks(); return _pool.malloc(size)
cp.cuda.set_allocator(_alloc)
KERNEL = cp.RawModule(code=r"""
__device__ __forceinline__ void cub(float t, float* w){ w[0]=-.5f*t+t*t-.5f*t*t*t; w[1]=1-2.5f*t*t+1.5f*t*t*t; w[2]=.5f*t+2*t*t-1.5f*t*t*t; w[3]=-.5f*t*t+.5f*t*t*t; }
extern "C" __global__ void look(const float* a, const float* X, const float* Y, float* o, long n, int nx, int ny){
  long id=(long)blockIdx.x*blockDim.x+threadIdx.x; if(id>=n) return; float x=X[id], y=Y[id]; int i=(int)floorf(x), j=(int)floorf(y); float p[4], q[4]; cub(x-i,p); cub(y-j,q); float s=0; for(int m=0;m<4;m++){ int r=j-1+m; r=r<0?0:r>=ny?ny-1:r; float t=0; for(int k=0;k<4;k++) t+=p[k]*a[(size_t)r*nx+((i-1+k)%nx+nx)%nx]; s+=q[m]*t; } o[id]=s; }
""").get_function("look")
def look(a, X, Y):
    o = cp.empty(X.shape, F4); n = X.size; KERNEL((int(-(-n // 256)) * 256,), (256,), (a, X.astype(F4).ravel(), Y.astype(F4).ravel(), o, np.int64(n), np.int32(a.shape[1]), np.int32(a.shape[0]))); return o
S = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(cp.clip((x - a) / (b - a), 0, 1))
def lin(c): c = np.asarray(c, float); return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): return cp.where(c < .0031308, 12.92 * c, 1.055 * cp.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
def ramp(x, knots): k = np.array([a for a, _ in knots]); c = lin([b for _, b in knots]); return cp.stack([cp.interp(x, cp.asarray(k), cp.asarray(c[:, i])) for i in range(3)], -1).astype(F4)
# dark stuff 0 to 1 in three hues: rust, grey-tan, blue-grey
WARM = [(-.1, (.93, .91, .86)), (.05, (.91, .875, .80)), (.20, (.87, .80, .69)), (.38, (.80, .69, .55)), (.56, (.71, .57, .43)), (.74, (.62, .46, .33)), (.92, (.53, .37, .26)), (1.15, (.43, .29, .21))]
DULL = [(-.1, (.92, .91, .87)), (.05, (.89, .87, .82)), (.20, (.83, .80, .73)), (.38, (.74, .69, .61)), (.56, (.64, .59, .51)), (.74, (.55, .50, .43)), (.92, (.46, .41, .35)), (1.15, (.37, .33, .29))]
COLD = [(-.1, (.86, .87, .87)), (.05, (.82, .84, .84)), (.20, (.74, .77, .78)), (.38, (.63, .67, .69)), (.56, (.52, .57, .60)), (.74, (.43, .48, .52)), (.92, (.35, .40, .45)), (1.15, (.27, .32, .37))]
RIM, WALL = float(os.environ.get("RIM", 1.05)), float(os.environ.get("WALL", .34))          # where the wall of the eye stands (1 = its calm rim) and how wide it is, in parts of the eye's radius
NEAR_END = float(os.environ.get("NEAR_END", .002 / (2 * np.pi)))          # close-ups: things finer than .002 radii are not made fainter any more
VEIL = float(os.environ.get("VEIL", .30))                         # thin clouds that wind over the eye
THREAD = float(os.environ.get("THREAD", .030))                     # close-ups: threads that the shear draws round the eye, layer beside layer
FRAY = float(os.environ.get("FRAY", .005))                        # how far these threads fray the rim of the eye, in parts of its radius
EDGE = float(os.environ.get("EDGE", .10))                         # the most that a fine line may differ from the haze round it: no outlines as on marbled paper
WISP = float(os.environ.get("WISP", .45))                         # how much of these threads there is outside the great storm
SOFT = float(os.environ.get("SOFT", .25))                         # close-ups: how much of its fine structure thin haze keeps (thick clouds keep all of it)
LOOSE = float(os.environ.get("LOOSE", .09))                       # how far the rim of the eye may follow the weather, in parts of its radius: 0 = a glass button, .2 = ragged bites
GRAIN = float(os.environ.get("GRAIN", 1.))                       # how strong the fine cloud texture is in the close-ups
TOPS = float(os.environ.get("TOPS", .11))                         # how strongly the light plays on the small cloud tops of the close-ups
GAIN = 1.36                                                      # the light at the storm takes away this much
EYE = [(62, 84, 104), (26, 38, 54)]                              # the clear depth in the eye of the great storm, at its edge and in its middle, as it should look in the finished picture
CALM = float(os.environ.get("CALM", 1.))                          # without round.py: 1 = quiet zones outside of the storm, 0 = as in the w1.png of 16:25
JOIN, RAG = tuple(float(x) for x in os.environ.get("JOIN", ".80,.96").split(",")), float(os.environ.get("RAG", .05))          # where the storm of near.py goes over into round.py (1 = its rim), and how ragged that line is
WOOL, LIGHT, HEAP = float(os.environ.get("WOOL", .052)), float(os.environ.get("LIGHT_", .22)), tuple(float(x) for x in os.environ.get("HEAP", ".16,.60").split(","))          # round the storm: threads along the wind; how much the light plays on small heaps of cloud; where such a heap begins and is full
def haze(a, reach, power, end=0.):
    """the finer a thing, the more the haze above the clouds takes from it: waves shorter than `reach` pixels lose strength with a gentle power, nothing is cut off. Below `end` pixels it takes no more (from near one looks through less air)"""
    z = cf.rfft2(a); ky = cp.fft.fftfreq(a.shape[0])[:, None]; kx = cp.fft.rfftfreq(a.shape[1])[None]; k2 = kx ** 2 + ky ** 2; z *= ((1 + k2 * reach ** 2) / (1 + k2 * end ** 2)) ** (-power / 2); return cf.irfft2(z, s=a.shape).astype(F4)
E3, N3, C3 = (cp.asarray(v, F4) for v in ((-np.sin(np.radians(LC)), np.cos(np.radians(LC)), 0), (-np.sin(np.radians(BC)) * np.cos(np.radians(LC)), -np.sin(np.radians(BC)) * np.sin(np.radians(LC)), np.cos(np.radians(BC))), (np.cos(np.radians(BC)) * np.cos(np.radians(LC)), np.cos(np.radians(BC)) * np.sin(np.radians(LC)), np.sin(np.radians(BC)))))          # right, up, middle of the close-ups (giant/FROM_SKIN.md)
def to_plane(L, B): p = cp.stack([cp.cos(B) * cp.cos(L), cp.cos(B) * cp.sin(L), cp.sin(B)], -1); k = 2 / cp.maximum(1 + p @ C3, 1e-3); return k * (p @ E3), k * (p @ N3)
def to_globe(a, b): s = a * a + b * b; p = (C3 * (4 - s)[..., None] + 4 * (E3 * a[..., None] + N3 * b[..., None])) / (4 + s)[..., None]; return cp.arctan2(p[..., 1], p[..., 0]), cp.arcsin(p[..., 2])
class Weather:
    """the whole globe, and if they are there the two close-ups in it: every place gets the finest that is known"""
    def __init__(s, run, fields=("brown", "white", "grain", "hue", "q"), near=True, fine=True, round_=None, parts=("w0", "o1")):
        s.fine = fine; s.f, s.about = s.load(run, fields); s.nx, s.ny = s.about["nx"], s.about["ny"]; s.dx = 2 * np.pi / s.nx; s.cap = s.rim = None; s.soften(s.f, s.dx); s.near = []; s.round = round_ if fine else None
        if s.round: cp.random.seed(11); z = cf.rfft2(cp.random.standard_normal((256, 256)).astype(F4)); k = cp.sqrt(cp.fft.fftfreq(256)[:, None] ** 2 + cp.fft.rfftfreq(256)[None] ** 2) * 36; s.rag = cf.irfft2(z * (k * k / (1 + k * k) ** 1.75).astype(F4), s=(256, 256)).astype(F4); s.rag /= float(s.rag.std())
        if os.path.exists(f"{ROOT}/out/giant/run_{run}_caps/about.json"): s.cap, a = s.load(run + "_caps", fields); s.cx = 2 * CAP / a["nx"]; s.soften(s.cap, s.cx)
        for k in parts if s.round else (): os.path.exists(f"{ROOT}/out/giant/run_{s.round}_{k}/about.json") and s.near.append(s.surroundings(f"{s.round}_{k}"))
        who = near if isinstance(near, str) else run          # near = the name of close-ups that were computed under another name
        for k in ("w1", "w2") if near and "brown" in fields else (): os.path.exists(f"{ROOT}/out/giant/run_{who}_{k}/about.json") and s.near.append(s.storm(f"{who}_{k}", fields)); cp.get_default_memory_pool().free_all_blocks()
        s.f["tops"] = cp.zeros((2, 2), F4)
    def storm(s, who, fields=("brown", "white", "grain", "hue", "q")):
        """one close-up of near.py: its fields, how wide it is, and that it holds the storm"""
        f, a = s.load(who, fields); d = a["wide"] / a["n"]; f["grain"] *= GRAIN; f["tops"] = s.tops(f, d); s.soften(f, d, NEAR_END); s.fine and s.finer(f, d)
        for m in ("b2", "w2", "h2"): j = max(int(.0011 / d) // 2 * 2, 1); f[m] = f[m][:a["n"] // j * j, :a["n"] // j * j].reshape(a["n"] // j, j, -1, j).mean((1, 3)) if a["n"] % j == 0 else f[m]
        return f, a["wide"], True
    def finer(s, f, d):
        """for the storm: which of its fine structure is crisp, what the haze leaves of it, and the threads"""
        f["crisp"] = S(haze(1 - cp.exp(-1.2 * cp.clip(f["white"], 0, 2)), .006 / d, 3.), .26, .72); f.update({m: haze(f[k], .0050 / d, 2.2) for k, m in (("brown", "b3"), ("white", "w3"), ("hue", "h3"))}); f["thread"] = f["grain"] - haze(f["grain"], .016 / d, 2.); f["thread"] /= float(f["thread"].std()) + 1e-9
    def surroundings(s, who):
        """what giant/round.py has made: everything round the storm. Its fine structure is finished as it is; the small heaps of cloud get their light and their shadow here (they are finer than the height map can hold)"""
        f, a = s.load(who, ("brown", "white", "hue", "grain", "heap")); air = cp.asarray(np.load(f"{ROOT}/out/giant/run_{who}/air.npy")).astype(F4); n, wide = a["n"], a["wide"]; d = wide / n; i = (cp.arange(n, dtype=F4) + .5) * air.shape[0] / n - .5; air = cp.concatenate([look(air, *cp.meshgrid(i, i[y:y + 1024])) for y in range(0, n, 1024)])
        g = f["grain"] - haze(f["grain"], .012 / d, 2.); g = cp.clip(g / float(g.std()), -3, 3); heap = f.pop("heap"); h = S(heap * (1 + .40 * g), HEAP[0], HEAP[1]); tall = h * (.40 + .45 * cp.tanh(1.2 * heap) + .16 * g)
        f["brown"] = f["brown"] + WOOL * air * g - .30 * h; f["hue"] = f["hue"] * (1 - .5 * h) + 1.2 * WOOL * air * g; f["white"] = cp.maximum(f["white"], 0) * (1 + .35 * air * g) + .95 * h
        tall += .13 * air * g; f["grain"] = f["grain"] * .8; del heap, air, g; z = cf.rfft2(tall); del tall; ky = cp.fft.fftfreq(n, d)[:, None].astype(F4) * 2 * np.pi; kx = cp.fft.rfftfreq(n, d)[None].astype(F4) * 2 * np.pi; k2 = kx ** 2 + ky ** 2; along = kx * .9993 + ky * .0378; z /= 1 + k2 * (.9 * d) ** 2; up = cf.irfft2(z * 1j * along, s=(n, n)).astype(F4) * .0005; f["shade"] = LIGHT * cp.tanh(-up); del up          # its slope towards the sun
        z /= 1 + k2 * .0005 ** 2; del k2; z *= cp.exp(1j * along * .0011); del along; dark = cf.irfft2(z, s=(n, n)).astype(F4); del z; f["shade"] -= .8 * LIGHT * cp.clip(dark - .8 * h, 0, 1); del dark, h          # and the shadow it throws away from the sun
        for k, m, r in (("brown", "b2", .008), ("white", "w2", .008), ("hue", "h2", .008)): j = max(int(.0011 / d) // 2 * 2, 1); f[m] = haze(f[k], r / d, 2.).reshape(n // j, j, -1, j).mean((1, 3))          # heights: only the large forms, else every line gets a bright and a dark side
        cp.get_default_memory_pool().free_all_blocks(); return f, wide, False
    def tops(s, f, dx):
        """the relief of the small cloud tops: bright towards the sun (which stands to the right, 2 degrees up), dark behind. Only what is finer than the height map can hold; the larger forms get their light from giant_look/look.py"""
        h = .8 * (1 - cp.exp(-1.2 * cp.clip(f["white"], 0, 2))) - .7 * cp.clip(f["brown"], 0, 1) + .05 * cp.clip(f["grain"], -3, 3); z = cf.rfft2(h); ky = cp.fft.fftfreq(h.shape[0], dx)[:, None].astype(F4) * 2 * np.pi; kx = cp.fft.rfftfreq(h.shape[1], dx)[None].astype(F4) * 2 * np.pi; k2 = kx ** 2 + ky ** 2; z *= 1j * (kx * .9993 + ky * .0378) * (1 - cp.exp(-k2 * .0016 ** 2)) / (1 + k2 * (2.2 * dx) ** 2) ** 1.0 / (1 + k2 * .0004 ** 2) ** .5; r = cf.irfft2(z, s=h.shape).astype(F4); return -r / (float(r.std()) * 2.2 + 1e-9)
    def soften(s, f, dx, end=0.):
        """finer things are fainter (haze lies over the clouds), and the relief (b2, w2, h2) knows only the larger forms: thin threads are colour, not mountains"""
        for k, m in (("brown", "b2"), ("white", "w2"), ("hue", "h2")):
            if k in f: f[k] = haze(f[k], .030 / dx, .30, end / dx); f[m] = haze(f[k], max(.0022, 2.5 * dx) / dx, 1.3)
    def load(s, run, fields): d = f"{ROOT}/out/giant/run_{run}"; return {k: cp.asarray(np.load(f"{d}/{k}.npy")).astype(F4) for k in fields}, json.load(open(f"{d}/about.json"))
    def at(s, L, B): return ((L + np.pi) / s.dx - .5) % s.nx, cp.log(cp.tan(np.pi / 4 + cp.clip(B, -1.5, 1.5) / 2)) / s.dx + s.ny / 2 - .5
    def fields(s, L, B):
        """all fields there. The poles come from a plane of their own (the Mercator map has no room for them), the surroundings of the great storm from the close-ups"""
        X, Y = s.at(L, B); r = {k: look(a, X, Y) for k, a in s.f.items() if k != "tops"}; cap = S(cp.abs(B), np.radians(62.5), np.radians(68.5))
        if s.cap and float(cap.max()) > 0:
            k = 2 * cp.tan((np.pi / 2 - cp.abs(B)) / 2); X = (k * cp.cos(L) + CAP * cp.where(B > 0, 1.5, .5)) / s.cx - .5; Y = (k * cp.sin(L) + CAP / 2) / s.cx - .5
            for q, a in s.cap.items(): r[q] = r[q] * (1 - cap) + look(a, X, Y) * cap
        r["tops"] = cp.zeros(L.shape, F4); r.update({"crisp": cp.ones(L.shape, F4), "b3": r["brown"], "w3": r["white"], "h3": r["hue"], "thread": cp.zeros(L.shape, F4)}) if s.fine and "white" in r else None; r["shade"], r["new"] = cp.zeros(L.shape, F4), cp.zeros(L.shape, F4)
        if s.near: a, b = to_plane(L, B); m = cp.maximum(cp.abs(a), cp.abs(b))
        for f, wide, storm in s.near:
            w = S(m, .455 * wide, .36 * wide)
            if storm and s.round: w = w * (1 - S(cp.hypot(a / STORM[0], b / STORM[1]) + RAG * look(s.rag, (a / .5 + .5) * 256 - .5, cp.clip((b / .5 + .5) * 256 - .5, 0, 255)), *JOIN))          # the storm keeps its own weather, the rest comes from round.py; the line between them is as ragged as clouds are
            if float(w.max()) > 0:
                got = {q: look(z, cp.clip((a / wide + .5) * z.shape[0] - .5, 0, z.shape[0] - 1), cp.clip((b / wide + .5) * z.shape[0] - .5, 0, z.shape[0] - 1)) for q, z in f.items()}
                if not storm: got.update({"b3": got["brown"], "w3": got["white"], "h3": got["hue"], "new": 1.})
                for q in r: r[q] = r[q] * (1 - w) + got.get(q, 0.) * w
        return r
    def height(s, L, B): return s.colour(L, B, True)
    def calm(s):
        """the outline of the storm's eye as the weather has made it, and the calm oval it is given: the one of flow.py (kind 0), on which skin/whirl.py is built too. Both as radius by angle (1440 of them) round the same middle, in half axes of the storm"""
        s.mid, s.rim = (.105, -.080), None; x0, y0 = s.mid; n, m = 1440, 900; p = cp.arange(m, dtype=F4) / m * .9; f = cp.arange(n, dtype=F4) * 2 * np.pi / n - np.pi; P, Q = cp.meshgrid(p, f); L, B = np.radians(LC) + (x0 + P * cp.cos(Q)) * STORM[0], np.radians(BC) + (y0 + P * cp.sin(Q)) * STORM[1]
        e = S(-s.fields(L.astype(F4), B.astype(F4))["hue"], .35, 1.15) * (1 - S(P, .60, .75)); own = cp.sqrt(2 * (e * P).sum(1) * (p[1] - p[0])); z = cf.rfft(own); own = cf.irfft(z * cp.exp(-(cp.arange(len(z)) / 14.) ** 2), n=n); s.rim = (own.astype(F4), (.372 + .034 * cp.cos(2 * f + .9) + .020 * cp.cos(3 * f + 2.1)).astype(F4))
    def oval(s, L, B):
        """place in the great storm: d0 = 1 at its rim, r = 1 at the calm rim of its eye; and where in the weather the clouds for this place are taken from: they move over by the little that the outline has been calmed"""
        if s.rim is None: s.calm()
        x = ((L - np.radians(LC) + np.pi) % (2 * np.pi) - np.pi) / STORM[0]; y = (B - np.radians(BC)) / STORM[1]; d0 = cp.sqrt(x * x + y * y); a, b = x - s.mid[0], y - s.mid[1]; d = cp.sqrt(a * a + b * b); t = (cp.arctan2(b, a) + np.pi) / (2 * np.pi) * 1440; i = t.astype(cp.int32); t = t - i; own, new = (z[i % 1440] * (1 - t) + z[(i + 1) % 1440] * t for z in s.rim)
        k = cp.where(d < new, own / new, 1 + (own - new) * (1 - S(d / new, 1., 2.7)) / cp.maximum(d, 1e-3)); return d0, d / new, (L + a * (k - 1) * STORM[0]).astype(F4), (B + b * (k - 1) * STORM[1]).astype(F4)
    def colour(s, L, B, only_height=False):
        d0, r, L_, B_ = s.oval(L, B); f = s.fields(L_, B_); up = 1 - 2 * S(cp.degrees(B), 24, 29)          # up: which way a high (bright) whirl turns there
        g = cp.clip(f["grain"], -3, 3)
        if s.fine:                                               # soft and sharp side by side: haze has no edges, only the tops of thick clouds are crisp; and round the eye the threads
            x, y = (L - np.radians(LC)) * np.cos(np.radians(BC)), B - np.radians(BC); live = cp.maximum(1 - S(d0, 1.12, 1.40), .55 * S(-x, .10, .17) * S(y, -.02, .05) * (1 - S(y, .17, .24))); live = live * 0 + 1 if s.round or CALM == 0 else live; t = SOFT * (.4 + .6 * live) + (1 - SOFT) * f["crisp"] * (.08 + .92 * live); t = t * (1 - f["new"]);          # live: the storm and its wake; everywhere else it is quiet
            wisp = 1. if s.round else WISP; ring = S(r, .92, 1.02) * (wisp + (1 - wisp) * (1 - S(d0, .86, 1.12))); g_ = cp.clip(f["thread"], -3, 3); r = r + FRAY * g_ * S(r, .75, .95); fine = lambda d, k: k * cp.tanh(d / k) * t; f["tops"] = f["tops"] * t; f.update({k: f[m] + fine(f[k] - f[m], EDGE * j) for k, m, j in (("brown", "b3", 1.), ("white", "w3", 1.6), ("hue", "h3", 2.))}); f["brown"] = f["brown"] + THREAD * ring * g_; f["hue"] = f["hue"] + 1.2 * THREAD * ring * g_
        w = 1 - cp.exp(-1.2 * cp.clip(f["white"], 0, 2)); b = f["brown"]; hue = f["hue"]; b2, h2 = f["b2"], f["h2"]; big = 1 - S(d0, 1.0, 1.35); own = S(-hue, .35, 1.15)
        veil = cp.clip(.92 - b, 0, .5); q = big * S(-hue, .30, .95); b = b * (1 - q) + .24 * q; hue = hue * (1 - q) - .14 * q; q = big * S(-h2, .20, .80); b2 = b2 * (1 - q) + .24 * q; h2 = h2 * (1 - q) - .14 * q          # what the eye has lost to the clouds round it becomes cloud
        lo, hi = 1 - S(r, 1 - LOOSE, 1.0 + .2 * LOOSE), 1 - S(r, 1.0 - .2 * LOOSE, 1 + LOOSE); eye = lo + (hi - lo) * own; hole = 1 - S(r, RIM - WALL / 2, RIM + WALL / 2); deep = 1 - S(r + .05 * (cp.tanh(g) + 2.5 * (veil - .1)), .08, .95)          # one outline for both: the middle of the wall lies where the colour turns blue
        spot = cp.tanh(f["q"] * up / 38.) * (1 - big); arm = big * (1 - eye); b = b + arm * (.75 * cp.maximum(b - .10, 0)) + g * (.030 + .032 * cp.clip(b, 0, 1)) - .15 * spot; hue = cp.clip(hue * (1 + .5 * arm) + .06 * g + .18 * spot, -1, 1)
        hgt = cp.clip(.72 + (.075 + .16 * big) * (.45 - 1.1 * b2 + (.35 + .4 * big) * (1 - cp.exp(-1.2 * cp.clip(f["w2"], 0, 2))) + .35 * cp.clip(h2, -1, 0) + .25 * spot), .30, 1); hgt = hgt * (1 - hole) + .04 * hole          # the clouds themselves are nearly flat; only the eye is a deep hole with a flat floor
        if only_height: return hgt
        warm, cold = cp.clip(hue, 0, 1)[..., None], cp.clip(-hue, 0, 1)[..., None]; c = ramp(b, DULL) * (1 - warm - cold) + ramp(b, WARM) * warm + ramp(b, COLD) * cold
        m = (.62 * w)[..., None]; c = c * (1 - m) + cp.asarray(lin((.935, .92, .875)), F4) * m; c = c * ((1 + .030 * g) * (1 + TOPS * cp.tanh(f["tops"])) * cp.exp(f["shade"]))[..., None]; e, m = eye[..., None], deep[..., None]; blue = (cp.asarray(lin(np.array(EYE[0]) / 255.) * GAIN, F4) * (1 - m) + cp.asarray(lin(np.array(EYE[1]) / 255.) * GAIN, F4) * m) * (1 + .045 * g + .55 * veil)[..., None]; m = (VEIL * S(g + 2.5 * veil, .2, 2.4) * S(r, .25, .95))[..., None]; blue = blue * (1 - m) + cp.asarray(lin((.60, .66, .69)), F4) * m; return cp.clip(c * (1 - e) + blue * e, 0, 1), hgt
    def lit(s, L, B, sun, foot=.0016, relief=.0055, pit_=.011):
        """colour, and what the height of the clouds does to the light: the same formula as globe() in giant_look/look.py, so that a quick look shows what the film will show. foot = width of a pixel in radii"""
        c, h = s.colour(L, B); p = cp.stack([cp.cos(B) * cp.cos(L), cp.cos(B) * cp.sin(L), cp.sin(B)], -1); m0 = p @ sun; T = sun - p * m0[..., None]; T /= cp.linalg.norm(T, axis=-1, keepdims=True); high = lambda h: h * relief - (1 - S(h, .05, .245)) * pit_
        def at(d): q = p + T * d; q /= cp.linalg.norm(q, axis=-1, keepdims=True); return high(s.height(cp.arctan2(q[..., 1], q[..., 0]), cp.arcsin(cp.clip(q[..., 2], -1, 1))))
        day = lambda m: cp.maximum((.5 * (m + cp.sqrt(m * m + .11 ** 2)) - .0095) / .9905, 0) ** 1.05; h0 = high(h); pit = 1 - S(h, .13, .25); low = cp.maximum(1 - .6 * S(m0, .12, .75), pit * .9); e = max(foot * 1.6, .0028); x = (at(-e) - at(e)) / e * .5 + (at(-.014) - at(.014)) * .5 / .014 * 1.6; m1 = m0 + x / (cp.abs(x) / .30 + 1) * low; most = part = 0; D = (.004, .009, .014, .020, .027, .037, .052)
        for d in D: x = S((at(d) - h0 - cp.maximum(m0, .015) * d) / (pit * pit_ * .45 + relief * .30), 0, 1); most = cp.maximum(most, x); part = part + x / len(D)
        dark = (most * (1 - pit) + cp.minimum(part * 1.5, 1) * pit) * low * (.60 + .28 * pit); return c, day(m1) / cp.maximum(day(m0), 1e-4) * (1 - dark) * (1 - .35 * pit)
