"""Three small rips for the silk that tears on at the needle (src/tear.py), out of our own tear.wav and threads.wav (both made by Astra): played slower, so deeper and heavier, each a little different, with a few threads that snap after it.
python tools/rips.py      writes sound/fx/rip_1.wav, rip_2.wav, rip_3.wav; the rip itself begins at 0.10 s in each"""
import importlib.util, os, sys
import numpy as np
from scipy.signal import butter, sosfiltfilt
sys.argv = sys.argv[:1]; HERE = os.path.dirname(os.path.abspath(__file__)); s = importlib.util.spec_from_file_location('mix', f'{HERE}/mix.py'); mix = importlib.util.module_from_spec(s); s.loader.exec_module(mix); SR = mix.SR; FX = f'{mix.HERE}/fx'


def slower(a, speed): t = np.arange(int(len(a) / speed)) * speed; return np.stack([np.interp(t, np.arange(len(a)), a[:, k]) for k in (0, 1)], 1)


def piece(name, a, b, speed, fin=.012, fout=.06):
    x = mix.load(f'{FX}/{name}.wav')[int(a * SR):int(b * SR)]; x = slower(x, speed); i, o = int(fin * SR), int(fout * SR); x[:i] *= mix.ease(i)[:, None]; x[-o:] *= mix.ease(o)[::-1, None]; return x


def put(bus, at, x, db): i = int(at * SR); n = min(len(x), len(bus) - i); bus[i:i + n] += x[:n] * 10 ** (db / 20)


#       length, pieces of the tear: (second, from, to, speed, level), threads that snap after it: (second, from, to, speed, level)
RIPS = {1: (1.1, [(.10, .31, .42, .74, 0.), (.22, .43, .53, .66, -4.5)], [(.44, 1.12, 1.44, .9, 3.), (.80, 1.54, 1.66, .85, 0.)]),
        2: (1.0, [(.10, .41, .50, .70, -1.), (.205, .52, .60, .80, -5.)], [(.38, 1.72, 1.98, .9, -1.)]),
        3: (0.9, [(.10, .33, .47, .84, -.5)], [(.30, 2.80, 2.99, 1., 1.)])}
if __name__ == '__main__':
    for k, (long, tears, snaps) in RIPS.items():
        bus = np.zeros((int(long * SR), 2)); [put(bus, at, piece('tear', a, b, v), l) for at, a, b, v, l in tears]; [put(bus, at, piece('threads', a, b, v, .006, .05), l) for at, a, b, v, l in snaps]
        bus = sosfiltfilt(butter(1, 90, 'highpass', fs=SR, output='sos'), bus, axis=0); o = int(.12 * SR); bus[-o:] *= mix.ease(o)[::-1, None]; bus *= 10 ** (-5 / 20) / abs(bus).max(); mix.save(f'{FX}/rip_{k}.wav', bus); print(f'rip_{k}.wav {long} s, loudest {20 * np.log10(np.sqrt((bus[int(.1 * SR):int(.3 * SR)] ** 2).mean())):.1f} dB in its first 0.2 s')
