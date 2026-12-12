"""Original stereo score and foley. Rebuild with Python, NumPy, SciPy and ffmpeg."""
import numpy as np
from scipy import signal
from scipy.io.wavfile import write
from pathlib import Path
from subprocess import run
import tempfile
R=48000; length=45
N=length*R; rng=np.random.default_rng(1836)
T=np.arange(N)/R
sfx=np.zeros((2,N));music=np.zeros_like(sfx);wet=np.zeros_like(sfx)
pi=np.pi;sin=np.sin;exp=np.exp
def clock(n):return np.arange(round(n*R))/R
def norm(a):return a/max(1e-8,np.sqrt(np.mean(a*a)))
def band(x,lo,hi,n=2):
    return signal.sosfilt(signal.butter(n,[lo,hi],btype='bandpass',fs=R,output='sos'),x)
def noise(t,a,b,n=2):return norm(band(rng.standard_normal(len(t)),a,b,n))
def smooth(a,b,t):
    u=np.clip((t-a)/(b-a),0,1)
    return u*u*(3.-2*u)
def put(buf,sec,y,gain=1,pan=0,send=0):
    s=int(sec*R); count=min(len(y),N-s)
    if count<=0:return
    y=y[:count]*gain
    for i,p in enumerate([1-pan,1+pan]):
        buf[i,s:s+count]+=y*np.sqrt(p)
        if send:wet[i,s:s+count]+=y*send*np.sqrt(p)
def curve(t,*marks):return np.interp(t,marks[0::2],marks[1::2])
def hz(n):return 440*2**((n-69)/12)
def phase(f):return (2*pi/R)*np.cumsum(f)
def boom(sec,gain,dur=2.2,water=False):
    t=clock(dur);pan=rng.uniform(-.38,.38)
    env=(1-exp(-t*32))*exp(-t*3.73/dur)
    bass=sin(phase(31+38*exp(-t*8)+2*sin(t*13)))
    body=noise(t,28,83)+.54*noise(t,80,260)*exp(-t*3.6)
    put(sfx,sec,env*(.61*bass+.68*body),gain,pan,.25)
    if not water:
        for j in range(8):
            t=clock(.66+rng.random()*.64)
            sig=noise(t,48,115+760*rng.random())+.25*noise(t,620,4200)
            sig*=exp(-t*6.64)*(1-exp(-t*317))
            put(sfx,sec+.6*rng.random()**2,sig,.29*gain,rng.uniform(-.7,.7),.2)
# Wind gusts, diffuse rain and a passing sheet of surf.
t=clock(21)
outside=curve(t,0,.52,2,.69,5.79,.87,5.92,.58,9,.64,12.5,.74,14,.65,16,.93,18,1.23,19.85,1.68,20.49,1.04,20.67,0)
for i in [-1,1]:
    wind=band(rng.standard_normal(len(t)),170,855)
    mod=.67+.13*sin(2.22*t+i)+.09*sin(3.91*t+i)+.11*noise(t,.12,2.2)
    air=noise(t,112,372)*.018+noise(t,250,1730)*.014+noise(t,2030,9300)*.0082
    rain=noise(t,2500,10400)*(.0053+.0026*sin(t*2.64))
    howl=sin(phase(337+53*sin(.91*t+i)+5*sin(4*t)))+.56*sin(phase(502+48*sin(.91*t+i)))
    put(sfx,0,(air*mod+rain+howl*.0019*mod**2)*outside,1,i*.84)
    put(sfx,0,noise(t,39,99)*(.017+.006*sin(t*1.7+i))*outside,1,i*.44)
    for sec in [.1,1.72,3.7,5.31,7.81,10.83,13.56,15.81,17.36,18.92]:
        f=clock(2.33);whoosh=(.55*noise(f,120,780)+noise(f,600,5400)*.34+noise(f,55,188)*.87)
        splash=whoosh*smooth(0,.34,f)*exp(-f*1.58)
        put(sfx,sec+.18*rng.random(),splash,.039 if sec<17 else .072,i*.69)
for j in range(925):
    sec=rng.random()*20.44
    t=clock(.064);tone=rng.uniform(800,6830)
    drop=sin(2*pi*tone*t)*exp(-235*t)+noise(t,2300,11500)*exp(-161*t)*.73
    put(sfx,sec,drop,.0085*rng.random()*(2.25 if 5.8<sec<13 else 1),rng.uniform(-.95,.95))
for sec,power in [(2.78,.103),(7.26,.067),(11.39,.095),(15.66,.132),(18.76,.164)]:
    boom(sec,power,3.4)
    t=clock(3.73);rumb=noise(t,26,93)*(.54+.24*sin(t*8)+.18*sin(t*14.2))
    put(sfx,sec+.263,rumb*exp(-.91*t),power*.75,.2)
# Wood, rope, and the lower resonance of a ship's bell.
def crack(sec,g,pan,pitch=1):
    t=clock(.37);n=noise(t,216,3153)
    y=n*exp(-47*t)
    for a,k in [(185,.97),(351,.4),(743,.34),(1350,.17)]:
        y+=sin(2*pi*t*a*pitch)*exp(-27*t)*k
    put(sfx,sec,y*(1-exp(-600*t)),g,pan,.2)
for sec in [1.21,4.45,5.86,6.38,7.97,9.64,11.79,14.3,16.51,18.23,19.25,19.53]:
    n=clock(1.17)
    pitch=rng.uniform(112,192)
    f=phase(pitch*(1+.44*sin(4.77*n)+.043*sin(n*39)+.023*sin(n*79)))
    creak=sin(f)+.62*sin(2.03*f)+.41*sin(f*3.04)+.21*sin(f*5.7)
    creak*=(.4+.5*noise(n,2,26))*(np.sin(pi*n/1.17)**2)
    pan=rng.uniform(-.78,.78)
    put(sfx,sec,creak,.019 if sec<17 else .036,pan,.26)
    for j in range(8):crack(sec+rng.random()*.829,.024*rng.random(),pan,rng.uniform(.64,1.3))
for sec in [6.05,8.98,13.68]:
    t=clock(3.49);y=np.zeros(len(t))
    for j,g in [(1,.78),(2.04,.51),(2.72,.31),(4.07,.34),(5.43,.14),(8.42,.083)]:
        y+=g*sin(2*pi*293.66*j*t)*exp(-t*(1.6+j*.37))
    put(sfx,sec,y*smooth(0,.003,t),.025,-.45,.69)
# Keel failure, crest and the submersion cut.
for j in range(112):
    sec=18.79+rng.random()**.84*1.81
    crack(sec,rng.uniform(.013,.097),rng.uniform(-.9,.9),rng.uniform(.27,1.97))
for sec,vol in [(19.11,.16),(19.59,.139),(20.07,.19)]:boom(sec,vol,1.97)
t=clock(2.14)
for i in [-1,1]:
    put(sfx,18.61,(noise(t,110,555)*.056+noise(t,587,5000)*.03)*smooth(.04,.73,t),1,i*.7)
sfx*=1.-smooth(20.51,20.71,T)
boom(20.59,.17,2.18,True)
for i in [-1,1]:
    t=clock(24.5)
    put(sfx,20.5,noise(t,39,114)*(.009+.025*exp(-.45*t))+.006*noise(t,123,488),1,.9*i)
    put(sfx,20.59,noise(t,140,780)*exp(-.93*t),.049,i*.6)
for j in range(1250):
    sec=20.62+23*rng.random()**3.12
    f=170+2980*rng.random()**2
    t=clock(.2);d=rng.uniform(.016,.062)*min(1.,662/f)
    sig=sin(phase(f*(1+.32*smooth(0,.071,t))))*smooth(0,.002,t)*exp(-t/d)
    put(sfx,sec,sig,.018*rng.random()*(.22+.91*exp(-.196*(sec-20.6))),rng.uniform(-.88,.88),.32)
for sec in [29.73,32.33]:
    boom(sec,.129,3.42,True)
    for j in range(18):
        t=clock(.41)
        y=(noise(t,68,396)+noise(t,40,120))*exp(-13*t)
        put(sfx,sec+1.91*rng.random()**2,y,.025,rng.uniform(-.8,.8),.16)
# Score. Detuned bowed voices with individual vibrato and sympathetic upper partials.
def strings(sec,n,dur,g,attack=.69,pan=0,bright=1):
    t=clock(dur)
    env=smooth(0,attack,t)*(1-smooth(dur-min(1.5,dur*.47),dur,t))
    for j in [-1,0,1]:
        f=hz(n)*2**(rng.uniform(-6,6)/1200)
        phi=phase(f*(1+.0034*sin(2*pi*rng.uniform(4.13,5.91)*t+5*rng.random())+.0014*sin(t*2.88)))+rng.uniform(0,2*pi)
        s=np.zeros(len(t))
        for k in range(1,10):
            s+=sin(k*phi+rng.random()*2*pi)*(.89**(k-1)/k**.79)*(.95+.18*sin(4*t+rng.random()*4.3))*(bright if k>1 else 1)
        put(music,sec,s*env,g*.51,np.clip(pan+j*.28,-.93,.93),.64)
for sec,dur,chord,level in [
    (0,6.82,[26,38,45,53,57],.024),(4.89,6.65,[22,34,41,50,57],.026),
    (9.92,5.71,[24,36,43,52,58],.027),(13.69,4.66,[22,34,46,53,62],.037),
    (16.91,3.81,[21,33,40,52,58],.047),
    (21.32,8.44,[26,38,45,53,64],.0128),(27.45,7.16,[22,34,41,50,57],.0146),
    (32.43,7.32,[29,41,48,57,64],.018),(37.68,7.29,[26,38,45,53,64],.018)]:
    for j,n in enumerate(chord):
        strings(sec+j*.062,n,dur,level*(1-j*.093),.65 if sec<20 else 2.1,(j-2)*.18,1 if sec<20 else .39)
for sec,n,dur in [(1,62,3.7),(3.6,60,2.23),(5.07,57,3.97),(9.12,65,2.54),(11.16,64,3.72),(14,62,2.49),(15.68,65,2.22),(17.2,69,2.4),(18.4,70,2.1)]:
    strings(sec,n,dur,.026 if sec<14 else .036,.44,.28,.87)
for i in range(19):
    sec=9.78+i*.493
    strings(sec,[38,45,50,45,36,43,48,43,34,41,50,41,34,41,50,41,33,40,49][i],.53,.024+i*.00092,.057,-.21)
    if i%4==0:boom(sec,.069,1.31,True)
for sec,n in [(22.23,74),(24.83,72),(26.29,69),(28.26,65),(32.91,62),(35.64,69),(37.02,72),(39.15,74),(40.96,81)]:
    t=clock(5.42)
    h=hz(n);s=(sin(t*2*pi*h)+.42*sin(t*4.009*pi*h)+.125*sin(t*6.02*pi*h))*exp(-t*.8)
    put(music,sec,s*smooth(0,.049,t),.019,rng.uniform(-.34,.34),1.27)
music[:]*=1.-.96*smooth(19.56,20.57,T)*(1.-smooth(21.14,22.16,T))
# Early reflections followed by a diffuse, low-passed stereo tail.
out=sfx+music
for side in [0,1]:
    t=clock(3.1)
    ir=norm(band(rng.standard_normal(len(t)),115,3980))*exp(-2.49*t)*smooth(.031,.08,t)
    ir/=np.linalg.norm(ir)
    out[side]+=signal.fftconvolve(wet[side],ir,mode='full')[:N]*.34
    for delay,w in [(.093,.104),(.19,.072),(.322,.052)]:
        j=int(delay*R);out[side,j:]+=wet[1-side,:N-j]*w
    out[side]=band(out[side],24,18100)
out*=smooth(0,.136,T)*(1-smooth(42.37,45,T))
out=.934*np.tanh(out*2.04)
with tempfile.TemporaryDirectory() as tmp:
    wav=Path(tmp)/'score.wav'
    write(wav,R,(out.T*32767).astype('int16'))
    run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(wav),'-codec:a','libmp3lame','-b:a','256k',str(Path(__file__).parent/'film'/'score.mp3')],check=True)
