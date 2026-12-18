# python r/hear.py  -> pictures and numbers for the music and the remade effects
import sys; sys.path.insert(0,'.')
import numpy as np, sound as S
from PIL import Image, ImageDraw
def panel(n,a,w,h):
    x=a.mean(1); p=np.abs(x).max()+1e-9; x=x/p; N=1024; H=max(1,(len(x)-N)//w)
    F=np.array([np.abs(np.fft.rfft(x[i*H:i*H+N]*np.hanning(N))) for i in range(w)]).T; fr=np.geomspace(2,N//2-1,h-50).astype(int); G=np.uint8(np.clip((20*np.log10(F[fr][::-1]/F.max()+1e-5)+80)/80*255,0,255))
    im=Image.new('L',(w,h)); im.paste(Image.fromarray(G),(0,50)); d=ImageDraw.Draw(im); s=len(x)//w
    for i in range(w): v=np.abs(x[i*s:(i+1)*s]).max(); d.line([(i,34-v*16),(i,34+v*16)],fill=220)
    d.text((3,1),f"{n} {len(a)/S.SR:.1f}s {20*np.log10(p):.0f}dB",fill=255); return im
m=S.load(S.file_for('music',S.music_body())); im=panel('music',m,1600,430); d=ImageDraw.Draw(im)
for n,a,b,*_ in S.MUSIC: x=int(a/S.END*1600); d.line([(x,50),(x,430)],fill=255); d.text((x+4,54),n,fill=255)
sh=Image.new('L',(1600,600)); sh.paste(im,(0,0)); [sh.paste(panel(n,S.load(S.file_for(n,S.fx_body(n))),312,160),(i*320,438)) for i,n in enumerate(('tink','nudge','flump','plops','drum'))]; sh.save('r/z_mus.png')
x=m.mean(1)
for n,a,b,*_ in S.MUSIC:
    s=x[int(a*S.SR):int(b*S.SR)]; F=np.abs(np.fft.rfft(s))**2; f=np.fft.rfftfreq(len(s),1/S.SR); o=np.maximum(0,np.diff(S.smooth(s**2,.02)[::480])); 
    print(f"{n:15s} level {10*np.log10((s**2).mean()):6.1f} dB  brightness {np.sqrt((F*f*f).sum()/F.sum()):6.0f} Hz  low {F[f<200].sum()/F.sum():.2f}  mid {F[(f>=200)&(f<2000)].sum()/F.sum():.2f}  high {F[f>=2000].sum()/F.sum():.2f}")
