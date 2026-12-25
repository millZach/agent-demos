"""lays Astra's sounds under the film. mix.py <A or B> <out.wav> : 48 kHz stereo, 60 s. Every line: file, second at which the file starts, level in dB, left-right, fade in, fade out, cut off above (Hz, 0 = none)"""
import sys, wave, numpy as np
SR = 48000; N = 60 * SR; D = "./"
def load(n):
    w = wave.open(D + n); b = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, 3).astype(np.int32); x = (b[:, 0] << 8 | b[:, 1] << 16 | b[:, 2] << 24) >> 8; return x.reshape(-1, 2).astype(np.float64) / 2 ** 23
def dull(x, hz):                                      # heard through thick glass: soft roll-off, twice
    f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(np.fft.rfft(x, axis=0) * (1 / (1 + (f / hz) ** 4))[:, None], len(x), axis=0)
out = np.zeros((N, 2)); names = {}
def put(n, t, db, pan=0.0, fi=.02, fo=.05, cut=0, keep=None, low=0, ride=None):
    x = load(n) if isinstance(n, str) else n; x = x[:int(keep * SR)] if keep else x; x = dull(x, cut) if cut else x.copy(); x = x - dull(x, low) if low else x; x = x * 10 ** (np.interp(np.arange(len(x)) / SR + t, *ride) / 20)[:, None] if ride else x; a, b = int(fi * SR), int(fo * SR); x[:a] *= np.linspace(0, 1, a)[:, None] ** .7; x[-b:] *= np.linspace(1, 0, b)[:, None] ** .7
    p = (pan + 1) * np.pi / 4; x = x * [np.cos(p) * 1.414, np.sin(p) * 1.414] * 10 ** (db / 20); i = int(t * SR); j = min(N, i + len(x)); out[max(i, 0):j] += x[max(0, -i):j - i]
A = sys.argv[1] if len(sys.argv) > 1 else "B"; mu = load(f"music{A}_60.wav")[:N]; mu = np.pad(mu, ((0, N - len(mu)), (0, 0)))
sec = np.arange(0, 60.01, .5); lv = np.array([10 * np.log10((mu[max(0, int((x - .9) * SR)):int((x + .9) * SR) + 1] ** 2).mean() + 1e-7) for x in sec]); aim = np.interp(sec, [0, 4, 24, 36, 40.5, 44, 45.5, 53.5, 56.2, 57.5, 60], [-25, -24, -21, -20, -22.5, -27, -15.5, -15.5, -24, -26, -30])
gg = np.clip((aim - lv) * .8, -12, 9); gg[lv < -52] = 0; L_, R_ = sec < 45.1, sec >= 45.1                    # a slow hand on the fader, never across the silence at 35 to 36
for m_ in (L_, R_): q = np.pad(gg[m_], 4, mode="edge"); gg[m_] = np.convolve(q, np.hanning(9) / np.hanning(9).sum(), "valid")
mu *= 10 ** ((np.interp(np.arange(N) / SR, sec, gg) + np.interp(np.arange(N) / SR, [0, 9.0, 9.4, 11.6, 13.0, 13.4, 15.6, 16.2, 21.0, 21.3, 23.0, 23.6, 25.0, 25.3, 27.0, 27.4, 29.0, 29.3, 31.0, 31.4, 33.0, 33.3, 35.0, 35.4, 38.2, 38.5, 40.6, 41.0, 46.0, 46.7, 49.9, 51.0, 60], [0, 0, -1, -1, 0, -1, -1, 0, 0, -2.5, -2.5, 0, 0, -1.5, -1.5, 0, 0, -1.5, -1.5, 0, 0, -1.5, -1.5, 0, 0, -2, -2, 0, 0, -2, -2, 0, 0])) / 20)[:, None]   # room for wick, fire, burner, the seven ticks and the glass
put(mu, 0, 0, fi=.3, fo=.4)   # the quiet parts are lifted so a phone still plays them
w = load("wind_60.wav")[:N]; w = np.pad(w, ((0, N - len(w)), (0, 0))); t = np.arange(N) / SR; env = np.interp(t, [0, 1, 28, 40, 44.4, 44.55, 45.4, 46.5, 52.5, 55, 58.5, 60], [.5, .7, .8, 1.0, .9, .45, .45, .8, 1.0, 1.25, 1.0, 0]); out += w * env[:, None] * 10 ** (-2 / 20)
# worlds, each on the moment its light comes on (T_ON), heard through glass
G = 6500
for n, at, db, pan in (("ice_5.wav", -.10, -12, .1), ("harbour_5.wav", 4.15, -12, -.1), ("ginger_5.wav", 8.18, -11, .1), ("desert_5.wav", 12.2, -9, -.1), ("trainB_6.wav", 15.3, -11, .15), ("balloon_5.wav", 20.2, -9, -.1), ("lagoon_5.wav", 24.2, -10, .1), ("workshop_5.wav", 28.2, -10, -.1), ("carousel_5.wav", 32.2, -10, .1), ("moon_5.wav", 36.1, -12, -.05)): put(n, at, db, pan, .35, .9, G, ride=([37.2, 37.28, 37.5, 37.7, 38.6, 38.9], [0, 6, 6, 0, 0, -2]) if n[0] == "m" else None)
for k, at in enumerate((.35, 5.2, 9.2, 13.2, 17.2, 21.2, 25.2, 29.2, 33.2, 37.3)): put(f"bulb{k + 1}_0.6.wav", at + .42, -9 if k == 1 else -7, .15); put(f"bulb{k + 1}_0.6.wav", at + .80, -12, .1); put(f"bulb{k + 1}_0.6.wav", at + 1.25, -16, .05)
put("run_4.wav", 38.35, -7, keep=2.5, fo=.4); put("boughB_3.wav", 14.4, -17, -.4, cut=5000); put("boughA_3.wav", 38.4, -17, .4, cut=3500)
put("room_6.wav", 39.5, -5, 0, .8, .3, 7500, keep=5.45, low=90); put("click_1.wav", 44.802, -4)
put("lightB_9.wav", 45.48, -4, cut=12000, fo=2); put("whoosh_8.wav", 45.7, -10, fi=.8, fo=2); put("snowfallA_3.wav", 46.2, -10, -.35); put("snowfallB_3.wav", 48.1, -11, .35)
b = load("bells_12.wav"); one = b[int(.15 * SR):int(10.15 * SR)]   # the strike that comes back every second
def db(x): return 10 ** (x / 20)
long = np.concatenate([one] * 6)[:N]; be = np.interp(t, [0, 1, 44.3, 44.5, 45.5, 45.8, 52, 54.2, 55.4, 56.6, 57.8, 58.4, 60], [db(-34), db(-29), db(-28), 0, 0, db(-28), db(-22), db(-10), db(-7), db(-11), db(-16), 0, 0]); out += dull(long, 8000) * be[:, None]
put("reindeerB_10.wav", 53.2, -7, -.25, .6, 1.4, 7000, keep=4.6); put("breath_6.wav", 54.5, -3, .1, .1, .3, 9000, keep=5.5, low=110); put("lastbell_4.wav", 58.0, -6, .05, fo=1.2, keep=2.0)
fade = np.interp(t, [0, 59.3, 59.98], [1, 1, 0]); out *= (fade * 10 ** (np.interp(t, [0, 39.5, 41, 44.1, 44.6, 55, 57, 60], [0, 0, 3, 3, 0, 0, 5, 5]) / 20))[:, None];   # the two quiet scenes a little nearer
pk = np.abs(out).max(); print("highest value before the limiter", round(20 * np.log10(pk), 2), "dB at", round(np.abs(out).max(1).argmax() / SR, 2))
g = np.minimum(1, .84 / np.maximum(np.abs(out).max(1), 1e-9)); h = int(.004 * SR); from numpy.lib.stride_tricks import sliding_window_view as sw
m = sw(np.pad(g, (h, h), constant_values=1), 2 * h + 1).min(1); k = np.hanning(2 * h + 1); m = np.convolve(np.pad(m, (h, h), mode="edge"), k / k.sum(), "valid"); out *= m[:, None]; print("the limiter works in", round(float((m < .98).mean()) * 100, 2), "% of the time, at most", round(20 * np.log10(m.min()), 2), "dB")
v = (np.clip(out, -1, 1) * (2 ** 23 - 1)).astype(np.int32); raw = np.stack([v & 255, v >> 8 & 255, v >> 16 & 255], -1).astype(np.uint8).tobytes(); o = wave.open(sys.argv[2] if len(sys.argv) > 2 else f"mix{A}.wav", "wb"); o.setnchannels(2); o.setsampwidth(3); o.setframerate(SR); o.writeframes(raw); o.close()
for s in range(0, 60, 4): q = out[s * SR:(s + 4) * SR]; print(f"{s:2d} to {s + 4:2d} s: {20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-9):6.1f} dB", end="   ")
