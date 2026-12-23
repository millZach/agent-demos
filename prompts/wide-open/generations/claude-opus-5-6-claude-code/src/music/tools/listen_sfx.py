"""One picture and one line per effect: level over time, brightness, attacks, loudest pitch. python tools/listen_sfx.py out.png file ..."""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ears import *; from PIL import Image, ImageDraw
out, fs = sys.argv[1], sys.argv[2:]; W, Hh = 430, 150; col = 4; im = Image.new('RGB', (W * col, (Hh + 16) * -(-len(fs) // col))); d = ImageDraw.Draw(im); fr = np.fft.rfftfreq(N, 1 / SR)
for i, f in enumerate(fs):
    x = load(f); m = x.mean(1); S = spec(m); A = 20 * np.log10(S + 1e-3); fy = np.geomspace(50, 16000, Hh)[::-1]; ix = np.searchsorted(fr, fy).clip(1, len(fr) - 1); it = (np.arange(W - 4) / (W - 4) * len(S)).astype(int); v = np.clip((A[it][:, ix].T - A.max() + 65) / 65, 0, 1); X, Y = (i % col) * W, i // col * (Hh + 16); im.paste(Image.fromarray((np.stack([v, v ** 2, np.sqrt(v) * .5], 2) * 255).astype('u1')), (X, Y)); D = len(m) / SR; d.text((X + 3, Y + Hh + 2), f'{os.path.basename(f)} {D:.1f}s', fill=(255, 255, 255))
    for k in range(1, int(D) + 1): d.line([(X + int(k / D * (W - 4)), Y + Hh - 6), (X + int(k / D * (W - 4)), Y + Hh)], fill=(0, 255, 0))
    e = [db(x[int(q * SR / 2):int((q + 1) * SR / 2)]) for q in range(int(D * 2))]; P = (S ** 2).mean(0); cen = (P * fr).sum() / P.sum(); pk = fr[60:][P[60:].argmax()] if len(P) else 0
    print(f'{os.path.basename(f):14s} {D:5.2f}s peak {20 * np.log10(np.abs(x).max() + 1e-9):5.1f} centre {cen:5.0f} Hz | ' + ' '.join(f'{q:.0f}' for q in e))
im.save(out)
