"""Who does what: the movement of every giant in the film, as pure functions of its own time te (seconds; the film shows a part at te = t - distance / 4).

    import moves;  P = moves.pose("hero", te)      any te, any order; P.D[bone] 4x4 in animal space, P.place = (x, y, z, heading), P.size, P.soft (see gait.py)
    moves.matrices("hero", te)                     (bones, 3, 4) standing pose -> world, bones in the order of Reacher().names
    moves.drive("hero", te)                        numbers in the order of moves.DRIVE
    python designb/moves.py bake [names] [jobs=11] -> designb/moves/<name>.npz: te, bones, M, drive_names, drive, place, size
    python designb/moves.py prints                 -> designb/moves/prints.json: name -> [[foot, x, y, heading of the toes, te when it comes down, te when it leaves], ...]
    python designb/moves.py check [names] [jobs=]  feet that slide, legs that reach too far, jerks, from the functions
    python designb/moves.py files                  the same questions to the baked files: jumps between neighbours, feet, the head's turn"""
import json, math, os, pathlib, subprocess, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT / "giant"), str(ROOT), str(ROOT / "take"), str(ROOT / "src")]
import gait, cast_new as C
from gait import ease, glide, hill, FEET, Keys, wander
from reacher import Reacher
WHO = dict(hero="feeds. Eats low until te -4.9, lifts its head until -1.3 (this is the shadow we see from 4 to 9 s), closes its lips round the stalk at -.5, tears the first strip at .46, chews, lowers its head to our eye level 4.4 to 7.0 with the strip hanging from its lips, looks at where it sees us until 12.2, "
                "head up and fans open when the ground shakes, starts at 13.3 (quick step of the left hind foot), looks after the runner",
           under="walks along the wall with its head low, turns its head to us 8.7 to 10.4 and looks us in the eye until 11.4 (we see that from 11.4 to 12.9 s), slows down from 11.2, stands at 12.6, swings its head up and round until 14.4, fans open, starts back when the runner passes its nose (14.2), looks after it",
           left="walks", over1="walks, head high", over2="walks", west="walks, head high", bank="grazes low, sets a foot now and then, looks up when the ground shakes", calf="stands before its mother and listens, looks round, shifts its feet, starts when the ground shakes (13.4)",
           far_walk="loop, one stride, 3.1 s, in animal space", far_graze="loop of 8 s, in animal space", far_listen="loop of 8 s, in animal space")
LOOP = dict(far_walk=3.1, far_graze=8.0, far_listen=8.0); SPAN = dict(hero=(-16, 27), under=(-16, 27)); FAR = (-34, 24)                # own time that is baked
DRIVE = ["loadFL", "loadFR", "loadHL", "loadHR", "fanL", "fanR", "breath", "gulp", "grip", "gulp_height", "belly_x", "belly_y", "belly_z", "spreadFL", "spreadFR", "spreadHL", "spreadHR", "pull_x", "pull_y", "pull_z", "strip", "torn", "hold"]
if not (ROOT / "giant" / "cache" / "floor.npz").exists() and (HERE / "cache" / "floor.npz").exists(): _f = np.load(HERE / "cache" / "floor.npz"); C._g.update({k: _f[k] for k in _f.files})
R = Reacher(); NAMES = list(R.names); _made = {}
def once(f):
    """Things that stay the same are worked out once."""
    def g(): return _made[f.__name__] if f.__name__ in _made else _made.setdefault(f.__name__, f())
    return g
def mover(name): return gait.mover(R, C.GIANTS[name]["seed"] if name in C.GIANTS else 11 + list(LOOP).index(name))
def stand(name, **k): g = C.GIANTS[name]; return gait.Stand(mover(name), g["at"], ground=C.ground, size=g["size"], press=C.PRESS, **k)
def jolt(t, up=.13, down=.50): return (1 - math.exp(-t / up)) ** 3 * math.exp(-t / down) * 2.1 if t > 0 else 0.0                       # a start: quick, but it weighs tons; then slowly gone. Highest about 1
def add(o, **k): [o.__setitem__(n, o[n] + np.asarray(v, float)) for n, v in k.items()]; return o
def seen_us(at, step=.1):
    """The place where one at `at` sees our eye, for its own times -16 to 32: we are seen where we were when the light left us. Evened out over half a second, as a slow heavy head follows."""
    import path
    T = np.arange(-17, 33, step); t = np.arange(-14, 26, .02); E = np.array([path.eye(min(max(q, -11.9), 25.9))[0] for q in t]); arrive = np.maximum.accumulate(t + np.linalg.norm(E - np.asarray(at), axis=1) / 4); P = np.stack([np.interp(T, arrive, E[:, c]) for c in range(3)], 1); return Keys(T, P)
def meets_us(at, step=.1):
    """The place of our eye at the moment in which it receives what one at `at` sends out at its own time: who looks there looks at us in the picture. (Where it sees us itself lies further back: seen_us.)"""
    import path
    t = np.arange(-11.9, 25.9, .02); E = np.array([path.eye(q)[0] for q in t]); T = np.arange(-17, 33, step); leave = np.maximum.accumulate(t - np.linalg.norm(E - np.asarray(at), axis=1) / 4); return Keys(T, np.stack([np.interp(T, leave, E[:, c]) for c in range(3)], 1))
# ------------------------------------------------------------ the hero
HERO_WATCH = (.95, 4.70, 3.30)                                    # back of its skull while it looks at us, animal space
@once
def hero_():
    M = mover("hero"); S = stand("hero", steps=[("HL", -14.2, -12.8, .02, -.10, 2), ("FL", -10.6, -9.2, -.03, .14, -3), ("FR", -2.25, -.9, .05, .30, 4), ("HR", 2.5, 3.9, -.05, .16, 3), ("FL", 5.4, 6.7, .05, .12, 4), ("HL", 13.40, 13.98, .10, .46, 7), ("FR", 16.9, 18.1, -.02, -.10, -3), ("HR", 21.6, 23.0, 0, .02, 0)]); x, y, h = S.x; A = gait.rot(gait.Z, -h); return M, S, seen_us(A @ np.array(HERO_WATCH) + (x, y, S.z0)), A
def hero_state(te):
    M, S, us, A = hero_(); a, b = C.HERO["lift"]; c0, c1 = C.HERO["lower"]; e = c0 - .4; t = e - .5 * math.log1p(math.exp(min((e - te) / .5, 60))); o = M.lifting(t, a, b)                       # its clock at the stalk comes to rest when it begins to lower its head
    if te > c0 - .7:
        w = A.T @ (us.at(te, .55, .25) - (A @ np.array(HERO_WATCH) + (S.x[0], S.x[1], S.z0))); az, el = math.degrees(math.atan2(w[0], w[1])), math.degrees(math.atan2(w[2], math.hypot(w[0], w[1]))); jaw, nod, wig = M.chewing(te, 1.0, (1.0, 2.5), 3.6); near = hill((te - 9.6) / 5.0)
        o2 = M.listening(te, np.array(HERO_WATCH) + (0, -.42 * near, .10 * near), (4 * math.log1p(math.exp((az - 4) / 4)) - 40, .40 * el - 13, -.30 * el), 0.0, .10); add(o2, body=(0, -.10 - .10 * near, -.04), look=(0, nod, 0), pitch=-.8, fore=(5, -1.5, 0)); o2.update(jaw=jaw, lips=np.array((.05, .55, .6 * wig)), eye=np.array((15.0, .35 * el)), calm=.7, gulp=M.swallow(te, 9.5), ears=np.array((-6.0, -14.0)), blade=.04)
        o = M.blend(o, o2, te, c0, c1, .10, (-.05, .50))
    if te > 11.7:
        q = M.listening(te, (.10, 5.05, 5.55), (-17, 3, 0), 1.0, .3); add(q, body=(0, -.17, .03), fore=(0, 1.0, 0)); q["lips"] = np.array((.05, .55, 0.0)); o = M.blend(o, q, te, C.HERO["alarm"][0] - .15, C.HERO["alarm"][1] + .25, .05, curve=glide)
        q = M.listening(te, (-.75, 4.95, 5.35), (-41, 2, 0), .75, .45); add(q, body=(.03, -.06, 0)); q["lips"] = np.array((.05, .5, 0.0)); o = M.blend(o, q, te, 14.3, 16.4)
        if te > 17.5: jaw, nod, wig = M.chewing(te, ease((te - 19.2) / 1.2), (1.0, 2.5), 3.6); q = M.listening(te, (-.30, 5.0, 4.75), (-12, -13, 0), .1, .8); add(q, look=(0, nod, 0)); q.update(jaw=jaw + (.6, 0), lips=np.array((.05, .4, wig))); o = M.blend(o, q, te, 17.8, 20.4)
        j, j2, j3 = jolt(te - 13.24), jolt(te - 13.30, .16, .65), jolt(te - 13.24, .20, .55); add(o, body=(.15 * j, -.05 * j, -.085 * j), fore=(4 * j, 1.5 * j, 3 * j), hind=(-3 * j, 0, 3 * j), poll=(.26 * j2, -.30 * j2, -.26 * j2), look=(9 * j2, -7 * j2, 4 * j2), ears=(52 * j3, 60 * j3))
    left = 1 - .45 * ease((te - 1.2) / 4.0) - .55 * ease((te - 19.5) / 6.0); o["strip"] = dict(L=max(left, 0.0) if te > C.HERO["hook"] else 0.0, torn=max(te - C.HERO["torn"], 0.0)); return o
def hero(te): return hero_()[0].pose(te, hero_state(te), hero_()[1])
# ------------------------------------------------------------ the one we overtake
def gaze(M, S, te, o, us, side="L"):
    """Degrees (to the LEFT, up: as in state["eye"]) by which the eyes have to turn in the head for the eye on that side to look straight at `us` (world), in state o."""
    x, y, z, h = S.place(te); A = gait.rot(gait.Z, -h); H = M.look(*o["look"]); b = M.rig.b["eye" + side]; c = np.asarray(b["head"], float); d = gait.unit(np.asarray(b["tail"], float) - c); v = gait.unit(H.T @ (A.T @ (np.asarray(us) - (x, y, z)) / S.k - np.asarray(o["poll"], float)) + M.poll - c)
    f, u, q, r = d @ M.F, d @ M.U, v @ M.U, math.hypot(d @ M.F, d @ M.U); up = math.degrees(math.asin(np.clip(q / r, -.98, .98)) - math.atan2(u, f)); w = gait.rot(gait.X, up) @ d; to = (math.atan2(v @ gait.X, v @ M.F) - math.atan2(w @ gait.X, w @ M.F) + math.pi) % (2 * math.pi) - math.pi; return np.array((-math.degrees(to), up))
@once
def under_us(): return meets_us(np.array(pose_at("under", 10.6)))
def pose_at(name, te): M, S = globals()[name + "_"](); x, y, z, h = S.place(te); return gait.rot(gait.Z, -h) @ np.array((-1.3, 5.0, 3.2)) * S.k + (x, y, z)              # about where its skull is
@once
def under_(): M = mover("under"); return M, gait.Stroll(M, C.way("under"), C.GIANTS["under"]["stop"], press=C.PRESS, steps=[("FL", 14.36, 14.96, -.02, -.44, -2), ("HR", 18.4, 19.8, .04, -.10, 3), ("FR", 23.7, 25.0, 0, .06, 0)])
def under_state(te):
    M, W = under_(); o = W.state(te, 1.0); k = ease((te - 8.7) / 1.7) * glide((14.3 - te) / 2.9, .3); add(o, poll=(-1.25 * k, -.50 * k, .10 * k), look=(-60 * k, 5 * k, 4 * k), ears=(40 * k, -8 * k)); o["calm"] = .9 * k
    if k: g = gaze(M, W, te, o, under_us().at(te, .4)); o["eye"] = o["eye"] + k * g / (1 + np.sum((g / 30) ** 4)) ** .25              # its left eye meets ours; an eye turns 30 degrees at most
    if te > 11.0:
        q = M.listening(te, (0, 3.5, 7.80), (-6, -5, 0), 1.0, .35); add(q, body=(0, -.08, .02)); o = M.blend(o, q, te, 11.5, 14.4, .20, curve=glide); j, j2 = jolt(te - 14.08), jolt(te - 14.14, .16, .75); add(o, body=(0, -.24 * j, -.05 * j), fore=(0, 2.2 * j, 0), poll=(0, -.52 * j2, -.16 * j2), look=(0, 9 * j2, 0), ears=np.full(2, 40 * jolt(te - 14.08, .24, .60)))
        if te > 14.5: q = M.listening(te, (.55, 3.35, 7.70), (44, -5, 0), .8, .4); o = M.blend(o, q, te, 14.9, 17.1)
        if te > 18.5: q = M.listening(te, (.1, 3.7, 7.45), (4, -14, 0), .15, 1.0); o = M.blend(o, q, te, 19.0, 21.8)
    return o
def under(te): return under_()[0].pose(te, under_state(te), under_()[1])
# ------------------------------------------------------------ those that only walk
def walker(name, low, phase):
    def make(): M = mover(name); return M, gait.Stroll(M, C.way(name), phase=phase, press=C.PRESS, since=-80.0)
    make.__name__ = name + "_"; get = once(make)
    def f(te): M, W = get(); d = low + .12 * wander(te, 6.5, M.seed + 91, 2.2)[0]; o = W.state(te, min(max(d, 0), 1)); jaw, nod, wig = M.chewing(te, .8 if M.seed % 2 else 0.0); o["jaw"] = o["jaw"] + jaw; o["lips"][2] += .5 * wig; return M.pose(te, o, W)
    f.stands = lambda: get()[1]; return f
left, over1, over2, west = walker("left", .38, .30), walker("over1", .13, .0), walker("over2", .24, .62), walker("west", .14, .45)
# ------------------------------------------------------------ bank grazes, calf listens
@once
def bank_(): return mover("bank"), stand("bank", steps=[("HL", -31.0, -29.6, .02, -.12, 2), ("FR", -26.1, -24.7, -.02, .12, -3), ("HR", -19.6, -18.2, -.03, -.06, 0), ("FL", -12.0, -10.6, .03, .22, 3), ("HR", -6.8, -5.4, .02, .16, -2), ("FR", .9, 2.3, .02, .28, 4), ("HL", 7.2, 8.6, -.03, .20, 0), ("FL", 14.1, 15.5, .0, .05, -2), ("HR", 20.3, 21.7, 0, 0, 0)])
def bank(te):
    M, S = bank_(); o = M.grazing(te, 6.0, .0)
    if 12.6 < te < 21.5: q = M.listening(te, (-.2, 4.9, 5.7), (30, 0, 0), .9, .4); q["jaw"] = np.array((.6, 0.0)); o = M.blend(o, q, te, 13.3, 15.6, curve=glide) if te < 17.4 else M.blend(q, o, te, 18.2, 21.2)               # the ground shook: it looks up, then eats on
    return M.pose(te, o, S)
@once
def calf_(): return mover("calf"), stand("calf", steps=[("FR", -29.0, -27.9, .03, .08, 4), ("HL", -22.4, -21.3, -.02, -.10, -3), ("FL", -9.4, -8.3, .02, .05, 3), ("HR", 5.9, 6.9, .05, .12, 5), ("FR", 7.6, 8.6, .02, .00, 2), ("HL", 15.6, 16.7, .05, .02, 3), ("FR", 22.0, 23.1, -.03, .05, 0)])
def calf(te):
    M, S = calf_(); k = ease((te - 13.3) / .8) * ease((18.5 - te) / 2); o = M.listening(te, (0, 3.45 - .1 * k, 7.75 + .2 * k), (18 * k, -10 + 8 * k, 0), .85 * k, 1.25 - .8 * k); j = jolt(te - 13.45); add(o, body=(-.10 * j, -.10 * j, -.08 * j), ears=np.full(2, 45 * jolt(te - 13.45, .20, .60)), poll=(0, -.25 * j, -.1 * j)); return M.pose(te, o, S)
# ------------------------------------------------------------ loops for the far herd, in animal space
@once
def far_walk_(): M = mover("far_walk"); return M, gait.Stroll(M, gait.Way([(0, 0), (0, 40)], start=10.0))
@once
def far_graze_(): M = mover("far_graze"); return M, gait.Stand(M)
@once
def far_listen_(): M = mover("far_listen"); return M, gait.Stand(M)
def far_walk(te): M, W = far_walk_(); return M.pose(te, W.state(te, .15), W)
def far_graze(te): M, S = far_graze_(); return M.pose(te, M.grazing(te, 6.0, 0.0), S)
def far_listen(te): M, S = far_listen_(); return M.pose(te, M.listening(te), S)
# ------------------------------------------------------------ what others call
def pose(name, te): return globals()[name](float(te))
def stands(name): f = globals()[name]; return f.stands() if hasattr(f, "stands") else globals()[name + "_"]()[1]
def _round(name, te):
    """A loop: towards its end it melts into the round before."""
    L = LOOP[name]; te = te % L; w = ease((te - .60 * L) / (.40 * L)); return [(pose(name, te), 1 - w)] + ([(pose(name, te - L), w)] if w else [])
def matrices(name, te): return pose(name, te).matrices(NAMES) if name not in LOOP else sum(P.matrices(NAMES, False) * w for P, w in _round(name, te))
def soft(P):
    s = P.soft; g, gh = s["gulp"]; st = s["strip"] or {}; p = s["pull"]; o = [s["load"][q] for q in ("FL", "FR", "HL", "HR")] + [s["fan"]["L"], s["fan"]["R"], s["breath"], (1 - g) if gh > 1e-5 else 0.0, s["grip"], gh, *s["belly"], *[s["spread"][q] for q in ("FL", "FR", "HL", "HR")], 0.0, -p, -p * p / 6, st.get("L", 0.0), min(st.get("torn", 0.0) * 20, 1.0), s["hold"]]; return np.array(o, np.float32)
def drive(name, te): return soft(pose(name, te)) if name not in LOOP else sum(soft(P) * w for P, w in _round(name, te))
def span(name): return np.arange(0, round(LOOP[name] * 30) + 1) / 30 if name in LOOP else np.arange(SPAN.get(name, FAR)[0] * 30, SPAN.get(name, FAR)[1] * 30 + 1) / 30
def bake(name):
    t0 = time.time(); T = span(name); M, D, pl = [], [], []
    for t in T:
        if name in LOOP: M.append(matrices(name, t)); D.append(drive(name, t)); pl.append((0, 0, 0, 0))
        else: P = pose(name, t); M.append(P.matrices(NAMES)); D.append(soft(P)); pl.append(P.place)
    f = HERE / "moves" / f"{name}.npz"; f.parent.mkdir(exist_ok=True); g = f.with_name("tmp_" + f.name); np.savez(g, te=T.astype(np.float32), bones=np.array(NAMES), M=np.array(M, np.float32), drive_names=np.array(DRIVE), drive=np.array(D, np.float32), place=np.array(pl, np.float32), size=np.float32(1.0 if name in LOOP else C.GIANTS[name]["size"])); g.replace(f); print(f"{f.name}: te {T[0]:.0f} to {T[-1]:.1f}, {len(T)} moments, {len(NAMES)} bones, {f.stat().st_size / 2**20:.1f} MB, {time.time() - t0:.0f} s", flush=True)
def prints():
    """Every footprint. Those that stand came along their way long before (te about -200): the last places are the four standing feet."""
    o = {}
    for n, g in C.GIANTS.items():
        l = []; S = stands(n)
        if "at" in g:
            M = mover(n); W = C.way(n); v = M.stride * W.size / M.period; L = float(np.linalg.norm(np.diff(np.array(g["way"], float), axis=0), axis=1).sum()); e = L / v; B = gait.Stroll(M, W, (e - 1, e + 1), press=C.PRESS, since=-3.0, until=e + 6); l += [[q, *[round(float(v_), 3) for v_ in (x, y, a)], round(float(on - e - 200), 2), round(float(off - e - 200), 2)] for q in FEET for on, off, x, y, a in B.lists[q][:-1]]
        l += [[q, *[round(float(v_), 3) for v_ in (x, y, a)], round(float(on), 2), round(float(off), 2)] for q in FEET for on, off, x, y, a in S.lists[q]]; o[n] = l
    f = HERE / "moves" / "prints.json"; f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(o)); print(f.name, {n: len(v) for n, v in o.items()}); return o
def _tell(name, T, V, W, down, lab, more="", fps=30):
    """V (T, points, 3) in world metres, W: per foot (T, 2, 3) ball and toe tip, down: per foot (T,) stands on the ground."""
    out = [f"{name}:"]
    for q in FEET:
        e = np.flatnonzero(np.diff(np.r_[0, down[q].astype(int), 0])); w = 0
        for i, j in zip(e[::2], e[1::2]):
            i2 = i + 11 if i else 0
            if j - i2 > 3: d = np.linalg.norm((W[q][i2:j] - W[q][(i2 + j) // 2])[..., :2], axis=2); w = max(w, float(d[:, 1].max()), float(d[:int(len(d) * .8), 0].max()))      # the toe tip to the last moment, the ball while the toes lie flat
        out.append(f"{q} slides {100 * w:.2f} cm")
    a = np.linalg.norm(np.diff(V, 2, axis=0), axis=2) * fps * fps; o = np.argsort(-a.max(0)); i = [j for j in o if not lab[j].startswith("ear")][:4]; e = [j for j in o if lab[j].startswith("ear")][:1]; print(" | ".join(out) + more); print("   pushes (m/s2):", ", ".join(f"{lab[j]} {a[:, j].max():.0f} at {T[a[:, j].argmax() + 1]:.2f}" for j in i + e), flush=True)
def check(name, fps=30):
    T = np.arange(0, LOOP[name], 1 / fps) if name in LOOP else np.arange(*((-16, 24) if name in SPAN else (-20, 20)), 1 / fps); b = R.rig.b; Q = [pose(name, t) for t in T]; k = Q[0].size; lab = [n + e for n in NAMES for e in ("", "+")]
    W = {q: np.array([p.world([p.at("toes" + q, b["foot" + q]["tail"]), p.at("toes" + q, b["toes" + q]["tail"])]) for p in Q]) for q in FEET}; V = np.array([p.world([p.at(n, x) for n in NAMES for x in (b[n]["head"], b[n]["tail"])]) for p in Q]); r = [max(p.soft["reach"].values()) for p in Q]; st = [p.soft["stretch"] for p in Q]; h = V[:, lab.index("head"), 2] - Q[0].place[2]; v = np.linalg.norm(np.diff(V[:, lab.index("head")], axis=0), axis=1) * fps
    _tell(name, T, V, W, {q: np.array([p.soft["down"][q] for p in Q]) for q in FEET}, lab, f" | legs reach {max(r):.3f} at {T[int(np.argmax(r))]:.1f}, neck {min(st):.3f} at {T[int(np.argmin(st))]:.1f} to {max(st):.3f} at {T[int(np.argmax(st))]:.1f}, skull {h.min():.1f} to {h.max():.1f} m up, {100 * v.min():.1f} to {100 * v.max():.0f} cm/s", fps)
def files(names=None):
    b = R.rig.b; lab = [n + e for n in NAMES for e in ("", "+")]
    for n in names or WHO:
        f = np.load(HERE / "moves" / f"{n}.npz"); T, M = f["te"], f["M"].astype(float); at = lambda bone, x: np.einsum("tij,j->ti", M[:, NAMES.index(bone), :, :3], np.asarray(x, float)) + M[:, NAMES.index(bone), :, 3]; V = np.stack([at(m, x) for m in NAMES for x in (b[m]["head"], b[m]["tail"])], 1); D = dict(zip([str(x) for x in f["drive_names"]], f["drive"].T)); assert [str(x) for x in f["bones"]] == NAMES and np.isfinite(M).all() and np.isfinite(f["drive"]).all()
        W = {q: np.stack([at("toes" + q, b["foot" + q]["tail"]), at("toes" + q, b["toes" + q]["tail"])], 1) for q in FEET}; H = M[:, NAMES.index("head"), :, :3] / np.cbrt(np.linalg.det(M[:, NAMES.index("head"), :, :3]))[:, None, None]; g = np.degrees(np.arccos(np.clip((np.einsum("tij,tij->t", H[1:], H[:-1]) - 1) / 2, -1, 1))); dd = np.abs(np.diff(H[2:] - 2 * H[1:-1] + H[:-2], 0, axis=0)).max((1, 2)); d = np.abs(np.diff(f["drive"], axis=0)).max(0); worst = np.argsort(-d)[:3]
        _tell(n, T, V, W, {q: D["load" + q] > .02 for q in FEET}, lab, f" | head turns up to {30 * g.max():.0f} deg/s at {T[g.argmax()]:.1f}, second difference {math.degrees(dd.max()):.2f} deg at {T[dd.argmax() + 1]:.2f}, of all places {1000 * np.linalg.norm(np.diff(V, 2, axis=0), axis=2).max():.1f} mm | drive steps " + ", ".join(f"{DRIVE[i]} {d[i]:.2f}" for i in worst) + (f" | ends meet within {1000 * np.abs(M[-1] - M[0]).max():.2f} mm" if n in LOOP else ""))
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if "=" not in x]; k = dict(x.split("=") for x in sys.argv[1:] if "=" in x); names = a[1:] or list(WHO); jobs = int(k.get("jobs", 1))
    if a[0] == "prints": prints()
    elif a[0] == "files": files(a[1:])
    elif jobs > 1:
        J = []; env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
        for n in names:
            while len([j for j in J if j.poll() is None]) >= jobs: time.sleep(.1)
            J.append(subprocess.Popen([sys.executable, __file__, a[0], n], env=env))
        bad = [n for n, j in zip(names, J) if j.wait()]; sys.exit(f"stopped: {bad}" if bad else 0)
    else: [dict(bake=bake, check=check)[a[0]](n) for n in names]
