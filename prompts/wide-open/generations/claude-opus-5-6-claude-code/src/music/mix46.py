"""The film's sound for the slower music: python mix46.py D46 [--shift name=+0.2 ...] [--gain name=-3 ...] [--music-shift 0.0] [--out name]
Writes mix/wide-open_<v>.wav (107.367 s, 48 kHz, 24 bit) and mix/<v>_music.wav, mix/<v>_effects.wav, which add up to it exactly. Names are in cues46.py; the hum of the healer is called voice (--gain voice=-60 switches it off). Lasting shifts and gains go into offsets46.json: {"shift": {}, "gain": {}, "music_shift": 0}"""
import argparse, json, os, sys, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]; from dsp import *; import mix, cues46 as cues2; mix.cues = cues2; N = mix.N = 5153600; MB = 60 / 102.75
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('versions', nargs='+'); ap.add_argument('--shift', nargs='*', default=[]); ap.add_argument('--gain', nargs='*', default=[]); ap.add_argument('--music-shift', type=float); ap.add_argument('--out'); q = ap.parse_args(); j = os.path.join(HERE, 'offsets46.json'); d = json.load(open(j)) if os.path.exists(j) else {}
    pairs = lambda a, k: {**d.get(k, {}), **{s.split('=')[0]: float(s.split('=')[1]) for s in a}}; sh, gn = pairs(q.shift, 'shift'), pairs(q.gain, 'gain'); ms = q.music_shift if q.music_shift is not None else d.get('music_shift', 0); known = {c[0] for c in cues2.C} | {c[1] for c in cues2.C} | {'music', 'effects'}; bad = (set(sh) | set(gn)) - known
    if bad: sys.exit(f'no such sound: {bad}. There are: {sorted(known)}')
    fx0, front, log = mix.build(sh, gn); fx0 *= 10 ** (gn.get('effects', 0) / 20); T = np.arange(N) / SR
    def one(v):
        mu = load(os.path.join(HERE, v + '.wav')); s = int(round(ms * SR)); mu = np.pad(mu, ((max(s, 0), max(-s, 0)), (0, 0)))[max(-s, 0):][:N] * 10 ** (gn.get('music', 0) / 20)
        fx = fx0 * np.interp(T, [0, 47 * MB + ms - .12, 47 * MB + ms, 48 * MB + ms - .005, 48 * MB + ms], [1, 1, 0, 0, 1])[:, None]      # the held breath before the drop: everything is gone
        e = lfilter([1 - np.exp(-1 / (.12 * SR))], [1, -np.exp(-1 / (.12 * SR))], front); mu = mu * 10 ** (-1.5 * np.clip((10 * np.log10(e + 1e-9) + 34) / 14, 0, 1) / 20)[:, None]      # the music leans back by up to 1.5 dB while somebody laughs or the cup is drunk
        end = np.interp(T, [0, 106.85, 107.33, 107.36], [1, 1, 0, 0])[:, None] ** 1.2; fx = fx * end; mu = mu * end; x = fx + mu; G = -14. - lufs(x)
        for _ in range(3): y, r = limit(x * 10 ** (G / 20), -1.3); G += -14. - lufs(y)
        y, r = limit(x * 10 ** (G / 20), -1.3); k = 10 ** (G / 20) * r[:, None]; O = os.path.join(HERE, 'mix'); nm = f'{q.out}_{v}' if q.out else v; save(os.path.join(O, f'wide-open_{nm}.wav'), y); save(os.path.join(O, f'{nm}_music.wav'), mu * k); save(os.path.join(O, f'{nm}_effects.wav'), fx * k); json.dump(log, open(os.path.join(O, 'cue_sheet46.json'), 'w'), indent=0)
        sec = [4 * MB * a for a in (0, 3, 6, 9, 12, 17, 19.5, 22, 23, 24.5, 26, 27.5, 29, 30.5, 32, 33.25, 34, 38, 40, 42, 45, 46)]; row = lambda w: ' '.join(f'{lufs(w[int(a * SR):int(b * SR)]):6.1f}' for a, b in zip(sec, sec[1:])); print(f'{nm}: {len(y) / SR:.3f} s, {lufs(y):.2f} LUFS, true peak {truepeak(y):.2f} dB, limiter at most {-20 * np.log10(r.min()):.1f} dB\n  music   {row(mu * k)}\n  effects {row(fx * k)}', flush=True)
    from concurrent.futures import ThreadPoolExecutor
    list(ThreadPoolExecutor(3).map(one, q.versions))
