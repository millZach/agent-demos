"""Look at the posed listener without Blender. Sculpted parts are cached, so changing a pose takes seconds.
    python alien/preview.py sun|eye|hand|figure ... [--fine]     pictures go to look/alien/_<name>.jpg"""
from kit import *
import hashlib, sys, skeleton as sk
from body import Body, EYES, from_hand
from head import Head, eyeballs
import parts as pt
FACE = ["head", "eye_R", "eye_L", "halo_R", "halo_L", "haw_R", "haw_L", "feelers", "bristles"]; rigid = lambda v, bone: (np.full((len(v), 1), sk.IDX[bone]), np.ones((len(v), 1), np.float32))
C1, C2 = (.36, .33, .30), (.10, .085, .075); sys.path.insert(0, str(ROOT / "src")); import world
def parts(fine=False):
    """{name: (points, quads, colour, weights)} in the resting pose."""
    hh, hb, hs = (.26, .12, .3) if fine else (.42, .22, .5); key = hashlib.md5(b"".join((HERE / f).read_bytes() for f in ("kit.py", "head.py", "arm.py", "body.py")) + repr((hh, hb, hs)).encode()).hexdigest()[:10]; f = CACHE / f"parts_{key}.npz"; H = Head(); B = Body()
    if not f.exists():
        for old in CACHE.glob("parts_*.npz"): old.unlink()
        fn = lambda P: np.where((np.linalg.norm(P * A(1, 1, 1) - np.where(P[:, :1] > 0, 1, -1) * A(1, 0, 0) * EYE_[0] - EYE_ * A(0, 1, 1), axis=1) < 4.2) | (P[:, 1] > 9), hh / 2, hh); a = H.mesh(hh / 2, size=fn); b = B.mesh(hb); np.savez(f, hv=a[0], hq=a[1], bv=b[0], bq=b[1])
    z = np.load(f); out = {"head": (z["hv"] + EYES, z["hq"], C1), "body": (z["bv"], z["bq"], C1)}
    for h in H.halo: n = "R" if h.side > 0 else "L"; v, q, uv = h.sheet(hs); out["halo_" + n] = (v + EYES, q, C1, sk.halo_weights(h, uv))
    for (v, t, c), n in zip(eyeballs(), "RL"): out["eye_" + n] = (v + EYES, t, c)
    for sd, n in ((1, "R"), (-1, "L")):
        for d, (v, q) in B.arm.nails().items(): v = from_hand(v) * A(sd, 1, 1); out[f"nail_{d}_{n}"] = (v, q if sd > 0 else q[:, ::-1], C2)
    for sd, n in ((1, "R"), (-1, "L")): v, q = pt.haw(sd); out["haw_" + n] = (v, q, (.45, .40, .38), rigid(v, "haw_" + n))
    for k, v, q, r in (("feelers", *pt.feelers(H)), ("bristles", *pt.bristles(H))): out[k] = (v + EYES, q, (.75, .70, .62), sk.head_weights(r, H))
    for k, (v, q) in pt.cord(B.arm).items(): out[k] = (v, q, dict(cord=(.45, .45, .44), beads=(.30, .15, .09), ring=(.55, .50, .40))[k], rigid(v, "fore3_R"))
    w = CACHE / f"weights_{hashlib.md5((HERE / 'skeleton.py').read_bytes() + key.encode()).hexdigest()[:10]}.npz"
    if not w.exists():
        for old in CACHE.glob("weights_*.npz"): old.unlink()
        a, b = sk.head_weights(z["hv"], H), sk.body_weights(z["bv"], B.arm); np.savez(w, ai=a[0], aw=a[1], bi=b[0], bw=b[1])
    y = np.load(w); T = {"head": (y["ai"], y["aw"]), "body": (y["bi"], y["bw"])}
    for k in out:
        if len(out[k]) == 4: continue
        if k in T: tab = T[k]
        else: bone = k if k.startswith("eye") else f"{k[5:7]}_3_{k[-1]}"; tab = (np.full((len(out[k][0]), 1), sk.IDX[bone]), np.ones((len(out[k][0]), 1), np.float32))
        out[k] = (*out[k], tab)
    return out
from head import EYE as EYE_
def posed(P, M, only=None): return [(sk.skin(v, t, M), q, c) for n, (v, q, c, t) in P.items() if only is None or n in only]
SUN = world.to_sun()
def eye_cam(M, pitch=0, yaw=0, fov=90):
    e, d, u = sk.eye_point(M); r = np.cross(d, u); d = sk.rot(r, pitch) @ d; u = sk.rot(r, pitch) @ u; return persp(e, e + sk.rot(u, -yaw) @ d, fov, u)
if __name__ == "__main__":
    what = [a for a in sys.argv[1:] if not a.startswith("-")] or ["sun", "eye"]; P = parts("--fine" in sys.argv); t = time.time(); stand, up = sk.pose(), sk.pose(**sk.POSES["raise_hand"]); pics, lab = [], []
    if "sun" in what:
        for n, M in (("arm down", stand), ("arm raised", up)): S = Scene(posed(P, M), ndir=1); pics.append(S.view(ortho(-SUN, (0, 0, 150), 330), 760, 760, black=True)); lab.append(n)
        sheet("look/alien/_sun.jpg", pics, 2, lab); pics, lab = [], []
    if "eye" in what:
        for n, M, Ms, pt in (("opening: hand up, shadow still down", up, stand, -14),):
            hide = {*FACE}; body = posed(P, M, [k for k in P if k not in hide]); S = Scene(body, ground=0, ndir=24); d = tuple(unit(SUN)); cam = eye_cam(M, pt, yaw=12); im = {}
            for k, m in (("ground", Ms), ("hand", M)): S.suns[d] = Scene(posed(P, m), ndir=1).depth(A(*d), 3000); im[k] = S.view(cam, 1280, 720, sun=d, bg=(.02, .03, .07), sunlight=2.4)      # old light on the ground, new light on us
            us = Scene(body, ndir=1).view(cam, 1280, 720, black=True)[..., :1] == 0; pics.append(np.where(us, im["hand"], im["ground"])); lab.append(n)
        sheet("look/alien/_eye.jpg", pics, 1, lab); pics, lab = [], []
    if "figure" in what:
        for n, M, e, sun in (("stand", stand, (420, 820, 190), (-.7, .6, .7)), ("stand, side", stand, (930, 0, 190), (.6, .6, .7)), ("raised", up, (500, -760, 260), (-.7, -.5, .7))): S = Scene(posed(P, M), ground=0, amb=.8); pics.append(S.view(persp(e, (0, 0, 155), 23), 760, 900, sun=sun, bg=(.05, .06, .09))); lab.append(n)
        sheet("look/alien/_figure.jpg", pics, 3, lab)
    if "pool" in what:
        M = sk.pose(**sk.POSES["lean_pool"]); D = sk.pose(**sk.POSES["drink"]); X = Scene(posed(P, M), ndir=24, amb=.8); Y = Scene(posed(P, D), ndir=24, amb=.8)
        for n, S_, e, tg, f in (("lean_pool, side", X, (520, 60, 60), (0, -40, 25), 36), ("lean_pool, front", X, (120, 520, 160), (0, -30, 25), 34), ("drink, side", Y, (520, 60, 60), (0, -40, 25), 36)): pics.append(S_.view(persp(e, tg, f), 760, 640, sun=(-.42, -.65, .7), bg=(.05, .06, .09))); lab.append(n)
        sheet("look/alien/_pool.jpg", pics, 3, lab); pics, lab = [], []
        print("eye", *[np.round(q, 2) for q in sk.eye_point(M)], "| drink", *[np.round(q, 2) for q in sk.eye_point(D)])
    if "fold" in what:
        for h in (1, .6, .3, 0): S = Scene(posed(P, sk.pose(halo=h), [*FACE, "body"]), ndir=16, amb=.8); pics += [S.view(persp((90, 130, 285), (0, 0, 268), 42), 560, 560, sun=(-.8, .55, .75), bg=(.05, .06, .09)), S.view(persp((-120, -140, 300), (0, -8, 265), 42), 560, 560, sun=(-.8, -.55, .75), bg=(.05, .06, .09))]; lab += [f"open {h}", f"open {h}, behind"]
        sheet("look/alien/_fold.jpg", pics, 4, lab)
    print(f"{time.time() - t:.0f} s")
