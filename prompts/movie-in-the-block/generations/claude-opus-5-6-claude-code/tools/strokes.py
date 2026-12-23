"""Finds single clean strokes in a recording: where they begin and end, how loud they are and how bright. python tools/strokes.py sfx/real/fs847374.mp3 [threshold dB below the loudest]"""
import subprocess, sys, numpy as np
SR = 48000
for f in [a for a in sys.argv[1:] if a.endswith('.mp3')]:
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-af', 'highpass=f=900', '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').astype(float); h = 480; e = 10 * np.log10((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1) + 1e-12); e = np.convolve(e, np.ones(3) / 3, 'same'); top = np.percentile(e, 99); lo = np.percentile(e, 20); th = top - 14; on = e > th; i = 0; out = []
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and (on[j] or on[j:j + 5].any()): j += 1
            if j - i > 12: s = x[i * h:j * h]; A = np.abs(np.fft.rfft(s)) ** 2; fr = np.fft.rfftfreq(len(s), 1 / SR); out.append((i / 100, (j - i) / 100, e[i:j].mean() - lo, (fr * A).sum() / A.sum()))
            i = j
        i += 1
    print(f'{f}: {len(x) / SR:.1f} s, loudest {top:.0f} dB, quiet {lo:.0f} dB'); print('  ' + '  '.join(f'{a:.2f}+{d:.2f}s {l:.0f}dB {c:.0f}Hz' for a, d, l, c in out))
