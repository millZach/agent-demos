"""final.py [W H SAMPLES]: the whole final film without anybody watching. Start: tmp/final.sh   Log: tmp/final.log   Stop: touch film/STOP_FINAL
   1. draws every second picture (a whole film at 30 a second), looks at every picture, draws bad ones again, joins with sound -> /root/done/insideyou/final  2. the pictures between, the same at 60 a second.
   Places: the number in film/PLACES, read all the time (never written). More than one place only from MEM_START (33) GB of free memory on, given back under MEM_BACK (22), one at a time with 60 s between; never two starts at once. Drawing stops under DISK_MIN (25) GB of free disk. No picture after film/END (seconds since 1970, written by rebuild/setup.sh; without it 14 hours).
   A picture that is deleted by hand (film/final/<scene>/<number>.png) is drawn again."""
import json, os, re, shutil, signal, subprocess, sys, threading, time
os.environ['OPENBLAS_NUM_THREADS'] = '4'; R = '/root/work/insideyou'; sys.path.insert(0, R + '/film'); import numpy as np, path; from PIL import Image, ImageDraw; from concurrent.futures import ThreadPoolExecutor
W, H, N = (int(x) for x in ((sys.argv[1:4] if sys.argv[1:2] != ['film'] else ()) or (2560, 1440, 40))); FPS, COUNT, B = 60, round(path.END * 60), 30; OUT, DONE = f'{R}/film/final', '/root/done/insideyou/final'; END = float(open(f'{R}/film/END').read()) if os.path.exists(f'{R}/film/END') else time.time() + 14 * 3600; UP, BACK, FULL = (int(os.environ.get(k, v)) for k, v in (('MEM_START', 33), ('MEM_BACK', 22), ('DISK_MIN', 25))); WAV = f'{R}/film/mix_B3.wav'
need = {s: [f for f in range(COUNT) if a <= f / FPS <= b and path.weight(s, f / FPS) > 1e-4] for s, (a, b) in path.SCENES.items()}; lock = threading.Lock(); taken, fails, seen, again = {}, {}, {}, {}
pic = lambda s, f: f'{OUT}/{s}/{f:05d}.png'; say = lambda *a: print(time.strftime('%H:%M:%S'), *a, flush=True); stop = lambda: os.path.exists(f'{R}/film/STOP_FINAL') or time.time() > END
disk = lambda: shutil.disk_usage('/root').free / 1e9
def places():
    try: return int(open(f'{R}/film/PLACES').read())
    except Exception: return 1
def memory():
    try: return int(re.search(r'free memory (\d+)', subprocess.run(['gpu', '--status'], capture_output=True, text=True, timeout=30).stdout)[1])
    except Exception: return 0
STATE = dict(mem=0, disk=99, start=0, back=0)
def watch():
    while True: STATE.update(mem=memory(), disk=disk()); time.sleep(5)
def cuts_ready(s, f):
    """are the cut files this picture needs there?"""
    if s in ('spine', 'branch') and os.path.isdir(f'{R}/tmp/done') and not os.path.exists(f'{R}/tmp/done/ready'): return False       # rebuild/build.py still works these two out
    t = f / FPS; c = open(f'{R}/tmp/cuts60.log').read() if os.path.exists(f'{R}/tmp/cuts60.log') else ''
    if s == 'spine' and t > 5.3 or s == 'branch' and 15.5 < t < 18.0: return f'CUTS {f % 2} DONE' in c
    return 'SLICES DONE' in c if s == 'branch' and 18.2 < t < 19.95 else True
# ---- brightness and picture in small, against the approved preview (24 a second) ----
REF = json.load(open(f'{R}/film/ref.json')) if os.path.exists(f'{R}/film/ref.json') else {}
def small(p): return np.asarray(Image.open(p).convert('L').resize((8, 5), Image.BOX), float)
def look(s, f):
    """'' if the picture is sound; checked once"""
    if (s, f) in seen: return ''
    try: a = small(pic(s, f))
    except Exception as e: return f'cannot be read ({e})'
    r = REF.get(f'{s} {round(f / FPS * 24)}'); m = a.mean()
    if m < 2: return 'black'
    if r and not .55 < m / max(r, 1) < 1.8: return f'brightness {m:.0f}, preview {r:.0f}'
    seen[s, f] = a; return ''
def bad(s, f, why):
    k = again[s, f] = again.get((s, f), 0) + 1; say('PICTURE', s, f, why, 'drawn again' if k < 3 else 'kept as it is')
    if k < 3: os.path.exists(pic(s, f)) and os.replace(pic(s, f), f'{R}/tmp/bad_{s}_{f}_{k}.png'); return True
    seen[s, f] = small(pic(s, f)); return False
def odd_ones(half):
    """pictures that do not fit between their neighbours are drawn once more"""
    n = 0; d = 2 if half else 1
    for s, q in need.items():
        for f in q:
            if half and f % 2 or any((s, f + k * d) not in seen for k in (-1, 0, 1)): continue
            a, b, c = (seen[s, f + k * d] for k in (-1, 0, 1)); e = np.abs(b - (a + c) / 2); u = np.abs(a - c)
            if (e > 30 + .8 * u).any() and (s, f) not in again:      # 7 took nine sound pictures of the fast dive for faulty ones on Dec 25; a black or torn part gives far more than 30
                seen.pop((s, f)); n += bad(s, f, f'stands out from its neighbours by {e.max():.0f}')
    return n
def block():
    with lock:
        busy = set().union(*taken.values()) if taken else set()
        for half in (0, 1):
            left = {s: [f for f in q if f % 2 == half and (s, f) not in busy and not os.path.exists(pic(s, f)) and cuts_ready(s, f)] for s, q in need.items() if fails.get(s, 0) < 5}; left = {s: q for s, q in left.items() if q}
            if left: break
            if half == 0 and any(f % 2 == 0 for _, f in busy): return block_odd(busy)
        if not left: return None
        return grab(left)
def block_odd(busy):
    left = {s: [f for f in q if f % 2 and (s, f) not in busy and not os.path.exists(pic(s, f)) and cuts_ready(s, f)] for s, q in need.items() if fails.get(s, 0) < 5}; left = {s: q for s, q in left.items() if q}; return grab(left) if left else None
def grab(left):
    s = max(left, key=lambda k: len(left[k])); q = left[s]; k = 1
    while k < min(B, len(q)) and q[k] == q[k - 1] + 2: k += 1
    taken[threading.get_ident()] = {(s, f) for f in q[:k]}; return s, q[:k]
def whole(half): return all(os.path.exists(pic(s, f)) for s, q in need.items() for f in q if not half or f % 2 == 0)
def worker(i):
    rest = 0
    while not stop() and not (whole(False) and not taken):
        if i >= places() or STATE['disk'] < FULL + 2 or i and (STATE['mem'] < UP or time.time() - STATE['back'] < 60) or time.time() < rest:
            if STATE['disk'] < FULL + 2 and i == 0: say(f'DRAWING STANDS STILL: less than {FULL + 2} GB of disk are free'); time.sleep(50)
            time.sleep(10); continue
        with lock:
            if time.time() - STATE['start'] < 45: wait = True
            else: wait = False; STATE['start'] = time.time()
        if wait: time.sleep(5 + i); continue
        j = block()
        if j is None: time.sleep(10); continue
        s, q = j; t = time.time(); log = open(f'{R}/tmp/final_{s}.log', 'a'); why = ''; ok = set(); low = 0; os.makedirs(f'{OUT}/{s}', exist_ok=True)
        p = subprocess.Popen(['gpu', 'nice', '-n', '5', 'blender', '-b', '--factory-startup', '-t', '8', '--python-exit-code', '3', '-P', 'film/stage.py', '--', s, str(q[0] / FPS), str(q[-1] / FPS), '2', str(W), str(H), str(N), f'{OUT}/{s}'], cwd=R, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True, env={**os.environ, 'WHO': 'insideyou', 'FPS': str(FPS)})
        while True:
            end = p.poll() is not None
            for f in q:
                if f not in ok and os.path.exists(pic(s, f)):
                    w = look(s, f)
                    if w: why = why or 'bad picture'; bad(s, f, w)
                    ok.add(f)
            if end: break
            low = low + 1 if i and STATE['mem'] < BACK else 0
            if stop(): why = 'time is up'
            elif i >= places(): why = 'place given back'
            elif low > 2:
                with lock:
                    if time.time() - STATE['back'] > 60: STATE['back'] = time.time(); why = 'memory is short, place given back'
            elif STATE['disk'] < FULL: why = f'DISK IS FULL (under {FULL} GB free)'
            if why: os.killpg(p.pid, signal.SIGTERM); p.wait(); break
            time.sleep(4)
        n = sum(os.path.exists(pic(s, f)) for f in q)
        with lock: taken.pop(threading.get_ident(), None); fails[s] = 0 if n or why else fails.get(s, 0) + 1
        if not n and not why: rest = time.time() + 60
        say(f'place {i + 1}', s, q[0], q[-1], f'{n} of {len(q)} pictures', why or ('ok' if p.returncode == 0 else f'FAILED code {p.returncode}'), f'{time.time() - t:.0f} s,', f'{(time.time() - t) / max(n, 1):.0f} s each; left for 30: {sum(not os.path.exists(pic(a, f)) for a, b in need.items() for f in b if f % 2 == 0)}, for 60: {sum(not os.path.exists(pic(a, f)) for a, b in need.items() for f in b)}')
# ---- the film ----
lin = lambda x: (x / 255.) ** 2.2
def one(f):
    t = f / FPS; w = {s: path.weight(s, t) for s, (a, b) in path.SCENES.items() if a <= t <= b}; w = {s: v for s, v in w.items() if v > 1e-4}; rd = lambda s: np.asarray(Image.open(pic(s, f)).convert('RGB'))
    if len(w) == 1: return rd(next(iter(w)))
    return (np.clip(sum(lin(rd(s).astype('f4')) * v for s, v in w.items()) / sum(w.values()), 0, 1) ** (1 / 2.2) * 255 + .5).astype('u1')
V = os.environ.get('VERSION', '')                       # VERSION=' v2': a second version beside the first; `python final.py film 60` only joins what is drawn
def film(fps):
    d = FPS // fps; name = f'Inside You 1440p{fps}{V}.mp4'; os.makedirs(f'{R}/film/film', exist_ok=True); os.makedirs(DONE, exist_ok=True); out = f'{R}/film/film/{name}'; T = time.time(); L, D, last = [], [], None; F = list(range(0, COUNT, d)); sheet = []
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', WAV, '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-threads', '16', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', '-t', str(path.END), out], stdin=subprocess.PIPE)
    with ThreadPoolExecutor(8) as ex:
        for i in range(0, len(F), 24):
            for f, im in zip(F[i:i + 24], ex.map(one, F[i:i + 24])):
                p.stdin.write(im.tobytes()); a = im[::16, ::16].astype('f4').mean(2); L.append(a.mean()); D.append(0 if last is None else np.abs(a - last).mean()); last = a
                if f % 60 == 0: sheet.append(Image.fromarray(im).resize((640, 360), Image.LANCZOS))
    p.stdin.close(); assert p.wait() == 0, 'ffmpeg failed'
    D = np.array(D); m = np.array([np.median(np.r_[D[max(1, i - 4):i], D[i + 1:i + 5]]) if i else 0 for i in range(len(D))]); jumps = [(F[i] / FPS, round(float(D[i]), 1), round(float(m[i]), 1)) for i in range(1, len(D)) if D[i] > 1.8 * m[i] + .6]; dl = np.abs(np.diff(L)) / np.array(L[1:]); steps = [(round(F[i + 1] / FPS, 2), round(float(dl[i]), 3)) for i in np.where(dl > .06)[0]]; still = [round(F[i] / FPS, 2) for i in range(1, len(D)) if D[i] < .02]
    q = Image.new('RGB', (640 * 5, 360 * -(-len(sheet) // 5))); [q.paste(x, (640 * (i % 5), 360 * (i // 5))) for i, x in enumerate(sheet)]; q.save(f'{DONE}/whole_{fps}{V}.jpg', quality=88)
    info = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=codec_name,width,height,avg_frame_rate,nb_read_packets,duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout.strip().replace('\n', ' | '); md5 = subprocess.run(['md5sum', out], capture_output=True, text=True).stdout.split()[0]
    for x in os.listdir(DONE):
        if x.startswith(name): os.remove(f'{DONE}/{x}')
    subprocess.run(['split', '-b', '60M', '-d', '-a', '2', out, f'{DONE}/{name}.part'], check=True); parts = sorted(x for x in os.listdir(DONE) if x.startswith(name + '.part')); sums = subprocess.run(['md5sum', *parts], cwd=DONE, capture_output=True, text=True).stdout
    open(f'{DONE}/{name}.md5.txt', 'w').write(f'{md5}  {name}   (whole file, join the parts: cat "{name}".part* > "{name}")\n{sums}')
    txt = f'{name}: {os.path.getsize(out) / 1e6:.0f} MB, {info}\nready {time.strftime("%H:%M:%S")} UTC, whole file on the machine: {out}\njumps: {jumps or "none"}\nsteps of light over 6 %: {steps or "none"}\nstill pictures: {still or "none"}\npictures drawn again: {len(again)}\n'
    open(f'{DONE}/RESULT_{fps}{V}.md', 'w').write(f'# Inside You, final film, {fps} pictures a second\n2560x1440, {N} samples, music B (Astra 6.3, `mix_B3.wav` = mix B2 with the slice sound 0.15 s earlier). Pictures: Blender 5.2.1, scripts in `../film/scripts`.\n\n{txt}'); say('FILM READY', txt.replace('\n', ' ; '), f'{time.time() - T:.0f} s')
# ---- cuts that no picture needs any more ----
def tidy():
    sec = lambda t: 3.40 - 3.50 * float(path.ease(t, 5.35, 6.55)); C = f'{R}/film/spine/cut'; keep = {'x_-00100', 'y_-06500', 'y_+00000'}
    for ax, s, a, b, fn in (('x', 'spine', 5.2, 6.7, sec), ('y', 'branch', 15.5, 18.0, lambda t: float(path.wall(t)))):
        left = {f for f in need[s] if a <= f / FPS <= b and (s, f) not in seen}; want = {f'{ax}_{round(round(fn((f + k) / FPS), 3) * 1000):+06d}' for f in left for k in (0,)} | keep; gone = 0
        c = open(f'{R}/tmp/cuts60.log').read() if os.path.exists(f'{R}/tmp/cuts60.log') else ''
        if 'CUTS 1 DONE' not in c or any(s == x for v in taken.values() for x, _ in v): continue
        for x in os.listdir(C):
            if x.startswith(ax + '_') and x[:-4] not in want: os.remove(f'{C}/{x}'); gone += 1
        if gone: say('tidy:', gone, 'cuts', ax, 'deleted, disk free', round(disk()), 'GB')
def orphans():
    """blocks that an older drawer has started and that still run: theirs, until they end"""
    me = os.path.basename(OUT)
    for l in subprocess.run(['ps', '-eo', 'pid,args'], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r'\s*(\d+) \S*blender .*stage\.py -- (\w+) (\S+) (\S+) (\d+) .*film/' + me + '/', l)
        if m and '/nice' not in l:
            pid, s, a, b, d = m[1], m[2], float(m[3]), float(m[4]), int(m[5]); k = 'old' + pid; taken[k] = {(s, f) for f in range(round(a * FPS), round(b * FPS) + 1, d)}; say('still drawing from before:', s, round(a * FPS), round(b * FPS), 'process', pid)
            def wait(pid=pid, k=k):
                while os.path.exists(f'/proc/{pid}'): time.sleep(3)
                with lock: q = taken.pop(k); [look(s_, f_) and bad(s_, f_, 'left over') for s_, f_ in q if os.path.exists(pic(s_, f_))]
            threading.Thread(target=wait, daemon=True).start()
if __name__ == '__main__':
    if sys.argv[1:2] == ['film']: film(int(sys.argv[2])); sys.exit()
    orphans()
    threading.Thread(target=watch, daemon=True).start(); say('START', {s: len(q) for s, q in need.items()}, 'pictures', W, H, N, 'places', places()); [look(s, f) and bad(s, f, 'left over') for s, q in need.items() for f in q if os.path.exists(pic(s, f))]
    T = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(12)]; time.sleep(6); [t.start() for t in T]; made30 = False; last = 0
    while not stop():
        if not made30 and whole(True) and not any(f % 2 == 0 for v in list(taken.values()) for _, f in v) and not odd_ones(True):
            try: film(30); made30 = True
            except Exception as e: say('FILM 30 FAILED', repr(e)); time.sleep(60)
        if made30 and whole(False) and not taken and not odd_ones(False): break
        if time.time() - last > 300: last = time.time(); tidy()
        time.sleep(5)
    time.sleep(8); say('DRAWING ENDS', 'whole for 60' if whole(False) else 'not whole for 60')
    try:
        if not made30 and whole(True): film(30)
        if whole(False): film(60)
    except Exception as e: say('FILM FAILED', repr(e))
    miss = {s: sum(not os.path.exists(pic(s, f)) for f in q) for s, q in need.items()}; say('ALL DONE' if whole(False) else 'ENDED, missing pictures:', miss)
