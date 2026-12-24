"""dark.py <folder> [from to] : black or broken pictures (Blender draws only black ones after "Out of memory in CUDA queue enqueue", without an error): file size and brightness of every picture against its neighbours, and memory errors in the logs"""
import sys, os, glob, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
os.chdir('/root/work/ball/shots/' + sys.argv[1]); a, b = (int(v) for v in (sys.argv[2:4] or (0, 99999))); cv2.setNumThreads(1)
F = [f for f in sorted(glob.glob('[0-9]*.png')) if a <= int(f[:5]) < b]
def one(f):
    i = cv2.imread(f, cv2.IMREAD_REDUCED_COLOR_4); return (0, 0, 0) if i is None else (os.path.getsize(f) / 1e6, float(i.mean()), float((i.max(2) < 3).mean()))
with ThreadPoolExecutor(6) as p: R = np.array(list(p.map(one, F)))
print(sys.argv[1], len(F), 'pictures | MB %.2f to %.2f | brightness %.1f to %.1f | largest black part %.3f' % (R[:, 0].min(), R[:, 0].max(), R[:, 1].min(), R[:, 1].max(), R[:, 2].max()))
n = np.array([int(f[:5]) for f in F]); bad = [F[i] for i in range(len(F)) if R[i, 1] < 15 or R[i, 0] < 1.5 or R[i, 2] > .3]
for i in range(1, len(F)):
    if n[i] == n[i - 1] + 1 and (abs(R[i, 1] / R[i - 1, 1] - 1) > .06 or abs(R[i, 0] / R[i - 1, 0] - 1) > .15): bad.append('%s step: light %.3f size %.3f' % (F[i], R[i, 1] / R[i - 1, 1], R[i, 0] / R[i - 1, 0]))
print('to look at:', bad); L = [l for l in glob.glob('log_*.txt') if any(w in open(l, errors='replace').read() for w in ('Out of memory', 'out of memory', 'illegal', 'Traceback', 'Error:', 'TRY '))]; print('logs with errors:', L)
