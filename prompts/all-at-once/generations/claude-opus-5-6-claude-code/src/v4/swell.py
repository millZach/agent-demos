"""python swell.py : mix.wav (Astra) -> mix_b.wav. The first 22 s stay untouched. From 24 s the sound swells with the turning worlds, brighter and louder up to the black hole at 32 s, stays big while it eats, real silence 39.4 to 40.4 s, then the widest place of the film over the valley (peak 50.5 s)"""
import numpy as np, subprocess, wave
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.ndimage import minimum_filter1d, uniform_filter1d
SR=48000; r=lambda p:np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-ar",str(SR),"-ac","2","-f","f32le","-"],capture_output=True).stdout,"<f4").reshape(-1,2).astype(float)
d=r("mix.wav"); n=len(d); t=np.arange(n)/SR
def curve(p): x,y=zip(*p); y=np.interp(t,x,y); k=int(.25*SR); return uniform_filter1d(y,k)      # soft corners
g=curve([(0,0),(23.5,0),(26,1.5),(29,4.5),(31.6,8.5),(32.4,7.),(34,6.),(37,6.5),(39,7.),(39.4,7.),(40.4,2.),(42.6,1.),(43.4,5.),(46.5,7.),(50.5,6.),(53,5.5),(56,3.),(57,3.)])
b=curve([(0,0),(24,0),(28,3.),(31.8,7.),(33,5.),(39,5.),(40.4,0),(57,0)])                       # brightness: how much louder everything above 700 Hz gets
hi=sosfiltfilt(butter(2,700,"high",fs=SR,output="sos"),d,axis=0); o=(d+hi*(10**(b/20)-1)[:,None])*(10**(g/20))[:,None]
lim=.80; pk=np.abs(o).max(1); w=int(.005*SR); gr=np.minimum(1,lim/np.maximum(pk,1e-9)); gr=minimum_filter1d(gr,2*w+1); gr=uniform_filter1d(gr,2*w+1); o*=gr[:,None]
a,bb=int(22*SR),int(23*SR); f=np.clip((np.arange(n)-a)/(bb-a),0,1)[:,None]; o=d*(1-f)+o*f; s=slice(int(39.4*SR),int(40.4*SR)); o[s]=d[s]; e=int(.05*SR); o[s.start-e:s.start]*=(np.cos(np.linspace(0,np.pi,e))*.5+.5)[:,None]
q=np.random.default_rng(1); pcm=np.clip(np.round(o*(2**23-1)),-2**23,2**23-1).astype("<i4"); by=pcm.reshape(-1,1).view("u1").reshape(-1,4)[:,:3].tobytes(); W=wave.open("mix_b.wav","wb"); W.setnchannels(2); W.setsampwidth(3); W.setframerate(SR); W.writeframes(by); W.close()
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-7); m=o.mean(1); print([(k,round(db(m[k*SR:(k+1)*SR]))) for k in range(20,57)]); print("peak",np.abs(o).max(),"strongest limiting dB",20*np.log10(gr.min()),"unchanged to 22 s",np.abs(o[:a]-d[:a]).max(),"step at 39.4",np.abs(np.diff(m[int(39.39*SR):int(39.41*SR)])).max())
