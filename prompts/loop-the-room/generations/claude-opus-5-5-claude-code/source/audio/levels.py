# Draw the level of every raw take over time, so single hits, double hits and uneven loops can be seen. usage: python audio/levels.py <out.png>
import subprocess, sys, glob, os
import numpy as np
from PIL import Image, ImageDraw
files = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'raw', '*.mp3')))
W, H, PAD = 480, 92, 8
cols = 4; rows = -(-len(files) // cols)
im = Image.new('RGB', (cols * (W + PAD), rows * (H + PAD)), (18, 18, 20)); d = ImageDraw.Draw(im)
for i, f in enumerate(files):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '44100', '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    n = len(x) // W
    env = np.abs(x[:n * W].reshape(W, n)).max(1)
    rms = np.sqrt((x[:n * W].reshape(W, n) ** 2).mean(1))
    ox, oy = (i % cols) * (W + PAD), (i // cols) * (H + PAD)
    db = lambda v: np.clip((20 * np.log10(v + 1e-6) + 60) / 60, 0, 1)
    for k in range(W):
        d.line([(ox + k, oy + H), (ox + k, oy + H - db(env[k]) * (H - 14))], fill=(70, 110, 150))
        d.line([(ox + k, oy + H), (ox + k, oy + H - db(rms[k]) * (H - 14))], fill=(240, 190, 90))
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))); fr = np.fft.rfftfreq(len(x), 1 / 44100)
    cen = float((spec * fr).sum() / spec.sum())
    d.text((ox + 4, oy + 2), f'{os.path.basename(f)[:-4]}  {len(x) / 44100:.2f}s  centre {cen:.0f} Hz', fill=(255, 255, 255))
im.save(sys.argv[1])
