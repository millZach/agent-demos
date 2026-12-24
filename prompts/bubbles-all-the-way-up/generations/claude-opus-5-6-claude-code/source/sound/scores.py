"""The three pieces, written note by note. Beats of 0.6 s, 0 to 96, a circle: beat 100 is beat 4. C4 = middle C.
A line: first beat, then notes 'G5/2' = note/beats, 'r/1' rest, '^' a new bow, 'C4+E4/2' two together, '@-.1' softer. DYN: loudness of a part, (beat, 0 = nothing .. 1 = as loud as they can).
python scores.py  checks everything (rubbing semitones, parallel fifths, ranges) and draws out/score_A.png ..."""
import re, sys, pathlib, numpy as np
HERE = pathlib.Path(__file__).resolve().parent
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(s): m = re.fullmatch(r'([A-G])(#|b)?(-?\d)', s); return PC[m[1]] + {'#': 1, 'b': -1, None: 0}[m[2]] + 12 * (int(m[3]) + 1)
NM = 'C Db D Eb E F F# G Ab A Bb B'.split(); name = lambda m: NM[int(round(m)) % 12] + str(int(round(m)) // 12 - 1)
PLACES = [(0, 'foam'), (8, 'proton'), (14, 'atom'), (20, 'field'), (26, 'planet that isn\'t'), (34, 'girl'), (42, 'window'), (50, 'real planet'), (58, 'star'), (64, 'cloud'), (72, 'galaxy'), (80, 'web'), (88, 'foam')]
class Part(list):
    def __init__(s, inst, dyn, **k): s.inst = inst; p = np.array(dyn, float); s.dyn = lambda b: np.interp(b, p[:, 0], p[:, 1]); s.k = k
    def line(s, txt, v=0., tr=0):
        w = txt.replace('|', ' ').split(); b = float(w[0])
        for q in w[1:]:
            if re.fullmatch(r'[\d.]+', q): b = float(q); continue
            new = q[0] == '^'; q = q.lstrip('^'); q, _, a = q.partition('@'); n, _, d = q.partition('/'); d = float(d)
            if n != 'r':
                for x in n.split('+'): s.append(dict(b=b, d=d, m=midi(x) + tr, new=new, v=v + (float(a) if a else 0)))
            b += d
        return s
    def eighths(s, b, txt, v=0., fill=-.24, low=-.07, step=.5):
        """a pattern of the handpan: ' marks a note of the tune, the others are soft"""
        for i, q in enumerate(txt.replace('|', ' ').split()):
            for x in q.split('+'):
                if x == '.': continue
                t = x.endswith("'"); m = midi(x.rstrip("'")); s.append(dict(b=b + i * step, d=1., m=m, v=v + (0 if t else low if (m < 58 and i % 4 == 0) else fill)))
        return s

# =============================================================== A  One tune, four speeds
# D major without a C sharp. Twelve steps: do - re sol mi, do - re la sol, fa - mi re sol. Every voice plays exactly this, and nothing else:
TUNE = [(0, 1.5, 0), (1.5, .5, 2), (2, 1, 7), (3, 1, 4), (4, 1.5, 0), (5.5, .5, 2), (6, 1, 9), (7, 1, 7), (8, 1.5, 5), (9.5, .5, 4), (10, 1, 2), (11, 1, -5)]
def canon(part, speed, tonic, a, b, v=0., last=None):
    """the tune with `speed` beats for each of its twelve steps, heard only from beat a to b. All speeds start together at beat 0"""
    L = 12 * speed
    for r in range(int(a // L), int(b // L) + 1):
        for s, d, i in TUNE:
            t0, t1 = r * L + s * speed, r * L + (s + d) * speed; x, y = max(t0, a), min(t1, b)
            if y - x > .3 * min(d * speed, 2): part.append(dict(b=x, d=y - x, m=tonic + i, new=False, v=v))
    return part
def A():
    P = {}
    P['glass'] = canon(canon(Part('gl', [(88, .10), (90, .26), (96, .44), (100, .52), (105, .46), (109, .26), (110, .12)], bright=.62), 1, 86, 88, 110), 1, 74, 92, 109, -.16)
    P['handpan'] = canon(Part('hp', [(96, .34), (100, .46), (104, .46), (109, .30), (110, .2)]), 2, 62, 96, 109.5); P['handpan'].line('96 D3/4', -.12)
    P['handpan near'] = canon(Part('hp', [(33, .3), (35, .42), (38, .47), (41, .44), (43, .32), (48, .14)]), 1, 62, 34, 48)
    P['rubbed glass'] = Part('rub', [(109, .02), (111, .22), (114, .27), (116.5, .16), (118, .02)]).line('109 A5/8.5')            # the slowest line, all alone: one note
    P['violins 1'] = canon(canon(Part('vn1', [(19.8, .02), (21, .14), (22.6, .34), (24.5, .40), (26, .49), (29, .54), (32, .48), (34, .30), (35, .08), (47, .05), (49, .24), (54, .30), (62, .34), (66, .43), (69, .60), (71.5, .80), (72.2, .98), (76, 1.), (78.5, .86), (80.4, .5)], bend=1), 2, 74, 20, 35), 2, 74, 48, 80.4)
    P['violins 1 high'] = canon(Part('vn1', [(71, .5), (73, .74), (76, .78), (78, .66), (80.4, .4)], desks=2), 2, 86, 72, 80.4)
    P['violins 2'] = canon(Part('vn2', [(19.8, .02), (21.5, .14), (23, .22), (26, .29), (32, .28), (34, .16), (41, .10), (44, .06), (48, .02)], bend=1), 8, 62, 20, 44)
    P['violins 2 quick'] = canon(Part('vn2', [(64, .16), (68, .36), (71, .55), (73, .66), (77, .62), (80.4, .35)]), 1, 74, 68, 80.4)
    P['violas'] = canon(Part('va', [(24, .14), (26, .28), (32, .30), (34, .18), (40, .15), (42, .05)], bend=1), 4, 50, 24, 42)
    P['violas quick'] = canon(Part('va', [(63.5, .16), (66, .36), (70, .56), (73, .74), (77, .68), (80.4, .4)]), 1, 62, 64, 80.4)
    P['solo violin'] = canon(Part('sv', [(32, .16), (34, .36), (36, .48), (39, .50), (41, .52), (43.5, .42), (46, .30), (48.5, .06)], bend=1), 2, 74, 32, 48.4)
    P['cellos'] = canon(Part('vc', [(41.5, .28), (42.5, .33), (44, .40), (48, .54), (50, .58), (54, .62), (57, .66), (60, .60), (64, .58), (68, .68), (71.5, .78), (73, .84), (77, .80), (80.4, .5)]), 4, 50, 42, 80.4)
    P['cellos low'] = canon(Part('vc2', [(48, .12), (52, .34), (58, .42), (64, .50), (70, .68), (73, .80), (77, .74), (80.4, .45)]), 8, 38, 48, 80.4)
    P['basses'] = canon(Part('cb', [(56, .10), (60, .42), (64, .54), (70, .72), (73, .84), (78, .76), (80, .58), (83, .60), (88, .46), (93, .36), (97, .26), (100, .16), (104, .02)]), 8, 26, 58, 96).line('96 D2/7')
    P['basses alone'] = canon(Part('cb', [(79.5, .34), (81, .58), (84, .58), (86.5, .54), (88, .46), (92, .34), (96, .2)]), 4, 38, 80, 96)
    P['bass high'] = canon(Part('cb', [(79.6, .16), (81, .50), (84, .60), (86.5, .54), (89, .40), (92, .05)], desks=2), 4, 50, 80, 92)      # two of the basses sing it an octave higher: a small speaker cannot play the low one
    for q in P['basses']:
        if q['m'] == 21: q['m'] = 33
    for q in P['basses alone']:
        if q['m'] == 33: q['m'] = 45                                                                                    # the last note up here, the low one is already there
    return P, dict(title='A  One tune, four speeds', key='D major', scale={2, 4, 6, 7, 9, 11}, wink=(.30, 1.0))

# =============================================================== B  Handpan
# The tune: la sol fa, mi do re, la sol fa, sol mi do, always on 1, the and of 2, and 4. The handpan has only C D E F G A; the ground under it sinks: D, B flat, A, F ... and only the strings know the notes it does not have.
def B():
    P = {}; h = P['handpan'] = Part('hp', [(91, .10), (93, .28), (96, .46), (100, .54), (104, .56), (108, .54), (110, .40), (110.4, .30), (114, .26), (115.9, .2)]); f = lambda b, t, v=0., **k: h.eighths(b, t, v, **k)
    f(92, "E4' . . C4' . . D4' A3"); f(96, "F3+A4' C4 F4 G4' C4 D4 F4' C4"); f(100, "C3+G4' G3 D4 E4' G3 D4 C4' G3")
    f(104, "D3+A4' D4 A3 D4 F4 D4 G4' D4 A3 D4 F4 D4 F4' D4 A3 D4", step=.25, fill=-.2); f(108, "C3+E4' C4 G3 C4 E4 G3 C4' G3", step=.25, fill=-.2); h.line('110 D3/4@-.02 r/.5 A4/2@-.10')
    g = P['handpan 2'] = Part('hp', [(20, .22), (23, .38), (24.5, .42), (26, .54), (30, .54), (34, .54), (38, .56), (41, .52), (43, .38), (50, .32), (58, .34), (66, .42), (72, .58), (77, .54), (80, .3)], bend=1); f = lambda b, t, v=0., **k: g.eighths(b, t, v, **k)
    f(20, "D3 A3 D4 E4 A4 E4 D4 A3 D4 E4 G4 E4", .06, fill=-.12); f(26, "D3+A4' A3 D4 G4' A3 D4 F4' A3"); f(30, "A3+E4' E3 G3 C4' E3 G3 D4' A3"); f(34, "F3+A4' C4 F4 G4' C4 D4 F4' C4"); f(38, "E3+G4' G3 C4 E4' G3 D4 C4' G3")
    f(42, "D3' A3 D4 F4 A3 D4 F4 D4"); f(46, "C3' G3 C4 E4 G3 C4 D3' A3"); f(50, "D3' F3 A3 D4 F3 A3 D4 A3"); f(54, "G3' C4 D4 E4 C4 D4 E4 C4"); f(58, "A3' C4 F4 A3 C4 F4 D3' F3 D4 F4 D4 F3"); f(64, "G3' D4 F4 A4 D4 G4 A4 F4"); f(68, "C3' G3 D4 F4 G3 D4 E4 D4"); f(72, "F3+A4' C4 A3 G4' C4 A3 F4' C4"); f(76, "E3+G4' C4 G3 E4' C4 G3 C4' G3")
    P['glass'] = Part('gl', [(88, .14), (90, .32), (96, .44), (100, .40), (104, .2)], bright=.62).line('88 A6/1.5 G6/1.5 F6/1 | E6/1.5 C6/1.5 D6/1 | A6/1.5 G6/1.5 F6/1 | G6/1.5 E6/1.5 C6/1').line('92 E5/1.5 C5/1.5 D5/1 | A5/1.5 G5/1.5 F5/1 | G5/1.5 E5/1.5 C5/1', -.17)
    P['rubbed glass'] = Part('rub', [(110, .02), (112, .20), (115, .24), (118, .02)]).line('110 A4+E5/7.5')
    P['violins 1'] = Part('vn1', [(20, .08), (23, .26), (24.4, .20), (26, .32), (30, .34), (32, .36), (34, .04), (42, .04), (44, .16), (50, .20), (58, .30), (64, .44), (68, .62), (71.6, .82), (72.2, 1.), (75, .98), (78, .84), (80.3, .5)], bend=1).line('20 A5/10 G5/4').line('42 E5/8 | C5/8 | 58 C5/3 D5/3 | 64 A5/4 Bb5/4 | 72 ^A5/1.5 G5/1.5 F5/1 | ^G5/1.5 E5/1.5 C5/1.1')
    P['violins 1 high'] = Part('vn1', [(71.5, .55), (73, .76), (76, .66)], desks=2).line('72 A6/1.5 G6/1.5 F6/1')
    P['violins 2'] = Part('vn2', [(20, .08), (23, .24), (24.4, .18), (26, .30), (32, .32), (34, .04), (42, .06), (44, .22), (50, .28), (58, .34), (64, .46), (68, .64), (71.6, .8), (72.2, .94), (76, .86), (80.3, .45)], bend=1).line('20 E5/4 D5/2 | 26 D5/4 E5/4').line('42 F4/4 G4/3 F4/1 | F4/4 E4/4 | 58 A4/3 Bb4/3 | 64 ^F5/1.5 E5/1.5 D5/1 | ^G5/1.5 F5/1.5 E5/1 | 72 ^A4/1.5 G4/1.5 F4/1 | ^G4/1.5 E4/1.5 G4/1.1')
    P['violas'] = Part('va', [(26, .14), (28, .28), (32, .30), (34, .24), (41, .22), (44, .26), (50, .32), (58, .36), (64, .44), (70, .60), (72.2, .70), (76, .66), (80.3, .42)], bend=1).line('26 F4/4 C4/4 | 34 C4/8').line('34 A3/4 G3/4').line('42 D4/4 E4/3 D4/1 | 50 D4/8 | 58 F4/5 D4/1 | 64 D4+Bb3/8 | 72 C4+E4/3 C4+D4/1 | 76 C4+G3/4.1').line('54 Bb3/4')
    P['solo violin'] = Part('sv', [(33.8, .26), (35, .40), (37, .42), (39, .40), (41, .48), (42.6, .1)]).line('34 F5/1.5 E5/1.5 D5/1 | C5/1.5 E5/1.5 G5/1.5')
    P['cellos'] = Part('vc', [(41.8, .45), (43, .53), (46, .54), (50, .60), (54, .60), (58, .58), (61, .66), (64, .70), (68, .80), (71.8, .80), (74, .82), (78, .72), (80.3, .45)]).line('42 ^A3/1.5 G3/1.5 F3/1 | ^E3/1.5 C3/1.5 D3/1 | ^A3/1.5 G3/1.5 F3/1 | ^G3/1.5 E3/1.5 C3/1 | 58 ^C4/1 Bb3/1 A3/1 | ^D4/1 C4/1 Bb3/1 | 64 ^F4/1.5 E4/1.5 D4/1 | ^G4/1.5 F4/1.5 E4/1 | 72 ^F3/1.5 G3/1.5 A3/1 | C4/4.1')
    P['cellos low'] = Part('vc2', [(26, .14), (28, .26), (33, .26), (36, .22), (41, .22), (44, .38), (50, .44), (58, .46), (64, .58), (70, .70), (73, .78), (77, .7), (80.3, .45)]).line('26 Bb2/4 A2/4 | F2/4 E2/4 | D2/4 C2/3 D2/1 | 50 Bb2/4 G2/4 | 58 A2/3 Bb2/3 | 64 G2/3 Bb2/1 C3/4 | F2/4 E2/4.1')
    P['basses'] = Part('cb', [(50, .24), (53, .44), (58, .48), (64, .60), (70, .74), (73, .85), (77, .76), (79.5, .5)]).line('50 Bb1/4 G1/4 | 58 A1/3 Bb1/3 | 64 G1/3 Bb1/1 C2/4 | F1/4 E1/4')
    P['basses alone'] = Part('cb', [(79.8, .40), (81, .64), (84, .62), (87, .58), (90, .42), (95, .30), (98, .18), (101, .02)]).line('80 ^A2/1.5 G2/1.5 F2/1 | ^E2/1.5 C2/1.5 D2/13.5').line('80 D1/4@-.12 C1/3@-.12 D1/10@-.14')
    return P, dict(title='B  Handpan', key='D minor / F major', scale={0, 2, 4, 5, 7, 9, 10}, wink=(.28, .9))

# =============================================================== C  Strings
# One breath, four beats out: three steps down and a leap up, each time from one step higher, while the bass goes down: top and bottom move apart. Before each big breath out there is one in: the same steps upwards.
def C():
    P = {}
    P['glass'] = Part('gl', [(88, .12), (90, .30), (96, .44), (100, .44), (104, .40), (107, .34), (110, .24)], bright=.62).line('88 Bb5/2 Ab5/1 G5/1 | Eb6/3 D6/1 | C6/2 Cb6/1 Bb5/1 | G5/2 F5/2 | Eb5/1').line('92 Eb7/3 D7/1 | C7/2 Cb7/1 Bb6/1 | G6/2 F6/2', -.20).line('104 G6/1 F6/.5 Eb6/.5 Bb6/2 | Ab6/1 G6/.5 F6/.5 | C7/4', -.04)
    P['rubbed glass'] = Part('rub', [(87.5, .03), (90, .22), (96, .30), (102, .30), (106, .24), (109.5, .03), (111, .12), (114, .17), (117, .02)]).line('88 C5+Eb5/4 | Bb4+Eb5/4 | Ab4+C5/2 Ab4+Cb5/2 | G4+Bb4/2 Ab4+D5/2 | G4+Eb5/5').line('110 C5/7')
    P['handpan'] = Part('hp', [(33, .26), (36, .36), (40, .34), (42.4, .22)]).eighths(34, "C3' G3 C4 Eb4 G3 C4 Eb4 C4", fill=-.06).eighths(38, "Bb2' G3 Bb3 Eb4 G3 Bb3 Eb4 Bb3", fill=-.06)
    P['violins 1'] = Part('vn1', [(20, .10), (23, .26), (24.2, .24), (25.8, .40), (27, .48), (29, .42), (30.5, .53), (33, .45), (34.2, .05), (42, .04), (44, .16), (49, .16), (52, .22), (58, .28), (62, .34), (64, .42), (67, .60), (68, .60), (71.7, .88), (72.2, 1.), (75, .92), (77, 1.), (79, .9), (80.3, .5)], bend=1).line('20 Bb4/2 C5/1 D5/1 F5/2 | ^G5/2 F5/1 Eb5/1 | Bb5/4').line('42 C5/4 Bb4/4 | 50 C5/2 Cb5/1 Bb4/1 | 54 Bb4/10 | 64 Eb5/2 Gb5/2 | ^F5/2 Ab5/2 | 72 ^G5/2 F5/1 Eb5/1 | Bb5/4.1')
    P['violins 1 high'] = Part('vn1', [(71.6, .55), (73, .76), (75, .64), (76, .6), (77, .72), (80.3, .4)], desks=2).line('72 G6/2 F6/1 Eb6/1 | Bb6/4.1')
    P['violins 2'] = Part('vn2', [(20, .08), (23, .22), (25.8, .27), (30.5, .30), (33.5, .24), (34.2, .05), (42, .06), (45, .24), (50, .27), (54, .27), (58, .32), (64, .44), (67, .62), (68, .60), (71.7, .85), (72.2, .96), (75, .88), (78, .94), (80.3, .45)], bend=1).line('20 F4/4 Ab4/2 | 26 G4/4 F4/2 G4/2').line('26 Bb4/8').line('42 G4/8 | Ab4/4 | G4/2 Ab4/2 | Gb4/6 | 64 ^Ab4/1 Bb4/.5 Cb5/.5 Eb5/2 | ^Bb4/1 C5/.5 D5/.5 F5/2 | 72 ^G4/2 F4/1 Eb4/1 | Bb4/4.1')
    P['violas'] = Part('va', [(22, .10), (25.8, .28), (30, .32), (32.5, .36), (34, .24), (41, .22), (45, .28), (50, .32), (54, .30), (58, .36), (64, .42), (71.7, .72), (72.2, .79), (78, .79), (80.3, .42)], bend=1).line('22 D4/4 | 26 Eb4/4 | D4/2 Db4/2 | C4/4 Bb3/4 | 42 C4/4 Bb3/4 | 50 Ab3/4 | Bb3/4 | 58 Eb4/6 | 64 Cb4/4 | 68 Eb4/1.5 D4/2.5 | 72 Eb4/4 | D4/2 Eb4/2.1').line('34 Eb4/8 | 42 Eb4/4 | 50 Eb4/6 D4/2 | 64 Eb4/4 | 68 Ab4/4 | 72 Bb4/4 | F4/2 G4/2.1')
    P['solo violin'] = Part('sv', [(33.8, .32), (35.5, .48), (37.5, .40), (38.5, .52), (40.5, .50), (42.5, .1)]).line('34 ^Ab4/2 G4/1 F4/1 | C5/4.4')
    P['cellos'] = Part('vc', [(41.8, .47), (43, .55), (45, .48), (47, .62), (49, .52), (50.5, .64), (53, .56), (54.5, .58), (57.5, .48), (58, .57), (61, .63), (63.8, .62), (64, .67), (67, .79), (68, .75), (71.7, .80), (73, .82), (77, .82), (80.3, .5)]).line('42 ^Bb3/2 Ab3/1 G3/1 | Eb4/3 D4/1 | ^C4/2 Cb4/1 Bb3/1 | G3/2 F3/2 | 58 ^Eb3/2 F3/1 Gb3/1 Bb3/2 | 64 ^Ab3/1 Bb3/.5 Cb4/.5 Eb4/2 | ^Bb3/1 C4/.5 D4/.5 F4/2 | 72 ^Eb3/2 F3/1 G3/1 | Bb3/4.1')
    P['cellos low'] = Part('vc2', [(34, .12), (36, .22), (41, .20), (44, .36), (50, .42), (57, .42), (58, .42), (64, .50), (71, .72), (73, .80), (78, .74), (80.3, .45)]).line('34 C3/4 Bb2/4 | Ab2/4 G2/3 Bb2/1 | F2/4 Bb2/4 | 58 Cb3/6 | 64 Ab2/4 Bb2/4 | 72 Eb2/4 | D3/2 Db3/2.1')
    P['basses'] = Part('cb', [(54, .16), (57, .42), (60, .46), (64, .55), (71, .78), (73, .86), (78, .80), (80, .56), (83, .56), (88, .44), (92, .36), (96, .28), (100, .16), (103, .02)]).line('54 Bb1/4 | 58 Cb2/6 | 64 Ab1/4 Bb1/4 | 72 Eb2/4 D2/2 Db2/2 | 80 ^C2/4 Bb1/4 | Ab1/4 G1/4 | F1/4 Bb1/3').line('72 Eb1/4@-.1')
    P['basses alone'] = Part('cb', [(79.8, .44), (81.5, .64), (83.5, .52), (85, .40), (87, .34), (88.6, .12)]).line('80 ^Ab2/2 G2/1 F2/1 | C3/4.1')
    return P, dict(title='C  Strings', key='E flat major', scale={0, 2, 3, 5, 7, 8, 10}, wink=(.30, .9))
def from_nothing(f):
    def g():
        P, i = f()
        for n in ('violins 1', 'violins 2'):
            for q in P[n]:
                if q['b'] == 20: q['att'] = 4.2
        return P, i
    return g
ALL = dict(A=from_nothing(A), B=from_nothing(B), C=from_nothing(C))
LIMIT = dict(gl=(66, 102), hp=(46, 71), rub=(60, 84), vn1=(55, 96), vn2=(55, 96), va=(48, 84), vc=(36, 72), vc2=(36, 60), cb=(24, 55), sv=(55, 96), sc=(36, 72))
def check(k):
    P, info = ALL[k](); bad = []; E = [(q['b'] % 96, q['d'], q['m'], n, p) for n, p in P.items() for q in p]
    for b, d, m, n, p in E:
        lo, hi = LIMIT[p.inst]
        if not lo <= m <= hi: bad.append(f'{n} {name(m)} at {b:g} out of range')
    g = np.arange(0, 96, .5); S = []
    for t in g: S.append(sorted({(m, n) for b, d, m, n, p in E if (b <= t + .01 < b + d) or (b + d > 96 and t + .01 < b + d - 96)}))
    rub = {}
    for t, s in zip(g, S):
        for i, (a, x) in enumerate(s):
            for c, y in s[i + 1:]:
                if x not in ('handpan', 'handpan near', 'handpan 2', 'glass') and y not in ('handpan', 'handpan near', 'handpan 2', 'glass') and (c - a) % 12 in (1, 11) : rub.setdefault((x, name(a), y, name(c)), []).append(float(t))
                elif c - a == 1: rub.setdefault((x, name(a), y, name(c)), []).append(float(t))
    print(f"\n== {info['title']}: {len(E)} notes. Out of range: {bad or 'none'}"); print('   semitones rubbing (beats):', '; '.join(f"{a} {b} - {c} {d}: {v[0]:g}..{v[-1] + .5:g}" for (a, b, c, d), v in rub.items()) or 'none')
    names = [n for n in P if P[n].inst not in ('gl', 'hp', 'rub')]; par = []
    def top(n, t, f): z = [m for m, x in S[int(round(t * 2)) % 192] if x == n]; return f(z) if z else None
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            for t in g[:-1]:
                a, b, c, d = top(x, t, max), top(y, t, min), top(x, t + .5, max), top(y, t + .5, min)
                if None not in (a, b, c, d) and a != c and b != d and (a - b) % 12 == (c - d) % 12 == 7 and (c - a) * (d - b) > 0 and abs(a - c) < 12: par.append(f'{x}/{y} at {t + .5:g}')
    print('   parallel fifths:', '; '.join(par) or 'none')
    print('   chords on every 2nd beat: ' + ' | '.join(f"{t:g}: " + ' '.join(dict.fromkeys(name(m) for m, _ in s)) for t, s in zip(g, S) if t % 2 == 0)); return P, info
def draw(k, P, info):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    col = dict(gl='#2bb3c0', rub='#8fd3d9', hp='#c98a1b', vn1='#c0392b', vn2='#e67e5a', sv='#8e1b10', va='#7d5ba6', vc='#2c6e49', vc2='#6fae8b', cb='#1f3a63'); f, ax = plt.subplots(figsize=(24, 11)); seen = set()
    for n, p in P.items():
        for q in p:
            for o in (0, 96) if q['b'] + q['d'] > 96 else (0,):
                b = q['b'] - o; v = float(np.clip(p.dyn(q['b'] + .2) + q['v'], .05, 1)); ax.add_patch(plt.Rectangle((b, q['m'] - .42), max(q['d'] - .06, .15), .84, color=col[p.inst], alpha=.25 + .75 * v, lw=0))
        c = p.inst
        if c not in seen: ax.plot([], [], color=col[c], lw=6, label={'gl': 'struck glass', 'rub': 'rubbed glass', 'hp': 'handpan', 'vn1': 'violins 1', 'vn2': 'violins 2', 'sv': 'solo violin', 'va': 'violas', 'vc': 'cellos', 'vc2': 'cellos, low', 'cb': 'double basses'}[c]); seen.add(c)
    for i, (b, n) in enumerate(PLACES): ax.axvline(b, color='k', lw=.6); ax.text(b + .3, 101, n, fontsize=11)
    ax.set_xlim(0, 96); ax.set_ylim(24, 103); ax.set_yticks([24, 36, 48, 60, 72, 84, 96], ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7']); ax.grid(axis='y', alpha=.3); ax.set_xticks(range(0, 97, 8), [f'{b}\n{b * .6:.1f} s' for b in range(0, 97, 8)]); ax.set_title(f"{info['title']}   ({info['key']}, 100 beats a minute, darker = louder)", fontsize=14, pad=18); ax.legend(loc='lower left', ncol=5, fontsize=10); plt.tight_layout(); plt.savefig(HERE / f'out/score_{k}.png', dpi=70); plt.close()
if __name__ == '__main__':
    for k in [a for a in sys.argv[1:] if a in ALL] or 'ABC': P, i = check(k); draw(k, P, i)
