"""count_rounds.py <data set> [drum run] : the accounting, taken only from the pictures' own ball data: per round how many balls lived before the hit, how many split, whether any split twice or not at all, and when. Plus apart.txt of the drum run (balls that did not touch the line at the hit)."""
import sys, numpy as np
from multiprocessing import Pool
D = '/root/work/ball/cache/%s/' % sys.argv[1]; F = len(np.load(D + 'rigid.npz')['n'])
def one(f): return np.packbits(np.load(D + f'balls/{f:05d}.npy', mmap_mode='r')[:, 29] > .5)
if __name__ == '__main__':
    with Pool(8) as p: A = p.map(one, range(F), 64)
    m = max(len(a) for a in A) * 8; L = np.zeros((F, m), bool)
    for f, a in enumerate(A): u = np.unpackbits(a); L[f, :len(u)] = u
    gone = int((L[:-1] & ~L[1:]).sum()); born = np.where(L.any(0), L.argmax(0), -1); n = L.sum(1); w = np.load(D + 'rigid.npz')['wheels'][:, 1] / (2 * np.pi / 10); print('balls that ever vanish:', gone, '| last count', n[-1]); ap = {}
    if len(sys.argv) > 2:
        for l in open(f'/root/work/ball/cache/{sys.argv[2]}/apart.txt'): q = l.split(); ap[int(q[0])] = int(q[5])
    ok = True
    for k in range(1, 14):
        a = 2 ** (k - 1); kids = born[a:2 * a]; got = kids[kids >= 0]
        if not len(got): break
        h, e = got.min(), got.max(); nxt = born[2 * a:4 * a]; nx = nxt[nxt >= 0].min() if (nxt >= 0).any() else F; whole = len(got) == a and e < nx; ok &= whole; s = np.sort(got); sh = lambda f: ''.join(str(int(round(v)) % 10) for v in w[min(f, F - 1)])
        print(f'round {k:2d}: hit {h / 60:7.3f} s | before {a:4d} | split {len(got):4d} (each once) | after {n[min(e, F - 1)]:4d} | half after {(s[len(s) // 2] - h) / 60:.2f} s, 95 % {(s[int(len(s) * .95)] - h) / 60:.2f}, last {(e - h) / 60:.2f} | apart at the hit {ap.get(k, "-")} | counter before {sh(h - 2)}, after {sh(e + 14)} | {"OK" if whole else "NOT WHOLE"}')
    print('ALL ROUNDS EXACT' if ok and not gone else 'MISTAKE')
