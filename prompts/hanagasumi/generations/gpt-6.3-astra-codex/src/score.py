"""Petals on the Current. Original eight-bar solo for simulated plucked guitar.
The bass, inner strings and lead are separate performances on one clock.
"""
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io.wavfile import write
S=48000; N=20*S; beat=.625
rng=np.random.default_rng(961)
U=rng.uniform
dry=np.zeros((N,2));air=dry.copy()
def filt(y,lo,hi):
    return signal.sosfilt(signal.butter(2,[lo,hi],'bandpass',fs=S,output='sos'),y,axis=0)
def place(track,y,sec,pan):
    start=max(0,int(sec*S));end=min(N,start+len(y))
    track[start:end]+=y[:end-start,None]*np.sqrt([.5-pan*.5,.5+pan*.5])
def guitar(beatno,key,vol=.65,duration=2,voice=1,bend=0):
    # Position-dependent partials of a stiff string with two decay rates.
    f=440*2**((key-69+U(-.018,.018))/12)
    pan=[-.225,-.36,.185][voice]+U(-.04,.04)
    sec=beat*beatno+.036+U(-.009,.009)+.014*np.sin(2.72*beatno)
    t=np.arange(int((duration+.14)*S))/S
    pick=U(.143,.232) if voice!=2 else U(.119,.183)
    speed=1+.00014*np.sin(31*t+U(0,6))+.00069*np.sin(26*t)*(1-np.exp(-3*t))*(voice==2)
    speed+=.0037*np.exp(-44*t)+bend*.0594*np.exp(-t*27)
    phase=2*np.pi*f*np.cumsum(speed)/S
    wave=np.zeros_like(t)
    brightness=[.78,.69,1.][voice]*U(.86,1.14)
    stiff=U(.000025,.000082)
    for i in range(1,min(40,int(12600/f))):
        hz=f*i
        body=1+sum(a*np.exp(-((hz-b)/c)**2) for a,b,c in [(.88,99,13),(.63,194,25),(.61,286,41),(.23,389,39),(.52,506,38),(.41,830,148),(.19,1840,270)])
        level=np.sin(np.pi*i*pick)*body*(1-np.exp(-hz/92))/(i**1.26)
        level*=np.exp(-hz/(5060*brightness))*(.83+.17*np.cos(hz*.0057))
        rate=(1.01+hz*.00125+i*.119)*U(.86,1.05)
        p=phase*i*np.sqrt(1+stiff*i*i)+U(-.27,.27)
        y=.684*np.sin(p)+.316*np.sin(p+t*(.34+i*.184)*np.pi+.6)
        wave+=level*y*(.59*np.exp(-rate*t)+.41*np.exp(-rate*2.9*t))
    wave*=1-np.exp(-t*660)
    wave*=np.exp(-np.clip(t-duration,0,None)*43)
    # Nail attack, quiet fingertip noise, and soundboard modes.
    attack=filt(rng.normal(size=len(t)),780,6200)*np.exp(-t*161)*.081
    wood=sum(np.sin(2*np.pi*k*t+U(-1,1))*np.exp(-t*d) for k,d in [(102,31),(191,27),(268,32),(355,53),(489,61)])*.032
    y=wave+attack+wood
    y/=np.sqrt(np.mean(y[:4400]**2))+.019
    place(dry,y*vol*.137,sec,pan)
# Drop D. Thumb and fingers play arpeggiated open fifths, leaving room for the high answer.
for j,(bass,mid,high,alt) in enumerate([
 (38,45,50,57),(34+12,53,57,62),(43,50,53,58),(45,52,57,64),
 (38,45,53,57),(46,53,57,62),(43,50,53,57),(38,45,50,57)]):
    b=4*j
    guitar(b,bass,.78 if j!=7 else .91,2.24,0)
    guitar(b+.51,mid,.44,1.26,1)
    guitar(b+1.02,high,.41,1.46,1)
    if j==7:
        guitar(b+1.12,alt,.44,1.59,1)
        continue
    if j in (1,2,5,6):guitar(b+1.52,alt,.34,.89,1)
    guitar(b+2.01,mid if j!=3 else 45,.49,1.21,0)
    guitar(b+2.49,high,.385,.81,1)
    if j not in (0,4):guitar(b+3.01,alt,.27,.8,1)
    if j in (0,1,3,4,6):guitar(b+3.52,mid,.325,.43,1)
# D-E-F-A-B flat melody. Anticipations, grace notes and a return to the open tonic.
lead=[
(.06,69,.9,1.1,0),(1.53,70,.49,.24,0),(1.99,69,.73,.69,.21),(3.04,65,.76,.86,0),
(4.02,64,.78,.71,.18),(5.01,62,.71,1.4,0),(6.57,57,.49,.64,0),
(7.06,62,.8,.76,-.46),(8.03,65,.68,.83,0),(9.47,64,.57,.41,0),
(10.12,62,.65,.84,0),(11.32,58,.38,.17,0),(11.56,57,.59,.48,.28),
(12.04,64,.76,.85,0),(13.45,65,.62,.42,-.34),(14.04,69,.87,1.04,0),
(15.42,70,.55,.33,0),(15.94,69,.75,.52,.17),(16.54,65,.64,.51,0),(17.1,64,.61,.62,0),
(18.05,62,.72,.81,-.2),(18.82,69,.47,.22,0),(19.08,74,.93,1.33,-.53),
(20.55,76,.62,.45,0),(21.05,77,.75,.96,-.24),(22.54,76,.68,.46,.13),
(23.06,74,.8,1.14,0),(24.51,70,.51,.43,0),(25.04,69,.79,.93,-.1),
(26.06,65,.62,.68,0),(27.05,64,.59,.54,0),(27.77,65,.38,.17,0),
(28.03,62,.83,2.31,.39),(29.15,69,.43,1.6,0),(29.27,74,.38,1.45,0)]
for b,k,v,l,s in lead:guitar(b,k,v,l,2,s)
# Reflections with independent early taps and a diffuse tail
for c in range(2):
    t=np.arange(2*S)/S
    h=filt(rng.normal(size=len(t)),95,5700)*np.exp(-3.4*t)*(1-np.exp(-42*t))
    h*=.226/np.linalg.norm(h)
    for dt,amp in [(.019,.077),(.041,.085),(.078,.071),(.167,.052),(.321,.044)]:
        h[round(S*(dt+U(-.002,.003)))]+=amp
    wet=signal.fftconvolve(dry[:,c]*.68+dry[:,1-c]*.32,h)[:N]
    dry[:,c]+=wet
    # The low wash of the falls rises and recedes at each cut.
    t=np.arange(N)/S
    gain=np.interp(t,[0,3.6,4.6,8.5,10,12,15,16,20],[.8,1,.48,.57,.5,.22,.28,.69,.6])
    air[:,c]=gain*(filt(rng.normal(size=N),128,1180)*.024+filt(rng.normal(size=N),2250,5800)*.004)
    air[:,c]*=1+.102*np.sin(t*3.2+c)+.128*np.sin(t*1.55)
# Small wavelets at the oar.
for j in range(29):
    t=np.arange(int(S*.22))/S
    freq=U(289,1360);x=np.sin(2*np.pi*freq*(t+t*t*U(.6,3.8)))*np.exp(-t*U(18,61))*np.minimum(1.,t/.003)
    place(air,x*U(.0019,.0069),U(4.4,9.5),U(-.83,.85))
x=filt(dry+air,47,14600)
x=np.tanh(x*1.74)
x*=.9/np.max(np.abs(x))
x[:132]*=np.linspace(0,1,132)[:,None]
x[-S:]*=(.5+.5*np.cos(np.linspace(0,np.pi,S)))[:,None]
write('current.wav',S,(x*32767).astype(np.int16))
