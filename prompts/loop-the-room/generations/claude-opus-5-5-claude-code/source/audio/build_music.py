# The racer's songs from the takes: silence off both ends, all equally loud (-14 LUFS, a plain turn of the volume), small enough to download. Writes game/assets/music/ with songs.json.
# usage: python audio/build_music.py     Needs ffmpeg and numpy.
import json, os, re, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'game', 'assets', 'music'); SR = 44100; os.makedirs(OUT, exist_ok=True)
TAKE = {}                                            # song: take, when it is not 1
QUIET = {'tin_can_drag_strip': dict(keep=6.0, lift=6)}  # an opening far below the rest: keep this many seconds before the band comes in (4 bars at 160 BPM), and lift it by this many dB
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
def lufs(x): return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=x.tobytes(), capture_output=True).stderr.decode())[-1])
songs = []
for s in json.load(open(os.path.join(HERE, 'music_list.json'), encoding='utf-8'))['songs']:
    n = s['name']; x = load(os.path.join(HERE, 'music_raw', f'{n}_{TAKE.get(n, 1)}.mp3')); w = SR // 100; e = 20 * np.log10(np.sqrt((x[:len(x) // w * w].reshape(-1, w * 2) ** 2).mean(1)) + 1e-9)
    on = np.nonzero(e > -46)[0]; a, b = max(0, on[0] * w - SR // 50), min(len(x), (on[-1] + 1) * w + SR // 4)
    if n in QUIET:
        q = QUIET[n]; smooth = np.convolve(e, np.ones(50) / 50, 'valid'); band = int(np.nonzero(smooth > np.median(e) - 3)[0][0])            # roughly where the band comes in
        k = band - 60 + int(np.argmax(np.diff(e[band - 60:band + 80]))) + 1; at = k * w                                                          # its first hit
        g = np.full(len(x), 1.0, np.float32); up = 10 ** (q['lift'] / 20); g[:at - SR // 50] = up; g[at - SR // 50:at] = np.linspace(up, 1, SR // 50); x *= g[:, None]; a = int(at - q['keep'] * SR - SR // 100); print(f'  {n}: band in at {at / SR:.2f} s, starts at {a / SR:.2f} s')
    x = x[a:b]; f = SR // 200; x[:f] *= np.linspace(0, 1, f)[:, None]; f = SR // 5; x[-f:] *= np.linspace(1, 0, f)[:, None]
    before = lufs(x); x *= 10 ** ((-14 - before) / 20); peak = 20 * np.log10(np.abs(x).max())
    p = os.path.join(OUT, n + '.mp3'); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'alimiter=limit=0.84:attack=2:release=60:level=disabled', '-c:a', 'libmp3lame', '-b:a', '160k', '-map_metadata', '-1', p], input=x.astype(np.float32).tobytes(), check=True)
    print(f'{n}: {len(x) / SR:.1f} s, {before:.1f} -> -14 LUFS, peak {peak:.1f} dB, {os.path.getsize(p) / 1e6:.2f} MB'); songs.append(dict(title=s['title'], file=n + '.mp3'))
json.dump(songs, open(os.path.join(OUT, 'songs.json'), 'w'), indent=1)
