"""both wheels of both bikes on the ground for the whole film: height and pitch of the frame, travel of fork and shock -> lib/contact.npz"""
import os, sys; sys.path.insert(0, "/root/collie/work"); import numpy as np, ride, course10 as C; ride.RAW = True; from concurrent.futures import ThreadPoolExecutor
K = np.arange(ride.N); YF, YR, R = .62, -.60, .365; xs = np.linspace(-.13, .13, 9); drop = R - np.sqrt(R * R - xs * xs); out = {}
def g(a, s): return C.gauss(a, s)
for who in ("man", "woman"):
    A = [ride.args(who, k) for k in K]; M = np.array([a["M"] for a in A]); fly = np.array([a["fly"] for a in A]) > .5; stop = np.array([a["stop"] for a in A]); p = M[:, :3, 3]; f = np.stack([-np.sin([a["heading"] for a in A]), np.cos([a["heading"] for a in A])], 1); W = {}
    for nm, y in (("f", YF), ("r", YR)):
        h = np.full(len(K), -9.0)
        with ThreadPoolExecutor(6) as ex: hs = list(ex.map(lambda i: ride.surface(p[:, 0] + f[:, 0] * (y + xs[i]), p[:, 1] + f[:, 1] * (y + xs[i]), "Z") - drop[i], range(len(xs))))
        W[nm] = np.max(hs, 0) - .006          # the tyre rides over small bumps and presses in a little
    tau = C.tau; air = fly.copy(); i0, i1 = np.nonzero(air)[0][[0, -1]]; ss_ = ride.ST[who]['s']; i0 = min(i0, int(np.argmax(ss_ + YF > C.S_LIP - .03))); air[i0:i1 + 1] = True; on = ~air
    # real seconds matter for the smoothing: work on an even clock of real time
    Tq = np.arange(tau[0], tau[-1], 1 / 240.); rs = lambda a: np.interp(Tq, tau, a); back = lambda a: np.interp(tau, Tq, a); zf0, zr0 = p[:, 2] + YF * np.tan([a["pitch"] for a in A]), p[:, 2] + YR * np.tan([a["pitch"] for a in A]); df, dr = W["f"] - zf0, W["r"] - zr0; F0, R0 = df.copy(), dr.copy()
    print('  at take-off front %.1f rear %.1f cm, at landing front %s rear %s' % (100 * df[i0 - 3], 100 * dr[i0 - 3], np.round(100 * df[i1 + 1:i1 + 40:6], 1), np.round(100 * dr[i1 + 1:i1 + 40:6], 1))); a0, a1 = i0 - 3, i1 + 3; ramp = np.linspace(0, 1, a1 - a0 + 1)          # in the air: go over from the take-off value to the landing value
    for d in (df, dr): d[a0:a1 + 1] = d[a0] * (1 - C.smooth(ramp)) + d[a1] * C.smooth(ramp)
    sf, sr = back(g(rs(df), .045 * 240)), back(g(rs(dr), .045 * 240)); z0 = sr + (sf - sr) * (-YR / (YF - YR)); pit0 = np.array([a["pitch"] for a in A]); pit = np.arctan((zf0 + sf - zr0 - sr) / (YF - YR)); rest = np.maximum(air, 0).astype(float); ef, er = np.where(air, 0, df - sf), np.where(air, 0, dr - sr); lift = g(air.astype(float), 3.0)
    fork = np.clip(.030 * (1 - lift) + ef * (1 - lift), 0, .13); shock = np.clip(.020 * (1 - lift) + er / 2.25 * (1 - lift), 0, .055)
    for a_, t_ in ((fork, .085), (shock, .034)): hit = np.exp(-((tau - tau[a1]) / .05) ** 2) * (tau >= tau[a1] - .05); a_ += t_ * np.exp(-np.maximum(tau - tau[a1], 0) / .11) * np.sin(np.clip((tau - tau[a1]) / .06, 0, 1) * np.pi / 2) * (tau > tau[a1])          # landing: springs go in and come back
    out.update({who + "_dz": z0, who + "_dp": pit - pit0, who + "_fork": fork, who + "_shock": shock}); print(who, "height change %.1f to %.1f cm, pitch change %.1f to %.1f deg, fork %.1f to %.1f cm, shock %.1f to %.1f cm, in the air from %.2f to %.2f s" % (100 * z0.min(), 100 * z0.max(), np.degrees((pit - pit0).min()), np.degrees((pit - pit0).max()), 100 * fork.min(), 100 * fork.max(), 100 * shock.min(), 100 * shock.max(), C.t[i0], C.t[i1]))
    v = np.abs(np.diff(z0 + p[:, 2], 2)).max(); r1 = ef[on]; r2 = er[on]; print("   wheels against the ground after fork and shock: front %.1f mm, rear %.1f mm (largest)" % (1000 * np.abs(np.clip(.030 + r1, 0, .13) - .030 - r1).max(), 1000 * np.abs(np.clip(.020 + r2 / 2.25, 0, .055) * 2.25 - .045 - r2).max()))
np.savez("/root/collie/lib/contact.npz", **out)
