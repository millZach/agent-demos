"""Beat-matched edits that make a take fit the picture. Every splice lands 12 ms before a beat, so the hits stay whole.
Usage: python3 tools/finals.py <music_dir> <out_dir> <name=recipe key ...>   e.g. A=A C=C2 D=D2"""
import os, subprocess, sys, wave
import numpy as np
from scipy.signal import butter, sosfilt
from check_music import load, offset, SR, BEAT
# late: beats to cut from the front. copy: (to_beat, from_beat, beats), always 16 beats (one 4-bar phrase) apart so the chords match.
# jump: (beat, n) drops n beats there and pulls the rest of the track forward.
# stop: thin the bar before the drop and silence its last beat.
RECIPES = {
    'A': dict(late=2, copy=[(126, 110, 2)], stop=True),
    'B3': dict(jump=(61, 2), copy=[(126, 110, 2)]),
    'C2': dict(),
    'D2': dict(late=2, copy=[(54, 38, 6), (122, 106, 6)]),
}
PLAIN = dict(stop=False)
B = lambda k: int(round((k * BEAT - .012) * SR))
def stereo(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
def main(src, out, jobs):
    os.makedirs(out, exist_ok=True); zero = offset(load('out/beat.wav')); X = int(.010 * SR); N = 60 * SR
    for job in jobs:
        name, key = job.split('='); rc = RECIPES.get(key, PLAIN); x = stereo(f'{src}/{key}.mp3')
        cut = int(round((offset(load(f'{src}/{key}.mp3')) - zero + rc.get('late', 0) * BEAT) * SR))
        x = np.r_[x[cut:] if cut >= 0 else np.r_[np.zeros((-cut, 2)), x], np.zeros((N, 2))][:N]
        if 'jump' in rc:
            at, n = rc['jump']; a, b = B(at), B(at + n); tail = x[b:]; g = np.linspace(0, 1, X)[:, None]
            y = np.r_[x[:a], tail, np.zeros((b - a, 2))][:N]; y[a:a + X] = x[a:a + X] * (1 - g) + tail[:X] * g; x = y
        raw = x.copy()
        for to, fr, n in rc.get('copy', []):
            a, b, s = max(B(to), 0), min(B(to + n), N), B(fr) + max(-B(to), 0); seg = raw[s:s + b - a]
            g = np.ones(b - a)
            if a > 0: g[:X] = np.linspace(0, 1, X)
            if b < N: g[-X:] = np.linspace(1, 0, X)
            x[a:b] = x[a:b] * (1 - g)[:, None] + seg * g[:, None]
        if rc.get('stop'):
            a, m, d = B(60), B(63), B(64); hp = sosfilt(butter(4, 320, 'high', fs=SR, output='sos'), x[a - SR:d], axis=0)[SR:]
            g = np.clip(np.linspace(0, 2, d - a), 0, 1)[:, None]; bar = x[a:d] * (1 - g) + hp * g
            f = np.ones(d - a); f[m - a:] = np.exp(-np.arange(d - m) / SR / .045); x[a:d] = bar * f[:, None]
        x[:int(.002 * SR)] *= np.linspace(0, 1, int(.002 * SR))[:, None]; x[-int(.006 * SR):] *= np.linspace(1, 0, int(.006 * SR))[:, None]
        with wave.open(f'{out}/{name}.wav', 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x * .9, -1, 1) * 32767).astype('<i2').tobytes())
        print(f'{name} from {key}: cut {cut / SR * 1000:+.0f} ms', flush=True)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3:])
