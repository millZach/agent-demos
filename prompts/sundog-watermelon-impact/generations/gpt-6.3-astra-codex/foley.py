"""All-original stereo foley. No samples or synthesizer presets."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d,gaussian_filter1d
import json,subprocess,sys,re,math
import cv2
cv2.setNumThreads(2)
S=48000
N=20*S
t=np.arange(N)/S
rng=np.random.default_rng(322902)
rand=rng.uniform
pi=np.pi
room=np.zeros((N,2))
mix=np.zeros_like(room)
def band(x,lo,hi,degree=2):
    return signal.sosfilt(signal.butter(degree,[lo,hi],btype='bandpass',fs=S,output='sos'),x)
def tex(n,lo,hi):
    x=band(rng.standard_normal(n),lo,hi)
    return x/(np.std(x)+1.e-8)
def ramp(u):
    a=np.clip(u,0,1)
    return a*a*(3-2*a)
def gate(x,i,o):
    return ramp(x/i)*ramp((x[-1]-x)/o)
def lay(at,x,pan=0.,level=1.,send=.0):
    pos=max(0,int(at*S))
    n=min(len(x),N-pos)
    if n<1:return
    pan=np.clip(pan,-1,1)
    sig=np.asarray(x[:n,None])*np.array([np.sqrt(.5-.5*pan),np.sqrt(.5+.5*pan)])*level
    mix[pos:pos+n]+=sig
    room[pos:pos+n]+=sig*send
def sound(at,dur,lo,hi,vol,attack,decay,pan,send=.1):
    x=np.arange(int(S*dur))/S
    env=ramp(x/attack)*np.exp(-x/decay)*ramp((dur-x)/min(.028,dur/3))
    lay(at,tex(len(x),lo,hi)*env,pan,vol,send)
def pulse(at,dur,first,last,vol,rate,pan=0,send=.1,rough=.1):
    x=np.arange(int(S*dur))/S
    freq=first*(last/first)**(1-np.exp(-4*x/dur))
    phi=2*pi*np.cumsum(freq)/S
    env=ramp(x/.0017)*np.exp(-x/rate)*ramp((dur-x)/min(.019,dur/4))
    grain=(1+rough*tex(len(x),36,151))
    a=(np.sin(phi)+.16*np.sin(phi*2.019))*env*grain
    lay(at,a,pan,vol,send)
# A dry, stereophonic breeze. The treble recedes once the world slows down.
air=np.interp(t,[0,1,2.6,3.4,5.43,5.63,7.4,11.21,14,14.67,16.9,19.67,20],[.94,1.22,.92,.53,.46,.34,.18,.14,.23,.58,.93,.79,.48])
for k,pan in enumerate([-.84,.78,.025]):
    mod=np.interp(t,np.linspace(0.,20.,48),rand(.21,1.14,48))
    breath=.76+.23*np.sin(2*pi*(.27*t+.03*np.sin(1.3*t))+k*2.2)
    x=tex(N,76,269)*.054+tex(N,230,690)*.023+tex(N,975,4560)*.0086+tex(N,46,118)*.013
    lay(0,x*mod*air*breath,pan,.69)
    lay(0,tex(N,493,576)*air*mod**2,pan,.0055)
for i in range(113):
    u=rand(0,20)
    if 5.37<u<15.9:continue
    sound(u,rand(.013,.134),1481,rand(4356,9436),rand(.0011,.0124),.002,rand(.005,.033),rand(-1,1),.02)
# A distant cicada, carried across the opening and closing environments.
for tim in [.37,1.11,1.81,16.64,17.59,18.33]:
    n=int(rand(.22,.61)*S);x=np.arange(n)/S
    y=tex(n,4048,4278)*(.45+.55*np.sin(2*pi*x*(32+.77*np.sin(x*7))))*gate(x,.14,.11)
    lay(tim,y,.67,.0036,.14)
# Cloth and a slow breath behind fabric.
for at,duration,level in [(3.19,.87,.048),(4.067,1.177,.052)]:
    n=int(duration*S);x=np.arange(n)/S
    env=gate(x,.37,.45)*(.944+.056*np.sin(23*x+.7))
    y=(.36*tex(n,217,353)+.33*tex(n,566,840)+.24*tex(n,1082,2560)+.137*tex(n,3348,5249))
    y*=1+.036*tex(n,8,47)
    lay(at,y*env,-.14,level,.055)
    for k in range(21):
        sound(at+rand(.05,duration*.83),rand(.041,.13),1691,6600,rand(.0007,.0055),.007,.029,rng.uniform(-.51,.17),.04)
# Transients and low-frequency bloom. Broad reflections travel across the stereo image.
T=5.488
sound(T,.095,1719,14600,1.25,.00014,.008,.035,.64)
sound(T+.002,.193,238,4831,1.05,.0006,.031,.136,.68)
sound(T+.005,.417,61,326,.897,.0026,.095,.077,.72)
pulse(T+.004,.93,156,35,.993,.229,.024,.58,.22)
pulse(T+.018,1.237,75,33,.803,.336,-.043,.55,.09)
sound(T+.07,1.79,41,266,.354,.027,.409,-.09,.4)
for dt,vol,pan in [(.064,.43,-.51),(.119,.351,.41),(.271,.297,-.73),(.477,.22,.66),(.763,.128,.26),(1.294,.067,-.42),(1.847,.033,.67)]:
    sound(T+dt,.457,78,1530/(1+dt*2),vol,.002+dt*.015,.067+dt*.09,pan,.41)
    pulse(T+dt,.45,109,46,vol*.71,.155,pan,.18)
# Macro flight with a changing, unpitched spectral center and infrasonic air pressure.
for i,pan in enumerate([-.69,.57]):
    length=8.63;n=int(length*S);x=np.arange(n)/S
    envelope=gate(x,.77,.75)*(.7+.19*np.sin(x*2.42+i*.71)+.126*np.sin(.58*x+2))
    e=np.interp(x,[0,.6,2.4,4.6,5.8,6.5,7.4,8.63],[.62,1.06,1.44,.99,1.34,.45,.28,.52])
    sig=.083*tex(n,35,96)+.081*tex(n,109,231)+.024*tex(n,384,681)+.014*tex(n,670,2237)
    sig*=1+.15*np.sin(x*5+1.2*np.sin(x*1.46))
    lay(5.48,sig*envelope*e,pan,.923,.27)
    for j in range(8):
        u=rand(6.17,11.21)
        sound(u,rand(.23,.7),95,rand(424,1543),rand(.025,.039),.119,.21,pan,.3)
# The slow tearing fibers anticipate the liquid release.
pulse(11.559,1.23,117,28,.547,.286,-.137,.42,.24)
sound(11.58,.407,174,2658,.199,.0019,.035,-.24,.39)
for j in range(63):
    u=rand(11.62,13.893)
    sound(u,rand(.044,.22),rand(113,441),rand(1197,4988),rand(.005,.062),.001,rand(.005,.026),rand(-.49,.41),.37)
    if j%5==0:
        pulse(u,.126,rand(160,356),rand(64,126),rand(.021,.098),.029,rand(-.63,.63),.22)
pulse(13.604,.37,162,52,.271,.084,.45,.27)
sound(13.631,.459,173,1377,.183,.009,.128,.32,.28)
# Folded wet membrane and deep hollow thump, then expanding bubbles.
b=13.985
pulse(b,.774,189,39,.92,.155,-.045,.416,.29)
sound(b,.71,64,336,.608,.003,.111,.097,.45)
sound(b+.017,.55,248,3761,.418,.004,.102,-.04,.42)
sound(b+.04,.75,1329,9561,.228,.006,.135,.073,.3)
sound(b+.084,1.28,421,2630,.124,.027,.245,-.15,.19)
for j in range(224):
    u=b+min(1.54,rng.exponential(.318))
    v=rand(254,1773);pan=rand(-.87,.87)
    pulse(u,rand(.019,.086),v,v*rand(1.17,1.97),rand(.009,.077),rand(.006,.023),pan,.103,.163)
    sound(u,.061,756,rand(2005,7728),rand(.012,.062),.001,.011,pan,.14)
# Ground contacts come from the exact fruit simulation cache.
hits=np.loadtxt('patter.csv',delimiter=',')
for frame,kind,radius,pos in hits:
    u=(frame-1)/30+rand(-.013,.016)
    pan=np.clip(pos*.33,-.85,.85)
    if kind==0:
        pulse(u,.134,rand(151,253),rand(74,112),rand(.041,.108),.039,pan,.15,.334)
        sound(u,.126,195,1943,.051,.001,.023,pan,.17)
    elif kind==1:
        sound(u,.112,164,2756,rand(.012,.044),.0019,.033,pan,.087)
        pulse(u,.116,rand(201,365),92,rand(.016,.068),.022,pan,.07,.22)
    elif kind==2:
        sound(u,.024,2115,6812,.0109,.0003,.005,pan,.17)
    else:
        sound(u,.054,895,rand(2638,4487),rand(.003,.012),.001,.008,pan,.09)
# Late clatter, glancing seeds and isolated drips.
for j in range(56):
    u=15.25+min(2.56,rng.exponential(.733))
    sound(u,.073,172,rand(725,4421),rand(.003,.026),.0019,.013,rand(-.79,.76),.21)
for u in [15.84,16.47,17.32,18.28,18.486,19.041]:
    pulse(u,.064,rand(510,765),rand(876,1453),.025,.009,rand(-.27,.31),.071)
    sound(u,.073,745,2915,.029,.0008,.011,rand(-.315,.32),.094)
# A wide, dark diffuse tail, generated with a decorrelated noise impulse.
for ch in range(2):
    n=int(3.86*S);x=np.arange(n)/S
    ir=(tex(n,77,957)*np.exp(-x/.617)+tex(n,1301,5920)*np.exp(-x/.213)*.53)*ramp((x-.054)/.081)
    ir=ir/np.sqrt((ir**2).sum())
    wet=signal.fftconvolve(room[:,ch],ir)[:N]
    mix[:,ch]+=wet*.119
    mix[:,ch]=band(mix[:,ch],26,17516)
# A linked soft-knee dynamics stage keeps transients while retaining the desert floor.
peak=maximum_filter1d(np.max(np.abs(mix),axis=1),size=2191)
gain=np.minimum(1,(.327/np.maximum(.001,peak))**.48)
gain=np.interp(t,np.arange(0,N,48)/S,gaussian_filter1d(gain[::48],7.18))
mix=np.tanh(mix*gain[:,None]*2.14)*.905
mix*=gate(t,.07,.365)[:,None]
wavfile.write('unmastered.wav',S,mix.astype('f'))
def measure(src,af):
    p=subprocess.run(['ffmpeg','-nostats','-hide_banner','-i',src,'-af',af,'-f','null','-'],capture_output=True,text=True,check=True)
    m=json.loads(p.stderr[p.stderr.rfind('{'):p.stderr.rfind('}')+1])
    print(src,m,flush=True)
    return m
req='loudnorm=I=-16:TP=-1.55:LRA=15'
meter=measure('unmastered.wav',req+':print_format=json')
args=':'.join(f'{dst}={meter[src]}' for dst,src in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')])
subprocess.run(['ffmpeg','-loglevel','error','-y','-i','unmastered.wav','-af',req+':'+args+':linear=true','-ar','48000','-c:a','pcm_s24le','sound.wav'],check=True)
result=measure('sound.wav',req+':print_format=json')
Path('master-loudness.json').write_text(json.dumps(result,indent=2))
S,x=wavfile.read('sound.wav')
x=x.mean(axis=1)/2147483648.
freq,times,z=signal.stft(x,S,nperseg=4096,noverlap=3584)
bands=np.geomspace(35,17400,500)
db=20*np.log10(np.abs(z)+1.e-9)
f=np.stack([np.interp(bands,freq,col) for col in db.T],axis=1)[::-1]
p=np.clip((f+95)/82,0,1)
colors=np.array([[5,4,9],[39,19,59],[101,29,82],[207,56,58],[249,129,49],[254,243,165],[255,255,255]])
img=np.stack([np.interp(p,np.linspace(0,1,len(colors)),col) for col in colors.T],axis=2)
img=cv2.resize(np.uint8(img),(1600,500),interpolation=cv2.INTER_AREA)
for j in range(20):
    x=80*j
    img[-(17 if j%5==0 else 6):,x:x+2,:]=[238,231,212]
cv2.imwrite('spectrogram.png',img[:,:,::-1])

