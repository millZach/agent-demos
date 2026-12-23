"""drive.py <film name> <out dir> [--res 2560x1440] [--spp 128] [--thr 0.02] [--passes even,odd | all | step4] [--jobs 6] [--chunk 12] [--from 0 --to 2399] [--only 61-137,1248-1404x2] [--skip 5-9] [--over fade_t36] [--t 12]
Renders the film in small resumable pieces through the queue: takes the section files build/sec/<film>_<a>_<b>.blend, cuts the missing frames into chunks,
keeps --jobs of them in the queue, tries a chunk again if Blender dies. Status in <out dir>/STATUS.txt. Stop with a file <out dir>/STOP. A number in <out dir>/JOBS changes how many run
at once (up to 12) while it is going."""
import sys, os, re, glob, time, subprocess, threading, collections
a = sys.argv[1:]; opt = lambda n, d: a[a.index(n) + 1] if n in a else d
film, out = a[:2]; os.chdir('/root/work/alice'); os.makedirs(out, exist_ok=True); os.makedirs('logs/drive', exist_ok=True)
res, spp, thr, jobs, chunk, T = opt('--res', '2560x1440'), opt('--spp', '128'), opt('--thr', '0.02'), int(opt('--jobs', '6')), int(opt('--chunk', '12')), opt('--t', '12'); f0, f1 = int(opt('--from', 0)), int(opt('--to', 2399))
secs = sorted((int(m[1]), int(m[2]), p) for p in glob.glob(f'build/sec/{film}_*.blend') for m in [re.search(r'_(\d{4})_(\d{4})\.blend$', p)] if m)
def spec(t):
    L = []
    for q in t.split(','): m = re.match(r'(\d+)(?:-(\d+))?(?:x(\d+))?$', q); L += range(int(m[1]), int(m[2] or m[1]) + 1, int(m[3] or 1))
    return L
need = spec(opt('--only', f'{f0}-{f1}')); skip = set(spec(opt('--skip', '99999'))); need = [f for f in need if f not in skip]
over = sorted((int(m[1]), int(m[2]), p) for p in glob.glob(f'build/sec/{opt("--over", "none")}_*.blend') for m in [re.search(r'_(\d{4})_(\d{4})\.blend$', p)] if m)      # special copies that go before the ordinary sections
cover = [f for f in need if any(x <= f <= y for x, y, _ in secs)]; assert len(cover) == len(need), f'no section for {sorted(set(need) - set(cover))[:5]}'
have = lambda f: os.path.exists(f'{out}/{f:05d}.exr') and os.path.getsize(f'{out}/{f:05d}.exr') > 1000
PASS = dict(even=lambda f: f % 2 == 0, odd=lambda f: f % 2 == 1, all=lambda f: True, step4=lambda f: f % 4 == 0, step8=lambda f: f % 8 == 0, spread=lambda f: f % 40 == 0)
def plan(p):
    L = []
    for x, y, b in over + secs:
        fr = [f for f in sorted(need) if x <= f <= y and PASS[p](f) and not have(f) and (b.startswith(tuple(q[2] for q in over)) or not any(u <= f <= v for u, v, _ in over))]
        L += [(b, fr[i:i + chunk]) for i in range(0, len(fr), chunk)]
    return L
def allowed():
    try: return int(open(f'{out}/JOBS').read())
    except Exception: return jobs
lock = threading.Lock(); done = collections.Counter(); t0 = time.time(); spent = []; tries = collections.Counter(); busy = {}
def status(msg=''):
    n = sum(have(f) for f in need); s = sum(spent) / len(spent) if spent else 0
    open(f'{out}/STATUS.txt', 'w').write(f'{time.strftime("%H:%M:%S")} frames {n} of {len(need)}, {s:.1f} s a frame inside jobs, running {len(busy)}: {sorted((v[0][0], v[0][-1]) for v in busy.values() if v[0])} {msg}\n')
def work(i, todo):
    while not os.path.exists(f'{out}/STOP'):
        if i >= allowed():
            if not todo and not busy: return
            time.sleep(3); continue
        with lock:
            if not todo: return
            b, fr = todo.popleft()
        fr = [f for f in fr if not have(f)]
        if not fr: continue
        with lock: busy[i] = (fr, time.time()); status()
        log = f'logs/drive/{os.path.basename(out)}_{fr[0]:05d}.log'; env = dict(os.environ, WHO='alice', OMP_NUM_THREADS=T, OPENBLAS_NUM_THREADS=T, TBB_NUM_THREADS=T)
        with open(log, 'a') as L: c = subprocess.run(['gpu', 'blender', '-b', '--factory-startup', '-noaudio', '-t', T, '-P', 'src/film/shoot.py', '--', b, out, ','.join(map(str, fr)), '--keep', '--res', res, '--spp', spp, '--thr', thr] + (opt('--extra', '').split()), stdout=L, stderr=subprocess.STDOUT, env=env).returncode
        got = [float(x) for x in re.findall(r'FRAME \d+ t=\S+ ([\d.]+)s', open(log).read())]
        with lock:
            spent.extend(got[-len(fr):]); busy.pop(i, None); left = [f for f in fr if not have(f)]
            if left:
                tries[fr[0]] += 1
                if tries[fr[0]] < 6: todo.append((b, left))
                else: print('GAVE UP', left, flush=True)
            status()
todo = collections.deque()      # all passes in one line, so the next one starts while the last pieces of the one before still render
for p in opt('--passes', 'even,odd').split(','): q = plan(p); todo.extend(q); print('PASS', p, len(q), 'chunks', sum(len(x[1]) for x in q), 'frames', flush=True)
th = [threading.Thread(target=work, args=(i, todo)) for i in range(12)]; [x.start() for x in th]; [x.join() for x in th]
print('ALL PASSES DONE', time.strftime('%H:%M:%S'), 'missing', sum(not have(f) for f in need), flush=True)
status('finished'); print('DRIVE DONE', flush=True)
