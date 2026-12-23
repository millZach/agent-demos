"""The turntable plays the music: its speed is the record's speed. Forward while it blooms, winding down to silence, up to speed, then backwards while the flower swallows itself. Loops without a seam.
python tools/sound.py music/D.mp3 out/sound.wav"""
import subprocess, sys, os, wave, numpy as np
sys.path.insert(0, 'src'); import timeline as TL
SR = 48000; x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').reshape(-1, 2).astype(float)
n = 20 * SR; t = np.arange(n) / SR; rate = np.minimum(1, np.interp(t, TL.T, np.abs(TL.SPIN)) / TL.PHI)
def play(pos): i = np.clip(pos * SR, 0, len(x) - 2); k = i.astype(int); f = (i - k)[:, None]; return x[k] * (1 - f) + x[k + 1] * f
BASE = float(sys.argv[3]) if len(sys.argv) > 3 else 16.; fwd = BASE + (np.cumsum(rate) - rate[0]) / SR; back = min(BASE + 16, len(x) / SR - 3) - (t - 13.95); again = BASE + (t - 20)     # 'again' runs into the very same sample the film starts on
def fade(a, b): return np.sin(np.pi / 2 * np.clip((t - a) / (b - a), 0, 1))
def out(a, b): return np.cos(np.pi / 2 * np.clip((t - a) / (b - a), 0, 1))
g1 = out(13.8, 14.1) * np.minimum(1, (rate / .12)) ; g2 = fade(13.8, 14.1) * out(17.95, 18.35); g3 = fade(17.95, 18.35)
y = play(fwd) * g1[:, None] + play(back) * g2[:, None] + play(again) * g3[:, None]
# a small hall, wrapped round the loop so its tail carries over the seam and rings on while the flower stands still
rg = np.random.default_rng(4); L = int(2.4 * SR); e = np.exp(-np.arange(L) / SR * 3.2) * np.minimum(1, np.arange(L) / (SR * .012)); ir = rg.standard_normal((L, 2)) * e[:, None]; F = np.fft.rfft(ir, n, axis=0); fr = np.fft.rfftfreq(n, 1 / SR); F *= (1 / (1 + (fr / 3800) ** 2) * (fr > 120))[:, None]; ir_e = np.sqrt((np.fft.irfft(F, n, axis=0) ** 2).sum(0)); y = y + .26 * np.fft.irfft(np.fft.rfft(y, axis=0) * F, n, axis=0) / ir_e
y *= .82 / np.abs(y).max(); w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
db = lambda a, b: 20 * np.log10(np.sqrt((y[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-6); print(' '.join(f'{db(a, a + .5):.0f}' for a in np.arange(0, 20, .5)))
j = np.abs(np.diff(np.concatenate([y[-2000:], y[:2000]]), axis=0)).max(1); print('step at the loop point', j[1999].round(4), 'largest nearby', j.max().round(4))
