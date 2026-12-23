"""Does anything of mine jump or switch on or off between two frames of the film? Numbers only, no Blender.  python air/tests/pops.py [herd] [first last [names]]   herd: with the giants' company
Speeds are what the eye sees: a flyer coming at us at 2.5 m/s seems to come at 6.7. "gone" and "strength" count only for things larger than 1.2 points."""
import pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R.parent / "src")]
import flight as L, herd as H; H.ON = H.ON or "herd" in sys.argv; sys.argv = [q for q in sys.argv if q != "herd"]
import crew as W, drift as D, life as Z
a, b = (int(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (1, 750); only = sys.argv[3:]; ask = lambda n: not only or n in only
sets = {n: g for n, g in dict(flyer=Z.Flyers(), hopper=Z.Hoppers(), walker=Z.Walkers(), loose=W.Loose(), **(dict(gnats=H.Swarms()) if H.ON else {})).items() if ask(n)}; dust, drops, grit, fast, soft = W.Dust(), D.Drops(), D.Grit(), D.Fast(), D.Soft(); last = {}; worst = {}
def note(n, t, i, what, v): worst.setdefault((n, what), []).append((float(v), round(float(t), 3), int(i)))
def compare(n, t, P, A, key, e, size, quick=4.5):
    """P places, A strength 0..1, key who it is, size metres."""
    x, y, z = L.screen(P, t); d = np.linalg.norm(P - e, axis=1); inn = (z > .05) & (np.abs(x - 960) < 1050) & (np.abs(y - 540) < 640); px = size * 960 / np.maximum(d, .05); q = {int(k): (P[i], A[i] * min(px[i] / 1.0, 1.0), inn[i], d[i], px[i]) for i, k in enumerate(key)}; o = last.get(n)
    if o is not None:
        for k, (p, al, ok, di, r) in q.items():
            old = o[0].get(k); was = old[1] if old else 0.0
            if not ok and not (old and old[2]): continue
            if abs(al - was) > .12 and r > 1.2: note(n, t, k, "strength changes by", abs(al - was))
            if old and al > .02 and was > .02:
                s = np.linalg.norm(p - old[0]) * 30
                if s > quick: note(n, t, k, "metres a second", s)
        for k, old in o[0].items():
            if k not in q and old[2] and old[1] > .10 and old[4] > 1.2: note(n, t, k, "gone while strong", old[1])
    last[n] = (q, t)
for f in range(a, b + 1):
    t = (f - 1) / 30; e, yw, tl = L.eye_at(t); fwd = L.axes(yw, tl)[2]
    for n, g in sets.items():
        ta = L.seen(g.pos, t, e, g.n); P = g.pos(ta); compare(n, t, P, np.ones(g.n), np.arange(g.n), e, .02 * np.ones(g.n))
        if hasattr(g, "shade_time"): ta, on = g.shade_time(t, e); i = np.flatnonzero(on); G = np.stack([g.fall[j, int(np.clip((ta[j] - L.T0) * L.FS, 0, len(L.TT) - 1))] for j in i]) if len(i) else np.zeros((0, 3)); compare(n + " shadow", t, G, np.ones(len(i)), i, e, .02 * np.ones(len(i)), 9)
    if ask("soft"):
        P, S, A, c, seed, base, sun = soft.all(t, e); compare("soft", t, P, A * 2.5, np.round(seed * 1000).astype(int), e, S)
    if only: continue
    dust.centre(e, fwd); P, k_, n_ = dust.now(t, e); compare("dust", t, P, k_, np.arange(dust.n) + 100000 * ((np.round(n_ / dust.BOX).astype(int) + 60) @ (1, 200, 40000)), e, dust.size * 1.35)
    ta = L.seen(drops.pos, t, e, drops.n); P = drops.pos(ta); compare("drops", t, P, drops.there(ta, P), np.arange(drops.n), e, drops.R)
    P, on = grit.now(t, e); compare("grit", t, P, on, np.arange(grit.n), e, grit.R)
    ta = fast.images(t, e); ok = np.isfinite(ta); q = fast.tab.at(np.where(ok, ta, 0), np.zeros(2, int))[:, :3]; compare("fast", t, q[ok], np.ones(ok.sum()), np.flatnonzero(ok), e, np.full(ok.sum(), .06))
for (n, what), v in sorted(worst.items()): v.sort(reverse=True); print(f"{n:14s} {what:20s} {len(v):5d} times, worst", "; ".join(f"{x:.2f} at {t} s (nr {i})" for x, t, i in v[:6]))
print("done", a, b)
