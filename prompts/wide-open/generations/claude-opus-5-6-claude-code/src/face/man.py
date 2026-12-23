"""The stranger's body and clothes, as one baked performance per scene. The skeleton, flesh and cloth solver are a snapshot of the `people` folder (face/kit), the person,
the acting and the head are mine. Runs on the processor:  py/bin/python face/man.py sit | late       -> out/face/man_<scene>.npz
Everything is in room metres, 60 frames a second; cloth and skin are kept at 30 a second as whole numbers of .1 mm."""
import math, os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face/kit", f"{HERE}/src"]
import numpy as np
import clock, core, cloth, skin
import body
from body import Person, solve, matrices, pose_parts, IX, BONES
from cast import P, crossed, lerp, turn, wander

smooth, smoother, H = clock.smooth, clock.smoother, .0105
MAN = Person(age=44, female=0, H=1.78, fat=.10, muscle=.5, seed=11); MAN.stoop = 3
WEAR = [("trousers", dict(kind="trousers", ease=.022, leg=.93), dict(bend=3e-5, thick=.005)), ("shirt", dict(kind="top", ease=.022, sleeve=.33, hem=.10, neck=.064, scoop=.002), dict(bend=5e-5, thick=.008))]
TIMES = dict(sit=(2.6, 5.9), late=(57.6, 68.6)); MAT = .014; END = 71.2          # up to 68.6 s simulated; longer.py goes on to END with the same bones
EYES = np.array([0., .080, 1.78 - .119])                                    # the middle between his eyes in the standing body: where my head goes


def grid(t):
    """beats at the tempo he was baked with (137 a minute, before 17:40). Must stay as it is: the bones have to fit the baked cloth. dance.tempo() brings it all to the music afterwards"""
    return t / clock.BEAT


def beat(t, s=0.):
    return math.sin(math.pi * (grid(t) + s))


# ---------------------------------------------------------------- what he does
SIT = dict(crossed(.03, .95, -9, 15), handR=(.085, .225, .215), elbowR=(1, -.5, -.3), fingersR=(-1, .35, -.05), palmR=(.1, .1, 1), handL=(-.065, .245, .235), elbowL=(-1, -.5, -.3), fingersL=(1, .25, -.05), palmL=(-.1, .1, 1), curlR=(.25, .30, .32, .36, .40), curlL=(.25, .30, .34, .36, .40))


SEAT = [1.057, .402, -80.]; LEAN = [16.2, 7.3, 8.5]; TURN = 7.                              # where he drops down beside us, and how far he leans over when he takes our hand


def place(t):
    M = np.eye(4)
    if t < 45:
        x, y, a = 1.087, .353, -47.
    else:
        q = smoother(63.05, 64.25, t); a0, a1 = -146., SEAT[2]; x, y, a = .80 + (SEAT[0] - .80) * q, 1.42 + (SEAT[1] - 1.42) * q, a0 + (a1 - a0) * q
    M[:3, :3] = turn(a); M[:3, 3] = (x, y, MAT); return M


def to(M, world, eye):
    d = M[:3, :3].T @ (np.asarray(world, float) - (M[:3, 3] + M[:3, :3] @ np.asarray(eye, float))); return np.array([math.degrees(math.atan2(d[0], d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), 0.])


def pose(t):
    b = math.sin(2 * math.pi * t / 4.1); M = place(t); us = (0, .05, .82)
    if t < 45:
        q = dict(SIT); k = smoother(3.35, 3.95, t) * (1 - smoother(4.85, 5.5, t)); sh = smoother(3.92, 4.18, t) * (1 - smoother(4.42, 4.95, t)); e = (0, .14, .80)
        q["spine"] = (15 + 1.2 * b - 4 * sh, 2.5 * k, -4 - 17 * k); q["shrug"] = (1.5 * b + 13 * sh, 1.5 * b + 16 * sh); healer = to(M, (0, 3.7, .75), e); l = healer + (to(M, us, e) - healer) * k; l[0] = max(-76, l[0]); l += np.array([1.2 * wander(t, 1), 1.0 * wander(t, 2) + 3 * (1 - k) * 0, 1.5 * wander(t, 3) + 7.5 * sh]); q["look"] = tuple(l); q["neck"] = (0, 0, 0); return q
    q = smoother(63.05, 64.25, t); s = beat(t); amp = 1.25; w = .095; up_ = abs(math.cos(math.pi * grid(t))) * .022
    st = P(hips=(.055 * s * amp, .01, .905 - .012 * (1 - s * s) - up_), tilt=(3, -4.2 * s * amp, 5 * s * amp), spine=(-4 + 2 * b, 6.5 * s * amp, -7 * s * amp), kneeR=(.24, 1, 0), kneeL=(-.24, 1, 0), shrug=(17, 17))
    for S, x in (("R", 1), ("L", -1)):
        u = max(0, -s * x) ** 1.5 * amp; a = math.radians(-26 * u); st["foot" + S] = (x * (w + .02), -.012, .075 + .04 * u); st["toe" + S] = (x * .24 * math.cos(a), math.cos(a), math.sin(a)); st["sole" + S] = (0, -math.sin(a), math.cos(a)); st["toes" + S] = 26 * u; c = beat(t, .5)
        st["hand" + S] = (x * (.33 + .05 * c * x), .12 + .05 * b, 1.93 + .035 * s * x); st["elbow" + S] = (x, .15, -.35); st["fingers" + S] = (x * (.25 + .3 * c * x), .1, 1); st["palm" + S] = (-x * .35, 1, -.1); st["curl" + S] = (.08, .10, .12, .16, .2); st["spread" + S] = 1.
    st["look"] = tuple(to(M, (.1, .3, 1.15), (0, .05, 1.6)) + np.array([5 * wander(t, 80, .5), 4 * wander(t, 81, .5) - 3, 5 * s]))
    if t < 57.55:                                                              # only for the cloth: he puts his arms up before the scene begins, so that the sleeves come along
        k = smoother(56.35, 57.5, t)
        for S, x in (("R", 1), ("L", -1)):
            st["hand" + S] = tuple(np.array([x * .38, .06, .84]) * (1 - k) + np.array(st["hand" + S]) * k + np.array([x * .42, .04, 0]) * math.sin(math.pi * k)); st["elbow" + S] = (x * (1 - .0 * k), -.5 + .65 * k, -.35); st["fingers" + S] = (x * (.1 + .2 * k), .1, -1 + 2 * k) if k < .4 or k > .6 else (x, .1, 0)
    if q <= 0:
        return st
    k = smoother(63.9, 64.55, t); laugh = smooth(65.4, 65.8, t) * (1 - smooth(67.0, 67.6, t)); j = math.sin(2 * math.pi * 4.6 * t) * laugh; e = (0, .16, .80)
    en = dict(SIT); en["hips"] = (0, -.01, .130); en["tilt"] = (-9 + 10 * k, -3 * k, 0); en["spine"] = (13 + (LEAN[0] - 13) * k + 1.0 * b + .9 * j, LEAN[1] * k, LEAN[2] * k); en["shrug"] = (2 + 5 * laugh + 1.4 * j, 2 + 7 * laugh + 1.4 * j)
    G = np.linalg.inv(M) @ np.array([*GRAB(t), 1.]); a = np.array([-.10, .27, .26]) * (1 - k) + G[:3] / MAN.u * k; en["handL"] = tuple(a); GRAB(t); pl = M[:3, :3].T @ np.asarray(getattr(_mv, "S_POLE", (.10, -.85, -.32)), float); en["elbowL"] = tuple(np.array([-.6, -.55, -.2]) * (1 - k) + pl * k); en["fingersL"] = (.6, 1, -.1); en["palmL"] = (.2, -.1, -1); en["handR"] = (.27, .27, .285); en["fingersR"] = (-.25, 1, -.45); en["palmR"] = (-.1, -.35, -1)
    l = to(M, (0, .06, .80), e); hand = to(M, (.40, .32, .56), e); d = smooth(64.95, 65.2, t) * (1 - smooth(65.5, 65.8, t)); l = l + (hand - l) * .55 * d; l += np.array([1.5 * wander(t, 4, .4), 1.4 * wander(t, 5, .4) + 1.0 * j + 5 * math.exp(-((t - 66.55) / .28) ** 2), 4 * wander(t, 6, .25) + 5 * laugh]); en["look"] = tuple(l)
    if t > 67.3:                                                               # he looks at the butterfly on our cup, then after it, out into the morning: head and a little of the chest
        c = smoother(67.5, 67.95, t); g = smoother(68.32, 69.55, t); en["look"] = tuple(np.array(en["look"]) + (to(M, (-.02, .40, .53), e) * .75 - l) * c * (1 - g) + (np.array([74., 5., -5.]) + .4 * (l - to(M, (0, .06, .80), e)) - l) * g); sp = en["spine"]; en["spine"] = (sp[0] - 2.0 * g, sp[1], sp[2] + TURN * g)
    if q >= 1:
        return en
    m = lerp(st, en, q); hp = np.array(m["hips"], float); hp[1] -= .10 * math.sin(math.pi * q); m["hips"] = tuple(hp); ti = np.array(m["tilt"], float); ti[0] += 24 * math.sin(math.pi * q); m["tilt"] = tuple(ti)
    for S, x in (("R", 1), ("L", -1)):                                         # the arms come down at his sides, not across his face
        a = np.array(m["hand" + S], float); a[0] += x * .20 * math.sin(math.pi * q); a[1] += .05 * math.sin(math.pi * q); m["hand" + S] = tuple(a)
    return m


def GRAB(t):
    """his left wrist while he holds our hand: from the hands folder, so that both arms agree"""
    global _mv
    try:
        _mv
    except NameError:
        try:
            old = list(sys.path); keep = {k: sys.modules.pop(k) for k in ("skin", "face") if k in sys.modules}; sys.path.insert(0, f"{HERE}/hands"); import moves as _m; _mv = _m; sys.path[:] = old; sys.modules.update(keep)
        except Exception as e:
            print("hands not read:", repr(e)[:100]); _mv = None
    return np.asarray(_mv.stranger(t)["hand"], float)[:3, 3] if _mv else np.array([.50, .36, .57])


def bones(t):
    return np.einsum("ij,njk->nik", place(t), matrices(solve(MAN, pose(t))))


# ---------------------------------------------------------------- clothes: hung on him, then worn through the whole scene
smoothv = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(x) - a) / (b - a), 0, 1))


def dress(scene):
    t0, t1 = TIMES[scene]; keep0 = t0; t0 = t0 if scene == "sit" else 56.2; h = H; inv = matrices(solve(MAN, pose(t0))); cut = []
    for name, a, b in WEAR:
        V, F = cloth.garment(MAN, h=h, **a); cut.append(dict(V=V, F=F, name=name, hold=V[:, 2] > V[:, 2].max() - .028 if a["kind"] != "top" else None, **b))
    R0 = cut[1]["V"].copy(); sl = np.zeros(len(R0)); arm = np.zeros(len(R0), int)                # the sleeves belong to the arms: they go up with them
    for S in "RL":
        a, w = MAN.J["arm" + S], MAN.J["hand" + S]; L = np.linalg.norm(w - a); e = (w - a) / L; t_ = (R0 - a) @ e; off = np.linalg.norm(R0 - a - t_[:, None] * e, axis=1); on = (np.sign(R0[:, 0]) == np.sign(a[0])) & (off < .13); q_ = np.where(on, smoothv(.02, .13, t_ / L), 0); arm = np.where(q_ > sl, IX["arm" + S], arm); sl = np.maximum(sl, q_)
    C, Pa, G = cloth.hang(MAN, inv, cut, h, log=scene, frames=60, settle=40)
    if scene == "sit":
        V, F, R, top = cloth.shoulders_sheet(MAN, inv, h * 1.05, 1.62, .92, 44, seed=3); C = cloth.again(C, [dict(V=V, F=F, rest=R, name="blanket", bend=1.4e-5, thick=.014, hold=top)], [], h); C = cloth.settle(C, Pa, G, inv, 80)
    M = place(t0); C.X = C.X @ M[:3, :3].T + M[:3, 3]; C.V = C.V @ M[:3, :3].T; n = int(round((t1 - t0) * 60)); Wp = bones(t0); keep = []; clk = time.time(); blanket = np.zeros(C.n, bool)
    for name, a, b, F in C.parts:
        if name == "blanket":
            blanket[a:b] = True
    for f in range(n + 1):
        Wn = bones(t0 + f / 60); Q, Hh = pose_parts(Pa, G, Wn)
        if f % 6 == 0:
            Qo, _ = pose_parts(Pa, G, Wp); bw = cloth.weights(Qo, C.X, .03)
            if blanket.any():
                bw[blanket] = cloth.weights(Qo, C.X[blanket], .06)
            tr = C.pin & ~blanket; bw[tr] = 0; bw[tr, IX["hips"]] = .75; bw[tr, IX["spine"]] = .25; d = cloth.nearest_parts(Qo, C.X, .05, 24)[2]; amt = np.where(C.pin, 1., .25 + .72 * np.exp(-(np.maximum(0, d - .008) / .030) ** 2))
            sa, sb = [(p[1], p[2]) for p in C.parts if p[0] == "shirt"][0]; one = np.zeros((sb - sa, bw.shape[1])); one[np.arange(sb - sa), arm] = 1; bw[sa:sb] = bw[sa:sb] * (1 - sl[:, None]) + one * sl[:, None]; amt[sa:sb] = np.maximum(amt[sa:sb], .985 * sl)
        C.carry(Wp, Wn, bw, amt); C.look(Q, Hh, Wn); C.step(Q, Hh, sub=5, drag=1.8, floor=MAT); Wp = Wn
        if f % 2 == 0 and t0 + f / 60 > keep0 - .001:
            keep.append(C.X.astype(np.float32))
        if f == 60:
            print(f"{scene}: 60 steps in {time.time() - clk:.0f} s, {C.n} points", flush=True)
    return C, np.stack(keep)


def bare(scene):
    """arms, hands, feet and the top of the chest: rest places and weights"""
    t = TIMES[scene][0] + 1.0; W = bones(t); Pa, G = MAN.parts(head=False, fine=False, hands="full"); b = Pa[:, 21].astype(int); Q, Hh = pose_parts(Pa, G, W); isin = lambda *n: np.isin(b, [IX[x] for x in n]); out = {}; p = MAN; u = p.u

    def carried(X, allowed, soft):
        d = core.bonedist(Q, X, len(BONES)); no = np.ones(len(BONES), bool); no[[IX[a] for a in allowed]] = False; d[:, no] = 9; m = d.min(1, keepdims=True); w = np.exp(-(d - m) / (soft + .2 * np.maximum(0, m))); w[:, no] = 0; k = np.sort(w, 1)[:, -4][:, None]; w[w < k] = 0; return w / w.sum(1, keepdims=True)

    nb = p.J["neck"]; ref = {}

    def put(name, sel, h, allowed, soft, keep, box=None):
        lo, hi = core.bounds(Q[sel if box is None else box], .012); V, F = core.mesh(Q[sel], Hh, lo, hi, h, 2); w = carried(V, allowed, soft); I = np.linalg.inv(W); R = np.einsum("nb,bij,nj->ni", w, I[:, :3, :3], V) + w @ I[:, :3, 3]; m = keep(R); V, F, m = core.keep(V, F, m); R, w = R[m], cloth.smooth_weights(w[m], F, len(V), 2); N = core.normals(V, F)
        try:
            R = R + 0; rel = skin.relief(R, N, p)
        except Exception as e:
            rel = np.zeros(len(R))
        if name == "bust":
            rel = rel - .007 * smoothv(.075, .115, np.linalg.norm((R - nb - (0, .02, 0)) * (1, 1, .8), axis=1))        # under the shirt the skin steps back
        if name[:3] == "arm":
            rel = rel - .006 * smoothv(.40, .25, ref[name](R))
        out[name] = dict(R=np.einsum("nb,bij,nj->ni", w, np.linalg.inv(W)[:, :3, :3], V + N * rel[:, None]) + w @ np.linalg.inv(W)[:, :3, 3], F=F, w=w)
    for S, gi, f0 in (("R", 1, 5), ("L", 2, 10)):
        d = p.J["hand" + S] - p.J["arm" + S]; L = np.linalg.norm(d); d = d / L; al = lambda R, d=d, S=S: (R - p.J["arm" + S]) @ d; arms = ["clav" + S, "arm" + S, "fore" + S, "twist" + S, "hand" + S]; fing = [f"f{i}{j}{S}" for i in range(5) for j in "abc"]
        ref["arm" + S] = lambda R, al=al, L=L: al(R) / L; put("arm" + S, Pa[:, 19] == gi, .0040, arms, .016 * u, lambda R, al=al, L=L: (al(R) > .03 * L) & (al(R) < L + .004)); sel = ((Pa[:, 19] == gi) & isin("twist" + S, "hand" + S, "fore" + S)) | ((Pa[:, 19] >= f0) & (Pa[:, 19] < f0 + 5)); put("hand" + S, sel, .0021, ["fore" + S, "twist" + S, "hand" + S] + fing, .0055, lambda R, al=al, L=L: al(R) > L - .012, box=sel & ~isin("fore" + S))
        gl = 3 if S == "R" else 4; sf = isin("foot" + S, "toe" + S, "shank" + S) & (Pa[:, 19] == gl); put("foot" + S, sf, .0038, ["shank" + S, "foot" + S, "toe" + S], .012, lambda R, S=S: R[:, 2] < p.J["foot" + S][2] + .15)
    sel = isin("spine2", "chest", "clavR", "clavL", "neck", "armR", "armL") & (Pa[:, 19] <= 2); nb = p.J["neck"]; put("bust", sel, .0050, ["spine2", "chest", "clavR", "clavL", "neck", "armR", "armL"], .022 * u, lambda R: (np.linalg.norm((R - nb - (0, .02, 0)) * (1, 1, .8), axis=1) < .17 * u) & (R[:, 2] < nb[2] + .035)); return out


def main(scene):
    t = time.time(); C, X = dress(scene); t0, t1 = TIMES[scene]; n = X.shape[0]; T = t0 + np.arange(n) / 30; D = dict(T=T); print(f"{scene}: cloth done {time.time() - t:.0f} s", flush=True); q16 = lambda a: np.clip(np.round(a * 1e4), -32767, 32767).astype(np.int16); names = []
    for name, a, b, F in C.parts:
        V = X[:, a:b]
        for i in range(2):                                                    # the solver's stitches show as grain: one light pass over every frame
            s, l = core.near(F, b - a); V = np.stack([.75 * v + .25 * core.average(v.astype(float), s, l) for v in V])
        D[f"{name}_x"], D[f"{name}_f"], D[f"{name}_r"] = q16(V), F.astype(np.int32), C.rest[[p[0] for p in C.parts].index(name)].astype(np.float32); names.append(name)
    B = np.stack([bones(x) for x in T])
    for name, o in bare(scene).items():
        V = np.stack([np.einsum("nb,bij,nj->ni", o["w"], W[:, :3, :3], o["R"]) + o["w"] @ W[:, :3, 3] for W in B]); D[f"{name}_x"], D[f"{name}_f"], D[f"{name}_r"] = q16(V), o["F"].astype(np.int32), o["R"].astype(np.float32); names.append(name)
    T6 = t0 + np.arange(int(round((t1 - t0) * 60)) + 1) / 60; A = np.eye(4); A[:3, 3] = EYES; B6 = [bones(x) for x in T6]; D["head"] = np.stack([W[IX["head"]] @ A for W in B6]); D["neck"] = np.stack([W[IX["neck"]] @ A for W in B6]); D["chest"] = np.stack([W[IX["chest"]] @ A for W in B6]); D["T6"] = T6; D["names"] = np.array(names)
    np.savez(f"{HERE}/out/face/man_{scene}.npz", **D); print(f"{scene}: " + ", ".join(f"{k} {D[k + '_x'].shape[1]}" for k in names) + f"; {n} frames, {os.path.getsize(f'{HERE}/out/face/man_{scene}.npz') // 1000000} MB, {time.time() - t:.0f} s", flush=True)


def fit():
    """finds the seat and the lean that bring his left shoulder to where the hands folder has it"""
    from scipy.optimize import least_squares
    goal = np.array([.93, .26, .63])
    def err(x):
        SEAT[0], SEAT[1] = x[0], x[1]; LEAN[:] = [x[2] * 10, x[3] * 10, x[4] * 10]; W = bones(65.2); m = W[IX["armL"]]; s = m[:3, :3] @ MAN.J["armL"] + m[:3, 3]; return np.r_[(s - goal) * 40, (x[0] - 1.13) * 3, (x[1] - .425) * 3, (x[2] - 2.0) * .4, (x[3] + .8) * .3, (x[4] - .9) * .3]
    r = least_squares(err, [1.13, .425, 2., -.8, .9], diff_step=1e-3); e = err(r.x)[:3] / 40; print("SEAT", np.round(SEAT, 3), "LEAN", np.round(LEAN, 1), "off by mm", np.round(e * 1000, 1)); H_ = bones(65.8)[IX["head"]] @ np.r_[EYES, 1]; print("eyes at", np.round(H_, 3))


if __name__ == "__main__":
    fit() if sys.argv[1] == "fit" else main(sys.argv[1])
