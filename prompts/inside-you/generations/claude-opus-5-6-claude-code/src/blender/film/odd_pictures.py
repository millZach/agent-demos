# single pictures beside each other: how much each picture differs from the middle of its neighbours, over the whole film at 60: finds odd pictures that sit wrongly between the even ones
import subprocess, numpy as np
b = subprocess.run(['ffmpeg', '-v', 'error', '-i', '/root/work/insideyou/film/film/Inside You 1440p60.mp4', '-vf', 'scale=320:180:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
a = np.frombuffer(b, 'u1').reshape(-1, 180, 320, 3).astype('f4'); print(len(a), 'pictures'); L = a.mean((1, 2, 3)); d = np.abs(np.diff(a, axis=0)).mean((1, 2, 3))
z = np.abs(L[1:-1] - (L[:-2] + L[2:]) / 2); i = np.argsort(-z)[:5] + 1; print('brightness beside the line of the neighbours, largest:', [(round(k / 60, 2), round(float(z[k - 1]), 2)) for k in i], 'of about', round(float(L.mean())))
r = d[1:-1] / np.maximum((d[:-2] + d[2:]) / 2, .15); i = np.argsort(-r)[:6] + 1; print('step beside its neighbours, largest:', [(round(k / 60, 2), round(float(r[k - 1]), 2)) for k in i]); e, o = d[0::2], d[1::2]; n = min(len(e), len(o)); print('even against odd steps', round(float(np.median(e[:n] / np.maximum(o[:n], .05))), 3))
