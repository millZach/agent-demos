"""py/bin/python tools/watch.py <folder> <pictures in all> [minutes without a new picture that count as stuck, default 14]
Looks at every new picture of a running job and ends as soon as something is wrong or everything is there. Last line of logs/watch_<folder>.txt: OK ... or TROUBLE ..."""
import sys, os, glob, time, cv2, numpy as np
d, n = sys.argv[1], int(sys.argv[2]); lim = float(sys.argv[3]) if len(sys.argv) > 3 else 14; D = f'out/lead/{d}'; seen = {}; last = time.time(); L = open(f'logs/watch_{d}.txt', 'a', buffering=1)
def say(*a): print(time.strftime('%H:%M:%S'), *a, file=L)
def small(k): p = cv2.imread(f'{D}/{k:05d}.jpg'); return None if p is None else cv2.resize(p, (192, 108), interpolation=cv2.INTER_AREA).astype(np.float32)
start = time.time()
while True:
    new = sorted(int(os.path.basename(f)[:5]) for f in glob.glob(f'{D}/[0-9]*.jpg')); new = [k for k in new if k not in seen]
    if new: last = time.time()
    for k in new:
        a = small(k)
        if a is None: say('TROUBLE unreadable picture', k); sys.exit()
        seen[k] = a; m = a.mean()
        if not 50 < m < 175: say(f'TROUBLE brightness {m:.0f} in picture', k); sys.exit()
        for j in (k - 1, k + 1):          # a jump: far more change than between the neighbours next to it
            if j in seen and (2 * j - k) in seen and (2 * k - j) in seen:
                c = np.abs(seen[k] - seen[j]).mean(); r = max(np.abs(seen[j] - seen[2 * j - k]).mean(), np.abs(seen[2 * k - j] - seen[k]).mean())
                if c > 6 and c > 2.6 * r: say(f'TROUBLE jump between {min(j, k)} and {max(j, k)}: {c:.1f}, next to it {r:.1f}'); sys.exit()
    if len(seen) >= n: say(f'OK all {n} pictures, brightness {min(a.mean() for a in seen.values()):.0f} to {max(a.mean() for a in seen.values()):.0f}, no jumps'); break
    if time.time() - last > lim * 60: say(f'TROUBLE no new picture for {lim:.0f} minutes, {len(seen)} there'); break
    if int(time.time() - start) % 600 < 20: say(len(seen), 'pictures')
    time.sleep(20)
