import sys,wave,numpy as np
n,d=sys.argv[1:3]; d=float(d);bed=d>=8
with wave.open('.originals/'+n+'.wav') as w:
 assert w.getparams()[:3]==(2,2,48000)
 x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)
p=np.max(abs(x)); start=0
if not bed and p:
 start=max(0,np.where((abs(x)>p*(.08 if d<1 else .025)).any(axis=1))[0][0]-(200 if d<1 else 3000))
if len(sys.argv)>3:start=int(float(sys.argv[3])*48000)
y=np.zeros((round(d*48000),2)); a=x[start:start+len(y)-4800];y[4800:4800+len(a)]=a
for k in [1,-1]:
 z=y[4800:] if k==1 else y[4800:4800+len(a)][::-1]
 l=48 if k==1 and not bed else (12000 if n=="fish_rush_b" and k==-1 else 960)
 z[:l]*=np.linspace(0,1,l)[:,None]
rms=lambda z: np.sqrt(np.mean(z*z))
db=lambda v:round(20*np.log10(max(1e-10,v)/32768),1)
gain=min(10**(-1/20)*32768/max(1,np.max(abs(y))),32768*10**((-30 if bed else -12)/20)/max(1,rms(y) if bed else np.max(abs(y))))
y*=gain
with wave.open(n+'.wav','wb') as w:
 w.setparams((2,2,48000,0,'NONE','none'));w.writeframes(np.rint(y).astype('<i2').tobytes())
print(n,db(p),db(np.max(abs(y))),db(rms(y)),round(np.argmax(abs(y).max(1))/48000,3))
