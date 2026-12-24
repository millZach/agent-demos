"""Rebuild all five masters from the local Sound takes. Run python build.py."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import sys, re, subprocess
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sys.dont_write_bytecode=True
import soundfile as sf
import numpy as np
from scipy.ndimage import maximum_filter1d,uniform_filter1d
from scipy.signal import butter,sosfilt,resample_poly
from times import T
from design import effects,score
R=48000
N=round(T['end']*R)
D=Path('out')
D.mkdir(exist_ok=True)
log=[]
def quiet_hold(y):
    # The open hand misses the chest. Let the last droplets clear before five still frames.
    envelope(y,[(T['hold']-.042,0),(T['hold'],-54),(T['push']-.008,-54),(T['push']-.002,0)])

def db(x): return 10**(x/20)
def frame(t): return round(t*R)
def voice(y,hp=30,lp=None):
    for hz,kind in [(hp,'highpass'),(lp,'lowpass')]:
        if hz: y=sosfilt(butter(2,hz,kind,fs=R,output='sos').astype('f'),y,axis=0)
    return y
def fade(y,fi,fo):
    for a,t in ((y,fi),(y[::-1],fo)):
        n=min(len(y),frame(t))
        if n: a[:n]*=np.linspace(0,1,n,dtype='f')[:,None]
def track():
    return np.zeros((N,2),'f')
def envelope(y,points):
    points=sorted(points)
    for (a,l),(b,r) in zip(points,points[1:]):
        i,j=frame(a),frame(b)
        if j>i:
            y[i:j]*=np.linspace(db(l),db(r),len(y[i:j]),endpoint=False,dtype='f')[:,None]
def fx(y,cue,src,at,level,dur,offset=0,rate=1,pan=0,pre=.005,fi=.003,fo=.04,hp=45,lp=None,space=0,rev=False):
    """at is the source contact, pre is pre-roll in output seconds. Rate changes only foley."""
    t=T[cue]+offset
    start=max(0,frame(at-pre*rate))
    end=frame(at+dur*rate)
    x,s=sf.read('fx_'+src+'.wav',start=start,stop=end,dtype='float32',always_2d=True)
    assert s==R and len(x)>5,src
    if rev: x=x[::-1].copy()
    if rate!=1:
        j=np.arange(0,len(x)-1,rate)
        x=np.column_stack([np.interp(j,np.arange(len(x)),ch) for ch in x.T]).astype('f')
    x=voice(x,hp,lp)
    fade(x,fi,fo)
    x*=db(level)/max(1.e-8,np.max(np.abs(x)))
    a,b=pan if isinstance(pan,tuple) else (pan,pan)
    p=np.linspace(a,b,len(x),dtype='f')
    x[:,0]*=np.sqrt(1-p)
    x[:,1]*=np.sqrt(1+p)
    i=frame(t)-round((frame(at)-start)/rate)
    def add(x,i):
        a=max(0,i)
        b=min(N,i+len(x))
        if b>a:y[a:b]+=x[a-i:b-i]
    add(x,i)
    if space:
        # Low, progressively darker opposite-shore returns.
        for dt,g,cut in ((.082,.15,4600),(.157,.091,2400),(.269,.055,1450),(.412,.033,1000)):
            x=voice(x[:,::-1].copy(),65,cut)
            add(x*(g*space),i+frame(dt))
    log.append([cue,round(t,5),src,at,level,rate])
def measure(path):
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-threads','1','-i',str(path),'-filter_threads','1','-af','ebur128=peak=true:framelog=verbose','-f','null','-'],capture_output=True,check=True).stderr.decode(errors='replace').split('Summary:')[-1]
    return [float(re.findall(label+r':\s+(-?[\d.]+)',r)[-1]) for label in ('I','Peak','LRA')]
def peaks(y):
    out=[]
    for i in range(0,len(y),R):
        a=max(i-96,0)
        z=resample_poly(y[a:i+R+96],4,1,axis=0)
        out.append(np.max(np.abs(z[(i-a)*4:(i-a+R)*4]).reshape(-1,384),axis=1))
    return np.concatenate(out)
def limit(y,g,cap,pk):
    # Stereo-linked 1 ms peak envelopes with lookahead and 21 ms release.
    pk=pk*g
    req=np.minimum(1.,cap/np.maximum(pk,1.e-9))
    v=1-maximum_filter1d(1-req,28,origin=-8)
    v=uniform_filter1d(v,21,origin=7)
    # Interpolate the common stereo gain in one-second blocks to limit working memory.
    centers=np.arange(len(pk))*48+24
    minimum=1.
    for i in range(0,len(y),R):
        block=y[i:i+R]
        gain=np.interp(np.arange(i,i+len(block)),centers,v).astype('f')
        minimum=min(minimum,gain.min())
        block*= (gain*g)[:,None]
    return -20*np.log10(minimum)
def master(y,name):
    raw=Path('_source.wav')
    path=D/(name+'.wav')
    tmp=D/('_'+name+'.wav')
    fade(y,.002 if name in ('effects','mix_A','mix_B') else .012,T['end']-T['fade'])
    sf.write(raw,y,R,subtype='FLOAT')
    loud,peak,_=measure(raw)
    gain=-14-loud
    cap=-1.85
    pk=peaks(y)
    for it in range(8):
        if it: 
            with sf.SoundFile(raw) as f:f.read(out=y)
        reduction=limit(y,db(gain),db(cap),pk)
        sf.write(tmp,y,R,subtype='PCM_24')
        loud,peak,lra=measure(tmp)

        if abs(loud+14)<=.12 and peak<=-1.5:break
        if peak>-1.5:cap-=peak+1.67
        gain+=(-14-loud)*1.45
    assert peak<=-1.5 and abs(loud+14)<.35,(name,loud,peak)
    os.replace(tmp,path)
    raw.unlink()
    print(f'{name:10} {loud:5.1f} LUFS  {peak:5.1f} dBTP   LRA {lra:.1f}   max reduction {reduction:.1f} dB',flush=True)
def render(w):
    y=track()
    score(w,y,envelope,fade)
    quiet_hold(y)
    master(y,'music_'+w)
    with sf.SoundFile('_scene.wav') as f:f.read(out=y)
    y*=db(fxgain)
    # Read music in one-second blocks. Both individual parts are independently normalized.
    with sf.SoundFile(D/f'music_{w}.wav') as f:
        for i in range(0,N,R):
            m=f.read(R,dtype='float32')
            y[i:i+len(m)]+=db(-.8)*m
    master(y,'mix_'+w)
def restore_catch():
    # Round 4 borrowed the fifth catch. Its 390 ms edit includes the first
    # 250 ms grip from the alternate recording, starting 90 ms into the edit.
    import array, wave
    def segment(path, start, count):
        with wave.open(path,'rb') as w:
            assert w.getparams()[:3] == (2,2,R)
            w.setpos(start)
            return array.array('h',w.readframes(count))
    x=segment('source_45_palm_catch.wav',12*R,3*R)
    tail=segment('source_45_palm_catch_alt.wav',22560,12000)
    peak=max(map(abs,x))
    start=next(i for i,v in enumerate(x) if abs(v)>peak*.03)//2-480
    scale=3200/max(map(abs,tail))
    for k in range(12000):
        for ch in (0,1):
            ix=2*(start+4320+k)+ch
            x[ix]=round(x[ix]+tail[k*2+ch]*scale*min(1,k/480,(11999-k)/950))
    # The original 12.24 through 12.76 excerpt has 50 ms of leading silence.
    out=array.array('h',[0])*(24960*2)
    for k in range(18720):
        gain=min(1,k/240,(18719-k)/1440)
        for ch in (0,1):
            out[(2400+k)*2+ch]=round(x[(start+k)*2+ch]*gain)
    with wave.open('_catch.wav','wb') as w:
        w.setparams((2,2,R,0,'NONE',''))
        w.writeframes(out.tobytes())
    os.replace('_catch.wav','fx_catch.wav')
if __name__=='__main__':
    restore_catch()
    y=track()
    effects(lambda *a,**k:fx(y,*a,**k),envelope,y)
    quiet_hold(y)
    sf.write('_scene.wav',y,R,subtype='FLOAT')
    fxgain=-14-measure('_scene.wav')[0]
    master(y,'effects')
    del y
    Path('placed.csv').write_text('cue,seconds,source,source_contact,peak_db,rate\n'+'\n'.join(','.join(map(str,row)) for row in sorted(log,key=lambda row:row[1]))+'\n')
    for w in ('B','A'): render(w)
    Path('_scene.wav').unlink()
