"""A short score for the contour, composed from oscillators and filtered noise."""
import numpy as np
import wave
from scipy.signal import butter, sosfilt, fftconvolve

def soundtrack(notes, path):
    sr = 48000
    rng = np.random.default_rng(1106)
    n = sr * 20
    stereo = np.zeros((n,2))
    def put(start, wave, pan=0):
        i = round(start*sr)
        end = min(n, i + len(wave))
        theta = (pan + 1)*np.pi/4
        stereo[i:end] += wave[:end-i,None] * np.array([np.cos(theta),np.sin(theta)])
    def seconds(duration):
        return np.arange(int(duration*sr)) / sr
    def key(start, note, volume, pan=0, length=2.5):
        t=seconds(length)
        x=2*np.pi*440*2**((note-69)/12)*t
        body=np.zeros_like(t)
        for h, weight, decay in [(1,1,4.5),(2.001,.33,7.2),(3.01,.125,9),(4.005,.061,15),(5.04,.035,20)]:
            body += weight*(np.sin(h*x)+.5*np.sin(h*1.002*x)) * np.exp(-decay*t/length)
        put(start, volume*body*(1-np.exp(-t*295)) * np.minimum(1,(length-t)*10), pan)
    def air(start, chord, length, volume):
        t=seconds(length)
        for j,midi in enumerate(chord):
            x=2*np.pi*440*2**((midi-69)/12)*t
            sound = np.sin(x+np.sin(2*t+j)*.24) + .49*np.sin(x*1.004-j) + .19*np.sin(2*x)
            put(start, volume*sound*np.sin(np.pi*t/length)**1.6, (-1)**j*.42)
    def rustle(start,length,volume,band,pan=0):
        t=seconds(length)
        noise=sosfilt(butter(3,band,'bandpass',fs=sr,output='sos'),rng.normal(size=len(t)))
        wave=volume*np.sin(t*np.pi/length)**1.3*noise
        put(start,wave,pan)
    chords=[[38,45,53,57],[34,41,53,60],[36,43,52,55],[33,40,48,55],
            [38,45,50,53],[34,41,48,53],[36,43,52,55],[38,45,53,60]]
    for i,chord in enumerate(chords):
        air(max(0,2.5*i-.5),chord,3.55,.042)
        key(2.5*i+.05,chord[0],.108,-.04,3.8)
    for i,note in enumerate([62,69,72,74,69,65,62,60,57,60,65,69,67,62,60,57,53,60,65,69,72,69,62,57]):
        if i in [3,5,10,15,19,23]: continue
        key(.06+i*.5,note,.067+(.06 if i%4==0 else .017),.32*np.cos(i),2.65)
    for start,keys in [(2.18,[69,76]),(4.82,[57,65,72,76]),(6.39,[55,62,67]),(8.91,[57,64,69]),
                       (10.74,[74,81]),(11.45,[58,65,72]),(12.18,[74]),(12.72,[74]),(13.47,[69]),(18.5,[50,57,65,69,74])]:
        for j,num in enumerate(keys):
            key(start+.044*j,num,.072 if start<18 else .104,-.35+.17*j,3)
    for i,note in enumerate(notes):
        key(14.5+.25*i,note,.132,.65*(i/15-.5),1.95)
        key(14.5+.25*i+.185,note,.022,-.44,1.1)
    for t in [2.21,4.81,6.37,8.97,11.35,14.13,18.5]:
        rustle(t-.14,.48,.026,(180,2800))
    for i in range(26):
        rustle(2.5+i*.06,.085,.024+.009*np.sin(i), (1500,6500),i/27-.5)
    # Small stereo room. The short tail keeps the tune intelligible on a phone speaker.
    t=seconds(1.7)
    for ch in range(2):
        ir=rng.normal(0,1,len(t))*np.exp(-t*4.8)*(t>.038)
        ir *= .27/np.linalg.norm(ir)
        stereo[:,ch]+=fftconvolve(stereo[:,ch],ir)[:n]
    t=seconds(20)
    stereo*=np.minimum(1,t/.04)[:,None]*np.minimum(1,(20-t)/1.14)[:,None]**1.4
    stereo=np.tanh(stereo*1.9)
    stereo *= .895/np.max(np.abs(stereo))
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,sr,0,'NONE','NONE'))
        f.writeframes((32766*stereo).astype('<i2').tobytes())
