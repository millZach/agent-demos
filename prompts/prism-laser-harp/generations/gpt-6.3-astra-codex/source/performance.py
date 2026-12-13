"""The Prism Laser Harp • single-stroke score, 40 seconds at 60 fps.
The musical timeline uses 30 ticks per second. Each tick spans two exposures.
The upper shutters are resonators. Opening one never schedules another note.
"""
from math import sin,cos,exp,sqrt,pi
FPS=30
N=1200
RATE=2
FILM_FPS=FPS*RATE
FRAMES=N*RATE
MOTION_CLOCK=tuple(f/RATE for f in range(FRAMES))
CUTS=[0]
FIRST=60
SOLO=661
LOCK=1080
TURN=957
CROSSING=(SOLO-7,SOLO+27)
PITCHES=(38,41,43,45,46,48,53,57,60,62,64,65,67,69,72,74)
# Each event is a tick, concert MIDI pitch and touch strength.
# From the ninth phrase the hands trade a bass answer and a rising treble.
BARS=[60,152,242,330,416,499,581,661,747,826,907,989,1080]
PHRASES=[
 # First question. Leave the high note sounding for a whole beat.
 [(0,38,.78),(18,57,.55),(32,62,.65),(47,69,.93),(77,65,.68)],
 [(0,46,.72),(16,53,.45),(30,60,.55),(44,67,.82),(72,65,.58)],
 [(0,41,.74),(15,60,.50),(30,69,.72),(45,72,.91),(59,69,.60),(73,65,.48)],
 [(0,48,.68),(14,67,.59),(29,64,.69),(45,62,.74),(69,60,.48)],
 # Lift into the upper gallery. A single response travels down the colours.
 [(0,38,.77),(14,57,.53),(27,62,.60),(41,65,.64),(54,69,.75),(68,74,.97)],
 [(0,46,.69),(15,53,.50),(28,69,.68),(41,72,.82),(54,69,.57),(68,67,.62)],
 [(0,41,.73),(13,60,.46),(26,64,.76),(39,62,.65),(52,60,.55),(65,53,.43)],
 [(0,57,.83),(27,60,.48),(41,64,.65),(56,67,.76),(70,64,.50)],
 # An answering second line, then an accelerando over Gm9, Bbmaj9, C and Am7.
 [(0,43,.84),(13,53,.56),(26,62,.74),(38,46,.53),(49,65,.78),(60,53,.56),(70,69,.84)],
 [(0,46,.76),(10,62,.64),(20,53,.50),(30,65,.76),(40,57,.53),(50,74,.95),(61,53,.54),(71,72,.78)],
 [(0,48,.75),(9,64,.62),(18,43,.48),(26,67,.75),(34,48,.48),(42,72,.86),(50,57,.51),(58,69,.75),(66,43,.48),(74,67,.74)],
 # The two arms play in alternation. A brief breath precedes the resolving high D.
 [(0,45,.72),(8,60,.60),(16,57,.56),(23,64,.69),(30,48,.49),(37,67,.76),(44,45,.55),
  (51,64,.60),(57,48,.55),(63,67,.77),(69,57,.61),(75,69,.91),(81,45,.54)],
 [(0,74,1.04)]
]
HANDS=[];VELOCITY={}
for start,notes in zip(BARS,PHRASES):
    for dt,n,gain in notes:
        pair=(start+dt,PITCHES.index(n))
        HANDS.append(pair);VELOCITY[pair]=gain
assert HANDS==sorted(HANDS) and min(k-j for (j,_),(k,_) in zip(HANDS,HANDS[1:]))>=6
for bank in (True,False):
    onsets=[k for k,i in HANDS if (i<8)==bank]
    assert min(b-a for a,b in zip(onsets,onsets[1:]))>=12
assert len(set(f for f,_ in HANDS))==len(HANDS)==len(VELOCITY)
NOTES=HANDS[:]
SHUTTERS=[(k,i) for k,i in HANDS if k in (484,527,540,567,607,620,633,661,760)]
GLIDE=SHUTTERS
assert (SOLO,7) in SHUTTERS
def sat(x):return min(max(x,0.),1.)
def smooth(x):
    x=sat(x)
    return x*x*(3.-2.*x)
def struck(f,k,attack=3,release=7):
    return smooth((f-k+attack)/attack)*exp(-max(0,f-k)/release)
def pulse(f,i,events=NOTES,a=3,d=6):
    return sum(struck(f,k,a,d) for k,n in events if n==i and k-a<=f<=k+7*d)
def bell(f,k,w):return exp(-((f-k)/w)**2)
def closure(f,i):
    return smooth((f-TURN-12.25*abs(i-7.5)-1.78*((i*5)%7))/22.)
def turn(f):
    return smooth((f-TURN)/(LOCK-TURN))

# Distance along the motion-control track. The centre mechanism keeps its
# live speed. More time is spent with the hands and along the marked brass rail.
from bisect import bisect_right
_PATH=[(0,0),(38,38),(60,60),(137,103),(205,124),(316,160),(368,181),(416,204),
       (484,246),(526,269),(565,285),(601,310),(628,335),(640,348),(697,405),
       (747,437),(774,452),(827,483),(908,533),(957,567),(1080,660),(1199,749)]
def route(f):
    r=_PATH
    j=max(0,min(len(r)-2,bisect_right(r,(f,float('inf')))-1))
    def slope(a):
        if a<0 or a>=len(r)-1:return 0.
        return (r[a+1][1]-r[a][1])/(r[a+1][0]-r[a][0])
    def velocity(a):
        if a in (0,len(r)-1):return slope(0 if a==0 else a-1)
        if a in (13,14):return 1.
        p,q=slope(a-1),slope(a)
        return 2*p*q/(p+q)
    w=r[j+1][0]-r[j][0];u=(f-r[j][0])/w
    return r[j][1]+smooth(u)*(r[j+1][1]-r[j][1])+w*u*(1-u)*((1-u)*velocity(j)-u*velocity(j+1))
RAIL=tuple(route(f) for f in range(N+1))
def spindle(f):
    return .26+RAIL[f]*.0108+.56*smooth((f-82)/231.)*(1.-smooth((f-402)/339.))
