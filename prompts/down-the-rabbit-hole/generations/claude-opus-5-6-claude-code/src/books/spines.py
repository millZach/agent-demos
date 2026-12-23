"""Draw the four spine sheets: colour + data (R rough, G height, B gilt). Writes designs.json."""
import os, sys, json, math
from multiprocessing import Pool
from common import *

PX = 4            # px per mm in the sheet
SS = 2            # supersampling while drawing
SHEET = 4096
ROWS = {0: ['M'] * 4, 1: ['S', 'M', 'M', 'L'], 2: ['L'] * 3, 3: ['S'] * 4 + ['M']}
HMM = {'S': 188, 'M': 248, 'L': 336}
RNG_H = {'S': (138, 187), 'M': (198, 246), 'L': (262, 334)}
RNG_W = {'S': (14, 40), 'M': (18, 60), 'L': (20, 78)}

# title lines; '~' marks a small word. (lines, preferred volumes)
SETS = [
    (["COOK'S", 'VOYAGES'], 6), (['BUFFON', '~NATURAL', 'HISTORY'], 8), (["BLAIR'S", 'SERMONS'], 5), (['ROMAN', 'EMPIRE'], 7),
    (['HISTORY', '~OF', 'ENGLAND'], 8), (['ANIMATED', 'NATURE'], 5), (['BRITISH', 'ZOOLOGY'], 4), (['SPECTATOR'], 7), (['THE', 'RAMBLER'], 4),
    (["JOHNSON'S", 'WORKS'], 8), (['SHAK-', 'SPEARE'], 8), (["POPE'S", 'HOMER'], 5), (['ENCYCLO-', 'PÆDIA'], 7), (['PHILOS.', 'TRANS.'], 7),
    (["PLUTARCH'S", 'LIVES'], 6), (['ANCIENT', 'HISTORY'], 7), (["SWIFT'S", 'WORKS'], 8), (["GENTLEMAN'S", 'MAGAZINE'], 7), (['ANNUAL', 'REGISTER'], 8),
    (['BRITISH', 'BIRDS'], 2), (["STERNE'S", 'WORKS'], 5), (['UNIVERSAL', 'GEOGRAPHY'], 4), (['WORLD', '~DISPLAYED'], 6), (['BRITISH', 'POETS'], 8),
    (["TILLOTSON'S", 'SERMONS'], 6), (['MODERN', 'TRAVELS'], 6), (['FARMER\'S', 'CALENDAR'], 3), (["CLARENDON'S", 'REBELLION'], 6), (['STATE', 'TRIALS'], 5),
    (['BOTANICAL', 'MAGAZINE'], 7), (['LINNÆAN', 'SYSTEM'], 3), (["ROLLIN'S", 'ANCIENT', 'HISTORY'], 6), (['CYCLO-', 'PÆDIA'], 5), (['MUSEUM', 'RUSTICUM'], 4),
    (['NAVAL', 'CHRONICLE'], 6), (["HERVEY'S", 'MEDITATIONS'], 2), (["DON", 'QUIXOTE'], 4), (["EVELYN'S", 'MEMOIRS'], 2), (['ARCHÆ-', 'OLOGIA'], 6)]
ONES = ["EUCLID'S|ELEMENTS", 'TUTOR\'S|ASSISTANT', "BUTLER'S|GEOGRAPHY", "MANGNALL'S|QUESTIONS", "GUTHRIE'S|GRAMMAR", '~ON THE USE|~OF THE|GLOBES', "WATTS'S|HYMNS",
        "PALEY'S|NATURAL|THEOLOGY", "WHITE'S|SELBORNE", 'THEORY|~OF THE|EARTH', 'SUB-|TERRANEAN|TRAVELS', 'MUNDUS|SUBTER-|RANEUS', 'TREATISE|~ON|WELLS', 'LATITUDE|~AND|LONGITUDE',
        'TABLES|~OF|LOGARITHMS', '~OF|FALLING|BODIES', 'THE|ANTIPODES', 'ATLAS|MINIMUS', 'GENERAL|ATLAS', 'ARITH-|METICK', 'PRACTICAL|SERMONS', 'BOOK OF|TRADES', 'HERBAL',
        'BRITISH|MOTHS', 'CONCHOLOGY', "WALTON'S|ANGLER", "ÆSOP'S|FABLES", 'HOLY|BIBLE', 'COMMON|PRAYER', "PILGRIM'S|PROGRESS", 'PARADISE|LOST', 'COUNTRY|HOUSEWIFE',
        'DOMESTIC|COOKERY', 'CLOCK|~AND|WATCH WORK', 'ELEMENTS|~OF|GEOLOGY', "ROBINSON|CRUSOE", 'SURVEYING', 'OPTICKS', 'NEW|ZEALAND', 'TERRA|AUSTRALIS', 'RABBITS|~AND|HARES',
        'LATIN|GRAMMAR', 'FRENCH|LESSONS', 'QUADRUPEDS', 'PSALMS', "BURNET'S|THEORY", 'SOLITARY|WALKS', 'HYDRO-|STATICKS', 'MINERALOGY', 'CARD|GAMES', 'LAWS OF|CHESS', 'DORMOUSE|~AND OTHER|TALES',
        'HISTORY|~OF THE|TEA PLANT', 'HATTERS|~AND|FURRIERS', 'FLAMINGOES', 'CROQUET', 'CATER-|PILLARS', 'LOOKING-|GLASSES']

CALF = [(128, 92, 58), (104, 72, 47), (82, 56, 39), (142, 107, 70), (66, 46, 35), (112, 78, 51), (92, 64, 44), (54, 40, 32), (72, 51, 38), (118, 76, 46)]
MOR = [(88, 36, 31), (76, 30, 28), (54, 58, 46), (46, 52, 43), (52, 54, 60), (40, 33, 30), (104, 46, 36), (62, 40, 32)]
CLOTH = [(54, 62, 46), (66, 50, 38), (54, 57, 64), (80, 46, 40), (92, 72, 50), (44, 44, 42), (72, 64, 68), (60, 70, 64)]
LABEL = [(100, 41, 34), (86, 35, 31), (45, 62, 47), (38, 33, 31), (114, 70, 47), (62, 42, 33)]
# colour plan: (share, leather colours, cloth colours, label numbers that stand out on it)
FAM = dict(red=(.21, [(104, 38, 33), (88, 32, 30), (106, 47, 36)], [(96, 44, 40), (86, 42, 44)], (2, 3)),
           green=(.17, [(42, 60, 46), (52, 66, 46), (40, 54, 47)], [(48, 64, 50), (64, 74, 52)], (0, 1)),
           navy=(.16, [(42, 51, 74), (36, 44, 64), (52, 61, 80)], [(46, 55, 76), (60, 68, 82)], (0, 4)),
           tan=(.16, [(150, 114, 76), (142, 104, 66), (158, 127, 88)], [(130, 108, 76), (122, 100, 72)], (0, 2, 3)),
           brown=(.19, [(112, 74, 46), (98, 62, 40), (122, 80, 46)], [(92, 64, 44), (84, 60, 48)], (0, 1, 2)),
           black=(.11, [(42, 35, 32), (50, 38, 34)], [(44, 43, 42), (52, 50, 54)], (0, 4)))


def recolour(designs):
    """new colours only, by set: neighbours on the shelf differ, shares stay balanced. Sizes, bands and layout are untouched."""
    p = OUT + '/order.json'
    if not os.path.exists(p): return designs
    near = {}; seq = []
    for r in json.load(open(p)).values():
        q = [s for i, s in enumerate(r) if i == 0 or r[i - 1] != s]; seq += q
        for a, b in zip(q, q[1:]): near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
    by = {}
    for d in designs: by.setdefault(d['set'], []).append(d)
    rng = np.random.default_rng(1791); got = {}; n = dict.fromkeys(FAM, 0.)
    for s in list(dict.fromkeys(seq)) + sorted(set(by) - set(seq)):
        D = by[s]; k = D[0]['kind']
        if k in ('vellum', 'boards'): got[s] = 'pale'; continue
        ban = [got.get(x) for x in near.get(s, [])]; pick = min(FAM, key=lambda f: (n[f] + 1) / FAM[f][0] + 1e3 * ban.count(f) + (6 if f == 'tan' and 'pale' in ban else 0) + rng.random() * 9)
        got[s] = pick; n[pick] += len(D) ** .5; share, lea, clo, labs = FAM[pick]; c = np.array((clo if k == 'cloth' else lea)[rng.integers(3 if k != 'cloth' else 2) % len(clo if k == 'cloth' else lea)]) * rng.uniform(.92, 1.08)
        l1 = int(labs[rng.integers(len(labs))]); l2 = l1 if rng.random() < .5 else int(labs[rng.integers(len(labs))]); br = bool(rng.random() < (.5 if pick in ('red', 'green', 'navy', 'black') else .22)); fu = bool(rng.random() < .65)
        for d in D: d.update(color=[float(v) for v in c], lab=l1, lab2=l2, bright=br, fam=pick, full=d['full'] or (br and fu))
    return designs


def make_designs():
    rng = np.random.default_rng(1865)
    slots = [(s, r, c) for s in ROWS for r, c in enumerate(ROWS[s])]
    designs = []; sets = [list(x) for x in SETS]; rng.shuffle(sets); ones = list(ONES); rng.shuffle(ones); si = oi = 0; sid = 0
    for s, r, c in slots:
        y = sum(HMM[k] * PX for k in ROWS[s][:r]); x = 0
        while True:
            left = (SHEET - x) / PX
            if left < RNG_W[c][0] + 3: break
            isset = rng.random() < .5
            kind = rng.choice(['calf', 'half', 'morocco', 'sheep', 'vellum', 'cloth', 'boards'], p=[.36, .20, .11, .11, .08, .11, .03])
            if c == 'L' and kind == 'cloth': kind = 'half'
            n = 1
            if isset:
                lines, n = sets[si % len(sets)]; si += 1
                if kind in ('boards',): kind = 'calf'
                if c == 'L': n = min(n, 4)
                if si > len(sets): n = min(n, 4)
            else:
                lines = ones[oi % len(ones)].split('|'); oi += 1
            h = float(rng.triangular(RNG_H[c][0], RNG_H[c][0] + .72 * (RNG_H[c][1] - RNG_H[c][0]), RNG_H[c][1]))
            w0 = float(np.clip(rng.gamma(4.5, RNG_W[c][1] / 11.), *RNG_W[c]))
            if isset: w0 = float(np.clip(w0, RNG_W[c][0] + 4, RNG_W[c][1] * .75))
            nb = int(rng.choice([4, 5, 5, 5, 6])) if kind in ('calf', 'sheep', 'morocco') or (kind == 'half' and rng.random() < .6) else 0
            if w0 < 15: nb = 0
            pal = MOR if kind == 'morocco' or (kind == 'half' and rng.random() < .6) else CLOTH if kind == 'cloth' else CALF
            col = [float(v) for v in np.array(pal[rng.integers(len(pal))]) * rng.uniform(.88, 1.1)]
            if kind == 'vellum': col = [float(v) for v in np.array((206, 184, 142)) * rng.uniform(.82, 1.02)]
            if kind == 'boards': col = [float(v) for v in np.array([(128, 126, 118), (138, 122, 100), (108, 110, 110)][rng.integers(3)]) * .95]
            top = 9 + h * .015; bot = 12 + h * .045
            zs = [bot + (h - top - bot) * (i + 1) / (nb + 1) for i in range(nb)]
            sty = dict(kind=str(kind), color=col, bands=zs, nb=nb, lines=lines, wear=float(np.clip(rng.beta(2, 3.3) + (.12 if kind == 'sheep' else 0) - (.1 if kind == 'morocco' else 0), .08, .95)),
                       lab=int(rng.integers(len(LABEL))), lab2=int(rng.integers(len(LABEL))), nolabel=bool(rng.random() < .16), full=bool(rng.random() < .33), orn=int(rng.integers(7)), rules=int(rng.integers(4)),
                       font=str(rng.choice(['FellEng', 'FellPica', 'FellGP', 'FellDP', 'OldStd', 'Caslon'])), speck=bool(rng.random() < .35), press=bool(rng.random() < .24),
                       roman=bool(rng.random() < .35), round=float(rng.uniform(.18, .42)), hand=str(rng.choice(['Petit', 'FellPicaIt', 'OldStdIt', 'FellDPIt'])), styseed=int(rng.integers(1 << 30)))
            sid += 1
            for v in range(n):
                w = w0 * (1 + rng.normal() * .10) if n > 1 else w0
                hh = min(h + rng.normal() * .5, HMM[c] - 1.5)
                if x + w * PX + 6 > SHEET:
                    if v == 0: w = min(w, left - 3)
                    if x + w * PX + 6 > SHEET or w < RNG_W[c][0]: x = SHEET; break
                wp = int(round(w * PX))
                designs.append(dict(sty, id=len(designs), sheet=s, cls=c, x=x + 2, y=y + 2, w=wp / PX, h=int(hh * PX) / PX, set=sid, vol=v + 1 if n > 1 else 0, nvol=n))
                x += wp + 5
            if x >= SHEET - RNG_W[c][0] * PX: break
    return recolour(designs)


# ---- gilt tools, drawn from scratch
def _petal(d, x, y, a, L, wd, f, vein=True):
    t = np.linspace(0, 1, 9); w = wd * np.sin(math.pi * t ** .8); c, s = math.cos(a), math.sin(a); A = [(x + L * q * c - k * s, y + L * q * s + k * c) for q, k in zip(t, w)]; B = [(x + L * q * c + k * s, y + L * q * s - k * c) for q, k in zip(t, w)]; d.polygon(A + B[::-1], fill=f)
    if vein and wd > 3: d.line([(x + L * .15 * c, y + L * .15 * s), (x + L * .75 * c, y + L * .75 * s)], fill=0, width=1)


def _vol(d, x, y, r, a, k, f, lw, turns=1.15):
    """a volute starting at x,y heading along a, curling by k"""
    n = 26; px, py = x, y; P = [(px, py)]; h = a
    for i in range(n): q = i / n; st = r * .30 * (1 - q * .72); h += k * (.10 + .42 * q); px += st * math.cos(h); py += st * math.sin(h); P.append((px, py))
    d.line(P, fill=f, width=lw); d.ellipse([px - lw, py - lw, px + lw, py + lw], fill=f)


def _dot(d, x, y, r, f): d.ellipse([x - r, y - r, x + r, y + r], fill=f)


def ornament(d, cx, cy, r, k, f=255):
    """built from small tools the way a finisher does it: leaves, volutes, dots, a centre"""
    r *= .50 if k == 5 else 1; lw = max(1, int(r * .045)); P = lambda a, q: (cx + math.cos(a) * r * q, cy + math.sin(a) * r * q); H = math.pi / 2
    if r < 14:
        for i in range(4): _petal(d, *P(i * H, .12), i * H, r * .85, r * .20, f, False); _dot(d, *P(i * H + H / 2, .62), max(1, r * .10), f)
        return
    if k == 0:      # flower in a ring of dots
        for i in range(8): _petal(d, *P(i * H / 2, .12), i * H / 2, r * .42, r * .10, f)
        _dot(d, cx, cy, r * .11, f)
        for i in range(20): _dot(d, *P(i * math.pi / 10, .70), r * .035, f)
        for i in range(4): _petal(d, *P(i * H, .76), i * H, r * .30, r * .08, f); [_vol(d, *P(i * H + H / 2, .78), r * .30, i * H + H / 2 + s * .9, s * .9, f, lw) for s in (-1, 1)]
    elif k == 1:    # sprig with tendrils
        d.line([(cx, cy + r), (cx + r * .05, cy + r * .3), (cx, cy - r * .5)], fill=f, width=lw + 1)
        for i in range(4):
            y = cy + r * (.72 - i * .32); q = r * (.50 - i * .06)
            for s in (-1, 1): _petal(d, cx, y, -H + s * 1.0, q, q * .20, f); _vol(d, cx, y - r * .1, r * .20, -H + s * .7, s * .8, f, lw)
        for i in range(5): _petal(d, cx, cy - r * .55, -H + (i - 2) * .55, r * .36, r * .07, f, False)
        _dot(d, cx, cy - r * .55, r * .07, f)
    elif k == 2:    # lozenge
        for i in range(4):
            a = i * H; L = 1. if i % 2 else .72; _petal(d, *P(a, .16), a, r * .44 * L, r * .11, f); _dot(d, *P(a, .70 * L), r * .05, f); _petal(d, *P(a, .76 * L), a, r * .22, r * .05, f, False)
            for s in (-1, 1): _vol(d, *P(a, .30), r * .34, a + s * .55, s * .75, f, lw); _petal(d, *P(a + H / 2, .20), a + H / 2 + s * .35, r * .30, r * .05, f, False)
            _dot(d, *P(a + H / 2, .60), r * .04, f)
        d.ellipse([cx - r * .10, cy - r * .10, cx + r * .10, cy + r * .10], outline=f, width=lw)
    elif k == 3:    # urn with flowers
        d.chord([cx - r * .40, cy - r * .42, cx + r * .40, cy + r * .48], 0, 180, fill=f); [d.line([(cx + i * r * .11, cy + r * .06), (cx + i * r * .07, cy + r * .42)], fill=0, width=lw) for i in range(-3, 4)]
        d.rectangle([cx - r * .46, cy - r * .05, cx + r * .46, cy + r * .02], fill=f); d.polygon([(cx - r * .06, cy + r * .46), (cx + r * .06, cy + r * .46), (cx + r * .20, cy + r * .74), (cx - r * .20, cy + r * .74)], fill=f); d.rectangle([cx - r * .28, cy + r * .78, cx + r * .28, cy + r * .84], fill=f)
        for s in (-1, 1): _vol(d, cx + s * r * .42, cy - r * .02, r * .30, s * .2 + (0 if s > 0 else math.pi), s * .8, f, lw)
        for i in range(-3, 4):
            a = -H + i * .30; q = .80 - abs(i) * .07; d.line([(cx + i * r * .04, cy - r * .06), (cx + math.cos(a) * r * q, cy + math.sin(a) * r * q)], fill=f, width=lw); x, y = cx + math.cos(a) * r * q, cy + math.sin(a) * r * q; [_dot(d, x + math.cos(b) * r * .055, y + math.sin(b) * r * .055, r * .035, f) for b in np.linspace(0, 5, 5)]; _petal(d, (cx + x) / 2, (cy + y) / 2, a + .6 * (1 if i >= 0 else -1), r * .17, r * .035, f, False)
    elif k == 4:    # interlaced quatrefoil
        for i in range(4):
            x, y = P(i * H, .42)
            for q in (.40, .33): d.ellipse([x - r * q, y - r * q, x + r * q, y + r * q], outline=f, width=lw)
            _dot(d, x, y, r * .07, f); _petal(d, *P(i * H + H / 2, .60), i * H + H / 2, r * .28, r * .07, f, False)
        _dot(d, cx, cy, r * .08, f)
    elif k == 5:    # paired volutes
        for sx in (-1, 1):
            for sy in (-1, 1): a = math.atan2(sy * 1.3, sx); _vol(d, cx, cy + sy * r * .1, r * .62, a, sx * sy * .55, f, lw + 1); _vol(d, cx, cy + sy * r * .5, r * .34, a, sx * sy * .8, f, lw); _petal(d, cx, cy + sy * r * .55, sy * H, r * .40, r * .08, f)
        _dot(d, cx, cy, r * .08, f); [_dot(d, cx + s * r * .30, cy, r * .045, f) for s in (-1, 1)]
    else:
        for i in range(3): d.line([cx - r * (.9 - i * .3), cy - r * .3 + i * r * .3, cx + r * (.9 - i * .3), cy - r * .3 + i * r * .3], fill=f, width=lw)


def title_lines(d, lines, x0, x1, y0, y1, fname, fill, maxcap):
    """fit title lines between x0..x1, y0..y1"""
    W = (x1 - x0) * .84
    caps = []
    for s in lines:
        small = s[0] == '~'; t = s.lstrip('~'); cap = maxcap * (.55 if small else 1)
        f = capfit(fname, cap); tr = cap * .08
        w = text_w(t, f, tr)
        if w > W: cap *= W / w
        caps.append((t, cap, small))
    big = [c for _, c, s in caps if not s]
    lim = min(big) * 1.35
    caps = [(t, min(c, lim if not s else lim * .55)) for t, c, s in caps]
    tot = sum(c for _, c in caps); gap = (y1 - y0 - tot) / (len(caps) + 1)
    if gap < maxcap * .28:
        k = (y1 - y0) / (tot + maxcap * .3 * (len(caps) + 1)); caps = [(t, c * min(1, k)) for t, c in caps]; tot = sum(c for _, c in caps)
    gap = min((y1 - y0 - tot) / (len(caps) + 1), maxcap * .75)
    y = (y0 + y1) / 2 - (tot + gap * (len(caps) - 1)) / 2
    for t, c in caps:
        y += c; draw_text(d, (x0 + x1) / 2, y, t, capfit(fname, c), fill, c * .08); y += gap


ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']


def spine(D):
    q = PX * SS; w, h = int(D['w'] * q), int(D['h'] * q)
    st = np.random.default_rng(D['styseed']); rng = np.random.default_rng(seed('sp', D['id']))
    kind, wear, wm, hm = D['kind'], D['wear'], D['w'], D['h']
    wear = float(np.clip(wear + rng.normal() * .10, .05, 1))
    leather = kind in ('calf', 'half', 'morocco', 'sheep')
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u = xx / w * 2 - 1; ymm = yy / q; zmm = hm - ymm
    base = rgb(*D['color']) * (1 + rng.normal() * .05)
    big = fbm(h, w, 45 * q, rng, 3); mid = fbm(h, w, 9 * q, rng, 4); fine = fbm(h, w, 1.6 * q, rng, 3)
    # sheet surfaces
    if leather:
        tx = {'morocco': 'Leather008/Leather008_2K-JPG_Displacement.jpg', 'sheep': 'Leather021/Leather021_2K-JPG_Displacement.jpg'}.get(kind, 'Leather026/Leather026_2K-JPG_Displacement.jpg')
        grain = np.clip(surf(tx, h, w, rng, .8), -2.5, 2.5) / 2.5
    elif kind == 'cloth':
        grain = np.clip(surf('book_pattern/book_pattern_disp_2k.jpg' if os.path.exists(TEX + '/book_pattern/book_pattern_disp_2k.jpg') else 'book_pattern/book_pattern_diff_2k.jpg', h, w, rng, 1), -2.5, 2.5) / 2.5
    else:
        grain = np.clip(surf('Paper001/Paper001_2K-JPG_Displacement.jpg', h, w, rng, .7), -2.5, 2.5) / 2.5
    col = np.ones((h, w, 3), np.float32) * base
    amp = {'cloth': .5, 'morocco': .6, 'vellum': .28, 'boards': .4}.get(kind, 1.)
    col *= (1 + amp * (.20 * big + .20 * mid + .08 * fine) + .07 * grain)[..., None]
    height = .5 + .07 * grain + .03 * mid
    rough = {'morocco': .33, 'calf': .36, 'half': .38, 'sheep': .47, 'cloth': .82, 'vellum': .42, 'boards': .88}[kind] + .06 * mid - .03 * grain
    if D['speck'] and kind in ('calf', 'half', 'sheep'):      # acid-sprinkled calf
        sp = noise(h, w, .55 * q, rng) + .5 * noise(h, w, 1.3 * q, rng); col *= (1 - .42 * ss(.62, .95, sp))[..., None]
    # sun: the middle of the spine is bleached and browner, the joints keep their colour
    fade = (.35 + .4 * wear) * np.exp(-(u * 1.25) ** 2) * (.75 + .5 * big)
    grey = col.mean(2, keepdims=True); bleached = grey * rgb(300, 246, 190) * .98
    col = mix(col, bleached, np.clip(fade * (.62 if kind in ('morocco', 'cloth', 'half') else .30), 0, 1))
    under = base * .5 + rgb(160, 122, 86) * .5 if leather else rgb(170, 154, 128) if kind == 'cloth' else base * .8
    # gilt, blind and label drawing
    G = Image.new('L', (w, h), 0); dg = ImageDraw.Draw(G); B = Image.new('L', (w, h), 0); db = ImageDraw.Draw(B); K = Image.new('L', (w, h), 0); dk = ImageDraw.Draw(K)
    Y = lambda z: (hm - z) * q
    lw = max(2, int(.32 * q)); bands = D['bands']; nb = len(bands); bw = 2.6 + hm * .004
    labels = []; gilt_ok = kind not in ('vellum', 'boards')
    if nb or kind in ('half', 'calf', 'sheep'):
        edges = [6 + hm * .03] + (bands if nb else [6 + hm * .03 + (hm - 14 - hm * .03) * (i + 1) / 6 for i in range(5)]) + [hm - 5]
        n = len(edges) - 1
        for i, z in enumerate(edges[1:-1]):
            for s in (-1, 1):
                if D['rules'] >= 1 or not nb: dg.line([0, Y(z + s * (bw * .5 + .9 if nb else .5)), w, Y(z + s * (bw * .5 + .9 if nb else .5))], fill=255, width=lw)
                if D['rules'] == 3: dg.line([0, Y(z + s * (bw * .5 + 2.0)), w, Y(z + s * (bw * .5 + 2.0))], fill=200, width=max(1, lw // 2))
                if D['rules'] == 0: db.line([0, Y(z + s * (bw * .5 + 1)), w, Y(z + s * (bw * .5 + 1))], fill=255, width=lw + 2)
            if D['rules'] >= 2 and nb:       # hatched roll on the band itself
                for x in range(0, w, int(1.1 * q)): dg.line([x, Y(z - .5), x + .5 * q, Y(z + .5)], fill=210, width=max(1, lw // 2))
        dg.line([0, Y(4.5), w, Y(4.5)], fill=255, width=lw); dg.line([0, Y(hm - 3.6), w, Y(hm - 3.6)], fill=255, width=lw)
        ti = n - 2; vi = n - 4 if n > 4 else 0
        pad = (bw * .5 + 1.6) if nb else 1.2
        comp = [(edges[i] + pad, edges[i + 1] - pad) for i in range(n)]
        if D['full'] and gilt_ok:
            for i, (a, b) in enumerate(comp):
                if i == ti: continue
                r = min((b - a) * .40, wm * .36) * q; ornament(dg, w / 2, Y((a + b) / 2), r, D['orn'] if D['orn'] < 6 else 2)
                m = 1.4 * q; k = min(r * .30, 1.9 * q)
                if D['rules'] == 3 and wm > 20:
                    dg.rectangle([m, Y(b) + 2, w - m, Y(a) - 2], outline=210, width=max(1, lw // 2))
                    for ex in (m + k * 1.3, w - m - k * 1.3):
                        for ey in (Y(b) + k * 1.4, Y(a) - k * 1.4): ornament(dg, ex, ey, k, 2)
        elif D['orn'] < 4 and gilt_ok:
            for i, (a, b) in enumerate(comp):
                if i not in (ti, vi): ornament(dg, w / 2, Y((a + b) / 2), min((b - a) * .26, wm * .22) * q, D['orn'])
        ta, tb = comp[ti]
        if not nb and n > 3: tb, ta = tb, comp[ti][0]
        lab = None if D['nolabel'] else LABEL[D['lab']]
        inset = 0 if rng.random() < 2 else 1
        if lab is not None: labels.append((ta - .8, tb + .8, lab, rng.random() < .05 + .10 * wear))
        dt = dg
        if wm >= 17:
            title_lines(dt, D['lines'], .04 * w, .96 * w, Y(tb) + 1.6 * q, Y(ta) - 1.6 * q, D['font'], 255, min(6.2, wm * .19) * q)
        else:
            t = ' '.join(s.lstrip('~') for s in D['lines']).replace('- ', ''); H0 = (tb - ta) * 1.0
            f = capfit(D['font'], min(3.2, wm * .28) * q); tw = f.getlength(t); k = min(1, H0 * q * .92 / tw); f = capfit(D['font'], max(1.7 * q, min(3.2, wm * .28) * q * k))
            im = Image.new('L', (int(f.getlength(t)) + 8, int(4 * f.size)), 0); ImageDraw.Draw(im).text((2, 2 * f.size), t, font=f, fill=255, anchor='lm'); im = im.rotate(-90, expand=True)
            G.paste(255, (int(w / 2 - im.width / 2), int(Y((ta + tb) / 2) - im.height / 2)), im)
        dg.line([.02 * w, Y(tb) + .5 * q, .98 * w, Y(tb) + .5 * q], fill=255, width=lw); dg.line([.02 * w, Y(ta) - .5 * q, .98 * w, Y(ta) - .5 * q], fill=255, width=lw)
        if D['vol']:
            va, vb = comp[vi]
            if lab is not None and st.random() < .75: labels.append((va - .8, vb + .8, LABEL[D['lab2']], rng.random() < .04 + .10 * wear))
            r = min((vb - va) * .3, wm * .24) * q
            dg.rectangle([w * .02, Y(vb) - 0, w * .98, Y(va)], outline=0)
            # clear any ornament under the number
            dg.rectangle([.06 * w, Y(vb) + .3 * q, .94 * w, Y(va) - .3 * q], fill=0)
            v = ROM[D['vol']] if D['roman'] else str(D['vol'])
            cap = min(6.5, wm * .26, (vb - va) * .32) * q
            if wm > 24 and st.random() < .5: draw_text(dg, w / 2, Y((va + vb) / 2) - cap * .55, 'VOL.', capfit(D['font'], cap * .5), 255, cap * .05); draw_text(dg, w / 2, Y((va + vb) / 2) + cap * .85, v, capfit(D['font'], cap * .95), 255)
            else: draw_text(dg, w / 2, Y((va + vb) / 2) + cap * .5, v, capfit(D['font'], cap), 255)
    elif kind in ('cloth', 'morocco'):
        t0 = hm * .70; t1 = hm * .90
        if wm >= 17: title_lines(dg, D['lines'], .05 * w, .95 * w, Y(t1), Y(t0), D['font'] if D['orn'] % 2 else 'OldStdB', 255, min(5.8, wm * .19) * q)
        else:
            t = ' '.join(s.lstrip('~') for s in D['lines']).replace('- ', ''); f = capfit('OldStd', min(3, wm * .26) * q); im = Image.new('L', (int(f.getlength(t)) + 8, int(4 * f.size)), 0)
            ImageDraw.Draw(im).text((2, 2 * f.size), t, font=f, fill=255, anchor='lm'); im = im.rotate(-90, expand=True)
            if im.height > h * .7: im = im.resize((int(im.width * h * .7 / im.height), int(h * .7)))
            G.paste(255, (int(w / 2 - im.width / 2), int(Y(hm * .62) - im.height / 2)), im)
        for z in (t1 + 5, t0 - 4):
            dg.line([.2 * w, Y(z), .8 * w, Y(z)], fill=255, width=lw)
        for z in (4, 6.5, hm - 4, hm - 6.5): (dg if D['rules'] > 1 else db).line([0, Y(z), w, Y(z)], fill=255, width=lw + 1)
        ornament(dg if D['full'] else db, w / 2, Y(hm * .40), wm * .28 * q, D['orn'] % 6)
        if D['vol']: draw_text(dg, w / 2, Y(hm * .56), 'VOL. ' + ROM[D['vol']], capfit(D['font'], min(3.4, wm * .10) * q), 255)
        for z in (hm * .2, hm * .23): db.line([0, Y(z), w, Y(z)], fill=255, width=lw + 2)
    elif kind == 'vellum':
        t = [s.lstrip('~').capitalize() for s in D['lines']]
        f = font(D['hand'], min(13.0, wm * .36) * q); y = Y(hm * .88)
        mw = max(f.getlength(s) for s in t)
        if mw > .86 * w: f = font(D['hand'], f.size * .86 * w / mw)
        for s in t: dk.text((w / 2 + rng.normal() * q * .5, y), s, font=f, fill=235, anchor='mm'); y += f.size * 1.02
        if D['vol']: dk.text((w / 2, y + f.size * .5), str(D['vol']) + '.', font=f, fill=235, anchor='mm')
        dk.line([w * .2, y + f.size * 1.1, w * .8, y + f.size * 1.1 + rng.normal() * q * .4], fill=190, width=max(1, lw // 2))
    lt = np.zeros((h, w), np.float32)
    for a, z1, c, gone in labels: lt = np.maximum(lt, ((zmm > a) & (zmm < z1)).astype(np.float32))
    if kind in ('cloth', 'morocco') and not nb: lt = ((zmm > hm * .55) & (zmm < hm * .92)).astype(np.float32)
    if nb and not labels: ti_ = comp[ti]; lt = ((zmm > ti_[0]) & (zmm < ti_[1])).astype(np.float32)
    paper = []   # (z0, z1, x0, x1, colour)
    if kind == 'boards':
        paper.append((hm * .70, hm * .86, .10, .90)); title_lines(dk, D['lines'], .14 * w, .86 * w, Y(hm * .855), Y(hm * .705), 'FellEng', 235, min(4, wm * .14) * q)
        dk.rectangle([.13 * w, Y(hm * .855), .87 * w, Y(hm * .705)], outline=220, width=max(1, lw // 2))
    # ---- wear masks
    rib = np.zeros((h, w), np.float32); groove = rib.copy()
    for z in bands:
        dz = np.abs(zmm - z); rib = np.maximum(rib, np.exp(-(dz / (bw * .42)) ** 2)); groove = np.maximum(groove, np.exp(-((dz - bw * .72) / 1.1) ** 2))
    head = np.exp(-ymm / 5.) + np.exp(-zmm / 4.5); joint = np.exp(-(1 - np.abs(u)) * wm * .5 / 2.0)
    n2 = fbm(h, w, 5 * q, rng, 5, gain=.62); n3 = fbm(h, w, 14 * q, rng, 5, sx=6 * q, gain=.6)
    rub = ss(.50, .95, .55 * joint + .55 * head + .55 * rib + .85 * n2 + .55 * wear - .12)
    flake = ss(.0, .07, n3 + .28 * joint + .3 * head + .16 * rib + (wear - 1.12) * .85) if leather else np.zeros_like(rub)
    if kind == 'morocco': flake *= .7
    # cracks: ridges of vertically stretched noise, plus fine cross-hatched craquelure
    cv = np.abs(fbm(h, w, 38 * q, rng, 4, sx=3.4 * q)); cr = 1 - ss(.0, .022 + .02 * wear, cv); cr *= ss(.25, .8, wear + .55 * noise(h, w, 30 * q, rng))
    cf = np.abs(fbm(h, w, 3.2 * q, rng, 3, sx=2.2 * q)); cr2 = (1 - ss(0, .05, cf)) * ss(.45, .9, wear + .6 * n2)
    crack = np.clip(cr + .45 * cr2, 0, 1) if leather else (cr * .3 if kind == 'vellum' else np.zeros_like(cr))
    # labels go on first, then everything wears together
    lab_m = np.zeros((h, w), np.float32); g = np.asarray(G, np.float32) / 255; b = np.asarray(B, np.float32) / 255; ink = np.asarray(K, np.float32) / 255
    for a, z1, c, gone in labels:
        ed = np.minimum(zmm - a, z1 - zmm) + .9 * n2 * (.3 + wear) - .35 * wear + np.minimum((1 - np.abs(u)) * wm * .5 - .8, .6); m = ss(-.05, .2, ed)
        if gone:       # lost label leaves a pale, gluey ghost
            keep = ss(.1, .16, n3 + .1); col = mix(col, col * rgb(290, 270, 250) + .02, m * .5 * (1 - keep)); g = g * (1 - m * (1 - keep)); m = m * keep
        lc = rgb(*c) * (1 + .18 * mid + .10 * fine + .05 * grain)[..., None]; col = mix(col, lc, m); lab_m = np.maximum(lab_m, m)
    height = height + .06 * lab_m; rough = rough - .05 * lab_m
    # blind tooling
    col *= (1 - .38 * b)[..., None]; height -= .10 * cv2.GaussianBlur(b, (0, 0), 1.2)
    # handling dirt, in hollows and at the edges
    dirt = np.clip(.55 * groove * (.6 + .6 * n2) + .30 * joint * (1 - rub) + .25 * ss(.1, .8, -big), 0, 1); col *= (1 - .55 * dirt)[..., None]
    # gilt survives in patches
    gw = np.clip(ss(-.55, .16, .85 * n2 + .55 * fine + .52 - 1.15 * wear * (.6 + .5 * np.abs(u)) - .55 * rib * wear + .42 * lt + .5 * bool(D.get('bright'))), 0, 1); g = cv2.GaussianBlur(g, (0, 0), .7) * gw * (1 - .9 * flake) * (1 if D.get('bright') else .76)
    gc = mix(np.ones((h, w, 3), np.float32) * (rgb(226, 184, 104) if D.get('bright') else rgb(192, 154, 92)), rgb(226, 188, 116), lt) * (1 + .22 * fine + .15 * mid)[..., None]; col = mix(col, gc, g * .92); rough = rough * (1 - g) + (.29 if D.get('bright') else .40) * g; height -= .04 * g
    # rubbing and loss
    ur = under * (1 + .16 * mid + .14 * fine)[..., None]
    col = mix(col, ur, rub * (.55 if leather else .45) * (1 - .3 * lab_m)); rough += .16 * rub
    fe = np.clip(cv2.GaussianBlur(flake, (0, 0), 2.5) * 4 * (1 - cv2.GaussianBlur(flake, (0, 0), 2.5)), 0, 1)
    col = mix(col, ur * 1.06, flake * .9); col *= (1 - .28 * fe * (1 - flake))[..., None]; rough = rough * (1 - flake) + .88 * flake; height -= .12 * flake
    col = mix(col, ur * .42 if wear < .55 else ur * .7, crack * .8); height -= .28 * crack; rough += .1 * crack
    if kind == 'vellum':
        st1 = ss(-.05, 1.15, big + .6 * mid); col = mix(col, col * rgb(200, 172, 130), st1 * .62); col *= (1 - .32 * head.clip(0, 1) - .22 * joint)[..., None]
        ink = ink * np.clip(.86 + .5 * fine, 0, 1) * gw; col = mix(col, rgb(62, 42, 28) * np.ones_like(col), ink * .95)
    if kind == 'cloth':
        fr = ss(.8, 1.15, head + .5 * n2 + .25 * wear); col = mix(col, rgb(176, 158, 128) * (1 + .2 * grain)[..., None], fr * .8); height -= .2 * fr
    for z0, z1, a, bb in paper:
        m = ss(0, .3, np.minimum(np.minimum(zmm - z0, z1 - zmm), np.minimum(xx / w - a, bb - xx / w) * wm) + .5 * n2)
        pc = rgb(196, 178, 140) * (1 + .12 * mid - .1 * head)[..., None]; pc = mix(pc, rgb(48, 38, 30) * np.ones_like(col), ink * .85); col = mix(col, pc, m); rough = mix(rough, np.full_like(rough, .85), m); height += .05 * m
    if D['press'] and wm > 15:      # library press mark on a slip near the foot
        z0 = 9 + 8 * rng.random(); a = max(.12, .5 - 7. / wm); m0 = np.minimum(np.minimum(zmm - z0, z0 + 11 - zmm), np.minimum(xx / w - a, 1 - a - xx / w) * wm); m = ss(0, .3, m0 + .35 * n2)
        P = Image.new('L', (w, h), 0); dp = ImageDraw.Draw(P); s = '%s %d' % ('ABCDEFGHKLM'[rng.integers(11)], rng.integers(1, 12)); s2 = str(rng.integers(1, 99)); f = font('Homemade', min(5.2, wm * .22) * q)
        dp.text((w / 2, Y(z0 + 7.6)), s, font=f, fill=230, anchor='mm'); dp.text((w / 2, Y(z0 + 3)), s2, font=f, fill=230, anchor='mm')
        pc = rgb(192, 172, 130) * (1 + .15 * mid + .06 * fine)[..., None]; pc = mix(pc, rgb(60, 44, 34) * np.ones_like(col), np.asarray(P, np.float32) / 255 * .85)
        col = mix(col, pc * (1 - .25 * (m0 < .5)[..., None]), m); rough = mix(rough, np.full_like(rough, .85), m); height += .05 * m; g = g * (1 - m)
    # soot settles toward the head of the spine
    col *= (1 - .22 * np.exp(-ymm / 10.) * (1 - .5 * rub))[..., None]
    data = np.stack([np.clip(rough, .2, .95), np.clip(height, 0, 1), np.clip(g, 0, 1)], -1)
    W2, H2 = int(D['w'] * PX), int(D['h'] * PX)
    return D['id'], cv2.resize(np.clip(col, .012, .92), (W2, H2), interpolation=cv2.INTER_AREA), cv2.resize(data, (W2, H2), interpolation=cv2.INTER_AREA)


if __name__ == '__main__':
    only = [int(a) for a in sys.argv[1].split(',')] if len(sys.argv) > 1 else list(ROWS)
    Ds = make_designs(); print(len(Ds), 'designs')
    todo = [d for d in Ds if d['sheet'] in only]
    C = {s: np.full((SHEET, SHEET, 3), .2, np.float32) for s in only}; T = {s: np.full((SHEET, SHEET, 3), .5, np.float32) for s in only}
    with Pool(6) as p:
        for i, c, t in p.imap_unordered(spine, todo, 4):
            d = Ds[i]; x, y, w, h = d['x'], d['y'], c.shape[1], c.shape[0]
            # extend edges by two pixels so filtering never picks up the background
            for A, a, s in ((C, c, d['sheet']), (T, t, d['sheet'])):
                pd = cv2.copyMakeBorder(a, 2, 2, 2, 2, cv2.BORDER_REPLICATE); y0, x0 = max(0, y - 2), max(0, x - 2)
                A[s][y0:y0 + h + 4, x0:x0 + w + 4] = pd[:min(h + 4, SHEET - y0), :min(w + 4, SHEET - x0)]
    for s in only: save(f'{OUT}/spine{s}_c.png', C[s]); save(f'{OUT}/spine{s}_d.png', T[s])
    json.dump(Ds, open(OUT + '/designs.json', 'w')); print('done')
