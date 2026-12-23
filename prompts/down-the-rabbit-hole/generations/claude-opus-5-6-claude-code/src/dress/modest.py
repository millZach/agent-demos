"""modest.py <sim> <step> [frames options]: highest hem before the landing, and after it how far down the legs the cloth reaches"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from frames import Frames; import common as C
a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
fr = Frames(a[1], valid=opt('--valid', 0), sweep=opt('--sweep', ''), first=opt('--first', 0)); n = max([i for i in range(0, len(fr.P), 2) if np.any(fr.P[i, :20])]) * fr.SK - 4; U = np.array([0, -.7071, .7071])
for f in range(opt('--from', 0), min(n, opt('--to', 9999)), int(a[2])):
    s, p = fr.grid('skirt', f), fr.grid('petti', f); t = (f + fr.first) / 60; r = 't %.2f skirt top %.3f petticoat top %.3f' % (t, s[-1, :, 2].max(), p[-1, :, 2].max())
    for sd in 'LR':       # petticoat hem where it crosses each leg: metres below the knee along the shin (negative = above the knee)
        T, S = C.leg_frames(sd, t); kn = S[:3, 3]; ax = -S[:3, 2]; h = p[-1]; d = (h - kn) @ ax; lat = np.abs(h[:, 0] - (kn[0] + ax[0] * d)); fr_ = (lat < .05) & (h[:, 1] < kn[1] + .02); r += ' | %s hem below knee %.3f' % (sd, d[fr_].min() if fr_.any() else np.nan)
    print(r + ' | lowest above leaves %.3f' % ((s @ U).min() - C.GROUND))
