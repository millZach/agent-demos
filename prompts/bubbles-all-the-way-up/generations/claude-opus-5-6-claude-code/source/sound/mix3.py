"""A3 = A2 with the four changes of design3.py.  python mix3.py   -> out/A3.wav, phone/A3.mp3, twice_A3.mp3, look/sounds3.wav. Same music, same level. Wherever nothing changed the samples of A2.wav are taken over as they are."""
import subprocess, numpy as np
from mix2 import *
def ints(x): return np.round(np.clip(x.astype(float) + (np.random.default_rng(1).random(x.shape) - np.random.default_rng(2).random(x.shape)) / 2 ** 23, -1, 1 - 2 ** -23) * 2 ** 23).astype('<i4')          # exactly as mix.wav() does it
def save(p, q): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', str(p)], input=(q << 8).astype('<i4').tobytes(), check=True)
def read(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-f', 's32le', '-'], capture_output=True).stdout, '<i4').reshape(-1, 2) >> 8
if __name__ == '__main__':
    rooms = halls(); fx1 = effects2(rooms, 'sounds_near', 'sounds_far'); old, g, T = base(rooms); new = old + delta(CHANGE, g, rooms); u = np.float32(10 ** ((-15 - integrated(kpow(old + fx1, 576))) / 20)); del fx1, old
    fx = effects2(rooms, 'sounds3_near', 'sounds3_far'); y, dip, sec = limit((new + fx) * u); print(f'level {20 * np.log10(u):+.2f} dB, limiter at most {dip:.1f} dB, {sec:.1f} s in all:', ' '.join(f'{t:.1f}s {v:.1f}' for t, v in WHERE)); q = ints(y); a = read(O / 'A2.wav'); assert a.shape == q.shape == (N, 2)
    c = np.load(S / 'changed3.npy'); e = np.nonzero(c)[0]; w = np.zeros(N + 4 * SR, bool)
    for i in np.split(e, np.nonzero(np.diff(e) > SR // 10)[0] + 1): w[max(0, i[0] - 480):i[-1] + int(3.3 * SR)] = True          # the change and its echo
    w[:4 * SR] |= w[N:]; w = w[:N]; far = np.abs(q - a).max(1); print(f'outside the four places the new mix and A2 differ by at most {far[~w].max()} of 8388608 steps; there the samples of A2 are taken over'); q[~w] = a[~w]; edge = np.nonzero(np.diff(w.astype(int)))[0]; print('joints:', ' '.join(f'{i / SR:.2f}s({far[max(0, i - 48):i + 48].max()})' for i in edge)); save(O / 'A3.wav', q)
    save(O / 'look/sounds3.wav', ints(limit(fx * u)[0])); r = np.abs(q - a).max(1).reshape(-1, 4800).max(1); k = np.nonzero(r)[0]; p = np.split(k, np.nonzero(np.diff(k) > 1)[0] + 1); print('A3 differs from A2 only at: ' + '   '.join(f'{i[0] * .1:.1f} .. {(i[-1] + 1) * .1:.1f} s (at most {20 * np.log10(r[i].max() / 2 ** 23):.0f} dB)' for i in p))
    for b, f in ((['-i', str(O / 'A3.wav')], 'phone/A3.mp3'), (['-stream_loop', '1', '-i', str(O / 'A3.wav')], 'twice_A3.mp3')): subprocess.run(['ffmpeg', '-v', 'error', '-y', *b, '-c:a', 'libmp3lame', '-b:a', '256k', str(O / f)], check=True)
