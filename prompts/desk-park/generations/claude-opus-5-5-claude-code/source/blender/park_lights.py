"""The light of each look as data, for park_view.py, light_bake.py and light_pack.py. No Blender needed.

Units are the ones three.js uses: a key is a spot light in candela at pos, aimed at target (both x, height, z in metres), angle is half
the cone. The first key lights the desk and the sill, the second (where there is one) the table; only one of them is a live light at a
time. Their shadows of everything that stands still are baked. Everything that glows has a radiance: 1.0 is a sheet of white paper in full
light at exposure 1. spots: more lamps like the keys, baked whole. areas: big soft lamps nobody sees, where/target as (x, z, height).
bulbs, hall, led, room_string: radiance, 0 is off.
"""
import math

import numpy as np

SUN_A = (-0.336, 0.496, -0.800)  # towards the sun: x, up, z. It stands left of the middle of the window, a good hand above the roofs
MOON_B = (0.47, 0.50, -0.73)
GLOW_C = (-0.42, 0.245, -0.87)


# the room the park stands in, inside measures, and where the pictures of it are taken from (x, height, z). The game hangs the picture on these walls
ROOM = {"x": (-2.34, 3.46), "z": (-1.064, 3.20), "h": (-0.76, 1.94), "eye": (0.45, 0.20, 0.16)}


def far_away(way, at, d):
    n = math.sqrt(sum(v * v for v in way))
    return [round(a + v / n * d, 3) for a, v in zip(at, way)]


LIGHTS = {
    "A": {  # a low sun straight through the window, the sky beside it
        "keys": [{"pos": far_away(SUN_A, (0.55, 0.07, -0.10), 9.0), "target": [0.55, 0.07, -0.10], "colour": "#ffe6c4", "cd": 760.0, "angle": 0.30, "penumbra": 0.2, "size": 0.05, "soft": 0.0016, "lamp": None}],
        "spots": [],
        "areas": [
            {"where": (0.56, -1.175, 0.93), "target": (0.56, 0.4, 0.75), "w": 4.5, "h": 1.50, "colour": "#d9e8ff", "radiance": 1.15},
            {"where": (-2.28, 0.62, 0.45), "target": (0.6, 0.35, 0.0), "w": 1.8, "h": 2.1, "colour": "#eaf2ff", "radiance": 1.1},
            {"where": (0.5, 1.3, 1.86), "target": (0.5, 1.3, 0.0), "w": 2.4, "h": 1.6, "colour": "#fff6ea", "radiance": 0.75},
        ],
        "view": 1.0,
        "walls": "#f3f1ec", "floor": "#cdb799", "curtain": "#f3efe6", "rug": ("#1f6f6b", "#f0e2c4"), "bed": ("#f0e6d2", "#eda921", "#d9573f"), "bean": "#e0a024",
        "books": ("#d9573f", "#1f6f6b", "#eda921", "#f0e6d2", "#86bccb", "#33383c", "#c9855a"),
        "bulbs": 0.9, "bulb_colour": "#ffe2b0", "hall": 0, "room_string": 0, "led": 0,
    },
    "B": {  # past midnight, after the rain: two lamps, the moon in the panes, small lights round the window
        "keys": [
            {"pos": [0.10, 0.776, 0.023], "target": [0.06, 0.07, 0.10], "colour": "#ffcf9c", "cd": 8.5, "angle": 1.08, "penumbra": 0.60, "size": 0.020, "soft": 0.0022, "lamp": 0},
            {"pos": [1.838, 0.636, -0.121], "target": [1.80, 0.0, -0.14], "colour": "#ffc488", "cd": 4.4, "angle": 1.08, "penumbra": 0.60, "size": 0.020, "soft": 0.0022, "lamp": 1},
        ],
        "spots": [{"pos": far_away(MOON_B, (0.55, 0.10, -0.30), 9.0), "target": [0.55, 0.10, -0.30], "colour": "#9db8ff", "cd": 300.0, "angle": 0.30, "penumbra": 0.2, "size": 0.06}],
        "areas": [
            {"where": (0.56, -1.175, 0.93), "target": (0.56, 0.4, 0.75), "w": 4.5, "h": 1.50, "colour": "#7f9cff", "radiance": 0.42},
            {"where": (-2.28, 0.62, 0.55), "target": (0.2, 0.30, 0.0), "w": 1.7, "h": 1.9, "colour": "#93adff", "radiance": 1.0},
            {"where": (1.2, 3.0, 0.6), "target": (0.6, 0.2, 0.0), "w": 0.5, "h": 1.6, "colour": "#ff9a50", "radiance": 0.10},
        ],
        "view": 1.0,
        "walls": "#59636e", "floor": "#5c4636", "curtain": "#39424e", "rug": ("#2a3440", "#7c3a2a"), "bed": ("#3a4656", "#c9bca2", "#7a3324"), "bean": "#7a3a24",
        "books": ("#8f3324", "#1f5f63", "#b07a2a", "#c9bca2", "#3f5a86", "#1d1f22", "#5f4a3a"),
        "bulbs": 34.0, "bulb_colour": "#ffb05c", "hall": 3.0, "room_string": 30.0, "led": 20.0,
    },
    "C": {  # dusk, every lamp in the room off; the camera brings its own light (fx.js), which also sets how much of the room is seen (fx.room in shot.js)
        "keys": [{"pos": [0.10, 0.776, 0.023], "target": [0.06, 0.07, 0.10], "colour": "#ffd9b0", "cd": 0, "angle": 0.98, "penumbra": 0.6, "size": 0.02, "soft": 0.002, "lamp": 0}],
        "spots": [{"pos": far_away(GLOW_C, (0.55, 0.12, -0.30), 9.0), "target": [0.55, 0.12, -0.30], "colour": "#ff8f45", "cd": 460.0, "angle": 0.30, "penumbra": 0.2, "size": 0.13}],
        "areas": [
            {"where": (0.56, -1.175, 0.93), "target": (0.56, 0.4, 0.75), "w": 4.5, "h": 1.50, "colour": "#a7a5e0", "radiance": 1.15},
            {"where": (-2.28, 0.62, 0.45), "target": (0.4, 0.30, 0.0), "w": 1.8, "h": 2.0, "colour": "#86a8ea", "radiance": 1.2},
            {"where": (0.5, 1.3, 1.86), "target": (0.5, 1.3, 0.0), "w": 2.4, "h": 1.6, "colour": "#8fa3c8", "radiance": 0.50},
        ],
        "view": 1.0,
        "walls": "#8b9197", "floor": "#6d5c4c", "curtain": "#6f7880", "rug": ("#39434c", "#8d8f8c"), "bed": ("#5c6670", "#b9b4a8", "#8a3227"), "bean": "#3d4a55",
        "books": ("#a3331f", "#2f6f8f", "#c2a53a", "#d5d0c2", "#6d8791", "#1b1c1e", "#7d6a55"),
        "bulbs": 0.0, "bulb_colour": "#ffe2b0", "hall": 0.0, "room_string": 0.0, "led": 30.0,
    },
}

# what is outside: colours of walls, roofs and leaves, how many windows are lit and how brightly, street lamps, sun or moon, haze (metres until it has taken two thirds)
VIEWS = {
    "A": {"walls": ("#e8d2b0", "#d98f6a", "#f0e6d2", "#c9b79a", "#b9cfcf", "#e6b87a"), "roofs": ("#a8533a", "#8a4632", "#b9674a", "#5f5a58"), "leaves": ("#6f8f3a", "#88a544", "#56752f", "#a9b552"), "hill": "#7f9a8a",
          "lit": 0.0, "glow": 0.0, "lamps": 0.0, "sun": 2.6, "sun_colour": "#ffe6c4", "sun_at": SUN_A, "haze": 230.0, "haze_light": 0.95},
    "B": {"walls": ("#6a6f78", "#5a4a44", "#74706a", "#4f5862", "#66564a", "#5c6670"), "roofs": ("#2c2f36", "#3a2c28", "#23262c", "#30343c"), "leaves": ("#2f4630", "#3a5234", "#263a2a", "#45582f"), "hill": "#1a2230",
          "lit": 0.30, "glow": 7.0, "lamps": 60.0, "sun": 0.030, "sun_colour": "#9db8ff", "sun_at": MOON_B, "haze": 600.0, "haze_light": 1.0},
    "C": {"walls": ("#a89a8c", "#9a6a52", "#b5aa9a", "#7f7a78", "#8a9298", "#a5835a"), "roofs": ("#6a3a2c", "#4a3a38", "#70483a", "#3f4046"), "leaves": ("#4a5a34", "#5f6a3a", "#39482c", "#7a6a3a"), "hill": "#4a4a66",
          "lit": 0.14, "glow": 3.2, "lamps": 14.0, "sun": 0.55, "sun_colour": "#ff8a4a", "sun_at": GLOW_C, "haze": 260.0, "haze_light": 0.9},
}


def _clouds(az, el, seed, cells, stretch):
    """Smooth noise over the sky, 0..1: several sizes of it, flattened towards the horizon as clouds are."""
    out, amp, tot = np.zeros(az.shape, np.float32), 1.0, 0.0
    h = 1.0 / np.maximum(0.05, np.sin(np.radians(np.clip(el, 2.0, 90))) + 0.10)
    x, y = np.sin(np.radians(az)) * h * cells, np.cos(np.radians(az)) * h * cells * stretch
    for o in range(6):
        r = np.random.default_rng(seed + o)
        t = r.random((64, 64)).astype(np.float32)
        fx, fy = np.mod(x * 2 ** o + o * 7.3, 64), np.mod(y * 2 ** o + o * 3.1, 64)
        ix, iy = np.floor(fx).astype(int) % 64, np.floor(fy).astype(int) % 64
        u, v = fx - np.floor(fx), fy - np.floor(fy)
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a, b, c, d = t[iy, ix], t[iy, (ix + 1) % 64], t[(iy + 1) % 64, ix], t[(iy + 1) % 64, (ix + 1) % 64]
        out += amp * ((a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v)
        tot += amp
        amp *= 0.5
    return out / tot


def sky_light(key, az, el):
    """Radiance of the sky. az: degrees to the right of straight out of the window, el: degrees up. Arrays of one shape, returns (..., 3)."""
    az, el = np.asarray(az, np.float32), np.asarray(el, np.float32)
    a, e = np.radians(az), np.radians(el)
    d = np.stack([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)], -1)
    s = np.array(VIEWS[key]["sun_at"], np.float32)
    near = np.clip(d @ (s / np.linalg.norm(s)), -1, 1)
    up = np.clip(el / 60, 0, 1)[..., None]
    mix = lambda lo, hi, t: np.array(lo, np.float32) * (1 - t) + np.array(hi, np.float32) * t  # noqa: E731
    step = lambda lo, hi, x: np.clip((x - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((x - lo) / (hi - lo), 0, 1))  # noqa: E731
    if key == "A":
        c = mix((1.45, 1.42, 1.32), (0.42, 0.78, 1.45), up ** 0.55)
        c = c + (np.clip(near, 0, 1) ** 9)[..., None] * np.array((1.1, 0.85, 0.55)) + (np.clip(near, 0, 1) ** 160)[..., None] * np.array((5.0, 4.2, 3.0))
        n = _clouds(az, el, 5, 0.75, 1.0)
        body = step(0.50, 0.66, n)
        shade = 1.0 - 0.45 * step(0.55, 0.80, n)
        cloud = (np.array((1.75, 1.70, 1.62)) * shade[..., None]) + (np.clip(near, 0, 1) ** 6 * 0.9)[..., None] * np.array((1.0, 0.9, 0.7))
        c = c * (1 - body[..., None] * 0.9) + cloud * body[..., None] * 0.9
    elif key == "B":
        c = mix((0.075, 0.070, 0.095), (0.010, 0.017, 0.045), up ** 0.5)
        n = _clouds(az, el, 11, 0.6, 1.4)
        body = step(0.42, 0.70, n)
        glow = np.array((0.060, 0.050, 0.055)) * (1 - 0.6 * up) + (np.clip(near, 0, 1) ** 14)[..., None] * np.array((0.45, 0.55, 0.80))
        c = c * (1 - 0.7 * body[..., None]) + glow * body[..., None]
        disc = step(math.cos(math.radians(1.75)), math.cos(math.radians(1.6)), near)
        c = c + (np.clip(near, 0, 1) ** 60)[..., None] * np.array((0.16, 0.20, 0.30)) + disc[..., None] * np.array((7.0, 7.4, 8.0)) * (0.75 + 0.5 * _clouds(az * 9, el * 9, 3, 1.0, 1.0))[..., None]
        r = np.random.default_rng(2)
        for _ in range(90):  # stars between the clouds
            sa, se = r.uniform(-90, 90), r.uniform(10, 60)
            c = c + (np.exp(-((az - sa) ** 2 + (el - se) ** 2) / 0.012) * (1 - body))[..., None] * np.array((0.9, 1.0, 1.2)) * r.uniform(0.2, 1.0)
    else:
        warm = np.clip(near, 0, 1)[..., None]
        low = mix((1.10, 0.62, 0.62), (3.2, 1.35, 0.42), warm ** 3)
        c = low * (1 - step(0.0, 0.34, up)) + mix((0.75, 0.55, 0.82), (0.16, 0.24, 0.62), step(0.15, 0.9, up)) * step(0.0, 0.34, up)
        n = _clouds(az, el, 17, 0.5, 2.2)
        body = step(0.46, 0.66, n)
        lit = np.array((0.55, 0.36, 0.50)) * (1 - warm) + np.array((2.6, 0.95, 0.45)) * warm ** 2
        c = c * (1 - 0.75 * body[..., None]) + (lit * (0.55 + 0.45 * (1 - up))) * 0.75 * body[..., None]
        c = c + (np.clip(near, 0, 1) ** 200)[..., None] * np.array((7.0, 2.8, 0.9))
    return np.maximum(c, 0).astype(np.float32)
