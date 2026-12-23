"""Finished film from the raw pictures: colour, glow, grain, then the video with sound. Runs on the processor.
nice -n 10 py/bin/python lead/encode.py <folder in out/> <sound.wav> <result name> [--fps 60] [--step 1] [--jobs 20] [--from 0 --to 3600] [--also1080]
Reads out/<folder>/00000.exr ..., checks every one, and writes out/<result>.mp4 (and out/<result>_1080p.mp4 for X)."""
import sys, os, subprocess, argparse, time, json, math, types, numpy as np, cv2
from multiprocessing import Pool
a = argparse.ArgumentParser(); a.add_argument('folder'); a.add_argument('sound'); a.add_argument('name'); a.add_argument('--fps', type=int, default=60); a.add_argument('--step', type=int, default=1); a.add_argument('--jobs', type=int, default=20); a.add_argument('--from', dest='f0', type=int, default=0); a.add_argument('--to', dest='f1', type=int, default=3600)
a.add_argument('--also1080', action='store_true'); a.add_argument('--crf', type=float, default=15); a = a.parse_args(); os.chdir('/root/work/lastminute'); sys.path[:0] = ['src']; import post
G = json.load(open('out/grade.json'))                                      # exposure, contrast and colour for every frame, written by lead/grade_table.py
cv2.setNumThreads(1)
def one(f):
    p = f'out/{a.folder}/{f:05d}.exr'
    try: x = post.read(p)
    except Exception as e: return f, None, f'{p}: {e}'
    if not np.isfinite(x).all(): x = np.nan_to_num(x, posinf=100.)
    ev, pw, sa = G[f]; y = post.finish(x, ev, f, power=pw, sat=sa); h, w = y.shape[:2]; n = np.random.default_rng(77000 + f).random((h, w, 1), np.float32) - .5      # a hidden half step of noise against steps in dark skies
    big = np.clip(y * 255 + .5 + n, 0, 255).astype(np.uint8); small = np.clip(cv2.resize(y, (1920, 1080), interpolation=cv2.INTER_AREA) * 255 + .5 + n[:1080, :1920], 0, 255).astype(np.uint8) if a.also1080 and w > 1920 else None
    return f, (big, small, float(y.mean() * 255)), None
def ff(w, h, out, crf, cap=()): return subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(a.fps), '-i', '-', '-i', a.sound, '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(crf), *cap, '-tune', 'film', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-g', str(a.fps), '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-movflags', '+faststart', '-threads', '12', '-t', f'{(a.f1 - a.f0) / 60:.6f}', out], stdin=subprocess.PIPE)
F = list(range(a.f0, a.f1, a.step)); T = time.time(); P = S = None; mean = []; bad = []
with Pool(a.jobs) as pool:
    for f, r, e in pool.imap(one, F, chunksize=2):
        if r is None: bad.append(f); print('[encode] UNREADABLE', e, flush=True); r = last
        last = r; b, s, m = r; mean.append(m)
        if P is None:
            P = ff(b.shape[1], b.shape[0], f'out/{a.name}.mp4', a.crf); S = ff(1920, 1080, f'out/{a.name}_1080p.mp4', a.crf + 1, ('-maxrate', '24M', '-bufsize', '36M')) if s is not None else None      # X takes up to 25 Mbit/s
        P.stdin.write(b.tobytes()); S.stdin.write(s.tobytes()) if S else None
        if len(mean) % 300 == 0: print(f'[encode] {len(mean)} of {len(F)}, {time.time() - T:.0f} s', flush=True)
for q in (P, S):
    if q: q.stdin.close(); print('[encode] ffmpeg exit', q.wait(), flush=True)
mean = np.array(mean); j = np.abs(np.diff(mean)); w = np.argsort(-j)[:8]; print('[encode] largest steps in brightness from one picture to the next (time, steps of 255):', ', '.join(f'{F[i + 1] / 60:.2f}: {mean[i + 1] - mean[i]:+.1f}' for i in w)); print('[encode] unreadable', bad)
