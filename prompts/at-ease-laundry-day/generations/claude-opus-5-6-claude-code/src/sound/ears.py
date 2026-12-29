from pathlib import Path
import sys, wave, numpy as np
ROOT=Path(__file__).resolve().parent
TAKES=ROOT/'_takes'
RATE=48000

def read(name):
    p=Path(name)
    if not p.suffix:p=TAKES/(str(name)+'.wav')
    with wave.open(str(p),'rb') as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(RATE,2,2)
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2).astype(float)/32768

def save(p,y):
    assert np.isfinite(y).all() and abs(y).max()<1,(p,abs(y).max())
    with wave.open(str(p),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(RATE)
        f.writeframes((y*32767).round().astype('<i2').tobytes())

def db(x):
    return 20*np.log10(np.maximum(1.e-8,x))

def sample(t):
    return round(t*RATE)

def pad(y,t):
    n=sample(t)
    return np.pad(y[:n],((0,max(0,n-len(y))),(0,0)))

def fs(y,a,b):
    return y[sample(a):sample(b)].copy()

def fades(x,attack=.003,release=.01):
    for n,q in [(sample(attack),x),(sample(release),x[::-1])]:
        n=min(n,len(q))
        if n>0:q[:n]*=np.sin(np.linspace(0,np.pi/2,n))[:,None]**2
    return x

def meter(x,window=.005):
    n=sample(window)
    return (np.mean(x[:len(x)//n*n].reshape(-1,n,2)**2,axis=(1,2)))**.5

def info(name):
    y=read(name)
    pk=abs(y).max()
    g=meter(y)
    i=np.flatnonzero(g>=g.max()*.12)
    print('%-21s %6.3f pk%5.1f rms%5.1f t%.3f energy %.3f..%.3f'%(name,len(y)/RATE,db(pk),db(np.mean(y**2)**.5),np.argmax(abs(y))//2/RATE,i[0]*.005,(i[-1]+1)*.005),
          ''.join(' .:-=+oO#@'[max(0,min(9,int(9+v/4)))] for v in db(np.array([np.max(p) for p in np.array_split(g,min(50,len(g)))])/max(g))))
    return y

def spec(x,lo=48,hi=1200,n=4):
    x=x.mean(axis=1);s=abs(np.fft.rfft(x*np.hanning(len(x)),n=max(RATE,len(x))))
    p=np.where((s[1:-1]>s[:-2])&(s[1:-1]>s[2:]))[0]+1
    f=p*RATE/((len(s)-1)*2)
    ind=np.argsort(-s[p]*((f>=lo)&(f<hi)))
    return [(round(float(f[i]),2),round(float(db(s[p[i]]/max(s[p[ind[0]]],1e-9))),1)) for i in ind[:n]]
if __name__=='__main__':
    for name in sys.argv[1:]:
        for p in sorted(TAKES.glob(name+'*.wav')):
            info(p.stem)
