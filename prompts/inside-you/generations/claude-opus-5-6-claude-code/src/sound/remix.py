"""remix.py: Astra's mix B from its own parts (cues.json). First proves that the approved mix_B2.wav comes out, then moves the slice sound 0.15 s earlier for the final film (the slice starts 0.3 s earlier there) -> mix_B3.wav"""
import json, wave, numpy as np
def rd(f):
    w = wave.open(f); n, b, c, r = w.getnframes(), w.getsampwidth(), w.getnchannels(), w.getframerate(); x = np.frombuffer(w.readframes(n), 'u1')
    if b == 3: x = x.reshape(-1, 3).astype('i4'); x = (x[:, 0] | x[:, 1] << 8 | x[:, 2] << 16); x = np.where(x >= 1 << 23, x - (1 << 24), x) / (1 << 23)
    else: x = x.view('<i2') / 32768.
    assert r == 48000; return x.reshape(-1, c).astype('f8'), b
C = json.load(open('cues.json')); N = C['frames']; ref, B = rd('mix_B2.wav')
def mix(move=None):
    m = np.zeros((N, 2))
    for q in [x for x in C['music'] if 'B' in x['file']] + C['cues']:
        x, _ = rd(q['file']); a = round((q['start_s'] + (move or {}).get(q['file'], 0)) * 48000); n = min(len(x), round(q['duration_s'] * 48000), N - a); x = x[:n] * 10 ** (q['gain_db'] / 20); k = np.ones(n)
        for s, e in ((q['fade_in_s'], 0), (q['fade_out_s'], 1)):
            j = round(s * 48000)
            if j > 1: r = .5 - .5 * np.cos(np.pi * np.arange(j) / (j - 1)); k[:j] *= r if not e else 1; k[n - j:] *= r[::-1] if e else 1
        m[a:a + n] += x * k[:, None]
    return m
m = mix(); g = (m * ref).sum() / (m * m).sum(); d = m * g - ref; print('level %.4f, largest difference to the approved mix %.6f, difference %.1f dB under it' % (g, np.abs(d).max(), 10 * np.log10((ref ** 2).mean() / (d ** 2).mean())))
if np.abs(d).max() < .003:
    y = ref + (mix({'section_3.wav': -.15}) - m) * g; print('peak', np.abs(y).max().round(3), 'before', np.abs(ref).max().round(3)); z = np.clip(np.round(y * (1 << 23)), -(1 << 23), (1 << 23) - 1).astype('<i4').reshape(-1); w = wave.open('mix_B3.wav', 'w'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(48000); w.writeframes(np.ascontiguousarray(z).view('u1').reshape(-1, 4)[:, :3].tobytes()); w.close(); print('mix_B3.wav written')
