"""Step 3. Run python -B plan_camera.py to write and check camera.json. Use --check for read-only validation. NumPy only."""
import json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
# t, xyz, aim xyz, lens. Yaw and tilt splined separately from focus distance.
KEYS = """
0     6.1       -1.5      8.28      4.9       -0.6      8.53      39
0.65  5.15      -1.61     8.4       3.3       -0.6      8.53      37
1.5   3.65      -1.64     8.5       2         -0.6      8.55      48
1.95  2.92      -1.77     8.49      1.07      -0.6      8.58      43
2.7   0.1       -2.5      8.54      -7        0         8.87      40
3.6   -3.35     -5.95     9.62      -12       0         9         55
4.1   -3.65     -10.99    11.79     -12       0         9.2       40
5     -0.74     -21.15    17.35     -10.5     0         10.14     27
6.4   7.27      -36.07    24.29     -6.02     0         10.1      18.1
7.35  13.16     -45.37    27.35     -1.46     0         9.57      17.3
8     16        -47.84    27.9      -0.64     0         9.5       18.2
8.65  16.15     -44.71    26.75     0.65      0         9.6       17.45
9.5   13.76     -35.62    22.97     5.8       0         9.87      18.7
10.5  10.97     -23.91    17.25     11.5      -1        9.2       26
11.65 9.42      -10.91    11.58     13.3      -2        8.51      35
12.4  9.85      -6.05     9.54      13.42     -2.55     8.34      36
13    10.35     -5.26     8.6       13.16     -2.15     8.29      30
13.6  10.64     -4.79     8.45      12.2      -1.45     8.53      32
14.3  10.78     -4.12     8.54      10.8      -0.6      8.84      58
15    10.69     -3.58     8.72      10.45     -0.6      8.87      74
15.5  10.51     -3.59     8.94      9.96      -0.97     8.83      64
16    10.11     -4.4      9.52      8.74      -1.9      9.37      43
17    7.17      -8.5      10.87     3.25      -5.52     10.61     31
18    1.55      -13.62    10.65     -4        -9.78     13.09     43
19    -4.2      -18.27    10.42     -11.1     -14.2     15.87     67
19.5  -6.35     -20.7     10.52     -13.4     -16.8     16.31     69
20    -8.43     -24.6     10.74     -15.07    -19.13    15.74     43
20.7  -10.65    -28.9     10.96     -16.95    -23.13    11.63     20
21.4  -12.55    -30.05    11.48     -17.48    -24.83    11.65     22.8
22.25 -14.1     -29.82    12.11     -17.82    -25.83    12.88     51
23    -14.8     -29.5     12.39     -18       -26       12.86     72
23.65 -14.95    -29.35    12.35     -18       -26       12.87     71
24.3  -14.67    -29.2     12.64     -17.83    -25.62    13.05     55
25    -13.55    -28.84    13.56     -17.38    -23.01    13.24     33
25.9  -11       -27.42    14.43     -14.05    -17       12.91     24
26.7  -9.53     -24.26    14.86     -5.45     -3.3      13.78     20
27.6  -6.94     -19.59    15.38     15        5         20.25     37
28.5  -5.11     -15.85    15.64     19.5      6.8       21.5      81
29.15 -4.8      -14.1     15.37     19.5      6.05      21.5      73
30    -4.65     -13.8     14.1      11.6      1         13.84     29
31    -4.08     -15.82    12.74     -0.37     0         11.32     18
31.6  -3.4      -16.18    12.95     0.6       0         11.45     18
32.3  -1.5      -14.6     14.2      6         1         12.2      24
33.25 1.94      -9.69     15.88     19.5      6         21.5      54
34.3  4.83      -4.86     16.68     19.5      5.7       21.5      109
35    5.53      -3.46     17.01     19.5      5.95      21.5      137
35.7  5.23      -3.25     17        19.5      6.55      21.5      119
36.5  3.27      -4.17     16.06     15.2      8.3       17.35     53
37.35 -1.74     -7.73     14.36     8         10        9.58      23
38.25 -6.66     -10.25    12.19     -3.58     1.7       10.81     16
38.85 -6.71     -9.49     11.35     -2.25     2.3       10.1      21
39.55 -4.89     -6.14     10.5      -0.66     1.93      9.57      35
40.35 -2.64     -2.13     9.94      -1.71     0.47      9.55      59
41    -2.18     -0.95     9.76      -1.8      0.3       9.52      70
41.65 -2.12     -0.83     9.73      -1.8      0.3       9.52      68
42.3  -2.03     -1.16     9.76      -1.94     0.23      9.51      55
43.25 -1.95     -2.11     9.85      -2.4      -0.31     9.47      37
44.2  -1.84     -2.65     9.8       -2.45     -0.5      9.29      42
45.25 -1.71     -2.49     9.59      -2.44     -0.57     9.105     54
46.35 -1.58     -1.98     9.44      -2.4      -0.6      9.065     70
47    -1.32     -1.72     9.35      -2.4      -0.6      9.04      70
47.55 -0.8      -1.65     9.4       -2.4      -0.6      9.055     69
48.35 1.05      -1.59     9.66      -2.4      -0.6      9.05      52
49    3.45      -1.05     10.22     -2.4      -0.6      9.02      39
50    6         3.2       10.94     -2.4      -0.6      8.78      34
51    5.62      7.61      11.32     -1.2      0.2965    9.5207    49
51.8  4.01      9.46      11.96     -0.99     0.7997    10.1066   57
52.3  3.66      8.56      13.62     1.5809    -1.2215   11.3113   39
52.85 3.99      6.32      16.13     5.7265    -3.5281   12.3912   24
53.5  4.82      3.12      15.94     10.6979   -4.9702   10.6229   27
54.15 5.45      0.17      13.9      14.1962   -4.6781   8.5829    39
54.72 6.13      -1.23     12.83     15.9115   -3.3091   8.6879    41
55.15 6.98      -1.08     12.96     16.9785   -1.2545   10.1303   32
55.65 8.51      0.47      14.84     18.3263   2.3781    14.6654   26
56.3  10.35     2.97      18.57     19.6218   6.7161    20.8787   39
56.8  11.45     4.53      20.59     19.5      7         21.5      57
57.4  12.76     5.73      21.97     19.5      7         21.5      88
58    13.55     6.1       22.27     19.5      7         21.5      112
58.65 14.15     6.2       22.22     19.5      7         21.5      103
59.35 14.7      6.29      22.18     19.5      7         21.5      98
60    15.06     6.35      22.14     19.5      7         21.5      94
"""
def spline(t, values, at):
    # Natural cubic. Tridiagonal solve, independently per channel.
    t=np.asarray(t,float)
    v=np.asarray(values,float)
    h=np.diff(t)[:,None]
    m=np.zeros_like(v)
    c=np.zeros(len(v))
    slopes=np.diff(v,axis=0)/h
    for i in range(1,len(v)-1):
        diag=2*(h[i-1]+h[i])-h[i-1]*c[i-1]
        c[i]=h[i,0]/diag[0]
        m[i]=(6*(slopes[i]-slopes[i-1])-h[i-1]*m[i-1])/diag
    for i in range(len(v)-2,0,-1):
        m[i]-=c[i]*m[i+1]
    j=np.clip(np.searchsorted(t,at,side='right')-1,0,len(v)-2)
    f=(at-t[j])[:,None]/h[j]
    g=1-f
    return (g*v[j]+f*v[j+1]+((g**3-g)*m[j]+(f**3-f)*m[j+1])*(h[j]**2)/6)
def from_text(string):
    return np.array([list(map(float,row.split())) for row in string.splitlines() if row.strip()])
def norm(x):
    return np.linalg.norm(x,axis=-1)
def base_path(at):
    k=from_text(KEYS)
    delta=k[:,4:7]-k[:,1:4]
    distance=norm(delta)
    yaw=np.unwrap(np.arctan2(delta[:,1],delta[:,0]))
    tilt=np.arcsin(delta[:,2]/distance)
    v=spline(k[:,0],np.column_stack((k[:,1:4],yaw,tilt,np.log(distance),np.log(k[:,7]))),at)
    yaw,tilt,dist,lens=v[:,3:].T
    forward=np.column_stack((np.cos(yaw)*np.cos(tilt),np.sin(yaw)*np.cos(tilt),np.sin(tilt)))
    return np.column_stack((v[:,:3],v[:,:3]+forward*np.exp(dist[:,None]),np.exp(lens)))
# Keep the approved route outside the catch intact, including the velocities at both joins.
PAD = np.array([-18.,-26.,12.8])
KNUCKLE = np.array([-22.7,-24.9,12.3])
CATCH_CAMERA = np.array([-17.58,-27.2,12.43, -24.35,-19.8,15.18,24.])

def ease(at, a, b):
    u=np.clip((at-a)/(b-a),0.,1.)
    return u**3*(10+u*(-15+6*u))

def catch_move(at, base):
    result=base.copy()
    for cols,start,end in [(slice(0,3),20.74,26.26),(slice(3,6),20.74,26.12)]:
        w=ease(at,start,22.8)*(1-ease(at,24.2,end))
        result[:,cols]+=w[:,None]*(CATCH_CAMERA[cols]-base[:,cols])
    # Look down a fraction during the climb to keep the rising pad below the fall.
    result[:,5]-=.85*ease(at,21.,21.66)*(1-ease(at,21.66,22.75))
    # Widen for the break. Reach 24 mm with the dolly and hold it through the first pullback.
    arrival=ease(at,20.65,21.36)
    prime=19.6+(CATCH_CAMERA[6]-19.6)*ease(at,21.45,22.8)
    result[:,6]+=arrival*(1-ease(at,25.8,26.38))*(prime-result[:,6])
    return result

# World-space guides for the low wide and the placement. Give the local natural
# splines neighbours from the accepted route on both sides for a smooth join.
WIDE = """
4.2   -3.56  -12.202  12.21  -11.86   .02     9.26    37.4
4.5   -3.2   -15.995  13.18  -11.22   .00     9.57    32
5.0   -2.74  -22.664  13.89  -10.50   0       10.14   26.5
5.6   -2.28  -30.768  14.03  -9.22    0       11.10   20.5
6.3   -1.75  -40.2    13.86  -7.40    0       12.03   16.9
7.0   -1.10  -49.316  13.65  -5.95    0       12.55   16.3
7.4   -.45   -53.384  13.56  -5.35    0       12.58   18.1
7.8   .45    -55.085  13.51  -4.88    0       12.52   19.15
8.0   1      -54.80   13.5   -4.50    0       12.5    19.0
8.4   2.16   -52.055  13.5   -4.1     0       12.33   17.6
8.8   3.40   -47.302  13.57  -3.7     0       11.94   15.8
9.25  4.87   -41.417  13.73  -2.1     0       11.20   16.5
9.8   6.72   -34.212  14.02  3.5      -.15    10.02   20
10.35 8.42   -26.972  14.4   9.8      -.8     9.32    24.5
10.85 9.38   -20.287  14.17  12.17    -1.3    8.92    29.1
11.15 9.53   -16.352  13.46  12.72    -1.49   8.75    31.45
11.35 9.52   -13.963  12.79  12.97    -1.64   8.64    32.96
"""
CLICK = np.array([-1.25,-2.75,9.12,-1.98,-.75,9.12,37.])
PLACE = """
45.25 -1.696 -2.51 9.55   -2.39  -.59 9.115   50
45.65 -1.53  -2.55 9.35   -2.235 -.66 9.105   44
46.05 -1.35  -2.68 9.18   -2.072 -.722 9.114  39
46.4  -1.26  -2.743 9.125 -1.989 -.747 9.119  37.17
46.6  -1.25  -2.75 9.12   -1.98  -.75 9.12    37
46.8  -1.25  -2.75 9.12   -1.98  -.75 9.12    37
47    -1.25  -2.75 9.12   -1.98  -.75 9.12    37
47.3  -1.25  -2.75 9.12   -1.98  -.75 9.12    37
47.5  -1.25  -2.75 9.12   -1.98  -.75 9.12    37
47.6  -1.25  -2.75 9.12   -1.98  -.75 9.12    37
"""
# Continue the orbit by opening out from the pin. Interpolate horizontal
# bearing and radius here so the change of heading stays even as we recede.
EXIT = """
47.85   115.7  2.24 9.20   -2.04 -.74 9.075  37.4
48.15   127.0  2.70 9.38   -2.15 -.72 9.03   38.2
48.6    145.7  4.02 9.78   -2.32 -.70 9.01   39
49.0    162.45  5.63 10.22  -2.40 -.63 9.00   37.6
49.5    183.28  7.62 10.64  -2.60 -.50 8.85   34.1
49.95   201.2  9.08 10.91  -2.47 -.57 8.78   33.8
50.2    209.85  9.59 11.04  -2.13 -.62 8.87   35.45
"""
def click_move(at,base):
    assert np.all(np.diff(from_text(PLACE)[:,0])>0)
    local_path(at,base,45.,50.4,PLACE)
    base[(at>=46.6)&(at<=47.6)]=CLICK
    active=(at>47.6)&(at<50.4)
    start=from_text(PLACE)[-3:]
    end=np.arange(504,508)/10
    anchors=np.vstack((start,np.column_stack((end,base_path(end)))))
    dx,dy=(anchors[:,4:6]-anchors[:,1:3]).T
    anchors[:,1]=np.rad2deg(np.arctan2(dy,dx))%360
    anchors[:,2]=np.hypot(dx,dy)
    keys=np.vstack((anchors[:3],from_text(EXIT),anchors[3:]))
    assert np.all(np.diff(keys[:,0])>0)
    f=spline(keys[:,0],keys[:,1:],at[active])
    a=np.radians(f[:,0])
    f[:,:2]=f[:,3:5]-np.column_stack((np.cos(a),np.sin(a)))*f[:,1:2]
    base[active]=f
def local_path(at, base, start, stop, text):
    t=np.r_[np.arange(-3,1)*.1+start,np.arange(4)*.1+stop]
    samples=np.column_stack((t,catch_move(t,base_path(t))))
    keys=np.vstack((samples[:4],from_text(text),samples[4:]))
    active=(at>start)&(at<stop)
    base[active]=spline(keys[:,0],keys[:,1:],at[active])

def solve_v2d(at):
    base=catch_move(at,base_path(at))
    local_path(at,base,4.,11.5,WIDE)
    click_move(at,base)
    return base

CLIP='../stable/2a/camera_clip.json'

def solve(at):
    times,v=read_track('camera_v2d.json')
    _,approved=read_track(CLIP)
    v[190:255]=approved[190:255]
    v=shift(times,v)
    # A natural cubic feels changes beyond the splice. Null the error at one
    # interior point using the first free key's unit response. With identical
    # previous knots this also matches the incoming tangent to rounding error.
    impulse=np.zeros((len(times),1))
    impulse[255,0]=1.
    join=np.array([25.35])
    v[255]-=(spline(times,v-approved,join)/spline(times,impulse,join))[0]
    return spline(times,v,at)

def shift(t,v):
    # Composition corrections in degrees, independent of focal distance.
    def pulse(a,b,c,d):return ease(t,a,b)-ease(t,c,d)
    def aim(dyaw,dpitch):
        d=v[:,3:6]-v[:,:3]
        yaw=np.arctan2(d[:,1],d[:,0])+np.radians(dyaw)
        theta=np.arcsin(d[:,2]/norm(d))+np.radians(dpitch)
        u=np.column_stack((np.cos(theta)*np.cos(yaw),np.cos(theta)*np.sin(yaw),np.sin(theta)))
        v[:,3:6]=v[:,:3]+norm(d)[:,None]*u
    def profile(s):
        k=from_text(s)
        w=(t>=k[0,0])&(t<=k[-1,0])
        result=np.zeros((len(t),k.shape[1]-1))
        result[w]=spline(k[:,0],k[:,1:],t[w])
        return result
    # Swing out from under the finger before bringing the Ox into the far side
    # of the frame. Follow the new carry from the end of the approved spline.
    k=from_text("""
    25.6 -13.06 -28.19 13.84 23.55
    25.9 -11.96 -29.31 14.18 21.25
    26.2 -11.57 -30.53 14.46 19.95
    26.55 -11.47 -30.84 14.71 19.75
    26.85 -11.24 -29.86 14.92 20.65
    27.3 -10.01 -26.26 15.20 27.7
    27.9 -7.24 -20.37 15.51 50.6
    28.4 -5.38 -16.48 15.64 77.1
    """)
    fields=[0,1,2,6]
    ref=np.column_stack((t,v[:,fields]))
    xp=np.vstack((ref[251:255],k,ref[287:291]))
    w=(t>25.4)&(t<28.7)
    new=spline(xp[:,0],xp[:,1:],t[w])
    v[w,3:6]+=new[:,:3]-v[w,:3]
    v[w,:3]=new[:,:3]
    v[w,6]=new[:,3]
    # Give the falling toe room under the fixed break point.
    v[:,5]-=.123*pulse(13.1,14.5,15.13,16.3)
    # Ease the pans without changing the flight or the cuff contacts.
    pan=profile("""
    25.6 0
    25.8 0
    26.5 -.27
    26.9 .005
    27.3 .25
    28 0
    28.2 0
    """)[:,0]
    pin=pulse(38.65,40.15,40.20,41.)
    aim(pan-11.8*pin,-2.4*pin)
    # A short, axial creep through the latch, exactly on the old key at 47.
    v[:,:3]+=(.027*(t-47)*pulse(45.9,46.55,47.6,48.15))[:,None]*axes(v)[:,2]
    orbit=profile("""
    47.5 0
    47.6 0
    47.85 .58
    48.10 .84
    48.35 .65
    48.8 .17
    49.4 -.43
    49.7 -.56
    50.4 0
    50.6 0
    """)[:,0]
    aim(orbit,0)
    # Shift the viewpoint towards the muzzle to see into the recessed door.
    # tx ty tz yaw pitch lens delta
    a=profile("""
    50.8 0 0 0 0 0 0
    51.1 0 0 0 0 0 0
    51.6 .25 -.25 .05 2.4 -.6 -3
    52.2 1.7 -1.55 .1 5 -1.9 -8
    52.7 3.2 -2 .1 4 -2.7 -6.2
    53.2 4.48 -.9 0 2.8 -3.8 -1
    53.8 5.2 .78 0 0 -7.6 -3
    54.45 4.1 1.55 -.2 -5 -6.8 -6
    54.9 2.55 1.30 -.2 -5.2 -4 -5
    55.6 .8 .65 0 -5.3 -3.6 -2
    56.1 .1 .1 0 -4.5 -2.85 -2.8
    56.7 0 0 0 -.45 -.4 0
    57.1 0 0 0 0 0 0
    57.3 0 0 0 0 0 0
    """)
    v[:,:3]+=a[:,:3]
    v[:,3:6]+=a[:,:3]
    aim(a[:,3],a[:,4])
    v[:,6]+=a[:,5]
    return v.round(6)

def write():
    times=np.arange(601)/10
    sample=solve(times).round(6)
    sample[sample==0]=0.0
    lines=[json.dumps(dict(t=t,pos=p[:3].tolist(),target=p[3:6].tolist(),lens=p[6])) for t,p in zip(times,sample)]
    (HERE/'camera.json').write_text('[\n  '+',\n  '.join(lines)+'\n]\n',encoding='utf-8')
def read_track(name='camera.json'):
    keys=json.loads((HERE/name).read_text(encoding='utf-8'))
    t=np.array([k['t'] for k in keys])
    v=np.array([k['pos']+k['target']+[k['lens']] for k in keys])
    assert np.isfinite(v).all() and (v[:,6]>0).all() and np.allclose(t,np.arange(601)/10)
    return t,v
def axes(frame):
    p=frame[:,:3]
    d=frame[:,3:6]-p
    forward=d/norm(d)[:,None]
    right=np.cross(forward,[0,0,1])
    right/=norm(right)[:,None]
    up=np.cross(right,forward)
    return np.stack((right,up,forward),axis=1)
def project(frame,world):
    q=np.einsum('ijk,ik->ij',axes(frame),np.asarray(world)-frame[:,:3])
    ppm=2560*frame[:,6]/36/q[:,2]
    return np.column_stack((1280+q[:,0]*ppm,720-q[:,1]*ppm,ppm,q[:,2]))
FLIGHT = """
15.00 10.45 -.60 8.85
15.20 10.39 -.67 8.80
15.50 9.98 -.98 8.83
16.00 8.77 -1.90 9.37
16.50 6.35 -3.58 10.05
17.00 3.25 -5.52 11.04
18.00 -4 -9.78 13.39
19.00 -11.1 -14.2 15.87
19.50 -13.4 -16.8 16.31
20.00 -15.07 -19.13 16.03
20.70 -16.64 -22.43 15.05
21.40 -17.43 -24.60 14.04
22.00 -17.82 -25.63 13.31
22.45 -18 -26 12.90
22.65 -18 -26 12.865
23.00 -18 -26 12.86
"""
# Blocking landmarks in metres, valid through the shared frame at 26.7.
# The wool guide moves from the airborne centre to the visible fold under the cuff.
FOLD = PAD+[.04,-.18,-.08]
DRAPE = {'cuff':[-18.,-26.125,12.82], 'heel':[-17.925,-26.215,12.66], 'toe':[-17.85,-26.275,12.52]}

def flight(at):
    k=from_text(FLIGHT)
    wool=spline(k[:,0],k[:,1:],np.minimum(23.,at))
    w=ease(at,22.45,22.85)[:,None]
    return (1-w)*wool+w*FOLD+carry(at)

def carry(at):
    # Ease from rest and continue moving through the 26.7 mark.
    t=np.clip((at-24.2)/2.5,0,1)
    amount=t**3*(6-8*t+3*t*t)
    return amount[:,None]*([-12.,-14.2,12.8]-FOLD)

def finger(at):
    t=np.clip((at-20.75)/1.65,0,1)
    w=t*t*(3-2*t)
    rest=np.array([-18.24,-25.2,8.85])
    return rest+w[:,None]*(PAD-rest)+carry(at)

def head_point(point, at):
    # Nominal hinge, yaw and nod in heron.py. Only used for the held picture.
    a=np.radians(-60.5)
    b=np.radians(24+6.7*ease(at,22.85,24.05))
    x,y,z=np.array(point)-[-29.3,-6,24.72]
    dx=x*np.cos(b)+z*np.sin(b)
    return np.column_stack((-29.3+dx*np.cos(a)-y*np.sin(a),
                            -6+dx*np.sin(a)+y*np.cos(a),24.72-x*np.sin(b)+z*np.cos(b)))

# The first two boxes enclose SPEC v2. The tower is deliberately oversized:
# village_props.TW uses radius 3.36 m and an 8 m top. 8.6 is the palm height.
BOXES = {
    'attic house': ([14,-11,0],[21,-3.6,11.8]),
    'balcony including supports': ([12.6,-3.6,0],[17,-1.4,8.7]),
    'tower masonry': ([-25.36,-25.36,0],[-18.64,-18.64,8]),
    'tower with rim allowance': ([-26,-26,0],[-18,-18,8.6]),
    'house with eaves and chimney': ([13.45,-11.55,0],[21.55,-3.05,13]),
    'balcony with poles and lashings': ([12.35,-3.85,0],[17.25,-1.15,9.2]),
    'exterior stair and handrails': ([12.3,-11.05,0],[14.2,-3.38,8.9])
}
OX_EYE = np.array([19.5,7.,21.5])
SOCK = np.array([-2.4,-.755,8.465])  # front strand at rest, halfway down the 40 cm drop

def clearance(at, track):
    p=track[:,:3]
    def report(name,d):
        j=np.argmin(d)
        print('%-34s %6.3f m at %7.3f s'%(name,d[j],at[j]))
        # 14 m/s for half of one 240 Hz interval is just under 3 cm.
        assert d[j]>1.03,(name,d[j],at[j])
    print('Minimum camera-centre clearances at 240 Hz')
    for name,(lo,hi) in BOXES.items():
        report(name,norm(p-np.clip(p,lo,hi)))
    # Every point outside the horizontal square is allowed to have a 9 m roof.
    # Inside the square use 3D distance to the closest roof edge or wall.
    x,y,z=p.T
    plan=np.maximum(0,np.minimum.reduce([x+14,12-x,8-abs(y)]))
    report('9 m roof envelope outside square',np.hypot(plan,np.maximum(0,z-9)))
    report('height above 9 m outside square',np.where(plan==0,z-9,np.inf))
    # In the wide move the ordinary roof closest to the square on this path
    # is the croft at (-7.6,-16.6). Its chimney pots are south of y=-14.
    # Allow chimneys everywhere south of -12 and handle the tall house separately.
    wide=(at>=4)&(at<=11.5)
    stacks=np.hypot(np.maximum(0,y+12),np.maximum(0,z-10.5))
    report('wide vs 10.5 m chimney strip',np.where(wide,stacks,np.inf))
    for box in ['tower with rim allowance','house with eaves and chimney']:
        lo,hi=BOXES[box]
        report('wide vs '+box,np.where(wide,norm(p-np.clip(p,lo,hi)),np.inf))
    for a,b in [(4,8),(10,13),(17,24),(24,33),(36,40),(49,56)]:
        mask=(at>=a)&(at<=b)&(plan==0)
        if mask.any():
            j=np.argmin(np.where(mask,z,np.inf))
            print('  %2d-%2d s lowest over roofs z=%.3f at %.3f s'%(a,b,z[j],at[j]))

def muzzle_clear(pos,target):
    # Closest distance in YZ to the 1.30 m radius barrel between x=12 and the subject.
    t=np.asarray(target)-pos
    frac=np.clip((12-pos[:,0])/t[:,0],0,1)
    r0=pos[:,1:]-[0,9]
    v=t[:,1:]
    k=np.clip(-(r0*v).sum(1)/(v*v).sum(1),frac,1)
    return norm(r0+v*k[:,None])-1.30

def mirror():
    # Tangent plane at the final glass centre. Normal starts along -X.
    yaw,down=np.radians([12.5,12.1])
    n=-np.array([np.cos(yaw)*np.cos(down),np.sin(yaw)*np.cos(down),np.sin(down)])
    return n,SOCK-2*((SOCK-OX_EYE)@n)*n

CUFF=np.array([-2.4,-.755,8.95])
GRIP=CUFF+[0,-.0045,.054]
PLACE_NOSE=np.array([-2.52,-.80,9.02])

def pad_shell():
    # Approximate the last 20 cm of the tapered nose as half an ellipsoid.
    # Local X follows the final bone. Include roll of 4 degrees from the rig.
    a,b,r=np.radians([30,-25,4])
    x=np.array([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)])
    y=np.array([-np.sin(a),np.cos(a),0])
    z=np.cross(x,y)
    u,v=np.meshgrid(np.linspace(0,np.pi/2,17),np.linspace(0,2*np.pi,33))
    u,v=u.ravel(),v.ravel()
    return (PLACE_NOSE + .20*(np.cos(u)-1)[:,None]*x+
            .17*(np.sin(u)*np.cos(v))[:,None]*(y*np.cos(r)+z*np.sin(r))+
            .145*(np.sin(u)*np.sin(v))[:,None]*(z*np.cos(r)-y*np.sin(r)))

def bounds(q):
    return 'x %.0f..%.0f y %.0f..%.0f'%(*[fn(v) for v in q[:,:2].T for fn in (np.min,np.max)],)

def framing(times,v):
    def shots(tt):
        return spline(times,v,tt)
    def inside(q):
        return ((q[:,0]>0)&(q[:,0]<2560)&(q[:,1]>0)&(q[:,1]<1440)&(q[:,3]>0)).all()
    from itertools import product
    def edge(q):
        return np.minimum.reduce((q[:,0],2560-q[:,0],q[:,1],1440-q[:,1]))
    # Before the approved cloth cache the flight path is still a guide.
    ft=np.arange(15*60,round(19.2*60)+1)/60
    flying=project(shots(ft),flight(ft))
    assert inside(flying) and np.all(edge(flying)>.16*flying[:,2])
    print('15-19.2 flight guide',bounds(flying))
    ft=np.arange(round(22.8*60),round(24.2*60)+1)/60
    still=shots(ft)
    i=np.searchsorted(ft,23.)
    print('23 s camera to pad %.3f m. Landmark projections in pixels, no mesh occlusion test.'%norm(still[i,:3]-PAD))
    for name,pt in [('palm guide',[-24.75,-25.18,12.18]),('knuckle',KNUCKLE),('mid finger',(KNUCKLE+PAD)/2),('pad',PAD)]:
        q=project(still,pt)
        assert inside(q)
        print('%s (%.0f,%.0f)'%(name,*q[i,:2]))
    eye=project(still,head_point([-26,-6,26.2],ft))
    head=np.vstack([project(still,head_point(pt,ft)) for pt in product([-30.8,-27.3],[-7.4,-4.6],[24.8,27.9])])
    assert inside(head) and inside(eye) and np.all(edge(eye)>1.2*eye[:,2])
    print('Held head box x %.0f..%.0f y %.0f..%.0f, eye at 23 (%.0f,%.0f), diameter %.0f px, nod %.0f px'%(
        head[:,0].min(),head[:,0].max(),head[:,1].min(),head[:,1].max(),*eye[i,:2],eye[i,2]*1.6,eye[-1,1]-eye[0,1]))
    n,virtual=mirror()
    for t,pt,size,tag in [(1.5,[2,-.6,8.55],.20,'sock'),(8,[2,-.6,8.55],.20,'sock'),
                          (12.4,[13.18,-2.54,7.8],.17,'foot'),(15,[10.5,-.755,8.93],.085,'pin'),
                          (19,[-26,-6,26],1.6,'Heron glass'),(23,FOLD,.2,'sock'),
                          (26.7,[-15.15,-21.44,13.66],.2,'pad guide'),(28.5,[19.5,6.8,21.5],.9,'Ox lens'),
                          (31,[-5.74,-7.82,11.36],.2,'pad guide'),(35,[19.5,6.1,21.5],.9,'Ox lens'),
                          (38.3,[-3.48,-1.86,9.63],.2,'pad guide'),(41,[-1.8,.3,9.5],.085,'pin'),
                          (47,CUFF+[0,0,.04],.085,'pin'),(51.8,SOCK,.2,'sock'),
                          (51.96,[-18.69,-24.8,5.74],.34,'returned pad guide'),
                          (53,[16.4,-3.6,8.55],1.86,'attic doorway'),
                          (54.6,[15.35,-2.79,7.8],.17,'returning foot'),
                          (58,OX_EYE,.9,'Ox glass'),(58,virtual,.2,'reflected sock')]:
        obs=project(shots(np.array([t])),pt)
        assert inside(obs),(tag,t,obs)
        x,y,ppm,z=obs[0]
        print('%5.2f %-26s (%4.0f,%4.0f) %5.1f px face-on'%(t,tag,x,y,ppm*size))
    # Check both footprints, the kneeling silhouettes, and space for antennae.
    marks=[*product([-43,-16],[-12.5,6],[0,3]),*product([13,40],[-2,19],[0,3]),
           [-20.5,3,10.5],[-30,-9,1.5],[18,14,9],[27,2,2],[-40,-9,1.2],[37,2,1.6],
           [-28,-6,29],[-29,-6,34],[-28,-12,22],[-22,-22,8.6],
           [19.5,7,21.5],[22,7,25],[24,14,18],[12,22,3],[16.4,-3.6,8.55]]
    # Rest elbow from heron.elbow_r() at the default -24 degree swing.
    # Pad the pivot by 1.5 m on all axes. Bound the tower and curled fingers together.
    elbow=np.array([-35.19905,-18.84876,12.86117])
    marks.extend(elbow+np.array(list(product([-1.5,1.5],repeat=3))))
    marks.extend(product([-26,-17.5],[-26.5,-18],[5,10.5]))
    marks.extend([[-12,0,9],[12,0,9],[2,-.755,8.5],[4.4,-34.4,5.6]])
    wide=shots(np.array([8.]))
    q=np.vstack([project(wide,pt) for pt in marks])
    assert inside(q)
    print('Wide landmarks:',bounds(q))
    wide_run=shots(np.arange(7*60,round(8.8*60)+1)/60)
    all_wide=np.vstack([project(wide_run,pt) for pt in marks])
    assert inside(all_wide)
    print('7.0 to 8.8 both footprints, bent elbow, heads, hand and line at 60 fps:',bounds(all_wide))
    for name,pt in [('elbow',elbow),('hand',[-22,-22,8.6]),('Heron eye',[-26,-6,26.2]),('Ox eye',OX_EYE),
                    ('line',[-2.4,-.755,8.66]),('near ridge',[4.4,-34.4,5.6])]:
        print('8.0 %-12s (%4.0f,%4.0f)'%(name,*project(wide,pt)[0,:2]))
    # Frame the exchange from the near side. Fixed guides measure composition
    # at 47.0 and room to approach, independently of the rig's animation.
    place=shots(np.array([47.]))
    np.testing.assert_array_equal(place[0],CLICK)
    width=2560/project(place,CUFF)[0,2]
    assert 2.1<width<2.4
    # Allow 21 cm of toe to +X and 9 cm of heel to -X and 52 mm of thickness.
    sock_box=CUFF+np.array(list(product([-.09,.21],[-.026,.026],[-.40,.005])))
    wool_box=project(np.repeat(place,len(sock_box),axis=0),sock_box)
    assert inside(wool_box)
    print('47.0 width %.4f m at cuff, sock box %s, tightest edge %.0f px'%(width,bounds(wool_box),edge(wool_box).min()))
    cap=pad_shell()
    nose=project(np.repeat(place,len(cap),axis=0),cap)
    gap=wool_box[:,0].min()-nose[:,0].max()
    assert gap>-70  # pad can steady the cuff
    print('47.0 projected lateral gap between pad cap and sock box %.0f px'%gap)
    for name,pt in [('cuff',CUFF),('toe',CUFF+[0,0,-.4]),('nose',PLACE_NOSE),('grip',GRIP),
                    ('pin lip',GRIP-[0,0,.072]),('pin tail',GRIP+[0,0,.013]),
                    ('jaw guide',GRIP+[.06,.04,.06]),('return strand',[-2.4,-.445,8.978])]:
        q=project(place,pt)
        assert inside(q)
        print('47.0 %-14s (%4.0f,%4.0f)'%(name,*q[0,:2]))
    group=shots(np.arange(round(46.6*60),round(47.6*60)+1)/60)
    assert all(inside(project(group,pt)) for pt in [*sock_box,PLACE_NOSE,GRIP,GRIP+[0,0,.013]])
    close=shots(np.arange(round(46.4*60),47*60+1)/60)
    assert inside(project(close,CUFF)) and inside(project(close,CUFF+[0,0,.085]))
    np.testing.assert_allclose(shots(np.array([41.])),base_path(np.array([41.])),atol=1e-6)
    drift=norm(project(group,CUFF)[:,:2]-project(place,CUFF)[0,:2]).max()
    print('Cuff drift through hold %.2f px'%drift)
    assert drift<9
    for t in [31,38.25]:
        for pt in [[-12,0,9.18],[12,0,9.18],[19.5,6.1,21.5]]:
            assert inside(project(shots(np.array([t])),pt))
    print('Both muzzle centres and active eye in frame at 31 and 38.25.')
    # A ray can hit the muzzle even if the camera clears every box.
    for tag,lo,hi,pts in [
        ('attic opening',52.65,54.6,list(product([15.93,16.87],[-3.6],[7.7,9.56]))),
        ('woman on balcony',53.9,55,[[14.25,-2.06,8.5],[14.25,-2.06,9.26]]),
        ('child feet',54.15,54.9,[[15.35,-2.79,7.8],[15.35,-3.01,7.8]])]:
        tt=np.linspace(lo,hi,round((hi-lo)*240)+1)
        f=shots(tt)
        d=min(muzzle_clear(f[:,:3],pt).min() for pt in pts)
        print('%s %.2f-%.2f in view, %.3f m min ray margin past Ox barrel'%(tag,lo,hi,d))
        assert d>0 and all(inside(project(f,pt)) for pt in pts)
    # The extra 20 cm on the current Heron rig still clears the flight centre.
    print('19 s nominal and rig eye positions (px):',
          [project(shots(np.array([19.])),[-26,-6,z])[0,:2].round().tolist() for z in [26,26.2]])
    # Check the specular ray actually reaches the 0.45 m radius glass.
    tt=np.linspace(57.5,60,601)
    f=shots(tt)
    p=f[:,:3]
    ray=virtual-p
    point=p+ray*(((OX_EYE-p)@n)/(ray@n))[:,None]
    radius=norm(point-OX_EYE)
    print('Specular guide 57.5-60: max radius %.3f m of 0.45 m'%radius.max())
    assert radius.max()<.45 and inside(project(f,virtual))
    for y in [-.755,-.445,.445,.755]:
        tt=np.linspace(49,50,2001)
        p=shots(tt)[:,:3]
        i=np.argmin(abs(p[:,1]-y))
        print('Cross y=%+.3f at %.3f s: x %.2f, z %.2f, %.2f m above raised end height'%(y,tt[i],p[i,0],p[i,2],p[i,2]-9.18))
        assert p[i,2]>10.18
def approved_check(times,v):
    """Check the actual interpolation used by the film, including between frames."""
    import sys
    sys.path.insert(0,str(HERE.parent/'src'))
    from curve import Curve
    _,old=read_track('camera_v2d.json')
    _,clip=read_track(CLIP)
    assert np.array_equal(v[190:255],clip[190:255])
    edits=((13.1,16.3),(19,28.7),(38.65,41),(45.9,50.6),(50.8,57.3))
    exact=~np.logical_or.reduce([(times>=a)&(times<=b) for a,b in edits])
    assert np.array_equal(v[exact],old[exact])
    print('Every 19.0-25.4 key matches stable/2a. Unedited keys identical to v2d.')
    tt=np.arange(20*960,25*960+1)/960
    delta=Curve(times,v-clip)
    diff=delta(tt)
    # At both ends of each 100 ms interval the value difference is zero.
    # Hermite tangent terms u(1-u)^2 and -u^2(1-u) have magnitude <=4/27.
    # Thus this bound applies at ALL real times, including between test samples.
    vel=delta(times[200:251],1)
    for cols,name,scale in [(slice(0,3),'camera',1000),(slice(3,6),'target',1000),
                            (slice(6,7),'lens',1)]:
        speed=norm(vel[:,cols])
        bound=(speed[:-1]+speed[1:]).max()*.1*4/27*scale
        peak=norm(diff[:,cols]).max()*scale
        print('20-25 %s error %.7g mm at 960 Hz, continuous bound %.7g mm'%(name,peak,bound))
        assert peak<=bound+1.e-10 and bound<.1
    cam=Curve(times,v)
    f=cam(np.arange(3601)/60)
    movement=norm(np.diff(f[:,:3],axis=0))*1000
    print('Least frame step %.6f mm at %.4f in approved clip. Outside it %.3f mm.'%
          (movement.min(),movement.argmin()/60,np.r_[movement[:1200],movement[1500:]].min()))
    assert movement.min()>0
    for a,b in [(22.8,24.2),(46.6,47.6)]:
        print('%.1f-%.1f creep %.1f mm'%(a,b,movement[round(60*a):round(60*b)].sum()))
    # Check a grid on the recessed leaf plane, y = -3.84. Include the
    # jamb, timber return and lintel as well as the overhanging roof.
    xx,zz=np.meshgrid(np.linspace(15.93,16.82,90),np.linspace(7.72,9.5,179))
    def clear(p):
        x,y,h=p[:3]
        def ray(depth):
            a=(depth+3.84)/(y+3.84)
            return xx+(x-xx)*a,zz+(h-zz)*a
        j,k=ray(-3.55)
        visible=(j>15.93)&(j<16.87)&(k<9.56)
        j,k=ray(-3.71)
        visible&=(j>16.)&(j<16.80)&(k<9.50)
        j,k=ray(-3.32)
        visible&=k<7.85+(j-14)*np.tan(np.radians(47))-.12
        return np.mean(visible)
    print('53.8 sightlines to inset door plane %.1f%% -> %.1f%% (approx. roof + jambs)'%
          (100*clear(old[538]),100*clear(v[538])))
    assert clear(v[538])>.50 and clear(v[538])>clear(old[538])
    # Current NumPy motion data. Use the approved cloth points for the catch.
    import heron_move as hm
    import ox_move as om
    import line_move as line
    with np.load(HERE.parent/'stable/2a/flight.npz') as flight_data:
        tt=flight_data['T']
        p=flight_data['P']
    q=cam(tt)
    margin=2560.
    for shot,points in zip(q[tt<=25.4],p[tt<=25.4]):
        body=(points-shot[:3])@axes(shot[None])[0].T
        uv=body[:,:2]*((2560/36*shot[-1])/body[:,2:3])
        margin=min(margin, np.min([1280,720]-abs(uv)))
        assert body[:,2].min()>0
    print('19.2-25.4 baked sock, closest vertex to edge %.1f px'%margin)
    assert margin>0
    def track(a,b,tag,xyz):
        tt=np.arange(round(a*60),round(b*60)+1)/60
        pts=np.array([xyz(t) for t in tt])
        q=project(cam(tt),pts)
        print('%.3f-%.3f %-24s %s'%(tt[0],tt[-1],tag,bounds(q)))
        assert np.all(q[:,3]>0) and np.all((q[:,:2]>0)&(q[:,:2]<[2560,1440]))
    def break_point(t):
        x=2.05+line.travel(t)
        return np.array([x,*line.strand(x,-.6,t)])
    track(14,15.2,'break point + pin height',lambda t:break_point(t)+[0,0,.085])
    track(14,15.2,'40 cm sock drop guide',lambda t:break_point(t)-[0,0,.4])
    tip=lambda t:hm.tip(t)[:3,3]
    track(20.65,26.7,'pad',tip)
    track(26.45,28.75,'Ox eye guide',lambda t:OX_EYE)
    track(30.85,31.3,'answering pad',tip)
    track(38.3,39.6,'waiting pad',tip)
    track(39,47.5,'spare bite point',lambda t:om.grip(t)[:3,3])
    track(39.52,40.9,'spare tail',lambda t:(om.grip(t)@[0,0,.085,1])[:3])
    track(51.37,51.96,'returned pad',tip)
    for t in (26.7,31.,38.3,39.52,39.9,40.3,47.):
        targets=[tip(t),OX_EYE if t<=38.3 else om.grip(t)[:3,3]]
        print('%.2f pad and %s:'%(t,'eye guide' if t<=38.3 else 'pin'),
              [project(cam(np.array([t])),p)[0,:2].round().tolist() for p in targets])

def check(detail=False):
    times,v=read_track()
    hz=240
    at=np.arange(hz*60+1)/hz
    track=spline(times,v,at)
    basis=axes(track)
    speed=norm(np.diff(track[:,:3],axis=0))*hz
    d=basis[:,2]
    turn=np.rad2deg(2*np.arcsin(norm(np.diff(d,axis=0))/2))*hz
    rotation=np.rad2deg(2*np.arcsin(np.sqrt(np.sum(np.diff(basis,axis=0)**2,axis=(1,2))/8)))*hz
    print('camera.json | natural cubic, 240 Hz | %.2f m traveled' % (speed.sum()/hz))
    for a,label in [(speed,'m/s'),(turn,'deg/s aim'),(rotation,'deg/s full orientation including fixed-up roll')]:
        print('peak %6.3f %s at %.4f s'%(a.max(),label,(a.argmax()+.5)/hz))
        if detail: print('local peaks:',[(round((i+.5)/hz,2),round(float(a[i]),2)) for i in range(1,len(a)-1) if a[i]>a[i-1] and a[i]>a[i+1] and a[i]>(9 if a is speed else 22)])
    for start,end in zip([0,4,10,17,24,33,40,49,56],[4,10,17,24,33,40,49,56,60]):
        ran=slice(start*hz,end*hz)
        print('%2d-%2d: %5.2f m, %5.2f m/s avg, %5.2f m/s max, %5.2f deg/s max'%(start,end,speed[ran].sum()/hz,speed[ran].mean(),speed[ran].max(),rotation[ran].max()))
    for a,b in [(4,11.5),(20,22.8),(22.8,24.2),(24.2,26.7),(45,46.6),(46.6,47.6),(47.6,50.4)]:
        s=slice(round(a*hz),round(b*hz))
        print('move %4.1f-%4.1f: %.3f m/s max, %.3f deg/s max'%(a,b,speed[s].max(),rotation[s].max()))
    assert speed.max()<14 and rotation.max()<42
    approved_check(times,v)
    clearance(at, track)
    framing(times,v)
if __name__=='__main__':
    import sys
    if '--check' not in sys.argv: write()
    check('--detail' in sys.argv)
