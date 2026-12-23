"""Decode every recording to 48k wav and draw spectrogram strips. usage: survey.py dl out"""
import sys, os, json, subprocess, numpy as np
os.environ['OPENBLAS_NUM_THREADS'] = '1'
from multiprocessing import Pool
from scipy.io import wavfile
from scipy.signal import spectrogram
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
dl, out = sys.argv[1:3]; M = {int(k): v for k, v in json.load(open(f'{dl}/meta.json')).items()}
def dec(i):
    w = f'{dl}/{i}.wav'
    if not os.path.exists(w): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{dl}/{i}.ogg', '-t', '130', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', w], check=False)
def sheet(a):
    n, ids = a; fig, ax = plt.subplots(len(ids), 1, figsize=(19, 1.75 * len(ids)), dpi=80)
    for x, i in zip(np.atleast_1d(ax), ids):
        try: sr, w = wavfile.read(f'{dl}/{i}.wav')
        except Exception as e: x.set_title(f'{i} {e}'); continue
        w = w.astype(np.float32).mean(1) / 32768; nf = 2048; hop = max(512, len(w) // 2400)
        f, t, S = spectrogram(w, sr, nperseg=nf, noverlap=max(0, nf - hop)); S = 10 * np.log10(S + 1e-13); x.pcolormesh(t, f[1:], S[1:], vmin=-115, vmax=-40, cmap='magma', shading='nearest', rasterized=True)
        x.set_yscale('log'); x.set_ylim(50, 20000); x.set_xlim(0, len(w) / sr); x.locator_params(axis='x', nbins=30); x.tick_params(labelsize=6)
        x.set_title(f"{i}  {M[i]['title'][:70]}  peak {20*np.log10(abs(w).max()+1e-9):.0f} rms {20*np.log10(w.std()+1e-9):.0f} dB", fontsize=8, pad=2)
    fig.tight_layout(pad=.3); fig.savefig(f'{out}/survey_{n:02d}.png'); plt.close(fig)
if __name__ == '__main__':
    ids = sorted(M); 
    with Pool(12) as p: p.map(dec, ids, 1); p.map(sheet, [(k, ids[k * 9:k * 9 + 9]) for k in range((len(ids) + 8) // 9)], 1)
    print(len(ids))
