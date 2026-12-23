"""Does fine detail shimmer from one picture to the next at 60 a second? Draws 4 pictures in a row at 15 spots of the film: a piece of 720x405 at the final's real size, with its samples and blur, on the machine's processors (no card, lowest priority, 64 threads in all: the manager's limit while finals run), and measures what differs from BOTH neighbours after they are moved onto it.
  cd /root/work/beats && py/bin/python tools/flicker.py [person skin ...] [--at 2] [--only]        --only: measure again, draw nothing
Prints for each spot how much of it flickers and how strongly (of 255; under about 6 nobody sees it). Worst place of each spot, 4 pictures side by side and then the difference times 8: look/flicker/<place>_<frame>.jpg"""
import argparse, concurrent.futures, os, subprocess, sys, time
import cv2
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE)
AT = dict(blood=[(650, .854, .565), (760, .5, .5), (920, .43, .50)], dna=[(1480, .5, .5), (1800, .5, .5)], cell=[(1120, .5, .5), (1250, .5, .5)], person=[(60, .54, .43), (200, .57, .44), (2900, .49, .46)], skin=[(330, .5, .5), (450, .5, .5)], core=[(2300, .5, .5), (2510, .5, .5)], atom=[(1960, .5, .5)])          # first picture, middle of the piece in parts of the picture
p = argparse.ArgumentParser(); p.add_argument("places", nargs="*"); p.add_argument("--at", type=int, default=2); p.add_argument("--only", action="store_true"); p.add_argument("--spp", type=int, default=64); p.add_argument("--threads", default="32"); p.add_argument("--spots", help="other spots for one place: 520:.5:.5,545:.5:.5"); p.add_argument("--tag", default=""); a = p.parse_args(); os.makedirs("look/flicker", exist_ok=True); N = 4; HALF = 720 / 2560 / 2
tag = f"fl{a.spp}" + a.tag
if a.spots:
    AT[a.places[0]] = [(int(x), float(y), float(z)) for x, y, z in (q.split(":") for q in a.spots.split(","))]


def names(n, s):
    i = [x[0] for x in AT[n]].index(s) * N; return [f"look/crop/{tag}{n}_{i + k}_{s + k:04d}.jpg" for k in range(N)]


def spot(n, s):
    I = [cv2.imread(q).astype(np.float32) for q in names(n, s)]; G = [np.clip(i.mean(-1), 0, 255).astype(np.uint8) for i in I]; h, w = G[0].shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); K = []
    for i in range(1, N - 1):
        W = []
        for j in (i - 1, i + 1):
            v = flow.calc(G[i], G[j], None); W.append(cv2.remap(I[j], xx + v[..., 0], yy + v[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))
        u, v = I[i] - W[0], I[i] - W[1]; k = np.where(np.sign(u) == np.sign(v), np.minimum(np.abs(u), np.abs(v)), 0).max(-1); K.append(cv2.GaussianBlur(k, (0, 0), 1.2))
    m = max(K, key=lambda k: float(np.percentile(k, 99.9))); e = 24; q = m.copy(); q[:e] = q[-e:] = 0; q[:, :e] = q[:, -e:] = 0; y, x = np.unravel_index(int(cv2.GaussianBlur(q, (0, 0), 6).argmax()), q.shape); y0 = min(max(y - 90, 0), h - 180); x0 = min(max(x - 110, 0), w - 220)
    c = [i[y0:y0 + 180, x0:x0 + 220] for i in I] + [np.repeat(np.clip(m[y0:y0 + 180, x0:x0 + 220, None] * 8, 0, 255), 3, 2)]; cv2.imwrite(f"look/flicker/{n}_{s}{a.tag}.jpg", np.clip(cv2.resize(np.hstack(c), None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4), 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return f"{n:6} {s:4}  over 6: {(q > 6).mean() * 100:5.2f} %   middle {np.median(q):3.1f}   99.9 of 100: {np.percentile(q, 99.9):4.1f}   strongest {q.max():4.0f}   at {x},{y} of the piece"


def job(n):
    t = time.time(); shots = []
    for s, x, y in AT[n]:
        x = min(max(x, HALF), 1 - HALF); y = min(max(y, HALF), 1 - HALF); shots += [f"{s + k}:{x - HALF:.5f},{y - HALF:.5f},{x + HALF:.5f},{y + HALF:.5f}@2560*{144 if n == 'person' and a.spp == 64 else a.spp}" for k in range(N)]
    if not a.only:
        with open(f"logs/flicker_{n}{a.tag}.log", "w") as log:
            subprocess.run(["nice", "-n", "19", "blender", "-b", "--factory-startup", "-t", a.threads, "--python-exit-code", "3", "-P", "tools/crop.py", "--", n, tag + n, *shots, "--blur"], env=dict(os.environ, THREADS=a.threads), stdout=log, stderr=subprocess.STDOUT)
    for s, _, _ in AT[n]:
        try:
            print(spot(n, s), flush=True)
        except Exception as x:
            print(n, s, "NOT MEASURED:", repr(x)[:200], f"see logs/flicker_{n}{a.tag}.log", flush=True)
    return f"{n} ready after {time.time() - t:.0f} s"


cv2.setNumThreads(4)
with concurrent.futures.ThreadPoolExecutor(a.at) as pool:
    for r in pool.map(job, a.places or AT):
        print(r, flush=True)
