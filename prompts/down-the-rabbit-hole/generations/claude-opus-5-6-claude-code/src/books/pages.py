"""Two 4K sheets of pages, 24 cells each (682 x 1024 px, 6.2 px per mm = 110 x 165 mm).  python pages.py A|B
A: leaves of the open books.  B: the loose sheets, front and back."""
import sys, math
from multiprocessing import Pool
from common import *
from pics import paper, engrave, hatch, foxing, CELLS, Wash
CW, CH = 682, 1024; S = 2
raw = open('/root/work/alice/src/books/ch1.txt', encoding='utf8').read().split('\n\n\n', 1)[1]
PARAS = [' '.join(p.split()) for p in raw.split('\n\n') if p.strip() and '*' not in p]


def runs(t):
    """words with an italic flag from _marks_"""
    out = []; it = False
    for w in t.split():
        a = w.startswith('_') or w[1:2] == '_'; e = w.rstrip('.,;:!?”’)—').endswith('_'); it = it or a; out.append((w.replace('_', ''), it)); it = it and not e
    return out


class Page:
    def __init__(s, k, size=30, face=('OldStd', 'OldStdIt'), m=(84, 88, 78, 96)):
        s.k, s.size = k, size; s.i = Image.new('L', (CW * S, CH * S), 0); s.d = ImageDraw.Draw(s.i); s.f = font(face[0], size * S); s.fi = font(face[1], size * S); s.face = face; s.l, s.t, s.r, s.b = m; s.y = s.t; s.lead = size * 1.24; s.w = CW - s.l - s.r

    def full(s): return s.y + s.lead > CH - s.b

    def head(s, t, n, left):
        f = font(s.face[1], s.size * .92 * S); y = (s.t - 26) * S; draw_text(s.d, CW / 2 * S, y, t, font(s.face[0], s.size * .62 * S), 235, 4); s.d.text(((s.l if left else CW - s.r) * S, y), str(n), font=font(s.face[0], s.size * .8 * S), fill=240, anchor='ls' if left else 'rs')

    def para(s, words, indent=True, start=0):
        """justified; returns the index of the first word that did not fit"""
        i = start; first = start == 0; sp = s.f.getlength(' ')
        while i < len(words):
            if s.full(): return i
            x0 = (s.size * 1.1 if first and indent else 0) * S; W = s.w * S - x0; j = i; tot = 0
            while j < len(words):
                w = (s.fi if words[j][1] else s.f).getlength(words[j][0])
                if tot + w + (j - i) * sp * .82 > W and j > i: break
                tot += w; j += 1
            last = j >= len(words); g = sp if last else (W - tot) / max(1, j - i - 1); x = s.l * S + x0; yb = (s.y + s.size) * S
            for w, it in words[i:j]: f = s.fi if it else s.f; s.d.text((x, yb), w, font=f, fill=255, anchor='ls'); x += f.getlength(w) + g
            s.y += s.lead; i = j; first = False
        return i

    def line(s, y, t, size, face=None, track=0, x=None, f=255, anchor='m'): draw_text(s.d, (x if x is not None else (s.l + CW - s.r) / 2) * S, y * S, t, font(face or s.face[0], size * S), f, track * S, anchor)

    def rule(s, y, a=0., b=1., w=2): s.d.line([((s.l + s.w * a) * S, y * S), ((s.l + s.w * b) * S, y * S)], fill=230, width=w)


def flow(k0, n, start_para=0, head_="DOWN THE RABBIT-HOLE.", first_no=1, opening=True, size=30):
    """set n pages of the chapter"""
    out = []; pi, wi = start_para, 0
    for q in range(n):
        p = Page(k0 + q, size)
        if q == 0 and opening: p.line(168, 'CHAPTER I.', 34, track=5); p.rule(200, .42, .58); p.line(250, 'DOWN THE RABBIT-HOLE.', 27, track=3); p.y = 300
        else: p.head(head_ if (first_no + q) % 2 else 'ALICE’S ADVENTURES', first_no + q, (first_no + q) % 2 == 0)
        while not p.full() and pi < len(PARAS):
            w = runs(PARAS[pi])
            if q == 0 and opening and pi == start_para and wi == 0:      # drop capital over two lines
                c = font('OldStd', 92 * S); p.d.text((p.l * S, (p.y + 67) * S), w[0][0][0], font=c, fill=255, anchor='ls'); cw = c.getlength(w[0][0][0]) / S + 6; w[0] = (w[0][0][1:].upper(), False); l0, w0 = p.l, p.w; p.l += cw; p.w -= cw; b0 = p.b; p.b = CH - p.y - 2 * p.lead - 2; e = p.para(w, False); p.b = b0; p.l, p.w = l0, w0; wi = e
                if wi < len(w): wi = p.para(w, False, wi)
            else: wi = p.para(w, True, wi)
            if wi >= len(w): pi += 1; wi = 0
        out.append((p, 'text'))
    return out


def ink_of(name):
    """dark-line picture taken from our own plates"""
    im = cv2.imread(OUT + '/pics/' + name + '.png'); return None if im is None else im[..., ::-1].astype(np.float32) / 255


def plate(k, name, title, crop=None):
    p = Page(k); return p, 'plate', name, title, crop


def tables(k, no, kind):
    p = Page(k, 23); rng = np.random.default_rng(k)
    if kind == 'mult':
        p.head('THE TUTOR’S ASSISTANT.', no, no % 2 == 0); p.line(130, 'MULTIPLICATION TABLE.', 27, track=2); p.rule(146); cw = p.w / 13
        for i in range(1, 13):
            for j in range(1, 13): p.line(181 + i * 48, str(i * j), 23 if i * j < 100 else 17, x=p.l + cw * (j + .4), anchor='r')
        for i in range(13): p.d.line([((p.l + cw * (i + .55)) * S, 196 * S), ((p.l + cw * (i + .55)) * S, 772 * S)], fill=120, width=1); p.rule(196 + i * 48, .03, 1, 1)
        p.line(830, 'Four times Three is Twelve.', 26, 'OldStdIt'); p.line(866, 'Learn this by Heart.', 22, 'OldStd')
    elif kind == 'log':
        p.head('LOGARITHMS.', no, no % 2 == 0); p.line(118, 'N.  %d00.   LOG.  %d.' % (40 + k, 602 + k), 22); p.rule(130); y = 158; n0 = 4000 + k * 100
        for i in range(34):
            n = n0 + i; p.line(y, str(n), 17, x=p.l + 40, anchor='r')
            for j in range(6): p.line(y, ('%.7f' % math.log10(n * 10 + j))[2:9], 16.5, x=p.l + 122 + j * 80, anchor='r')
            y += 21 + (8 if i % 5 == 4 else 0)
        p.d.line([((p.l + 50) * S, 132 * S), ((p.l + 50) * S, (y - 14) * S)], fill=200, width=2); p.rule(y - 8)
    elif kind == 'geo':
        p.face = ('FellPica', 'FellPicaIt'); p.f, p.fi = font('FellPica', 27 * S), font('FellPicaIt', 27 * S); p.size = 27; p.lead = 34; p.head('OF THE GLOBE.', no, no % 2 == 0); p.y = 110; p.line(120, 'QUESTIONS on the FIGURE of the EARTH.', 23, 'FellPica'); p.y = 142
        for t in ('_Q._ What is the Figure of the Earth?', '_A._ It is round, like an Orange, and a little flat at the two Ends.', '_Q._ How many Miles is it to the Centre?', '_A._ Near four thousand English Miles.', '_Q._ What is Latitude?', '_A._ The Distance of any Place from the Equator, reckoned in Degrees upon the Meridian.', '_Q._ What is Longitude?', '_A._ The Distance of any Place East or West from the first Meridian, which we reckon from Greenwich.', '_Q._ Who are the Antipodes?', '_A._ They who dwell directly opposite to us, their Feet set against our Feet, so that when it is Noon with us it is Midnight with them.', '_Q._ Do they not fall off?', '_A._ No; for all Bodies tend toward the Centre, and that is what we call _down_.', '_Q._ If a Well were dug quite through, what would become of a Stone let fall into it?', '_A._ It would pass the Centre, and come to the other Side, and return again.'): p.para(runs(t), t.startswith('_Q'))
    elif kind == 'music':
        p.line(120, 'The WELL of St. CLEMENT.', 30, 'FellDPIt'); p.line(150, 'A Catch for three Voices.', 20, 'FellPicaIt');
        for st in range(7):
            y0 = 200 + st * 104; [p.rule(y0 + 9 * i, 0, 1, 2) for i in range(5)]; x = p.l + 8; p.d.text(((p.l + 6) * S, (y0 + 30) * S), 'S' if False else '𝄞' if False else '&', font=font('FellDPIt', 62 * S), fill=255, anchor='ls'); x = p.l + 74; deg = 4
            while x < CW - p.r - 24:
                deg = int(np.clip(deg + rng.integers(-2, 3), 0, 8)); y = y0 + 36 - deg * 4.5; full_ = rng.random() < .7; p.d.ellipse([(x - 6) * S, (y - 4.2) * S, (x + 6) * S, (y + 4.2) * S], fill=255 if full_ else 0, outline=255, width=3); up = deg < 5; p.d.line([((x + (5.5 if up else -5.5)) * S, y * S), ((x + (5.5 if up else -5.5)) * S, (y + (-31 if up else 31)) * S)], fill=255, width=3); x += rng.choice([26, 26, 36, 48])
                if rng.random() < .18: p.d.line([(x * S, y0 * S), (x * S, (y0 + 36) * S)], fill=255, width=3); x += 22
            words = ['Down, down, down, and nev - er a floor,', 'Ding, dong, bell, the buck - et is gone,', 'Who drew the wa - ter? None knows more,', 'Down, down, down, till the lamp burns wan.', 'Turn a - gain, turn a - gain, old green stone,', 'Moss for a pil - low and drip for a tune,', 'Down, down, down, and we go a - lone.'][st]; p.line(y0 + 70, words, 20, 'FellPicaIt')
    elif kind == 'title':
        p.line(180, 'THE', 24, 'FellEng', 4); p.line(262, 'NATURAL', 62, 'FellGP', 6); p.line(340, 'HISTORY', 62, 'FellGP', 6); p.line(384, 'of the', 26, 'FellDPIt'); p.line(446, 'HARE & RABBIT', 42, 'FellEng', 3); p.line(486, 'with some Account of', 23, 'FellPicaIt'); p.line(530, 'WARRENS & BURROWS,', 29, 'FellEng', 2); p.line(566, 'their Depth and Contrivance.', 24, 'FellPicaIt'); p.rule(610, .1, .9, 3); p.line(650, 'The Second Edition, with Cuts.', 24, 'FellPicaIt'); p.rule(680, .1, .9, 3); p.line(800, 'LONDON:', 30, 'FellEng', 4); p.line(836, 'Printed for the Author, and sold by', 21, 'FellPicaIt'); p.line(864, 'the Booksellers in Pater-noster Row.', 21, 'FellPicaIt'); p.line(904, 'MDCCXCI.', 26, 'FellEng', 4)
    return p, 'text'


LET = [["My dear Sister,", "I write this by the light of one candle, for the lamps", "on the stair are all burnt out, and nobody will own to it.", "You ask how deep it is. I have let down all the string", "in the house, and the garden line after it, and a spoon", "tied to the end, and have not heard it touch.", "Papa says it is an old well and to come away.", "Dinah sat by the edge the whole afternoon looking", "down, and would not come in to her milk."],
       ["I dropped a stone at five minutes to four, and listened", "until the clock struck, and it had not done falling.", "There are shelves in the side of it, as far as the light", "goes, very neatly kept, and somebody has dusted them.", "Do not tell Mamma. I have put back the cover, and", "the big flower-pot upon it.", "Your affectionate", "M. A."],
       ["Rec'd of Mrs. Hatfield,", "2 lb. best green Tea . . . . . 14 – 0", "1 doz. Orange Marmalade . . . 9 – 6", "Candles, wax, 6 lb. . . . . . 18 – 0", "Lamp Oil, 1 gall. . . . . . .  5 – 3", "String, 40 fathom . . . . . .  2 – 8", "Mending of a Clock . . . . . 3 – 0", "Do. a second time . . . . . . 3 – 0", "Do. a third . . . . no charge."],
       ["Mem. The clock on the landing lost eleven minutes", "between Monday and Thursday. The one below it lost", "an hour. The next stands at six and will not be moved.", "Below that I could not read them, but could hear them", "very plainly, all ticking together, and slower."]]


def letter(k, j):
    p = Page(k); rng = np.random.default_rng(40 + j); fn, sz = [('Petit', 24), ('Petit', 24), ('Homemade', 19), ('Homemade', 20)][j]; y = 130
    if j in (0, 3): p.line(96, ['Tuesday night.', '', '', '4th Novr.'][j], sz, fn, x=CW - 90, anchor='r')
    for i, t in enumerate(LET[j]):
        f = font(fn, sz * S); im = Image.new('L', (CW * S, 80 * S), 0); ImageDraw.Draw(im).text((8, 46 * S), t, font=f, fill=235, anchor='ls'); wd = min(1., (CW - 120) * S / (f.getlength(t) + 8)); im = im.resize((int(im.width * wd), im.height), Image.LANCZOS).rotate(rng.normal() * .45 + .3, resample=Image.BICUBIC); x = 56 + (0 if i else 0) + rng.normal() * 3 + (260 if j == 1 and i > 5 else 0); p.i.paste(255, (int(x * S), int((y - 46) * S)), im); y += [58, 58, 66, 62][j] + rng.normal() * 2 + (18 if i == 0 and j in (0, 2) else 0)
    return p, 'hand'


def render(job):
    sheet, c, it = job; rng = np.random.default_rng(seed('page', sheet, c)); tone = rng.uniform(.93, 1.04); C, fine = paper(CH, CW, rng, tuple(v * tone for v in ((206, 190, 154) if it is None or it[1] != 'hand' else (198, 186, 156))), .8); h, w = CH, CW
    if it is not None:
        p, kind = it[:2]
        if kind == 'plate':
            _, _, name, title, crop = it; im = ink_of(name)
            if im is not None:
                if crop: a, b, c_, d = crop; im = im[b:d, a:c_]
                k = min((CW - 110) / im.shape[1], 800 / im.shape[0]); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); y0, x0 = 470 - im.shape[0] // 2, (CW - im.shape[1]) // 2; q = im / np.quantile(im, .8, axis=(0, 1)).clip(.2); f = np.ones((h, w), np.float32); m = np.zeros((h, w), np.float32); m[y0:y0 + im.shape[0], x0:x0 + im.shape[1]] = 1; T_ = np.ones_like(C); T_[y0:y0 + im.shape[0], x0:x0 + im.shape[1]] = q.clip(0, 1); C = C * T_ * (1 - .05 * cv2.GaussianBlur(m, (0, 0), 1))[..., None]
            p.line(934, title, 22, 'FellPicaIt')
        K = np.asarray(p.i.resize((CW, CH), Image.LANCZOS), np.float32) / 255
        if kind == 'hand': K = np.clip(cv2.GaussianBlur(K, (0, 0), .5) * (1.75 + .7 * fbm(h, w, 26, rng, 3)), 0, 1); blot = np.zeros((h, w), np.float32); [cv2.circle(blot, (int(rng.random() * w), int(rng.random() * h)), int(rng.integers(1, 5)), .8, -1, cv2.LINE_AA) for _ in range(3)]; K = np.maximum(K, blot); inkc = rgb(52, 36, 25)
        else: K = np.clip(cv2.GaussianBlur(K, (0, 0), .35) * (.96 + .3 * fine), 0, 1); inkc = rgb(38, 32, 28)
        C = mix(C, np.ones_like(C) * inkc, K * (.92 if kind != 'hand' else .85))
        if kind == 'text':      # the other side shows through a little
            gh = cv2.GaussianBlur(np.roll(K[:, ::-1], 9, 0), (0, 0), 1.6); C = C * (1 - .07 * gh)[..., None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); ed = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); C = mix(C, C * rgb(196, 164, 122), np.exp(-ed / 9) * .55)
    if sheet == 'B':       # folds of a letter carried in a pocket
        if it is not None and it[1] == 'hand':
            for y in (h / 3 + 6, 2 * h / 3 - 4): d = yy - y - 1.5 * noise(h, w, 90, rng); C = C * (1 - .22 * np.exp(-(d / 2.2) ** 2) - .06 * np.exp(-np.abs(d) / 14))[..., None]
            st = np.hypot(xx - rng.uniform(80, 600), yy - rng.uniform(100, 1000)) + 5 * noise(h, w, 40, rng) + (0 if c in (8, 10) else 9e3); C = C * (1 - .16 * np.exp(-((st - 104) / 4.5) ** 2))[..., None] * (1 - .05 * (st < 104))[..., None]
    return c, C


def book_a():
    L = flow(0, 10); L += [plate(10, 'hare', 'The Common Hare, sitting.', (90, 60, 1510, 1090)), tables(11, 12, 'title'), tables(12, 40, 'geo'), tables(13, 41, 'mult'), tables(14, 44, 'log'), tables(15, 45, 'log'), plate(16, 'foxglove', 'DIGITALIS purpurea.', (60, 60, 1090, 1470)), tables(17, 12, 'geo'), plate(18, 'landscape', 'Near Godstow.', (110, 80, 2190, 1470)), None]
    return L + flow(20, 4, 14, opening=False, first_no=11)


def book_b():
    L = flow(0, 6, 0, first_no=1); L += flow(6, 2, 20, opening=False, first_no=17); L += [letter(8, 0), letter(9, 1), letter(10, 2), None, letter(12, 3), None, tables(14, 7, 'music'), tables(15, 8, 'geo'), plate(16, 'hare', 'Pl. 9.  The Hare.', (90, 60, 1510, 1090)), None, tables(18, 91, 'log'), tables(19, 92, 'log'), plate(20, 'tea', 'THEA viridis.', (60, 60, 1090, 1470)), None, tables(22, 40, 'title'), tables(23, 41, 'mult')]
    return L


if __name__ == '__main__':
    s = sys.argv[1]; J = [(s, i, x) for i, x in enumerate({'A': book_a, 'B': book_b}[s]())]
    for _, _, x in J:
        if x: del x[0].d, x[0].f, x[0].fi
    P_ = np.zeros((4096, 4096, 3), np.float32)
    # plates still need their caption drawn inside the worker
    for i, j in enumerate(J):
        if j[2]: j[2][0].d = None
    Page.line_ = Page.line
    def _line(self, *a, **k):
        if getattr(self, 'd', None) is None: self.d = ImageDraw.Draw(self.i)
        return Page.line_(self, *a, **k)
    Page.line = _line
    with Pool(6) as p:
        for c, im in p.imap_unordered(render, J): x, y = c % 6 * CW, c // 6 * CH; P_[y:y + CH, x:x + CW] = im
    save(OUT + f'/pages{s}_c.png', P_); cv2.imwrite(f'/root/work/alice/out/books/pages{s}.jpg', (cv2.resize(P_, (2048, 2048), interpolation=cv2.INTER_AREA).clip(0, 1)[..., ::-1] * 255).astype(np.uint8)); print('ok')
