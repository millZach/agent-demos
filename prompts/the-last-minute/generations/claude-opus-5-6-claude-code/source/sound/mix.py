"""python sound/mix.py A -> sound/out/mix_A.wav and .m4a : music and effects together, -14 LUFS, peaks under -1 dB"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orch import *; import subprocess
w = sys.argv[1]; m, _ = sf.read(f'{HERE}/out/music_{w}.wav', dtype='float32', always_2d=True); e, _ = sf.read(f'{HERE}/out/effects.wav', dtype='float32', always_2d=True); n = 60 * SR
le = np.sqrt(np.convolve((e[:n] ** 2).mean(1), np.ones(4800) / 4800, 'same')); duck = 1 - .30 * np.clip((le - .10) / .25, 0, 1); duck = gaussian_filter1d(duck, 1500)      # the music gives way a little to the heaviest blows
def loud(p): r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; g = lambda k: float(re.findall(k + r':\s+(-?[\d.]+)', r)[-1]); return g('I'), g('LRA'), g('Peak')
y = m[:n] * duck[:, None] + e[:n]; p = f'{HERE}/out/mix_{w}.wav'; g = 1.0
for k in range(3):
    z = master(y * g, .86); sf.write(p, z, SR, subtype='PCM_24'); I, L, P = loud(p)
    if abs(I + 14) < .25: break
    g *= 10 ** ((-14 - I) / 20)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', p, '-c:a', 'aac', '-b:a', '320k', p.replace('.wav', '.m4a')]); s = np.sqrt(np.convolve((z ** 2).mean(1), np.ones(SR // 2) / (SR // 2), 'same'))[SR // 4::SR // 2]
print(w, f'{I:.1f} LUFS, range {L:.1f}, peak {P:.1f} dB, {len(z) / SR:.3f} s'); print('level each half second:', ' '.join(f'{20 * np.log10(v + 1e-6):.0f}' for v in s))
