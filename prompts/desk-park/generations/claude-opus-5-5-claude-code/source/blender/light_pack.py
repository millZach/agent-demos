"""Turns the raw light bake of a look into what the game loads, and writes the light half of game/assets/park_<look>.json.

run (system Python, after light_bake.py): python blender/light_pack.py A [B C]

  tex/park_<look>_light.webp   the light map: sRGB, full white is `scale`
  tex/park_<look>_key.webp     how much of its key lamp each point sees past everything that stands still (one channel)
  tex/park_<look>_view.webp    what is outside the window, full white is `scale`
  tex/park_<look>_env.hdr      the room for reflections and for lighting the hand, 256x128
  tex/park_<look>_far.webp     the background, already out of focus the way a lens does it: small lights turn into discs
  checks/art_truth_<look>.png  the Cycles picture from the game camera, through the same tone curve as the game
"""
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from park_lights import LIGHTS, ROOM  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, ".."))
WORK, ASSETS = os.path.join(ROOT, "work"), os.environ.get("PARK_OUT", os.path.join(ROOT, "game", "assets"))
TEX = os.path.join(ASSETS, "tex")
plan = json.load(open(os.path.join(WORK, "park_charts.json")))


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def save(name, rgb, quality):
    """Half a step of noise before rounding keeps dark gradients from breaking into bands."""
    r = np.random.default_rng(1)
    a = np.clip(rgb * 255 + r.uniform(-0.5, 0.5, rgb.shape[:2])[:, :, None] + 0.5, 0, 255).astype(np.uint8)
    path = os.path.join(TEX, name)
    Image.fromarray(a).save(path, quality=quality, method=6)
    print(f"  {name} {a.shape[1]}x{a.shape[0]} {os.path.getsize(path) // 1024} KB")


def write_hdr(path, rgb):
    """Radiance RGBE, flat pixels."""
    h, w, _ = rgb.shape
    m = rgb.max(2)
    e = np.ceil(np.log2(np.maximum(m, 1e-9)))
    s = np.where(m > 1e-9, 256.0 / 2.0 ** e, 0)
    out = np.dstack([np.clip(rgb * s[..., None], 0, 255), np.where(m > 1e-9, e + 128, 0)]).astype(np.uint8)
    with open(path, "wb") as f:
        f.write(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n" + f"-Y {h} +X {w}\n".encode())
        for row in out:  # new-style scanlines, each channel in literal runs
            f.write(bytes((2, 2, w >> 8, w & 255)))
            for c in range(4):
                for i in range(0, w, 128):
                    part = row[i:i + 128, c].tobytes()
                    f.write(bytes((len(part),)) + part)


def calm(light, level):
    """Take the last grain out of the bake without smearing across charts or across sharp shadows."""
    # the usual level on the desk is the yardstick, so a dark room is treated like a bright one
    k = 10 / level
    # what stands on something else hides it completely: those pixels are black, and half black next to the edge.
    # They take the light of the nearest open place instead, or they would show as a black line round every ramp
    ink = light.max(2) > level * 0.03
    ink = ndimage.binary_erosion(ink, iterations=1) | (ink & (light.max(2) > level * 0.5))
    log = np.log1p(light * k).astype(np.float32)
    soft = cv2.bilateralFilter(log, 7, 0.16, 2.0)
    out = np.expm1(soft) / k
    near = ndimage.distance_transform_edt(~ink, return_distances=False, return_indices=True)
    return out[near[0], near[1]]


def defocus(img, radius_deg):
    """Every point of the picture becomes a disc. img: equirectangular, linear light."""
    h, w, _ = img.shape
    out = np.zeros_like(img)
    px = radius_deg * h / 180
    bands = 24
    for b in range(bands):  # discs get wider in pixels away from the horizon
        y0, y1 = h * b // bands, h * (b + 1) // bands
        lat = (0.5 - (y0 + y1) / 2 / h) * math.pi
        rx = min(w / 8, px / max(0.15, math.cos(lat)))
        ry = px
        ky, kx = np.mgrid[-math.ceil(ry) - 1:math.ceil(ry) + 2, -math.ceil(rx) - 1:math.ceil(rx) + 2].astype(np.float32)
        d = np.hypot(kx / rx, ky / ry)
        k = np.clip((1.06 - d) / 0.12, 0, 1) * (0.82 + 0.30 * np.clip(d, 0, 1) ** 4)
        k /= k.sum()
        pad_y, pad_x = ky.shape[0], kx.shape[1]
        ys = np.clip(np.arange(y0 - pad_y, y1 + pad_y), 0, h - 1)
        xs = np.arange(-pad_x, w + pad_x) % w
        got = cv2.filter2D(img[ys][:, xs], -1, k, borderType=cv2.BORDER_REPLICATE)
        out[y0:y1] = got[pad_y:pad_y + y1 - y0, pad_x:pad_x + w]
    return out


def aces(x):
    """three.js ACESFilmicToneMapping at exposure 1."""
    a = np.array([[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]])
    b = np.array([[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]])
    v = (x / 0.6) @ a.T
    v = (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081)
    return np.clip(v @ b.T, 0, 1)


for key in sys.argv[1:] or ["A", "B", "C"]:
    L = LIGHTS[key]
    print("LIGHT", key)
    path = os.path.join(ASSETS, f"park_{key}.json")
    info = json.load(open(path)) if os.path.exists(path) else {}
    raw = os.path.join(WORK, f"park_{key}_light.npy")
    if os.path.exists(raw):
        light = np.load(raw).astype(np.float32)
        a, b, c, d, e, f = plan["light_maps"]["desk"]
        zz, xx = np.mgrid[-0.40:0.50:80j, -1.0:1.0:160j]
        h, w, _ = light.shape
        iu, iv = ((a * xx + b * zz + c) * w).astype(int), ((d * xx + e * zz + f) * h).astype(int)
        level = float(np.median(light[iv, iu].mean(2)))  # the usual light on the desk
        light = calm(light, level)
        scale = float(min(np.percentile(light.max(2), 99.6), level * 14))  # 8 bits: room for a spot by a lamp costs steps in the dark
        save(f"park_{key}_light.webp", to_srgb(light / scale), 92)
        info["light"] = {"file": f"park_{key}_light.webp", "scale": round(scale, 5), "floor": round(level, 4)}  # floor: for dimming reflections in corners
        print("  scale", round(scale, 3), "desk", info["light"]["floor"])
    seen = os.path.join(WORK, f"park_{key}_key.npy")
    info["mask"] = None
    if os.path.exists(seen) and L["keys"][0]["cd"]:
        m = np.load(seen).astype(np.float32) / 255
        m = cv2.bilateralFilter(m, 5, 0.25, 1.2)
        g = np.clip(m * 255 + np.random.default_rng(1).uniform(-0.5, 0.5, m.shape) + 0.5, 0, 255).astype(np.uint8)
        name = f"park_{key}_key.webp"
        Image.fromarray(np.dstack([g] * 3)).save(os.path.join(TEX, name), quality=82, method=6)
        info["mask"] = {"file": name}
        print(f"  {name} {g.shape[1]}x{g.shape[0]} {os.path.getsize(os.path.join(TEX, name)) // 1024} KB")
    out = os.path.join(WORK, f"park_{key}_view.npy")
    if os.path.exists(out):
        v = np.maximum(np.load(out).astype(np.float32), 0)
        scale = float(np.clip(np.percentile(v.max(2), 99.97), 0.5, 7.0))
        save(f"park_{key}_view.webp", to_srgb(v / scale), 80)
        info["view"] = {"file": f"park_{key}_view.webp", "scale": round(scale, 4)}
        print("  view scale", round(scale, 3))
    env = os.path.join(WORK, f"park_{key}_env.npy")
    if os.path.exists(env):
        e = cv2.resize(np.maximum(np.load(env).astype(np.float32), 0), (256, 128), interpolation=cv2.INTER_AREA)
        write_hdr(os.path.join(TEX, f"park_{key}_env.hdr"), e)
        info["env"] = {"file": f"park_{key}_env.hdr"}
        print("  env", os.path.getsize(os.path.join(TEX, f"park_{key}_env.hdr")) // 1024, "KB, mean", e.mean((0, 1)).round(3))
    far = os.path.join(WORK, f"park_{key}_far.npy")
    if os.path.exists(far):
        f = defocus(np.maximum(np.load(far).astype(np.float32), 0), 0.95)
        f = cv2.resize(f, (1024, 512), interpolation=cv2.INTER_AREA)
        scale = float(np.clip(np.percentile(f.max(2), 99.95), 0.2, 6.0))
        save(f"park_{key}_far.webp", to_srgb(f / scale), 86)
        info["far"] = {"file": f"park_{key}_far.webp", "scale": round(scale, 4), "room": ROOM}
    truth = os.path.join(WORK, f"park_{key}_truth.npy")
    if os.path.exists(truth):
        Image.fromarray((to_srgb(aces(np.load(truth).astype(np.float32))) * 255).astype(np.uint8)).save(os.path.join(ROOT, "checks", f"art_truth_{key}.png"))
    info["keys"] = [{n: k[n] for n in ("pos", "target", "cd", "angle", "penumbra", "soft", "lamp")} | {"color": k["colour"]} for k in L["keys"]]
    heads = []
    for lamp in plan["lamps"]:
        head, aim = np.array(lamp["head"], float), np.array(lamp["aim"], float)
        heads.append({"pos": lamp["head"], "dir": ((aim - head) / np.linalg.norm(aim - head)).round(4).tolist()})
    on = bool(L["keys"][0]["cd"]) and L["keys"][0]["lamp"] is not None
    info["lampHeads"] = {"heads": heads, "angle": L["keys"][0]["angle"] if on else 0.8, "on": on}
    info["glow"] = {"bulbs": L["bulbs"], "bulbColor": L["bulb_colour"], "lamp": 30.0 if on else 0.0}
    info["bulbs"] = [[*b["pos"], b["r"]] for b in plan["bulbs"]]
    json.dump(info, open(path, "w"), separators=(",", ":"))
