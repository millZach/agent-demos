"""The Last Minute: three full-length scores, 60 s at 120 beats a minute. python sound/music.py A|B|C -> sound/out/music_A.wav
The tune is Auld Lang Syne (traditional). Everything is played by recorded instruments (VSCO 2 CE, CC0)."""
from orch import *
import sys, orch
B = .5                                                        # one beat in seconds
def world(t): return t if t <= 1.5 else (lambda k: 1.5 + k - k ** 3 + .5 * k ** 4)(min(t - 1.5, 1.0)) if t < 2.5 else 2.0      # the living world: the cork pops at 1.0, the brake grips at 1.5, all is still at 2.5
def arp(mx, inst, chords, t, step, v0, v1, each, **k):
    """broken chords: chords is a list of note lists, `each` notes per chord"""
    n = len(chords) * each
    for c, ch in enumerate(chords):
        ch = [midi(x) for x in ch.split()]
        for i in range(each): q = c * each + i; note(mx, inst, ch[i % len(ch)], t + q * step, step * .9, v0 + (v1 - v0) * q / n + (.07 if i % 4 == 0 else 0), **k)
def pad(mx, insts, txt, t, v, v1=None, beat=B, **k):
    """held chords shared out: insts is a list of (instrument, which note counted from the bottom, level)"""
    at = t; P = [x.split('/') for x in txt.split()]; T = sum(float(b) for _, b in P); v1 = v if v1 is None else v1; run = 0
    for ch, b in P:
        ch = [midi(x) for x in ch.split('+')] if ch != '-' else []; b = float(b); a, c = v + (v1 - v) * run / T, v + (v1 - v) * (run + b) / T
        for inst, i, g in insts:
            if ch: note(mx, inst, ch[min(i, len(ch) - 1)] if i >= 0 else ch[0] - 12, at, b * beat, a, c, g=g, **k)
        at += b * beat; run += b
STR = [('cb', -1, .8), ('vc', 0, .8), ('vc', 1, .5), ('vla', 2, .6), ('vla', 3, .5), ('vln', 4, .55), ('vln', 5, .45)]
BRS = [('tu', -1, .6), ('tb', 0, .6), ('tb', 1, .5), ('hn', 2, .7), ('hn', 3, .6), ('tp', 4, .35)]
P_ = 'Percussion/'
def bd(mx, t, g=1.0, r=1.0): hit(mx, P_ + 'BDrumNewhit_v7_rr1_Sum.wav', t, .75 * g, r, wet=.5)
def timp(mx, m, t, v=.8, g=.6):
    m += orch.TR; k, base = min(((1, 38), (2, 41), (3, 45), (4, 48), (5, 53)), key=lambda q: abs(q[1] - m)); hit(mx, P_ + f'Timpani/Timpani{k}_Hit_v{"4" if v > .5 and k > 1 else "3"}_rr1_Sum.wav', t, g * v, 2 ** ((m - base) / 12), p=.25, wet=.6)
def gong(mx, m, t, g=.4, f='gongHit_f.wav', top=2.3, length=None):
    """the gong's main tone (142 Hz) is moved to note m; what rings above `top` times that is filtered out, so it never fights the tune"""
    F = 440 * 2 ** ((midi(m) + orch.TR - 69) / 12); a = Mix(mx.n / SR); hit(a, P_ + f, t, g * 1.6, F / 142, wet=.8, length=length); i = max(0, int(t * SR) - 2 * SR); mx.dry[i:] += band(a.dry[i:], 28, F * top, 3); mx.wet[i:] += band(a.wet[i:], 28, F * top, 3)
def cym(mx, t, g=.4, f='cymbal-crash1_ff_rr1.wav'): hit(mx, P_ + f, t, g, p=-.1, wet=.5)
def swell(mx, t, g=.4, kind='Long', length=None): hit(mx, P_ + f'susCymb1-cresc-{kind}_v1.wav', t, g, p=.1, wet=.5, fade=.25)

def above(kind):
    """the music of the living world: 2.5 s that are played by the clock of the world, so they wind down with it. One bar leans on the dominant while the cork works its way out; the chord opens when it pops at 1.0"""
    if kind == 'A': return above_a()
    m = Mix(4.2)
    if kind == 'B':
        line(m, 'glock', 'F6/.5 C6/.5 A5/.5 F6/.5 A6/.5 G6/.5 F6/.5 C6/.5', 0, .75, tight=True, g=.55); line(m, 'pno', 'F3+C4+A4/1 C4+F4+A4/1 A#3+D4+F4/1 C4+E4+G4/1', 0, .7, g=.5)
    else:
        for i, n in enumerate('F5 A5 C6 F6 A5 C6 F6 A6 G5 A#5 D6 G6 A5 C6 F6 C7'.split()): note(m, 'glock', n, i * .125, .3, .62, g=.4, tight=True); note(m, 'vlnP', midi(n) - 12, i * .125, .2, .8, g=.55, tight=True)
        pad(m, STR, 'F2+C3+A3+F4+A4+C5/2 A#2+F3+A#3+F4+A#4+D5/2 C3+G3+C4+E4+G4+C5/2', 0, .72); note(m, 'harp', 'F3', 0, 1, .8, g=.8); line(m, 'fl', 'C6/.5 A5/.5 F5/.5 A5/.5 C6/1 D6/1', 0, .7, g=.4)
        for i in range(6): hit(m, P_ + 'Sleighbells_Hit_v1_rr1_Sum.wav' if os.path.exists(LIB + P_ + 'Sleighbells_Hit_v1_rr1_Sum.wav') else P_ + 'Triangle3-HitM_v1_rr1_Sum.wav' if os.path.exists(LIB + P_ + 'Triangle3-HitM_v1_rr1_Sum.wav') else P_ + 'cymbal-crash1_pp_rr1.wav', i * .25, .18)
    return m
def above_a():
    m = Mix(4.2); SB = next((P_ + f for f in ('Sleighbells_Hit_v1_rr1_Sum.wav', 'Triangle3-HitM_v1_rr1_Sum.wav', 'cymbal-crash1_pp_rr1.wav') if os.path.exists(LIB + P_ + f)))
    # 0 to 1: held breath. Soft strings swell, plucked notes climb, bells of a sleigh far below
    pad(m, STR, 'C3+G3+E4+G4+A#4+C5/2', 0, .36, .76, att=.05); note(m, 'harp', 'C3', 0, 1, .7, g=.8); note(m, 'harp', 'C4', 0, 1, .6, g=.6)
    for i, n in enumerate('C5 E5 G5 A#5 G5 A#5 C6 E6'.split()): v = .34 + .04 * i; note(m, 'glock', n, i * .125, .3, v, g=.36, tight=True); note(m, 'vlnP', midi(n) - 12, i * .125, .2, v + .12, g=.5, tight=True)
    line(m, 'fl', 'G5/.5 A#5/.5 C6/.5 E6/.5', 0, .35, .7, g=.34); hit(m, P_ + 'susCymb1-cresc-Short_v1.wav', 1.0, .16, p=.1, wet=.5, fade=.25)
    for i in range(4): hit(m, SB, i * .25, .07 + .03 * i)
    # 1.0: it opens
    for i, n in enumerate('F6 A5 C6 F6 A6 C6 F6 A6 G5 A#5 D6 G6 A5 C6 F6 C7'.split()): note(m, 'glock', n, 1 + i * .125, .3, .62, g=.4, tight=True); note(m, 'vlnP', midi(n) - 12, 1 + i * .125, .2, .8, g=.55, tight=True)
    pad(m, STR, 'F2+C3+A3+F4+A4+C5/2 A#2+F3+A#3+F4+A#4+D5/2 C3+G3+C4+E4+G4+C5/2', 1.0, .78); note(m, 'harp', 'F3', 1.0, 1, .85, g=.8); note(m, 'harp', 'F2', 1.0, 1, .7, g=.6); line(m, 'fl', 'F6/.5 A5/.5 F5/.5 A5/.5 C6/1 D6/1', 1.0, .7, g=.4)
    for i in range(8): hit(m, SB, 1 + i * .25, .18)
    return m
def wound_down(m, ir, total):
    y = finish(m, ir, .9); t = np.arange(int(4.0 * SR)) / SR; w = np.array([world(x) for x in t[::48]]); w = np.interp(t, t[::48], w); pos = w * SR; i = np.clip(pos.astype(int), 0, len(y) - 2); f = (pos - i)[:, None]; z = y[i] * (1 - f) + y[i + 1] * f; sp = np.gradient(w, 1 / SR); z *= np.clip(sp * 1.4, 0, 1)[:, None]; out = np.zeros((total, 2), np.float32); out[:len(z)] = z; return out

DECADES = [('2010s', 20, 18000, 1.0), ('2000s', 30, 15000, .95), ('1990s', 45, 12500, .85), ('1980s', 60, 11000, .8), ('1970s', 70, 9000, .6), ('1960s', 110, 6500, .3), ('1950s', 170, 5000, .08), ('1940s', 260, 3600, 0.0)]
def decades(total, ir):
    """0:24 to 0:32: 'Should auld acquaintance be forgot, and never brought to mind', two beats in the sound of each decade"""
    out = np.zeros((total, 2), np.float32); tune = ['F4/1.5 F4/.5', 'F4/1 A4/1', 'G4/1.5 F4/.5', 'G4/1 A4/1', 'F4/1.5 F4/.5', 'A4/1 C5/1', 'D5/2', 'D5/2']; bass = ['F1', 'D2', 'C2', 'C2', 'F2', 'A2', 'A#1', 'A#1']; ch = ['F3 A3 C4', 'D3 F3 A3', 'C3 E3 A#3', 'E3 G3 A#3', 'F3 A3 C4', 'F3 A3 D#4', 'A#3 D4 F4', 'A#3 D4 G4']
    for i, (nm, lo, hi, width) in enumerate(DECADES):
        m = Mix(3.0); t = .35; M, b, c = tune[i], bass[i], ch[i].split(); oc = 12
        if i == 0:                                            # clean and close: felt piano, deep kick, wide strings
            line(m, 'pno', M, t, .72, tr=oc, g=1.0, tight=True, wet=.25); line(m, 'pno', M, t, .6, tr=0, g=.6, tight=True); pad(m, [('vln', 2, .4), ('vla', 1, .4), ('vc', 0, .5)], '+'.join(c) + '/2', t, .6)
            for k in (0, .5): bd(m, t + k, .9, .8)
            note(m, 'cb', b, t, 1, .8, g=.8); [hit(m, P_ + 'Snare2-HitSN_v5_rr1_Sum.wav', t + k, .22, 1.2) for k in (.25, .75)]
        elif i == 1:                                          # bright pop band
            line(m, 'pno', M, t, .85, tr=oc, g=.8, tight=True); line(m, 'vln', M, t, .8, tr=oc, g=.7, att=.04)
            for k in range(4): bd(m, t + k * .25, .55 if k % 2 else .8, 1.1); hit(m, 'Miscellania Raw/Misc 2/tamb2_1.wav', t + k * .25, .25)
            line(m, 'cbP', f'{b}/.5 {b}/.5 {b}/.5 {b}/.5', t, .9, g=1.0); [note(m, 'pno', x, t + k, .4, .7, g=.4) for x in c for k in (0, .5)]; hit(m, P_ + 'Snare2-HitSN_v7_rr1_Sum.wav', t + .5, .4)
        elif i == 2:                                          # big ballad
            line(m, 'solo', M, t, .8, tr=oc, g=.8, wet=.7); [note(m, 'pno', x, t + q * .125, .6, .62, g=.55) for q, x in enumerate((c * 3)[:8])]; note(m, 'cb', b, t, 1, .7, g=.8); pad(m, [('vla', 1, .5), ('vc', 0, .5)], '+'.join(c) + '/2', t, .6); hit(m, P_ + 'Snare2-HitSN_v5_rr2_Sum.wav', t + .5, .3, .85, wet=1.2)
        elif i == 3:                                          # brass stabs and a drum in a tiled room
            line(m, 'tp', M, t, .85, tr=oc, g=.55, att=.02); [note(m, 'organ', midi(x) + 12, t + k, .16, .8, g=.4) for x in c for k in (0, .25, .5, .75)]; [note(m, 'tbS', x, t + k, .2, .9, g=.5) for x in c for k in (0, .5)]
            hit(m, P_ + 'Snare2-HitSN_v9_rr1_Sum.wav', t + .5, .8, .85, wet=2.2, length=.4); bd(m, t, .9); line(m, 'cbP', f'{b}/.5 {b}/.5 {b}/.5 {b}/.5', t, .95, g=.9)
        elif i == 4:                                          # dance floor strings
            line(m, 'vln', M, t, .85, tr=oc, g=.7, att=.03); line(m, 'vln', M, t, .8, tr=0, g=.5, att=.03); [bd(m, t + k * .5, .8, 1.15) for k in range(2)]; [hit(m, P_ + 'Triangle6-HitM_v1_rr1_Sum.wav' if os.path.exists(LIB + P_ + 'Triangle6-HitM_v1_rr1_Sum.wav') else 'Miscellania Raw/Misc 2/tamb2_2.wav', t + .25 + k * .5, .3) for k in range(2)]
            for k in range(4): note(m, 'cbP', midi(b) + (12 if k % 2 else 0), t + k * .25, .2, .95, g=.9)
            [note(m, 'vlaS', midi(x) + 12, t + k * .125, .1, .7, g=.3) for k, x in enumerate((c * 3)[:8])]
        elif i == 5:                                          # beat club: organ, tambourine
            line(m, 'organ', M, t, .8, tr=oc, g=.7); line(m, 'tp', M, t, .7, tr=oc, g=.35); [hit(m, 'Miscellania Raw/Misc 2/tamb3_1.wav', t + k * .25, .4) for k in range(4)]; line(m, 'cbP', f'{b}/1 {b}/1', t, .95, g=1.0); [note(m, 'pno', midi(x) + 12, t + k, .3, .8, g=.4) for x in c for k in (.25, .75)]; hit(m, P_ + 'Snare2-HitSN_v7_rr2_Sum.wav', t + .5, .5)
        elif i == 6:                                          # slow dance: trombones, walking bass
            line(m, 'cl', M, t, .75, tr=oc, g=.7); [note(m, 'tb', x, t, 1, .6, g=.45) for x in c]; line(m, 'cbP', f'{b}/1 D2/1', t, .95, g=1.1); [note(m, 'pno', midi(x) + 12, t + k / 6, .15, .7, g=.35) for k in range(6) for x in c[1:]]; hit(m, P_ + 'cymbal-crash1_pp_rr1.wav', t + .5, .15)
        else:                                                 # a dance band on a shellac record
            line(m, 'tpM', M, t, .85, tr=0, g=.9, wet=.1); [note(m, 'cl', midi(x) + 12, t, 1, .6, g=.35) for x in c]; [note(m, 'tb', x, t + k, .3, .7, g=.4) for x in c for k in (.25, .75)]; line(m, 'cbP', f'{b}/1 F2/1', t, .95, g=1.2); [note(m, 'pno', midi(x), t + k, .2, .8, g=.4) for x in c for k in (.25, .75)]
        y = band(finish(m, ir, .55), lo, hi, 2 if i < 5 else 3); mid = y.mean(1, keepdims=True); y = mid + (y - mid) * width
        if i >= 5: y = np.tanh(y * (1.5 + .5 * (i - 5))) / (1.3 + .3 * (i - 5))                     # valves
        r = np.random.default_rng(i); n = len(y); tt = np.arange(n) / SR
        if i >= 3: y += (band(r.normal(size=(n, 1)), 900, hi) * [0, 0, 0, .0022, .0035, .005, .007, .011][i]).astype(np.float32)
        if i >= 5: cr = np.zeros((n, 1)); at = r.integers(0, n, [0, 0, 0, 0, 0, 14, 40, 110][i]); cr[at, 0] = r.exponential(.16, len(at)) * r.choice([-1, 1], len(at)); y += band(cr, 700, hi) * 1.6
        if i >= 6: w = np.cumsum(1 + .0022 * np.sin(2 * np.pi * 1.3 * tt) + .0008 * np.sin(2 * np.pi * 7 * tt)); y = np.stack([np.interp(w, np.arange(n), y[:, c]) for c in (0, 1)], 1).astype(np.float32)
        a = int(t * SR); L = int((1.0 + (.30 if i == 7 else .035)) * SR); e = np.ones(L); f = int(.02 * SR); e[:f] = np.linspace(0, 1, f); j = int((.30 if i == 7 else .045) * SR); e[-j:] = np.linspace(1, 0, j)
        rms = np.sqrt((y[a:a + int(SR)] ** 2).mean()); y = y * (.105 if i < 5 else .095) / rms; s0 = int((24 + i) * SR) - int(.01 * SR); out[s0:s0 + L] += y[a - int(.01 * SR):a - int(.01 * SR) + L] * e[:, None]
    return out

def back_in_time(m):
    """0:32 to 0:35.5: the tune goes on, older every half second, and falls into the deep"""
    t = 32.0; line(m, 'pno', 'C5+A4+F4/1', t, .8, g=.8); note(m, 'cbP', 'F2', t, .4, .9); line(m, 'solo', 'A4/.5 A4/.5', t + .5, .7, g=.6); [note(m, i, x, t + .5, .5, .65, g=.5) for i, x in (('vla', 'C4'), ('vc', 'F3'))]
    [note(m, 'organ', x, t + 1.0, .5, .8, g=.38) for x in ('F3', 'C4', 'F4', 'A4', 'F2')]; [note(m, i, x, t + 1.5, .55, .75, g=.6) for i, x in (('hn', 'C3'), ('hn', 'G3'), ('tb', 'C3'), ('ob', 'G4'))]
    hit(m, 'Miscellania Raw/Misc 2/NepaleseBells/fx_long_1_main.wav', t + 2.0, .5, .6, wet=.9); hit(m, P_ + 'gongHit_mf.wav', t + 2.0, .5, .75, wet=.8); [hit(m, P_ + 'LogDrumLo_MedM_v3_rr1_Sum.wav', t + 2.5 + k, g, .55, wet=.8) for k, g in ((0, .7), (.25, .4), (.5, .7), (.75, .35))]
    for inst, n, g in (('vlnT', 'C6', .32), ('vlnT', 'F5', .32), ('vlaT', 'A4', .4), ('vcT', 'F3', .5), ('cbT', 'F2', .5)): note(m, inst, n, t + .1, 3.3, .35, .95, g=g, bend=-24, rel=.12)
    hit(m, P_ + 'bassdrum_rub_v1.wav' if os.path.exists(LIB + P_ + 'bassdrum_rub_v1.wav') else P_ + 'gongscrape_mf.wav', t + 1.8, .5, .5, wet=.7); hit(m, P_ + 'gongHit_f.wav', t + 3.4, .7, .6, wet=.6, length=1.2, rev=True)
    k = np.clip((np.arange(m.n) / SR - 34.3) / 1.25, 0, 1); e = (1 - k * k * (3 - 2 * k))[:, None].astype(np.float32); m.dry *= e; m.wet *= e      # it dies away while the camera arrives

def a_still(m):
    """2.5 to 4: the world stands still; the clock, one high note, the first notes of the tune, far away. The fall takes the fourth note away with it"""
    note(m, 'vlnT', 'C6', 2.05, 2.05, .12, .30, g=.35, att=.7); note(m, 'solo', 'F6', 2.3, 1.75, .10, .28, g=.22, att=.7)
    line(m, 'glock', 'C6/1 F6/1.5 F6/.5 F6/1', 2.5, .5, g=.42, wet=.9); line(m, 'harp', 'C4/1 F4/1.5 F4/.5', 2.5, .35, g=.35)

def a_fall(m):
    """4 to 8: the fall"""
    for inst, n, g in (('cbT', 'D2', .7), ('vcT', 'D3', .7), ('vcT', 'A2', .5), ('vlaT', 'F3', .5), ('vlaT', 'A3', .45), ('vlnT', 'D4', .45), ('vlnT', 'E4', .4)): note(m, inst, n, 4.0, 3.95, .2, .98, g=g, att=.5, rel=.1, bend=-1 if inst != 'cbT' else 0)
    line(m, 'hn', 'D3/2 C3/2 A#2/2 A2/2', 4.0, .3, .9, g=.7); line(m, 'tb', 'D3/2 C3/2 A#2/2 A2/2', 4.0, .2, .95, g=.6); line(m, 'cb', 'D2/2 C2/2 A#1/2 A1/2', 4.0, .4, .95, g=.8); swell(m, 7.95, .5)
    for i in range(24): timp(m, 38, 6.5 + i * .0625, .25 + .028 * i, .5)

def a_well(m):
    """8 to 12: the Well. A machine in eighth notes, slowing with the brakes"""
    bd(m, 8.0, 1.1, .7); timp(m, 38, 8.0, 1, .8); gong(m, 'D2', 8.0, .6, 'gongHit_fff.wav', 4.3); pad(m, BRS, 'D3+A3+D4+F4+A4/1', 8.0, .95, g=1.0) if False else [note(m, i, n, 8.0, 1.3, .95, .5, g=g) for i, n, g in (('tu', 'D2', .6), ('tb', 'D3', .55), ('tb', 'A3', .5), ('hn', 'D4', .7), ('hn', 'F4', .6), ('hn', 'A4', .5))]
    st = 8.0; step = .125; seq = 'D3 A3 D3 F3 D3 A3 D3 E3'.split(); seq2 = 'D3 A#3 D3 F3 D3 A#3 D3 G3'.split(); i = 0; tt = st
    while tt < 11.86:
        k = tt - 8; s = seq if int(k) % 2 == 0 else seq2; g = 1 - .25 * max(0, (k - 2) / 2); note(m, 'vcS', s[i % 8], tt, .1, .85, g=.7 * g, tight=True); note(m, 'vlaS', midi(s[i % 8]) + 12, tt, .1, .8, g=.5 * g, tight=True); note(m, 'vlnS', midi(s[(i + 2) % 8]) + 12, tt, .1, .7, g=.32 * g, tight=True)
        if i % 4 == 0: hit(m, P_ + 'BrakeDrum1_Hammer_v1_Sum.wav', tt, .16, .8, p=.3, wet=.7)
        i += 1; tt += step * (1 + 1.9 * max(0, (tt - 9.9) / 2.1) ** 1.6)
    line(m, 'cb', 'D2/2 A#1/2 G1/2 A1/2', 8.0, .8, g=.9); line(m, 'vla', 'F4/2 F4/2 A#4/2 C#5/1.9', 8.0, .45, .85, g=.6); line(m, 'vln', 'A4/2 A#4/2 D5/2 E5/1.9', 8.0, .45, .95, g=.6); line(m, 'hn', '-/4 D4/1.5 D4/.5 F4/1 E4/.9', 8.0, .5, .9, g=.7); swell(m, 11.97, .45, 'Median')

def a_stands(m):
    """12 to 16: it stands. Four locks, and the tune in minor between them"""
    for k, (b, c) in enumerate((('D2', 'D3 A3 D4'), ('C2', 'C3 A3 D4'), ('A#1', 'A#2 F3 D4'), ('A1', 'A2 E3 A3'))):
        t = 12.0 + k; bd(m, t, 1.0 if k == 0 else .8, .75); timp(m, midi(b) + 12, t, .9, .6); note(m, 'cb', b, t, .85, .95, .5, g=1.0); note(m, 'tu', b, t, .45, .95, .6, g=.7); [note(m, 'tb', x, t, .30, .95, .7, g=.5) for x in c.split()]; [note(m, 'vcS', x, t, .2, 1, g=.6) for x in c.split()]
    note(m, 'vlnT', 'D6', 12.1, 3.7, .22, .5, g=.35, att=.5); note(m, 'vlnT', 'A5', 12.1, 3.7, .22, .5, g=.35, att=.5); line(m, 'hn', 'A3/1 D4/1.5 D4/.5 D4/1 F4/1 E4/1.5 D4/.5', 12.5, .5, .8, g=.85, wet=.7); swell(m, 15.98, .5, 'Median')

def a_year26(m):
    """16 to 24: 2026. The tune at half speed, as big as the drum"""
    pad(m, STR, 'C#3+G#3+C#4+F4+G#4+F5/3 A#2+F3+A#3+D4+F4+D5/1 A2+F3+C4+F4+A4+F5/2 D3+F3+A3+F4+A4+F5/2 G2+D3+A#3+D4+G4+D5/3 G2+D3+A#3+D4+F4+D5/1 C3+G3+A#3+E4+G4+E5/2 C3+G3+A#3+E4+A4+E5/2', 16.0, .55, .95, att=.16)
    for inst, tr, g in (('hn', 0, 1.0), ('hn', 0, .6), ('tb', -12, .5), ('vln', 12, .55)): line(m, inst, 'C4/1 F4/3 F4/1 F4/2 A4/2 G4/3 F4/1 G4/2 A4/2', 15.5, .62, .98, tr=tr, g=g, att=.09, hold=.98)
    line(m, 'tp', '-/8 C5/2 A#4/2 C5/2 C5/2', 16.0, .5, .9, g=.4); bd(m, 16.0, .9, .7); timp(m, 49, 16.0, .8); gong(m, 'C#2', 16.0, .5)
    arp(m, 'vcS', ['C#3 G#3 C#4 F4', 'C#3 F3 A#3 D4', 'A2 F3 A3 C4', 'D3 F3 A3 D4', 'G2 D3 A#3 D4', 'G2 D3 A#3 D4', 'C3 G3 A#3 E4', 'C3 G3 A#3 E4'], 16.0, .25, .35, .95, 4, g=.55, tight=True); arp(m, 'vlaS', ['F4 G#4 C#5 G#4', 'F4 G#4 A#4 F4', 'C4 F4 A4 F4', 'D4 F4 A4 F4', 'D4 G4 A#4 G4', 'D4 G4 A#4 G4', 'E4 G4 A#4 G4', 'E4 A4 C5 A4'], 18.0 - 2, .25, .3, .95, 4, g=.42, tight=True)
    for i in range(16): timp(m, 48, 22.0 + i * .125, .3 + .045 * i, .55)
    swell(m, 23.97, .55)
    bd(m, 24.0, 1.0, .7); gong(m, 'F1', 24.0, .5, length=2.5)

def a_way_up(m):
    """37.5 to 40: the way up. One by one they come back"""
    note(m, 'cbT', 'C2', 37.5, 2.5, .3, .8, g=.8, att=.2); line(m, 'vc', 'C3/1 E3/.5 G3/.5 A#3/1 C4/1 E4/1', 37.5, .45, .85, g=.8); line(m, 'vla', '-/1 G3/.5 A#3/.5 C4/1 E4/1 G4/1', 37.5, .4, .85, g=.75); line(m, 'cl', '-/1.5 C4/.5 E4/.5 G4/.5 A#4/1 C5/1', 37.5, .4, .8, g=.6); line(m, 'vln', '-/2 E4/.5 G4/.5 A#4/.5 C5/.5 E5/1', 37.5, .4, .9, g=.75); line(m, 'hn', '-/3 C4/1 E4/1', 37.5, .5, .85, g=.8); line(m, 'tp', '-/4 G4/.5 A#4/.5', 37.5, .5, .85, g=.5)
    for i in range(int(2.4 / .0833)): x = 36 + [0, 4, 7, 10, 12, 16, 19, 22][min(7, i // 4)]; note(m, 'vcS', x + (i % 4) * 0, 37.6 + i * .0833, .07, .3 + .02 * i, g=.45, tight=True)
    for i in range(20): timp(m, 48, 38.75 + i * .0625, .2 + .035 * i, .5)
    swell(m, 39.97, .5)

def a_year27(m):
    """40 to 43: the new year comes down, all light and glass"""
    bd(m, 40.0, .5, .7); note(m, 'cb', 'F2', 40.0, 3.0, .5, .3, g=.7)
    for inst, n, g in (('vlnT', 'A5', .35), ('vlnT', 'C6', .35), ('vln', 'F5', .4), ('vla', 'C5', .4), ('vla', 'A4', .4), ('vc', 'F3', .5)): note(m, inst, n, 40.0, 1.55, .5, .55, g=g, att=.12)
    for inst, n, g in (('vlnT', 'A#5', .35), ('vlnT', 'D6', .35), ('vln', 'F5', .4), ('vla', 'D5', .4), ('vla', 'A#4', .4), ('vc', 'F3', .5)): note(m, inst, n, 41.5, 1.45, .5, .6, g=g, att=.12)
    up = 'F4 A4 C5 F5 A5 C6 F6 A6 F6 C6 A5 F5'.split(); up2 = 'F4 A#4 D5 F5 A#5 D6 F6 A#6 F6 D6 A#5 F5'.split()
    for i in range(12): note(m, 'harp', up[i], 40.0 + i * .125, .8, .7, g=.6); note(m, 'harp', up2[i], 41.5 + i * .125, .8, .7, g=.6)
    line(m, 'glock', 'F6/1.5 F6/.5 F6/1 A6/1 G6/1.5 F6/.5', 40.0, .6, g=.42, wet=.9); line(m, 'fl', 'F5/1.5 F5/.5 F5/1 A5/1 G5/1.5 F5/.5', 40.0, .6, g=.5); line(m, 'pic', '-/3 A5/1 G5/1.5 F5/.5', 40.0, .4, g=.25)

def a_fits(m):
    """43 to 48: it fits. The locks open, one chord higher each time"""
    note(m, 'cb', 'F2', 43.0, 1.0, .8, .5, g=.9); bd(m, 43.0, .6, .8); [note(m, i, n, 43.0, 1.0, .55, .65, g=g) for i, n, g in (('vc', 'C3', .6), ('vla', 'F4', .5), ('vla', 'A4', .5), ('vln', 'C5', .5), ('vln', 'F5', .45), ('hn', 'A3', .5), ('hn', 'C4', .5))]
    for k, (b, c, hi) in enumerate((('F2', 'F3 C4 F4 A4', 'C5'), ('G2', 'G3 D4 G4 A#4', 'D5'), ('A2', 'A3 E4 A4 C5', 'E5'), ('A#2', 'A#3 F4 A#4 D5', 'F5'))):
        t = 44.0 + k; v = .72 + .08 * k; bd(m, t, .7 + .1 * k, .85); timp(m, midi(b), t, .8, .5); note(m, 'cb', b, t, .95, v, g=.9); note(m, 'tu', midi(b) - 0, t, .8, v, g=.5)
        for i, x in enumerate(c.split()): note(m, 'hn' if i > 1 else 'tb', x, t, .92, v, v * .9, g=.55); note(m, 'vla' if i < 3 else 'vln', x, t, .97, v, g=.5)
        note(m, 'vln', hi, t, .97, v, g=.6); note(m, 'tp', hi, t + .5, .45, v, g=.4)
        for q in range(8): x = c.split()[q % 4]; note(m, 'vlaS', x, t + q * .125, .1, v, g=.42, tight=True); note(m, 'vcS', midi(x) - 12, t + q * .125, .1, v, g=.45, tight=True)
    swell(m, 47.97, .5)

def a_turns(m):
    """48 to 52: it turns, and throws us up into the air"""
    bd(m, 48.0, 1.0, .7); timp(m, 48, 48.0, 1, .7); cym(m, 48.0, .35); pats = ['C4 E4 G4 A#4', 'C4 F4 A4 C5', 'D4 F4 A#4 D5', 'E4 G4 C5 E5', 'F4 A4 C5 F5', 'G4 A#4 D5 G5', 'A4 C5 F5 A5', 'A#4 D5 G5 A#5']
    for c, ch in enumerate(pats):
        ch = ch.split(); t = 48.0 + c * .5; v = .7 + .035 * c
        for q in range(4): x = ch[q]; [note(m, i, midi(x) + o, t + q * .125, .11, v, g=g, tight=True) for i, o, g in (('vlnS', 0, .5), ('vlaS', -12 if midi(x) > 80 else 0, .45), ('vcS', -12, .5))]
        note(m, 'cb', 'C2', t, .46, v, g=.8); note(m, 'tb', ch[0], t, .45, v, g=.4); note(m, 'hn', ch[1], t, .47, v, g=.55); note(m, 'hn', ch[2], t, .47, v, g=.5); note(m, 'vln', ch[3], t, .49, v, g=.55); timp(m, 48, t, .5 + .06 * c, .45); timp(m, 48, t + .25, .4 + .06 * c, .4)
    line(m, 'tp', 'C4/.5 C4/.5 F4/1 F4/.5 F4/.5 A4/1 G4/.75 F4/.25 G4/.5 A4/.5 C5/2', 48.0, .7, .98, g=.6); swell(m, 51.93, .55)

def a_midnight(m):
    """55.5: one note. 56: midnight"""
    note(m, 'solo', 'C5', 55.5, .5, .55, .75, g=1.0, att=.06, rel=.06, wet=.6)
    full = [('vln', 24, .75), ('vln', 12, .8), ('vla', 12, .6), ('tp', 12, .6), ('tp', 0, .5), ('hn', 0, .8), ('fl', 24, .4), ('pic', 24, .28), ('vc', 0, .7)]
    for inst, tr, g in full: line(m, inst, 'F4/1.5 F4/.5 F4/1 A4/1 G4/1.5 F4/.5 G4/1 A4/1.2', 56.0, .95, 1.0, tr=tr, g=g, att=.035, hold=.98)
    pad(m, [('cb', -1, 1.0), ('vc', 0, .7), ('tb', 1, .6), ('tb', 2, .55), ('hn', 3, .6), ('vla', 4, .5), ('organ', 0, .35), ('organ', 1, .3), ('organ', 3, .3), ('organ', 4, .3), ('tu', -1, .7)], 'F2+C3+F3+A3+C4/2 F2+C3+F3+A3+C4/1 D2+D3+F3+A3+D4/1 C3+G3+C4+E4+A#4/2 C3+G3+C4+E4+A#4/2.2', 56.0, .92, 1.0)
    for t, g in ((56.0, 1.1), (57.0, .7), (58.0, 1.0), (59.0, .7)): bd(m, t, g, .75); cym(m, t, .42 * g)
    for i, x in enumerate((41, 41, 48, 41, 36, 43, 48, 48)): timp(m, x if x > 37 else 48, 56 + i * .5, .85, .6)
    for i in range(8): timp(m, 48, 59.0 + i * .125, .5 + .05 * i, .45)
    for i, x in enumerate('F5 C6 A5 C6 F6 C6 A5 F5 E5 C6 G5 C6 E6 C6 A#5 G5'.split()): note(m, 'glock', midi(x) + 12, 56 + i * .25, .4, .75, g=.4, tight=True); note(m, 'harp', x, 56 + i * .25, .5, .8, g=.45)
    for t, n in ((56.0, 'F5'), (56.5, 'C5'), (57.0, 'G4'), (57.5, 'C5'), (58.0, 'C5'), (58.5, 'G4'), (59.0, 'F5'), (59.5, 'C5')): note(m, 'bell', midi(n) + 0, t, 3, .9, g=.55, tight=True, wet=.9)

# ------------------------------------------------------------------ B: a few people in a room, until midnight
def pno8(m, txt, t, v, g=.8, **k): line(m, 'pno', txt, t, v, g=g, **k); line(m, 'pno', txt, t, v * .92, tr=12, g=g * .8, **k)
def b_still(m):
    line(m, 'pno', 'C5/1 F5/1.5 F5/.5 F5/1', 2.0, .34, g=.8, wet=.95); note(m, 'solo', 'F6', 1.5, 2.5, .08, .22, g=.2, att=1.0); note(m, 'vlnT', 'C6', 1.4, 2.6, .08, .2, g=.2, att=1.0)
def b_fall(m):
    line(m, 'vc', 'D4/2 C4/2 A#3/2 A3/2', 4.0, .35, .95, g=1.1); line(m, 'solo', '-/2 F5/2 D5/2 E5/2', 4.0, .3, .9, g=.7); tt = 4.0; k = 0
    while tt < 7.98: x = (tt - 4) / 4; note(m, 'pno', ('D2', 'D3', 'A2', 'D3')[k % 4], tt, .4, .25 + .7 * x, g=.6 + .3 * x); note(m, 'pno', ('D3', 'F3', 'D3', 'E3')[k % 4], tt, .4, .2 + .65 * x, g=.5); tt += .5 * (1 - .75 * x); k += 1
    note(m, 'cbT', 'D2', 4.4, 3.5, .15, .8, g=.5, att=.8); note(m, 'vlaT', 'A3', 5.5, 2.4, .1, .8, g=.35, att=.8); swell(m, 7.96, .3)
def b_well(m):
    for n, g in (('D1', 1.0), ('D2', 1.0), ('A2', .6), ('D3', .7), ('F4', .5), ('A4', .5), ('D5', .5)): note(m, 'pno', n, 8.0, 3, .95, g=g)
    bd(m, 8.0, .7, .7); note(m, 'cb', 'D2', 8.0, 1.8, .8, .5, g=.8); A = 'D3 A3 D4 F4 D4 A3'.split(); C = 'D3 A#3 D4 G4 D4 A#3'.split(); i = 0; tt = 8.0; st = 1 / 6
    while tt < 11.9:
        k = tt - 8; s = A if int(k) % 2 == 0 else C; g = 1 - .2 * max(0, (k - 2) / 2); note(m, 'pno', s[i % 6], tt, .5, .66 + (.14 if i % 3 == 0 else 0), g=.75 * g, tight=True)
        if i % 3 == 0: note(m, 'vcP', ('D2', 'D2', 'A#2', 'A#2')[int(k) % 4] if k < 2 else 'G2' if k < 3 else 'A2', tt, .5, .9, g=.8)
        i += 1; tt += st * (1 + 1.7 * max(0, (k - 1.9) / 2.1) ** 1.6)
    line(m, 'solo', 'A4/2 A#4/2 D5/2 E5/1.9', 8.0, .5, .95, g=1.0); line(m, 'vc', 'F4/2 F4/2 A#3/2 C#4/1.9', 8.0, .5, .9, g=.8)
def b_stands(m):
    for k, c in enumerate(('D1 D2 A2 D3 F3 A3', 'C1 C2 A2 D3 F3 A3', 'A#0 A#1 F2 A#2 D3 F3', 'A0 A1 E2 A2 C#3 E3')):
        for x in c.split(): note(m, 'pno', x, 12.0 + k, 2.2, .95, g=.75)
        bd(m, 12.0 + k, .75, .7); note(m, 'cb', c.split()[1], 12.0 + k, .9, .9, .4, g=.8)
    line(m, 'vc', 'A3/1 D4/1.5 D4/.5 D4/1 F4/1 E4/1.5 D4/.5', 12.5, .6, .85, g=1.3); note(m, 'solo', 'D6', 12.2, 3.6, .15, .35, g=.3, att=.6)
def b_year26(m):
    line(m, 'solo', 'C4/1 F4/3 F4/1 F4/2 A4/2 G4/3 F4/1 G4/2 A4/2', 15.5, .62, .95, tr=12, g=1.35, att=.08); line(m, 'vc', 'C4/1 F4/3 F4/1 F4/2 A4/2 G4/3 F4/1 G4/2 A4/2', 15.5, .55, .9, tr=-12, g=.9, att=.08); line(m, 'pno', 'C4/1 F4/3 F4/1 F4/2 A4/2 G4/3 F4/1 G4/2 A4/2', 15.5, .7, .9, tr=12, g=.7)
    B4 = ['C#2 G#2 C#3 F3 G#3 C#4 F4 G#4', 'C#2 G#2 F3 A#3 D4 F4 A#4 D5', 'A1 F2 C3 F3 A3 C4 F4 A4', 'D2 A2 D3 F3 A3 D4 F4 A4', 'G1 D2 A#2 D3 G3 A#3 D4 G4', 'G1 D2 A#2 D3 G3 A#3 D4 F4', 'C2 G2 C3 E3 A#3 C4 E4 G4', 'C2 G2 C3 E3 A3 C4 E4 A4']
    arp(m, 'pno', B4, 16.0, .125, .5, .8, 8, g=.6); pad(m, [('cb', -1, .7), ('vla', 2, .4), ('vla', 3, .4), ('vln', 4, .3)], 'C#3+G#3+C#4+F4+G#4/3 A#2+F3+A#3+D4+F4/1 A2+F3+C4+F4+A4/2 D3+F3+A3+F4+A4/2 G2+D3+A#3+D4+G4/4 C3+G3+A#3+E4+G4/4', 16.0, .4, .85, att=.25); swell(m, 23.96, .3)
    for n in 'F1 F2 C3 F3 A3'.split(): note(m, 'pno', n, 24.0, 1.5, .85, g=.35)
def b_way_up(m):
    n = 'C2 G2 C3 E3 G3 A#3 C4 E4 G4 A#4 C5 E5 G5 A#5 C6 E6 G6 A#6 C7'.split(); tt = 37.5; i = 0
    while tt < 39.95: x = (tt - 37.5) / 2.5; j = min(len(n) - 1, int(x * 15) + (i % 4)); note(m, 'pno', n[j], tt, .5, .35 + .5 * x, g=.7); tt += .125 if x < .6 else .0833; i += 1
    line(m, 'vc', 'C3/1 E3/.5 G3/.5 A#3/1 C4/1 E4/1', 37.5, .5, .9, g=1.0); line(m, 'solo', '-/2 E4/.5 G4/.5 A#4/.5 C5/.5 E5/1', 37.5, .5, .95, tr=12, g=.9); note(m, 'cbT', 'C2', 38.0, 1.95, .2, .8, g=.6, att=.4); note(m, 'vlaT', 'A#4', 38.5, 1.45, .2, .8, g=.4, att=.4); swell(m, 39.97, .35)
def b_year27(m):
    up = 'F4 A4 C5 F5 A5 C6 F6 A6 F6 C6 A5 F5'.split(); up2 = 'F4 A#4 D5 F5 A#5 D6 F6 A#6 F6 D6 A#5 F5'.split()
    for i in range(12): note(m, 'harp', up[i], 40.0 + i * .125, .9, .75, g=.8); note(m, 'harp', up2[i], 41.5 + i * .125, .9, .75, g=.8); note(m, 'glock', up[(i + 3) % 12], 40.0 + i * .125, .5, .35, g=.16, tight=True); note(m, 'glock', up2[(i + 3) % 12], 41.5 + i * .125, .5, .35, g=.16, tight=True)
    line(m, 'glock', 'F6/1.5 F6/.5 F6/1 A6/1 G6/1.5 F6/.5', 40.0, .6, g=.5, wet=.9); line(m, 'solo', 'F5/1.5 F5/.5 F5/1 A5/1 G5/1.5 F5/.5', 40.0, .45, g=.8); note(m, 'vc', 'F3', 40.0, 1.5, .5, g=.6); note(m, 'vc', 'F3', 41.5, 1.5, .5, g=.6); note(m, 'vla', 'C5', 40.0, 1.5, .35, g=.3, att=.3); note(m, 'vla', 'A#4', 41.5, 1.5, .35, g=.3, att=.3); [note(m, 'pno', x, 40.0, 2, .5, g=.6) for x in ('F2', 'C3')]
def b_fits(m):
    for n in 'F1 F2 C3 F3 A3 C4 F4'.split(): note(m, 'pno', n, 43.0, 1.2, .7, g=.6)
    note(m, 'vc', 'C4', 43.0, 1.0, .6, g=.7)
    for k, (b, c, h) in enumerate((('F1', 'F2 C3 F3 A3 C4 F4', 'C5'), ('G1', 'G2 D3 G3 A#3 D4 G4', 'D5'), ('A1', 'A2 E3 A3 C4 E4 A4', 'E5'), ('A#1', 'A#2 F3 A#3 D4 F4 A#4', 'F5'))):
        t = 44.0 + k; v = .7 + .08 * k; bd(m, t, .5 + .1 * k, .85); [note(m, 'pno', x, t, 1.4, v, g=.6) for x in [b] + c.split()]; L = c.split()
        for q in range(6): note(m, 'pno', midi(L[q % 6]) + 12, t + q / 6, .4, v * .8, g=.45)
        note(m, 'cb', midi(b) + 12, t, .95, v, g=.7); note(m, 'vc', midi(L[3]), t, .95, v, g=.9); note(m, 'solo', midi(h) + 12, t, .95, v, g=.9); note(m, 'vla', L[4], t, .95, v * .8, g=.5)
    swell(m, 47.97, .3)
def b_turns(m):
    bd(m, 48.0, .9, .7); pats = ['C3 G3 C4 E4 G4 A#4 G4 E4', 'C3 A3 C4 F4 A4 C5 A4 F4', 'C3 A#3 D4 F4 A#4 D5 A#4 F4', 'C3 C4 E4 G4 C5 E5 C5 G4', 'C3 C4 F4 A4 C5 F5 C5 A4', 'C3 D4 G4 A#4 D5 G5 D5 A#4', 'C3 F4 A4 C5 F5 A5 F5 C5', 'C3 G4 A#4 D5 G5 A#5 G5 D5']; arp(m, 'pno', pats, 48.0, .0625, .6, .95, 8, g=.7, tight=True)
    for c in range(8): v = .7 + .035 * c; note(m, 'vcP', 'C2', 48 + c * .5, .4, .95, g=.9); note(m, 'cb', 'C2', 48 + c * .5, .46, v, g=.7); bd(m, 48 + c * .5, .35 + .05 * c, 1.0); [note(m, 'vcS', x, 48 + c * .5 + q * .125, .1, v, g=.5) for q, x in enumerate(('C3', 'C3', 'C3', 'C3'))]
    line(m, 'solo', 'C5/1 F5/1 G5/1 A5/1 A#5/1 C6/1 D6/2', 48.0, .7, 1.0, g=1.1); line(m, 'vc', 'E3/1 F3/1 A#3/1 C4/1 C4/1 D4/1 F4/1 G4/1', 48.0, .7, 1.0, g=1.0); line(m, 'vla', 'G4/1 A4/1 A#4/1 C5/1 C5/1 D5/1 F5/1 G5/1', 49.0 - 1, .5, .95, g=.5); swell(m, 51.94, .4)
def b_midnight(m):
    note(m, 'pno', 'C5', 55.5, .6, .6, g=.9, wet=.6); note(m, 'solo', 'C5', 55.5, .5, .5, .8, g=.8, att=.06, rel=.06); T = 'F4/1.5 F4/.5 F4/1 A4/1 G4/1.5 F4/.5 G4/1 A4/1.2'
    for i, tr, g in (('solo', 24, 1.1), ('solo', 12, 1.0), ('vln', 24, .55), ('vln', 12, .7), ('vc', 0, .9), ('hn', 0, .75), ('vla', 12, .5), ('fl', 24, .35)): line(m, i, T, 56.0, .95, 1.0, tr=tr, g=g, att=.035, hold=.98)
    pno8(m, T, 56.0, .95, .75, tr=0) if False else [line(m, 'pno', T, 56.0, .95, tr=x, g=.7) for x in (0, 12, 24)]
    arp(m, 'pno', ['F1 C2 F2 A2 C3 F3 A3 C4', 'F1 C2 F2 A2 C3 F3 A3 C4', 'F1 C2 F2 A2 C3 F3 A3 C4', 'D2 A2 D3 F3 A3 D4 F3 A3', 'C2 G2 C3 E3 G3 A#3 C4 E4', 'C2 G2 C3 E3 G3 A#3 C4 E4', 'C2 G2 C3 E3 G3 A#3 C4 E4', 'C2 G2 C3 E3 A3 C4 E4 G4'], 56.0, .0625, .75, .9, 8, g=.5); pad(m, [('cb', -1, 1.0), ('vc', 0, .6), ('vla', 3, .5), ('hn', 2, .45), ('hn', 3, .45)], 'F2+C3+F3+A3+C4/3 D2+D3+F3+A3+D4/1 C3+G3+C4+E4+A#4/4.2', 56.0, .85, 1.0)
    for t, g in ((56.0, 1.0), (57.0, .6), (58.0, .9), (59.0, .6)): bd(m, t, g, .75); cym(m, t, .24 * g)
    for i, x in enumerate('F5 C6 A5 C6 F6 C6 A5 F5 E5 C6 G5 C6 E6 C6 A#5 G5'.split()): note(m, 'glock', midi(x) + 12, 56 + i * .25, .4, .75, g=.42, tight=True); note(m, 'harp', x, 56 + i * .25, .5, .85, g=.6)
    for t, n in ((56.0, 'F5'), (57.0, 'C5'), (58.0, 'C5'), (59.0, 'F5')): note(m, 'bell', n, t, 3, .9, g=.45, tight=True, wet=.9)

# ------------------------------------------------------------------ C: the machine plays: anvils, brake drums, marimba, low brass
AN = 'Anvil_Hit1_v3_Sum_rr1.wav'
def anv(m, t, g=.4, r=1.0, p=.2, wet=.7): hit(m, P_ + ANV, t, g, r, p=p, wet=wet, length=1.6)
def brk(m, t, g=.3, r=1.0, p=-.2, wet=.6, v=3): hit(m, P_ + f'BrakeDrum1_Hammer_v{v}_Sum.wav', t, g, r, p=p, wet=wet, length=1.4)
ANV = next((f for f in (sorted(os.listdir(LIB + P_)) if os.path.isdir(LIB + P_) else []) if f.startswith('Anvil_Hit1_v3')), '')
def groove(m, t0, beats, v, notes, low=None, brake=True):
    """sixteenths on wood and strings with metal accents. notes: one 4-note group per half beat, repeated"""
    for i in range(int(beats * 4)):
        t = t0 + i * .125; g = notes[(i // 4) % len(notes)].split(); a = v + (.12 if i % 4 == 0 else 0); note(m, 'mar', g[i % 4], t, .4, a, g=.7, tight=True); note(m, 'mar', midi(g[(i + 2) % 4]) - 12, t, .4, a * .9, g=.5, tight=True); note(m, 'vcS', midi(g[i % 4]) - 12, t, .1, a, g=.5, tight=True)
        if brake and i % 8 in (0, 3, 6): brk(m, t, .22 * v, .9 if i % 8 else .7)
        if brake and i % 8 == 4: anv(m, t, .26 * v, .8)
def c_still(m):
    line(m, 'mar', 'C5/1 F5/1.5 F5/.5 F5/1', 2.0, .5, g=.7, wet=.95); note(m, 'hn', 'F4', 1.6, 2.4, .1, .22, g=.3, att=1.0); note(m, 'vlnT', 'C6', 1.4, 2.6, .08, .2, g=.2, att=1.0)
def c_fall(m):
    tt = 4.0; k = 0
    while tt < 7.97: x = (tt - 4) / 4; brk(m, tt, .10 + .35 * x, .6 + .2 * (k % 2)); bd(m, tt, .3 + .5 * x, .8); note(m, 'mar', ('D3', 'A3', 'D3', 'F3')[k % 4], tt, .4, .4 + .5 * x, g=.7); tt += .5 * (1 - .75 * x); k += 1
    for i, tx, g in (('tb', 'D3/2 C3/2 A#2/2 A2/2', .9), ('tu', 'D2/2 C2/2 A#1/2 A1/2', .8), ('hn', 'A3/2 G3/2 F3/2 E3/2', .7), ('cb', 'D2/2 C2/2 A#1/2 A1/2', .8)): line(m, i, tx, 4.0, .3, .98, g=g)
    swell(m, 7.96, .45)
def c_well(m):
    bd(m, 8.0, 1.1, .7); anv(m, 8.0, .7, .5); gong(m, 'D2', 8.0, .5, 'gongHit_fff.wav', 4.3); [note(m, i, n, 8.0, .7, .98, .7, g=g) for i, n, g in (('tu', 'D2', .8), ('tb', 'D3', .7), ('tb', 'A3', .6), ('hn', 'D4', .8), ('hn', 'F4', .7))]; tt = 8.0; i = 0; G = ['D4 A4 D5 A4', 'D4 F4 A4 F4', 'D4 A#4 D5 A#4', 'E4 G4 A#4 G4']
    while tt < 11.88:
        k = tt - 8; g = G[int(k) % 4].split(); a = .75 + (.12 if i % 4 == 0 else 0); note(m, 'mar', g[i % 4], tt, .4, a, g=.8, tight=True); note(m, 'mar', midi(g[(i + 2) % 4]) - 12, tt, .4, a, g=.6, tight=True); note(m, 'vcS', midi(g[i % 4]) - 12, tt, .1, a, g=.6, tight=True)
        if i % 8 in (0, 3, 6): brk(m, tt, .34, .9 if i % 8 else .65)
        if i % 8 == 4: anv(m, tt, .34, .8)
        if i % 4 == 0: bd(m, tt, .5, .9)
        i += 1; tt += .125 * (1 + 1.9 * max(0, (k - 1.9) / 2.1) ** 1.6)
    line(m, 'tb', '-/2 D3/1 F3/1 G3/2 A3/1.8', 8.0, .7, .95, g=.9); line(m, 'hn', '-/2 A3/1 C4/1 D4/2 E4/1.8', 8.0, .7, .95, g=.8); line(m, 'cb', 'D2/4 G1/2 A1/1.8', 8.0, .8, g=.9)
def c_stands(m):
    for k, (b, c) in enumerate((('D2', 'D3 A3 D4 F4'), ('C2', 'C3 A3 D4 F4'), ('A#1', 'A#2 F3 A#3 D4'), ('A1', 'A2 E3 A3 C#4'))):
        t = 12.0 + k; bd(m, t, 1.0, .7); anv(m, t, .75, .45); brk(m, t, .5, .4); timp(m, midi(b) + 12, t, .95, .6); note(m, 'tu', b, t, .6, .98, .7, g=.9); note(m, 'cb', b, t, .8, .95, .5, g=.9); [note(m, 'tb', x, t, .35, .98, .8, g=.6) for x in c.split()[:2]]; [note(m, 'hn', x, t, .35, .95, .8, g=.6) for x in c.split()[2:]]
    line(m, 'tb', 'A2/1 D3/1.5 D3/.5 D3/1 F3/1 E3/1.5 D3/.5', 12.5, .6, .9, g=1.0); line(m, 'mar', 'A4/1 D5/1.5 D5/.5 D5/1 F5/1 E5/1.5 D5/.5', 12.5, .7, g=.7, wet=.9); swell(m, 15.98, .5, 'Median')
def c_year26(m):
    for i, tr, g in (('hn', 0, 1.0), ('hn', 12, .5), ('tb', -12, .8), ('tp', 12, .5), ('mar', 12, .5)): line(m, i, 'C4/1 F4/3 F4/1 F4/2 A4/2 G4/3 F4/1 G4/2 A4/2', 15.5, .68, .98, tr=tr, g=g, hold=.98, **({} if i == 'mar' else dict(att=.06)))
    pad(m, [('tu', -1, .8), ('cb', -1, .8), ('tb', 1, .5), ('hn', 2, .4), ('vla', 3, .4), ('vln', 4, .35)], 'C#3+G#3+C#4+F4+F5/3 A#2+F3+D4+F4+D5/1 A2+F3+C4+F4+C5/2 D3+A3+D4+F4+A4/2 G2+D3+A#3+D4+G4/4 C3+G3+A#3+E4+G4/4', 16.0, .6, .95, att=.12)
    groove(m, 16.0, 16, .62, ['A#3 F4 D4 F4', 'A#3 F4 D4 F4', 'A3 F4 C4 F4', 'D4 A4 F4 A4', 'G3 D4 A#3 D4', 'G3 D4 A#3 D4', 'C4 G4 E4 G4', 'C4 A#4 E4 G4']) if False else [note(m, 'mar', g.split()[q % 4], 16 + c + q * .25, .4, .55 + .03 * c, g=.6, tight=True) for c, g in enumerate(['C#4 G#4 F4 G#4', 'C#4 A#4 F4 A#4', 'A3 F4 C4 F4', 'D4 A4 F4 A4', 'G3 D4 A#3 D4', 'G3 D4 A#3 D4', 'C4 G4 E4 G4', 'C4 A#4 E4 G4']) for q in range(4)]
    bd(m, 16.0, 1.0, .7); gong(m, 'C#2', 16.0, .5); [(bd(m, 16 + k, .5, .8), brk(m, 16 + k, .2 + .02 * k, .5)) for k in range(1, 8)]; [timp(m, 48, 22.0 + i * .125, .3 + .045 * i, .55) for i in range(16)]; swell(m, 23.97, .5); bd(m, 24.0, 1.0, .7); anv(m, 24.0, .6, .4)
def c_way_up(m):
    n = [48, 52, 55, 58, 60, 64, 67, 70, 72, 76, 79, 82, 84]
    for i in range(28): t = 37.5 + i * .0893; x = i / 28; j = min(12, int(x * 10) + i % 3); note(m, 'mar', n[j], t, .4, .45 + .45 * x, g=.8, tight=True); note(m, 'vcS', n[j] - 12, t, .1, .4 + .5 * x, g=.5, tight=True); (brk(m, t, .12 + .3 * x, .7) if i % 3 == 0 else None)
    line(m, 'tb', 'C3/1 E3/1 G3/1 A#3/1 C4/1', 37.5, .45, .95, g=.8); line(m, 'hn', '-/1 C4/1 E4/1 G4/1 A#4/1', 37.5, .45, .95, g=.8); line(m, 'tp', '-/3 E4/.5 G4/.5 A#4/.5 C5/.5', 37.5, .6, .95, g=.6); note(m, 'tu', 'C2', 37.5, 2.45, .4, .9, g=.7); [timp(m, 48, 38.75 + i * .0625, .2 + .035 * i, .5) for i in range(20)]; swell(m, 39.97, .5)
def c_year27(m):
    a, b = 'F4 A4 C5 F5'.split(), 'F4 A#4 D5 F5'.split()
    for i in range(24): x = a if i < 12 else b; note(m, 'mar', midi(x[i % 4]) + (12 if i % 8 > 3 else 0), 40.0 + i * .125, .4, .5, g=.6, tight=True); note(m, 'glock', midi(x[(i + 1) % 4]) + 12, 40.0 + i * .125, .4, .45, g=.24, tight=True)
    line(m, 'glock', 'F6/1.5 F6/.5 F6/1 A6/1 G6/1.5 F6/.5', 40.0, .8, g=.5, wet=.9); line(m, 'hn', 'F4/1.5 F4/.5 F4/1 A4/1 G4/1.5 F4/.5', 40.0, .5, g=.6); [anv(m, 40 + k, .10, 1.6, p=.5) for k in (0, 1, 2)]; note(m, 'cb', 'F2', 40, 3, .5, .4, g=.6); [note(m, 'vlnT', x, 40.0, 1.5, .4, g=.3) for x in ('A5', 'C6')]; [note(m, 'vlnT', x, 41.5, 1.5, .4, g=.3) for x in ('A#5', 'D6')]
def c_fits(m):
    bd(m, 43.0, .7, .8); brk(m, 43.0, .4, .5); [note(m, i, n, 43.0, .9, .7, .5, g=g) for i, n, g in (('tu', 'F2', .7), ('tb', 'C3', .6), ('hn', 'A3', .6), ('hn', 'F4', .6))]
    for k, (b, c, h) in enumerate((('F2', 'F3 C4 F4 A4', 'C5'), ('G2', 'G3 D4 G4 A#4', 'D5'), ('A2', 'A3 E4 A4 C5', 'E5'), ('A#2', 'A#3 F4 A#4 D5', 'F5'))):
        t = 44.0 + k; v = .75 + .07 * k; L = c.split(); bd(m, t, .8, .8); anv(m, t, .4 + .08 * k, .55); brk(m, t + .5, .3, .8); timp(m, midi(b), t, .85, .5); note(m, 'tu', b, t, .85, v, g=.8); note(m, 'cb', b, t, .9, v, g=.7); [note(m, 'tb' if i < 2 else 'hn', x, t, .85, v, g=.65) for i, x in enumerate(L)]; note(m, 'tp', h, t, .85, v, g=.6)
        for q in range(8): note(m, 'mar', L[q % 4], t + q * .125, .4, v, g=.7, tight=True); note(m, 'vcS', midi(L[q % 4]) - 12, t + q * .125, .1, v, g=.5, tight=True)
    swell(m, 47.97, .5)
def c_turns(m):
    bd(m, 48.0, 1.1, .7); anv(m, 48.0, .7, .5); cym(m, 48.0, .35); groove(m, 48.0, 8, .85, ['C4 E4 G4 A#4', 'C4 F4 A4 C5', 'D4 F4 A#4 D5', 'E4 G4 C5 E5', 'F4 A4 C5 F5', 'G4 A#4 D5 G5', 'A4 C5 F5 A5', 'A#4 D5 G5 A#5'])
    for c, (a, b, h) in enumerate((('C3', 'G3', 'E4'), ('C3', 'A3', 'F4'), ('D3', 'A#3', 'F4'), ('E3', 'C4', 'G4'), ('F3', 'C4', 'A4'), ('G3', 'D4', 'A#4'), ('A3', 'F4', 'C5'), ('A#3', 'G4', 'D5'))): t = 48 + c * .5; v = .8 + .025 * c; note(m, 'tb', a, t, .42, v, g=.7); note(m, 'hn', b, t, .44, v, g=.7); note(m, 'tp', h, t, .44, v, g=.55); note(m, 'tu', 'C2', t, .42, v, g=.7); bd(m, t, .7, .9); timp(m, 48, t + .25, .7, .5); anv(m, t + .25, .2 + .03 * c, .8)
    swell(m, 51.94, .55)
def c_midnight(m):
    note(m, 'hn', 'C4', 55.5, .5, .55, .8, g=1.0, att=.06, rel=.06, wet=.6); note(m, 'glock', 'C6', 55.5, .5, .6, g=.3, tight=True); T = 'F4/1.5 F4/.5 F4/1 A4/1 G4/1.5 F4/.5 G4/1 A4/1.2'
    for i, tr, g in (('tp', 12, .8), ('tp', 0, .5), ('hn', 0, .9), ('hn', 12, .5), ('tb', 0, .7), ('vln', 24, .55), ('vln', 12, .55), ('pic', 24, .28)): line(m, i, T, 56.0, .96, 1.0, tr=tr, g=g, att=.03, hold=.97)
    pad(m, [('tu', -1, 1.0), ('cb', -1, .9), ('tb', 1, .6), ('tb', 2, .6), ('hn', 3, .5), ('vla', 4, .5)], 'F2+C3+F3+A3+C4/3 D2+D3+F3+A3+D4/1 C3+G3+C4+E4+A#4/4.2', 56.0, .95, 1.0)
    for i in range(32): c = i // 8; g = ('F4 A4 C5 F5', 'F4 A4 C5 F5', 'E4 G4 A#4 C5', 'E4 G4 A#4 C5')[c].split(); note(m, 'mar', midi(g[i % 4]) + 12 * (i % 8 > 3), 56 + i * .125, .4, .85, g=.6, tight=True); note(m, 'glock', midi(g[(i + 2) % 4]) + 24, 56 + i * .125, .3, .6, g=.22, tight=True)
    for i in range(8): t = 56 + i * .5; bd(m, t, 1.0 if i % 4 == 0 else .6, .75); timp(m, (41, 41, 48, 41, 48, 43, 48, 48)[i], t, .85, .6); anv(m, t + .25, .22, .9); (cym(m, t, .4) if i % 2 == 0 else None); (anv(m, t, .4, .55) if i % 4 == 0 else None)
    for t, n in ((56.0, 'F5'), (56.5, 'C5'), (57.0, 'G4'), (57.5, 'C5'), (58.0, 'C5'), (58.5, 'G4'), (59.0, 'F5'), (59.5, 'C5')): note(m, 'bell', n, t, 3, .95, g=.65, tight=True, wet=.9)

# ------------------------------------------------------------------ putting a score together: every section plays in its own process
SECTIONS = {k: [globals()[f'{k.lower()}_{x}'] if x != 'back' else back_in_time for x in 'still fall well stands year26 back way_up year27 fits turns midnight'.split()] for k in 'ABC'}
NAMES = 'still fall well stands year26 back way_up year27 fits turns midnight'.split()
#          loudness of the notes in each section, then of its hits. The film must get quieter and louder in the right places, and midnight must be the biggest
NOTES = dict(A=[1.7, 1.25, .85, 1.15, 1.75, .50, 1.0, 1.0, 1.15, 1.2, 1.4], B=[1.8, 1.6, 1.7, 1.1, 2.4, .50, 1.35, 1.05, 1.45, 1.45, 1.5], C=[1.7, 1.0, .85, 1.05, 1.4, .50, .9, 1.0, 1.05, 1.05, 1.35])
HITS = [1.0, .9, .7, .8, .75, .5, .9, .9, .9, .9, 1.0]
KEY = [-3, 0, 0, 0, -3, -3, -3, -3, -3, -3, -3]      # everything hopeful is written in F and played in D, so the dark machine (D minor) and the tune (D major) share one home
def play(job):
    import orch
    k, i = job; orch._R = np.random.default_rng(1000 + i); orch.GN = NOTES[k][i]; orch.GH = HITS[i]; orch.TR = KEY[i]; m = Mix(62); SECTIONS[k][i](m); a = np.abs(m.dry).max(1) + np.abs(m.wet).max(1); q = np.flatnonzero(a > 1e-6); q = (int(q[0]), int(q[-1]) + 1) if len(q) else (0, 1); return q[0], m.dry[q[0]:q[1]], m.wet[q[0]:q[1]]
def extra(k):
    import orch
    total = 60 * SR; orch.TR = -3; orch.GN = orch.GH = 1.0
    return decades(total, hall(1.0, seed=9)) if k == 'dec' else wound_down(above(k), hall(2.2), total) * dict(A=2.3, B=3.4, C=2.3)[k]
def score(k, wet=.85):
    from multiprocessing import Pool
    total = 60 * SR; m = Mix(62)
    with Pool(12) as P:
        e = P.map_async(extra, ['dec', k], 1); dec = None
        for a, d, w in P.imap_unordered(play, [(k, i) for i in range(len(SECTIONS[k]))]): m.dry[a:a + len(d)] += d; m.wet[a:a + len(w)] += w
        dec, ab = e.get()
    return finish(m, hall(2.2), wet)[:total] + ab + dec * 1.6
