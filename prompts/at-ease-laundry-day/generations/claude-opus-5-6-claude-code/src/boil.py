"""boil.py <out.jpg> <folder> [<folder> ...]: where do patches of light flicker from picture to picture? For every picture with both neighbours there (step 2): neighbours moved onto it by optical flow,
what differs from BOTH in the same direction (flash or hole for one picture) after a small blur counts. Prints share of the picture per stretch of 60, saves the six worst with their places in red. BOIL_N = every nth picture."""
import sys, os, numpy as np, cv2
from multiprocessing import Pool
S = int(os.environ.get('STEP', 2)); cv2.setNumThreads(1); O, D = sys.argv[1], sys.argv[2:]; at = {}
for d in D:
    for f in os.listdir(d):
        if f.endswith('.png') and f[:5].isdigit(): at[int(f[:5])] = f'{d}/{f}'
G = [g for g in sorted(at) if g - S in at and g + S in at][::int(os.environ.get('BOIL_N', 2))]
def load(g): return cv2.resize(cv2.imread(at[g]), (960, 540), interpolation=cv2.INTER_AREA)
def one(g):
    a, b, c = (load(x) for x in (g - S, g, g + S)); ga, gb, gc = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b, c)); yy, xx = np.mgrid[:540, :960].astype(np.float32); R = []
    for q, col in ((ga, a), (gc, c)):
        fl = cv2.calcOpticalFlowFarneback(gb, q, None, .5, 4, 25, 3, 7, 1.5, 0); w = cv2.remap(q, xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); R.append(cv2.GaussianBlur(gb.astype(np.float32) - w.astype(np.float32), (0, 0), 2.2))
    e = np.where(np.sign(R[0]) == np.sign(R[1]), np.minimum(abs(R[0]), abs(R[1])), 0); e[:6] = e[-6:] = 0; e[:, :6] = e[:, -6:] = 0
    return g, float((e > 7).mean() * 100), e
def num(g): return one(g)[:2]
if __name__ == '__main__':
    with Pool(int(os.environ.get('J', 24))) as p: V = dict(p.map(num, G, 4))
    K = {}
    for g, v in V.items(): K.setdefault((g - 1) // 60, []).append(v)
    print('share of the picture that flickers, in % per second of film (usual about 0.1 to 0.5):'); print('  '.join(f'{k}s {np.mean(v):.2f}' for k, v in sorted(K.items())))
    W = []
    for g in sorted(V, key=V.get, reverse=True):
        if all(abs(g - w) > 50 for w in W): W.append(g)
        if len(W) == 6: break
    s = np.zeros((1080, 1920, 3), np.uint8)
    for i, g in enumerate(W):
        _, v, e = one(g); im = load(g).astype(np.float32) * 1.3; im[..., 2] += np.clip((e - 5) * 14, 0, 255); im = np.clip(im, 0, 255).astype(np.uint8); cv2.putText(im, f'{g}  {v:.1f}%', (12, 30), 0, .9, (0, 255, 255), 2); s[(i // 3) * 540:(i // 3) * 540 + 360, (i % 3) * 640:(i % 3) * 640 + 640] = cv2.resize(im, (640, 360))
    cv2.imwrite(O, s[np.r_[0:360, 540:900]]); print('worst', [(g, round(V[g], 1)) for g in W])
