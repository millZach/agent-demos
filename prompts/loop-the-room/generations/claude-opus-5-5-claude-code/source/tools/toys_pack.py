"""Puts every sculpted toy into files the game loads.

run (after cars.py, props.py and blender/room_denoise.py): uv run --no-project --with numpy --with scipy --with opencv-python-headless --with pillow python tools/toys_pack.py

game/assets/toys.bin + toys.json   all models; toys.json also has how bright the room is along the track, so a car dims in the shade
game/assets/cars.webp, cars_nr.webp, cars_mc.webp   the six paint jobs on one sheet (3 across, 2 down): colour; relief and roughness; metal and lacquer
game/assets/cars-s*.webp           the same at half size, for phones
game/assets/fur.png                where hairs stand: red is how tall the hair is at this spot, green a random number for each hair
"""
import json
import os

import cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TOYS, OUT, WORK = os.path.join(ROOT, "work", "toys"), os.path.join(ROOT, "game", "assets"), os.path.join(ROOT, "work")
CARS = ["you", "muscle", "bug", "toast", "van", "night"]
srgb = lambda v: np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)  # noqa: E731
blob, info = bytearray(), {"models": {}}


def put(a):
    while len(blob) % 4:
        blob.append(0)
    at = len(blob)
    blob.extend(a.tobytes())
    return at


arts = {k: np.load(os.path.join(TOYS, f"{k}_art.npy")).astype(np.float32) for k in CARS}
ch, cw = arts["you"].shape[:2]
for f in sorted(os.listdir(TOYS)):
    if not f.endswith(".npz"):
        continue
    name, m = f[:-4], np.load(os.path.join(TOYS, f))
    n = len(m["v"])
    uv = m["uv"].astype(np.float32)
    if name in CARS or name == "wheel":
        k = CARS.index(name) if name in CARS else 0
        uv = (uv + [(k % 3) * cw, (k // 3) * ch]) / [cw * 3, ch * 2]
    nor = np.zeros((n, 4), np.int8)
    nor[:, :3] = np.round(np.clip(m["n"], -1, 1) * 127)
    col = np.concatenate([srgb(np.clip(m["c"], 0, 1)), m["a"][:, None]], 1)
    t = m["t"].astype(np.uint32)
    info["models"][name] = {"n": n, "pos": put(m["v"].astype(np.float32)), "nor": put(nor), "col": put(np.round(np.clip(col, 0, 1) * 255).astype(np.uint8)), "aux": put(np.round(np.clip(m["x"], 0, 1) * 255).astype(np.uint8)), "uv": put(uv.astype(np.float32)), "ix": put(t.ravel()), "count": int(t.size)}
open(os.path.join(OUT, "toys.bin"), "wb").write(blob)

# ---- the paint jobs on one sheet
sheet = np.zeros((ch * 2, cw * 3, 8), np.float32)
for k, name in enumerate(CARS):
    sheet[(k // 3) * ch:(k // 3 + 1) * ch, (k % 3) * cw:(k % 3 + 1) * cw] = arts[name]
to8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)  # noqa: E731
for tail, s in (("", 1), ("-s", 2)):
    a = sheet if s == 1 else cv2.resize(sheet, (cw * 3 // s, ch * 2 // s), interpolation=cv2.INTER_AREA)
    Image.fromarray(to8(srgb(a[..., :3]))).save(os.path.join(OUT, f"cars{tail}.webp"), quality=92, method=5)
    Image.fromarray(to8(np.dstack([a[..., 3] * 0.5 + 0.5, a[..., 4] * 0.5 + 0.5, a[..., 5]]))).save(os.path.join(OUT, f"cars_nr{tail}.webp"), quality=92, method=5)
    b = cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA)
    Image.fromarray(to8(np.dstack([b[..., 6], b[..., 7], b[..., 7] * 0]))).save(os.path.join(OUT, f"cars_mc{tail}.webp"), quality=88, method=5)

# ---- hairs: 60 x 60 in a tile, jittered, each a little cone of its own height
N, G = 512, 60
rng = np.random.default_rng(3)
jx, jy, tall, rnd = (rng.uniform(0, 1, (G, G)) for _ in range(4))
tall = 0.45 + 0.55 * tall ** 0.7
Y, X = np.mgrid[0:N, 0:N] / N * G
best, tint = np.zeros((N, N)), np.zeros((N, N))
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        i, j = (np.floor(Y).astype(int) + dy), (np.floor(X).astype(int) + dx)
        d = np.hypot(X - j - jx[i % G, j % G], Y - i - jy[i % G, j % G])
        h = tall[i % G, j % G] * np.clip(1 - (d / 0.78) ** 1.6, 0, 1)
        tint = np.where(h > best, rnd[i % G, j % G], tint)
        best = np.maximum(best, h)
Image.fromarray(to8(np.dstack([best, tint, best * 0]))).save(os.path.join(OUT, "fur.png"), optimize=True)

# ---- how bright it is along the track: the light map where the track's surface is
tr = json.load(open(os.path.join(WORK, "track.json")))
geo, light = np.load(os.path.join(WORK, "room_geo.npz"))["track_v"], np.load(os.path.join(WORK, "room_light_clean.npy"), mmap_mode="r")
S = light.shape[0]
at = np.asarray(light[np.clip(((1 - geo[:, 9]) * S).astype(int), 0, S - 1), np.clip((geo[:, 8] * S).astype(int), 0, S - 1)], np.float32)
P, U = np.array(tr["P"]), np.array(tr["U"])
tree, every = cKDTree(geo[:, :3]), int(round(4 / tr["step"]))
glow = []
for i in range(0, len(P), every):
    _, k = tree.query(P[i], 24)
    k = k[(geo[k, 3:6] @ U[i]) > 0.5] if ((geo[k, 3:6] @ U[i]) > 0.5).any() else k
    glow.append(at[k].mean(0))
glow = np.array(glow)
for _ in range(2):
    glow = (np.roll(glow, 1, 0) + glow * 2 + np.roll(glow, -1, 0)) / 4
env = np.maximum(np.load(os.path.join(WORK, "room_env.npy")), 0)
th = (np.arange(env.shape[0]) + 0.5) / env.shape[0] * np.pi
w = (np.maximum(np.cos(th), 0) * np.sin(th))[:, None, None]
info["envUp"] = np.round((env * w).sum((0, 1)) / (w.sum() * env.shape[1]), 4).tolist()  # what a white card lying in the middle of the room would give back
print("middle of the room", info["envUp"])
info["glow"], info["glowStep"] = np.round(glow, 4).tolist(), every * tr["step"]
json.dump(info, open(os.path.join(OUT, "toys.json"), "w"))
print("toys.bin", len(blob) // 1024, "KB;", ", ".join(f"{f} {os.path.getsize(os.path.join(OUT, f)) // 1024}" for f in sorted(os.listdir(OUT)) if f.startswith(("cars", "fur", "toys"))), "KB")
print("light along the track: from", glow.mean(1).min().round(3), "to", glow.mean(1).max().round(3), "over", len(glow), "places")
