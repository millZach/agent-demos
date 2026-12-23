"""Shapes and colours of the ground on our way, as functions of place, and the files made from them. System Python. Run through walk/build.py."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "24")
import argparse, math, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "land"), str(ROOT / "walk")]
import numpy as np
import shape as S, mesh as M, noise as N, keep, world, route as R
fbm, fbm3, smooth, mix = N.fbm2, N.fbm3, S.smooth, M.mix; BONE, WET = M.BONE, M.WET; BLACK = np.array([.040, .034, .034]); MUD = np.array([.150, .120, .093])
CELL = {"slab": .003, "lip": .004, "edge": .004, "rock": .008, "ground": .008, "rim_near": .004, "rim_ring": .012, "stone_hand_left": .0018, "stone_hand_right": .0018, "floor": .0064}          # size of the squares each part is built with; other parts tell it themselves
def small(k, v): v = np.asarray(v); return v.astype("f4") if k in ("co", "place") else v if v.dtype.kind in "iub" else (np.sqrt(np.clip(v, 0, 1)) * 65535 + .5).astype("u2") if k == "col" else (np.clip(v, 0, 1) * 255 + .5).astype("u1")          # colours and weights as small whole numbers, they need no more
def pack(name, parts, more=None):
    """parts: {mesh name: dict(co=points, face=squares, col=, wet=, ...)}. The full build goes to out/walk/full_<name>.npz, the thinned one, which the film loads, to tex/."""
    f = ROOT / "out" / "walk" / f"full_{name}.npz"; f.parent.mkdir(parents=True, exist_ok=True); keep.savez(f, **{f"{n}/{k}": small(k, v) for n, d in parts.items() for k, v in d.items()}, **(more or {})); thin(name)
def full(name):
    z = np.load(ROOT / "out" / "walk" / f"full_{name}.npz"); parts, more = {}, {}
    for k in z.files:
        n, _, a = k.partition("/"); v = z[k]
        if n in ("some", "grit", "cover", "cover_at", "beard", "feet") or not a: more[k] = v
        else: parts.setdefault(n, {})[a] = (v / 65535.0) ** 2 if v.dtype == np.uint16 else v / 255.0 if v.dtype == np.uint8 else v
    return parts, more
def thin(name):
    import slim
    t = time.time(); parts, more = full(name); out = {}; a = b = 0
    for n, d in parts.items():
        if n in ("rim_near", "rim_ring"): m = joint(d["co"]); d["hold"] = ((m > .012) if n == "rim_ring" else (m < .055)) * 1.0          # where the two lie over each other their borders must not draw back
        cell = CELL.get(n) or float(np.median(np.linalg.norm(d["co"][d["face"][:5000, 0]] - d["co"][d["face"][:5000, 1]], axis=1))); q, (n0, n1, _) = slim.part(d, cell, t0=17.0 if name.rstrip("dn") in ("pool", "stones") else 6.0); a += n0; b += n1; print(f"    {n}: {n0} to {n1} points", flush=True); out |= {f"{n}/{k}": small(k, v) for k, v in q.items() if k in ("co", "face", "tri", "col") or np.max(v) > .004}
    if name.rstrip("dn") == "pool": skirt(out)
    f = ROOT / ("out/walk" if name[-1] in "dn" or DRY else "tex") / f"walk_{name}{'n' if DRY else ''}.npz"; keep.savez(f, **out, **more);          # a name with a d or n at its end is a draft
    print(f"{f.name}: {a} points thinned to {b} ({100 * b / max(a, 1):.0f} %), {f.stat().st_size / 2**20:.0f} MB, {time.time() - t:.0f} s", flush=True)
DRY = "--dry" in sys.argv          # python walk/slim.py pool --dry: into out/walk/walk_pooln.npz, to look at first
def joint(P):
    """How far inside the finely made part of the pool's edge (rim.NEAR) a point lies; less than 0 outside."""
    return np.minimum(np.minimum(P[:, 0] - .55, 6.25 - P[:, 0]), np.minimum(P[:, 1] - 28.45, 32.05 - P[:, 1]))
def skirt(out, wide=.030, low=.004):
    """The ring's border goes on for 3 cm under the finely made part, a little lower, so that no eye finds a slit between the two."""
    P = out["rim_ring/co"].astype(float); Q = out["rim_ring/face"]; fs = [out["rim_ring/" + k] for k in ("face", "tri") if "rim_ring/" + k in out]; e = np.concatenate([np.stack([q, np.roll(q, -1, 1)], -1).reshape(-1, 2) for q in fs]).astype("i8"); k = e.min(1) * len(P) + e.max(1); _, i, c = np.unique(k, return_index=True, return_counts=True); e = e[i[c == 1]]; m = joint(P); e = e[(m[e] > .012).all(1) & (m[e] < .07).all(1)]
    v = np.unique(e); p = P[v]; go = np.stack([(p[:, 0] - .55 < .06) * 1.0 - (6.25 - p[:, 0] < .06), (p[:, 1] - 28.45 < .06) * 1.0 - (32.05 - p[:, 1] < .06), 0 * p[:, 0] - low / wide], -1) * wide; new = np.full(len(P), -1); new[v] = len(P) + np.arange(len(v)); q = np.stack([e[:, 1], e[:, 0], new[e[:, 0]], new[e[:, 1]]], -1).astype(Q.dtype)
    for k in [k for k in out if k.startswith("rim_ring/") and k.split("/")[1] not in ("co", "face", "tri")]: out[k] = np.concatenate([out[k], out[k][v]])
    out["rim_ring/co"] = np.concatenate([out["rim_ring/co"], (p + go).astype("f4")]); out["rim_ring/face"] = np.concatenate([Q, q]); print(f"    skirt: {len(q)} squares under the joint", flush=True)
def spread(lo, hi, step, n=20001):
    """Points from lo to hi whose distance follows step(x)."""
    x = np.linspace(lo, hi, n); c = np.concatenate([[0], np.cumsum(np.diff(x) / step(.5 * (x[1:] + x[:-1])))]); return np.interp(np.linspace(0, c[-1], int(c[-1]) + 2), c, x)
def looks(x, y, z, d):
    """What the lead's own floor looks like here: colour, frost, wet, rubble. Same code path as land/mesh.py ground()."""
    P = np.stack([x, y, z], -1); n = M.normals(P); c, fr, wet = M.dress(P, n, d); rb, _ = M.rubble(x, y, d); r = np.hypot(x - 4, y - 35) - S.pool_r(x, y); c = mix(c, BONE * .92, smooth((3.6 - np.abs(r)) / .6) * (d["ledge"] < 0)); return P, n, c, fr, wet, rb
def pool_grid(px):
    """Points around the pool: rows walk outwards from the middle, columns go round, both finest where we crouch."""
    aN = math.atan2(30.1 - 35, 3.08 - 4); E = np.array([3.05, 29.9, -4.2])
    def da(q): Q = np.stack([4 + 5 * np.cos(aN + q), 35 + 5 * np.sin(aN + q), np.full(q.shape, -6.4)], -1); return np.clip(np.linalg.norm(Q - E, axis=1) / 960 * .95, .0026, .0105) * px / 5
    a = aN + spread(-math.pi, math.pi, da)[:-1]; ro = np.concatenate([spread(-4.69, -.62, lambda v: np.interp(v, [-4.7, -1.6, -.62], [.10, .030, .0075]) * px), spread(-.62, 1.95, lambda v: 0 * v + .0029 * px)[1:], spread(1.95, 3.45, lambda v: np.interp(v, [1.95, 3.4], [.0032, .0085]) * px)[1:]])
    A, O = np.meshgrid(a, ro); rad = S.pool_r(4 + np.cos(a), 35 + np.sin(a))[None] + O; return 4 + np.cos(A) * rad, 35 + np.sin(A) * rad
def pool_skin(x, y):
    """Shape and colours of the pool's rim on any grid of points."""
    R.FINE = True; z, d = S.height(x, y, True, loose=False); P, n, c, fr, wet, rb = looks(x, y, z, d); _, w = R.bank(x, y, True); up = z - R.WATER; r = w["r"]; steep = smooth((.80 - n[..., 2]) / .30); inside = smooth((3.0 - r) / .7)
    # what it is made of
    f1, f2, f3 = fbm(x, y, .8, 5, 641), fbm(x, y, .16, 5, 642), fbm3(P.reshape(-1, 3), .09, 5, 643, .6).reshape(z.shape); rk, cl = w["rock"] * 1.0, w["clay"] * 1.0; mud = np.clip(1 - rk - cl, 0, 1); lam = fbm3(P.reshape(-1, 3) * np.array([.25, .25, 1.0]), .035, 4, 644, .6).reshape(z.shape)
    face = BONE * np.array([.86, .82, .78]) * (1 + .20 * lam + .16 * f3)[..., None]; clay = mix(c, face, steep * inside); mudc = mix(MUD, BONE * np.array([.56, .57, .60]), smooth((up - .13 + .06 * f1) / .10)) * (1 + .22 * f2 + .16 * f3)[..., None]; rock = BLACK * (1 + .35 * f3 + .5 * smooth((w["rid"] - .5) * 2))[..., None]
    dust = smooth((n[..., 2] - .80) / .15) * smooth((up - .075 - .05 * f1) / .07) * smooth(.55 + 1.1 * f2 - .6 * w["crack"]); rock = mix(rock, BONE * .66, dust * .72); k = clay * cl[..., None] + mudc * mud[..., None] + rock * rk[..., None]
    k = mix(k, k * np.array([.30, .27, .25]), w["crack"] * cl * inside * .85)
    # how far the water climbs into it, and the pale lines that older levels left
    climb = (.085 + .055 * f1 + .030 * f2) * (1 - .62 * rk) + .03 * mud; damp = smooth((climb - up) / (.030 + .012 * rk)); wide = smooth((climb + .10 + .05 * f1 - up) / .12) * .55; line = lambda h, s: np.exp(-((up - h) / s) ** 2); salt = np.clip(line(climb + .012, .007) * smooth(.45 + 1.6 * f2) + .55 * line(climb + .075 + .02 * f1, .006) * smooth(.3 + 1.8 * f2) + .30 * line(.24 + .03 * f1, .008) * smooth(.2 + 1.8 * f2), 0, 1) * (1 - .35 * mud) * (up > .004)
    k = mix(k, k * np.array([.58, .55, .53]), wide * inside); k = mix(k, k * np.array([.45, .43, .42]), damp); k = mix(k, np.array([.64, .60, .54]), salt * .62 * inside); rim = np.exp(-(np.clip(up, 0, 9) / .010) ** 2); k = mix(k, k * .55, rim * (up > -.01))
    deep = np.clip(-up, 0, None); silt = (up < 0) * smooth((n[..., 2] - .72) / .2) * np.exp(-deep / .22) * smooth(.6 + 1.3 * f2); k = mix(k, MUD * .62, silt * .8 * rk); k = np.where((up < 0)[..., None], k * np.exp(-deep[..., None] * np.array([13., 11., 10.])), k)
    wetn = np.maximum(np.maximum(wide * .45 * inside, damp), wet * (1 - inside)); wetn = np.where(up < 0, .55, wetn); mine = inside * np.maximum(np.maximum(rk, mud), np.maximum(steep, .9 * damp))
    return dict(co=P, col=np.clip(k, .0002, .85), wet=wetn, frost=fr * (1 - inside), rubble=rb * (1 - inside), mine=mine, rocky=rk * inside)
def pool(px): t = time.time(); x, y = pool_grid(px); pack("pool", dict(pool=pool_skin(x, y))); print(f"pool {time.time() - t:.0f} s")

# ---------------------------------------------------------------- stones of the rim
# x, y, half sizes along, across, up, turn (degrees), seed, height of the top above the water, grid
BIG = [("a", 1.58, 30.62, .27, .20, .21, 70, 7, .14, 110), ("b", 4.62, 30.28, .24, .30, .24, 12, 8, .20, 110), ("c", 2.02, 29.60, .16, .13, .13, 40, 9, .37, 80), ("d", 4.33, 29.86, .15, .19, .15, -10, 10, .33, 80), ("e", .72, 31.02, .34, .27, .30, -20, 12, .21, 90),
       ("f", 5.55, 30.72, .30, .22, .24, 35, 13, .17, 90), ("g", 6.75, 31.35, .42, .33, .36, 60, 14, .30, 90), ("h", -.62, 33.2, .30, .36, .30, 5, 15, .22, 70), ("i", 8.72, 34.3, .36, .28, .30, 80, 16, .16, 70), ("j", 7.6, 38.2, .46, .34, .36, 25, 17, .28, 80), ("k", 4.6, 39.72, .33, .26, .28, -40, 18, .18, 80), ("l", 2.55, 39.45, .28, .38, .28, 15, 19, .24, 80), ("m", -.1, 37.55, .40, .30, .34, -65, 20, .26, 80)]
def ball(n):
    """The lead's ball with its six sides sewn together, so no seam shows in the light."""
    import stones as ST
    D, Q = ST.ball(n); _, i, j = np.unique(np.round(D, 6), axis=0, return_index=True, return_inverse=True); return D[i], j.reshape(-1)[Q]
def boulder(seed, n, a, b, c):
    """A block of black rock, split along joints, worn on its edges."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(700 + seed); D, Q = ball(n); ax = np.eye(3) + r.normal(0, .13, (3, 3)); more = r.normal(size=(r.integers(9, 15), 3)); nn = np.concatenate([ax, -np.eye(3) + r.normal(0, .15, (3, 3)), more]); nn /= np.linalg.norm(nn, axis=1, keepdims=True); d = np.concatenate([r.uniform(.80, .96, 6), r.uniform(.90, 1.22, len(more))]); co = D @ nn.T; dist = d / np.maximum(co, 1e-3); dist[co < .02] = 9; o = np.sort(dist, 1); edge = np.exp(-((o[:, 1] - o[:, 0]) / .055) ** 2)
    k = r.uniform(26, 40); w = np.exp(-k * (dist - o[:, :1])); rad = (dist * w).sum(1) / w.sum(1) - .5 / k; P = D * rad[:, None] * np.array([a, b, c]); m = (a + b + c) / 3; q = P + 3.7 * seed; s = r.normal(size=(int(260 + 200 * r.random()), 3)); s /= np.linalg.norm(s, axis=1, keepdims=True); _, i = cKDTree(s).query(D); t = r.normal(size=s.shape); big, mid, fin = fbm3(q, m * .9, 4, 651, .5), fbm3(q, m * .28, 5, 652, .58), fbm3(q, .030, 4, 653, .6)
    chips = ((D - s[i]) * t[i]).sum(1) * smooth((fbm3(q, m * .5, 3, 654) + .12) / .2); lay = q @ np.array([.12, .20, .97]); beds = np.abs((lay / (.055 + .02 * r.random()) + 1.2 * big) % 1 - .5); off = m * (.075 * big + .050 * mid + .16 * chips - .07 * edge * smooth((mid + .15) / .3)) + .0028 * fin - .0035 * np.exp(-(beds / .05) ** 2) * smooth((mid + .1) / .3); return P + D * off[:, None], Q, edge, big, mid, fin
def _normals(P, Q): n = np.zeros_like(P); f = np.cross(P[Q[:, 2]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 1]]); [np.add.at(n, Q[:, j], f) for j in range(4)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
def wet_black(P, nrm, col, dust, b, c, a):
    """Water line on black rock: wet and shining below, a dark damp band above it, thin pale lines where the water stood before."""
    up = P[:, 2] - R.WATER; climb = .026 + .016 * fbm3(P, .16, 4, 655) + .006 * c; damp = smooth((climb - up) / .006); wide = smooth((climb + .030 + .015 * a - up) / .025); line = lambda h, s: np.exp(-((up - h) / s) ** 2); salt = (line(climb + .007, .0035) * smooth(.45 + 1.6 * b) * .8 + line(climb + .036 + .014 * a, .003) * smooth(.25 + 1.8 * c) * .45) * (up > .004); col = mix(col, BONE * .60, dust * (1 - wide)); col = mix(col, col * .55, wide); col = mix(col, col * .55, damp); col = mix(col, np.array([.60, .56, .50]), salt * .5); silt = (up < 0) * smooth((nrm[:, 2] - .7) / .25); col = mix(col, MUD * .5, silt * .5); return col, np.where(up < 0, .6, np.maximum(damp, .45 * wide))
def boulders():
    out = {}
    import rim
    for side in rim.SLABS: out["stone_hand_" + side] = rim.hand_stone(side)
    keep.savez(ROOT / "tex" / "walk_level_hands.npz", **rim.LEVEL)
    for name, x, y, a, b, c, turn, seed, top, n in BIG:
        P, Q, edge, big, mid, fin = boulder(seed, n, a, b, c); g = math.radians(turn); C, s = math.cos(g), math.sin(g); P = np.stack([P[:, 0] * C - P[:, 1] * s, P[:, 0] * s + P[:, 1] * C, P[:, 2]], -1); near = np.hypot(P[:, 0], P[:, 1]) < .05; z0 = np.sort(P[near & (P[:, 2] > 0), 2])[-20:].mean(); P += np.array([x, y, R.WATER + top - z0]); nrm = _normals(P, Q); up = P[:, 2] - R.WATER; col = BLACK * (1.05 + .35 * mid + .35 * fin + .3 * edge)[:, None]; dust = smooth((nrm[:, 2] - .62) / .3) * smooth(.30 + 1.6 * mid + .8 * big - .5 * edge) * .9
        crust = smooth((fbm3(P, .07, 4, 656 + seed) - .20) / .06) * smooth((up - .10) / .05) * smooth((nrm[:, 2] + .1) / .5); col = mix(col, np.array([.20, .18, .15]), crust * .35); rust = smooth((fbm3(P + 5, .16, 5, 657 + seed) - .30) / .14) * smooth((up - .10) / .05); col = mix(col, np.array([.115, .062, .040]), rust * .55); col, wet = wet_black(P, nrm, col, dust, mid, fin, big); one = np.ones(len(P)); out["stone_" + name] = dict(co=P, face=Q.astype("i4"), col=np.clip(col, .0002, .8), wet=wet, mine=one, rocky=one)
    return out
def on_ground(x, y):
    import rim
    R.FINE = True; return S.height(x, y, loose=False) - rim.sunk(x, y)
def stones(px):
    """Big ones as their own meshes, the rest as places for the lead's twelve broken shapes."""
    t = time.time(); big = boulders(); r = np.random.default_rng(31); sets = []; free = lambda x, y, m: (np.min([np.hypot(x - q[1], y - q[2]) - max(q[3], q[4]) * m for q in BIG], 0) > 0) & ~np.any([(np.abs(x - c) < .42) & (np.abs(y - 30.26) < .42) for c in (2.52, 3.86)], 0)
    for lo, hi, n, zone in ((.004, .012, 26000, 1.7), (.010, .035, 9000, 2.6), (.03, .10, 5200, 99), (.09, .24, 900, 99)):
        if zone < 9: a, d = r.uniform(0, 6.283, n), zone * np.sqrt(r.random(n)); x, y = 3.05 + d * np.cos(a), 29.75 + d * np.sin(a)
        else: a, d = r.uniform(0, 6.283, n), r.uniform(4.0, 7.7, n); x, y = 4 + d * np.cos(a), 35 + d * np.sin(a)
        q, w = R.bank(x, y, False); g = fbm(x, y, .7, 4, 661); foot = np.exp(-(np.clip(w["d"], -2, 9) / .30) ** 2) * (w["d"] < .1); shoreline = np.exp(-((w["r"] - .10) / .30) ** 2); ring = np.exp(-((w["r"] - 1.5) / .8) ** 2); clear = 1 - .92 * R.nearby(x, y, 3.05, 28.9, .75); keepit = np.clip(.05 + .75 * foot + .45 * shoreline + .30 * ring, 0, 1) * smooth((g + .22) / .4) * clear * (w["r"] > -.35) * (1 - .8 * w["ramp"]); k = (r.random(n) < keepit) & free(x, y, .95 if hi > .05 else .7); x, y = x[k], y[k]; s = (lo ** -1.5 + r.random(len(x)) * (hi ** -1.5 - lo ** -1.5)) ** (-1 / 1.5); sets.append((x, y, s)); print(f"  {lo}-{hi} m: {len(x)}", flush=True)
    top = []
    for side in R.HANDS:
        P = big["stone_hand_" + side]["co"]; Q = big["stone_hand_" + side]["face"]; nn = _normals(P, Q); ok = (nn[:, 2] > .85) & (P[:, 2] > R.WATER + .06); T = P[ok]; m = r.integers(0, len(T), 2600); T = T[m]; h = R.HANDS[side]; g = fbm(T[:, 0], T[:, 1], .10, 4, 663); q = r.random(len(T)) < .16 * smooth((g + .05) / .25) * smooth((np.hypot(T[:, 0] - h[0], T[:, 1] - h[1]) - .05) / .08); T = T[q]; top.append((T, np.clip(.0022 * r.pareto(1.6, len(T)) + .0022, 0, .016)))
    x, y, s = (np.concatenate([q[i] for q in sets] + [t[0][:, i] if i < 2 else t[1] for t in top]) for i in range(3)); n = len(x); z = np.concatenate([on_ground(x[:n - sum(len(t[0]) for t in top)], y[:n - sum(len(t[0]) for t in top)])] + [t[0][:, 2] for t in top]); dry = (z > R.WATER + .003) | (z + .6 * s < R.WATER - .008); print(f"  {int((~dry).sum())} stones that stood in the water left out", flush=True); x, y, s, z = x[dry], y[dry], s[dry], z[dry]; n = len(x); D = np.hypot(x - 3.05, y - 29.9); pxl = s * 960 / np.sqrt(D ** 2 + 4); lod = np.where(pxl > 34, 0, np.where(pxl > 7, 1, 2)); rot = np.stack([np.where(r.random(n) < .2, r.uniform(.4, 1.4, n), r.normal(0, .2, n)), r.normal(0, .18, n), r.uniform(0, 6.283, n)], -1); sc = s[:, None] * .5 * np.stack([np.ones(n), r.uniform(.72, 1.1, n), r.uniform(.65, 1.1, n)], -1); pale = r.random(n) < np.where(s < .02, .55, .16)
    pack("stones", big, {"some/co": np.stack([x, y, z + s * r.uniform(-.06, .14, n)], -1).astype("f4"), "some/rot": rot.astype("f4"), "some/scale": sc.astype("f4"), "some/kind": r.integers(0, 12, n).astype("i4"), "some/lod": lod.astype("i4"), "some/pale": pale.astype("i4")}); print(f"stones {n} small, {time.time() - t:.0f} s")
# ---------------------------------------------------------------- what floats, and the rings
def outline(P, Q):
    """Where a stone breaks the water: its corners in order."""
    a, b = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]]]).T; za, zb = P[a, 2] - R.WATER, P[b, 2] - R.WATER; k = za * zb < 0; t = (za[k] / (za[k] - zb[k]))[:, None]; q = (P[a[k]] * (1 - t) + P[b[k]] * t)[:, :2]
    if len(q) < 3: return None
    c = q.mean(0); return q[np.argsort(np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]))]
def film(px):
    """Pictures from above for the water, three sizes. walk_film_*.png: thin grey skin of dust, lean of the surface where it climbs at its edges. walk_deep_*.png: depth of the water, white = half a metre. And walk_float.npz: the flakes and threads."""
    import cv2
    t = time.time(); L = {**np.load(ROOT / "tex" / "walk_level.npz"), **np.load(ROOT / "tex" / "walk_level_hands.npz")}; z = full("stones")[0]; rim = [outline(d["co"], d["face"]) for n, d in z.items() if "hand" not in n]
    def layer(n, x, y, out): x0, y0, dx = L[n + "_at"]; f = lambda A, o: cv2.remap(A, ((x - x0) / dx).astype("f4"), ((y - y0) / dx).astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=o); return f(L[n], out), f(np.minimum(L[n + "_deep"], 2), 2.0)
    def look(x0, y0, w, h, dx):
        y, x = np.meshgrid(y0 + (np.arange(int(round(h / dx))) + .5) * dx, x0 + (np.arange(int(round(w / dx))) + .5) * dx, indexing="ij"); a, da = layer("ring", x, y, -9.); b, db = layer("near", x, y, -9.); xa, ya, da_ = L["near_at"]; m = (x > xa + .05) & (y > ya + .05) & (x < xa + (L["near"].shape[1] - 1) * da_ - .05) & (y < ya + (L["near"].shape[0] - 1) * da_ - .05); s, d = np.where(m, b, a), np.where(m, db, da)
        for q in ("hand_left", "hand_right"): c, dc = layer(q, x, y, -9.); s, d = np.maximum(s, c), np.minimum(d, dc)
        land = (s > 0).astype("u1"); big = np.zeros_like(land); [cv2.fillPoly(big, [np.round((q - [x0, y0]) / dx - .5).astype("i4")], 1) for q in rim if q is not None]; D = cv2.distanceTransform(1 - (land | big), cv2.DIST_L2, 5) * dx; E = cv2.distanceTransform(1 - big, cv2.DIST_L2, 5) * dx; return x, y, (land | big), D, np.where(big > 0, 0, np.minimum(d, E * 2.2 + .01))
    for name, x0, y0, w, h, dx in (("close", 2.30, 29.40, 1.8, 1.92, .0008), ("near", 1.2, 29.2, 4.0, 3.2, .004), ("far", -1.6, 29.2, 11.2, 11.2, .014)):
        x, y, land, D, deep = look(x0, y0, w, h, dx); deep = cv2.GaussianBlur(deep.astype("f4"), (0, 0), max(.004 / dx, .6)); g1, g2 = fbm(x, y, .45, 4, 671), fbm(x, y, .09, 5, 672, .6); eye = smooth((np.hypot(x - 3.19, y - 30.6) - .55) / .12); F = np.exp(-(D / (.004 + .014 * smooth((g1 + .1) / .4))) ** 1.4) * np.clip(.35 + 1.1 * g2, 0, 1) * (land < 1) * (.10 + .90 * eye); s_ = max(.0020, 1.2 * dx); still = smooth((np.hypot(x - 3.19, y - 30.5) - 1.0) / .25); hgt = cv2.GaussianBlur((np.exp(-D / max(.0035, 1.6 * dx)) * .0013 * still).astype("f4"), (0, 0), 2.2); gy, gx = np.gradient(hgt, dx); im = np.stack([F, np.clip(.5 - gx, 0, 1), np.clip(.5 - gy, 0, 1)], -1)
        for q, w in ((f"walk_film_{name}.png", im[::-1, :, ::-1]), (f"walk_deep_{name}.png", np.clip(deep[::-1] / .5, 0, 1))): cv2.imwrite(str(ROOT / "tex" / f"new_{q}"), (w * 65535).astype("u2")); os.replace(ROOT / "tex" / f"new_{q}", ROOT / "tex" / q)
        print(f"  water {name}: {im.shape[1]} x {im.shape[0]}, {time.time() - t:.0f} s", flush=True)
    import signs; signs.build(new=True)
    # rafts: thin curved lines along the rim and in its corners, nothing on the open water under our eyes
    dx = .002; x, y, land, D, _ = look(1.2, 29.2, 4.0, 3.2, dx); n1, n2, n3 = fbm(x, y, .42, 4, 671), fbm(x, y, .10, 4, 672, .6), fbm(x, y, .34, 3, 674); br = smooth((n2 + .12) / .22); corner = smooth((cv2.GaussianBlur(land.astype("f4"), (0, 0), .045 / dx) - .52) / .16); w = .8 * np.exp(-(D / .0032) ** 2) * (.25 + .75 * br) + np.exp(-((D - .007 - .034 * smooth(n1 + .35)) / .0040) ** 2) * br * smooth((n1 + .30) / .25) + .8 * np.exp(-((n3 + 2.0 * D - .30) / .016) ** 2) * np.exp(-(D / .20) ** 2) * br + .5 * np.exp(-((n3 + 1.6 * D - .52) / .012) ** 2) * np.exp(-(D / .26) ** 2) * br + 1.0 * corner * np.exp(-D / .030) * (.3 + .7 * br)
    ex = np.hypot(x - 3.19, y - 30.6); w = np.where(ex < .60, .16 * np.exp(-(D / .0028) ** 2) * br, w) * (land < 1); r = np.random.default_rng(44); c = np.cumsum(w.ravel()); n = int(min(c[-1] * dx * dx * 230000, 26000)); q = np.searchsorted(c, r.random(n) * c[-1]); j, i = np.divmod(q, x.shape[1]); X, Y = x[j, i] + r.uniform(-.5, .5, n) * dx, y[j, i] + r.uniform(-.5, .5, n) * dx; thread = r.random(n) < .13; size = np.where(thread, r.uniform(.0015, .0045, n), (.25 ** -1.4 + r.random(n) * (1.5 ** -1.4 - .25 ** -1.4)) ** (-1 / 1.4) * .001); big = (r.random(n) < .006) & ~thread & (ex[j, i] > .6); size = np.where(big, r.uniform(.002, .0045, n), size); kind = np.where(thread, r.integers(8, 12, n), r.integers(0, 8, n))
    keep.savez(ROOT / "tex" / "walk_float.npz", co=np.stack([X, Y, np.full(n, R.WATER) - size * .02], -1).astype("f4"), rot=np.stack([r.normal(0, .07, n), r.normal(0, .07, n), r.uniform(0, 6.283, n)], -1).astype("f4"), size=size.astype("f4"), kind=kind.astype("i4")); print(f"film, {n} flakes and threads, {int((ex[j, i] < .6).sum())} of them within 0.6 m of the face and all of those touch a stone, {time.time() - t:.0f} s")
def rings(px):
    """Table of the wave a light touch sends out over still water: height and slope by distance and time (gravity, surface tension, a little friction)."""
    from scipy.special import j0, j1
    g, sg, nu, a = 9.81, 7.28e-5, 1.0e-6, .011; k = np.linspace(1.5, 2400, 4000); dk = k[1] - k[0]; w = np.sqrt((g * k + sg * k ** 3) * np.tanh(k * .6)); r = np.concatenate([np.arange(0, .4, .001), np.arange(.4, 1.6, .004)]); tau = np.arange(0, 3.0, 1 / 120); J0, J1 = j0(np.outer(r, k)), j1(np.outer(r, k)); A = a * a / 2 * np.exp(-(k * a) ** 2 / 4) * k * dk; T = np.cos(np.outer(w, tau)) * np.exp(-2 * nu * np.outer(k * k, tau) * 1.6); keep.savez(ROOT / "tex" / "walk_rings.npz", r=r.astype("f4"), tau=tau.astype("f4"), h=(J0 @ (A[:, None] * T)).astype("f4"), s=(-(J1 * k) @ (A[:, None] * T)).astype("f4")); print("rings", len(r), "x", len(tau))
