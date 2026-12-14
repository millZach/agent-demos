"""Centre line in racing coordinates, steering, wheel travel and timing."""
from math import pi,cos,sin,atan2,hypot
import numpy as np

# Metres at full scale. One unit is a decimetre on the workbench.
T=np.array([25.,26.,27.6,29.4,30.8,31.55,32.35,33.3,34.45,35.7,37.4,39.3,40.3])
SPEED=np.array([27.46,31.,42.,53.,61.,63.,42.,37.,39.,49.,61.,72.,76.])
DIST=np.r_[0,np.cumsum(.5*np.diff(T)*(SPEED[1:]+SPEED[:-1]))]
def travel(t):
    j=min(len(T)-2,max(0,np.searchsorted(T,t)-1))
    u=t-T[j]
    return DIST[j]+SPEED[j]*u+.5*(SPEED[j+1]-SPEED[j])*u*u/(T[j+1]-T[j])

def race_time(t):
    # Roll gently down to the finish photograph. Stop physical motion
    # while the operator continues to press in and the gold rule registers.
    a=39.143;w=.246;tail=.091;ease=.140
    last=39.291378376666664
    slow=(last-a-.5*w)/(.5*w+tail+.5*ease)
    if t<=a:return t
    v=min(t-a,w)
    k=min(ease,max(0.,t-a-w-tail))
    return a+.5*(1.+slow)*v+.5*(1.-slow)*w/pi*sin(pi*v/w)+slow*(min(tail,max(0.,t-a-w))+.5*(k+ease/pi*sin(pi*k/ease)))

def smooth(a,b,t):
    s=np.clip((t-a)/(b-a),0,1)
    return s*s*(3-2*s)
def hermite(points,t):
    i=max(0,min(len(points)-2,sum(t>=p[0] for p in points)-1))
    a,b,c,d=(points[max(0,min(len(points)-1,k))] for k in [i-1,i,i+1,i+2])
    h=c[0]-b[0]
    u=max(0,min(1,(t-b[0])/h))
    def slope(a,b,c):
        if c==b or a==b:return 0
        r=(b[1]-a[1])/(b[0]-a[0])
        s=(c[1]-b[1])/(c[0]-b[0])
        return 2*r*s/(r+s) if s*r>0 else 0
    return b[1]+(c[1]-b[1])*u*u*(3-2*u)+u*h*(1-u)*((1-u)*slope(a,b,c)-u*slope(b,c,d))

# Straight, braking zone, a left-hand bend with clothoid entry/exit, then the pits.
ds=.12
grid=np.arange(-1250,8001)*ds
bend_in,bend_out=travel(32.12),travel(35.41)
bend=smooth(bend_in-19,bend_in+19,grid)*(1.-smooth(bend_out-26,bend_out+26,grid))
heading=.0129-.042*smooth(104,254,grid)+np.cumsum(bend)*(ds/94.)
def integrate(unit):
    arr=np.r_[0,np.cumsum(.5*(unit[:-1]+unit[1:])*ds)]
    return arr-arr[1250]
xx=integrate(-np.cos(heading))-37.508
yy=integrate(-np.sin(heading))+.333
def road(x,y=0.,z=0.):
    k=float(np.interp(x,grid,heading))
    return (float(np.interp(x,grid,xx))-y*sin(k),float(np.interp(x,grid,yy))+y*cos(k),z)
def tangent(x):return float(np.interp(x,grid,heading))

# The red car initially trails. The azure, green and amber cars have
# separate accelerations, brake markers, lines and slipstream runs.
TEAMS=[('VELA','27'),('LYRA','16'),('NORI','08'),('SOLIS','44')]
ahead=[
    [(25,0),(41,0)],
    [(24,6.67),(27.21,6.14),(28.44,3.17),(29.44,-1.34),(30.48,-7.51),(32.16,-10.19),(34.1,-10.61),(35.8,-14.61),(38.53,-22.),(40.3,-23.6)],
    [(24,15.),(27.2,14.1),(29.74,9.94),(30.67,7.17),(31.91,5.9),(32.73,3.57),(33.54,.32),(34.59,-1.62),(35.94,-6.87),(37.38,-12.04),(40.4,-14.05)],
    [(24,22.),(27.2,21.9),(29.8,17.38),(31.73,13.24),(33.47,10.51),(35.03,8.12),(36.29,5.52),(37.46,2.4),(38.41,1.007),(39.243,-.512),(40.43,-2.91)]]
lane=[
    [(25,0),(26.6,.153),(28.32,-.371),(29.72,-1.07),(31.18,1.248),(31.83,.342),(32.88,-2.34),(33.777,-4.692),(34.39,-4.11),(35.47,-1.165),(36.03,.079),(36.98,-1.636),(38.88,-1.83),(40.37,-1.474)],
    [(24,3.59),(28.95,3.42),(30.,2.74),(31.33,4.21),(32.4,3.11),(33.98,-2.74),(34.84,-3.5),(36.34,.55),(37.51,3.44),(40.2,1.98)],
    [(24,-2.98),(27.29,-2.371),(29.32,-1.317),(30.48,.645),(31.744,3.81),(32.81,.664),(33.873,-2.056),(34.649,-1.046),(35.64,2.329),(36.73,3.706),(38.62,1.53),(40.2,-.937)],
    [(24,.76),(28.05,1.456),(31.57,4.29),(32.63,.17),(33.61,-4.14),(34.313,-3.085),(35.53,1.63),(36.21,3.24),(37.05,1.428),(38.56,1.25),(40.3,1.46)]]
def station(i,t):
    # Keep the blue car's shadow beyond the top of the frame when the
    # track opens. It closes the additional two metres before the first pass.
    prelude=2.442*(1.-smooth(26.567,27.968,t)) if i==1 else 0.
    return travel(t)+hermite(ahead[i],t)+prelude,hermite(lane[i],t)
def track(i,t):
    return road(*station(i,t))
def bearing(i,t):
    a=track(i,t-.002);b=track(i,t+.002)
    return atan2(a[1]-b[1],a[0]-b[0])
def pose(i,t):
    p=track(i,t);k=bearing(i,t)
    return p[0],p[1],k
def at(p,x,y):
    a,b,k=p
    return (a+x*cos(k)-y*sin(k),b+x*sin(k)+y*cos(k))
def steer(i,t,y):
    u=t-.019;v=t+.019
    p=pose(i,u);q=pose(i,v)
    rate=(q[2]-p[2])/max(.001,hypot(q[0]-p[0],q[1]-p[1]))
    return atan2(3.51*rate,1+y*rate)
FINISH=travel(39.273)+2.65+.488
def outline(p):
    return np.array([at(p,x,y) for x,y in ((-2.704,-1.056),(-2.704,1.056),(2.53,1.056),(2.53,-1.056))])
def separate(a,b):
    n=np.vstack([a[1]-a[0],a[2]-a[1],b[1]-b[0],b[2]-b[1]])
    n/=np.linalg.norm(n,axis=1)[:,None]
    va=a@n.T;vb=b@n.T
    return float(np.maximum(va.min(0)-vb.max(0),vb.min(0)-va.max(0)).max())
def inspect():
    samples=np.arange(25,40.003,1/120)
    values=np.array([[pose(i,t) for i in range(4)] for t in samples])
    gaps={}
    for row,t in zip(values,samples):
        for i in range(4):
            for j in range(i+1,4):
                key=(i,j)
                gaps[key]=min(gaps.get(key,(1e3,0)),(round(separate(outline(row[i]),outline(row[j])),3),round(float(t),3)))
    speed=np.linalg.norm(np.diff(values[:,:,:2],axis=0),axis=2)*120
    yawrate=np.abs(np.diff(values[:,:,2],axis=0))*120
    side=np.array([[abs(l-station(i,t)[1]) for i in range(4)] for t in samples for l in [0.0]])
    print("Final exposure",race_time(40-1/60),[travel(race_time(40-1/60))-station(j,race_time(40-1/60))[0] for j in range(4)])
    print("Finish",round(FINISH,3),"m. Tightest body clearances (metres,seconds)",gaps)
    print("km/h",(speed.min(0)*3.6).round(1),(speed.max(0)*3.6).round(1))
    print("Max lateral acceleration g",(speed*yawrate/9.81).max(0).round(2),"max line offset",side.max(0).round(2))
    print("Corner entry/exit",bend_in,bend_out,"position",road(FINISH))
    for t in (25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,39.273,40):
        print(t,round(travel(t),1)," ".join('%+.1f/%+.1f'%(station(i,t)[0]-travel(t),station(i,t)[1]) for i in range(4)))
    assert min(g[0] for g in gaps.values())>.075
if __name__=='__main__':inspect()
