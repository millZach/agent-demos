"""beam2.py <round> <tries per start> <keep> <file with starts (one line of settings each)> : settings for one round of sim2, from starts whose earlier rounds are already good.
The program runs up to this round once per start and then branches (tree= in sim2.cpp), so a try costs only the seconds of its own round. Env: J (programs at once), SEED, OUT, TOP (use only the first starts), RG<round>=lo,hi (place of the arm at the hit), KEEPALL=1 (keep the best of every start).
Up to round 9 every ball has to be in the track. From round 10 on the track is full: there the rest has to stand at its end, ball touching ball (loose = balls behind a gap of more than 3 mm in the chain that starts at the pin)."""
import sys, os, re, random, subprocess, shutil
R, N, B = map(int, sys.argv[1:4]); ST = [l.strip() for l in open(sys.argv[4]) if l.strip()][:int(os.environ.get('TOP', 99))]; J = int(os.environ.get('J', 14)); OUT = os.environ.get('OUT', f'r{R}.txt'); rng = random.Random(int(os.environ.get('SEED', 1)))
OLD = {5: 17.025, 6: 20.048, 7: 23.029, 8: 25.615, 9: 28.035, 10: 30.679, 11: 33.048, 12: 36.002, 13: 38.9958}; TK = {5: 17, 6: 20, 7: 23, 8: 25.5, 9: 28, 10: 30.69, 11: 33.06, 12: 36.012, 13: 39}
RG = {5: (.85, 1.25), 6: (1.5, 2.4), 7: (2.2, 4.2), 8: (3.2, 4.3), 9: (1.8, 4.3), 10: (5.4, 6.08), 11: (5.2, 6.08), 12: (5.0, 6.08), 13: (4.0, 4.7)}[R]
if f'RG{R}' in os.environ: RG = tuple(float(v) for v in os.environ[f'RG{R}'].split(','))
TR = tuple(float(v) for v in os.environ.get('TR', '0,0').split(','))      # aim this much later or earlier
MR = tuple(float(v) for v in os.environ.get('MR', '10,34').split(','))      # motor
DR = tuple(float(v) for v in os.environ.get('DR', '.4,3').split(','))      # outward pull
def draw():
    q = str(R); u = rng.uniform; S = {'AH' + q: round(u(.012, .035), 4), 'G' + q: round(u(*RG), 3), 'D' + q: round(u(.05, .65), 3) if rng.random() > .2 else 0, 'S' + q: round(u(.6, 1.2), 3) if rng.random() > .4 else 1, 'MT' + q: round(u(6, 27), 1)}
    if R >= 10: S.update({'TK' + q: round(TK[R] + u(*TR), 3), 'GU' + q: round(u(.012, .045), 4), 'TH' + q: .4, 'GX' + q: 6.17, 'E' + q: round(u(.3, 2.5), 2) if rng.random() > .25 else 0, 'MT' + q: round(u(*MR), 1), 'D' + q: round(u(*DR), 3)})
    return ' '.join(f'{k}={v}' for k, v in S.items())
T = f'/tmp/tree{os.getpid()}'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); procs = []; tries = []
for a, s in enumerate(ST):
    L = []
    for b in range(N): e = draw(); d = f'{T}/{a}_{b}'; L.append(d + ' ' + e); tries.append((d, a, s + ' ' + e))
    open(f'{T}/{a}.txt', 'w').write('\n'.join(L) + '\n')
par = min(len(ST), max(1, J // 3)); jobs = max(1, J // par); run = []
for a, s in enumerate(ST):
    while len([p for p in run if p.poll() is None]) >= par: 
        try: [p for p in run if p.poll() is None][0].wait(.3)
        except subprocess.TimeoutExpired: pass
    run.append(subprocess.Popen(['./bin/sim2', f'{T}/m{a}', str(TK[R] + max(0, TR[1]) + .45), 'table.txt', '35.9', 'nodump=1', f'tree={T}/{a}.txt', f'from={R}', f'jobs={jobs}'] + s.split(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
for p in run: p.wait()
res = []
for d, a, s in tries:
    try: r = open(d + '/rounds.txt').read().split('\n')[0].split(); g = open(d + '/log.txt').read(); ap = open(d + '/apart.txt').read().split('\n')[0].split(); loose = int(ap[5])
    except OSError: continue
    if len(r) < 10 or int(r[0]) != R: continue
    v = dict(zip(r[2::2], r[3::2])); t = float(r[1]); late = 'late' in g; gap = float(re.search(r'gap=([\d.]+)', g).group(1)); fs = float(re.search(r'Fspike=([\d.]+)', g).group(1)); off = t - OLD[R]; rest = int(v['rest']); track = int(v['track']); gm = float(v['gapmax_mm']); tip = float(v['tipgap_mm'])
    sc = (rest if R < 10 else .02 * max(0, 350 - track) + .25 * loose + .02 * gm) + 3 * late + 12 * max(0, abs(off) - .05) + .4 * abs(off) + (2 if tip > .3 else 0) + (max(0, -tip - .3) * 2) + 50 * (int(ap[-3]) > 0)
    res.append((sc, track, rest, loose, gm, late, off, gap, tip, fs, a, s))
res.sort(key=lambda x: x[0]); shutil.rmtree(T, ignore_errors=True); print(f'round {R}: {len(res)} of {len(tries)} tries' + (f', clean {sum(x[2] == 0 and not x[5] for x in res)}' if R < 10 else ''), flush=True)
keep, seen = [], {}
for x in res:
    if seen.get(x[10], 0) >= int(os.environ.get('PER', 3)): continue
    seen[x[10]] = seen.get(x[10], 0) + 1; keep.append(x)
    if len(keep) == B: break
for x in keep: print('  forced before' if x[0] > 50 else '', end=''); print('  score %6.2f track %d outside %d loose %d gapmax %.1f mm %s time %+.3f gap %.2f tip %+.2f mm pin %.1f N start %d' % (*x[:5], 'LATE' if x[5] else '', *x[6:11]), '|', ' '.join(k for k in x[11].split() if re.match(rf'[A-Z]+{R}=', k)), flush=True)
open(OUT, 'w').write('\n'.join(x[11] for x in keep) + '\n')
