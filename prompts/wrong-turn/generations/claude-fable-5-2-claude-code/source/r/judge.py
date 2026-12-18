# python r/judge.py film.mp4  -> checks the finished soundtrack against the picture
import sys; sys.path.insert(0,'.'); V=sys.argv[1]
import numpy as np, subprocess, sound as S
from PIL import Image, ImageDraw
S.mix('r/black.mp4','r/tmp.mp4'); fx,mu=S.mix.parts; a=S.load(V); print('length',len(a)/S.SR)
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); weak=[]
def ear(x):  # A-weighting: how loud it seems, not how much energy it has
    F=np.fft.rfft(x.mean(1)); f=np.fft.rfftfreq(len(x),1/S.SR)+1e-6; A=12194**2*f**4/((f*f+20.6**2)*np.sqrt((f*f+107.7**2)*(f*f+737.9**2))*(f*f+12194**2))*1.2589; return np.fft.irfft(F*A,len(x))
ef,em=ear(fx),ear(mu); lv=lambda x:np.sqrt(S.smooth(x*x,.08))+1e-9; ef,em=lv(ef),lv(em)
for s,t,n,g,p in S.CUES:
    i=int((S.START[s]+t)*S.SR); w=int(S.FX[n][1]*S.SR); d=20*np.log10((ef[i:i+w]/em[i:i+w]).max())
    if n!='hum' and d<4: weak.append((round(S.START[s]+t,2),n,round(d)))
print('quieter than the music:',weak)
q=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',V,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; print(' '.join(q[q.rindex('Summary'):].split()))
m=np.abs(a).max(1); print('per second:',[round(db(a[k*S.SR:(k+1)*S.SR])) for k in range(53)])
hits=[('cockpit',4.0,'slam'),('time',3.55,'tink'),('time',4.97,'yelp'),('swap',4.35,'slam'),('planet',2.03,'stab'),('planet',5.43,'sneeze'),('paper',S.LINE+6.0,'drip'),('home',.93,'flump'),('home',5.47,'ding')]
W=8; sh=Image.new('RGB',(W*170+110,len(hits)*262)); d=ImageDraw.Draw(sh)
for r,(s,t,n) in enumerate(hits):
    f0=round((S.START[s]+t)*24)-3; raw=subprocess.run(['ffmpeg','-loglevel','error','-i',V,'-vf',f"select='between(n,{f0},{f0+W-1})',scale=170:212",'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    I=np.frombuffer(raw,np.uint8).reshape(-1,212,170,3); [sh.paste(Image.fromarray(x),(110+k*170,r*262)) for k,x in enumerate(I)]
    x=a[int(f0/24*S.SR):int((f0+W)/24*S.SR)].mean(1); x=x/np.abs(x).max(); st=len(x)/(W*170)
    for c in range(W*170): v=np.abs(x[int(c*st):int((c+1)*st)+1]).max()*22; d.line([(110+c,r*262+236-v),(110+c,r*262+236+v)],fill=(120,220,160))
    d.text((6,r*262+90),f"{n}\n{S.START[s]+t:.2f} s",fill=(255,255,255))
sh.save('r/z_sync.png'); print(sh.size)
