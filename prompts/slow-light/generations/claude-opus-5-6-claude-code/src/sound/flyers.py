"""Writes down where the small animals of air/ are, and every beat of a wing, every hop and every step of theirs, so that the sound can put a flap, a scuff or a tick exactly there: sound/flyers.npz.
    python sound/flyers.py        (reads air/life.py, air/crew.py and air/drift.py, about 5 s; a kind that cannot be read keeps what flyers.npz had)
Own time everywhere (when it really happens, not when it is seen), places 60 times a second from -1 to 26 s."""
import math, os, pathlib, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; IN = pathlib.Path(os.environ.get("SOUND_IN") or R).resolve(); sys.path[:0] = [str(IN / q) for q in ("air", "src", "take")]; F = R / "sound" / "flyers.npz"; old = dict(np.load(F)) if F.exists() else {}
import flight as L
i = (L.TT >= -1.001) & (L.TT <= 26.001); T = L.TT[i]; o = dict(t=T); DOWN = .62            # the point of a wing beat where the open hands come down fastest (air/beasts.py, flyer)
E = np.array([L.eye_at(t)[0] for t in T])
def turns(ph, at, k=1.0):
    """Seconds at which a running count of turns passes `at` (every 1/k turn)."""
    q = (ph - at) * k; n = np.flatnonzero(np.floor(q[1:]) > np.floor(q[:-1])); f = (np.floor(q[n + 1]) - q[n]) / np.maximum(q[n + 1] - q[n], 1e-9); return L.TT[n] + f / L.FS
inside = lambda t: (t > -1) & (t < 25.2)
def flyers():
    import life; s = life.Flyers(); P = np.asarray(s.t.P, float); rows = []
    for k in range(s.n): t = turns(P[k, :, 9], DOWN); t = t[inside(t)]; rows += [(k, a, b) for a, b, c in zip(t, np.interp(t, L.TT, P[k, :, 10]), np.interp(t, L.TT, P[k, :, 11])) if c < .5]          # none while its wings are shut and it sits
    return dict(flyer=P[:, i, :3], flyer_size=s.size, flap=np.array(rows))
def fast():
    import drift; s = drift.Fast(); t = turns(np.asarray(s.T[:, 9], float), DOWN); t = t[inside(t)]; return dict(fast=s.P[i], fast_flap=np.stack([t, np.interp(t, L.TT, s.T[:, 10])], 1), fast_size=np.array([s.size[0]]))
def hoppers():
    import life; s = life.Hoppers(); rows = []
    for k, p in enumerate(np.asarray(s.t.P, float)[:, :, :3]):
        m = np.r_[False, np.abs(np.diff(p, axis=0)).max(1) > 1e-5, False]; a, b = np.flatnonzero(m[1:] & ~m[:-1]), np.flatnonzero(~m[1:] & m[:-1])
        for u, v in zip(a, b): rows += [(L.TT[u], *p[u], s.size[k], 0, np.ptp(p[u:v + 1, 2])), (L.TT[min(v, len(p) - 1)], *p[min(v, len(p) - 1)], s.size[k], 1, np.ptp(p[u:v + 1, 2]))]
    q = np.array(sorted(rows)); return dict(leap=q[inside(q[:, 0])])
def walkers():
    import life; s = life.Walkers(); rows = []
    for k, p in enumerate(np.asarray(s.t.P, float)):
        t = turns(p[:, 9], 0, 2); t = t[inside(t)]; rows += [(a, *[np.interp(a, L.TT, p[:, c]) for c in range(3)], s.size[k]) for a in t]
    return dict(tread=np.array(sorted(rows)))
def gnats():
    import crew; s = crew.Loose(); P = np.stack([s.pos(np.full(s.n, t)) for t in T], 1); d = np.linalg.norm(P - E[None], axis=2); k = np.argsort(d.min(1))[:8]; return dict(gnat=P[k], gnat_size=s.size[k], gnat_near=np.stack([T[d[k].argmin(1)], d[k].min(1)], 1))
def clouds():
    import herd; V = herd.Swarms(); return dict(veil=np.stack([np.stack([V.pos(np.full(V.n, t))[V.k == k].mean(0) for t in T[::12]]) for k in range(len(herd.SWARMS))]), veil_t=T[::12], veil_who=np.array([d["giant"] for d in herd.SWARMS]))
def drops():
    import drift; X = drift.Drops(); u = 8 / 9.8 * np.arccosh(np.exp(np.maximum(X.P0[:, 2] - X.zg, .01) / 6.5)); q = np.array(sorted((a + b, x + v[0] * b, y + v[1] * b, z) for a, b, (x, y, _), z, v in zip(X.t0, u, X.P0, X.zg, X.V0))); return dict(drop=q[inside(q[:, 0])])
KEYS = dict(flyers="flyer flyer_size flap", fast="fast fast_flap fast_size", hoppers="leap", walkers="tread", gnats="gnat gnat_size gnat_near", clouds="veil veil_t veil_who", drops="drop")
for f in (flyers, fast, hoppers, walkers, gnats, clouds, drops):
    try: o.update(f())
    except Exception as x: print(f"{f.__name__} cannot be read, the last known ones stay: {x!r}"); o.update({k: old[k] for k in KEYS[f.__name__].split() if k in old})
np.savez_compressed(F, **{k: v if v.dtype.kind == "U" else np.asarray(v, "f4") for k, v in o.items()})
near = lambda P: (lambda d: f"nearest {d.min():.2f} m at {T[d.argmin()]:.2f} s, within 3 m " + (f"{T[d < 3].min():.1f} to {T[d < 3].max():.1f}" if d.min() < 3 else "never"))(np.linalg.norm(P - E, axis=1))
for k, p in enumerate(o.get("flyer", [])): print(f"flyer {k}  size {o['flyer_size'][k]:.2f}  {near(p)}  {int((o['flap'][:, 0] == k).sum())} beats, {int(((o['flap'][:, 0] == k) & (o['flap'][:, 2] > .3)).sum())} strong")
if "fast" in o: print("fast     ", near(o["fast"]), "beats", np.round(o["fast_flap"][(o["fast_flap"][:, 0] > 10.5) & (o["fast_flap"][:, 0] < 13.5), 0], 2).tolist())
if "leap" in o: print("hops and landings (s, x, y, size)", [(round(float(q[0]), 2), round(float(q[1]), 1), round(float(q[2]), 1), "up" if q[5] == 0 else "down") for q in o["leap"]])
if "tread" in o: print("steps of the walkers", len(o["tread"]), [round(float(q), 1) for q in np.unique(np.round(o["tread"][:, 0]))][:30])
if "gnat" in o: print("gnats: nearest", [(round(float(a), 1), round(float(b), 2)) for a, b in o["gnat_near"]])
print("clouds", len(o.get("veil", [])), "drops", len(o.get("drop", [])))
