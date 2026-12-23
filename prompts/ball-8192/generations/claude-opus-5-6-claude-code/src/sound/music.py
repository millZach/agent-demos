"""Three pieces for the film, each written bar by bar. python music.py A|B|C -> stems/music_A.wav + tmp/music_A.json (the note list)
Bars hang on the doublings in events.json: when those move, the beat stretches gently and every crack still falls on its beat."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from play import *
from scipy.interpolate import PchipInterpolator
EV = json.load(open(HERE + "/events.json")); D = sorted(e["t"] for e in EV["events"] if e["kind"] == "crack"); TSL = sorted(EV["tracks"]["timescale"]); BACK = TSL[2][0]
assert len(D) == 13, "13 doublings expected"
def beats(bars, last=95.):
    """bars = [(start second, beats)]; gives beat -> second and the first beat of every bar."""
    t = [b[0] for b in bars]; n = np.r_[0, np.cumsum([b[1] for b in bars])]; t = np.r_[t, t[-1] + bars[-1][1] * 60 / last]; return (lambda b: np.interp(b, np.r_[n, n[-1] + 40], np.r_[t, t[-1] + 40 * 60 / last])), n, t
def line(B, k, start, seq, dyn, **kw):
    """A melody: 'D4:1 F4:.5 -:1' (note:beats). Each note leans into the next."""
    b = start
    for w in seq.split():
        n, d = w.split(":"); d = float(d)
        if n != "-": B.bow(k, n, b, b + d * (.98), dyn + (1.2 if d >= 1.5 else 0), **{**dict(a=.07, rel=.22), **kw})
        b += d
    return b
def grid(B, start, step, txt, v, accent=(), tight0=True):
    """Handpan pattern: one word per step, . = nothing, + = together, ! = stronger, ' = softer."""
    for i, w in enumerate(txt.split()):
        if w == ".": continue
        for j, n in enumerate(w.split("+")): q = v * (1.45 if "!" in n else .7 if "'" in n else 1); B.pan(n.strip("!'"), start + i * step + j * .012, q, tight=(tight0 and i == 0))
def pad(B, k, notes, b0, b1, dyn, end=None, **kw):
    for n in notes.split(): B.bow(k, n, b0, b1, dyn, end, **{**dict(a=.45, rel=.7, bowed=False), **kw})
def piece_A():
    """D minor. The handpan sings: D F E D, up to A. Quiet and wide, the strings come in one desk after another."""
    n0 = [(0, 5.5)] + [(D[i], 5.5) for i in range(3)] + [(D[i], 5) for i in (3, 4, 5)] + [(D[i], 4) for i in (6, 7, 8, 9)] + [(D[i], 5) for i in (10, 11)] + [(D[12], 1)]
    f, S, T = beats(n0); B = Band(11, f); g = lambda i, txt, v, step=.5: grid(B, S[i], step, txt, v)
    # one ball: single notes
    g(0, ". D3 . A3 . D4 . . E4' . .", .50)
    # every crack opens a phrase, the end of the bar breathes
    g(1, "D3+F4! . A3' E4 . D4 . A3 . C4' .", .56); g(2, "Bb2+D4! . F3' F4 E4 D4 . C4 . A3' G3'", .58); g(3, "C3+E4! . G3' G4 F4 E4 . C4 D4 E4 G4'", .62)
    pad(B, "vc", "D3", S[2], S[3], -27, -23, a=1.2); pad(B, "vc", "C3 G3", S[3], S[4], -24, -22, a=.7)
    # the tune, with a rocking left hand under it
    g(4, "D3+D4! A3' F4 E4 D4 F3' A4! D3' A3' F3'", .66); g(5, "C3+G4! E3' A4 G4 E4 G3' C4! . E3' G3'", .66); g(6, "D3+D4! F3' F4 E4 D4 A3' C5! A3' A4 F4'", .68)
    pad(B, "vc", "D3 A3", S[4], S[5], -22, -21); pad(B, "vc", "E3 G3", S[5], S[6], -21, -20); pad(B, "vc", "Bb2 F3", S[6], S[7], -21, -19)
    pad(B, "va", "C4 E4", S[5], S[6], -24, -21, a=.9); pad(B, "va", "D4 A4", S[6], S[7], -21, -20); pad(B, "cb", "Bb1", S[6], S[7], -22, -19, a=.8)
    g(7, "C3+A4! F3' C4' A4' G4 F4 C4 A3'", .68); g(8, "D3+Bb4! G3' D4' A4 G4 Bb3' D4 G3'", .68)
    pad(B, "cb", "A1", S[7], S[8], -19); pad(B, "cb", "G1", S[8], S[9], -19, -17); pad(B, "vc", "A2 F3", S[7], S[8], -20); pad(B, "vc", "G2 F3", S[8], S[9], -20, -18); pad(B, "va", "C4 A4", S[7], S[8], -20); pad(B, "va", "Bb3 A4", S[8], S[9], -20, -18)
    pad(B, "vn", "F4", S[7], S[8], -23, -20, a=1.0); pad(B, "vn", "D5", S[8], S[9], -21, -18)
    # 512: the violins take the tune over, the handpan runs
    line(B, "vn", S[9], "D5:1 F5:.5 E5:.5 D5:1 A5:1 G5:1 A5:.5 G5:.5 E5:1 C5:1", -14.5); line(B, "vn", S[11], "D5:1 F5:.5 E5:.5 D5:1 C6:1 A5:1", -13.5); line(B, "vn", S[12], "A5:1.5 G5:.5 E5:1", -14); line(B, "vn", S[12] + 3, "D5:1 C#5:.95", -13.5, rel=.12)
    r = lambda i, txt, v: g(i, txt, v, .25)
    r(9, "D3+D4! A3' D4' F4' A3 D4' F4' E4' D3 A3' D4' F4' A4! F4' D4' A3'", .46); r(10, "C3+G4! E3' G3' C4' E4 G3' C4' E4' E3 G3' C4' G4' E4! C4' G3' E3'", .46)
    r(11, "D3+D4! F3' A3' D4' F4 A3' D4' F4' D3 F3' A3' D4' F4 D4' A3' F3' A4! F4' D4' A3'", .47); r(12, "A2+E4! E3' G3' D4' E4 G3' D4' G4' A2 E3' G3' D4' A4 . G4' . E4 . . .", .46)
    pad(B, "cb", "D2", S[9], S[10], -17); pad(B, "cb", "E2", S[10], S[11], -17); pad(B, "cb", "Bb1", S[11], S[12], -16); pad(B, "cb", "A1", S[12], S[13] - .1, -16, -14, rel=.15)
    pad(B, "va", "F4 A4", S[9], S[10], -20); pad(B, "va", "E4 G4", S[10], S[11], -20); pad(B, "va", "F4 A4", S[11], S[12], -19); pad(B, "va", "E4 G4", S[12], S[13] - .1, -19, -16, rel=.15); pad(B, "vn", "A4", S[9], S[10], -22); pad(B, "vn", "G4", S[10], S[11], -22)
    line(B, "vc", S[9], "D4:2 A3:2 C4:1 D4:1 E4:2 D4:2 C4:1 Bb3:2 A3:3 G3:1.9", -16.5, a=.12)
    pad(B, "vct", "D3", S[11], S[12], -30, -25, a=1.5, bus="trem"); pad(B, "vat", "A3", S[12], S[13] - .1, -27, -21, rel=.12, bus="trem"); pad(B, "vnt", "A4 E5", S[12], S[13] - .1, -31, -22, a=1.2, rel=.12, bus="trem")
    frozen(B, ["D2:cb", "A2:vc", "F3:vc", "C4:va", "E4:va", "A4:vn", "E5:vn", "A5:vn"], [("D4", .13, .50), ("F4", .30, .40), ("E4", .405, .36), ("D4", .51, .42), ("A4+D3", .70, .50), ("C4", .88, .30)])
    # time comes back: Bb slides in under the same chord, then home to F
    w = lambda b: BACK + b * 60 / 95; V = lambda k, n, b0, b1, d, e=None, **q: B.bow(k, n, w(b0), w(b1), d, e, real=True, **{**dict(a=.3, rel=.6, bowed=False), **q})
    for k, n, d in (("cb", "Bb1", -14), ("vc", "F3", -16), ("vc", "D3", -17), ("va", "A3", -18), ("va", "C4", -19)): V(k, n, 0, 3, d)
    for k, n, d in (("cb", "C2", -15), ("vc", "G3", -17), ("va", "C4", -18), ("va", "E4", -19)): V(k, n, 3, 5, d)
    for k, n, d in (("cb", "F1", -18), ("vc", "C3", -18), ("vc", "A3", -19), ("va", "F4", -20), ("vn", "G4", -23), ("vn", "C5", -23)): V(k, n, 5, 8.1, d, d - 9, rel=1.3)
    b = 0
    for n, d in (("D5", 1), ("F5", .5), ("E5", .5), ("D5", 1), ("A5", 1.5), ("G5", .5), ("F5", 2.6)): V("vn", n, b, b + d, -14.5 if b < 5 else -17, None if b < 5 else -26, a=.09, rel=.25 if b < 5 else 1.2, bowed=True); b += d
    for n, b, v in (("D3", 0, .6), ("D4", 0, .7), ("F4", 1, .55), ("E4", 1.5, .5), ("D4", 2, .55), ("A3", 2.5, .35), ("C3", 3, .5), ("A4", 3, .65), ("G4", 4.5, .5), ("F3", 5, .45), ("F4", 5, .5), ("C4", 5.5, .3), ("A3", 6.02, .24)): B.pan(n, w(b), v, real=True)
    return B, dict(pan=0, vn=-1.5, va=-2, vc=-1, cb=0, trem=-1), dict(pan=.30, vn=.55, va=.5, vc=.42, cb=.3, trem=.8)
def frozen(B, chord, notes, t0=None, t1=None):
    """One long wide chord while time stands still. Every desk enters by itself and changes the bow at its own moment; a few handpan notes far apart."""
    t0 = D[12] + .45; t1 = BACK + .25; L = t1 - t0
    for i, c in enumerate(chord):
        n, k = c.split(":"); a = t0 + [0, .1, .5, 1.2, 1.9, 3.0, 4.6, 6.2, 7.5][i]; mid = t0 + L * .62; lo = -21 - (i > 4) * 2.5
        B.bow(k, n, a, mid, lo - 4, lo + 2, a=2.0, rel=1.2, bowed=False, real=True); B.bow(k, n, mid - .5, t1, lo + 2, lo - 1, a=1.2, rel=.8, bowed=False, real=True)
    for n, u, v in notes:
        for q in n.split("+"): B.pan(q, t0 + u * L, v, real=True)
def back(B, beat, chords, tune, pans, k="vn"):
    """The return at normal speed: chords = [(from, to, 'Bb1:cb F3:vc ...', dyn, end)], in beats of the given length."""
    w = lambda b: BACK + b * beat
    for a, z, txt, d, e in chords:
        for i, c in enumerate(txt.split()): n, q = c.split(":"); B.bow(q, n, w(a), w(z), d - i * .7, e and e - i * .7, real=True, a=.3, rel=1.3 if e else .6, bowed=False)
    b = 0
    for q in tune.split(): n, d = q.split(":"); d = float(d); hold = d * beat > 1.5; B.bow(k, n, w(b), w(b + d), -13.5 if not hold else -16, -26 if hold else None, real=True, a=.09, rel=1.2 if hold else .22); b += d
    for n, b, v in pans: B.pan(n, w(b), v, real=True)
def piece_B():
    """F major. A lullaby for one cello; the handpan only rocks underneath. The violins take the tune an octave higher when the ring is full."""
    n0 = [(0, 5.5)] + [(D[i], 5.5) for i in range(3)] + [(D[i], 5) for i in (3, 4, 5)] + [(D[i], 4) for i in (6, 7, 8, 9)] + [(D[i], 5) for i in (10, 11)] + [(D[12], 1)]
    f, S, T = beats(n0); B = Band(23, f); g = lambda i, txt, v, step=.5: grid(B, S[i], step, txt, v)
    g(0, ". F3 . C4 . A4' . G4' . C4' .", .46); g(1, "F3! C4' A3' G4 . C4' A3' . F4' C4' .", .46); g(2, "D3! A3' C4' F4 . A3' C4' . E4' A3' .", .47); g(3, "Bb2! F3' D4' A4 . F3' D4' C4' F4 D4' .", .48)
    B_ = lambda i, txt, dyn=-13.5: line(B, "sc", S[i], txt, dyn, a=.10, rel=.28)
    B_(1, "A3:1 C4:.5 D4:.5 F4:2.4", -15); B_(2, "E4:1 F4:.5 E4:.5 D4:1 A3:1.9", -14.5); B_(3, "Bb3:1 D4:.5 F4:.5 A4:1.5 G4:1 F4:1", -14); B_(4, "G4:2 E4:1 C4:2"); B_(5, "A4:1.5 G4:.5 F4:1 C4:1 F4:1"); B_(6, "D4:1 F4:.5 A4:.5 C5:2 Bb4:1"); B_(7, "A4:1 G4:1.5 E4:.5 C4:1"); B_(8, "F4:1 A4:.5 D5:1.5 C5:1")
    g(4, "E3! G3' C4 E4' G4 C4' G3 E4' C4 G3'", .47); g(5, "F3! A3' C4 F4' A4 C4' A3 F4' C4 A3'", .48); g(6, "D3! F3' Bb3 D4' A4 F4' Bb3 D4' F4 A3'", .48); g(7, "C3! G3' C4 E4' G4 E4' C4 G3'", .50); g(8, "D3! A3' D4 F4' A4 F4' D4 A3'", .50)
    pad(B, "va", "C4", S[2], S[3], -28, -24, a=1.4); pad(B, "vc", "Bb2 F3", S[3], S[4], -25, -22, a=1.0); pad(B, "vc", "C3 G3", S[4], S[5], -22); pad(B, "va", "E4", S[4], S[5], -24, -21, a=.8); pad(B, "vc", "A2 F3", S[5], S[6], -21); pad(B, "va", "C4", S[5], S[6], -21); pad(B, "cb", "A1", S[5], S[6], -24, -20, a=1.2)
    pad(B, "vc", "Bb2 F3", S[6], S[7], -20); pad(B, "va", "D4 F4", S[6], S[7], -21); pad(B, "cb", "Bb1", S[6], S[7], -19); pad(B, "vc", "C3 G3", S[7], S[8], -20); pad(B, "va", "E4 G4", S[7], S[8], -21); pad(B, "cb", "C2", S[7], S[8], -19); pad(B, "vn", "C5", S[7], S[8], -24, -21, a=1.0); pad(B, "vc", "D3 A3", S[8], S[9], -19); pad(B, "va", "F4 A4", S[8], S[9], -20); pad(B, "cb", "D2", S[8], S[9], -18, -16); pad(B, "vn", "D5", S[8], S[9], -22, -18)
    for k, d in (("vn", -13.5),): line(B, k, S[9], "A4:1 C5:.5 D5:.5 F5:2 E5:1 F5:.5 E5:.5 D5:1 C5:1", d); line(B, k, S[11], "D5:1 F5:.5 G5:.5 A5:1.5 G5:.5 F5:1", d + .5); line(B, k, S[12], "G5:1.5 Bb5:.5 A5:1 G5:1 E5:.95", d, rel=.12)
    B_(9, "A3:1 C4:.5 D4:.5 F4:2 E4:1 F4:.5 E4:.5 D4:1 C4:1", -15); B_(11, "Bb3:2 D4:1 C4:2 Bb3:2 C4:1.9", -14)
    r = lambda i, txt, v=.44: g(i, txt, v, .25)
    r(9, "Bb2! F3' D4' A4' F4 D4' A3' F3' D3 F3' D4' A4' F4 D4' A3' F3'"); r(10, "E3! G3' C4' E4' G4 E4' C4' G3' E3 G3' C4' E4' G4 E4' C4' G3'"); r(11, "G3! Bb3' D4' F4' A4 F4' D4' Bb3' G3 Bb3' D4' F4' A4 F4' D4' Bb3' G3 D4' F4' A4'", .46); r(12, "C3! G3' Bb3' D4' F4 D4' Bb3' G3' C3 G3' Bb3' D4' F4 . E4' . C4 . . .", .46)
    pad(B, "cb", "Bb1", S[9], S[10], -16); pad(B, "cb", "E2", S[10], S[11], -17); pad(B, "cb", "G1", S[11], S[12], -16); pad(B, "cb", "C2", S[12], S[13] - .1, -16, -14, rel=.15); pad(B, "vc", "D3 F3", S[9], S[10], -19); pad(B, "vc", "G3 C3", S[10], S[11], -19); pad(B, "vc", "D3 F3", S[11], S[12], -18); pad(B, "vc", "G3 Bb2", S[12], S[13] - .1, -18, -15, rel=.15); pad(B, "va", "F4 A4", S[9], S[10], -20); pad(B, "va", "E4 G4", S[10], S[11], -20); pad(B, "va", "F4 A4", S[11], S[12], -19); pad(B, "va", "D4 F4", S[12], S[12] + 3, -19, -17); pad(B, "va", "C4 E4", S[12] + 3, S[13] - .1, -18, -15, rel=.15)
    pad(B, "vct", "C3", S[12], S[13] - .1, -28, -21, rel=.12, bus="trem"); pad(B, "vnt", "G4 C5", S[12], S[13] - .1, -31, -22, a=1.2, rel=.12, bus="trem")
    frozen(B, ["F2:cb", "C3:vc", "A3:vc", "E4:va", "G4:va", "C5:vn", "E5:vn", "A5:vn"], [("C4", .13, .45), ("A4", .31, .42), ("F4", .49, .38), ("G4+C3", .69, .46), ("D4", .88, .28)])
    back(B, 60 / 95, [(0, 3, "D2:cb A2:vc F3:vc C4:va", -14, None), (3, 5, "Bb1:cb Bb2:vc F3:vc D4:va", -14, None), (5, 8.1, "F1:cb C3:vc A3:vc F4:va C5:vn", -17, -27)], "A3:1 C4:.5 D4:.5 F4:1 A4:1 G4:1 F4:2.8", [("D3", 0, .55), ("A3", .5, .35), ("C4", 1, .4), ("F4", 1.5, .4), ("A4", 2, .5), ("Bb2", 3, .55), ("F3", 3.5, .35), ("D4", 4, .4), ("F3", 5, .5), ("C4", 5.5, .35), ("A4", 6.02, .32), ("G4", 6.6, .2)], "sc")
    return B, dict(pan=-2.5, sc=1.5, vn=-1.5, va=-2.5, vc=-2.5, cb=-.5, trem=-1), dict(pan=.34, sc=.62, vn=.55, va=.5, vc=.42, cb=.3, trem=.8)
def piece_C():
    """A minor, in flowing groups of three and two (3+3+3+2, later 3+3+3, then 3+3+2: the bars get shorter as the ring fills). Plucked basses, a solo violin, more dance than prayer. Beats are eighths."""
    n0 = [(0, 11)] + [(D[i], 11) for i in range(3)] + [(D[i], 9) for i in (3, 4, 5)] + [(D[i], 8) for i in (6, 7, 8, 9)] + [(D[i], 9) for i in (10, 11)] + [(D[12], 1)]
    f, S, T = beats(n0, 190.); B = Band(37, f); g = lambda i, txt, v, step=1.: grid(B, S[i], step, txt, v)
    g(0, ". . A3 . . E4' . . C4 . D4'", .48); g(1, "A3+E4! . C4' D4 C4 E3' A3! . C4' C4 D4", .56); g(2, "F3+C4! . A3' D4 E4 A3' A4! . E4' G4 E4", .58); g(3, "G3+D4! . G3' E4 D4 G3' B3! . D4' G3 B3'", .58)
    pad(B, "vc", "A2 E3", S[1] + 6, S[2], -28, -25, a=1.0); pad(B, "vc", "F2 C3", S[2], S[3], -25, -23); pad(B, "vc", "G2 D3", S[3], S[4], -24, -22)
    g(4, "A3+E4! C4' E3' D4 C4 A3' A4! E4' C4'", .60); g(5, "F3+A4! C4' G4 F4 A3' E4 C4! F3' A3'", .60); g(6, "C3+E4! G3' C4' G4 C4' E4 D4! G3' C4'", .60); g(7, "G3+D4! B3' D3' B3 D4' C4 D4! G3'", .60); g(8, "D3+F4! A3' D4' E4 D4 F3' A4! F4'", .62)
    sv = lambda i, txt, d=-12.5: line(B, "svn", S[i], txt, d, a=.08, rel=.25)
    sv(5, "C5:6 A4:3", -17); sv(6, "G4:3 C5:3 B4:3", -16); sv(7, "B4:3 G4:3 A4:2", -15); sv(8, "A4:3 D5:3 F5:2", -14)
    P = lambda i, bass, up, v=.55: [B.pluck("cbp", bass, S[i], v, tight=True)] + [B.pluck("vcp", n, S[i] + a, v * .8) for n, a in up]
    P(4, "A1", [("E3", 3), ("C3", 6)]); P(5, "F1", [("C3", 3), ("A2", 6)]); P(6, "C2", [("G2", 3), ("E3", 6)]); P(7, "G1", [("D3", 3), ("B2", 6)]); P(8, "D2", [("A2", 3), ("F3", 6)]); P(9, "A1", [("E3", 3), ("C3", 6)], .65); P(10, "F1", [("C3", 3), ("A2", 6)], .65); P(11, "D2", [("A2", 3), ("F3", 6)], .7); P(12, "E1", [("B2", 3), ("E3", 6)], .7)
    pad(B, "vc", "A2 E3", S[4], S[5], -23); pad(B, "va", "C4 E4", S[4], S[5], -25, -22, a=.8); pad(B, "vc", "F2 C3", S[5], S[6], -21); pad(B, "va", "A3 E4", S[5], S[6], -21); pad(B, "vc", "C3 G3", S[6], S[7], -20); pad(B, "va", "E4", S[6], S[7], -20); pad(B, "vc", "G2 D3", S[7], S[8], -20); pad(B, "va", "B3 D4", S[7], S[8], -20); pad(B, "vc", "D3 A3", S[8], S[9], -19); pad(B, "va", "F4", S[8], S[9], -19); pad(B, "cb", "G1", S[7], S[8], -21, -19, a=.8); pad(B, "cb", "D2", S[8], S[9], -18)
    for k, d in (("vn", -14), ("svn", -14.5)): line(B, k, S[9], "E5:3 D5:1 C5:2 A5:2 A5:2 G5:1 F5:2 E5:1 C5:2", d); line(B, k, S[11], "D5:3 F5:1 E5:2 A5:3", d + .5); line(B, k, S[12], "B5:3 A5:3 G#5:2.85", d, rel=.12)
    line(B, "va", S[9], "C4:3 E4:3 E4:2 F4:3 C4:3 E4:2", -16.5, a=.1); line(B, "va", S[11], "F4:3 A4:3 F4:3 E4:6 E4:2.85", -16, a=.1); line(B, "vc", S[9], "A3:6 G3:2 A3:6 G3:2 F3:6 A3:3 B3:3 A3:3 G#3:2.85", -16.5, a=.12)
    r = lambda i, txt, v=.47: g(i, txt, v, .5)
    r(9, "A3+E4! C4' E4' A4' E4' C4' A3 C4' E4' A4' E4' C4' A3 E4' G4' E4'"); r(10, "F3+C4! A3' C4' F4' C4' A3' F3 A3' C4' F4' C4' A3' F3 C4' E4' C4'"); r(11, "D3+D4! A3' D4' F4' D4' A3' D3 A3' D4' F4' D4' A3' D3 A3' D4' F4' A4' F4'"); r(12, "E3+E4! B3' E4' A4' E4' B3' E3 B3' E4' A4' E4' B3' E3 . B3' . E4 .")
    pad(B, "cb", "A1", S[9], S[10], -17); pad(B, "cb", "F1", S[10], S[11], -17); pad(B, "cb", "D2", S[11], S[12], -16); pad(B, "cb", "E2", S[12], S[13] - .15, -16, -14, rel=.15); pad(B, "vat", "E4", S[12], S[13] - .15, -27, -20, rel=.12, bus="trem"); pad(B, "vct", "E3 B3", S[12], S[13] - .15, -29, -21, rel=.12, bus="trem")
    frozen(B, ["A1:cb", "E3:vc", "A3:vc", "C4:va", "G4:va", "B4:vn", "E5:vn", "G5:vn"], [("E4", .12, .48), ("D4", .26, .36), ("C4", .36, .38), ("A3+E3", .52, .48), ("G4", .70, .38), ("E4", .88, .28)])
    back(B, .32, [(0, 5, "F1:cb C3:vc A3:va E4:va", -14, None), (5, 9, "G1:cb D3:vc B3:va D4:va", -14, None), (9, 16, "C2:cb G2:vc E3:vc C4:va G4:va", -17, -27)], "E5:3 D5:1 C5:1 D5:2 B4:2 C5:5.6", [("F3", 0, .55), ("E4", 0, .6), ("A3", 1, .3), ("D4", 3, .5), ("C4", 4, .5), ("G3", 5, .5), ("D4", 5, .5), ("B3", 7, .45), ("C3", 9, .5), ("G3", 10, .3), ("C4", 11, .4), ("E4", 12, .3), ("G4", 13.6, .22)], "svn")
    return B, dict(pan=-1, svn=0, vn=-2.5, va=-2, vc=-2, cb=-1, cbp=-6, vcp=-7, trem=-1), dict(pan=.32, svn=.62, vn=.6, va=.5, vc=.42, cb=.3, cbp=.35, vcp=.4, trem=.8)
PIECES = dict(A=piece_A, B=piece_B, C=piece_C)
def main(k):
    B, G, W = PIECES[k](); hall = ir("853195", d=2.8, lo=90); hall2 = ir("585739", d=2.9, lo=110); shape = db(curve([(0, -2.5), (D[1], -3.5), (D[3], -3), (D[6], -1.5), (D[8], 0), (D[10], .5), (D[12] - .2, -.5), (D[12] + 1, -2.5), (D[12] + 8, -.5), (BACK, 0), (BACK + 2, 1.5), (62, 0)])); u = np.clip((TT - 57.2) / 1.9, 0, 1); shape *= np.cos(u * np.pi / 2) ** 2; b = D[12]; cut = np.clip((TT - b + .02) / .05, 0, 1) * np.clip((b + .75 - TT) / .5, 0, 1); shape *= 1 - .55 * cut
    y = finish(B, G, W, hall, hall2, -19., shape); save(f"{HERE}/stems/music_{k}.wav", y); json.dump([[a, float(n), float(t), float(e), float(v)] for a, n, t, e, v in B.log], open(f"{HERE}/tmp/music_{k}.json", "w")); print(k, len(B.log), "notes, buses:", {q: round(float(ldb(rms(x[:N]))), 1) for q, x in B.bus.items()}, "level each 2 s:", *(int(ldb(rms(y[a * SR:(a + 2) * SR]))) for a in range(0, 62, 2)))
if __name__ == "__main__": main(sys.argv[1])
