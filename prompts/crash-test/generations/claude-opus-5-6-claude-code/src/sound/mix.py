"""python mix.py A : music and effects together -> out/mix_A.wav, -14 LUFS, true peak under -1 dB. The effects lead in the action, the music leads in the quiet and in the repair"""
import sys, os, numpy as np, soundfile as sf
from orch import SR, HERE, master
from music import lufs
from scipy.ndimage import gaussian_filter1d
w = sys.argv[1]; m = sf.read(f'{HERE}/out/music_{w}.wav', dtype='float32')[0]; e = sf.read(f'{HERE}/out/effects.wav', dtype='float32')[0]; t = np.arange(len(m)) / SR
M = [(0, -1.5), (8, -2), (15.5, -2), (21, -2), (23, 1), (28, 1), (29, 2), (34, 2), (36, -3), (39.6, -4), (40.3, -1), (41.0, -.5), (41.14, -3), (41.9, -2.7), (42.5, 1), (47, 0)]; l = np.sqrt(gaussian_filter1d((e.astype(float) ** 2).mean(1), .06 * SR, truncate=3)); duck = 10 ** (-3.5 * np.clip((l - .06) / .2, 0, 1) / 20)
a = m * (10 ** (np.interp(t, *zip(*M)) / 20) * duck)[:, None]; g = 1.0; p = f'{HERE}/out/mix_{w}.wav'
for k in range(5):
    z = master(((a + e) * g).astype(np.float32), .80); sf.write(p + '.part', z, SR, subtype='PCM_24', format='WAV'); I, L, P = lufs(p + '.part')
    if abs(I + 14) < .15: break
    g *= 10 ** ((-14 - I) / 20)
os.replace(p + '.part', p); r = lambda x, b, c: 10 * np.log10((x[int(b * SR):int(c * SR)] ** 2).mean() + 1e-12)
print(w, f'{I:.1f} LUFS, range {L:.1f}, true peak {P:.1f} dB, {len(z) / SR} s, gain {20 * np.log10(g):.1f} dB'); print('effects minus music, dB:', ' '.join(f'{n} {r(e, b, c) - r(a, b, c):+.0f}' for n, b, c in (('steel', 2, 8), ('glass', 8, 15.5), ('wood', 15.5, 22.5), ('ice', 22.5, 28.5), ('butter', 29, 34), ('rubber', 35, 39.5), ('snap', 40.3, 41.1), ('landing', 41.1, 42), ('rocking', 42, 43.5), ('head', 43.55, 44.75), ('lurch', 45.9, 47))))
