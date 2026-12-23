"""A gentle animal of the glass forest: long-legged like a fawn, big ears, soft spotted coat, small horns of clear glass. It prances for joy on a two-beat loop. Looks along +y, feet at z = 0, about 1.25 m to the horns."""
import math
import numpy as np
import bpy
import look, clock, wkit
from shapes import M, mesh, grid, tube, join, sphere, curve, fbm
from folk import _blob, rot

J = dict(rump=(0, -.30, .72), chest=(0, .26, .74), neck=(0, .36, .82), poll=(0, .52, 1.10), nose=(0, .74, 1.02))
for s, n in ((-1, "l"), (1, "r")):
    J.update({f"ear_{n}": (s * .055, .49, 1.13), f"eat_{n}": (s * .20, .44, 1.27), f"fs_{n}": (s * .085, .26, .66), f"fk_{n}": (s * .085, .29, .38), f"fh_{n}": (s * .085, .26, .04), f"hs_{n}": (s * .09, -.32, .70), f"hk_{n}": (s * .10, -.24, .46), f"hj_{n}": (s * .095, -.42, .30), f"hh_{n}": (s * .09, -.36, .04)})
J = {k: np.array(v, float) for k, v in J.items()}
BONES = {"body": ("rump", "chest", None, .17), "neck": ("neck", "poll", "body", .075), "head": ("poll", "nose", "neck", .07)}
for n in "lr":
    BONES.update({f"ear_{n}": (f"ear_{n}", f"eat_{n}", "head", .035), f"fu_{n}": (f"fs_{n}", f"fk_{n}", "body", .055), f"fl_{n}": (f"fk_{n}", f"fh_{n}", f"fu_{n}", .030), f"ht_{n}": (f"hs_{n}", f"hk_{n}", "body", .085), f"hm_{n}": (f"hk_{n}", f"hj_{n}", f"ht_{n}", .045), f"hl_{n}": (f"hj_{n}", f"hh_{n}", f"hm_{n}", .028)})


def pose(ph):
    w = 2 * math.pi * ph; up = .5 + .5 * math.sin(w); p = 6 + 30 * up ** 1.3; R = {"body": rot("x", p) @ rot("y", 4 * math.sin(w + 1)), "neck": rot("x", -p * .35 - 8 * math.cos(w)), "head": rot("x", -p * .45 + 8 * math.sin(w + 1)) @ rot("y", 7 * math.sin(w))}
    for s, n in ((-1, "l"), (1, "r")):
        a = .85 if n == "l" else 1.1; R[f"ear_{n}"] = rot("y", s * (-14 + 16 * math.sin(2 * w + s))) @ rot("x", 10 * math.sin(2 * w)); R[f"fu_{n}"] = rot("x", -p * .55 + 62 * up * a); R[f"fl_{n}"] = rot("x", -92 * up * a); k = 16 * (1 - up); R[f"ht_{n}"] = rot("x", -p + k * 1.0); R[f"hm_{n}"] = rot("x", -k * 1.9); R[f"hl_{n}"] = rot("x", k * 1.1)
    return R


def solve(R):
    G = {}
    for b, (a, e, par, _) in BONES.items():
        L = R.get(b, np.eye(3)); c = J["hs_l"] * [0, 1, 1] if b == "body" else J[a]
        if par is None:
            G[b] = (L, c - L @ c)
        else:
            P, t = G[par]; Q = P @ L; G[b] = (Q, P @ c + t - Q @ c)
    low = min((G[f"hl_{n}"][0] @ J[f"hh_{n}"] + G[f"hl_{n}"][1])[2] for n in "lr") - .04; return {b: (R_, t - np.array([0, 0, low])) for b, (R_, t) in G.items()}


def weights(V, only=None):
    W = np.zeros((len(V), len(BONES)))
    for k, (b, (a, e, _, r)) in enumerate(BONES.items()):
        if only and b not in only:
            continue
        p, d = J[a], J[e] - J[a]; u = np.clip(((V - p) @ d) / (d @ d), 0, 1)[:, None]; W[:, k] = (np.linalg.norm(V - p - u * d, axis=1) / r + .05) ** -5.
    return W / W.sum(1, keepdims=True)


_base = {}


def fawn(name, col, seed=0, coat=((.62, .30, .14), (.95, .82, .66)), horn=(1, .62, .22), size=1.0):
    if "b" not in _base:
        o1 = (1, 1, 1); P = [(J["rump"] + [0, -.02, -.02], J["rump"] + [0, .16, .0], .150, .150, (.88, 1, 1.05)), (J["rump"] + [0, .16, 0], J["chest"] + [0, 0, -.02], .150, .155, (.86, 1, 1.08)), (J["chest"] + [0, .04, .02], J["neck"] + [0, .02, .05], .125, .085, (.85, 1, 1)), (J["neck"] + [0, .02, .05], J["poll"] + [0, -.01, -.01], .080, .056, (.9, 1, 1)), (J["poll"] + [0, .02, -.005], J["poll"] + [0, .07, -.02], .072, .064, (.92, 1, 1)), (J["poll"] + [0, .08, -.03], J["nose"] + [0, -.02, 0], .052, .031, (.95, 1, .95)), (J["rump"] + [0, -.15, .06], J["rump"] + [0, -.23, .0], .036, .028, o1)]
        for s, n in ((-1, "l"), (1, "r")):
            P += [(J[f"fs_{n}"] + [0, 0, .05], J[f"fk_{n}"], .062, .027, o1), (J[f"fk_{n}"], J[f"fh_{n}"] + [0, 0, .05], .026, .017, o1), (J[f"fh_{n}"] + [0, .005, .045], J[f"fh_{n}"] + [0, .02, -.01], .021, .025, o1), (J[f"hs_{n}"], J[f"hk_{n}"], .100, .048, (.75, 1, 1)), (J[f"hk_{n}"], J[f"hj_{n}"], .046, .022, o1), (J[f"hj_{n}"], J[f"hh_{n}"] + [0, 0, .05], .024, .017, o1), (J[f"hh_{n}"] + [0, .005, .045], J[f"hh_{n}"] + [0, .02, -.01], .021, .025, o1)]
        _base["b"] = _blob("fawn_b", P, .0125)
    r = np.random.default_rng(seed); V, F, W, A = [], [], [], []

    def put(v, f, w, mt):
        V.append(v); F.append(np.asarray(f)); W.append(w); A.append(np.full(len(f), mt))
    v0, f0 = _base["b"]; w0 = weights(v0); put(v0, f0, w0, 0)
    for s, n in ((-1, "l"), (1, "r")):                      # leaf-shaped ears, eyes, horns
        a, b = J[f"ear_{n}"], J[f"eat_{n}"]; d = b - a; L = np.linalg.norm(d); d /= L; sd = np.cross(d, [0, 1, 0]); sd /= np.linalg.norm(sd); fr = np.cross(sd, d); u, w = np.meshgrid(np.linspace(0, 1, 12), np.linspace(-1, 1, 9), indexing="ij"); pr = .058 * np.sin(np.pi * np.clip(u, 0, 1) ** .7) ** .8 + .004; E = a + d * (u * L * 1.05)[..., None] + sd * (w * pr)[..., None] - fr * ((1 - w ** 2) * pr * .75)[..., None] * (1 if fr[1] > 0 else -1); put(E.reshape(-1, 3), grid(9, 12), weights(E.reshape(-1, 3), (f"ear_{n}",)), 1)
        ev, ef = sphere(14, 10); hw = weights(ev, ("head",)); put(ev * [.017, .021, .021] + J["poll"] + [s * .058, .075, .004], ef, hw, 2)
        C = curve([J["poll"] + [s * .028, .015, .055], J["poll"] + [s * .055, -.01, .13], J["poll"] + [s * .10, -.03, .19], J["poll"] + [s * .095, -.015, .27]], 16); hv, hf, _ = tube(C, np.linspace(.0125, .003, 16), 8); put(hv, hf, weights(hv, ("head",)), 3); C = curve([C[7], C[7] + [s * .02, .05, .05], C[7] + [s * .015, .075, .11]], 9); hv, hf, _ = tube(C, np.linspace(.008, .002, 9), 7); put(hv, hf, weights(hv, ("head",)), 3)
    nv, nf = sphere(12, 8); put(nv * [.020, .013, .014] + J["nose"] + [0, .012, .006], nf, weights(nv, ("head",)), 2)
    # the coat: fine hairs lying back along the body
    tri = f0; c = v0[tri].mean(1); e1, e2 = v0[tri[:, 1]] - v0[tri[:, 0]], v0[tri[:, 3]] - v0[tri[:, 0]]; nn = np.cross(e1, e2); ar = np.linalg.norm(nn, axis=1); nn /= ar[:, None] + 1e-12; m = 15000; i = r.choice(len(tri), m, p=ar / ar.sum()); a, b = r.random((m, 1)), r.random((m, 1)); P = v0[tri[i, 0]] + e1[i] * a + e2[i] * b; N = nn[i]; back = np.array([0, -1.0, -.45]) - N * (N @ np.array([0, -1.0, -.45]))[:, None]; back /= np.linalg.norm(back, axis=1, keepdims=True) + 1e-9; T = N * .55 + back + r.normal(0, .18, (m, 3)); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, N); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9; L = r.uniform(.014, .030, (m, 1)) * np.where(P[:, 2:] < .42, .5, 1); q = .0011
    H = np.stack([P - S * q - N * .002, P + S * q - N * .002, P + T * L + S * q * .3, P + T * L - S * q * .3], 1).reshape(-1, 3); put(H, np.arange(4 * m).reshape(-1, 4), np.repeat(w0[tri[i, 0]], 4, 0), 0)
    k = [len(x) for x in V]; F = np.concatenate([f + o for f, o in zip(F, np.cumsum([0] + k[:-1]))]); V, W, A = map(np.concatenate, (V, W, A)); c1, c2 = coat
    s_ = M(name + "_coat"); q = s_.attr("rest", vec=True); x, y, z = s_.xyz(q); n1 = s_.noise(q, 9, 5, .6); cc = s_.mix(s_.mul(n1, .7), c1, tuple(v * .5 for v in c1)); bel = s_.step(s_.add(z, s_.mul(n1, .10)), .69, .60); cc = s_.mix(s_.mul(bel, s_.step(z, .42, .52)), cc, c2); sp = s_.mul(s_.step(s_.cells(q, 10.5), .27, .18), s_.mul(s_.step(z, .66, .74), s_.step(y, .24, .14))); cc = s_.mix(sp, cc, c2); cc = s_.mix(s_.mul(s_.step(y, .60, .68), .8), cc, c2); cc = s_.mix(s_.step(z, .10, .05), cc, (.05, .03, .02)); coatm = s_.out(s_.leaf(cc, cc, .75, .18, normal=s_.bump(s_.noise(s_.v("MULTIPLY", q, (1, .3, .6)), 170, 3), .003)))
    e_ = M(name + "_ear"); u = e_.leaf(c1, (1.0, .45, .30), .7, .5); hm = M(name + "_horn"); hg = hm.out(hm.blend(hm.n("Fresnel", 1.5), hm.blend(.5, hm.n("BsdfTransparent", horn), hm.glow(horn, 1.4)), hm.n("BsdfGlossy", (1, 1, 1), .03)))
    o = mesh(name, V, F, col, [coatm, e_.out(u), wkit.surface(name + "_eye", (.012, .007, .005), .04, Coat_Weight=1.0)[0], hg], attrs=dict(rest=V), matid=A); o.shape_key_add(name="Basis")
    for k in range(8):
        G = solve(pose(k / 8)); D = np.zeros_like(V)
        for j, b in enumerate(BONES):
            R, t = G[b]; D += W[:, j:j + 1] * (V @ R.T + t)
        o.shape_key_add(name=f"p{k}").data.foreach_set("co", D.ravel())
    o.scale = (size,) * 3; return o
