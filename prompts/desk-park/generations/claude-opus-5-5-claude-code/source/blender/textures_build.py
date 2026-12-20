"""Tiling textures made from scratch in numpy: desk wood, grip tape, deck plies and graphic,
sleeve knit, and the fine skin relief. Run with: blender -b --python textures_build.py
"""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

TEX = os.path.join(lib.GAME_ASSETS, "tex")
os.makedirs(TEX, exist_ok=True)
rng = np.random.default_rng(7)


def save(arr, filename, srgb_encode=False, quality=92):
    """arr: (h, w, 3) floats 0..1, row 0 at the top."""
    h, w = arr.shape[:2]
    a = np.clip(arr.astype(np.float32), 0, 1)
    if srgb_encode:
        a = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
    full = np.ones((h, w, 4), dtype=np.float32)
    full[:, :, :3] = a[::-1]  # Blender stores the bottom row first
    img = bpy.data.images.new(filename, w, h, alpha=False, float_buffer=False, is_data=not srgb_encode)
    img.pixels.foreach_set(full.ravel())
    img.update()
    img.filepath_raw = os.path.join(TEX, filename)
    img.file_format = "JPEG" if filename.endswith(".jpg") else "PNG"
    img.save(quality=quality)
    bpy.data.images.remove(img)
    print("WROTE", filename, os.path.getsize(os.path.join(TEX, filename)))


def lin(r, g, b):
    c = np.array([r, g, b], np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _hash2(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 974711) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1103515245) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF).astype(np.float32) / 16777216.0


def pnoise(x, y, px, py, seed=0):
    """Tileable value noise in [-1, 1]; repeats every (px, py) cells."""
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = (x - ix).astype(np.float32), (y - iy).astype(np.float32)
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash2(ix % px, iy % py, seed)
    b = _hash2((ix + 1) % px, iy % py, seed)
    c = _hash2(ix % px, (iy + 1) % py, seed)
    d = _hash2((ix + 1) % px, (iy + 1) % py, seed)
    return ((a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy) * 2 - 1


def pfbm(u, v, fx, fy, octaves=4, seed=0, gain=0.5):
    """u, v in 0..1; fx, fy = cells across the tile at the first octave."""
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * pnoise(u * fx, v * fy, fx, fy, seed + o * 13)
        tot += amp
        amp *= gain
        fx, fy = fx * 2, fy * 2
    return out / tot


def normal_from_height(h, strength_u, strength_v):
    """Tangent-space normal map from a tileable height field (u = columns to the right, v = up)."""
    du = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength_u
    dv = (np.roll(h, 1, axis=0) - np.roll(h, -1, axis=0)) * 0.5 * strength_v  # row 0 is the top
    n = np.stack([-du, -dv, np.ones_like(h)], axis=2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def grid(w, h):
    v, u = np.meshgrid((np.arange(h) + 0.5) / h, (np.arange(w) + 0.5) / w, indexing="ij")
    return u.astype(np.float32), v.astype(np.float32)


manifest_path = os.path.join(TEX, "manifest.json")
manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}

# --- desk: oiled oak, grain running along u. One tile covers 0.5 m ---------------------------
S = 2048
u, v = grid(S, S)
warp = pfbm(u, v, 3, 3, 4, seed=1)
# growth rings seen as long cathedral streaks: a slow field cut by many closely spaced contours
field = v * 7.0 + 1.6 * pfbm(u, v, 1, 4, 3, seed=2) + 0.35 * warp
rings = 0.5 + 0.5 * np.cos(2 * np.pi * field * 3.0)
rings = rings ** 1.6
streak = pfbm(u, v, 2, 180, 3, seed=3)  # fine fibres, very long along the grain
fibre = pfbm(u, v, 6, 700, 2, seed=4)
pores = (pfbm(u, v, 40, 900, 2, seed=5) > 0.42).astype(np.float32) * (0.4 + 0.6 * rings)
tone = pfbm(u, v, 2, 3, 3, seed=6)
base = lin(176, 128, 82)[None, None, :]
dark = lin(128, 84, 48)[None, None, :]
mix = np.clip(0.27 * rings + 0.22 * (streak * 0.5 + 0.5) + 0.12 * (fibre * 0.5 + 0.5) + 0.12 * tone, 0, 1)[:, :, None]
wood = base * (1 - mix) + dark * mix
wood *= (1 - 0.30 * pores)[:, :, None]
save(wood, "desk_color.jpg", True)
wh = 0.25 * rings + 0.5 * (fibre * 0.5 + 0.5) - 1.6 * pores + 0.2 * streak
save(normal_from_height(wh, 0.35, 1.6), "desk_normal.jpg", quality=95)
rough = np.clip(0.40 + 0.10 * mix[:, :, 0] + 0.22 * pores + 0.05 * tone, 0, 1)
save(np.stack([np.ones_like(rough), rough, np.zeros_like(rough)], 2), "desk_orm.jpg")
manifest["desk"] = {"map": "desk_color.jpg", "normal": "desk_normal.jpg", "rough": "desk_orm.jpg", "tile": 0.5}

# --- grip tape: black silicon-carbide grit. One tile covers 12 mm -----------------------------
S = 512
grit = rng.random((S, S)).astype(np.float32)
blur = (grit + np.roll(grit, 1, 0) + np.roll(grit, 1, 1) + np.roll(np.roll(grit, 1, 0), 1, 1)) / 4
hgt = np.where(grit > 0.72, grit, blur * 0.6)
sparkle = (rng.random((S, S)) > 0.993).astype(np.float32)
g = 0.018 + 0.03 * blur + 0.02 * (grit > 0.8)
gcol = np.stack([g, g, g * 1.03], 2) + sparkle[:, :, None] * 0.25
save(gcol, "grip_color.jpg", True)
save(normal_from_height(hgt, 2.2, 2.2), "grip_normal.jpg", quality=95)
manifest["grip"] = {"map": "grip_color.jpg", "normal": "grip_normal.jpg", "tile": 0.012}

# --- deck edge: seven maple plies with two dyed ones --------------------------------------------
H, Wd = 64, 256
u, v = grid(Wd, H)
ply = np.floor((1 - v) * 7).astype(int)  # 0 = top ply
cols = [lin(214, 178, 128), lin(196, 158, 108), lin(150, 46, 38), lin(216, 182, 134), lin(34, 78, 88), lin(200, 162, 112), lin(210, 172, 122)]
pc = np.zeros((H, Wd, 3), np.float32)
for i, c in enumerate(cols):
    pc[ply == i] = c
glue = np.abs(((1 - v) * 7) % 1 - 0.0) < 0.07
pc *= (1 - 0.35 * glue)[:, :, None]
pc *= (1 + 0.08 * pnoise(u * 64, v * 8, 64, 8, 3))[:, :, None]
save(pc, "ply_color.png", True)
manifest["ply"] = {"map": "ply_color.png"}

# --- deck graphic (underside): original design, a low sun over stacked bands ------------------------
Wg, Hg = 512, 1696  # deck is 29 x 96 mm
u, v = grid(Wg, Hg)
x = (u - 0.5) * 29.0
y = (0.5 - v) * 96.0  # mm, +y = nose
bg = lin(238, 228, 204)
img = np.zeros((Hg, Wg, 3), np.float32) + bg[None, None, :]
bands = [(-34, lin(22, 64, 74)), (-27, lin(34, 96, 100)), (-20, lin(226, 150, 62)), (-13, lin(214, 92, 48)), (-6, lin(176, 52, 44))]
for y0, c in bands:
    wav = y0 + 1.6 * np.sin(x * 0.42 + y0)
    img[(y < wav + 5.6) & (y > wav)] = c
r = np.hypot(x, y - 14.0)
sun = r < 10.5
img[sun] = lin(226, 150, 62)
img[(r < 10.5) & (r > 8.6)] = lin(176, 52, 44)
for k in range(5):  # slits through the sun
    yy = 6.0 + k * 3.1
    img[sun & (y > yy) & (y < yy + 0.5 + 0.28 * k)] = bg
for yy in (33.0, 36.0, 39.0):
    img[(np.abs(y - yy) < 0.55) & (np.abs(x) < 9.5 - (yy - 33) * 0.8)] = lin(22, 64, 74)
# honest wear: fine scratches and scuffs along the length
scr = pfbm(u, v, 220, 6, 2, seed=31)
img = img * (1 - 0.10 * (scr > 0.55))[:, :, None] + 0.06 * (scr > 0.62)[:, :, None]
img *= (1 + 0.04 * pfbm(u, v, 30, 100, 2, seed=32))[:, :, None]
save(img, "deck_graphic.jpg", True, 94)
manifest["graphic"] = {"map": "deck_graphic.jpg"}

# --- sleeve: jersey knit and a ribbed cuff -------------------------------------------------------
S = 256
u, v = grid(S, S)
n_st = 16  # stitches across the tile
col_i = u * n_st
knit = np.abs(np.sin(np.pi * (col_i + 0.5 * np.sin(2 * np.pi * v * n_st)))) ** 0.7
knit *= 0.75 + 0.25 * np.cos(2 * np.pi * v * n_st)
fuzz = pfbm(u, v, 64, 64, 2, seed=41)
save(normal_from_height(knit + 0.25 * fuzz, 3.0, 3.0), "knit_normal.jpg", quality=95)
heather = 0.5 + 0.5 * pfbm(u, v, 96, 96, 2, seed=42)
kc = lin(52, 56, 64)[None, None, :] * (0.72 + 0.5 * heather[:, :, None]) * (0.85 + 0.15 * knit[:, :, None])
save(kc, "knit_color.jpg", True)
rib = np.abs(np.sin(np.pi * u * 8)) ** 0.55
rib = rib * (0.9 + 0.1 * np.cos(2 * np.pi * v * 24)) + 0.12 * fuzz
save(normal_from_height(rib, 5.0, 1.2), "rib_normal.jpg", quality=95)
manifest["sleeve"] = {"color": "knit_color.jpg", "knit": "knit_normal.jpg", "rib": "rib_normal.jpg"}

# --- fine skin relief: the net of tiny furrows, tiled over the hand ---------------------------------
S = 512
u, v = grid(S, S)
cells = 28
cx, cy = u * cells, v * cells
ix, iy = np.floor(cx).astype(np.int64), np.floor(cy).astype(np.int64)
f1 = np.full((S, S), 9.0, np.float32)
f2 = np.full((S, S), 9.0, np.float32)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        jx, jy = ix + dx, iy + dy
        ox = jx + _hash2(jx % cells, jy % cells, 51) - cx
        oy = jy + _hash2(jx % cells, jy % cells, 52) - cy
        dd = np.hypot(ox, oy * 1.25)
        closer = dd < f1
        f2 = np.where(closer, f1, np.minimum(f2, dd))
        f1 = np.where(closer, dd, f1)
furrow = np.exp(-(f2 - f1) / 0.10)
pore = pfbm(u, v, 128, 128, 2, seed=53)
sh = -furrow + 0.18 * pore + 0.25 * (1 - f1)
save(normal_from_height(sh, 2.4, 2.4), "skin_detail_normal.jpg", quality=95)
manifest["skinDetail"] = {"normal": "skin_detail_normal.jpg", "repeat": 22}

json.dump(manifest, open(manifest_path, "w"), indent=1)
print("TEXTURES_DONE")
