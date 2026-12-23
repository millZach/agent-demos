"""The stranger beside us lives on after the simulated bake: from HOLD to man.END every part goes on with the bones of man.pose(), the cloth carried by them as skin is. No simulation.
Called by sleeve.py main() with the arrays of man_late_raw.npz:  D = longer.grow(D)      The raw file itself stays as it is"""
import os, sys, time
import numpy as np
import man, cloth
from man import IX, MAN, BONES
from body import pose_parts

HOLD = 67.3                                                                  # the last moment that is taken from the simulation


def bare():
    """his bare parts at rest with their weights. They take 80 s to make and never change, so they are kept"""
    p = f"{man.HERE}/out/face/bare_late.npz"
    if not os.path.exists(p):
        B = man.bare("late"); np.savez(p, **{f"{n}|{k}": B[n][k] for n in B for k in ("R", "w")})
    d = np.load(p); return {n: dict(R=d[f"{n}|R"], w=d[f"{n}|w"]) for n in {k.split("|")[0] for k in d.files}}


def grow(D):
    clk = time.time(); T = D["T"]; h = int(np.argmin(np.abs(T - HOLD))); n = int(round((man.END - T[0]) * 30)) + 1; new = T[0] + np.arange(n) / 30; W = np.stack([man.bones(t) for t in new[h:]]); W0 = np.linalg.inv(W[0]); q16 = lambda a: np.clip(np.round(a * 1e4), -32767, 32767).astype(np.int16)
    B = bare(); Pa, G = MAN.parts(head=False, fine=False, hands="full"); Q, _ = pose_parts(Pa, G, W[0]); far = 0
    for name in [str(x) for x in D["names"]]:
        X = D[f"{name}_x"]; X0 = X[h].astype(float) * 1e-4
        if name in B and len(B[name]["R"]) == X.shape[1]:
            o = B[name]; w = o["w"]
        else:
            w = cloth.weights(Q, X0, .03); no = np.ones(len(BONES), bool); no[[i for b, i in IX.items() if b[:4] in ("hips", "spin", "ches", "neck", "clav", "armR", "armL", "thig", "shan")]] = False; w[:, no] = 0; w = cloth.smooth_weights(w / np.maximum(w.sum(1, keepdims=True), 1e-9), D[f"{name}_f"], len(X0), 10)
        M = np.einsum("fbij,bjk->fbik", W, W0); V = np.stack([np.einsum("nb,bij,nj->ni", w, m[:, :3, :3], X0) + w @ m[:, :3, 3] for m in M]); go = np.linalg.norm(V - X0, axis=2).max(1); far = max(far, np.linalg.norm(np.diff(V, axis=0), axis=2).max() * 30); D[f"{name}_x"] = np.concatenate([X[:h], q16(V)]); print(f"  {name}: goes on for {len(V)} shapes, moves up to {go.max() * 1000:.0f} mm", flush=True)
    t6 = D["T6"]; h6 = int(round((new[h] - t6[0]) * 60)); T6 = t6[0] + np.arange(int(round((new[-1] - t6[0]) * 60)) + 1) / 60; A = np.eye(4); A[:3, 3] = man.EYES; B6 = [man.bones(x) for x in T6[h6:]]
    for p in ("head", "neck", "chest"):
        N = np.stack([w[IX[p]] @ A for w in B6]); print(f"  {p}: joins within {np.linalg.norm(N[0][:3, 3] - D[p][h6][:3, 3]) * 1000:.1f} mm", flush=True); D[p] = np.concatenate([D[p][:h6], N])
    s = np.stack([(w[IX["armL"]] @ np.r_[MAN.J["armL"], 1])[:3] for w in B6]); print("  left shoulder leaves its place by", np.round(np.linalg.norm(s - s[0], axis=1).max() * 1000), "mm; longest step", round(float(far), 2), "m/s;", f"{time.time() - clk:.0f} s", flush=True); D["T"], D["T6"] = new, T6; return D
