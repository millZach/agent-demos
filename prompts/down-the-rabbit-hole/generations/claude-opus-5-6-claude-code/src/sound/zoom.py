"""Close-ups. zoom.py stem a b nfft [more quads...] -> out/zoom_N.jpg, all in one sheet"""
from check import *
a = sys.argv[2:]; Q = [a[i:i + 4] for i in range(0, len(a), 4)]; fig, ax = plt.subplots(len(Q), 1, figsize=(20, 4.2 * len(Q)), dpi=80)
for x, (s, p, q, n) in zip(np.atleast_1d(ax), Q): y = load('sound' if s == 'mix' else 'sound_' + s); spec(x, y, f'{s} {p} to {q}', float(p), float(q), int(n)); x.set_ylim(40 if s != 'music' else 60, 16000 if s != 'music' else 5000)
fig.tight_layout(pad=.4); fig.savefig(f'{ROOT}/out/sound/{sys.argv[1]}.jpg', pil_kwargs=dict(quality=80))
