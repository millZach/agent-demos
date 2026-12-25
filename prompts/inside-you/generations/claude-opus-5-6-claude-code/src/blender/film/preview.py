"""preview.py [W H SAMPLES BLOCK]: draws the preview by itself, two blocks side by side, each through lead/card.sh. Reads the lines "DRAW <scene> <first> <last>" in film/STATUS.md,
   takes the scene with the most pictures left. "REDRAW <scene> <first> <last> <any word>" removes finished pictures of that stretch once and draws them again.
   The second block stops when less than 35 GB of the machine's memory are free and waits until 45 are free. Nothing new starts after END_UTC (04:10), everything of ours stops at 04:25 (off the cards by 20:30 Pacific).
   BUSY="<scene> <first> <last> <process number>": a block that is already being drawn by an older drawer. Ends when film/STOP_PREVIEW exists or everything is there."""
import os, re, signal, subprocess, sys, threading, time
R = '/root/work/insideyou'; W, H, N, B = (int(x) for x in (sys.argv[1:5] or (1280, 720, 40, 26))); K = f'{R}/tmp/redrawn.txt'; done = set(open(K).read().splitlines()) if os.path.exists(K) else set()
need = {'fan': (0, 110), 'spine': (101, 256), 'membrane': (245, 350), 'branch': (339, 629)}; fails = {}; taken = {}; lock = threading.Lock()
pic = lambda s, f: f'{R}/film/frames/{s}/{f:05d}.png'
def minutes(): t = time.gmtime(); return t.tm_hour * 60 + t.tm_min                 # the evening runs from 00:55 to 04:30 UTC
def free():
    m = re.search(r'free memory (\d+)', subprocess.run(['gpu', '--status'], capture_output=True, text=True).stdout); return int(m[1]) if m else 0
def block(size):
    """the next pictures to draw, marked as taken"""
    with lock:
        want = {}
        for l in open(f'{R}/film/STATUS.md').read().splitlines():
            m = re.search(r'\b(RE)?DRAW (fan|spine|membrane|branch) (\d+) (?:to )?(\d+)', l)
            if not m: continue
            s, a, b = m[2], max(int(m[3]), need[m[2]][0]), min(int(m[4]), need[m[2]][1])
            if m[1] and l not in done: done.add(l); open(K, 'a').write(l + '\n'); [os.remove(pic(s, f)) for f in range(a, b + 1) if os.path.exists(pic(s, f))]
            want.setdefault(s, set()).update(range(a, b + 1))
        busy = set().union(*taken.values()) if taken else set(); left = {s: sorted(f for f in q if (s, f) not in busy and not os.path.exists(pic(s, f))) for s, q in want.items() if fails.get(s, 0) < 3}; left = {s: q for s, q in left.items() if q}
        if not left: return None
        s = max(left, key=lambda k: len(left[k])); q = left[s]; k = 1
        while k < min(size, len(q)) and q[k] == q[k - 1] + 1: k += 1
        taken[threading.get_ident()] = {(s, f) for f in q[:k]}; return s, q[0], q[k - 1]
def worker(second):
    while not os.path.exists(f'{R}/film/STOP_PREVIEW') and not 250 <= minutes() < 1200:
        if second and free() < 45: time.sleep(20); continue
        j = block(B)
        if j is None:
            if all(os.path.exists(pic(s, f)) for s, (a, b) in need.items() for f in range(a, b + 1)): return
            time.sleep(4); continue
        s, a, b = j; t = time.time(); log = open(f'{R}/tmp/preview_{s}.log', 'a'); why = ''
        p = subprocess.Popen(['lead/card.sh', 'blender', '-b', '--factory-startup', '-t', '8', '--python-exit-code', '3', '-P', 'film/stage.py', '--', s, str(a / 24), str(b / 24), '1', str(W), str(H), str(N)], cwd=R, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
        while p.poll() is None:
            time.sleep(5)
            if 265 <= minutes() < 1200: why = 'time is up'
            elif second and int(time.time()) % 15 < 5 and free() < 35: why = 'memory is short, place given back'
            if why: os.killpg(p.pid, signal.SIGTERM); p.wait(); break
        ok = os.path.exists(pic(s, b))
        with lock: taken.pop(threading.get_ident(), None); fails[s] = 0 if ok or why else fails.get(s, 0) + 1
        print(time.strftime('%H:%M:%S'), 'second' if second else 'first', s, a, b, 'ok' if ok else why or f'FAILED code {p.returncode}', f'{time.time() - t:.0f} s', flush=True)
def old(s, a, b, n):
    taken['old'] = {(s, f) for f in range(a, b + 1)}
    while os.path.exists(f'/proc/{n}'): time.sleep(2)
    with lock: taken.pop('old', None)
if os.environ.get('BUSY'): q = os.environ['BUSY'].split(); threading.Thread(target=old, args=(q[0], *map(int, q[1:4])), daemon=True).start(); time.sleep(.5)
T = [threading.Thread(target=worker, args=(i,)) for i in (False, True)]; [t.start() for t in T]; [t.join() for t in T]
if all(os.path.exists(pic(s, f)) for s, (a, b) in need.items() for f in range(a, b + 1)): print('WHOLE FILM DRAWN', flush=True)
else: print('DRAWER ENDED, pictures missing:', {s: sum(not os.path.exists(pic(s, f)) for f in range(a, b + 1)) for s, (a, b) in need.items()}, 'FAILED' if any(v >= 3 for v in fails.values()) else '', flush=True)
