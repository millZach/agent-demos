"""jumps.py <folder>: brightness and difference between neighbouring pictures; names every step that stands out from its neighbours"""
import sys, glob, os, numpy as np; from PIL import Image
f = sorted(glob.glob(sys.argv[1] + '/*.png')); n = [int(''.join(c for c in os.path.basename(x) if c.isdigit())) for x in f]; a = [np.asarray(Image.open(x).convert('RGB').resize((160, 90), Image.BOX), float) / 255 for x in f]
d = np.array([np.abs(a[i + 1] - a[i]).mean() / (n[i + 1] - n[i]) for i in range(len(a) - 1)]); b = np.array([x.mean() for x in a]); bad = 0
for i in range(len(d)):
    near = np.r_[d[max(0, i - 3):i], d[i + 1:i + 4]]; r = d[i] / max(np.median(near), 1e-4)
    if r > 1.8 and d[i] > .002: bad += 1; print(f'{n[i]}-{n[i+1]} ({n[i]/24:.2f} s) difference {d[i]:.4f}, {r:.1f} times its neighbours, brightness {b[i]:.3f} to {b[i+1]:.3f}')
print(len(f), 'pictures, gaps', sorted(set(np.diff(n).tolist())), 'median difference', round(float(np.median(d)), 4), 'stand out:', bad)
print('brightness per second', ' '.join(f'{b[i]:.2f}' for i in range(0, len(b), max(1, 24 // max(1, (n[1] - n[0]))))))
