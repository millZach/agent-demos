"""neck30.py: two small repairs at the riders' necks, done once when the film's program starts.
  collar(rider, h)   the dark shirt ended along the faces of the body's net, like a saw, and a loose piece of it sat under the man's chin: everything above h becomes one clean round edge that moves as one ring
  strap(head)        the helmet strap lies flat under the chin; from the front its width looked like a dark patch: towards the middle it gets narrower"""
import numpy as np          # work/neck30.py
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def collar(r, h, wide=.0015, rmax=.078, front=0.0, say=print):
    sl = r.sl["shirt"]; v = r.v[sl].astype(float); nk = r.B.J("neck01"); E = {}
    for f in r.ob["shirt"].data.polygons:
        f = list(f.vertices)
        for a, b in zip(f, f[1:] + f[:1]): e = (min(a, b), max(a, b)); E[e] = E.get(e, 0) + 1
    bd = np.zeros(len(v), bool); bd[np.unique([e for e, n in E.items() if n == 1])] = True
    d = v[:, :2] - nk[:2]; rr = np.linalg.norm(d, axis=1); an = np.arctan2(d[:, 0], d[:, 1]); z = v[:, 2] - nk[2]; near = rr < .13
    ring = (z > h - .014) & (z < h + .003) & (rr < rmax); th = np.linspace(-np.pi, np.pi, 73)[:-1]; R = np.empty(72)
    for i, t in enumerate(th): w = np.exp(-.5 * (np.abs(np.angle(np.exp(1j * (an[ring] - t)))) / .14) ** 2) * np.exp(-.5 * ((z[ring] - h) / .008) ** 2) + 1e-12; R[i] = (rr[ring] * w).sum() / w.sum()
    Ra = np.interp(an, np.r_[th, np.pi], np.r_[R, R[0]]); top = near & ((z > h) | (bd & (z > .012)) | ((z > .005) & (rr > Ra + .016) & (np.abs(an) < 1.2) & (rr > .075) & (z > -.02)))
    wd = wide + front * ss((1.5 - np.abs(an)) / 1.1)          # wider in front, where the throat pushes forward when the head goes back
    v[top, 0] = nk[0] + np.sin(an[top]) * (Ra[top] + wd[top]); v[top, 1] = nk[1] + np.cos(an[top]) * (Ra[top] + wd[top]); v[top, 2] = nk[2] + h; u = near & ~top & (rr < rmax) & (z > h - .030); q = ss((z[u] - h + .030) / .030) * wd[u]; v[u, 0] += np.sin(an[u]) * q; v[u, 1] += np.cos(an[u]) * q; r.v[sl] = v.astype(np.float32)
    W = r.W[sl].copy(); wr = W[top & bd].mean(0); wr /= wr.sum(); z2 = v[:, 2] - nk[2]; t = ss((z2 - .002) / (h - .006)) * near * (rr < rmax + .01) ; t[top] = 1.0; W = W * (1 - t[:, None]) + wr[None] * t[:, None]; r.W[sl] = W.astype(np.float32); r.Wn = r.W[r.nj]; r.vn = r.v[r.nj]
    say("collar %s: %d of %d points to one round edge, radius %.0f to %.0f mm" % (r.who, top.sum(), len(v), 1000 * R.min(), 1000 * R.max()), {r.B.names[i] if hasattr(r.B, "names") else i: round(float(q), 2) for i, q in enumerate(wr) if q > .03}, flush=True)
def strap(h, mid=.42, say=print):
    for o, v, d, t in h.morph:
        if not o.name.startswith("hd30_%s_strap" % h.who): continue
        if len(v) != 3960: say("strap: unexpected number of points", len(v)); return
        i = np.arange(80); f = (1 - (1 - mid) * ss((i - 34) / 40.)).astype(np.float32)[None, :, None]
        for b in (1260, 3240):
            for a in [v] + [d[q] for q in range(len(d))]: p = a[b:b + 720].reshape(9, 80, 3); c = .5 * (p[0] + p[6])[None]; a[b:b + 720] = (c + (p - c) * f).reshape(-1, 3)
        say("strap", h.who, "narrower under the chin", flush=True)
