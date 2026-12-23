"""Last step of the placing: room for the giants. System Python, on the farm, half a minute:   python plants/clear.py
Reads plants/cache/place.npz (what place.py has planted) and writes tex/plants.npz. Run it again when a giant gets a new place or a new movement, then plants/marks.py (the writing under the balls), then release.
  1. nothing small under the soles of those that stand and those that walk, no tall sail or cane where a body passes;
  3. where we stop and look down at 13 to 16 s, fewer clenchers, in groups of mixed sizes, some very small; those that would stand in the shadow of the hero go out into the sun (SUNNY), so that the wave of shutting is seen;
  2. nothing that looks taller than the ground cover within 60 picture points of the head and ears of the hero, 0 to 9 s: tall sails and canes are moved, knee-high ones cut down (it has been grazing there), rare ones taken out.
It draws no numbers from place.py's dice, so everything else stays where it was."""
import json, math, os, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; os.environ.setdefault("NUMBA_CACHE_DIR", str(ROOT / "plants" / "cache" / "numba")); sys.path[:0] = [str(q) for q in (ROOT / "land", ROOT / "src", ROOT, ROOT / "take")]
import numpy as np
from scipy.spatial import cKDTree
from plants import place as P, outline as O, scribe, sail
from plants.drawn import Drawn
T0 = time.time(); say = lambda *a: print(f"  [{time.time() - T0:4.0f} s]", *a, flush=True); RAW, FILE = ROOT / "plants" / "cache" / "place.npz", ROOT / "tex" / "plants.npz"
SMALL = ("knee", "clencher", "trembler", "tuner", "jack", "litter"); FEET = ((.80, 1.78), (-.80, 1.70), (.72, -1.44), (-.90, -1.40))          # where the soles of a standing giant of size 1 are: right, ahead
def giants():
    """From giant/cast_new.py and the baked movements: soles (x, y, radius) and bodies (x, y, how far tall things stay away)."""
    soles, bodies = [], []
    from giant import cast_new as C
    moves = ROOT / "designb" / "moves"; steps = json.loads((moves / "prints.json").read_text()) if (moves / "prints.json").exists() else {}
    for n, g in C.GIANTS.items():
        k = g["size"]
        if "at" in g:
            x, y, h = g["at"]; a = math.radians(h); bodies.append((x, y, 3.3 * k)); soles += [(x + k * (r * math.cos(a) + f * math.sin(a)), y + k * (-r * math.sin(a) + f * math.cos(a)), .92 * k) for r, f in FEET]
        else:
            f = moves / f"{n}.npz"
            if f.exists(): z = np.load(f, allow_pickle=True); q = z["place"][(z["te"] > -26)][::12]; bodies += [(float(a[0]), float(a[1]), 2.9 * k) for a in q]
            soles += [(q[1], q[2], .60 * k) for q in steps.get(n, []) if q[5] > -30]
    soles += [(C.LEAF["at"][0], C.LEAF["at"][1], 1.2)]; return np.array(soles), np.array(bodies)
SUNNY = ((-2.38, 20.72, (1.22, .70, .42, .30)), (-1.92, 20.32, (1.0, .56, .34)), (-1.72, 21.42, (1.34, .82, .50, .36, .28)), (-1.22, 22.02, (.78, .44)), (2.40, 21.08, (1.20, .72, .40, .30)), (2.08, 22.18, (.86, .46, .33)))          # where we stop: middle and sizes of the groups that stand in the sun at 14 s
class Beds:
    def __init__(s, file=RAW): s.z = {k: v.copy() for k, v in np.load(file).items()}
    def keys(s, kind): return [k for k in s.z if k.startswith(kind + "_") and k.split("_")[0] == kind]
    def strike(s, kind, bad, why):
        if bad.any(): print(f"    {kind}: {int(bad.sum())} taken out, {why}")
        for k in s.keys(kind): s.z[k] = s.z[k][~bad]
    def bare(s, C, why, kinds=SMALL):
        """Nothing small inside the circles C (x, y, radius)."""
        C = np.asarray(C, float).reshape(-1, 3)
        for kind in kinds: at = s.z[kind + "_at"]; near = cKDTree(at[:, :2]); bad = np.zeros(len(at), bool); [bad.__setitem__(near.query_ball_point(c[:2], c[2]), True) for c in C]; s.strike(kind, bad, why)
def tops(z, kind):
    """How high a plant stands and half its width, m."""
    v, k = z[kind + "_kind"].astype(int), z[kind + "_size"]
    if kind == "tall": return k * np.array([q["stalk"] + q["H"] * 1.0 for q in sail.TALL])[v], k * np.array([max(q["W"]) for q in sail.TALL])[v]
    h, w = dict(scribe=(2.6, 1.0), horn=(2.4, .8), knee=(1.10, .34), jack=(1.0, .5), trembler=(.9, .5), tuner=(.8, .4))[kind]; return k * h, k * w
def sunk(kind, x, y, size):
    """The foot on the very triangle that is drawn, a little in the ground."""
    return DRAWN(x, y) - (.055 if kind == "tall" else .022) - np.where(np.hypot(x, y) > 60, .012 + .012 * np.asarray(size), 0)
def poor(p, x, y): r = np.hypot(x, y); return ~P.GROUND.fits(x, y, p["h"])[0] | p["water"] | (p["slope"] > .42) | ((p["az"] > -.5) & (p["az"] < 14)) | (p["worn"] > .3) | p["spot"] | (np.abs(DRAWN(x, y) - p["h"]) > .12 + .004 * r) | (p["h"] - P.S.height(x, y, back=1.0) > .3)
def seen_from_ledge(x, y, h):
    m = np.linspace(.30, .985, 60)[None, :, None]; eye = np.array([0, 0, 2.8]); ray = eye + (np.stack([x, y, h + 3.0], 1)[:, None] - eye) * m; g = P.GROUND(ray[..., 0].ravel(), ray[..., 1].ravel()).reshape(len(x), 60); return (np.where(np.abs(g) > 1e8, -99, g) < ray[..., 2]).all(1)
def by_body(x, y): d = np.hypot(x[:, None] - BODIES[:, 0], y[:, None] - BODIES[:, 1]) - BODIES[:, 2]; return d.min(1) < 0
def sunny(B):
    """The wave of shutting needs light. The shadow of the hero lies across the place where we look down (film pictures from 14.0 to 14.7 s, plants/cache/lit.py), and in it nobody sees them shut.
    Most of those in the shadow go out into the sun, where our eyes look: left of the shadow, and right of the thin shadow of the stalk, beside the leaves. Do it once only: a second time would take the rest away as well."""
    z, r = B.z, np.random.default_rng(1723)
    import path as W
    soles = [f[2] for side in W.PLANT.values() for f in side if 17.6 < f[2][1] < 24.5]; at, size = z["clencher_at"], z["clencher_size"]; x, y = at[:, 0], at[:, 1]; dark = (x > -.62) & (x < np.interp(y, (19.5, 20.6, 22.4), (1.0, 1.0, .70))) & (y > 19.4) & (y < 22.4); i = np.flatnonzero(dark); go = np.zeros(len(at), bool); go[i[np.argsort(-size[i] + r.uniform(0, .5, len(i)))[:int(.68 * len(i))]]] = True; go |= np.min([np.hypot(x - f[0], y - f[1]) for f in soles], 0) < .16 + .15 * size
    B.strike("clencher", go, "in the shadow of the hero or under our own feet"); new = []
    for cx, cy, many in SUNNY:
        k0 = r.permutation(8); mine = []
        for j, v in enumerate(many):
            for _ in range(400):
                a, d = r.uniform(0, 6.283), r.uniform(0, .10) if j == 0 else .17 * (many[0] + v) * r.uniform(.86, 1.25) if j < 3 else r.uniform(.20, .46); q = (cx + 1.35 * d * math.cos(a), cy + d * math.sin(a))
                if all(math.dist(q, m[:2]) > .15 * (v + m[2]) for m in mine) and np.hypot(*(z["clencher_at"][:, :2] - q).T).min() > .15 * v + .06 and np.hypot(*(z["knee_at"][:, :2] - q).T).min() > .10 and min(math.dist(q, f[:2]) for f in soles) > .28 + .16 * v: mine.append((*q, v, k0[j % 8])); break
        new += mine
    q = np.array(new, float); n = len(q); add = dict(at=np.column_stack([q[:, :2], sunk("clencher", q[:, 0], q[:, 1], q[:, 2])]), turn=r.uniform(0, 6.283, n), lean=np.radians(r.normal(0, 5, (n, 2))), size=q[:, 2] * r.uniform(.94, 1.06, n), kind=q[:, 3], open=r.choice([1.0, .8], n, p=[.8, .2]), frost=np.zeros(n), tone=r.random(n), clay=P.GROUND.colour(q[:, 0], q[:, 1])); [z.__setitem__(f"clencher_{k}", np.concatenate([z[f"clencher_{k}"], np.asarray(v).astype(z[f"clencher_{k}"].dtype)])) for k, v in add.items()]; print(f"    {n} clenchers planted in the sun"); say("the wave")
if __name__ == "__main__":
    if sys.argv[1:2] == ["sun"]: P.GROUND = P.Ground(); P.DRAWN = DRAWN = Drawn(); B = Beds(pathlib.Path(sys.argv[2])); sunny(B); np.savez_compressed(FILE, **B.z); say("written"); sys.exit()          # only this step, on a finished file that has not had it
    B = Beds(); z = B.z; r = np.random.default_rng(1605); T = np.arange(0, 9.05, .1); M = O.heads(T); H, H2 = O.Head(T, M), O.Head(T, M, 34); T3 = np.arange(.6, 7.7, .3); M3 = np.maximum(*[O.heads(T3, n, True) for n in ("bank", "calf")]); H3 = O.Head(T3, M3, 10); say("the head of the hero, 91 moments, mother and calf at the river, 24"); P.GROUND = P.Ground(); P.DRAWN = DRAWN = Drawn(); say("land read"); SOLES, BODIES = giants(); print(f"    giants: {len(SOLES)} soles, {len(BODIES)} places of bodies"); B.bare(SOLES, "under the giants' feet")
    # tall sails: another place about as far away, left of the hero or right of the falls, not in line with a third
    at, size, var = z["tall_at"], z["tall_size"], z["tall_kind"].astype(int); top, wide = tops(z, "tall"); behind = lambda x, y, h, t, w: H.hides(x, y, h, t, w) | H3.hides(x, y, h, t, w); az = lambda x, y: np.degrees(np.arctan2(x, y)); looks = 960 * top / np.linalg.norm(at - (0, 0, 2.8), axis=1); bad = (looks > 28) & behind(at[:, 0], at[:, 1], at[:, 2], top, wide) | by_body(at[:, 0], at[:, 1]); bad[0] = False; gone = list(np.flatnonzero(bad))
    for j in np.flatnonzero(bad):
        x0, y0 = at[j, :2]; far = math.hypot(x0, y0); a = np.radians(np.concatenate([r.uniform(-42, -15, 4000), r.uniform(15.5, 33, 1000)])); d = far * r.uniform(.78, 1.28, 5000); x, y = d * np.sin(a), d * np.cos(a); rest = np.delete(np.arange(len(at)), gone); e = np.abs(az(x, y)[:, None] - az(at[rest, 0], at[rest, 1])); ok = ((e / (1.0 + 58 / np.hypot(at[rest, 0], at[rest, 1]) + 58 / d[:, None])).min(1) > np.where(a > 0, 1.7, 1)) & (np.hypot(x[:, None] - at[rest, 0], y[:, None] - at[rest, 1]).min(1) > 6); ok[np.flatnonzero(ok & (a < 0))[500:]] = False; ok[np.flatnonzero(ok & (a > 0))[300:]] = False; x, y = x[ok], y[ok]
        if not len(x): print(f"    tall {j} at {at[j, :2].round(1)}: no other place, taken out"); continue
        p = P.look(x, y); ok = ~poor(p, x, y) & ~by_body(x, y) & (p["pool"] > 11) & (p["path"] > 5); x, y = x[ok], y[ok]
        if not len(x): print(f"    tall {j} at {at[j, :2].round(1)}: no other place, taken out"); continue
        h = sunk("tall", x, y, size[j]); q = ~behind(x, y, h, top[j], wide[j]); q[q] = seen_from_ledge(x[q], y[q], h[q]) if q.any() else False; x, y, h = x[q], y[q], h[q]
        if not len(x): print(f"    tall {j} at {at[j, :2].round(1)}: no other place, taken out"); continue
        i = 0; gone.remove(j); print(f"    tall {j}: {at[j, :2].round(1)} -> ({x[i]:.1f}, {y[i]:.1f}), {az(at[j, 0], at[j, 1]):.1f} -> {az(x[i], y[i]):.1f} degrees, looks {looks[j]:.0f} px, {len(x)} places to choose from"); at[j] = x[i], y[i], h[i]; B.bare([(x[i], y[i], .40)], "where a tall sail now stands")
    B.strike("tall", np.isin(np.arange(len(at)), gone), "no place"); say("tall sails")
    # the canes with their balls
    at, size, var, turn = z["scribe_at"], z["scribe_size"], z["scribe_kind"].astype(int), z["scribe_turn"]; ba = z["bob_at"]; bk = z["bob_kind"].astype(int); own = np.full(len(ba), -1); tip = lambda i, m: (lambda q, c, s: np.array([size[i] * (c * q[0] - s * q[1]), size[i] * (s * q[0] + c * q[1]), size[i] * q[2]]))(scribe.BOBS[m]["tip"], math.cos(turn[i]), math.sin(turn[i]))
    for b in range(len(ba)):
        e = [np.linalg.norm(at[i] + tip(i, bk[b]) - ba[b]) if scribe.BOBS[bk[b]]["i"] == var[i] else 9e9 for i in range(len(at))]; own[b] = int(np.argmin(e)); assert min(e) < .12, (b, min(e))
    top, wide = tops(z, "scribe"); hidden = lambda x, y, h, t, w: H2.hides(x, y, h, t, w, 2.0, 7.5) | H3.hides(x, y, h, t, w * .8); bad = hidden(at[:, 0], at[:, 1], at[:, 2], top, wide) | by_body(at[:, 0], at[:, 1]); print('    canes that move: behind the head', np.flatnonzero(H2.hides(at[:, 0], at[:, 1], at[:, 2], top, wide, 2.0, 7.5)), 'before mother or calf', np.flatnonzero(H3.hides(at[:, 0], at[:, 1], at[:, 2], top, wide * .8)), 'in the way of a body', np.flatnonzero(by_body(at[:, 0], at[:, 1]))); gone = []; clean = []          # pale and thin: 34 px of room are enough, and before 2 s the head only comes up past them
    for i in np.flatnonzero(bad):
        x0, y0 = at[i, :2]; far = math.hypot(x0, y0); a, d = r.uniform(0, 6.283, 2600), (7 + .26 * far) * np.sqrt(r.random(2600)); x, y = x0 + d * np.cos(a), y0 + d * np.sin(a); h = sunk("scribe", x, y, size[i]); mine = np.flatnonzero(own == i); ok = ~hidden(x, y, h, top[i], wide[i]) & ~by_body(x, y); x, y, h = x[ok], y[ok], h[ok]; 
        if not len(x): gone.append(i); print(f"    scribe {i} at {at[i, :2].round(1)}: no other place, taken out"); continue
        p = P.look(x, y); ok = P.free(p, .5) & (p["slope"] < .22) & (p["path"] > 2.6) & (np.abs(DRAWN(x, y) - p["h"]) < .12 + .004 * far) & (np.abs(p["edge"]) < 3.2)
        for b in mine:
            t = tip(i, bk[b]); u, v = x + t[0], y + t[1]; q = P.look(u, v); ok &= P.free(q, .35) & (q["worn"] < .12) & (np.abs(q["h"] - p["h"]) < .13 * t[2]) & (P._feet.query(np.stack([u, v], 1))[0] > 1.0) & ~by_body(u, v)
        others = np.concatenate([np.delete(at, [i] + gone, 0)[:, :2], z["tall_at"][:, :2]]); ok &= cKDTree(others).query(np.stack([x, y], 1))[0] > 3.4; x, y, h, d = x[ok], y[ok], h[ok], np.hypot(x - x0, y - y0)[ok]
        if not len(x): gone.append(i); print(f"    scribe {i} at {at[i, :2].round(1)}: no other place, taken out"); continue
        k = np.argmin(d + 2.0 * (np.abs(P.L.rubble(x, y, P.S.height(x, y, True)[1])[1] - 1.2) > .8)); print(f"    scribe {i}: {at[i, :2].round(1)} -> ({x[k]:.1f}, {y[k]:.1f}), {az(x0, y0):.1f} -> {az(x[k], y[k]):.1f} degrees"); at[i] = x[k], y[k], h[k]; clean.append((x[k], y[k], .22))
        for b in mine: t = tip(i, bk[b]); ba[b] = at[i] + t; g = DRAWN(ba[b, :1].astype(float), ba[b, 1:2].astype(float))[0]; z["bob_size"][b] = (ba[b, 2] - g - .010) / scribe.BOBS[bk[b]]["D"]; clean.append((ba[b, 0], ba[b, 1], .50 * size[i]))
    B.strike("bob", np.isin(own, gone), "its cane is gone"); B.strike("scribe", np.isin(np.arange(len(at)), gone), "no place"); clean and B.bare(clean, "where a cane or a ball now hangs"); say("canes")
    # what is lower: cut down or taken out
    for kind in ("horn", "jack", "trembler", "tuner"): at = z[kind + "_at"]; top, wide = tops(z, kind); q = 960 * top / np.linalg.norm(at - (0, 0, 2.8), axis=1) > O.TALL_PX * .8; q[q] = H.hides(at[q, 0], at[q, 1], at[q, 2], top[q], wide[q]); B.strike(kind, q, "behind the head of the hero")
    at, size = z["knee_at"], z["knee_size"]; top, wide = tops(z, "knee"); q = np.flatnonzero((np.hypot(at[:, 0], at[:, 1]) < 60)); lim = H.limit(at[q, 0], at[q, 1], at[q, 2], top[q], wide[q]); cut = q[top[q] > lim]; small = np.maximum(lim[top[q] > lim] / 1.10, .24); print(f"    knee: {len(cut)} cut down behind the head, to {small.min() if len(cut) else 0:.2f} m and more"); size[cut] = np.minimum(size[cut], small); grazed = cut[np.hypot(at[cut, 0] + 1.6, at[cut, 1] - 17.9) < 2.6]; z["knee_kind"][grazed] = np.array([10, 9, 10, 11])[np.arange(len(grazed)) % 4]; print(f"    {len(grazed)} of them bitten off where the hero grazed"); say("low ones")
    # the mother at the river: nothing high at her feet and the calf's, bitten leaves round her mouth
    from giant import cast_new as C
    at, size, var = z["knee_at"], z["knee_size"], z["knee_kind"]; near = np.zeros(len(at), bool)
    for n in ("hero", "bank", "calf"): x, y, a = C.GIANTS[n]["at"]; a, k = math.radians(a), C.GIANTS[n]["size"]; near |= np.min([np.hypot(at[:, 0] - x - k * (q * math.cos(a) + f * math.sin(a)), at[:, 1] - y - k * (-q * math.sin(a) + f * math.cos(a))) for q, f in FEET], 0) < 1.62
    print(f"    knee: {int((near & (size > .68)).sum())} cut to 0.75 m beside the feet"); size[near] = np.minimum(size[near], .68); x, y, a = C.GIANTS["bank"]["at"]; a = math.radians(a); MOUTH = np.array([6.5, 55.0]) if abs(x - 10.8) + abs(y - 54.4) < .6 else np.array([x + 4.3 * math.sin(a), y + 4.3 * math.cos(a)]); i = np.flatnonzero(np.hypot(*(at[:, :2] - MOUTH).T) < 2.3); var[i] = np.array([10, 9, 14, 10, 11, 9, 6])[np.arange(len(i)) % 7]; need = max(0, 11 - len(i)); q = MOUTH + (r.normal(0, 1, (400, 2)) * .95); p = P.look(*q.T); q = q[~p["water"] & (p["slope"] < .4) & ~p["spot"] & (np.min(np.hypot(q[:, None, 0] - SOLES[:, 0], q[:, None, 1] - SOLES[:, 1]) - SOLES[:, 2], 1) > .1)]; keep = [m for m in range(len(q)) if (np.hypot(*(q[:m] - q[m]).T) > .34).all()][:need]; q = q[keep]
    if len(q):
        n = len(q); new = dict(at=np.column_stack([q, sunk("knee", *q.T, .9)]), turn=P.SUNWARD + r.normal(0, .3, n), lean=np.radians(r.normal(0, 7, (n, 2))), size=r.uniform(.62, 1.24, n), kind=np.array([9, 10, 14, 10, 9, 6, 11, 10, 9, 14, 10])[:n], open=np.ones(n), frost=np.zeros(n), tone=r.random(n)); [z.__setitem__(f"knee_{k}", np.concatenate([z[f"knee_{k}"], np.asarray(v).astype(z[f"knee_{k}"].dtype)])) for k, v in new.items()]
    print(f"    round the mouth of the mother at {MOUTH.round(1)}: {len(i)} bitten, {len(q)} more planted"); say("mother and calf")
    # where we stop and look down: fewer clenchers, in every group one big, one middling, the rest mostly small (half as many and all small left the clay empty, and nobody saw the wave)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; import plan
    at, size = z["clencher_at"], z["clencher_size"]; r = np.random.default_rng(1623); d = np.hypot(at[:, 0] - plan.STAND[0], at[:, 1] - plan.STAND[1]); q = np.flatnonzero((d < 5.2) & (at[:, 1] > plan.STAND[1] - 1.2)); e = cKDTree(at[q, :2]).query_pairs(.42, output_type="ndarray"); g = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(q), len(q))), False)[1]; n0 = [int((d < a).sum()) for a in (3, 5.2)]; out = np.zeros(len(at), bool)
    for c in range(g.max() + 1):
        i = q[g == c]; i = i[np.argsort(-size[i])]; m = len(i); some = 1 if m == 1 else max(1, int(round(m * r.uniform(.60, .86)))); left = np.concatenate([i[:1], r.permutation(i[1:])[:some - 1]]) if m > 1 else i[r.random(1) < .62]; out[i] = True; out[left] = False
        for j, v in enumerate(left): size[v] *= r.uniform(.92, 1.08) if j == 0 else r.uniform(.60, .88) if j == 1 else r.uniform(.24, .46) if r.random() < .55 else r.uniform(.55, .85)          # one big, one middling, the rest mostly small
    big = []          # eight full-grown ones, well apart, in front of our feet: they carry the wave
    for v in q[np.argsort(-z["clencher_size"][q] - .8 * ((at[q, 1] > plan.STAND[1] + 1.3) & (d[q] < 4.3)))]:
        if not out[v] and at[v, 1] > plan.STAND[1] + 1.3 and d[v] < 4.3 and all(math.hypot(*(at[v, :2] - at[u, :2])) > .72 for u in big) and len(big) < 8: big.append(v)
    size[big] = r.uniform(.94, 1.24, len(big))
    left = q[~out[q]]; print(f"    where we stop: {len(q)} clenchers in {g.max() + 1} groups -> {len(left)}, sizes {np.quantile(size[left], (0, .25, .5, .75, 1)).round(2)}"); B.strike("clencher", out, "at the place where we stop"); say("the stop")
    sunny(B)
    np.savez_compressed(FILE, **z); print(f"{FILE.name} {FILE.stat().st_size / 2**20:.1f} MB:", ", ".join(f"{k[:-3]} {len(z[k])}" for k in z if k.endswith("_at"))); o = O.near(M, T, z)
    for (k, i), (e, t, h, t0, t1, n) in sorted(o.items(), key=lambda q: (q[0][0], q[1][0])):
        if e < O.ROOM + 12: print(f"  {k} {i} at {z[k + '_at'][i].round(2)}: {e:.0f} px at {t:.1f} s, looks {h:.0f} px tall{f', under {O.ROOM} px from {t0:.1f} to {t1:.1f} s' if e < O.ROOM else ''}")
    print("taller than the ground cover and closer than 60 px to the head of the hero, 0 to 9 s:", {k: sum(q[0] < O.ROOM for (kk, _), q in o.items() if kk == k) for k in ("tall", "horn", "knee", "scribe", "jack", "trembler", "tuner")}); say("done")
