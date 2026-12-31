"""One half of a pair: the wall in the middle of a stretch as film, with the lighter rooms (light.py) or as built. Three pictures at the size of the rough film for the time, the last second again at 2560x1440 for looking.
    WALL_UNTIL=20.5 WALL_FINE=auto ./W -m 7 -t 4 src/wall/pair.py wall 20.3 light      -> out/wall/pair/light_20.30.jpg (1280) and light_20.30_big.jpg (2560)
    WALL_UNTIL=20.5 WALL_FINE=0    ./W -m 12 -t 4 src/wall/pair.py wall 20.3 heavy"""
import os
import sys
import time

import bpy

s = open("/root/worlds/src/film/run.py").read()
assert s.rstrip().endswith("\nmain()")
exec(compile(s.rstrip()[:-len("main()")], "run.py", "exec"))         # its functions, so that a pair is drawn exactly as the film

_, t, name = sys.argv[sys.argv.index("--") + 1:][:3]
t, d = float(t), "/root/worlds/out/wall/pair"
os.makedirs(d, exist_ok=True)
n1 = round(t * film.FPS)
ns = [n1 - 4, n1 - 2, n1]
a = time.time()
sc, mod, got = place("wall", ns[0] / film.FPS, "move", True)
move.keys(ns[0] - 1, ns[-1] + 1, film.FPS, sc)
print(f"PAIR {name} {t}: built in {time.time() - a:.0f} s, fineness {os.environ.get('WALL_FINE')}", flush=True)
for k, (n, size, spp, file) in enumerate([(n, (1280, 720), 48, f"{name}_{t:.2f}") for n in ns] + [(n1, (2560, 1440), 96, f"{name}_{t:.2f}_big")]):
    b = time.time()
    move.step(n / film.FPS, .5, film.FPS)
    c = time.time()
    camera_keys(sc, mod, "wall", n, got, False)
    sc.frame_set(n)
    with card(small=True):
        e = time.time()
        draw(sc, f"{d}/{file}", size, spp, .03, .5, True, True)
    print(f"PAIR {name} {t} {size[0]}x{size[1]}x{spp}: moved in {c - b:.1f} s, drawn in {time.time() - e:.1f} s", flush=True)
