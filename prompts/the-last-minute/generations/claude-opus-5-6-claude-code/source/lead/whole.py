"""py/bin/python lead/whole.py [folder in out/] [--move]    is every picture there and whole? Opens each raw picture and each coloured one completely: right size, no broken values, not black, not the same as the one before.
Prints the numbers of bad ones; with --move the bad ones go to out/bad_<folder>/ so that lead/final.py draws them again. Exit 0 when all 3,600 are good."""
import sys, os, hashlib, shutil, numpy as np, cv2
from multiprocessing import Pool
os.chdir('/root/work/lastminute'); sys.path[:0] = ['src']; import post
d = next((a for a in sys.argv[1:] if a[:2] != '--'), 'final'); cv2.setNumThreads(1)
def one(f):
    p = f'out/{d}/{f:05d}'
    if not (os.path.exists(p + '.exr') and os.path.exists(p + '.jpg')): return f, 'missing', None
    try:
        b = open(p + '.exr', 'rb').read(); x = post.read(p + '.exr')
        if x.shape[:2] != (1440, 2560): return f, f'raw size {x.shape}', None
        n = (~np.isfinite(x)).mean(); m = float(np.nan_to_num(x).mean())
        if n > 1e-5: return f, f'{n * 100:.3f} % broken values', None
        if m < 1e-4: return f, 'black', None
        j = open(p + '.jpg', 'rb').read(); y = cv2.imdecode(np.frombuffer(j, np.uint8), cv2.IMREAD_COLOR)
        if y is None or y.shape[:2] != (1440, 2560) or j[-2:] != b'\xff\xd9': return f, 'coloured picture is cut short', None
        rows = np.abs(np.diff(y[-64:].astype(int), axis=0)).max()
        return f, None if rows else 'lower edge is empty', hashlib.md5(b).hexdigest()
    except Exception as e: return f, f'cannot be read: {str(e)[:80]}', None
if __name__ == '__main__':
    with Pool(64) as P: R = P.map(one, range(3600), chunksize=8)
    bad = {f: w for f, w, h in R if w}; H = {f: h for f, w, h in R if h}
    for f in H:
        if f - 1 in H and H[f] == H[f - 1]: bad[f] = 'the same picture as the one before'
    miss = [f for f in bad if bad[f] == 'missing']; rest = {f: w for f, w in bad.items() if w != 'missing'}
    print(f'[whole] {3600 - len(bad)} good, {len(miss)} missing, {len(rest)} bad', *[f'{f}: {w}' for f, w in list(rest.items())[:20]], sep=' | ', flush=True)
    if '--move' in sys.argv and rest:
        os.makedirs(f'out/bad_{d}', exist_ok=True)
        for f in rest:
            for e in ('.exr', '.jpg'):
                if os.path.exists(f'out/{d}/{f:05d}{e}'): shutil.move(f'out/{d}/{f:05d}{e}', f'out/bad_{d}/{f:05d}{e}')
    sys.exit(0 if not bad else 1)
