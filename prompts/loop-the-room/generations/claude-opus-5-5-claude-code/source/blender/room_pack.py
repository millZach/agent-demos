"""Turns the Blender output into what the game loads.

run (after room_bake.py): uv run --no-project --with numpy --with opencv-python-headless --with pillow python blender/room_pack.py

game/assets/room.bin + room.json   meshes, one block per surface (positions, normals and light map places as 16-bit numbers)
game/assets/light.webp, light-s.webp   the light map for a computer and for a phone, sRGB, full white is `lightScale`
game/assets/room.hdr               the room for reflections
game/assets/tex/*.webp             photographed surfaces
"""
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WORK, OUT = os.path.join(ROOT, "work"), os.path.join(ROOT, "game", "assets")
TEX = os.path.join(OUT, "tex")
os.makedirs(TEX, exist_ok=True)
kb = lambda p: os.path.getsize(p) // 1024  # noqa: E731
PHOTOS = {"floor": ("laminate_floor_02", 2048, 62), "wall": ("beige_wall_001", 1024, 60), "oak": ("oak_veneer_01", 1024, 34), "linen": ("rough_linen", 1024, 16), "cotton": ("cotton_jersey", 1024, 14),
          "wool": ("wool_boucle", 1024, 20), "rug": ("dirty_carpet", 1024, 5), "denim": ("denim_fabric", 1024, 22)}


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


def write_hdr(path, rgb):
    h, w, _ = rgb.shape
    m = rgb.max(2)
    e = np.ceil(np.log2(np.maximum(m, 1e-9)))
    s = np.where(m > 1e-9, 256.0 / 2.0 ** e, 0)
    out = np.dstack([np.clip(rgb * s[..., None], 0, 255), np.where(m > 1e-9, e + 128, 0)]).astype(np.uint8)
    with open(path, "wb") as f:
        f.write(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n" + f"-Y {h} +X {w}\n".encode())
        for row in out:
            f.write(bytes((2, 2, w >> 8, w & 255)))
            for c in range(4):
                for i in range(0, w, 128):
                    part = row[i:i + 128, c].tobytes()
                    f.write(bytes((len(part),)) + part)


info = {"surfaces": {}}
# ---- meshes
geo, blob = np.load(os.path.join(WORK, "room_geo.npz")), bytearray()


def put(a):
    while len(blob) % 4:
        blob.append(0)
    at = len(blob)
    blob.extend(a.tobytes())
    return at


for name in sorted(k[:-2] for k in geo.files if k.endswith("_v")):
    v, ix = geo[f"{name}_v"], geo[f"{name}_i"]
    grid = np.concatenate([geo["track_v"], geo["track_side_v"]]) if name.startswith("track") else v  # these two share an edge: rounded on one grid, it stays shut
    lo, hi = grid[:, :3].min(0), grid[:, :3].max(0)
    n = len(v)
    q = np.round((v[:, :3] - lo) / np.maximum(hi - lo, 1e-6) * 65535).astype(np.uint16)
    pos = np.zeros((n, 4), np.uint16)
    pos[:, :3] = q
    nor = np.zeros((n, 4), np.int16)
    nor[:, :3] = np.round(np.clip(v[:, 3:6], -1, 1) * 32767)
    col = np.full((n, 4), 255, np.uint8)
    col[:, :3] = np.round(np.clip(srgb(v[:, 10:13]), 0, 1) * 255)
    info["surfaces"][name] = {
        "n": n, "lo": lo.round(5).tolist(), "size": (hi - lo).round(5).tolist(), "pos": put(pos), "nor": put(nor), "uv": put(v[:, 6:8].astype(np.float32)),
        "light": put(np.round(np.clip(np.stack([v[:, 8], 1 - v[:, 9]], 1), 0, 1) * 65535).astype(np.uint16)), "col": put(col), "ix": put(ix.astype(np.uint32)), "count": len(ix)}
open(os.path.join(OUT, "room.bin"), "wb").write(blob)
print("room.bin", len(blob) // 1024, "KB")

# ---- light: grain out without smearing shadows, then 8 bits
light = np.maximum(np.load(os.path.join(WORK, "room_light_clean.npy")).astype(np.float32), 0)  # from room_denoise.py
lit = np.load(os.path.join(WORK, "room_light.npy")).max(2) > 0.004
level = float(np.median(light[lit].mean(1)))
# the denoiser leaves grain on patches only a few texels wide: smooth those within themselves, keeping hard shadow edges
log = np.log1p(light * (8 / level)).astype(np.float32)
for _ in range(3):
    log = cv2.bilateralFilter(log, 7, 0.30, 2.0)
soft = np.expm1(log) / (8 / level)
wide = cv2.erode(lit.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=28)  # only the middles of big patches survive this
wide = cv2.dilate(wide, np.ones((3, 3), np.uint8), iterations=28)
light = np.where(wide[..., None] > 0, light, soft)
print(f"smoothed as small patches: {1 - wide[lit].mean():.0%} of the map")
# the track fills half the screen all race long, and soft light cannot change quickly on it: spread each texel into its neighbours on the same strip
from PIL import ImageDraw  # noqa: E402

v, ix, S = geo["track_v"], geo["track_i"].reshape(-1, 3), light.shape[0]
m = Image.new("L", (S, S), 0)
d = ImageDraw.Draw(m)
for t in ix:
    d.polygon([(v[k, 8] * S, (1 - v[k, 9]) * S) for k in t], fill=1)
on = (np.asarray(m) > 0).astype(np.float32)
rows = np.flatnonzero(on.any(1))
r0, r1 = max(rows[0] - 1, 0), rows[-1] + 2
on, a = on[r0:r1, :, None], light[r0:r1].copy()
near = on * 1.0
for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
    near += np.roll(on, (dy, dx), (0, 1))
before = float((np.abs(a[:, 1:] - a[:, :-1]) * on[:, 1:] * on[:, :-1]).sum() / (a[:, 1:] * on[:, 1:]).sum())
for _ in range(90):
    b = a * on
    s = b.copy()
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        s += np.roll(b, (dy, dx), (0, 1))
    a = np.where(on > 0, s / np.maximum(near, 1), a)
light[r0:r1] = a
print(f"track light, one texel to the next: {before:.2%} before, {float((np.abs(a[:, 1:] - a[:, :-1]) * on[:, 1:] * on[:, :-1]).sum() / (a[:, 1:] * on[:, 1:]).sum()):.2%} after")
scale = 4.0  # brighter than this is white on screen anyway, and the shadows need the steps
info["lightScale"], info["lightLevel"] = round(scale, 4), round(level, 4)
for size, file in ((light.shape[0], "light.webp"), (2048, "light-s.webp")):
    a = light if size == light.shape[0] else cv2.resize(light, (size, size), interpolation=cv2.INTER_AREA)
    d = np.random.default_rng(1).uniform(-0.5, 0.5, a.shape[:2])[..., None]
    Image.fromarray(np.clip(srgb(a / scale) * 255 + d + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(OUT, file), quality=95, method=4, use_sharp_yuv=True)
    print(file, size, kb(os.path.join(OUT, file)), "KB. full white", round(scale, 2), "usual", round(level, 3))

env = cv2.resize(np.maximum(np.load(os.path.join(WORK, "room_env.npy")), 0), (512, 256), interpolation=cv2.INTER_AREA)
write_hdr(os.path.join(OUT, "room.hdr"), env)
print("room.hdr", kb(os.path.join(OUT, "room.hdr")), "KB, mean", env.mean((0, 1)).round(3))

# ---- photographed surfaces: colour, and relief with roughness packed in the blue channel
info["photos"] = {}
for surf, (folder, size, tile) in PHOTOS.items():
    src = lambda k: cv2.resize(cv2.imread(os.path.join(WORK, "polyhaven", folder, f"{k}.jpg"))[:, :, ::-1], (size, size), interpolation=cv2.INTER_AREA)  # noqa: E731,B023
    c, n, r = src("color"), src("normal"), src("rough")
    grey = float(np.mean((c / 255.0) @ np.array([0.2126, 0.7152, 0.0722])))
    Image.fromarray(c).save(os.path.join(TEX, f"{surf}.webp"), quality=84, method=5)
    Image.fromarray(np.dstack([n[:, :, 0], n[:, :, 1], r[:, :, 0]])).save(os.path.join(TEX, f"{surf}_nr.webp"), quality=86, method=5)
    info["photos"][surf] = {"tile": tile, "grey": round(grey ** 2.2, 4) if surf in ("wall", "linen", "cotton", "rug") else 0}
c, n, r = (np.array(Image.open(os.path.join(WORK, f"track_{k}.png")).convert("RGB")) for k in ("color", "normal", "rough"))
Image.fromarray(c).save(os.path.join(TEX, "track.webp"), quality=90, method=5)
Image.fromarray(np.dstack([n[:, :, 0], n[:, :, 1], r[:, :, 0]])).save(os.path.join(TEX, "track_nr.webp"), quality=90, method=5)
json.dump(info, open(os.path.join(OUT, "room.json"), "w"))
print("pictures", sum(kb(os.path.join(TEX, f)) for f in os.listdir(TEX)), "KB in", len(os.listdir(TEX)), "files. all assets", sum(kb(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs), "KB")
