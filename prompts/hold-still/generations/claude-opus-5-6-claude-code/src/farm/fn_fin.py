"""fn_fin.py [procs=14]   (farm, in lead/) finishes the pictures of the final as they are drawn: out/fn -> out/fnf. The light is measured only on the EVEN pictures (kept in out/fn_meter.json), so both halves of the film get exactly the same light. A drawn picture is deleted as soon as it is finished and measured. Runs until out/fn/DONE exists."""
import sys, os, json, time, glob
sys.path.insert(0, "src_f"); os.environ["HS_VIEW"] = "B"; os.environ["HS_HERO"] = "/root/work/holdstill/share/hero_f"; os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
assert os.environ.get("HS_TOP") == "1" and os.environ.get("N") == "2892", "start with fin_go.sh: without fn.env the finishing runs on the clock of the old 45 s film (wrong year, light and air)"
import cv2, roll_finish as R
from multiprocessing import Pool
import hero; assert hero.DIR.endswith("hero_f") and all(os.path.exists(f"{hero.DIR}/{n:06d}.npz") for n in range(763, 1098)), "the flames of the final are missing"          # without this the finishing took the preview's flames, which exist for every 4th picture only: the fire flickered
A = dict(procs=14, keep=1); [A.__setitem__(a.split("=")[0], int(a.split("=")[1])) for a in sys.argv[1:]]
I, O, MJ = "out/fn", "out/fnf", "out/fn_meter.json"; K = dict(R.K, out=O, fps=60.); K["in"] = I; os.makedirs(O, exist_ok=True); NEAR = 75; N_ = int(os.environ.get("N", 2700))
M = {int(k): v for k, v in json.load(open(MJ)).items()} if os.path.exists(MJ) else {}
num = lambda p: int(os.path.basename(p).split(".")[0])
def good(n):
    q = cv2.imread(f"{O}/{n:06d}.jpg"); return q is not None and q.shape[:2] == (1440, 2560) and float(q.std()) > 3
import subprocess, re
def sh(c):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=30).stdout
    except Exception: return ""
low = False
def want():
    """manager, 24 December 19:30: 21 processes while pictures are drawn, 28 when the drawing programs have ended, back to 14 below 33 GB of free memory (until 45 GB are free again)"""
    global low
    m = re.search(r"free memory (\d+)", sh("gpu --status")); f = int(m.group(1)) if m else 0; low = f < 33 or low and f < 45
    if low: return 14, f
    busy = sh('pgrep -fc "^bash fn_lane.sh"').strip() not in ("", "0") or os.path.exists("fn.txt") and os.path.getsize("fn.txt") > 0
    return int(open("fn_most").read()), f          # number of processes stands in the file fn_most, so it can be changed without a new start (manager 24 December 20:08: 21 until Christmas is drawn)
now, f = want(); pool = Pool(now); print(time.strftime("%H:%M:%S"), "starts with", now, "processes, free", f, "GB", flush=True)
if True:
    while not os.path.exists(I + "/DONE"):
        w, f = want()
        if w != now: pool.close(); pool.join(); print(time.strftime("%H:%M:%S"), "free", f, "GB: from", now, "to", w, "processes", flush=True); now = w; pool = Pool(now)
        P = {num(p): p for p in glob.glob(I + "/[0-9]*.exr") if os.path.exists(p[:-4] + ".json") and time.time() - os.path.getmtime(p) > 8}; new = [n for n in P if n % 2 == 0 and n not in M]
        for (t, r), n in zip(pool.imap(R.meter, [P[n] for n in new]), new):
            if r: M[n] = r
        if new: json.dump(M, open(MJ + ".t", "w")); os.replace(MJ + ".t", MJ)
        near = lambda n: all(k in M for k in range(max(0, (n - NEAR) // 2 * 2), min(N_ - 2, (n + NEAR) // 2 * 2) + 1, 2)); todo = [n for n in sorted(P) if near(n) and not (os.path.exists(f"{O}/{n:06d}.jpg") and os.path.getmtime(f"{O}/{n:06d}.jpg") > os.path.getmtime(P[n]))]
        S = sorted((n / 60, m) for n, m in M.items()); bad = 0
        for t, r in pool.imap_unordered(R.one, [(P[n], [s for s in S if abs(s[0] - n / 60) < 1.26], K) for n in todo[:3 * now]], chunksize=1):
            if isinstance(r, str): print(f"{t:.3f} s", r, flush=True); bad += 1
        if not A["keep"]:
            for n in P:
                j = f"{O}/{n:06d}.jpg"
                if os.path.exists(j) and os.path.getmtime(j) > os.path.getmtime(P[n]) and (n % 2 or n in M) and good(n): os.remove(P[n])          # the small .json stays: roll.py then knows that the picture is there
        F = [num(p) for p in glob.glob(O + "/[0-9]*.jpg")]; print(time.strftime("%H:%M:%S"), "finished", len(todo[:3 * now]) - bad, "of", len(todo), "ready;", len(P), "drawn and waiting;", sum(1 for n in F if n % 2 == 0), "even and", sum(1 for n in F if n % 2), "odd pictures done", flush=True)
        if not todo: time.sleep(10)
pool.close(); pool.join()
