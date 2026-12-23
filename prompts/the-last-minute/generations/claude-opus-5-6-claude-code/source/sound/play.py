"""python sound/play.py A [t0 t1]  -> sound/out/music_A.wav and a picture of what is in it"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orch import *; import music, subprocess
w = sys.argv[1]; y = music.score(w) * .708; os.makedirs(HERE + '/out', exist_ok=True); sf.write(f'{HERE}/out/score_{w}.wav', y, SR, subtype='FLOAT'); import ai_layers; l = ai_layers.layers(w) if os.path.isdir(HERE + '/ai') else y * 0; ai_layers.compare(y, l); y = y + l; print('raw peak', np.abs(y).max().round(2)); y = master(y); os.makedirs(HERE + '/out', exist_ok=True); p = f'{HERE}/out/music_{w}.wav'; sf.write(p, y, SR, subtype='PCM_24')
r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; print(' '.join(l.strip() for l in r.splitlines()[-14:] if any(k in l for k in ('I:', 'LRA:', 'Peak:'))))
e = np.sqrt(np.convolve((y ** 2).mean(1), np.ones(SR // 2) / (SR // 2), 'same'))[SR // 4::SR // 2]; print('level each half second, dB:', ' '.join(f'{20 * np.log10(v + 1e-6):.0f}' for v in e))

subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', p, '-c:a', 'aac', '-b:a', '224k', p.replace('.wav', '.m4a')])
# is the tune really the thing you hear? strongest pitch classes in each half second, against the tune
from scipy.signal import stft
NN = 'C C# D D# E F F# G G# A A# B'.split(); f, t, Z = stft(y.mean(1), SR, nperseg=16384, noverlap=16384 - 4800); A = np.abs(Z); ok = (f > 250) & (f < 2100); pc = np.round(69 + 12 * np.log2(np.maximum(f, 1) / 440)).astype(int) % 12
for a, b, st in ((16, 24, .5), (24, 32, .5), (56, 60, .25)):
    print(f'{a}-{b} s:', ' '.join('/'.join(NN[i] for i in np.argsort(-np.array([A[ok & (pc == c)][:, (t >= x + .06) & (t < x + st)].sum() for c in range(12)]))[:3]) for x in np.arange(a, b, st)))
