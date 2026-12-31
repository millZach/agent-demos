"""While the final is drawn, on the machine that draws it, processor only: every finished picture against the same moment of the rough version Zach approved. What is black, unreadable or in the wrong place is laid aside, so that it is drawn again; if several in a row are like that, our Blender is ended (a full card makes it draw only black from then on) and the drawing goes on in a fresh one.
.venv/bin/python tools/guard.py <folder of the parts> <folder with f_XXXX.jpg, 640x360> [loop=1] [every=30] [log=<file>]     ends by itself when <folder of the parts>/guard_enough exists
A picture is judged only once (guard.json). Laid aside: <folder>/bad/. The same picture at most twice, the third one stays and is named in the report.
If a picture that was drawn again in a fresh Blender comes out the same as before (and is not black), then the picture is right and the judgement too strict: it stays, and the limits of this part move up to what it shows."""
import os
[os.environ.setdefault(k, '1') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')]
import glob, json, shutil, signal, sys, time
import numpy as np, cv2

cv2.setNumThreads(1); a = [q for q in sys.argv[1:] if '=' not in q]; kv = dict(q.split('=', 1) for q in sys.argv[1:] if '=' in q); D, R = a[0].rstrip('/'), a[1]; S = (640, 360)
PART = dict(ridge=(0., 0., 9.9), lake=(9.9, 10.45, 13.15), village=(13.2, 13.75, 16.45), race=(16.4, 16.95, 20.05), ending=(0., 21.15, 28.))          # film second of picture 1, and from when to when nothing else is laid over this part in the film (as in like_rough.py)
LIMIT = dict(ridge=(12., .03), lake=(14., .12), village=(12., .03), race=(12., .03), ending=(12., .03))          # mean difference, share of the picture that may be much too dark; the waves on the lake come out a little differently at 60 a second
soft = lambda v: cv2.GaussianBlur(v.astype(np.float32), (0, 0), 4); KEEP = {}
STATE = f'{D}/guard.json'; seen = json.load(open(STATE)) if os.path.exists(STATE) else {}; row = {}; [LIMIT.__setitem__(q, tuple(v)) for q, v in seen.get('limits', {}).items()]; LOG = kv.get('log', f'{D}/guard.txt')


def say(*w):
    line = time.strftime('%m-%d %H:%M:%S ', time.gmtime()) + ' '.join(str(q) for q in w); print(line, flush=True); open(LOG, 'a').write(line + '\n')


def rough(n):
    if n not in KEEP:
        if len(KEEP) > 40: KEEP.clear()
        v = cv2.imread(f'{R}/f_{min(max(n, 1), 840):04d}.jpg'); KEEP[n] = None if v is None else soft(v)
    return KEEP[n]


def judge(part, k, p):
    """What is wrong with this picture ('' if nothing), and two numbers: mean difference, share of the picture that is much too dark."""
    v = cv2.imread(p)
    if v is None: return 'cannot be read', 0., 0.
    v = soft(cv2.resize(v, S, interpolation=cv2.INTER_AREA)); first, t0, t1 = PART[part]; t = first + (k - 1) / 60; x = t * 30 + 1; n = int(np.floor(x + 1e-6)); two = [q for q in (rough(n), rough(n + 1) if x - n > .25 else None) if q is not None]
    if not two: return '', 0., 0.
    clear = t0 - 1e-6 <= t <= t1 + 1e-6; low, high = (np.minimum.reduce(two), np.maximum.reduce(two)); d = np.maximum(np.maximum(low - v, v - high), 0).max(2); mean = float(d.mean()); dark = float(((low.max(2) - v.max(2)) > 45).mean()); o = np.mean([q.mean() for q in two])
    if v.mean() < .4 * o: return f'far too dark ({v.mean():.0f} instead of {o:.0f})', mean, dark
    if clear and mean > LIMIT[part][0]: return f'another picture (differs by {mean:.0f} of 255)', mean, dark
    if clear and dark > LIMIT[part][1]: return f'{dark * 100:.0f} percent of it much too dark', mean, dark
    return '', mean, dark


def same_again(part, k, p, times):
    """True if the picture drawn again looks like the one that was laid aside before it."""
    a, b = cv2.imread(f'{D}/bad/{part}_{k:04d}_{times}.png'), cv2.imread(p)
    return a is not None and b is not None and a.shape == b.shape and float(np.abs(soft(cv2.resize(a, S, interpolation=cv2.INTER_AREA)) - soft(cv2.resize(b, S, interpolation=cv2.INTER_AREA))).max(2).mean()) < 1.5


def end_blender(part):
    """Ends our own Blenders of this part, and only those: by their number, after reading what they draw."""
    n = 0
    for q in glob.glob('/proc/[0-9]*/cmdline'):
        try: c = open(q, 'rb').read().decode('utf8', 'replace').split('\0')
        except OSError: continue
        if os.path.basename(c[0]) == 'blender' and any(w in (f'to_dir={D}/{part}60', f'dir={D}/{part}60') for w in c): os.kill(int(q.split('/')[2]), signal.SIGTERM); n += 1
    return n


def once():
    many = bad = 0
    for part in PART:
        for p in sorted(glob.glob(f'{D}/{part}60/p_????.png')):
            try: st = os.stat(p)
            except OSError: continue
            key = f'{part}/{p[-8:-4]}'; q = seen.get(key, {}); stamp = round(st.st_mtime, 2)
            if q.get('at') == stamp or time.time() - st.st_mtime < 4: continue
            k = int(p[-8:-4]); wrong, mean, dark = judge(part, k, p); many += 1; times = q.get('bad', 0); seen[key] = dict(at=stamp, bad=times, mean=round(mean, 2), dark=round(dark, 4)); r = row.setdefault(part, []); r.append(bool(wrong)); del r[:-6]
            if not wrong: continue
            if times and not wrong.startswith(('far too dark', 'cannot')) and same_again(part, k, p, times):
                LIMIT[part] = (max(LIMIT[part][0], 1.25 * mean), max(LIMIT[part][1], 1.25 * dark)); seen['limits'] = LIMIT; seen[key]['same'] = wrong; r[:] = []; say(f'{part} picture {k}: {wrong}, but drawn again it came out the same, so it stays; new limits for this part: {LIMIT[part][0]:.0f} of 255 and {LIMIT[part][1] * 100:.0f} percent'); continue
            bad += 1
            if times >= 2: say(f'{part} picture {k}: {wrong}, for the third time, it stays'); seen[key]['stays'] = wrong; continue
            os.makedirs(f'{D}/bad', exist_ok=True); shutil.move(p, f'{D}/bad/{part}_{k:04d}_{times + 1}.png'); [os.remove(s) for s in (f'{D}/small/{part}60/m_{k:04d}.jpg', f'{D}/{part}60/e_{k:04d}.exr', f'{D}/{part}60/d_{k:04d}.png') if os.path.exists(s)]; seen[key].update(bad=times + 1, at=0); say(f'{part} picture {k}: {wrong}; laid aside, it is drawn again')
            if sum(r) >= 3: n = end_blender(part); r.clear(); say(f'{part}: three of the last six were wrong, {n} Blender ended, a fresh one goes on')
    if many: t = STATE + '.part'; json.dump(seen, open(t, 'w')); os.replace(t, STATE)
    return many, bad


if __name__ == '__main__':
    while True:
        t = time.time(); n, b = once()
        if n: m = [q['mean'] for q in seen.values() if 'mean' in q and q.get('at')]; print(f'{n} judged, {b} wrong; so far {len(m)}, mean difference {np.median(m):.2f}, at most {max(m):.2f}, {time.time() - t:.0f} s', flush=True)
        if not int(kv.get('loop', 0)) or (os.path.exists(f'{D}/guard_enough') and not n): break
        time.sleep(float(kv.get('every', 30)))
    m = [(q['mean'], k) for k, q in seen.items() if 'mean' in q and q.get('at')]; P_ = [q for q in seen.values() if 'mean' in q]; m and say(f'{len(m)} pictures judged, mean difference {np.median([v for v, _ in m]):.2f}, the largest: ' + ', '.join(f'{k} {v:.1f}' for v, k in sorted(m)[-5:]) + f'; laid aside {sum(q["bad"] for q in P_)}, still wrong {sum("stays" in q for q in P_)}, right after all {sum("same" in q for q in P_)}')
