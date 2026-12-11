"""Afterglow — an original 18-bar score for Vespera. Run with Python, NumPy and SciPy."""
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io.wavfile import write

SR = 48000
BEAT = 60 / 80
SECONDS = 54
TAU = 2 * np.pi
N = SECONDS * SR
rng = np.random.default_rng(7441)
out = Path(__file__).resolve().parents[1] / 'out'
out.mkdir(exist_ok=True)


def timebase(duration):
    return np.arange(round(duration * SR)) / SR


def filt(x, freq, mode='lowpass', order=2):
    sos = signal.butter(order, freq, fs=SR, btype=mode, output='sos')
    return signal.sosfilt(sos, x, axis=0)


def buffer():
    return np.zeros((N, 2), dtype=np.float32)


def put(track, start, wave, level=1., pan=0.):
    i = round(SR * start)
    if i < 0:
        wave = wave[-i:]
        i = 0
    end = min(N, i + len(wave))
    if end <= i:
        return
    angle = (pan+1.) * np.pi / 4
    gain = np.array([np.cos(angle), np.sin(angle)]) * level
    samples = wave[:end-i]
    track[i:end] += (samples[:, None] if samples.ndim == 1 else samples) * gain


def hz(note):
    return 440 * 2 ** ((note-69) / 12)


def envelope(t, attack, hold, release):
    return (1-np.exp(-t/attack))*np.exp(-np.maximum(t-hold, 0)/release)


def phase(note, t, depth=.0016):
    pitch = hz(note)
    wobble = rng.random()*TAU
    return TAU*pitch*(t + depth/TAU*(np.sin(TAU*.51*t+wobble)/.51
                        + .29*np.sin(TAU*3.92*t+wobble)/3.92)) + .15


pad, keys, plucks, bass, drums, air = [buffer() for _ in range(6)]
kick_times = []


def cloud(note, hold):
    t = timebase(hold+3.8)
    env = envelope(t, .47, hold, .68)
    # Two pairs of detuned oscillators with slowly opening harmonics.
    out = np.empty((len(t), 2))
    for side in range(2):
        p = phase(note, t, .0019)
        a = p*(.9967 if side else 1.0025)+rng.uniform(-2, 2)
        b = p*(1.001 if side else .9982)+rng.uniform(-2, 2)
        glow = .4+.6*np.sin(t*1.12+.27*note)**2
        out[:, side] = env*(np.sin(a)+.69*np.sin(b)+glow*(
            .26*np.sin(2*a)+.154*np.sin(3*b)+.062*np.sin(4*a)+.036*np.sin(5*b)))
    return out


def electric(note, hold):
    t = timebase(hold+1.45)
    p = phase(note+rng.uniform(-.027,.027), t, .0028)
    tine = 1.34*np.exp(-t/.161)+.15*np.exp(-t/.93)
    core = np.sin(p + tine*np.sin(2.005*p+.11))
    core += .22*np.sin(p*.998-.36) + .18*np.sin(2.007*p-.5)*np.exp(-t/.39)
    core += .068*np.sin(p*5.021)*np.exp(-t/.105)
    env = envelope(t,.007,hold,.21)*(.54*np.exp(-t/1.15)+.46*np.exp(-t/3.82))
    return filt(core*env,3400)


def chime(note, hold):
    t = timebase(hold+2.75)
    p = phase(note,t,.0023)
    # A soft pitch scoop and vibrating, slightly inharmonic partials.
    p -= .55*(1-np.exp(-35*t))
    p += .22*np.sin(TAU*4.5*t)*np.minimum(1,t*1.53)
    tone = np.sin(p+.68*np.exp(-8*t)*np.sin(1.002*p))+.34*np.sin(p*1.003)
    tone += .127*np.sin(p*2.009)*np.exp(-t/.37)+.087*np.sin(p*3.015)*np.exp(-t/.148)
    env = envelope(t,.015,hold,.41)*(.39*np.exp(-t/.21)+.61*np.exp(-t/1.61))
    return tone*env


def low(note, length):
    t = timebase(length+.205)
    p = hz(note)*TAU*(t+.00175*(1-np.exp(-35*t)))
    tone = 1.12*np.sin(p) + .36*np.sin(2*p-.2) + .163*np.sin(3*p)*np.exp(-2.6*t)
    return np.tanh(tone)*envelope(t,.018,max(.04,length-.058),.048)*np.exp(-.46*t)


def kick():
    t = timebase(.55)
    p = TAU*(48*t+99*.024*(1-np.exp(-t/.024))+131*.003*(1-np.exp(-t/.003)))
    soft = np.sin(p)+.189*np.sin(2*p-.28)
    hit = filt(rng.normal(size=len(t)),2100)*np.exp(-t/.009)
    return np.tanh(1.46*soft+.73*hit)*(1-np.exp(-t/.0012))*np.exp(-t/.118)


def snare():
    t = timebase(.39)
    n = rng.normal(size=len(t))
    tone = np.sin(TAU*(171*t+.628*(1-np.exp(-t/.019))))*.51*np.exp(-t/.058)
    noise = filt(n,[480,5300],'bandpass')*np.exp(-t/.086)
    clap = sum(np.exp(-np.maximum(t-d,0)/.009)*(t>d) for d in [0,.008,.017,.026])
    crack = filt(n,[1090,3600],'bandpass')*clap
    return np.tanh((tone+noise*1.39+crack*.79)*1.14)*(1-np.exp(-t/.0016))


def shaker(opened=False):
    t = timebase(.44 if opened else .17)
    decay = .079 if opened else rng.uniform(.017,.028)
    n = filt(rng.normal(size=len(t)),[5600,11500],'bandpass')
    hit = (.066*np.sin(4783*TAU*t)+.077*np.sin(7249*TAU*t))*np.exp(-84*t)
    return (n+hit)*envelope(t,.0015,.002,decay)


# The lower voices move by step as the upper voices hold the common tones.
# Each line stores the bass, the keys voicing, and the felt-pad voicing.
chords = {
    'G':  (31,[47,54,57,62,66],[43,50,54,59,62,69]),
    'A':  (33,[49,52,59,61,66],[45,52,57,59,61,64]),
    'Bm': (35,[50,54,57,61,66],[47,54,57,62,64,69]),
    'D':  (38,[49,54,57,62,64],[45,50,54,57,61,64]),
    'Em': (40,[50,55,59,62,66],[43,47,52,55,62,66]),
    'Fs': (30,[49,52,57,61,64],[45,49,52,57,61,64]),
    'DF': (30,[50,54,57,61,64],[42,50,54,57,61,64]),
    'Gx': (31,[47,54,57,61,62],[43,50,54,59,61,66]),
    'As': (33,[50,52,55,59,64],[45,52,55,59,62,64]),
}
song = ['G','As','Bm','G','D','A','Bm','Em','DF','Gx','Fs','Em','Bm','G','D','A','G','D']
for bar, name in enumerate(song):
    start = bar*4*BEAT
    root, voices, tones = chords[name]
    last = bar==17
    short = bar in (11,16)
    for j,note in enumerate(tones):
        vol = .026 if j<4 else .016
        put(pad,start+.018*j,cloud(note,1.94 if last else 1.42 if short else 2.87),
            vol,rng.uniform(-.57,.57))
    for j,note in enumerate(voices):
        put(keys,start+.014*j+rng.uniform(0,.013),electric(note,1.60 if last else 1.23 if short else 2.1),
            rng.uniform(.061,.084)*(1. if j<4 else .8),-.32+.113*j)
    if short:
        rv = chords['As' if bar==11 else 'A']
        for j,note in enumerate(rv[1]):
            put(keys,start+2*BEAT+.012*j,electric(note,1.08),.065,-.22+.12*j)
    elif bar not in (0,10,17):
        for j,note in enumerate(voices[1:4]):
            put(keys,start+BEAT*(2.57 if bar%2 else 2.33)+.017*j,electric(note,.34),.046,.23-.12*j)
    if bar in (0,1,10,17):
        put(bass,start+.038,low(root,1.95 if not last else 1.58),.174 if bar else .109)
    else:
        line = [(0,root,1.26),(1.59,root+7,.46),(2.04,root,.99),(3.58,root+12,.38)]
        if bar%2:
            line=[(0,root,1.68),(1.84,root+12,.4),(2.59,root+7,.71),(3.55,root,.39)]
        if short:
            line=[(0,root,1.84),(2,33,1.73)]
        for beat,n,dur in line:
            put(bass,start+(beat+.012)*BEAT,low(n,dur*BEAT),.231 if n==root else .166)

# An eight-bar question and answer with a lighter reprise at the observatory.
phrases = {
    0: [(1.59,74,.57),(2.52,76,.62),(3.54,78,1.14)],
    1: [(1.54,76,.69),(2.6,73,.43),(3.03,71,.67)],
    2: [(0.08,69,1.2),(1.58,66,.74),(2.55,69,.35),(3.05,73,.73)],
    3: [(0.06,74,1.69),(2.61,71,.53),(3.52,69,.33)],
    4: [(0.06,66,.92),(1.30,69,.32),(1.62,73,.59),(2.60,76,.96)],
    5: [(0.58,73,.64),(1.56,71,.35),(2.04,69,1.41)],
    6: [(0.61,73,.46),(1.07,74,.63),(2.05,78,1.22),(3.62,76,.31)],
    7: [(0.08,74,1.36),(1.61,71,.58),(2.58,67,1.08)],
    8: [(0.56,69,.63),(1.57,73,.39),(2.02,76,1.28)],
    9: [(0.08,74,1.32),(2.34,73,.42),(2.68,71,1.1)],
    10:[(.56,69,1.56),(2.58,64,.92)],
    11:[(.58,67,.42),(1.03,71,.66),(2.61,76,.46),(3.58,73,.39)],
    12:[(.08,74,1.1),(1.59,73,.33),(2.05,69,.94),(3.6,71,.36)],
    13:[(.11,74,.62),(.62,76,.73),(1.57,78,1.23),(3.31,81,.52)],
    14:[(.10,78,1.44),(1.58,76,.56),(2.62,73,.34),(3.07,69,.78)],
    15:[(.56,71,.71),(1.59,73,.48),(2.07,76,.87),(3.62,73,.34)],
    16:[(.05,71,1.14),(1.56,69,.54),(2.53,64,.65),(3.57,69,.34)],
    17:[(.06,66,1.78),(.60,74,1.32)],
}
for bar, notes in phrases.items():
    for beat,n,dur in notes:
        level = (.102 if dur>.8 else .079)*rng.uniform(.92,1.08)
        if bar in (0,1,10,11): level*=.77
        put(plucks,(bar*4+beat)*BEAT+rng.uniform(-.012,.012),chime(n,dur*BEAT),level,randpan:=rng.uniform(-.20,.20))
        if dur>1.15:
            put(plucks,(bar*4+beat)*BEAT+.072,chime(n-12,dur*BEAT*.88),level*.39,-randpan)

for bar in range(1,17):
    start=bar*4*BEAT
    weight=.68 if bar in (1,11,16) else 1.
    if bar not in (1,10,11):
        pattern=[(0,1.),(1.58,.69),(2.53,.84)] if bar%2==0 else [(0,1.),(1.81,.53),(2.05,.84),(3.58,.59)]
        if bar==16:pattern=[(0,.84),(2,.59)]
        for beat,amp in pattern:
            sec=start+beat*BEAT+rng.uniform(-.005,.004)
            put(drums,sec,kick(),.50*amp*weight)
            kick_times.append((sec,amp))
    if bar!=10:
        for beat in (1,3):
            if (bar in (1,11) and beat==1) or (bar==16 and beat==3):continue
            put(drums,start+beat*BEAT+rng.uniform(.018,.036),snare(),.153*weight*(.93 if beat==3 else 1.),.07)
        if bar in (3,5,9,13,15):
            put(drums,start+2.81*BEAT,snare(),.042,-.16)
    for i in range(8):
        if bar in (1,10,11) and i%2==0:continue
        if bar==16 and i>4:continue
        t=start+BEAT*(i*.5+.07*(i%2))+rng.uniform(-.013,.01)
        open_hat=(i==7 and bar%2==1)
        put(drums,t,shaker(open_hat),(.049 if i%2 else .073)*weight,rng.uniform(-.42,.08))
        if i in (3,6) and bar not in (1,10,11,16):
            put(drums,t+.173,shaker(),.027,.34)
    if bar in (3,7,11,15):
        for i in range(3):
            t=timebase(.17)
            click=np.sin(TAU*(811-76*i)*t)*np.exp(-t/.016)+.13*rng.normal(size=len(t))*np.exp(-t/.025)
            put(drums,start+BEAT*(3.18+i*.255),click,.041,.44)

# Diffuse swells fill the openings in the beat.
for when in (5.99,17.98,29.98,35.98,47.98):
    t=timebase(3.48)
    noise=filt(rng.normal(size=len(t)),[810,4800],'bandpass')
    env=np.exp(-np.abs(t-2.53)*np.where(t<2.53,1.6,4.5))
    put(air,when-2.53,noise*env,.041,randpan:=rng.uniform(-.36,.36))
    put(air,when-2.52,noise*env,.027,-randpan)

# A quiet bed of tape, band-limited dust, and short pitch-shifted stereo echoes.
t=timebase(SECONDS)
for side in (0,1):
    air[:,side]+=filt(rng.normal(size=N),[180,7450],'bandpass')*.00283
for i in range(620):
    sec=rng.uniform(.05,SECONDS-.2)
    d=timebase(.023)
    tick=filt(rng.normal(size=len(d)),rng.uniform(1800,7600))*np.exp(-d/rng.uniform(.0007,.004))
    put(air,sec,tick,rng.uniform(.002,.021),rng.uniform(-1,1))

echo=buffer()
source=filt(plucks+.26*keys,[389,3140],'bandpass')
for i,dt in enumerate([.5625,1.125,1.6875,2.25]):
    pos=round(dt*SR)
    side=i%2
    echo[pos:,side]+=source[:-pos,1-side]*.41*(.58**i)
    echo[pos:,1-side]+=source[:-pos,side]*.119*(.58**i)

def space(send):
    wet=buffer()
    rt=timebase(3.5)
    for side in (0,1):
        impulse=rng.normal(size=len(rt))*np.exp(-rt/1.02)*np.minimum(rt/.072,1.)
        impulse=filt(impulse,[290,4200],'bandpass')
        impulse[:round(.024*SR)]=0
        impulse/=np.linalg.norm(impulse)
        indirect=signal.oaconvolve(send[:,side],impulse)[:N]
        wet[:,side]=indirect
    return wet

melody=filt(plucks+echo,4390)
room=space(keys*.085+pad*.075+melody*.166+drums*.028)
swell=np.ones(N)
for at,a in kick_times:
    i=round(at*SR)
    d=timebase(.38)
    swell[i:i+len(d)]-=.23*a*np.exp(-d/.098)
tonal=(pad+keys+melody+room)*swell[:,None]
mix=tonal+bass*swell[:,None]+air+filt(drums,10850)
mix=filt(mix,26,'highpass')
mix=np.tanh(mix*1.66)
fade=np.sin(.5*np.pi*np.clip(t/.63,0,1))*np.sin(.5*np.pi*np.clip((SECONDS-t)/1.76,0,1))**1.6
mix*=fade[:,None]
mix*=.81/np.max(np.abs(mix))
write(out/'afterglow.wav',SR,np.int16(np.round(32767*mix)))
