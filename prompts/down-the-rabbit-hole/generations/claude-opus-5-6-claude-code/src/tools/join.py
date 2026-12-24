"""join.py <old frames dir> <new graded dir> <out dir> : one full set of 2,400 pictures. 0-743 and 2071-2399 old, 755-2059 new, between them a fade of 11 pictures each."""
import sys, os, numpy as np; from PIL import Image
O, N, D = map(os.path.abspath, sys.argv[1:4]); os.makedirs(D, exist_ok=True); miss = []
for f in range(2400):
    n = f'{f:05d}.png'; w = min(max((f - 743) / 12, 0), 1) * min(max((2071 - f) / 12, 0), 1); p = f'{D}/{n}'
    need = ([f'{O}/{n}'] if w < 1 else []) + ([f'{N}/{n}'] if w > 0 else [])
    if not all(os.path.exists(x) for x in need): miss.append(f); continue
    if os.path.lexists(p): os.remove(p)
    if len(need) == 1: os.symlink(need[0], p); continue
    a, b = (np.asarray(Image.open(x).convert('RGB'), np.float32) for x in need); Image.fromarray(np.clip(a * (1 - w) + b * w + .5, 0, 255).astype(np.uint8)).save(p, compress_level=1)
    print(f, round(w, 3), 'mean difference old/new', np.round(np.abs(a - b).mean(), 2), 'brightness', a.mean().round(2), b.mean().round(2))
print('JOINED', len(os.listdir(D)), 'missing', len(miss), miss[:10])
