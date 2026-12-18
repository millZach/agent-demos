"""Joins the shots into one film. Usage: python cut.py <shots dir> <out.mp4> [width]
Each join is a short blend (frames); both sides were framed to match."""
import sys, os, glob, subprocess
import numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 1080; H = W * 5 // 4
get = lambda d: sorted(glob.glob(os.path.join(d, '*.png')))
opening = get('r/shot') + get(os.path.join(src, 'dive'))
shots = [('cockpit', opening, 0), ('time', get(os.path.join(src, 'time')), 3), ('swap', get(os.path.join(src, 'swap')), 3), ('planet', get(os.path.join(src, 'planet')), 4), ('crowd', get(os.path.join(src, 'crowd')), 4), ('nothing', get(os.path.join(src, 'nothing')), 8), ('home', get(os.path.join(src, 'home')), 3)]
want = dict(cockpit=156, time=192, swap=168, planet=216, crowd=168, nothing=228, home=168)
bad = [(n, len(f), want[n]) for n, f, _ in shots if len(f) != want[n]]
if bad: sys.exit('wrong frame counts (shot, have, want): %s' % bad)
def load(f): return np.asarray(Image.open(f).convert('RGB').resize((W, H), Image.LANCZOS), np.float32)
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
n = 0; tail = []
def put(a): global n; p.stdin.write(np.uint8(np.clip(a, 0, 255) + .5 * 0).tobytes()); n += 1
for i, (name, fr, mix) in enumerate(shots):
    nxt = shots[i + 1][2] if i + 1 < len(shots) else 0; print(f'{name:8s} starts {n / 24:6.2f} s')
    for j, f in enumerate(fr[:len(fr) - nxt]):
        a = load(f)
        if j < mix: k = (j + 1) / (mix + 1); a = a * k + load(tail[j]) * (1 - k)
        put(a)
    tail = fr[len(fr) - nxt:] if nxt else []
for _ in range(10): put(np.zeros((H, W, 3), np.float32))
p.stdin.close(); p.wait(); print('frames', n, 'seconds', round(n / 24, 2))
