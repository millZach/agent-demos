"""Offline sample instrument and stereo mastering for Undertow."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np, scipy.signal as dsp, soundfile as sf, pyloudnorm as pyln
import json,math,subprocess
from pathlib import Path
from functools import lru_cache
from score import events
fs=48000
F=np.float32
pcm=Path('sources')
db=json.loads(Path('pitches.json').read_text())
rng=np.random.default_rng(195184)
# Frequencies from spectra of the selected takes (not library octave labels).
samples={
'H':('KSHarp_',{'A2':109.55,'A4':437.27,'B3':245.1,'C3':130.62,'C5':519.86,'D4':291.47,'E3':164.34,'G3':195.04,'G5':781.7}),
'P':('BKCtbss_Pizz_',{'A#0':58.28,'A1':110.6,'D1':73.74,'E0':40.98}),
'S':('BKCtbss_SusNV_',{'A#0':58.34,'A1':110.14,'D1':73.36,'E0':41.17}),
'M':('Vibes_soft_',{'C3':261.55,'G3':392.,'B3':493.87,'D4':587.24,'A4':880.,'E5':1318.6}),
'V':('Vibes_bowed_',{'D4':587.14,'A4':879.8}),
'G':('glass',{'1':635.1,'2':734.84,'3':963.7,'4':1182.72}),
'C':('susvib_',{'D2':146.85,'A2':220.06,'C3':261.86}),
'B':('BowedPsaltery_',{'A#3':466.21,'C5':1047.,'D4':587.65,'F#4':740.1})}
def curve(t,a,b):
    x=np.clip((t-a)/(b-a),0,1)
    return x*x*(3-2*x)
def band(x,lo,hi,rate=fs):
    return dsp.sosfilt(dsp.butter(2,[lo,hi],btype='band',fs=rate,output='sos').astype(F),x)
@lru_cache(maxsize=24)
def load(kind,key):
    f=next(pcm.glob(samples[kind][0]+key+'_*.wav'))
    x,s=sf.read(f,dtype='float32',always_2d=True)
    y=x.mean(axis=1)
    off=max(0,db[f.name]['start']-int(s*.0012))
    if kind=='G':off+=int(.64*s)
    if kind=='C':off+=int(.035*s)
    if kind=='V':off+=int(.17*s)
    if kind=='B':off+=int(.06*s)
    y=band(y[off:],26,min(.45*s,16600),s)
    return y,s
def freq(p):return 440.*2.**((p-69)/12)
def take(kind,pitch,t,cents=0,vib=0):
    hz=freq(pitch)
    key,f=min(samples[kind][1].items(),key=lambda pair:abs(math.log2(hz/pair[1])))
    a,s=load(kind,key)
    drift=2**(cents/1200)
    u=t.astype(float)
    if vib:
        angle=rng.uniform(0,2*np.pi)
        # Delay modulation of a recording. No oscillator enters the audio bus.
        u+=vib*.000132*np.sin(2*np.pi*t*(4.7+.4*np.sin(t*.77))+angle)*curve(t,.085,.62)
    elif kind in 'HM':
        u+=.00016*(1-np.exp(-23*t))
    pos=u*(s*hz/f*drift)
    # Crossfade between two sustained regions of the recorded note when the bow outlasts a take.
    chunk=len(a)*.56
    if kind in 'CBGVS' and pos[-1]>chunk:
        chunk=min(chunk,s*(1.91 if kind=='B' else 3.7))
        period=(chunk-.52*s)
        y=np.interp(pos,np.arange(len(a)),a,right=0)
        for j in range(1,1+int((pos[-1]-.31*s)/period)):
            win=curve(pos,j*period+.17*s,j*period+.47*s)
            y+=win*(np.interp(pos-j*period,np.arange(len(a)),a,right=0)-y)
        y=y.astype(F)
    else:
        y=np.interp(pos,np.arange(len(a)),a,right=0).astype(F)
    if kind=='B':y=band(y,190,4100)
    if kind in 'PS':y=band(y,32,1620)
    if kind=='C':y=band(y,81,2950)
    # Calibrate against the loudest 80 ms rather than the click on the attack.
    i=len(y)//3840
    a0=np.sqrt((y[:i*3840].reshape(i,3840)**2).mean(1).max())
    return y/max(a0,1e-7)
def formant(x,c,q):
    b,a=dsp.iirpeak(c,q,fs=fs)
    return dsp.lfilter(b,a,x).astype(F)
def add_voice(e,mix):
    p=e['pitch'];v=e['velocity'];d=e['length'];pan=e['pan'];start=e['t']
    pos=round(fs*start);bow=e['voice']=='bow';bass=e['voice']=='spine'
    size=min(int((d+(.89 if bow else .94))*fs),len(mix)-pos)
    t=np.arange(size,dtype=F)/fs
    attack=curve(t,0,.002)
    if bass:
        body=take('P',p,t)*.96+take('H',p+12,t,-2)*.4
        sound=body*np.exp(-t*.69)+take('S',p,t,1.4,.18)*.54*curve(t,.012,.25)*np.exp(-.44*t)
        sound+=take('V',p+24,t,1.32,.16)*.103*curve(t,.04,.31)*np.exp(-t*1.0)
        sound*=1-curve(t,d*.73,d+.56)
        sound+=.19*np.tanh(sound*.9)
        gain=1.14
    elif bow:
        # The same struck onset voices the leading edge of the coalescing ribbon.
        pressure=curve(t,.01,min(d*.61,.72))*(1-curve(t,d-.062,d+.59))
        if e['lane']=='W':
            abs_t=t+start
            pressure*=.55+.19*curve(abs_t,140,142.34)+.27*curve(abs_t,143.4,146.67)+.058*np.sin(2*np.pi*.4*abs_t)
            pan={62:-.39,64:.195,65:-.14,69:.37}[p]
        elif start>=145:pressure*=.96
        else:pressure*=.74
        bowed=take('C',p,t,-3,.61)*.74+take('B',p+12,t,3,.59)*.122
        halo=take('G',p+12,t,1.3,.45)*.139+take('V',p,t,-1.8,.13)*.23
        chest=formant(bowed,596,3.7)
        mouth=formant(bowed,1150,4.1)
        sing=bowed*.57+chest*(.24+.20*curve(t,0,2.4))+mouth*.25+halo
        sound=sing*pressure*1.07
        sound+=take('H',p,t,1)*(.43 if e['lane'] else .17)*np.exp(-3.65*t)
        sound+=take('M',p+12,t,0)*(.097 if e['lane'] else .044)*np.exp(-5.1*t)
        gain=.99
    else:
        hammer=take('H',p,t,rng.uniform(-2,2))
        bell=take('M',p,t,2.7)
        trail=take('G',p+12,t,-4,.68)
        ringing=take('V',p,t,-3.3,.3)
        edge=take('B',p+12,t,3.4,.22)
        sound=.79*hammer*np.exp(-.47*t)+.305*bell*np.exp(-1.54*t)
        sound+=.133*trail*curve(t,.008,.183)*np.exp(-1.56*t)+.244*ringing*curve(t,.018,.243)*np.exp(-.94*t)
        sound+=.043*edge*curve(t,0,.044)*np.exp(-3.7*t)
        sound+=.122*formant(hammer+edge*.14,2380,3.8)*np.exp(-6*t)
        sound*=1-curve(t,.61*d,d+.88)
        gain=1.02 if p<65 else .96
        if 120<start<125:gain*=1.26
    if not bass:
        # The first 56 ms preserve the high-frequency contact of an actual harp take.
        # Retune the fragment only a little to keep its bright finger noise audible.
        n=2688
        tick=band(take('H',62+(p%7-3)*.39,t[:3840],-2),2850,10800)[:n]
        tick*=1-curve(t[:n],.024,.055)
        tick/=max(abs(tick).max(),1e-6)
        sound[:n]+=tick*(.57 if not bow else .38 if e['lane'] else .075)
    dry=sound*attack*v**1.26*gain
    dry*=1-curve(t,t[-1]-.026,t[-1])
    l=math.sqrt(1-pan);r=math.sqrt(1+pan)
    mix[pos:pos+size,0]+=dry*l;mix[pos:pos+size,1]+=dry*r
def reflection(x,channel):
    # A decorrelated decaying room filter. Only the input recording excites it.
    times=np.arange(int(fs*3.28),dtype=F)/fs
    ir=rng.normal(size=times.shape).astype(F)
    ir=band(ir,165,5360)
    ir*=np.exp(-times*2.46)*curve(times,.033,.118)
    ir*=.227/np.linalg.norm(ir)
    for ms,g in [(21,.109),(47,.097),(93,.058),(153,.059),(309,.068),(467,.063),(624,.05)]:
        ir[int((ms+rng.uniform(-6,6)+channel*1.45)*48)]+=g
    return dsp.oaconvolve(x,ir)[:len(x)]
def perform():
    mix=np.zeros((150*fs,2),F)
    for i,e in enumerate(events):
        if i%50==0:print('Performed',i,'of',len(events),flush=True)
        add_voice(e,mix)
    # The first bar of the coda begins with a trace of bowed metal as the neck draws out.
    t=np.arange(fs,dtype=F)/fs
    air=take('V',62,t,2.1,.41)*curve(t,.005,.74)*(1-curve(t,.806,1.))*.064
    air+=take('G',74,t,-7.2,.37)*curve(t,.075,.56)*(1-curve(t,.73,.98))*.032
    mix[120*fs:121*fs]+=air[:,None]
    for i in range(2):mix[:,i]=band(mix[:,i],32,16400)
    for start,end in [(0,120),(120,150)]:
        block=mix[start*fs:end*fs]
        wet=np.zeros_like(block)
        for i in range(2):
            wet[:,i]=reflection(.65*block[:,i]+.35*block[:,1-i],i)
        block+=wet*1.16
        tail=np.arange(fs,dtype=F)/fs
        block[-fs:]*=(1-curve(tail,.021,.98))[:,None]
        block[:480]*=curve(tail[:480],0,.009)[:,None]
    return mix
def LU(x):
    return pyln.Meter(fs).integrated_loudness(x)
def master(x):
    for start,end in [(0,120),(120,150)]:
        m=x[start*fs:end*fs]
        m*=10**((-16.-LU(m))/20)
        # Soft linked crest control preserves the stereo image.
        for i in range(0,len(m),fs*2):
            sl=m[i:i+fs*2]
            c=np.maximum(.001,np.max(abs(sl),axis=1))
            m0=.573
            sl*=(np.where(c>m0,m0+.235*np.tanh((c-m0)/.235),c)/c)[:,None]
        m*=10**((-16.-LU(m))/20)
    print('LUFS full/excerpt, peak',LU(x),LU(x[120*fs:]),abs(x).max())
    sf.write('Undertow.wav',x,fs,subtype='PCM_24')
    with sf.SoundFile('Undertow.wav') as src:
        src.seek(120*fs)
        sf.write('Undertow-excerpt.wav',src.read(dtype='int32'),fs,subtype='PCM_24')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','Undertow.wav','-map_metadata','-1','-c:a','aac','-b:a','320k','-movflags','+faststart','-metadata','title=Undertow','Undertow.m4a'],check=True)
if __name__=='__main__':
    master(perform())
