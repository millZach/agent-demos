"""py/bin/python lead/progress.py [--once]    how far the final is: pictures done, measured seconds a picture in every scene, the expected end. Without --once it keeps running and prints a line only at 100 pictures, at every further tenth, at a fault, when nothing has come for 12 minutes, and at the end."""
import os, re, sys, glob, time, math
os.chdir('/root/work/lastminute'); D = 'out/final'; once = '--once' in sys.argv; PT = lambda t: time.strftime('%H:%M', time.gmtime(t - 8 * 3600))
CUT = dict(roof=(0, 276), fall=(276, 472), well=(472, 954), swap=(954, 1446), years=(1446, 1914), dive=(1914, 2124), stone=(2124, 2262), rise=(2262, 2406), new=(2406, 2904), up=(2904, 3108), tick=(3108, 3360), midnight=(3360, 3600))
GUESS = dict(roof=8, fall=10, well=13, swap=11, years=20, dive=12, stone=8, rise=9, new=12, up=10, tick=8, midnight=8)      # seconds a picture on the second machine, from the test pictures and a little for full cards
def look():
    F = {int(os.path.basename(p)[:5]): os.path.getmtime(p) for p in glob.glob(f'{D}/[0-9]*.jpg')}; S = {}
    for p in glob.glob(f'{D}/log_*.txt'):
        k = os.path.basename(p).split('_')[1]
        for m in re.finditer(r'\[render\] \S+/(\d{5}) ([\d.]+) s, peak memory ([\d.]+)', open(p, errors='replace').read()): S.setdefault(k, []).append((float(m[2]), float(m[3])))
    return F, S
def faults():
    B = []
    for p in sorted(glob.glob('out/final_*.log')):
        for l in open(p, errors='replace'):
            if re.search(r'exit [1-9]|Error|STAND-IN|out of memory|Traceback', l): B.append(l.strip()[:220])
    return B
def text():
    F, S = look(); now = time.time(); n = len(F); t20 = sum(m > now - 1200 for m in F.values()); first = min(F.values()) if F else now; span = min(1200, max(60, now - first)); rate = t20 / span * 60
    work = sum((b - a - sum(a <= f < b for f in F)) * (sum(x for x, _ in S[k]) / len(S[k]) if len(S.get(k, [])) > 4 else GUESS[k]) for k, (a, b) in CUT.items())      # seconds of drawing that are left
    done = sum(sum(x for x, _ in v) for v in S.values()); speed = max(.2, sum(x for v in S.values() for x, _ in v) / max(60, now - first))                              # how many pictures were being drawn at once, on average
    left = work * 1.12 / speed; per = ', '.join(f'{k} {sum(x for x, _ in v) / len(v):.0f}' for k, v in sorted(S.items(), key=lambda q: CUT[q[0]][0]))
    return n, f'{PT(now)} {n} of 3600 pictures, {done / max(1, sum(map(len, S.values()))):.1f} s a picture, {rate:.1f} a minute over the last {span / 60:.0f} min, {speed:.1f} at once; {work / 3600:.1f} slot-hours left, end about {PT(now + left)} | seconds by scene: {per} | most memory {max([m for v in S.values() for _, m in v] or [0]):.1f} GB'
n, t = text(); print(t, flush=True)
if once: print('\n'.join(faults()[-6:]) or 'no faults'); sys.exit()
seen = set(faults()); marks = [100] + list(range(360, 3601, 360)); marks = [m for m in marks if m > n]; last, when = n, time.time(); told = 0
while True:
    time.sleep(15); n = len(glob.glob(f'{D}/[0-9]*.jpg'))
    for l in faults():
        if l not in seen: seen.add(l); print('FAULT', l, flush=True)
    if n != last: last, when, told = n, time.time(), 0
    elif time.time() - when > 720 and not told: told = 1; print(f'{PT(time.time())} NOTHING NEW for 12 minutes, {n} pictures', flush=True)
    if marks and n >= marks[0]: marks = [m for m in marks if m > n]; print(text()[1], flush=True)
    if n >= 3600: print('ALL PICTURES ARE THERE', flush=True); break
