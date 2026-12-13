# Individual notes from Versilian Studios Chamber Orchestra 2 Community Edition.
# CC0 1.0, recorded by Sam Gossner and Simon Dalzell, edited by Elan Hickler.
# https://versilian-studios.com/vsco-community/
# This supplies the instrumental timbres only. All notes are composed in performance.py.
import numpy as np, soundfile as sf
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
import concurrent.futures
CACHE=Path(__file__).resolve().parent/'samples'
CACHE.mkdir(exist_ok=True)
REV='440300901dfe9275fd84e0b7763af1f8443ae62e'
ORIGIN=f'https://raw.githubusercontent.com/sgossner/VSCO-2-CE/{REV}/Strings/'
BANK={
   'harp':('Harp/KSHarp_{}_mf.wav','D2 F2 A2 C3 E3 G3 B3 D4 F4 A4 C5 E5 G5'),
   'vc':('Cello Section/susvib/susvib_{}_v1_1.wav','C1 E1 G1 B1 D2 F2 A2'),
   'va':('Viola Section/susvib/ViolaEns_susvib_{}_v1_1.wav','C2 E2 G2 B2 D3 F3 A3'),
   'vn':('Violin Section/susVib/VlnEns_susVib_{}_v1.wav','A2 D3 F#3 A3 C4 E4'),
}
def fetch_sample(pair):
    group,note=pair
    ident=BANK[group][0].format(note)
    dest=CACHE/Path(ident).name
    if dest.is_file() and dest.stat().st_size>5000:return
    for attempt in range(3):
        try:
            data=urlopen(ORIGIN+quote(ident),timeout=25).read()
            if not data.startswith(b'RIFF'):raise ValueError('Expected a WAVE file')
            dest.write_bytes(data)
            return
        except Exception:
            if attempt==2:raise
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as workers:
    list(workers.map(fetch_sample,[(g,n) for g,b in BANK.items() for n in b[1].split()]))


from performance import *
import sys, json
from functools import lru_cache
from fractions import Fraction
from scipy.signal import fftconvolve, butter, sosfilt, sosfiltfilt, resample_poly
import pyloudnorm as pyln
rate=48000
samples=N*rate//FPS
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path('film')
out.mkdir(exist_ok=True)
tape=np.zeros((samples,2))
hall=np.zeros_like(tape)
rng=np.random.default_rng(1267)
def timeline(d):return np.arange(int(d*rate))/rate
def hertz(n):return 440.*2**((n-69)/12)
def filt(x,hz,kind='lowpass'):
    return sosfilt(butter(2,hz,btype=kind,output='sos',fs=rate),x,axis=0)
def transient(t,a,d):
    return (1.-np.exp(-t/a))*np.exp(-t/d)
def mono_to_room(frame,x,pan,amount,ambience=.48):
    start=int(round(frame*rate/FPS))
    if start>=samples:return
    stop=min(start+len(x),samples)
    x=np.asarray(x[:stop-start])
    if x.ndim==1:x=x[:,None]
    matrix=np.sqrt(np.array([1-pan,1+pan]))
    tape[start:stop]+=x*amount*matrix
    hall[start:stop]+=x*amount*ambience*(.66*matrix+.34)
def tone_name(sample,group):
    # The harp and ensemble sessions use two different octave-numbering conventions.
    return (int(sample[-1])+(1 if group=='harp' else 2))*12+'C D EF G A B'.index(sample[0])+int('#' in sample)

# Fundamental frequencies of these individual concert-harp recordings. Correct
# the small session tuning differences before combining with the bowed ensemble.
HERTZ={'D2':73.17,'F2':86.84,'A2':109.57,'C3':130.61,'E3':164.35,'G3':195.35,
       'B3':245.36,'D4':291.57,'F4':348.97,'A4':437.26,'C5':520.06,'E5':654.55,'G5':782.13}
@lru_cache(maxsize=64)
def voice(group,n):
    harp=group=='harp'
    path,tones=BANK[group]
    ref=min(tones.split(),key=lambda m:abs(n-tone_name(m,group)))
    ratio=(HERTZ[ref] if harp else hertz(tone_name(ref,group)))/hertz(n)
    x,sr=sf.read(CACHE/Path(path.format(ref)).name,always_2d=True)
    x=x[:sr*8,:2].copy()
    at=np.flatnonzero(np.max(abs(x),axis=1)>np.max(abs(x))*(.042 if harp else .028))[0]
    x=x[max(at-int(.001*sr),0):]
    if harp and ref=='A2':
        # A brief nail scrape about 160 ms after the attack occurs in this
        # recording. Reduce just its treble, leaving the fundamental untouched.
        t=np.arange(len(x))/sr
        w=smoothseq((t-.106)/.042)*(1.-smoothseq((t-.186)/.085))
        low=sosfiltfilt(butter(4,1920,fs=sr,output='sos'),x,axis=0)
        x=x-(x-low)*(.842*w)[:,None]
    fact=Fraction(float(rate*ratio/sr)).limit_denominator(1400)
    x=resample_poly(x,fact.numerator,fact.denominator,axis=0)
    x=filt(x,37. if harp else 43.,'highpass')
    x=x*.81+x.mean(axis=1,keepdims=True)*.19
    a,b=(0,.42) if harp else (.44,1.55)
    x/=np.sqrt(np.mean(x[round(a*rate):round(b*rate)]**2))
    return x
def stereo_room(frame,x,pan,level,wet):
    mono_to_room(frame,x,pan,level,wet)
def smoothseq(v):
    v=np.clip(v,0.,1.);return v*v*(3.-2*v)
def relay(frame,amount,pan,pitch):
    # One microscopic transient. No slapback tap or second impulse.
    t=timeline(.092)
    noise=filt(rng.normal(size=len(t)),(1260,7400),'bandpass')
    s=sum(v*np.sin(2*pi*freq*pitch*t)*np.exp(-t*d) for freq,v,d in
             ((310,.71,114),(728,.63,171),(1705,.31,238),(3940,.18,296)))
    x=(noise*1.63*np.exp(-t*807)+s)*(1-np.exp(-t/.00024))
    stereo_room(frame,x,pan,amount,.38)
def harp(k,i,vel):
    n=PITCHES[i];x=voice('harp',n)
    # Damping is per string. Allow the wood and string to ring between notes,
    # and silence a previous vibration just before the finger retakes that string.
    next_touch=next((t for t,j in HANDS if j==i and t>k),N+12)
    density=smooth((k-753)/226.)*(1.-smooth((k-1057)/23.))
    dur=min((5.15 if n<60 else 4.13)*(1.-.50*density),(next_touch-k)/FPS-.043)
    if k==LOCK:dur=4.6
    t=timeline(dur)[:len(x)]
    bass=sat((62-n)/19)
    env=(1.-np.exp(-t/.0005))*np.exp(-t/(4.1+1.7*bass))
    env*=smoothseq((t[-1]-t)/min(.46,dur*.27))
    # As both hands begin to trade notes, damp the lingering bass strings
    # with a soft palm so adjacent changes of harmony stay articulate.
    env*=np.exp(-t*density*(.68+.69*bass))
    sample=x[:len(t)]
    # Vary colour as well as loudness with the player's touch.
    warm=filt(sample,2650+2500*vel)
    clean=filt(sample,9650+3900*vel)
    shine=(.19+.53*vel-.17*bass)
    body=warm*(1-shine)+clean*shine
    # Compensate for the leftward bias of the harp session, before
    # placing each note along the arc of the instrument in the hall.
    body*=10**(np.array([-.82,.82])/20.)
    # Lightly bring out the installed harp's soundboard, using only energy
    # from the original note and no new oscillating or delayed attacks.
    body+=.115*filt(body,(115,380),'bandpass')+.056*filt(body,(1650,5900),'bandpass')
    pan=(i/7.5-1)*.24
    strength=(.078-.011*bass)*vel**1.10
    # Project the front of the harp notes through the ensemble as the
    # instrument turns. Ease the sustain back under the next note.
    foreground=smooth((k-835)/71.)*(1.-smooth((k-1057)/30.))
    env*=1.+foreground*(.068+.254*np.exp(-t/.235))
    if n==45 and density>0:
        env*=1.+.22*density*np.exp(-t/.17)
    # Lift the leading edge of the low C, whose soft felt attack recedes
    # when the bowed C is already sounding.
    if n==48 and density>0:
        weight=(density*np.exp(-t/.120))[:,None]
        body+=weight*(.37*body+.66*filt(body,950,'highpass'))
    stereo_room(k,body*env[:,None],pan,strength,.90-.24*density)
    relay(k,.0046*vel if (k,i) not in SHUTTERS else .009*vel,pan,.88+.025*i)
def bow(group,n,a,b,level,pan,fade=.63,release=.69):
    src=voice(group,n)
    start=max(FIRST,a)
    t=timeline((b-start)/FPS)[:len(src)]
    amp=smoothseq(t/fade)*smoothseq((t[-1]-t)/release)
    amp*=.73+.27*smoothseq(t/max(.34,t[-1]-.67))
    amp*=1.+.041*np.sin(2*pi*.57*t+.87*n)
    x=filt(src[:len(t)],5140 if group=='vn' else 3360)*amp[:,None]
    # Gradually open a little space around the harp, then let the full
    # string section bloom on the last sustained chord.
    now=start+t*FPS
    space=smoothseq((now-842)/73.)*(1.-smoothseq((now-1051)/40.))
    if group!='vc':
        presence=filt(x,(1250,4460),'bandpass')
        x=x-.23*presence*space[:,None]
    x*=(1.-(.075 if group=='vc' else .103)*space)[:,None]
    stereo_room(start,x,pan,level,1.15)
def sub(frame,n,end,gain):
    # Very soft floor resonance under the bowed bass. No percussive onset.
    t=timeline((end-frame)/FPS)
    tone=np.sin(2*pi*hertz(n)*t)*smoothseq(t/.49)*smoothseq((t[-1]-t)/.82)
    stereo_room(frame,tone,0,gain,.32)

# First, a quiet room and the switch. White light has an airy, unpitched sound.
relay(10,.043,-.15,.71)
relay(28,.046,.07,.94)
t=timeline(1.19)
for side in (-1,1):
    hiss=filt(rng.normal(size=len(t)),(577,7270),'bandpass')
    stereo_room(28,hiss*transient(t,.074,.268),side*.6,.017,.92)
    stereo_room(32,filt(rng.normal(size=len(t)),(2200,8500),'bandpass')*np.exp(-((t-.32)/.167)**2),side*.76,.0043,.81)
stereo_room(28,np.sin(2*pi*48*t+1.7*(1-np.exp(-t*19)))*transient(t,.055,.26),0,.046,.43)

cues=[]
for k,i in HANDS:
    harp(k,i,VELOCITY[k,i])
    cues.append(dict(frame=k,sample=k*rate//FPS,string=i+1,pitch=PITCHES[i],action='pluck',resonator=(k,i) in SHUTTERS))
assert len(cues)==len(set(c['frame'] for c in cues))

# Quiet movement of the central shutter, with no extra strikes on the crossing.
for start,frames,gain in [(SOLO-19,18,.0026),(SOLO+19,14,.0018)]:
    t=timeline(frames/FPS);speed=np.sin(pi*t*FPS/frames)**2
    phase=2*pi*np.cumsum(131+223*speed)/rate
    s=(np.sin(phase)+.39*np.sin(2.98*phase)+.25*filt(rng.normal(size=len(t)),(1100,6000),'bandpass'))*speed
    stereo_room(start,s,-.1,gain,.74)
for frame in CROSSING:
    cues.append(dict(frame=frame,sample=frame*rate//FPS,string=8,action='lens crossing'))

# Late entrance. Each bow spans the boundary to the next harmony.
for k,low,weight in [(5,46,.16),(6,41,.34),(7,45,.47),(8,43,.66),(9,46,.84),(10,48,.91),(11,45,1.00),(12,38,.94)]:
    a=BARS[k];b=BARS[k+1]+13 if k!=12 else 1190
    bow('vc',low,a-10,b,.028*weight,.24,.94 if k<8 else .62,.75 if k!=12 else 1.90)
    if k>=8:sub(a-8,low-12,b,.032*weight)
for a,b,n,v in [(609,671,60,.005),(644,758,57,.009),(735,842,58,.011),(815,923,62,.014),
        (892,1002,60,.015),(970,1093,57,.012),(1067,1180,62,.010)]:
    bow('va',n,a,b,v,.08,.74,.79 if b<1170 else 1.42)
for a,b,n,v in [(723,809,65,.007),(785,863,67,.010),(840,924,69,.013),(898,958,67,.012),
        (934,1004,64,.012),(968,1050,64,.013),(1025,1091,67,.014),(1060,1181,65,.013)]:
    bow('vn',n,a,b,v,-.37,.75,.72 if b<1171 else 1.69)
bow('vn',69,1053,1183,.011,-.22,.94,1.76)
bow('vc',57,1064,1188,.012,.34,.66,1.76)
t=timeline((LOCK-TURN)/FPS)
u=t/t[-1];travel=u*u*(3-2*u)
drive=(np.sin(2*pi*(32*u+93*travel))+.24*np.sin(2*pi*(79*u+259*travel)))*np.sin(pi*u)**2
stereo_room(TURN,drive,0,.0053,.56)
for i in range(16):
    frame=next(f for f in range(TURN,LOCK+3) if closure(f,i)>=.96)
    cues.append(dict(frame=frame,sample=frame*rate//FPS,string=i+1,action='lock'))

# Diffuse stereo decay. No discrete long reflections, pre-echo or repeats.
mix=tape.copy()
t=timeline(5.9)
for ch in (0,1):
    ir=np.zeros(len(t))
    for lo,hi,decay,amount in [(62,475,.94,.224),(475,3550,.79,.25),(3550,11100,.44,.086)]:
        cloud=filt(rng.normal(size=len(t)),(lo,hi),'bandpass')
        cloud*=np.exp(-t/decay)*smoothseq((t-.018)/.083)
        ir+=cloud*(amount/np.sqrt(np.sum(cloud*cloud)))
    mix[:,ch]+=fftconvolve(.76*hall[:,ch]+.24*hall[:,1-ch],ir)[:samples]
T=timeline(N/FPS)
mix=filt(mix,30,'highpass')
# The concert samples are spaced-mic recordings. Gently contain their
# low-frequency width while retaining the hall at upper frequencies.
side=(mix[:,0]-mix[:,1])*.5
low_side=sosfiltfilt(butter(2,188,fs=rate,output='sos'),side)
pull=.46*low_side+.085*side
mix[:,0]-=pull
mix[:,1]+=pull
mix*=smoothseq((N/FPS-T)/1.16)[:,None]
mix[:10*rate//FPS]=0.
meter=pyln.Meter(rate)
mix*=10**((-16.-meter.integrated_loudness(mix))/20)
mix=np.tanh(mix*1.04)/1.04
mix*=10**((-16.-meter.integrated_loudness(mix))/20)
print('Loudness',round(meter.integrated_loudness(mix),2),'LUFS, peak',round(20*np.log10(np.max(np.abs(mix))),2),'dBFS')
sf.write(out/'score.wav',mix,rate,subtype='PCM_24')
for cue in cues:cue['frame']*=RATE
(out/'cues.json').write_text(json.dumps(sorted(cues,key=lambda x:x['frame']),indent=2),encoding='utf8')
