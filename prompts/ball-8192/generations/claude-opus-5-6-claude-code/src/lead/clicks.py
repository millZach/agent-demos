"""clicks.py <wav or mp4> ... : when the 13 hits and the last click really sound (steepest rise above 1.5 kHz near the time)"""
import sys, subprocess, numpy as np
from scipy.signal import butter, sosfilt
sr = 48000; H = [3.497, 6.992, 10.49, 13.994, 17.031, 20.047, 23.025, 25.655, 27.992, 30.679, 33.049, 35.983, 38.999, 60.9958]
for f in sys.argv[1:]:
    m = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').astype(float); h = sosfilt(butter(4, 1500, 'hp', fs=sr, output='sos'), m); o = []
    for t in H:
        a = int((t - .15) * sr); s = 96; e = np.sqrt(np.add.reduceat(h[a:a + int(.3 * sr)] ** 2, np.arange(0, int(.3 * sr), s)) / s); d = 20 * np.log10(e + 1e-5); r = [d[i:i + 3].max() - np.median(d[max(0, i - 15):i]) for i in range(10, len(d) - 3)]; j = int(np.argmax(r)); o.append('%.2f: %+.0f ms (+%.0f dB)' % (t, (-.15 + (j + 10) * .002) * 1000, r[j]))
    print(f.split('/')[-1], '%.2f s' % (len(m) / sr), '|', '  '.join(o))
