# Draw each song: level and brightness over time. usage: python audio/songlook.py <out.png> <file.mp3...>
import subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw
SR = 22050; W, H = 1500, 230; im = Image.new('RGB', (W, H * len(sys.argv[2:])), (18, 18, 20)); d = ImageDraw.Draw(im)
for k, f in enumerate(sys.argv[2:]):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32); n = len(x) // W; oy = k * H
    S = []
    for i in range(W):
        s = x[i * n:(i + 1) * n]; m = np.abs(np.fft.rfft(s * np.hanning(n))) ** 2; fr = np.fft.rfftfreq(n, 1 / SR); edges = np.geomspace(50, 11000, 111); S.append([10 * np.log10(m[(fr >= a) & (fr < b)].mean() + 1e-6) if ((fr >= a) & (fr < b)).any() else -60 for a, b in zip(edges, edges[1:])])
    S = np.array(S).T[::-1]; g = np.clip((S + 25) / 65, 0, 1); im.paste(Image.fromarray(np.uint8(np.stack([g * 255, g ** 2 * 220, (1 - g) * g * 400 % 255], -1))), (0, oy + 110))
    e = 20 * np.log10(np.sqrt((x[:n * W].reshape(W, n) ** 2).mean(1)) + 1e-6)
    for i, v in enumerate(e): d.line([(i, oy + 108), (i, oy + 108 - np.clip((v + 60) / 60, 0, 1) * 92)], fill=(240, 190, 90))
    for t in range(0, int(len(x) / SR), 5): d.line([(t * SR / n, oy), (t * SR / n, oy + H)], fill=(60, 60, 70)); d.text((t * SR / n + 2, oy + 12), str(t), fill=(150, 150, 160))
    d.text((4, oy), os.path.basename(f), fill=(255, 255, 255))
im.save(sys.argv[1])
