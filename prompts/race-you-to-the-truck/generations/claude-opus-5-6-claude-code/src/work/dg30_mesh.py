"""dg30_mesh.py: surface pieces of the dog from the soft parts -> dg30_skin.npz"""
import numpy as np, time, sys
from concurrent.futures import ProcessPoolExecutor
from skimage.measure import marching_cubes
import dg30_body as D
from dg30_body import *
T0 = time.time(); OUT = "/root/collie/cache/dg30_source/work/dg30_skin.npz"
def grid(lo, hi, res): return [np.arange(lo[i], hi[i] + res, res) for i in range(3)]
def surf(comps, res, lo, hi, mod=None):
    """field first on a rough grid, then finely only near the surface"""
    ms = res * 4; g = grid(lo, hi, ms); X = np.stack(np.meshgrid(*g, indexing="ij"), -1); s = X.shape[:3]; F = lambda P: np.concatenate([field(q, comps) if mod is None else mod(q, field(q, comps)) for q in np.array_split(P, max(1, len(P) // 120000))]); d = F(X.reshape(-1, 3)).reshape(s)
    n = [(k - 1) * 4 + 1 for k in s]; fine = np.full(n, .05, np.float32); I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3).astype(np.int16); co = map_coordinates(d.astype(np.float32), (I / 4.0).T, order=1); near = np.abs(co) < ms * 1.8; v = co.copy(); P = np.array(lo) + I[near] * res; v[near] = F(P); fine = v.reshape(n).astype(np.float32); V, f, _, _ = marching_cubes(fine, 0.0, spacing=(res,) * 3); return V + np.array(lo), f[:, ::-1].copy() if False else f
body = [c for c in C if c.group == "body"]; W0 = []
paws = [k for k in D.TOE]; J = {b: to_bind(RA[b][None], np.eye(NB)[BI[b]][None])[0] for b in paws}; E = {b: to_bind(RA[b + "_end"][None], np.eye(NB)[BI[b]][None])[0] for b in paws}
def inpaw(X, b): m = E[b] - J[b]; L = np.linalg.norm(m); return ((X - J[b]) @ m) / L ** 2, np.linalg.norm(X - (J[b] + m * .5), axis=1)
def modbody(X, d):
    for b in paws: a, r = inpaw(X, b); d = d + .006 * sm((a - .42) / .22) * (r < .09)
    h = (X - to_bind(H0[None], D.HW[None])[0]) @ (np.einsum("b,bij->ij", D.HW, R0) @ HX); return d
def modpaw(b):
    def f(X, d): a, _ = inpaw(X, b); return np.maximum(d, (.30 - a) * np.linalg.norm(E[b] - J[b]))
    return f
def modhead(X, d):
    for s in D.SUB: k = -s.d(X); h = np.clip(.5 - .5 * (d - k) / s.k, 0, 1); d = d * (1 - h) + k * h + s.k * h * (1 - h)
    return d
def job(a):
    kind, b = a
    if kind == "body": lo = np.min([c.lo for c in body], 0); hi = np.max([c.hi for c in body], 0); return a, surf(body, .0030, lo, hi, modbody)
    if kind == "paw": cs = [c for c in C if c.group == b + "paw"] + [c for c in C if c.name == b]; X = np.array([p for t in D.TOE[b] for p in t]); X = to_bind(X, np.repeat(np.eye(NB)[BI[b]][None], len(X), 0)); X = np.concatenate([X, J[b][None]]); return a, surf(cs, .0009, X.min(0) - .024, X.max(0) + .024, modpaw(b))
    cs = [c for c in C if c.group == "head"]; lo = np.min([c.P.min(0) - c.R.max() if isinstance(c, Loft) else c.c - .012 for c in cs], 0) - .006; hi = np.max([c.P.max(0) + c.R.max() if isinstance(c, Loft) else c.c + .012 for c in cs], 0) + .006; return a, surf(cs, .0011, lo, hi, modhead)
def ear(x):
    """half raised ear, blown back by the wind, tip folded over; closed sheet, outside and inside"""
    S, U = 44, 25; q = np.linspace(0, 1, S); v = np.linspace(-1, 1, U); le = .067 if x < 0 else .068; phi = np.interp(q, [0, .74, .92, 1], [0, .06, .85, 1.10]) if x < 0 else np.interp(q, [0, .70, .90, 1], [0, .06, 1.20, 1.55]); phi = np.convolve(np.pad(phi, 3, mode="edge"), np.ones(7) / 7, "valid")
    d0 = nrm(np.stack([np.interp(q, [0, .6], [.26, .30] if x < 0 else [.32, .36]) * x, np.interp(q, [0, .6], [-.54, -.52] if x < 0 else [-.62, -.60]), np.full(S, .84)], 1)); op = nrm(A(x * (.30 if x < 0 else .36), .88, .30)); wx0 = np.cross(d0, op); wx0 = nrm(wx0) * np.sign(wx0[0, 0] * x); op2 = nrm(op - d0 * (d0 @ op)[:, None] + (.06 if x < 0 else .10) * wx0); d = nrm(np.cos(phi)[:, None] * d0 + np.sin(phi)[:, None] * op2); cen = A(x * .0405, -.0040, .0335) + np.r_[[[0, 0, 0]], np.cumsum(d[:-1], 0)] * le / (S - 1)
    wx = nrm(wx0 - d * (wx0 * d).sum(1, keepdims=True)); on = np.cross(wx, d); on = on * np.sign(on[0] @ op); wd = .0300 * (1 - .66 * q) * (1 - q ** 7) ** .5 + .0008; dep = .0190 * (1 - .62 * q) * (1 - .45 * np.clip(phi / 1.1, 0, 1)); th = .0019 * (1 - .35 * q); rip = .0010 * np.sin(5 * q[:, None] * 3.1 + 2.0 * v[None]) * q[:, None]
    mid = cen[:, None] + wx[:, None] * (wd[:, None] * v[None])[..., None] - on[:, None] * (dep[:, None] * (1 - np.abs(v[None]) ** 2.0) - rip)[..., None]; mid = mid + ((1 - q) ** 3)[:, None, None] * ((np.clip(v, 0, 1) ** 1.6)[None, :, None] * A(-x * .013, -.002, -.030) + (np.clip(-v, 0, 1) ** 1.6)[None, :, None] * A(x * .001, .002, -.013)); du = np.gradient(mid, axis=0); dv = np.gradient(mid, axis=1); nn = nrm(np.cross(du, dv)); nn *= np.sign((nn * on[:, None]).sum(-1, keepdims=True)); edge = (1 - np.abs(v) ** 6)[None, :, None] * np.clip((1 - q) * 14, 0, 1)[:, None, None]
    a, b = mid + nn * th[:, None, None] * edge, mid - nn * th[:, None, None] * edge; P = np.concatenate([a.reshape(-1, 3), b.reshape(-1, 3)]); f = []; k = S * U
    for i in range(S - 1):
        for j in range(U - 1): A_, B_, C_, D_ = i * U + j, i * U + j + 1, (i + 1) * U + j + 1, (i + 1) * U + j; f += [[A_, B_, C_], [A_, C_, D_], [A_ + k, C_ + k, B_ + k], [A_ + k, D_ + k, C_ + k]]
    P = H0 + P @ HX.T; f = np.array(f); n0 = np.cross(P[f[0, 1]] - P[f[0, 0]], P[f[0, 2]] - P[f[0, 0]]); f = f if n0 @ (HX @ on[0]) > 0 else f[:, ::-1]; along = np.tile(np.repeat(q, U), 2); return to_bind(P, np.repeat(D.HW[None], len(P), 0)), f, np.r_[np.full(k, "earI"), np.full(k, "earO")], along, np.tile(np.tile(v, S), 2), vec_bind(np.tile(np.repeat(d, U, 0), (2, 1)) @ HX.T, np.repeat(D.HW[None], len(P), 0))
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: R = list(ex.map(job, [("body", ""), ("head", "")] + [("paw", b) for b in paws]))
    V, F, W, NM, GR, n = [], [], [], [], [], 0
    for (kind, b), (v, f) in R:
        cs = body if kind == "body" else [c for c in C if c.group == (b + "paw" if kind == "paw" else "head")] + ([c for c in C if c.name == b] if kind == "paw" else []); d, w, near = map(np.concatenate, zip(*[field(q, cs, want=1) for q in np.array_split(v, max(1, len(v) // 100000))])); names = np.array([c.name for c in cs])
        if kind == "head": w[:] = 0; w[:, BI["Head"]] = 1; q = sm((-(((v - to_bind(H0[None], D.HW[None])[0]) @ (R0[BI["Head"]] @ HX))[:, 1]) - .0) / .05); w[:, BI["Neck"]] = q * .5; w[:, BI["Head"]] = 1 - q * .5
        V.append(v); F.append(f + n); W.append(w); NM.append(names[near]); GR.append(np.full(len(v), {"body": 0, "head": 1}.get(kind, 2 + paws.index(b) if b else 0))); n += len(v); print(kind, b, v.shape, f.shape, "%.0f s" % (time.time() - T0), flush=True)
    EA, EV, ED = [np.zeros(n)], [np.zeros(n)], [np.zeros((n, 3))]
    for x in (-1, 1): v, f, nm, al, vv, dd = ear(x); V.append(v); F.append(f + n); w = np.zeros((len(v), NB)); w[:, BI["Head"]] = 1; W.append(w); NM.append(nm); GR.append(np.full(len(v), 20)); EA.append(al); EV.append(vv); ED.append(dd); n += len(v)
    V, F, W = np.concatenate(V), np.concatenate(F), np.concatenate(W); nn = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for i in range(3): np.add.at(nn, F[:, i], fn)
    print("volume %.2f litres" % (1000 * (V[F[:, 0]] * np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6)); np.savez(OUT, V=V.astype(np.float32), F=F.astype(np.int32), W=W.astype(np.float32), name=np.concatenate(NM), group=np.concatenate(GR), N=nrm(nn).astype(np.float32), paws=np.array(paws), ea=np.concatenate(EA).astype(np.float32), ev=np.concatenate(EV).astype(np.float32), ed=np.concatenate(ED).astype(np.float32)); print("%.0f s" % (time.time() - T0))
