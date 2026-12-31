"""Where the wall goes over from the real rooms to the cards (21.2 to 21.45 s) both have to have the same light. Measures it room by room and colour by colour from the pictures of this
round, raw/<round>_real/wall against raw/<round>_far/wall, on the front plane of the wall -> raw/<round>_far/even.npy [cards, 3]: the factor with which a card LOOKS as bright as its room. far.py multiplies
its rooms with it and lets it go to 1 (EVEN there). Looks: x / (x + .25), near to the look of the film. Plain means of the light were wrong: a burnt out shell counted as much as ten dark rooms.
    ./W -m 2 -t 2 src/wall/even.py rough          the cards of 21.2 to 21.45 s have to be drawn WITHOUT the table (far.py film=...:plain)
    ./W -m 2 -t 2 src/wall/even.py rough check    only says how far the two are apart"""
import os
import sys

import bpy
import numpy as np

from common import film, rooms
from wall import scene

to, *more = sys.argv[sys.argv.index("--") + 1:]
R, Y = "/root/worlds/raw/" + to, np.array([.2126, .7152, .0722])
ASPECT = rooms.PITCH[1] / rooms.PITCH[0]


def read(f):
    im = bpy.data.images.load(f)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1]
    bpy.data.images.remove(im)
    return a


def where(t, W, H):
    """for every point of the picture: room (i, j) and place in it, front plane of the wall, as in far.picture"""
    d, a = film.view("room", t) / 2 / film.HALF, np.radians(film.tilt(t))
    sn, cs = np.sin(a), np.cos(a)
    px, py = np.meshgrid(((np.arange(W) + .5) / W * 2 - 1) * film.HALF, (1 - (np.arange(H) + .5) / H * 2) * film.HALF * H / W)
    s = cs * d / (cs - py * sn)
    x, z = px * s, (-sn * d + (sn + py * cs) * s) / ASPECT
    i, j = np.floor(x + .5).astype(int), np.floor(z + .5).astype(int)
    return i, j, x + .5 - i, z + .5 - j


kinds, K, M, S = scene.plan_far()
cy, cx, N = K.shape[0] // 2, K.shape[1] // 2, len(kinds) * scene.SEEDS
seen = lambda x: x / (x + .25)
A, B, I, used = [], [], [], []                                        # points of the rooms in all pairs: real, card, which room. The last number: the copper between the rooms
for n in range(round(scene.OVER[0] * film.FPS), round(scene.OVER[1] * film.FPS) + 1):
    f = [f"{R}{x}/wall/f{n:05d}.exr" for x in ("_real", "_far")]
    if not all(map(os.path.exists, f)):
        continue
    a, b = map(read, f)
    assert a.shape == b.shape, (a.shape, b.shape)
    i, j, u, v = where(n / film.FPS, a.shape[1], a.shape[0])
    k = K[j + cy, i + cx].astype(int)
    c = np.where(k < 0, -1, k * scene.SEEDS + S[j + cy, i + cx])
    c[(np.abs(u - .5) > .44) | (np.abs(v - .5) > .42)] = N            # streaks of the open shutter reach a little into the next room
    ok = (c >= 0) & (a[..., 3] > .99)
    ok[::2], ok[:, ::2] = False, False                                 # every fourth point is enough
    A.append(np.maximum(a[..., :3][ok], 0)), B.append(np.maximum(b[..., :3][ok], 0)), I.append(c[ok])
    used.append(n)
if len(used) < 3:
    sys.exit(f"EVEN {to}: only {len(used)} pairs of pictures, rooms {R}_real/wall and cards {R}_far/wall of {scene.OVER} are needed")
A, B, I = map(np.concatenate, (A, B, I))
n_ = np.bincount(I, None, N + 1)
mean = lambda x: np.stack([np.bincount(I, x[:, q], N + 1) for q in range(3)], 1) / np.maximum(n_, 1)[:, None]
real, card, lo, hi = mean(seen(A)), mean(seen(B)), np.full((N + 1, 3), .2), np.full((N + 1, 3), 5.0)
for _ in range(14):
    g = np.sqrt(lo * hi)
    low = mean(seen(B * g[I])) < real
    lo, hi = np.where(low, g, lo), np.where(low, hi, g)
g = np.where(n_[:, None] > 100, np.sqrt(lo * hi), 1.0)
w = n_[:N, None] / n_[:N].sum()
print(f"EVEN {to}: {len(used)} pairs {used[0]}-{used[-1]}, as seen: cards / rooms, whole picture {(card[:N] * w).sum() / (real[:N] * w).sum():.3f}, colours {np.round((card[:N] * w).sum(0) / (real[:N] * w).sum(0), 3)}, after it {np.round((mean(seen(B * g[I]))[:N] * w).sum(0) / (real[:N] * w).sum(0), 3)}, copper {np.round(g[N], 2)}")
for k, name in enumerate(kinds):
    e = slice(k * scene.SEEDS, (k + 1) * scene.SEEDS)
    print(f"ROOM {str(name):10s} seen real {(real[e] * n_[e, None]).sum(0) @ Y / max(1, n_[e].sum()):.3f} card {(card[e] * n_[e, None]).sum(0) @ Y / max(1, n_[e].sum()):.3f}  gain " + "  ".join(f"{g[c][0]:.2f} {g[c][1]:.2f} {g[c][2]:.2f}" for c in range(e.start, e.stop)))
if not more:
    lim = np.clip(g, .3, 1.6)
    if (lim != g).any():
        print("EVEN: cut to .3 .. 1.6:", [f"{kinds[c // scene.SEEDS]}_{c % scene.SEEDS}" for c in np.unique(np.where(lim != g)[0]) if c < N])
    np.save(f"{R}_far/even.part.npy", lim[:N].astype(np.float32))
    os.replace(f"{R}_far/even.part.npy", f"{R}_far/even.npy")
    print(f"EVEN written {R}_far/even.npy")
