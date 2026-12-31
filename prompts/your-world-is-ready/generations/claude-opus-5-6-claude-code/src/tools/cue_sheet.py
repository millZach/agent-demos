"""cue_sheet.py <film.mp4> <folder with f#####.jpg from rough_checks.py> <folder for the sheets>   (plain python3 with PIL, numpy, ffmpeg)
Does every sound sit on its picture? One row per sound event: the pictures .13 s and .07 s before, at the moment, .07 s and .2 s after it, and under them the loudness of the film's own sound from .4 s before to .4 s after
(white: how loud, in dB from -60 to 0; red line: the moment the mix was made for; green line: where the sound really rises most). Times from src/sound/mix.py."""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

film, pics, out = sys.argv[1:4]
END, R = 40.5, 48000
CUES = [(.15, "pigeons fly up"), (1.90, "horn, right"), (2.00, "bike goes by"), (3.92, "she types: first key"), (6.75, "she clicks Post"), (8.25, "her lid shuts"), (8.75, "mug, then she stretches"), (9.62, "the cat leaves the sill"),
        (9.90, "the moth types"), (10.35, "the pot breaks"), (11.25, "the moth clicks"), (11.55, "caterpillar"), (12.75, "the moth's lid shuts"), (13.40, "wings move most"), (14.40, "the cuttlefish types"), (15.75, "cuttlefish clicks"),
        (17.25, "the shell shuts"), (18.15, "fish turn away"), (20.25, "twelve clicks at once"), (21.75, "first lid of the hail"), (29.25, "tick 1"), (30.75, "tick 3"), (32.35, "crystal"), (33.45, "LED hum begins"),
        (35.40, "sign hum begins"), (38.60, "horn, left"), (39.54, "the cab goes by")]
os.makedirs(out, exist_ok=True)
a = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", film, "-f", "f32le", "-ac", "1", "-ar", str(R), "-"], capture_output=True, check=True).stdout, np.float32)
n = R // 200                                                         # 5 ms
e = np.array([np.sqrt(np.mean(a[i:i + n] ** 2) + 1e-12) for i in range(0, len(a) - n, n)])
L = 20 * np.log10(e + 1e-6)
W, H, S = 512, 288, 70
f = ImageFont.load_default(20)
rows = []
for t, name in CUES:
    row = Image.new("RGB", (5 * W, H + S), (16, 16, 16))
    d = ImageDraw.Draw(row)
    for i, x in enumerate((-.1333, -.0667, 0, .0667, .2)):
        q = round(((t + x) % END) * 30) * 2 % round(END * 60)
        try:
            row.paste(Image.open(f"{pics}/f{q:05d}.jpg").convert("RGB").resize((W, H), Image.LANCZOS), (i * W, 0))
        except OSError:
            pass
        d.text((i * W + 6, 4), f"{q / 60:.2f}" + (f"  {name}" if i == 2 else ""), font=f, fill=(255, 236, 150), stroke_width=2, stroke_fill=(0, 0, 0))
    k = np.arange(-80, 81)
    v = L[(int(round(t * 200)) + k) % len(L)]
    X = lambda j: (j + 80) / 160 * 5 * W
    d.line([(X(j), H + S - 2 - (max(-60, min(0, y)) + 60) / 60 * (S - 6)) for j, y in zip(k, v)], fill=(235, 235, 235), width=2)
    d.line((X(0), H, X(0), H + S), fill=(255, 70, 60), width=3)
    r = v[6:] - np.array([v[i:i + 5].mean() for i in range(len(v) - 6)])
    j = int(np.argmax(np.where(np.abs(k[6:]) <= 40, r, -99)))         # within .2 s
    d.line((X(k[6 + j]), H, X(k[6 + j]), H + S), fill=(90, 230, 110), width=2)
    print(f"{t:6.2f} {name:28s} rises most {k[6 + j] / 200:+.3f} s from it, by {r[j]:4.1f} dB; level before {v[60:78].mean():5.1f}, after {v[80:100].max():5.1f}")
    rows.append(row)
for s in range(0, len(rows), 7):
    b = rows[s:s + 7]
    im = Image.new("RGB", (5 * W, len(b) * (H + S)))
    for i, r in enumerate(b):
        im.paste(r, (0, i * (H + S)))
    im.save(f"{out}/cues_{s // 7 + 1}.jpg", quality=88)
