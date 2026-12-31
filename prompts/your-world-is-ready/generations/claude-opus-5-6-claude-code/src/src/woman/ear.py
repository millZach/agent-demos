"""ear.py: hair_up.npz -> hair_ear.npz: the hairs behind the top of her ears. hair.py leaves the whole ear out when it plants the hair, and with it a strip of the skull behind it; the hairs above it all start at one height, and from behind, against the lamp (8.0 to 8.9), one sees
a bright spot of bare skin there like a hole. Here hairs of the same place, those that are not drawn in the film (it draws every 6th), are led on to roots further down and forward; they lie on the skin and go over into their old way after a third of their length. In head space, metres.
  ./W -p -m 1 -t 1 src/woman/ear.py"""
import os, sys
sys.path.insert(0, "/root/worlds/src")
from woman import env, pose
import numpy as np
from scipy.spatial import cKDTree
N, DOWN, LOW = 620, 17., .45                              # hairs on each side, how far down the deepest root goes (mm), lowest height over the skin (mm)


def make():
    h = np.load(f"{env.CACHE}/hair_up.npz"); j = pose.at("up"); P = (h["scalp"].astype(float) - j["head"]) @ j["Rh"] * 1e3; H = np.load(f"{env.CACHE}/head_up.npz"); V, F = H["rest"].astype(float), H["f"]; n = np.zeros_like(V); fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    for k in range(4): np.add.at(n, F[:, k], fn)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; skull = np.flatnonzero((np.abs(V[:, 0]) < 71) & (V[:, 2] > -40)); T = cKDTree(V[skull]); rng = np.random.default_rng(41); r = P[:, 0]; free = np.arange(len(P)) % 6 != 0; out = []
    for s in (-1, 1):
        c = np.flatnonzero(free & (r[:, 0] * s > 40) & (r[:, 1] > -124) & (r[:, 1] < -80) & (r[:, 2] > 12) & (r[:, 2] < 34)); i = rng.choice(c, min(N, len(c)), False); Q = P[i].copy(); t = np.linspace(0, 1, Q.shape[1])
        w = np.clip(1 - t / .42, 0, 1); w = w * w * (3 - 2 * w); aim = np.c_[np.zeros(len(i)), rng.uniform(-3, 9, len(i)), -(Q[:, 0, 2] - 12) * rng.uniform(.5, 1., len(i)) - rng.uniform(0, DOWN, len(i)) ** 1.]; Q += aim[:, None] * w[None, :, None]
        for _ in range(3):                                   # onto the skin again: at the root right on it, further on not under LOW
            d, k = T.query(Q.reshape(-1, 3)); k = skull[k]; e = ((Q.reshape(-1, 3) - V[k]) * n[k]).sum(1).reshape(Q.shape[:2]); g = n[k].reshape(Q.shape); want = LOW + 2.2 * np.clip(t / .3, 0, 1)[None] * rng.uniform(.2, 1., (len(i), 1)); Q += g * np.where(w > 0, np.maximum(want - e, 0) + np.minimum(want + 1.5 - e, 0) * w, np.maximum(LOW - e, 0))[..., None]
        Q[:, 0] -= g[:, 0] * 1.0; print("side", s, "to choose from", len(c), "taken", len(i), "roots z", np.percentile(Q[:, 0, 2], [0, 25, 50, 75, 100]).round(1), "x", np.percentile(Q[:, 0, 0], [0, 50, 100]).round(1), "nearest to the skin, mm", np.percentile(e[:, 2:].min(1), [0, 5, 50]).round(2)); out.append(Q)
    env.save(f"{env.CACHE}/hair_ear.npz" if "next" not in __file__ else f"{env.CACHE}/next/hair_ear.npz", ear=(np.concatenate(out) * 1e-3).astype("f4"))


if __name__ == "__main__": make()
