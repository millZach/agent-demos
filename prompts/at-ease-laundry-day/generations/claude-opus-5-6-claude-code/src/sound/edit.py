from ears import *
def gain(x,d):
    return x*10.**(d/20)
def pk(x,d=-9):
    return gain(x,d-db(abs(x).max()))
def scale(x,r):
    return np.column_stack([np.interp(np.arange(0,len(x),r),np.arange(len(x)),v) for v in x.T])
def add(y,x,start=0,d=0):
    i=sample(start)
    if i<0:x=x[-i:];i=0
    n=min(len(y)-i,len(x))
    if n>0:y[i:i+n]+=gain(x[:n],d)
    return y
def tone(x,lo=25,hi=17000):
    n=len(x)
    f=np.fft.rfftfreq(n,1/RATE)
    h=(1+(lo/np.maximum(.01,f))**4)**-.5 * (1+(f/hi)**6)**-.5
    return np.fft.irfft(np.fft.rfft(x,axis=0)*h[:,None],n=n,axis=0)
def env(x,k):
    t,d=zip(*k)
    return x*10**(np.interp(np.arange(len(x))/RATE,t,d)[:,None]/20)
def take(n,a=0,b=100,speed=1,lo=30,hi=18000,at=.004,rel=.015):
    x=fs(read(n),a,b)
    if speed!=1:x=scale(x,speed)
    return pk(fades(tone(fades(x,at,rel),lo,hi),at,rel),0)
def deliver(name,y,duration,level=-9,folder='a'):
    z=fades(pk(pad(y,duration),level),.002,.014)
    out=ROOT/folder/(name+'.wav')
    save(out,z)
    info(str(out.relative_to(ROOT)))
def parta():
    y=take('a01_bed',lo=48,hi=11000,at=.05,rel=.07)
    rain=take('a01_bed_r',lo=120,hi=11500)
    deliver('a01_bed',add(y,rain,0,7),14,-13)
    y=pad(take('a02_roots',.235,1.485,.97,hi=10000,rel=.15),1.6)
    add(y,take('a02_roots_r',.16,1.6,.86,hi=6700,rel=.08),-.184,4)
    deliver('a02_roots',y[sample(.168):],1.6)
    y=pad(take('a03_clods_r',.09,2.8,.73,hi=8000,rel=.25),3.5)
    add(y,take('a03_clods',.325,1.33,.73,hi=3100,at=.055,rel=.11),.57,-8)
    add(y,take('a03_clods',1.93,2.9,.64,hi=4700,at=.16,rel=.25),1.79,-17)
    deliver('a03_clods',y,3.5)
    y=pad(take('a04_finger',.385,2.30,.80,hi=2400,at=.09,rel=.31),2.4)
    y=env(y,[(0,4),(1,0),(1.337,-5),(1.40,-10),(1.53,-6),(1.68,-8),(2.25,-17)])
    add(y,take('a04_finger_r',1.31,2.392,.66,hi=1100,at=.2,rel=.34),.12,-3)
    deliver('a04_finger',y,2.4)
    y=env(take('a05_water_r',hi=12500,at=.008,rel=.09),[(0,0),(.55,0),(1.1,-6),(1.65,-15),(2.35,-26)])
    deliver('a05_water',y,2.5)
    y=take('a06_landing_r',.08,.74,.86,lo=255,hi=5900)
    deliver('a06_landing',y,.8,-14)
    y=pad(take('a07_nod_r',1.08,2,.56,hi=1300,at=.28,rel=.16),2)
    add(y,take('a07_nod',.8,1.55,.95,lo=300,hi=6100,at=.04,rel=.08),1.18,-9)
    deliver('a07_nod',y,2,-14)
    y=pad(take('a08_load',.02,1.8,1.,hi=2400,rel=.14),1.8)
    y=env(y,[(0,1),(.8,-1),(1.1,-2),(1.53,-7),(1.8,-13)])
    add(y,take('a08_load_r',.36,1.8,.9,hi=2700,at=.1,rel=.16),.15,-5)
    deliver('a08_load',y,1.8,-11)
    deliver('a09_grit',take('a09_grit',hi=12000),2.5,-15)
    deliver('a10_string',take('a10_string',lo=75),4,-13)
if __name__=='__main__':parta()
