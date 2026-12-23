"""The rough film with the real parts: python3 lead/rough.py <out folder in out/> <fps> <res> <spp> <jobs at once> [only these pieces]
Splits the film into short pieces that can be stopped and started again, longest first; a piece that fails is tried once more; then one mp4 without sound.
NOISE=.02 sets how clean each picture must be (.03 without it). PIECE=50 sets the most pictures one job may draw. ORDER=1 draws in the order the pieces are named."""
import sys, subprocess, os, glob, math, time
from concurrent.futures import ThreadPoolExecutor
O, fps, res, spp, n = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5]); only = sys.argv[6:]
os.chdir('/root/work/lastminute'); os.makedirs(f'out/{O}', exist_ok=True)
P = dict(roof=(0, 4.6, 2), fall=(4.6, 7.86, 1), well=(7.86, 15.9, 3), swap=(15.9, 24.1, 3), years=(24.1, 31.9, 3), dive=(31.9, 35.4, 1), stone=(35.4, 37.7, 1), rise=(37.7, 40.1, 1), new=(40.1, 48.4, 3), up=(48.4, 51.8, 1), tick=(51.8, 56.0, 1), midnight=(56.0, 60.0, 2))
J = []
for k, (a, b, m) in P.items():
    if only and k not in only: continue
    f0, f1 = math.ceil(a * fps - 1e-6), math.ceil(b * fps - 1e-6)
    if os.environ.get('PIECE'): m = math.ceil((f1 - f0) / int(os.environ['PIECE']))
    for i in range(m): J.append((k, f0 + (f1 - f0) * i // m, f0 + (f1 - f0) * (i + 1) // m))
def have(j): return sum(os.path.exists(f'out/{O}/{f:05d}.jpg') for f in range(j[1], j[2]))
def run(j):
    k, a, b = j
    for go in range(2):
        if have(j) == b - a: return
        t = time.time(); log = f'out/{O}/log_{k}_{a:05d}.txt'
        c = subprocess.run(f'tools/b src/film.py -- --t0 {(a - .25) / fps:.6f} --t1 {(b - .25) / fps:.6f} --fps {fps} --res {res} --spp {spp} --noise {os.environ.get("NOISE", ".03")} --out out/{O} > {log} 2>&1', shell=True).returncode
        bad = [l for l in open(log, errors='replace') if 'STAND-IN' in l or 'Error' in l]; print(f'[rough] {k} {a}-{b}: {have(j)} of {b - a} pictures, {time.time() - t:.0f} s, exit {c}' + (' ' + bad[0][:200].strip() if bad else ''), flush=True)
J.sort(key=lambda j: only.index(j[0]) if only and os.environ.get('ORDER') else j[1] - j[2]); t0 = time.time()
with ThreadPoolExecutor(n) as ex: list(ex.map(run, J))
N = sorted(glob.glob(f'out/{O}/*.jpg')); print(f'[rough] {len(N)} pictures in {(time.time() - t0) / 60:.1f} min', flush=True)
if not only:
    miss = [f for f in range(60 * fps) if not os.path.exists(f'out/{O}/{f:05d}.jpg')]; print('[rough] missing', len(miss), miss[:20], flush=True)
    if not miss: subprocess.run(f'nice -n 10 ffmpeg -y -loglevel error -framerate {fps} -i out/{O}/%05d.jpg -vf scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:v libx264 -crf 20 -preset medium -threads 12 -movflags +faststart out/{O}.mp4', shell=True); print('[rough] film', os.path.getsize(f'out/{O}.mp4') / 1e6, 'MB', flush=True)
