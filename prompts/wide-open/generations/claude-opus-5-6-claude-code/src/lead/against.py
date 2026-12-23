"""against.py FROM TO [show 12]      times of day on the farm (UTC, HH:MM:SS). Every finished picture whose raw one was drawn in that time, against the two pictures beside it (a full card can leave a picture dark or broken without an error).
brightness   mean against the mean of the two neighbours (of 255)
cell         largest difference of 64 x 36 cells from the middle of the neighbours, less what the neighbours differ from each other
noise        fine grain (what a blur of 1 pixel takes away) as a share of the neighbours' own
black        share of pixels under 3 of 255, more than in the neighbours"""
import sys, os, glob, time, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
D = "out/final_done"; day = time.strftime("%Y-%m-%d "); lo, hi = (time.mktime(time.strptime(day + x, "%Y-%m-%d %H:%M:%S")) for x in sys.argv[1:3]); show = int(sys.argv[3]) if len(sys.argv) > 3 else 12


def one(f):
    cv2.setNumThreads(1); x = cv2.imread(f"{D}/{f:04d}.png")
    if x is None: return None
    x = x.astype(np.float32); n = x - cv2.GaussianBlur(x, (0, 0), 1); return cv2.resize(x, (64, 36), interpolation=cv2.INTER_AREA), np.sqrt(cv2.resize((n ** 2).mean(2), (16, 9), interpolation=cv2.INTER_AREA)), float((x.max(2) < 3).mean())


def test(j):
    f, a, b = j; X, A, B = one(f), one(a), one(b)
    if X is None or A is None or B is None: return f, None
    m = (A[0] + B[0]) / 2; d = np.abs(X[0] - m).max(2) - np.abs(A[0] - B[0]).max(2) * .75; k = np.unravel_index(d.argmax(), d.shape); g = (A[1] + B[1]) / 2; r = (X[1] + .05) / (g + .05)
    return f, (float(np.abs((X[0] - m).mean((0, 1))).max()), float(d[k]), ((k[1] + .5) / 64, (k[0] + .5) / 36), float(np.median(r)), float(r.max()), float(r.min()), X[2] - max(A[2], B[2]))


if __name__ == "__main__":
    F = sorted({int(os.path.basename(p)[:4]) for p in glob.glob("out/final/*/[0-9]*.exr") if lo <= os.path.getmtime(p) <= hi}); have = {int(x[:4]) for x in os.listdir(D) if x[0] != "." and x.endswith(".png")}; J = []
    for f in F:
        a = next((f - k for k in (1, 2, 3, 4) if f - k in have), None); b = next((f + k for k in (1, 2, 3, 4) if f + k in have), None)
        if f in have and a is not None and b is not None: J.append((f, a, b))
    with ProcessPoolExecutor(14) as x: R = [r for r in x.map(test, J) if r[1]]
    print(f"{len(F)} drawn from {sys.argv[1]} to {sys.argv[2]}, {len(R)} compared; without a finished neighbour yet: {[f for f in F if f not in {r[0] for r in R}][:30]}")
    bad = [r for r in R if r[1][0] > .8 or r[1][1] > 14 or r[1][3] > 1.12 or r[1][3] < .88 or r[1][6] > .002]; print(f"{len(bad)} to look at"); q = lambda r: f"{r[0]}: brightness {r[1][0]:.2f}, cell {r[1][1]:.1f} at {r[1][2][0]:.2f},{r[1][2][1]:.2f}, noise {r[1][3]:.2f} (most {r[1][4]:.2f}, least {r[1][5]:.2f}), black {100 * r[1][6]:.2f} %"
    for r in sorted(bad, key=lambda r: -r[1][1])[:show]: print("  LOOK", q(r))
    print("largest of all:", "; ".join(q(max(R, key=lambda r: r[1][i])) for i in (0, 1, 3)))
