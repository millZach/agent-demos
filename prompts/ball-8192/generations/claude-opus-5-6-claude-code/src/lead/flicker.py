"""flicker.py [folder] [step] [first frames a,b,c] : for each place of flicker.sh, how much each pixel wavers beyond real movement -> numbers, and one looped film per place (crop at full size) in /tmp/ball_flicker_<frame>.mp4
Wavering = |b - (a+c)/2| of three pictures in a row, after each neighbour was moved onto the middle one by optical flow; real movement mostly cancels, noise and crawling stay"""
import sys, os, re, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor as Pool
d = '/root/work/ball/shots/' + (sys.argv[1] if len(sys.argv) > 1 else 'flicker'); cv2.setNumThreads(4); st = int(sys.argv[2]) if len(sys.argv) > 2 else 1; FI = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [540, 1440, 2780, 3600]
def one(a):
    P = [next((p for p in (f'{d}/{f:05d}.{e}' for e in ('png', 'jpg')) if os.path.exists(p)), None) for f in range(a, a + 12 * st, st)]
    if None in P: return f'{a}: {P.count(None)} pictures missing'
    I = [cv2.imread(p) for p in P]; G = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in I]; h, w = G[0].shape; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); W = []
    for k in range(1, 11, 3):
        n = []
        for o in (k - 1, k + 1):
            f = cv2.calcOpticalFlowFarneback(G[k], G[o], None, .5, 5, 25, 3, 7, 1.5, 0); n.append(cv2.remap(I[o], X + f[..., 0], Y + f[..., 1], cv2.INTER_CUBIC).astype(np.float32))
        W.append(np.abs(I[k].astype(np.float32) - (n[0] + n[1]) / 2).max(2))
    m = np.median(W, 0); z = w / 2560; c = cv2.blur(m, (int(120 * z), int(120 * z))); y, x = np.unravel_index(c.argmax(), c.shape); y0, x0 = int(np.clip(y - 270, 0, max(0, h - 540))), int(np.clip(x - 480, 0, max(0, w - 960)))
    o = f'/tmp/ball_{os.path.basename(d)}_{a}.mp4'; v = cv2.VideoWriter(o + '.avi', cv2.VideoWriter_fourcc(*'MJPG'), 60 // st, (960, 540))
    for _ in range(3):
        for i in I + I[-2:0:-1]: v.write(i[y0:y0 + 540, x0:x0 + 960])
    v.release(); os.system(f'ffmpeg -v error -y -i {o}.avi -c:v libx264 -crf 16 -pix_fmt yuv420p {o}; rm {o}.avi'); cv2.imwrite(o[:-4] + '.jpg', np.hstack([I[5][y0:y0 + 540, x0:x0 + 960], cv2.cvtColor(np.clip(m[y0:y0 + 540, x0:x0 + 960] * 8, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)]))
    return f'{a}: median {np.median(m):.2f}, 95 of 100 pixels under {np.percentile(m, 95):.1f}, 99 under {np.percentile(m, 99):.1f} of 255; worst corner around x {x}, y {y}: {c.max():.1f}'
with Pool(4) as p: print('\n'.join(p.map(one, FI)))
