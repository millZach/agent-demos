"""The inner side of our thighs, as the water shows it for a third of a second (22.2 to 22.5 s): the sun stands behind us, shines through between the legs and lit a lumpy orange patch there, right in the middle of the picture. Nothing there may draw the eye. The shape stays as it is; skin and hair become black-brown and the coat denser, so that the spot is as dark in the sun as the body round it in the shade. Soft and ragged edge, both sides.
  python alien/lap.py lit       which skin and which hairs (after alien/_lapmap.py)
  python alien/lap.py in.npz out.npz        10 s, no Blender.    export.py does it after the toes. alien/_lapmap.py finds the lit skin, alien/lapshot.py shows it with its true skin and coat."""
from kit import *
import pathlib, sys
ROOT_ = pathlib.Path(__file__).resolve().parent.parent
LIT, HAIR = ROOT_ / "alien/lap_lit.csv", ROOT_ / "alien/lap_hair.csv"
def where(P):
    """1 = black-brown, 0 = as it was. P: places on the resting body, cm. Only the skin the sun really reaches from 22.2 to 22.55 s (LIT, from alien/_lapmap.py, points 1 cm apart) and a ragged edge of 1 to 3 cm round it. A cover over the whole inner side looked like black shorts in the film: beside the sunlit skin everything is in the shade and has to keep its brown."""
    from scipy.spatial import cKDTree
    d = cKDTree(np.loadtxt(LIT, delimiter=",")).query(np.asarray(P, float), workers=-1)[0]; return smooth(3.3, 1.2, d + .9 * noise(P, .45, 911) + .45 * noise(P, 1.1, 913))
def reach(H):
    """The same for whole hairs (n, 3 points, 3): a hair stands a centimetre above the skin and still catches the sun where the skin under it lies in the shade. 1 where one of its points comes near a place where hair stood in the sun (HAIR)."""
    from scipy.spatial import cKDTree
    d = cKDTree(np.loadtxt(HAIR, delimiter=",")).query(H.reshape(-1, 3), workers=-1)[0].reshape(-1, 3).min(1); return smooth(1.7, .9, d)
def lit(npy, out=None):
    """Thins the lit points of alien/_lapmap.py out to one per centimetre, without the thin bright rims at the outer sides of the thighs."""
    P = np.load(npy)[:, :3].astype(float); P = P[(np.abs(P[:, 0]) < 13.5) & (P[:, 2] > 76) & (P[:, 2] < 128)]; k, n = np.unique(np.round(P).astype(int), axis=0, return_counts=True); k = k[n >= 3]; np.savetxt(out or LIT, k, fmt="%d", delimiter=","); print(f"{len(k)} lit places -> {out or LIT}")
def cover(z):
    """z: the numbers of export.py by name ("body/v", "fur_body/at_look" ...). Changes them in place."""
    import coat; V = z["body/v"].astype(float); w = where(V); s, m, l = (z["body/at_" + k].copy() for k in ("skin", "mark", "life")); furry = w * smooth(.2, .6, s[:, 0])
    s[:, 2] = np.maximum(s[:, 2], 1.5 * furry); m[:, 0] *= 1 - furry; m[:, 1] *= 1 - furry; l[:, 0] *= 1 - furry; l[:, 2] *= 1 - furry; z["body/at_skin"], z["body/at_mark"], z["body/at_life"] = s, m, l          # the hollow is mixed in by .66 (skin.py): 1.5 makes it whole
    rng = np.random.default_rng(917); root = z["fur_body/v"].reshape(-1, 3, 3)[:, 0].astype(float); u_, w_ = rng.random(len(root)), np.maximum(where(root), reach(z["fur_body/v"].reshape(-1, 3, 3).astype(float))); dark = u_ < smooth(.12, .70, w_); black = u_ < smooth(.35, .80, w_); look = z["fur_body/at_look"].copy(); look[np.repeat(dark, 3)] = 0; look[np.repeat(black, 3)] = -1; z["fur_body/at_look"] = look          # 0: black-brown from root to tip, no dust; -1: BLACK in skin.py
    Q = z["body/q"]; f = (furry[Q] > .25).all(1); u = np.unique(Q[f]); re = np.full(len(V), -1); re[u] = np.arange(len(u)); c = coat.grow(V[u], re[Q[f]], (z["body/i"][u], z["body/w"][u]), 46 * furry[u], coat.flow_body, 1.15, .0165, 26, 919, tone=np.zeros(len(u)), dust=np.zeros(len(u)), clump=(1.7, .22)); k = len(c[0])
    z["fur_body/v"] = np.concatenate([z["fur_body/v"], c[0]]); z["fur_body/i"] = np.concatenate([z["fur_body/i"], c[1].astype(z["fur_body/i"].dtype)]); z["fur_body/w"] = np.concatenate([z["fur_body/w"], c[2].astype(z["fur_body/w"].dtype)]); z["fur_body/at_radius"] = np.concatenate([z["fur_body/at_radius"], c[3]["radius"].astype("f4")]); z["fur_body/at_look"] = np.concatenate([z["fur_body/at_look"], np.full(k, -1., "f4")])
    print(f"inner thighs: {dark.sum():,} hairs made dark, {k // 3:,} more; {(furry > .5).sum():,} skin points", flush=True); return z
if __name__ == "__main__" and sys.argv[1] == "lit": lit(ROOT_ / "alien/cache/lap_lit.npy"); lit(ROOT_ / "alien/cache/lap_hair.npy", HAIR)
elif __name__ == "__main__": t0 = time.time(); z = cover(dict(np.load(sys.argv[1]))); np.savez(sys.argv[2], **z); print(f"saved {sys.argv[2]}, {time.time() - t0:.0f} s")
