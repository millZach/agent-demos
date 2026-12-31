"""check62.py DIR N0 N1: every finished picture (60 a second): there? right size? black, frozen or jumping? as sharp as its neighbours, also where a new sharpened block begins? as bright and coloured as the approved film?"""
import sys, os, cv2, numpy as np, json; from multiprocessing import Pool
D, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); R = "/root/collie/raw/"; BL = [117 * i for i in range(1, 22)] + [2575]
def one(n):
    cv2.setNumThreads(1); p = R + "%s/%04d.jpg" % (D, n); x = cv2.imread(p)
    if x is None: return n, None
    g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY); s = cv2.resize(g, (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32); b = cv2.resize(x, (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32); hi = g.astype(np.float32) - cv2.GaussianBlur(g, (0, 0), 1.2).astype(np.float32); T = [float(np.abs(hi[i * 360:(i + 1) * 360, j * 640:(j + 1) * 640]).mean()) for i in range(4) for j in range(4)]; w = None
    if n % 5 == 0:
        a = cv2.imread(R + "v20a_f/%04d.jpg" % (n * 2 // 5 + 1)); h = a.shape[0]; e = (h - a.shape[1] * 9 // 16) // 2; a = a[e:h - e] if e > 0 else a; a = cv2.resize(a, (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32); d = np.abs(cv2.GaussianBlur(a, (0, 0), 6) - cv2.GaussianBlur(b, (0, 0), 6)); w = (float(d.mean()), float(d.max()))
    return n, dict(size=x.shape[:2], mean=float(s.mean()), dark=float((s < 3).mean()), sharp=float(np.abs(hi).mean()), tiles=T, small=cv2.resize(s, (320, 180), interpolation=cv2.INTER_AREA), wide=w)
with Pool(int(os.environ.get("N", 12))) as P: Q = dict(P.map(one, range(A, B + 1), 8))
miss = [n for n in Q if Q[n] is None]; ok = [n for n in range(A, B + 1) if Q[n]]; print(len(ok), "pictures, missing or unreadable:", miss[:20], "| sizes", {tuple(Q[n]["size"]) for n in ok})
m = {n: Q[n]["mean"] for n in ok}; print("darkest %.1f at %d, brightest %.1f at %d, most nearly black area %.2f at %d" % (*min((m[n], n) for n in ok), *max((m[n], n) for n in ok), *max((Q[n]["dark"], n) for n in ok)))
d = {n: float(np.abs(Q[n]["small"] - Q[n - 1]["small"]).mean()) for n in ok if n - 1 in Q and Q[n - 1]}; print("least change from one picture to the next: ", ["%d: %.2f" % (n, v) for v, n in sorted((v, n) for n, v in d.items())[:6]])
j = {n: abs(m[n] - (m[n - 1] + m[n + 1]) / 2) for n in ok if n - 1 in m and n + 1 in m}; print("single pictures brighter or darker than both neighbours:", ["%d: %.2f" % (n, v) for v, n in sorted(((v, n) for n, v in j.items()), reverse=True)[:8]])
c = {n: d[n] / max(.3, (d[n - 1] + d[n + 1]) / 2) for n in d if n - 1 in d and n + 1 in d}; print("biggest hops against the neighbours:", ["%d: %.2f" % (n, v) for v, n in sorted(((v, n) for n, v in c.items()), reverse=True)[:10]])
def r(n): a, b = np.array(Q[n - 1]["tiles"]) + .3, np.array(Q[n]["tiles"]) + .3; return float(np.abs(np.log(b / a)).max())
rr = {n: r(n) for n in d}; al = np.array(list(rr.values())); print("sharpness step in one of 16 tiles, all pictures: middle %.3f, 95 of 100 below %.3f, most %.3f" % (np.median(al), np.percentile(al, 95), al.max()), ["%d: %.2f" % (n, v) for v, n in sorted(((v, n) for n, v in rr.items()), reverse=True)[:10]])
bl = [(n, max(rr.get(n + k, 0) for k in range(0, 9))) for n in BL if n in rr]; print("where a new block begins (worst of 9 pictures):", ["%d: %.2f" % q for q in bl])
w = [(Q[n]["wide"], n) for n in ok if Q[n]["wide"]]; print("against the approved film (%d pictures): mean difference of wide areas %.2f of 255, worst picture mean %.2f at %d, worst area %.1f at %d" % (len(w), np.mean([q[0][0] for q in w]), *max((q[0][0], q[1]) for q in w), *max((q[0][1], q[1]) for q in w)))
print("worst areas:", ["%d: %.1f" % (n, q[1]) for q, n in sorted(w, key=lambda q: -q[0][1])[:12]])
