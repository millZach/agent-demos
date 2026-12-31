"""The finished file itself, as Zach gets it, against the rough version Zach approved. Decodes the film once, small, and says: how many pictures and seconds, how loud, whether a picture is black, frozen, flashes, or is not the picture that belongs there; lays out a sheet (left rough, right final).
.venv/bin/python tools/file_check.py <film.mp4> <folder with f_XXXX.jpg, the rough version, 30 a second> <report.txt> <sheet.jpg> [want=1680] [fps=60]
Processor only, about half a minute for the final. Ends with "FINE" or with what stands out."""
import os
[os.environ.setdefault(k, '1') for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')]
import re, subprocess, sys
import numpy as np, cv2, imageio_ffmpeg

cv2.setNumThreads(2); F = imageio_ffmpeg.get_ffmpeg_exe(); film, R, report, sheet = sys.argv[1:5]; kv = dict(q.split('=') for q in sys.argv[5:]); want, fps = int(kv.get('want', 1680)), int(kv.get('fps', 60)); W, H = 640, 360; lines = []; bad = []
soft = lambda v: cv2.GaussianBlur(v.astype(np.float32), (0, 0), 4)
def say(*w): line = ' '.join(str(q) for q in w); print(line, flush=True); lines.append(line)


info = subprocess.run([F, '-hide_banner', '-i', film], capture_output=True, text=True).stderr
for q in re.findall(r'Stream #.*|Duration: [^,]*', info): say(q.strip()[:170])
say(f'{os.path.getsize(film) / 1e6:.0f} MB')
snd = subprocess.run([F, '-hide_banner', '-nostats', '-i', film, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[-1]
loud = re.findall(r'I:\s*(-?[\d.]+) LUFS', snd); peak = re.findall(r'Peak:\s*(-?[\d.inf]+) dBFS', snd); say(f'sound: {loud[0] if loud else "?"} LUFS, highest point {peak[0] if peak else "?"} dBTP')
if not loud or not -19 < float(loud[0]) < -13: bad.append('the loudness is not about -16 LUFS')

rough = {}
def r_(n):
    if n not in rough:
        if len(rough) > 8: rough.pop(min(rough))
        v = cv2.imread(f'{R}/f_{min(max(n, 1), 840):04d}.jpg'); rough[n] = v
    return rough[n]


p = subprocess.Popen([F, '-loglevel', 'error', '-i', film, '-an', '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE); k = 0; old = None; mean, dark, light, step, own, rown, rstep = [], [], [], [], [], [], []; show = []; every = max(1, want // 40)
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    k += 1; v = np.frombuffer(b, np.uint8).reshape(H, W, 3); x = (k - 1) / fps * 30 + 1; n = int(np.floor(x + 1e-6)); two = [r_(n)] + ([r_(n + 1)] if x - n > .25 else []); s = soft(v); q = [soft(w) for w in two]; low, high = np.minimum.reduce(q), np.maximum.reduce(q)
    mean.append(float(np.maximum(np.maximum(low - s, s - high), 0).max(2).mean())); dark.append(float((low.max(2) - s.max(2) > 45).mean())); light.append(float((s.max(2) - high.max(2) > 45).mean())); own.append(float(v.mean())); rown.append(float(np.mean([w.mean() for w in two])))
    step.append(0. if old is None else float(np.abs(v.astype(np.int16) - old).mean())); old = v.astype(np.int16)
    a_, b_ = (r_(n - 1), r_(n)) if x - n < .25 else (r_(n), r_(n + 1)); rstep.append(float(np.abs(a_.astype(np.int16) - b_).mean()))
    if (k - 1) % every == 0: show.append((k, np.hstack([two[0], v])))
p.wait(); mean, dark, light, step, own, rown = (np.array(q) for q in (mean, dark, light, step, own, rown)); t = lambda i: f'picture {i + 1} ({i / fps:.2f} s)'
say(f'{k} pictures, {k / fps:.3f} s'); k == want or bad.append(f'{k} pictures instead of {want}')

say(f'against the rough version: mean difference {np.median(mean):.2f} of 255 (at most {mean.max():.2f} at {t(int(mean.argmax()))}); much too dark at most {dark.max() * 100:.1f} percent ({t(int(dark.argmax()))}), much too bright at most {light.max() * 100:.1f} percent ({t(int(light.argmax()))})')
for i in np.flatnonzero((mean > 9) | (dark > .08) | (light > .08))[:15]: bad.append(f'{t(i)} looks different from the rough version: mean {mean[i]:.1f}, {dark[i] * 100:.0f} percent too dark, {light[i] * 100:.0f} percent too bright')
for i in np.flatnonzero(own < .4 * rown)[:15]: bad.append(f'{t(i)} is far too dark ({own[i]:.0f} instead of {rown[i]:.0f})')
rs = np.array(rstep); u = np.array([np.median(step[max(1, i - 8):i + 9]) for i in range(len(step))])          # rs: how far the rough version itself moves on from here in one of its own pictures, u: the usual step around this picture
still = np.flatnonzero(step[1:] < .3 * u[1:]) + 1; say(f'from one picture to the next: {np.median(step[1:]):.2f} of 255 as a rule, at least {(step[1:] / (u[1:] + 1e-6)).min():.2f} of what is usual around it ({t(int((step[1:] / (u[1:] + 1e-6)).argmin()) + 1)})')
if len(still): bad.append(f'{len(still)} pictures stand still, the first is {t(int(still[0]))}')
out = np.maximum(np.maximum(np.minimum(own[:-2], own[2:]) - own[1:-1], own[1:-1] - np.maximum(own[:-2], own[2:])), 0); g = np.array([np.median(np.abs(np.diff(own))[max(0, i - 8):i + 9]) for i in range(len(out))]); jump = np.flatnonzero((out > .3) & (out > 5 * (g + .04))) + 1; say(f'brightness: a picture is lighter or darker than both its neighbours by at most {out.max():.2f} of 255 ({t(int(out.argmax()) + 1)})')
for i in jump[:10]: bad.append(f'{t(i)} flashes ({out[i - 1]:.2f} of 255 beyond its neighbours)')
same = np.arange(0, k, max(1, fps // 30)); e = (own - rown)[same]; w = np.array([np.median(e[max(0, i - 4):i + 5]) for i in range(len(e))]); say(f'brightness against the rough version: {np.median(e):+.2f} of 255 as a rule, leaves its own line by at most {np.abs(e - w).max():.2f} ({t(int(same[np.abs(e - w).argmax()]))})')
for i in np.flatnonzero(np.abs(e - w) > 1.)[:10]: bad.append(f'{t(int(same[i]))} is {abs(e[i] - w[i]):.1f} of 255 {"lighter" if e[i] > w[i] else "darker"} than it should be beside the rough version')
hop = np.flatnonzero((step[1:] > 2.2 * (u[1:] + .15)) & (step[1:] > 1.2 * rs[1:] + 1.)) + 1; [bad.append(f'{t(i)} hops: {step[i]:.1f} of 255 from the one before, {u[i]:.1f} around it, {rs[i]:.1f} in the rough version') for i in hop[:10]]

tile = []
for i, v in show: v = v.copy(); [cv2.putText(v, f'{(i - 1) / fps:.2f} s   left rough, right final', (8, 22), 0, .55, c, w, cv2.LINE_AA) for c, w in (((0, 0, 0), 4), ((255, 255, 255), 1))]; tile.append(cv2.resize(v, (960, 270), interpolation=cv2.INTER_AREA))
tile += [np.zeros_like(tile[0])] * (-len(tile) % 3); half = (len(tile) + 5) // 6 * 3
for i, part in enumerate((tile[:half], tile[half:])):
    if part: cv2.imwrite(sheet.replace('.jpg', f'_{i + 1}.jpg'), np.vstack([np.hstack(part[j:j + 3]) for j in range(0, len(part), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
say('FINE' if not bad else f'STANDS OUT ({len(bad)}):'); [say('  ', q) for q in bad]; open(report, 'w').write('\n'.join(lines) + '\n')
