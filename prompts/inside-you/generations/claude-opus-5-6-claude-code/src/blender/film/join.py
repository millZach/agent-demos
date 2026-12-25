"""join.py <frames dir> <out dir> [first last step]: dissolves the scenes into one numbered row of pictures (path.weight), says what is missing and measures jumps.
   Pictures: <frames dir>/<scene>/<frame>.png. FPS from the environment (24). In the end: python join.py film <frames> <sound.wav or -> <out.mp4>  makes the video."""
import sys, os, subprocess, numpy as np; from concurrent.futures import ThreadPoolExecutor; from PIL import Image
imread = lambda p: np.asarray(Image.open(p).convert('RGB')); imwrite = lambda p, a, compress_level=2: Image.fromarray(a).save(p, compress_level=compress_level)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import path; FPS = float(os.environ.get('FPS', 24)); N = round(path.END * FPS)
if sys.argv[1] == 'film':
    src, wav, out = sys.argv[2:5]; step = int(os.environ.get('STEP', 1)); a = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS / step), '-i', f'{src}/%05d.png'] + ([] if wav == '-' else ['-i', wav, '-c:a', 'aac', '-b:a', '256k']) + ['-c:v', 'libx264', '-crf', os.environ.get('CRF', '15'), '-preset', 'slow', '-threads', '8', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', '-t', str(path.END), out]; subprocess.run(a, check=True); print(out, os.path.getsize(out) // 1000, 'kB'); sys.exit()
src, out = sys.argv[1:3]; a, b, step = (int(x) for x in (sys.argv[3:6] or (0, N - 1, 1))); os.makedirs(out, exist_ok=True); lack = []
lin = lambda x: (x / 255.) ** 2.2
def one(f):
    t = f / FPS; w = {s: path.weight(s, t) for s, (p, q) in path.SCENES.items() if p <= t <= q}; w = {s: v for s, v in w.items() if v > 1e-4}; have = {s: v for s, v in w.items() if os.path.exists(f'{src}/{s}/{f:05d}.png')}
    if set(have) != set(w): lack.append((f, sorted(set(w) - set(have))))
    if not have: return f, None
    im = sum(lin(imread(f'{src}/{s}/{f:05d}.png')[..., :3].astype('f4')) * v for s, v in have.items()) / sum(have.values()); im = (np.clip(im, 0, 1) ** (1 / 2.2) * 255 + .5).astype('u1'); imwrite(f'{out}/{(f - a) // step:05d}.png', im, compress_level=2); return f, im[::4, ::4].mean(2)
with ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(one, range(a, b + 1, step)) if r[1] is not None]
print(len(R), 'pictures joined; missing:', lack[:12], '...' if len(lack) > 12 else '', len(lack)); L = np.array([r[1].mean() for r in R]); D = np.array([np.abs(R[i][1] - R[i - 1][1]).mean() for i in range(1, len(R))])
if len(D) > 8:                                                              # a jump: much more change than the pictures before and after
    m = np.array([np.median(np.r_[D[max(0, i - 4):i], D[i + 1:i + 5]]) for i in range(len(D))]); k = np.where((D > 1.8 * m + .6))[0]; print('jumps:', [(R[i + 1][0], round(R[i + 1][0] / FPS, 2), round(float(D[i]), 1), round(float(m[i]), 1)) for i in k[:20]]); dl = np.abs(np.diff(L)) / L[1:]; k = np.where(dl > .06)[0]; print('steps of light over 6 %:', [(R[i + 1][0], round(R[i + 1][0] / FPS, 2), round(float(dl[i]), 3)) for i in k[:20]]); print('still pictures:', [R[i + 1][0] for i in np.where(D < .05)[0]][:20])
