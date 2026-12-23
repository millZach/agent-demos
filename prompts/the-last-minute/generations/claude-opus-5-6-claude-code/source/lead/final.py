"""Renders the whole film at 60 frames a second in short pieces that can be stopped and started again.   python3 lead/final.py <folder in out/> <res> <spp> <noise> <jobs at once> [even|odd|both] [only these pieces]
First every even frame of the whole film (that alone is a complete film at 30), then the odd ones. The raw EXR pictures are kept, so the colours can still be changed later (lead/encode.py)."""
import sys, subprocess, os, glob, math, time, threading
O, res, spp, noise, n = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]); half = sys.argv[6] if len(sys.argv) > 6 else 'both'; only = sys.argv[7:]
os.environ['ASYNC'] = '1'      # colour and saving run beside the next picture
os.chdir('/root/work/lastminute'); os.makedirs(f'out/{O}', exist_ok=True); D = f'out/{O}'
ORDER = ['roof', 'fall', 'well', 'swap', 'years', 'dive', 'stone', 'rise', 'new', 'up', 'tick', 'midnight']; CUT = [0, 4.6, 7.86, 15.9, 24.1, 31.9, 35.4, 37.7, 40.1, 48.4, 51.8, 56.0, 60.0]
SPAN = dict(roof=40, fall=44, well=40, swap=44, years=24, dive=60, stone=50, rise=50, new=50, up=90, tick=50, midnight=60)      # film frames in one piece; half of them are drawn in one go, which takes about 8 minutes
SPECIAL = dict(years=('128', '.015'))                                         # the wall of years is calmer with twice the samples (lead/boil.py: .47 against .57 and .42 against .51); everywhere else 64 and .02 look and flicker the same as 128 and .015
J = []
for k, a, b in zip(ORDER, CUT, CUT[1:]):
    if only and k not in only: continue
    f0, f1 = math.ceil(a * 60 - 1e-6), math.ceil(b * 60 - 1e-6); m = max(1, round((f1 - f0) / SPAN.get(k, 90)))
    for i in range(m): J.append((k, f0 + (f1 - f0) * i // m, f0 + (f1 - f0) * (i + 1) // m))
big = [j for j in J if j[0] in ('fall', 'up')]; small = [j for j in J if j[0] not in ('fall', 'up')]; J = []      # the two scenes that need the most memory (6.4 GB) are spread out, so that they do not run side by side
while small or big:
    if big and len(big) * 1. / (len(big) + len(small)) >= (len([1 for j in J if j[0] in ('fall', 'up')]) + 1) / (len(J) + 1) - 1e-9 or not small: J.append(big.pop(0))
    else: J.append(small.pop(0))
def need(j, p): return [f for f in range(j[1], j[2]) if f % 2 == p]
def ok(f): q = f'{D}/{f:05d}'; return os.path.exists(q + '.jpg') and os.path.exists(q + '.exr') and os.path.getsize(q + '.jpg') > 9000 and os.path.getsize(q + '.exr') > 90000
T0 = time.time(); lock = threading.Lock(); done = [0, 0.]
def run(q):
    p, j = q; k, a, b = j
    for go in range(3):
        todo = [f for f in need(j, p) if not ok(f)]
        if not todo: return
        for f in todo:                                                        # a half-written picture is drawn again
            for e in ('.jpg', '.exr'):
                if os.path.exists(f'{D}/{f:05d}{e}'): os.remove(f'{D}/{f:05d}{e}')
        t = time.time(); log = f'{D}/log_{k}_{a:05d}_{p}.txt'
        sp, no = SPECIAL.get(k, (spp, noise)); c = subprocess.run(f'tools/b src/film.py -- --t0 {(a - .25) / 60:.6f} --t1 {(b - .25) / 60:.6f} --fps 60 --every 2 --first {p} --res {res} --spp {sp} --noise {no} --keep --out {D} > {log} 2>&1', shell=True).returncode
        bad = [l for l in open(log, errors='replace') if 'STAND-IN' in l or 'Error' in l or 'out of memory' in l.lower()]; got = len([f for f in todo if ok(f)])
        with lock: done[0] += got; done[1] += time.time() - t
        left = sum(not ok(f) for P, J_ in Q for f in need(J_, P)); el = time.time() - T0
        print(f'[final] {time.strftime("%H:%M")} {k} {a}-{b} {"even" if p == 0 else "odd"}: {got} of {len(todo)}, {time.time() - t:.0f} s, exit {c}; left {left}, about {left * el / max(1, done[0]) / 60:.0f} min' + (' | ' + bad[0][:160].strip() if bad else ''), flush=True)
        if bad and 'STAND-IN' in bad[0]: os._exit(9)                          # a part is missing: stop everything
Q = [(p, j) for p in ((0,) if half == 'even' else (1,) if half == 'odd' else (0, 1)) for j in J]
busy = [0]; T = []
def slots():                                                                  # echo 8 > out/<folder>/slots changes the number of jobs at once while the script runs
    try: return int(open(f'{D}/slots').read())
    except Exception: return n
def go(q):
    try: run(q)
    except Exception as e: print(f'[final] {q}: {e}', flush=True)
    finally:
        with lock: busy[0] -= 1
for q in Q:                                                                   # strictly in this order, the next piece as soon as a place is free
    while busy[0] >= slots(): time.sleep(1)
    with lock: busy[0] += 1
    t = threading.Thread(target=go, args=(q,)); t.start(); T.append(t)
for t in T: t.join()
miss = [f for p, j in Q for f in need(j, p) if not ok(f)]; print(f'[final] finished after {(time.time() - T0) / 60:.0f} min, missing {len(miss)} {miss[:20]}', flush=True)
