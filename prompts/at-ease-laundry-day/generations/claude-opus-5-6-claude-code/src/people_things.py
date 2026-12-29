"""The things their hands move: the free end of the rope (a chain that falls behind her hands) and the pin basket on its iron arm. Physics, no drawn curves.
  people/py/bin/python src/people_things.py   ->  src/people_things.npz"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_act as A, people_haul as PH, people_move as PM
HERE = os.path.dirname(os.path.abspath(__file__)); T0, T1 = 5.2, 16.6


def rope(ds=.035, L0=2.4, sub=8, turns=14):
    """nodes are marks on the rope: node j is L0 + travel(t) - j * ds behind the wheel. Between wheel and rear hand it runs where the hands hold it, behind that it is free."""
    w = np.load(A.OUT + '/act_woman_A.npz'); c = np.load(A.OUT + '/act_child_A.npz'); tt = np.arange(T0, T1 + 1e-6, 1 / 60); n = int((L0 + 8.45) / ds) + 1; j = np.arange(n); rng = np.random.default_rng(3); k0 = int(round((T0 - w['t'][0]) * 60)); names = list(w['names']); hipw = (w['P'][:, names.index('thigh_l')] + w['P'][:, names.index('thigh_r')]) / 2; hipc = (c['P'][:, names.index('thigh_l')] + c['P'][:, names.index('thigh_r')]) / 2; cat = PH.catches(); PIN = A.W3(12.627, -1.93, 8.733 + .004); rp = float(np.linalg.norm(PIN - A.W2E))
    def held(t, k):
        """places along the taut part: distance from the wheel, place"""
        D, P = [0.], [A.W2E]; H = []
        for q in 'lr':
            if w['hold_' + q][k] > 0 and t < 14.2: p = w['goal_' + q][k]; r, cc, low = A.rope_way(p); H.append((float(r[0]), p, cc[0], bool(low[0])))
        if t < cat[0] or t >= 14.2: H = [(rp, PIN, PIN, False)]                    # before and after: made fast on the rail
        for r, p, cc, low in sorted(H, key=lambda x: x[0]):
            if low and D[-1] < np.linalg.norm(cc - A.W2E): D.append(float(np.linalg.norm(cc - A.W2E))); P.append(cc)
            if r > D[-1] + 1e-3: D.append(r); P.append(p)
        return np.array(D), np.array(P)
    X = np.zeros((len(tt), n, 3)); D, P = held(T0, k0); d = L0 - j * ds; x = np.zeros((n, 3)); a = rng.uniform(0, .5, n).cumsum() * .9
    for i in range(n):
        if d[i] <= D[-1]: x[i] = [np.interp(max(d[i], 0), D, P[:, q]) for q in range(3)]
        else: e = d[i] - D[-1]; x[i] = np.array([12.80, -1.98, 8.70 - A.DECK - e]) if e < .95 else [12.86 + .10 * np.cos(e * 9), -2.05 + .10 * np.sin(e * 9), .012]
    v = np.zeros_like(x); dt = 1 / 60 / sub
    for f, t in enumerate(tt):
        k = min(k0 + f, len(w['t']) - 1); D1, P1 = held(t, k); s = float(PM.travel(t)); s0 = float(PM.travel(max(t - 1 / 60, 0)))
        for u in range(sub):
            z = (u + 1) / sub; d = L0 + s0 + (s - s0) * z - j * ds; fix = d <= D1[-1]; tg = np.stack([np.interp(np.maximum(d, 0), D1, P1[:, q]) for q in range(3)], 1); xp = x.copy(); x = x + v * dt * .999 + np.array([0, 0, -9.81]) * dt * dt; x[fix] = tg[fix]; m = np.where(fix, 0., 1.)
            for _ in range(turns):
                for o in (0, 1):
                    a_, b_ = x[o:-1:2], x[o + 1::2]; q = min(len(a_), len(b_)); a_, b_ = a_[:q], b_[:q]; wa, wb = m[o:-1:2][:q], m[o + 1::2][:q]; dd = b_ - a_; L = np.linalg.norm(dd, axis=1); C = np.maximum(L - ds, 0) + np.minimum(L - ds * .8, 0); g = dd / (L[:, None] + 1e-9) * (C / (wa + wb + 1e-9) * ((wa + wb) > 0))[:, None]; x[o:-1:2][:q] += g * wa[:, None]; x[o + 1::2][:q] -= g * wb[:, None]
                b = x[2:] - x[:-2]; L = np.linalg.norm(b, axis=1); g = b * (np.minimum(0, L - 1.35 * ds) / (L + 1e-9) * .2)[:, None]; x[:-2] += g * m[:-2, None]; x[2:] -= g * m[2:, None]
            fr = m > 0; low = fr & (x[:, 2] < .012); x[low, 2] = .012; x[low, :2] = xp[low, :2] + (x[low, :2] - xp[low, :2]) * .25                       # deck, with friction
            for hp, R in ((hipw[k], .235), (hipc[k], .15)):
                e = x[:, :2] - hp[:2]; L = np.linalg.norm(e, axis=1); h_ = fr & (L < R) & (x[:, 2] < .98 * hp[2] + .05); x[h_, :2] = hp[:2] + e[h_] / L[h_, None] * R
            ins = fr & (x[:, 2] < .96) & (x[:, 0] < 12.72); x[ins, 0] = 12.72; ins = fr & (x[:, 1] > -1.62); x[ins, 1] = -1.62; v = (x - xp) / dt; sp = np.linalg.norm(v, axis=1); v *= np.minimum(1, 8 / (sp + 1e-9))[:, None]
        X[f] = x
    L = np.linalg.norm(np.diff(X, axis=1), axis=2); act = np.array([(L0 + float(PM.travel(t)) - j * ds) > .03 for t in tt])[:, 1:]; print('rope', X.shape, 'stretch 99 %% %.2f, largest %.2f' % (np.percentile(L[act] / ds, 99), (L[act] / ds).max()), 'pile at 14.0: x %.2f..%.2f y %.2f..%.2f' % (*X[int((14 - T0) * 60)][j < 180][:, 0][[0, -1]], *X[int((14 - T0) * 60)][j < 180][:, 1][[0, -1]])); return tt, X


def basket(hit=13.30, go=12.52):
    """the child's hand pushes off from the basket at `go`; arm and basket swing round the post until the basket knocks on the north rail at `hit`"""
    l, mb, ma, dt = .25, 1.3, .9, 1 / 1200; tt = np.arange(T0, T1 + 1e-6, 1 / 60)
    def swing(v0, t_end=T1):
        a = np.radians(A.ARM0); w = 0.; tip = lambda a: A.ARM + [-A.TIP * np.sin(a), -A.TIP * np.cos(a), 0]; tan = lambda a: np.array([-np.cos(a), np.sin(a), 0]); p = tip(a) - [0, 0, l]; v = -tan(a) * v0; t = go; O, first = [], None
        while t < t_end:
            a1 = a + w * dt; p1 = p + v * dt + np.array([0, 0, -9.81]) * dt * dt
            for _ in range(6):
                e = p1 - tip(a1); L = np.linalg.norm(e); n = e / L; c = L - l; ta = n @ tan(a1); wa = ta * ta / ma; k = c / (1 / mb + wa); p1 = p1 - n * k / mb; a1 += k * ta / ma / A.TIP
            v1, w1 = (p1 - p) / dt, (a1 - a) / dt; lim = -1.507 - .036 - .137
            if p1[1] > lim and v1[1] > 0: first = first or t; p1[1] = lim; v1[1] *= -.35; w1 = w1 * -.25 if w1 < 0 else w1
            a, w, p, v = a1, w1 * (1 - .55 * dt) - np.sign(w1) * min(abs(w1), .25 * dt), p1, v1 * (1 - .25 * dt); t += dt; O.append((t, a, *(p - tip(a))))
        return first, np.array(O)
    lo, hi = .4, 4.
    for _ in range(22): m = (lo + hi) / 2; f, _o = swing(m, hit + .1); lo, hi = (lo, m) if f and f < hit else (m, hi)
    f, O = swing(hi); a = np.interp(tt, O[:, 0], np.degrees(O[:, 1]), left=A.ARM0); d = np.stack([np.interp(tt, O[:, 0], O[:, q], left=(0, 0, -l)[q - 2]) for q in (2, 3, 4)], 1); print('basket pushed off with %.2f m/s, knocks at %.3f, arm from %.0f to %.0f degrees, ends at %.0f' % (hi, f, a[0], a.min(), a[-1])); return a, d


if __name__ == '__main__':
    t0 = time.time(); t, X = rope(); a, d = basket(); np.savez(HERE + '/people_things.npz', t=t, rope=X.astype('f4'), arm=a, hang=d); print('%.0f s' % (time.time() - t0))
