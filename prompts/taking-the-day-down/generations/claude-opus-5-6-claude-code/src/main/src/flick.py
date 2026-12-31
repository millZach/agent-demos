"""Does anything flicker or boil from picture to picture? Each picture is compared with the mean of its two neighbours, moved along to it; what is left over, softened a little, is what the eye would see trembling.
python flick.py <dir> <from> <to> [out=flick.png]     prints the share per region in 1/255, writes a map (white: 6/255 and more)"""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2

d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); kv = dict(q.split('=', 1) for q in sys.argv[4:]); cv2.setNumThreads(4)
P = {k: cv2.imread(f'{d}/p_{k:04d}.png') for k in range(a, b + 1)}; G = {k: cv2.cvtColor(p, cv2.COLOR_BGR2GRAY) for k, p in P.items()}; H, W = G[a].shape; X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


def rest(k):
    s = []
    for j in (k - 1, k + 1): f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(G[k], G[j], None); s.append(cv2.remap(P[j].astype(np.float32), X + f[..., 0], Y + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))
    return cv2.GaussianBlur(P[k].astype(np.float32) - (s[0] + s[1]) / 2, (0, 0), 1.5).mean(2)


with ThreadPoolExecutor(8) as io: R = np.stack(list(io.map(rest, range(a + 1, b))))
m = np.sqrt((R**2).mean(0)); worst = np.abs(R).max(0); step = R.reshape(len(R), -1).mean(1); print(f'pictures {a} to {b}: trembling (rms) middle {np.median(m):.2f}, 95 % {np.percentile(m, 95):.2f}, 99.5 % {np.percentile(m, 99.5):.2f}; whole picture brighter or darker than its neighbours by at most {np.abs(step).max():.3f}')
c = 120; t = m[:H // c * c, :W // c * c].reshape(H // c, c, W // c, c).mean((1, 3)); q = np.argsort(t.ravel())[::-1][:8]; print('most in squares (x, y): ' + ', '.join(f'({i % t.shape[1] * c + 60}, {i // t.shape[1] * c + 60}) {t.ravel()[i]:.1f}' for i in q)); cv2.imwrite(kv.get('out', f'{d}/flick.png'), np.hstack([np.clip(m / 6 * 255, 0, 255), np.clip(worst / 12 * 255, 0, 255)]).astype(np.uint8))
