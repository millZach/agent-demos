"""test of weather.bank: a shaded map of the snow around the trunk. blender -b --factory-startup -P src/lead_bank.py"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, weather, land
for yr in (1629., 2004.):
    n = 700; x, y = np.meshgrid(np.linspace(-14, 14, n), np.linspace(14, -14, n)); a = time.time(); z = weather.bank(x.ravel(), y.ravel(), yr).reshape(n, n); print(yr, "bank", z.min().round(3), z.max().round(3), "s", round(time.time() - a, 1)); h = land.height(x, y) + z; gy, gx = np.gradient(h, 28 / n); s = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); l = np.clip((-gx * .75 + gy * .2 + .5) * s, 0, 1); open(f"out/bank_{int(yr)}.pgm", "wb").write(b"P5 %d %d 255\n" % (n, n) + (l * 255).astype(np.uint8).tobytes())
