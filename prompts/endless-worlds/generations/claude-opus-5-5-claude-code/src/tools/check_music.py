"""Measure tempo, beat offset, the drop and the ends of each take. Usage: python3 tools/check_music.py <files...>"""
import subprocess, sys
import numpy as np
SR, HOP = 48000, 240                     # 5 ms steps
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
def flux(x, lo, hi):
    n = 1024; w = np.hanning(n); k = (len(x) - n) // HOP
    S = np.abs(np.fft.rfft(np.stack([x[i * HOP:i * HOP + n] * w for i in range(k)]), axis=1))
    f = np.fft.rfftfreq(n, 1 / SR); L = np.log1p(30 * S[:, (f >= lo) & (f < hi)])
    return np.r_[0, np.maximum(np.diff(L, axis=0), 0).sum(1)]
db = lambda v: 20 * np.log10(np.sqrt(np.mean(np.square(v))) + 1e-9)
BEAT = 60 / 128
def offset(x):
    """Where the kicks sit against the 128 BPM grid, in seconds."""
    e = flux(x, 30, 160); t = np.arange(len(e)) * HOP / SR + 512 / SR; ph = ((t / BEAT) % 1 * 94).astype(int)
    p = (np.bincount(ph, e, 94) / np.bincount(ph, minlength=94)).argmax() / 94
    return (p if p < .5 else p - 1) * BEAT
for f in sys.argv[1:] if __name__ == '__main__' else []:
    x = load(f); e = flux(x, 30, 12000); lowe = flux(x, 30, 160); e0 = e - e.mean()
    ac = np.correlate(e0, e0, 'full')[len(e0) - 1:]
    def peak(a, b): i = int(a * 200) + int(np.argmax(ac[int(a * 200):int(b * 200)])); return i / 200
    lag = peak(7.5 - .22, 7.5 + .22); bpm = 60 * 16 / lag
    t = np.arange(len(lowe)) * HOP / SR + 512 / SR
    ph = ((t / BEAT) % 1 * 94).astype(int); fold = np.bincount(ph, lowe, 94) / np.bincount(ph, minlength=94); p = fold.argmax() / 94; off = (p if p < .5 else p - 1) * BEAT
    env = np.array([db(x[i:i + 2400]) for i in range(0, len(x) - 2400, 480)]); te = np.arange(len(env)) * .01
    m = (te > 29.0) & (te < 31.2); sm = env[m]; rise = np.array([sm[i + 8] - sm[i] for i in range(len(sm) - 8)]); ri = rise.argmax()
    print(f'{f}: {len(x) / SR:.2f}s  tempo {bpm:.2f} BPM (beat strength {ac[int(lag * 200)] / ac[0]:.2f})  kick sits {off * 1000:+.0f} ms from the grid')
    print('   drop: biggest rise', round(float(te[m][ri]) + .05, 2), 's by', round(float(rise[ri]), 1), 'dB; level 29.4-29.95 s', round(db(x[int(29.4 * SR):int(29.95 * SR)]), 1), 'then 30.05-31.5 s', round(db(x[int(30.05 * SR):int(31.5 * SR)]), 1))
    print('   level per world', [round(db(x[int(k * 7.5 * SR):int((k + 1) * 7.5 * SR)]), 1) for k in range(8)], ' first 0.25 s', round(db(x[:SR // 4]), 1), ' last 0.25 s', round(db(x[-SR // 4:]), 1))
