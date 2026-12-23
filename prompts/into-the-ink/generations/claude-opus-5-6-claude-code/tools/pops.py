"""Is every change fluid? For every frame: how much of the picture is new (cannot be explained by movement from the frame before), and how fast things move. python tools/pops.py <folder> [first] [last]
"new": share of the picture (%) that changed by more than 24 of 255 after following the movement. "speed": how far the faster parts move per frame, in pixels of a 1080 wide picture. A hard cut is about 60 % new in one frame."""
import sys, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
D = sys.argv[1]; a, b = (int(v) for v in (sys.argv[2:4] if len(sys.argv) > 3 else (1, 1799))); W, H = 270, 480; cv2.setNumThreads(1)
def load(i): return cv2.resize(cv2.imread(f'{D}/f{i % 1800:04d}.png'), (W, H), interpolation=cv2.INTER_AREA)
def part(r):
    F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); X, Y = np.meshgrid(np.arange(W, dtype='f4'), np.arange(H, dtype='f4')); out = []; p = load(r[0] - 1)
    for i in r:
        c = load(i); f = F.calc(cv2.cvtColor(c, 6), cv2.cvtColor(p, 6), None); w = cv2.remap(p, X + f[..., 0], Y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        e = cv2.GaussianBlur(np.abs(c.astype('f4') - w).max(2), (0, 0), 1.5); out.append((i, 100 * float((e > 24).mean()), 4 * float(np.percentile(np.hypot(f[..., 0], f[..., 1]), 90)))); p = c
    return out
if __name__ == '__main__':
    R = np.arange(a, b + 1)
    with ProcessPoolExecutor(12) as ex: Q = np.array(sum(ex.map(part, [list(r) for r in np.array_split(R, max(1, len(R) // 30)) if len(r)]), []))
    np.save('out/pops-' + D.strip('/').split('/')[-1] + '.npy', Q); n = Q[:, 1]; run = np.convolve(n, np.ones(6), 'same'); done = np.zeros(len(n), bool); T = Q[:, 0] / 60
    print('middle of all frames: new %.1f %%, speed %.0f px a frame' % (np.median(n), np.median(Q[:, 2]))); print('strongest moments (time s: new % in the worst frame, new % added up over 6 frames, speed):')
    for k in range(16):
        s = np.where(done, -1, run); i = int(s.argmax()); done[max(0, i - 15):i + 16] = True; print(f'  {T[i]:.2f}: {n[max(0, i - 3):i + 3].max():.0f}, {run[i]:.0f}, {Q[max(0, i - 3):i + 3, 2].max():.0f}')
    t0 = (Q[:, 0] - 30) % 37.5; print('after a landing, frame by frame, middle of all beats: new', ' '.join(f'{np.median(n[(t0 >= j) & (t0 < j + 1) & (T > 3)]):.0f}' for j in range(0, 37, 2)), '| speed', ' '.join(f'{np.median(Q[(t0 >= j) & (t0 < j + 1) & (T > 3), 2]):.0f}' for j in range(0, 37, 2)))
