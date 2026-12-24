"""intact.py <what> : after the freeze of Dec 24, really reads files to the last byte. what = pics <folder> <from> <to> | data <set> ..."""
import sys, os, glob, numpy as np
from concurrent.futures import ThreadPoolExecutor
os.chdir('/root/work/ball'); w = sys.argv[1]; bad = []
if w == 'pics':
    from PIL import Image
    F = [f for f in sorted(glob.glob(f'shots/{sys.argv[2]}/*.*')) if f[-3:] in ('jpg', 'png') and os.path.basename(f)[:5].isdigit() and int(sys.argv[3]) <= int(os.path.basename(f)[:5]) <= int(sys.argv[4])]
    def t(f):
        try: im = Image.open(f); im.load(); return None if im.size[0] >= 1900 else (f, 'size', im.size)
        except Exception as e: return (f, os.path.getsize(f), str(e)[:60])
    with ThreadPoolExecutor(12) as p: bad = [r for r in p.map(t, F) if r]
    print(w, sys.argv[2], len(F), 'read, bad:', len(bad), bad[:20])
else:
    for s in sys.argv[2:]:
        F = [os.path.join(d, f) for d, _, g in os.walk(f'cache/{s}', followlinks=True) for f in g]
        def t(f):
            try:
                if f.endswith('.npz'): z = np.load(f, allow_pickle=True); [z[k].shape for k in z.files]
                elif f.endswith('.npy'): a = np.load(f, allow_pickle=True); a.shape
                else: open(f, 'rb').read()
                return (f, 'empty') if os.path.getsize(f) == 0 and not f.endswith('log.txt') else None
            except Exception as e: return (f, os.path.getsize(f), str(e)[:60])
        with ThreadPoolExecutor(8) as p: b = [r for r in p.map(t, F) if r]
        print(s, len(F), 'files read, bad:', len(b), b[:12])
