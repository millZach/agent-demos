"""Crash Test: three scores of exactly 47.0 s. python music.py A|B|C -> out/music_A.wav (and notes_A.json for the checks)
A: a gentle waltz with a wink, cello over plucked strings, D major, 88 a minute.  B: long lines, cello and sustained small strings, G major, 59 a minute.  C: cello and grand piano in conversation, F major, 72 then 88 a minute.
Every score hangs on the picture: 1.95 first note, 22.4 ice, 28.5 butter, 34.5 rubber, 39.6 held breath, 40.3 the car snaps back (a run upwards), 41.14 it lands: the music opens, 43.6 the wooden head, then it looks at us in silence until 45.6, 45.9 the cable, 47.0 cut."""
import sys, json, subprocess
from players import *
END = 47.0; LOG = []
def tempo(anchors):
    x, y = zip(*sorted(anchors.items())); f = PchipInterpolator(x, y, extrapolate=True); return lambda b: float(f(b))
def P(s): return [midi(k) for k in s.split('+')]
def log(name, m, t, d): LOG.append((name, m, round(t, 3), round(d, 3)))
class Band:
    """writes notes in beats and plays them in seconds"""
    def __init__(s, T): s.T = T; s.solo = Mix(56); s.grp = Mix(56); s.pno = Mix(56)
    def vc(s, beat, txt, **k):
        for n in parse(txt):
            if n['m']: log('cello', n['m'] + k.get('tr', 0), s.T(beat + n['b']), s.T(beat + n['b'] + n['d']) - s.T(beat + n['b']))
        cello(s.solo, s.T, beat, txt, **k)
    def hold(s, inst, ch, b, d, v, v1=None, g=1.0, over=.12, **k):
        t = s.T(b); L = s.T(b + d) - t + over
        for m in P(ch): log(inst, m, t, L); sec(s.grp, inst, m, t, L, v, v1, g=g, **k)
    def pz(s, inst, ch, b, v, g=1.0, spread=.0, **k):
        for i, m in enumerate(P(ch)): log(inst, m, s.T(b), .5); plk(s.grp, inst, m, s.T(b) + i * spread, v, g=g, **k)
    def run(s, inst, txt, b, step, v, v1=None, g=1.0):
        N = txt.split(); v1 = v if v1 is None else v1
        for i, m in enumerate(N):
            if m != '-': s.pz(inst, m, b + i * step, v + (v1 - v) * i / max(1, len(N) - 1), g=g)
    def pn(s, ch, b, d, v, g=1.0, ped=.0, roll=.0, **k):
        t = s.T(b); L = s.T(b + d) - t
        for i, m in enumerate(P(ch)): log('piano', m, t, L); piano(s.pno, m, t + i * roll, L, v, g=g, ped=ped, **k)

def score_a():
    s = Band(tempo({0: 1.95, 9: 8.06, 21: 16.2, 30: 22.38, 39: 28.5, 48: 34.5, 51: 37.0, 54: 39.62, 66: 40.34, 67: 41.136, 70: 43.17, 73: 45.21, 74: 45.9, 75.6: 47.0}))
    # steel: one held note after the blow, the waltz finds its feet
    s.vc(0, 'A3/3@.26 _B3/1@.38 _D4/1.5@.46 _C#4/.5 _B3/2@.42 _A3/1@.38')
    #        bass  beat 2      beat 3       loudness
    W = [('D2', 'F#3+A3', '', .30), ('B1', 'F#3+A3', 'A3+D4', .33), ('E2', 'G3+B3', 'G3+C#4', .36),
         ('D2', 'F#3+A3', 'A3+D4', .40), ('A#1', 'F#3+C#4', 'C#4+E4', .42), ('B1', 'F#3+B3', 'B3+D4', .45), ('G1', 'G3+B3', 'B3+D4', .45),
         ('G1', 'G3+Bb3', 'Bb3+E4', .43), ('A1', 'A3+D4', 'A3+D#4', .46), ('E2', 'G3', 'G3+C#4', .34)]
    for i, (lo, c2, c3, v) in enumerate(W):
        b = 3 * i; s.pz('cbP' if midi(lo) < 40 else 'vcP', lo, b, v + .12, g=1.0); s.pz('vcP', midi_name(midi(lo) + 12), b, v, g=.55); s.pz('vlaP', c2, b + 1, v - .02, g=.72, spread=.012)
        if c3: s.pz('vlaP' if i % 2 else 'vlnP', c3, b + 2, v - .08, g=.62, spread=.014)
    # glass: the tune
    s.vc(9, 'A3/1@.48 ~F#4/1.5@.6 _E4/.5 E4/2@.56 _C#4/1@.5 D4/1@.55 ~B4/1.5@.68 _A4/.5 G4/2@.62 _F#4/.5 _E4/.5@.54')
    s.pz('vlnP', 'D5', 17.5, .30, g=.5)
    # wood: warmer, and the wink (a B flat that does not belong)
    s.vc(21, 'E4/1.5@.56 _D4/.5 Bb3/1@.52 A3/1@.52 ~F#4/1@.64 _D#4/1@.6 E4/2@.56 _C#4/1@.42')          # E held while the head looks at us (20.7 to 21.7)
    s.hold('vln', 'B5', 27.5, 1.5, .16, .10, g=.34, att=.25, over=.2)
    for ch, b, d in (('G2+D3', 21, 3), ('A2+F#3', 24, 2), ('B2+A3', 26, 1), ('E2+B2', 27, 2), ('A2+G3', 29, 1)): s.hold('vc', ch, b, d, .30, .34, g=.42)
    for ch, b, d in (('Bb3', 21, 3), ('D4', 24, 2), ('D#4', 26, 1), ('G3+E4', 27, 2), ('G3+C#4', 29, 1)): s.hold('vla', ch, b, d, .28, .32, g=.40)
    s.pz('vlnP', 'E5', 22.5, .26, g=.45); s.pz('vlnP', 'D5', 23.0, .24, g=.45)
    # ice: high, thin, still
    s.vc(30, 'A4/3@.34 _B4/1.5@.40 _A4/.5 _F#4/1@.36 E4/3@.24', vib=.8)
    for ch, b, d, v in (('C#5+E5', 30, 3, .20), ('B4+D5+F#5', 33, 3, .22), ('A4+D5', 36, 1.5, .19), ('A4+C#5', 37.5, 1.5, .13)): s.hold('vln', ch, b, d, v, g=.40, att=.3)
    for m, b in (('A3', 31), ('G3', 33), ('D4', 35), ('A2', 36)): s.pz('vlaP' if midi(m) > 47 else 'vcP', m, b, .26, g=.6)
    # butter: one soft, foreign chord
    s.vc(39, 'D3/3.5@.13 _E3/2.5@.12 D3/2@.11 _C#3/1@.12', vib=.5, g=.9)
    for i, ch, b, d in (('vc', 'Bb2+F3', 39, 3.5), ('vla', 'A3', 39, 3.5), ('vc', 'G2+Bb2', 42.5, 2.5), ('vla', 'Bb3', 42.5, 2.5), ('vc', 'A2', 45, 3), ('vla', 'G3', 45, 3)): s.hold(i, ch, b, d, .08, g=.36, att=.5, over=.3)
    # rubber: the same bow pulls tighter and tighter
    s.vc(48, 'E3/1@.24 _G3/1@.32 _Bb3/1@.42 ~C#4/1@.52 _E4/1@.62 ~G4/.97@.78')
    s.hold('cb', 'A1', 48, 5.95, .16, .62, g=.6, over=0, rel=.09); s.hold('vlaT', 'G3', 48, 3, .16, .34, g=.42); s.hold('vlaT', 'G3+C#4', 51, 2.95, .34, .62, g=.46, over=0, rel=.08); s.hold('vlnT', 'E4', 49.5, 1.5, .16, .30, g=.36); s.hold('vlnT', 'Bb4+E5', 51, 2.95, .30, .64, g=.42, over=0, rel=.08)
    # 40.3 it snaps back: everything runs up into the landing
    s.vc(66, 'A3/.25@.5 _C#4/.25@.6 _E4/.25@.7 _G4/.25@.8'); s.run('vlnP', 'A4 C#5 E5 G5 A5 C#6 E6 G6', 66, .125, .34, .66, g=.62); s.run('vlaP', 'A3 C#4 E4 G4 A4 C#5 E5 G5', 66, .125, .36, .66, g=.7); s.pz('cbP', 'A1', 66, .7, g=1.0)
    for i, ch in (('cb', 'A1'), ('vc', 'A2+E3'), ('vla', 'G3+C#4'), ('vln', 'E5+G5')): s.hold(i, ch, 66, .97, .22, .84, g=.52, att=.05, over=0, rel=.08)
    # 48.14 it lands: home
    s.vc(67, '~D5/3.2@.84 _A4/1.3@.5'.replace('~', ''), wet=.42); s.pz('cbP', 'D2', 67, .85, g=1.2); s.pz('vcP', 'D3+A3', 67, .7, spread=.02); s.pz('vlaP', 'F#4', 67, .66, spread=.02); s.pz('vlnP', 'D5+A5', 67, .6, spread=.02, g=.7)
    for i, ch, g in (('cb', 'D2', .6), ('vc', 'D3+A3', .5), ('vla', 'F#3+D4', .5), ('vln', 'A4+F#5', .5)): s.hold(i, ch, 67, 3.5, .68, .12, g=g, over=.3, rel=.7)
    s.pz('vcP', 'A2', 68.98, .4); s.pz('vlaP', 'F#3+D4', 69.5, .32, spread=.03)
    # 51.0 the head turns (50.55 to 51.75, then it only looks at us): did you see that
    for m, b, v in (('F#4', 70.62, .46), ('F4', 71.12, .42), ('F#4', 71.62, .50)): log('vlaP', midi(m), s.T(b), .3); solopizz(s.solo, m, s.T(b), v, g=1.0, length=.9); plk(s.grp, 'vlaP', midi(m), s.T(b), v - .06, g=.5)
    s.pz('vcP', 'D3', 72.12, .34, g=.8)
    # 52.9 the cable: the next waltz begins and is cut off
    s.vc(74, 'E4/2.4@.62 _E4/.6@.9'); s.pz('cbP', 'A1', 74, .8, g=1.1); s.pz('vcP', 'A2+E3', 74, .66, spread=.012); s.pz('vlaP', 'G3+D4', 74, .6, spread=.012)
    s.hold('vc', 'A2+E3', 74, 2.6, .36, .7, g=.5); s.hold('vla', 'G3+D4', 74, 2.6, .36, .7, g=.5); s.hold('vln', 'B4+G5', 74, 2.6, .30, .66, g=.42)
    return s, dict(solo=1.0, grp=1.0, pno=0)

def score_b():
    s = Band(tempo({0: 1.95, 6: 8.06, 13.5: 15.6, 20: 22.4, 26: 28.5, 32: 34.5, 35: 37.45, 37: 39.62, 45: 40.34, 46: 41.136, 49: 44.0, 51: 45.9, 52.1: 47.0}))
    s.vc(0, 'D3/2.5@.28 _E3/.5@.38 ~G3/1@.44 ~B3/2@.54 E4/1.5@.60 _D4/.5 D4/1.5@.56 _B3/.5 C4/1@.54 ~E4/1@.6 G4/1@.66 _F#4/1@.6 F#4/1@.62 _B3/.5 _D#4/.5 ~G4/1.5@.72 _E4/.5 E4/1@.62 _Eb4/1@.5')
    H = [  # beats, length, bass, cellos, violas, violins, loudness from, to
        (0, 4, '', 'G2', 'D3', '', .10, .22), (4, 2, 'E2', 'E3', 'G3+B3', '', .24, .30), (6, 2, 'C2', 'G2+E3', 'G3+B3', 'E4', .30, .36), (8, 2, 'B1', 'G2+D3', 'G3+B3', 'G4', .34, .34), (10, 2, 'A1', 'E3', 'G3+C4', 'E4', .34, .38), (12, 1, 'D2', 'A2', 'G3+C4', 'D4+A4', .40, .42), (13, 1, 'D2', 'A2', 'F#3+C4', 'D4+A4', .42, .38),
        (14, 2, 'D#2', 'B2+F#3', 'A3', 'B3+F#4', .38, .44), (16, 2, 'E2', 'B2+G3', 'B3', 'E4+B4', .46, .48), (18, 1, 'C2', 'G2+E3', 'A3', 'C4+A4', .44, .38), (19, 1, 'C2', 'G2+Eb3', 'A3', 'C4+G4', .36, .26)]
    for b, d, cb, vc, vla, vln, v, w in H:
        for i, ch, g in (('cb', cb, .62), ('vc', vc, .58), ('vla', vla, .58), ('vln', vln, .46)):
            if ch: s.hold(i, ch, b, d, v, w, g=g, att=.28 if b < 4 else .18, over=.2)
    # ice: only the top is left
    s.vc(20, 'B4/2@.36 _A4/1@.34 G4/1.5@.36 _F#4/.5 _D4/1@.26', vib=.8)
    for ch, b, d, v, w in (('D5+G5', 20, 3, .20, .24), ('C5+G5', 23, 1.5, .22, .22), ('C5+F#5', 24.5, 1.5, .20, .10)): s.hold('vln', ch, b, d, v, w, g=.42, att=.35, over=.25)
    s.hold('vla', 'D4', 20, 6, .13, .10, g=.4, att=.4)
    # butter: two deep breaths
    s.vc(26, 'G2/3@.13 _A2/2.8@.12', vib=.5)
    for i, ch, b, d in (('vc', 'Eb3', 26, 3), ('vla', 'Bb3+D4', 26, 3), ('vc', 'C3+Eb3', 29, 3), ('vla', 'G3+C4', 29, 3)): s.hold(i, ch, b, d, .08, g=.38, att=.6, over=.35, rel=.5)
    # rubber
    s.vc(32, 'D3/1@.24 _G3/1@.32 _A3/1@.42 ~C4/1@.56 ~Eb4/.97@.76')
    s.hold('cb', 'D2', 32, 4.96, .16, .64, g=.62, over=0, rel=.09)
    for i, ch, b, d, v, w in (('vc', 'A2', 32, 3, .14, .36), ('vla', 'G3+C4', 32, 3, .14, .36), ('vln', 'D4', 33.5, 1.5, .16, .32), ('vc', 'A2', 35, 1.96, .36, .64), ('vla', 'F#3+C4', 35, 1.96, .36, .66), ('vln', 'D4+A4', 35, 1.96, .32, .66)): s.hold(i, ch, b, d, v, w, g=.52, over=.0 if b == 35 else .15, rel=.08 if b == 35 else .3)
    # it snaps back
    s.vc(45, 'D4/.25@.55 _F#4/.25@.65 _A4/.25@.75 _C5/.25@.86'); s.run('vlaP', 'D4 F#4 A4 C5 D5 F#5 A5 C6', 45, .125, .32, .6, g=.6)
    for i, ch in (('cb', 'D2'), ('vc', 'A2+D3'), ('vla', 'F#3+C4'), ('vln', 'D5+F#5')): s.hold(i, ch, 45, .97, .22, .88, g=.6, att=.05, over=0, rel=.08)
    # landing
    s.vc(46, 'G4/2.3@.84 _D4/.6@.40', wet=.42); s.pz('cbP', 'G1', 46, .75, g=1.1); s.pz('vcP', 'G2+D3', 46, .6, spread=.02)
    for i, ch, g in (('cb', 'G1', .7), ('vc', 'G2+D3', .58), ('vla', 'G3+B3', .58), ('vln', 'D4+B4', .5), ('vln', 'G5', .34)): s.hold(i, ch, 46, 3.0, .72, .12, g=g, over=.4, rel=.8)
    # the head
    for m, b, v in (('D4', 48.60, .48), ('C#4', 48.95, .42), ('D4', 49.30, .52)): log('pizz', midi(m), s.T(b), .3); solopizz(s.solo, m, s.T(b), v, length=.9); plk(s.grp, 'vlaP', midi(m), s.T(b), v - .1, g=.45)
    s.pz('vcP', 'G2', 49.66, .32, g=.8); s.pz('vlnP', 'G5', 18.5, .26, g=.5)
    # the cable
    s.vc(51, 'E4/2.0@.64 _E4/.6@.9'); s.pz('cbP', 'D2', 51, .7)
    for i, ch, g in (('cb', 'D2', .6), ('vc', 'A2+G3', .56), ('vla', 'C4+G4', .56), ('vln', 'C5+A5', .42)): s.hold(i, ch, 51, 2, .34, .78, g=g, att=.09)
    return s, dict(solo=1.0, grp=1.0, pno=0)

def score_c():
    s = Band(tempo({0: 1.95, 8: 8.3, 16: 15.35, 24: 22.2, 32: 28.5, 39: 34.5, 42: 37.0, 45: 39.62, 57: 40.34, 58: 41.136, 61.6: 44.0, 64: 45.9, 65.4: 47.0}))
    def left(b, lo, mid, v, tail=True):
        """left hand and inner notes over two beats: bass, a tenth above, the chord, and a soft echo"""
        m = mid.split(); s.pn(lo, b, 1.9, v + .06, ped=.25); s.pn(m[0], b + .5, 1.4, v - .04, ped=.2); s.pn('+'.join(m[1:]), b + 1, .95, v - .02, ped=.2, roll=.012)
        if tail: s.pn(m[0], b + 1.5, .5, v - .08, ped=.15)
    # steel: the piano starts, the cello answers
    s.vc(0, 'C3/1@.26 ~A3/1.5@.42 _G3/.5 _F3/1@.36 A3/1@.42 _C4/1@.46 ~D4/1.5@.52 _C4/.5@.46')
    s.pn('F2+C3', 0, 2, .24, ped=.6); s.pn('A3', 1, 1, .20, ped=.5)
    left(2, 'F2', 'C3 A3', .27, False); left(4, 'A2', 'F3 C4', .29); left(6, 'Bb1', 'F3 A3 D4', .31)
    # glass
    s.vc(8, 'Bb3/1@.5 ~D4/1@.55 E4/1.5@.6 _D4/.5 C4/1@.55 ~G4/1@.66 F#4/1.5@.64 _E4/.5@.56')
    left(8, 'G2', 'D3 Bb3 F4', .34); left(10, 'C2', 'G2 E3 Bb3', .35); left(12, 'A2', 'E3 G3 C4', .35); left(14, 'D2', 'A2 F#3 C4', .36)
    s.pn('G4', 11.5, .4, .28); s.pn('A4', 15.5, .4, .30)          # the piano nods
    # wood: the strings join
    s.vc(16, 'D4/1@.56 ~G4/1@.68 F4/1@.62 _Db4/1@.56 C4/1@.55 ~A4/1@.7 G4/2@.54')          # G held while the head looks at us
    left(16, 'G2', 'D3 Bb3 F4', .37); left(18, 'Bb1', 'F3 G3 Db4', .36); left(20, 'C3', 'F3 A3 C4', .38); left(22, 'C2', 'G2 E3 Bb3', .30, False); s.pn('C5', 22.7, 1.0, .20, ped=.3)
    for i, ch, b, d in (('vc', 'G2+D3', 16, 2), ('vla', 'Bb3', 16, 2), ('vc', 'Bb2+F3', 18, 2), ('vla', 'G3+Db4', 18, 2), ('vc', 'C3+F3', 20, 2), ('vla', 'A3+C4', 20, 2), ('vc', 'C3+E3', 22, 2), ('vla', 'Bb3', 22, 2)): s.hold(i, ch, b, d, .28, .30, g=.44, att=.2, over=.2)
    # ice
    s.vc(24, 'F4/3@.36 _E4/1@.34 D4/2@.34 _C4/2@.22', vib=.8)
    for ch, b, d, v, w in (('D5+A5', 24, 4, .19, .22), ('D5+F5', 28, 2, .20, .18), ('C5+G5', 30, 2, .17, .08)): s.hold('vln', ch, b, d, v, w, g=.42, att=.4, over=.25)
    s.pn('D3+A3', 24, 3.6, .22, ped=.5, roll=.03); s.pn('F4', 26, 1.8, .18, ped=.5); s.pn('Bb2+F3', 28, 3.4, .20, ped=.4, roll=.03); s.pn('C3+G3', 30, 2, .16, ped=.6)
    # butter
    s.vc(32, 'F3/3.5@.13 _G3/2@.12 _F3/1.4@.11', vib=.5); s.pn('Db2+Ab2', 32, 3.2, .12, ped=.5, roll=.05); s.pn('C4', 33, 2.2, .08, ped=.4); s.pn('Bb1+F2', 35.5, 3.2, .11, ped=.5, roll=.05)
    s.hold('vla', 'Ab3+C4', 32, 3.5, .08, g=.34, att=.7, over=.4, rel=.5); s.hold('vla', 'Bb3+Db4', 35.5, 3.4, .08, g=.34, att=.6, over=.3, rel=.5)
    # rubber
    s.vc(39, 'F3/1@.24 _G3/1@.32 _Bb3/1@.42 ~C4/1@.54 _Db4/1@.64 ~E4/.97@.78')
    for i in range(6): s.pn('C2' if i % 2 == 0 else 'C2+C3', 39 + i, .95, .20 + .075 * i, ped=.02)
    s.hold('cb', 'C2', 39, 5.95, .16, .6, g=.55, over=0, rel=.09); s.hold('vla', 'F3+Bb3', 39, 3, .15, .32, g=.44); s.hold('vla', 'G3+Bb3', 42, 2.95, .34, .62, g=.48, over=0, rel=.08); s.hold('vlnT', 'E4+Db5', 42, 2.95, .28, .62, g=.42, over=0, rel=.08)
    # it snaps back
    s.vc(57, 'C4/.25@.5 _E4/.25@.6 _G4/.25@.7 _Bb4/.25@.8'); s.pn('C2+C3', 57, .5, .5, ped=.1)
    for i, m in enumerate('C4 E4 G4 Bb4 C5 E5 G5 Bb5'.split()): s.pn(m, 57 + i * .125, .2, .34 + .04 * i, ped=.12)
    for i, ch in (('cb', 'C2'), ('vc', 'C3+G3'), ('vla', 'Bb3+E4'), ('vln', 'C5+G5')): s.hold(i, ch, 57, .97, .2, .72, g=.48, att=.05, over=0, rel=.08)
    # landing
    s.vc(58, 'F4/2.3@.82 _C4/.6@.42', wet=.42); s.pn('F1+F2+C3', 58, 3.0, .66, ped=.3); s.pn('A3+C4+F4+A4', 58, 3.0, .56, ped=.3, roll=.02)
    for i, ch, g in (('cb', 'F1', .6), ('vc', 'C3+A3', .5), ('vla', 'F3+C4', .5), ('vln', 'A4+F5', .44)): s.hold(i, ch, 58, 2.8, .66, .12, g=g, over=.3, rel=.7)
    s.pn('C4', 59.5, .5, .30); s.pn('A3', 60, .6, .28, ped=.1)
    # the head
    for m, b, v in (('A3', 61.10, .42), ('G#3', 61.5, .36), ('A3', 61.9, .46)): s.pn(m, b, .16, v, g=1.1); s.pn(midi_name(midi(m) + 12), b, .16, v - .14); solopizz(s.solo, m, s.T(b), v - .1, g=.55, length=.6)
    s.pn('F2', 62.36, .35, .32)
    # the cable
    s.vc(64, 'D4/2.0@.64 _D4/.6@.9'); s.pn('C2+G2+C3', 64, 2.6, .66); s.pn('Bb3+D4+F4', 64, 2.6, .58, roll=.012)
    for i, ch, g in (('vc', 'C3+G3', .54), ('vla', 'Bb3+F4', .5), ('vln', 'D5+A5', .4)): s.hold(i, ch, 64, 2.6, .32, .74, g=g, att=.08)
    return s, dict(solo=1.0, grp=.95, pno=1.0)
def midi_name(m): return 'C C# D D# E F F# G G# A A# B'.split()[m % 12] + str(m // 12 - 1)
def lufs(p): r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; g = lambda k: float(re.findall(k + r':\s+(-?[\d.]+|-inf)', r)[-1]); return g('I'), g('LRA'), g('Peak')
def play(w):
    LOG.clear(); reseed(dict(A=11, B=22, C=33)[w]); s, g = dict(A=score_a, B=score_b, C=score_c)[w](); ir = room(); os.makedirs(HERE + '/out/stems', exist_ok=True); Y = {}
    for k in ('solo', 'grp', 'pno'):
        if g[k]: Y[k] = finish(getattr(s, k), ir, .62)[:int(END * SR)] * g[k]; sf.write(f'{HERE}/out/stems/{w}_{k}.wav', Y[k], SR, subtype='FLOAT')
    json.dump(LOG, open(f'{HERE}/out/notes_{w}.json', 'w')); y = sum(Y.values()); y = band(y, 32); f = int(.006 * SR); y[-f:] *= np.linspace(1, 0, f)[:, None]; y[:f] *= np.linspace(0, 1, f)[:, None]
    p = f'{HERE}/out/music_{w}.wav'; sf.write(p, y * .3, SR, subtype='FLOAT'); I = lufs(p)[0]; y = y * .3 * 10 ** ((-17 - I) / 20); y = master(y, .84); sf.write(p + '.part', y, SR, subtype='PCM_24', format='WAV'); os.replace(p + '.part', p); print(w, '%.1f LUFS, range %.1f, peak %.1f dB' % lufs(p), len(y) / SR, 's'); e = np.sqrt((y[:len(y) // SR * SR] ** 2).mean(1).reshape(-1, SR // 2).mean(1)); print('dB each half second:', ' '.join(f'{20 * np.log10(v + 1e-6):.0f}' for v in e))
    print({k: round(float(20 * np.log10(np.sqrt((v ** 2).mean()) + 1e-9)), 1) for k, v in Y.items()})
if __name__ == '__main__': play(sys.argv[1])
