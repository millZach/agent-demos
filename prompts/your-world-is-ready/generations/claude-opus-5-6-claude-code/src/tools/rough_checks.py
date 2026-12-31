"""rough_checks.py <film.mp4> <folder for the pictures> <folder for the sheets> [fps=30]     (on the machine, plain python3 with PIL, numpy, ffmpeg)
What has to be looked at before the joined film goes to anybody:
  seams.jpg     four pictures before and four after every hand-over, one row each
  whole.jpg     the whole film, one picture every .75 s
  numbers       at every hand-over: how much the brightness steps there and how much the picture changes, next to the steps around it; the largest steps of light in the whole film;
                pictures that are nearly the same as the one before (a stand-still = a missing picture)
Files are named by the 60 a second of the film, like all other pictures."""
import glob
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

film, pics, out = sys.argv[1:4]
fps = int(next((x[4:] for x in sys.argv if x.startswith("fps=")), 30))
END = 40.5
SEAMS = [(0.0, "end -> start"), (3.75, "square -> her laptop"), (9.75, "kitchen -> moth's screen"), (14.25, "moth -> cuttlefish's screen"), (18.75, "reef -> the wall"), (21.6, "rooms -> cards"),
         (23.45, "wall -> memory cells"), (26.45, "cells -> chip in the case"), (29.3, "chip -> wafer"), (33.2, "universe -> LED"), (float(os.environ.get("JOIN_SIGN", 37.27)), "sign -> the square")]
os.makedirs(pics, exist_ok=True)
os.makedirs(out, exist_ok=True)
if not glob.glob(pics + "/f*.jpg"):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", film, "-q:v", "2", "-start_number", "0", pics + "/n%05d.jpg"], check=True)
    for p in sorted(glob.glob(pics + "/n*.jpg")):
        os.rename(p, pics + "/f{:05d}.jpg".format(int(os.path.basename(p)[1:6]) * 60 // fps))
P = sorted(glob.glob(pics + "/f*.jpg"))
N = len(P)
print(N, "pictures =", round(N / fps, 3), "s; expected", round(END * fps))
font = ImageFont.load_default(20)
small = np.stack([np.asarray(Image.open(p).convert("RGB").resize((160, 90), Image.BOX), np.float32) for p in P])
light = small.mean((1, 2, 3))
diff = np.abs(small - np.roll(small, 1, 0)).mean((1, 2, 3))                # against the picture before; number 0 against the last one: it is a circle
step = light - np.roll(light, 1)


def tag(im, s):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 12 + 11 * len(s), 26), fill=(0, 0, 0))
    d.text((6, 2), s, font=font, fill=(255, 236, 150))
    return im


W, H = 480, 270
sheet = Image.new("RGB", (8 * W, len(SEAMS) * H))
print("\nhand-over                          brightness step (largest within .2 s) | largest within 1 s around | picture changes here / around")
for r, (t, name) in enumerate(SEAMS):
    m = round(t * fps)
    for c in range(8):
        i = (m - 4 + c) % N
        sheet.paste(tag(Image.open(P[i]).convert("RGB").resize((W, H), Image.LANCZOS), f"{i / fps:.2f}"), (c * W, r * H))
    near, wide = [(m + k) % N for k in range(-fps // 5, fps // 5 + 1)], [(m + k) % N for k in range(-fps, fps + 1) if abs(k) > fps // 5]
    a, b = max(near, key=lambda i: abs(step[i])), max(wide, key=lambda i: abs(step[i]))
    print(f"{t:6.2f} {name:30s} {step[a]:+5.1f} at {a / fps:6.2f}  | {step[b]:+5.1f} at {b / fps:6.2f} | {max(diff[i] for i in near):5.1f} / {max(diff[i] for i in wide):5.1f}")
sheet.save(out + "/seams.jpg", quality=88)
k = [int(round(x * fps)) for x in np.arange(0, END, .75) if int(round(x * fps)) < N]
whole = Image.new("RGB", (9 * 400, -(-len(k) // 9) * 225))
for j, i in enumerate(k):
    whole.paste(tag(Image.open(P[i]).convert("RGB").resize((400, 225), Image.LANCZOS), f"{i / fps:.2f}"), (j % 9 * 400, j // 9 * 225))
whole.save(out + "/whole.jpg", quality=88)
print("\nlargest steps of light in the film:", ", ".join(f"{i / fps:.2f} s {step[i]:+.1f}" for i in np.argsort(-np.abs(step))[:12]))
odd = [i for i in range(N) if abs(step[i]) > 2.5 and abs(step[(i + 1) % N]) > 2.5 and step[i] * step[(i + 1) % N] < 0]
print("light goes up and at once down again (flash) at:", [round(i / fps, 2) for i in odd] or "nowhere")
still = [i for i in range(N) if diff[i] < .02]
print("stand-stills (picture the same as the one before):", len(still), [round(i / fps, 2) for i in still][:30])
