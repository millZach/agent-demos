"""rd30_ankle.py OUTDIR : calves, ankles, socks and the opening of the shoes get the width of real ones, the pointing finger the thickness of a gloved one (lib/rd30_<who>.npz -> OUTDIR/rd30_<who>.npz)"""
import sys, os, numpy as np; out = sys.argv[1]; L = "/root/collie/lib/"; ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
# side to side and front to back, metres, by height over the sole: bare skin
T = {"man": ((.06, .10, .12, .14, .16, .18, .20, .24, .28, .32, .36, .40, .44), (.072, .070, .066, .063, .063, .066, .071, .083, .095, .103, .106, .104, .097), (.100, .092, .084, .079, .080, .084, .089, .100, .110, .117, .121, .123, .126)),
     "woman": ((.06, .10, .12, .14, .16, .18, .20, .24, .28, .32, .36, .40, .44), (.064, .061, .058, .057, .058, .062, .067, .078, .090, .098, .101, .100, .1015), (.090, .080, .074, .070, .070, .074, .079, .090, .101, .108, .111, .112, .112))}
RIM = {"man": .079, "woman": .072}; SOCK = .0045
def prof(v, zs, h=.008):
    """middle and width of a tube at these heights (x and y)"""
    r = []
    for z in zs: q = v[np.abs(v[:, 2] - z) < h]; r.append([(q[:, 0].min() + q[:, 0].max()) / 2, np.ptp(q[:, 0]), (q[:, 1].min() + q[:, 1].max()) / 2, np.ptp(q[:, 1])] if len(q) > 5 else [np.nan] * 4)
    r = np.array(r)
    for c in range(4): m = np.isfinite(r[:, c]); r[:, c] = np.interp(zs, np.array(zs)[m], r[m, c])
    return r
for who in ("man", "woman"):
    z = dict(np.load(L + "rd30_%s.npz" % who)); nm = [str(q).split("_", 2)[2] for q in z["names"]]; st = z["start"]; v = z["v"].astype(float); v0 = v.copy(); hz, tw, td = [np.array(q) for q in T[who]]; rep = []
    rim = v[st[nm.index("rimR")]:st[nm.index("rimR") + 1]]; cx = (rim[:, 0].min() + rim[:, 0].max()) / 2; k_r = RIM[who] / np.ptp(rim[:, 0]); kx = lambda h: 1 + (k_r - 1) * ss(h, .040, .088)
    for n in nm:
        i = nm.index(n); q = v[st[i]:st[i + 1]]; sg = np.where(q[:, 0] >= 0, 1.0, -1.0); a = q.copy(); a[:, 0] *= sg
        if n in ("legs", "socks"):          # the sock follows the leg inside it, with its own thickness
            lg = v0[st[nm.index("legs")]:st[nm.index("legs") + 1]].copy(); lg[:, 0] = np.abs(lg[:, 0]); g = np.linspace(lg[:, 2].min() + .004, .46, 40); p = prof(lg, g); w_, d_ = np.interp(g, hz, tw), np.interp(g, hz, td); fade = 1 - ss(g, .41, .458); fx, fy = 1 + (w_ / p[:, 1] - 1) * fade, 1 + (np.clip(np.maximum(1.0, d_ / p[:, 3]), 1, 1.25) - 1) * fade; ker = np.array([1, 2, 3, 2, 1.]) / 9; sm = lambda u: np.convolve(np.pad(u, 2, "edge"), ker, "valid"); fx, fy, mx, my = sm(fx), sm(fy), sm(p[:, 0]), sm(p[:, 2]); h = a[:, 2]; I = lambda u: np.interp(h, g, u); in_ = .86 if n == "socks" else 1.0; f0 = ss(h, g[0] - .03, g[0]) if n == "socks" else 1.0
            a[:, 0] = a[:, 0] + (a[:, 0] - I(mx)) * in_ * (I(fx) - 1) * f0; a[:, 1] = a[:, 1] + (a[:, 1] - I(my)) * in_ * (I(fy) - 1) * f0; r = prof(a, hz[1:] if n == "legs" else np.linspace(h.min() + .01, h.max() - .01, 6), .012); rep.append((n, "heights %.3f to %.3f" % (h.min(), h.max()), (r[:, 1] * 100).round(1).tolist(), (r[:, 3] * 100).round(1).tolist()))
        elif n[:-1] in ("shoe", "rim", "tongue", "lace", "eye"): a[:, 0] = cx + (a[:, 0] - cx) * kx(a[:, 2])
        else: continue
        a[:, 0] *= sg; v[st[i]:st[i + 1]] = a
    if who == "man":                                                       # the pointing finger: a knitted glove over a finger is about 19 mm thick, 16 at the tip
        sys.path.insert(0, "/root/collie/work"); import rd30_kin as K; B = K.Body(who); i = nm.index("gloveR"); s = slice(st[i], st[i + 1]); q = v[s]; W = np.zeros((len(q), B.nb)); [np.add.at(W, (np.arange(len(q)), z["wi"][s][:, c]), z["ww"][s][:, c]) for c in range(6)]; P = [B.J("finger2-%d.R" % a) for a in (1, 2, 3)] + [B.t[B.ix["finger2-3.R"]]]; sg_ = [P[a + 1] - P[a] for a in range(3)]; Ls = np.array([np.linalg.norm(a) for a in sg_]); L0 = np.r_[0, np.cumsum(Ls)]; wf = W[:, [B.ix["finger2-%d.R" % a] for a in (1, 2, 3)]].sum(1); m = np.where(wf > .30)[0]; pv = q[m]
        dd = np.stack([np.linalg.norm(pv - P[a] - np.clip((pv - P[a]) @ sg_[a] / Ls[a] ** 2, 0, 1)[:, None] * sg_[a], axis=1) for a in range(3)], 1); k = dd.argmin(1); u = np.array([L0[a] + (x - P[a]) @ sg_[a] / Ls[a] for x, a in zip(pv, k)]); ax = np.stack([K.nz(sg_[a]) for a in k]); gu = np.linspace(0, L0[3], 26); wt = np.exp(-((u[None] - gu[:, None]) / .0045) ** 2) * wf[m][None]; wt /= wt.sum(1)[:, None] + 1e-9; cen = wt @ pv; C = np.stack([np.interp(u, gu, cen[:, c]) for c in range(3)], 1); rr = pv - C; rr -= (rr * ax).sum(1)[:, None] * ax; mr = wt @ np.linalg.norm(rr, axis=1)
        tg = np.interp(gu, [0, .5 * L0[1], L0[1], .5 * (L0[1] + L0[2]), L0[2], .5 * (L0[2] + L0[3]), L0[3]], [.0108, .0102, .0104, .0097, .0099, .0094, .0086]); print("finger half width mm", (mr[::3] * 1000).round(1), "->", (np.maximum(tg, mr)[::3] * 1000).round(1), "length cm", (L0[3] * 100).round(1)); sc = np.maximum(1.0, np.interp(u, gu, tg / (mr + 1e-6))); b = ss(u, .002, .016) * ss(wf[m], .35, .85); q[m] = pv + rr * ((sc - 1) * b)[:, None]; v[s] = q
    z["v"] = v.astype(z["v"].dtype); np.savez(out + "/rd30_%s.npz" % who, **z); os.path.lexists(out + "/rd30_%s.blend" % who) or os.symlink(L + "rd30_%s.blend" % who, out + "/rd30_%s.blend" % who); print(who, "shoe opening x", round(k_r, 2)); [print("  ", *r) for r in rep]
