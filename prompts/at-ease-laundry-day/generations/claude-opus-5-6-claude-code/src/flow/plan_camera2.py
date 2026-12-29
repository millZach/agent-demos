"""Build the camera for Laundry Day, step 3B. Python 3 + NumPy only.

The motion data keep their original clock. Assemble the master camera by
taking the first 142 keys, all 39 insert keys, then camera2 from key 143.
Run python -B plan_camera2.py to write and test or add --check to read only.
"""
from pathlib import Path
import json
import sys
import numpy as np
from itertools import product
from plan_camera import read_track, project, axes, norm, bounds

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'src'))
from curve import Curve

# Film T = t for t < 14.20, T = 14.2 + u while the sock waits, then t + 3.80.
# Author the splice using u, including the continuation through t = 15.4.
DUSK = """
0.25 10.823 -4.021 8.567 10.715 -.548 8.721 61.3
0.60 10.944 -3.950 8.602 10.749 -.504 8.697 59.8
1.12 11.132 -3.963 8.631 10.762 -.545 8.664 54.8
1.70 11.293 -3.978 8.650 10.767 -.582 8.648 52.4
2.30 11.352 -3.957 8.686 10.752 -.619 8.650 52.6
2.96 11.300 -3.927 8.714 10.710 -.627 8.677 55.0
3.45 11.212 -3.866 8.722 10.662 -.616 8.719 58.8
3.80 11.109 -3.795 8.716 10.622 -.603 8.758 61.8
4.15 10.962 -3.705 8.695 10.574 -.561 8.795 65
4.49 10.800 -3.613 8.708 10.483 -.566 8.811 68.9
4.75 10.665 -3.53  8.776 10.280 -.674 8.736 69.9
4.9  10.590 -3.51  8.822 10.192 -.767 8.694 69.2
"""
# The first pin leads the pull back. Move along +X and look across the taut
# strand as the pad tips over it. The tool then leads us down to the cuff.
PLACE = """
42.70 -1.973 -1.556 9.807 -2.160 .008 9.500 43.2
43.00 -1.874 -1.965 9.863 -2.424 -.251 9.416 35.5
43.35 -1.616 -2.313 9.966 -2.550 -.494 9.265 34.4
43.75 -1.303 -2.465 10.116 -2.537 -.659 9.123 36.8
44.20 -1.026 -2.376 10.223 -2.477 -.697 9.100 37.6
44.75 -.797 -2.101 10.193 -2.415 -.702 9.134 37.1
45.16 -.748 -1.953 9.992 -2.387 -.711 9.146 35.6
45.55 -.807 -2.04 9.739 -2.346 -.746 9.151 34.5
45.98 -.959 -2.312 9.438 -2.232 -.765 9.143 34.6
46.37 -1.113 -2.570 9.225 -2.063 -.755 9.128 36.25
46.69 -1.222 -2.739 9.137 -1.990 -.751 9.121 37.05
46.86 -1.245 -2.751 9.122 -1.981 -.750 9.120 37.005
"""

def points(table):
    return np.array([[float(v) for v in row.split()] for row in table.strip().splitlines()])

def assemble():
    t,v=read_track()
    grid=np.arange(639)/10
    camera=np.insert(v,142,np.zeros((38,7)),axis=0)
    def fit(start,end,table):
        ref=np.c_[grid,camera]
        knots=np.vstack((ref[start-4:start+1],table,ref[end:end+5]))
        camera[start+1:end]=Curve(knots[:,0],knots[:,1:])(grid[start+1:end])
    dusk=points(DUSK)
    dusk[:,0]+=14.20
    camera[142]=v[142]
    fit(142,192,dusk)
    fit(463,508,points(PLACE)+np.array([3.8]+[0]*7))
    # A global natural spline is influenced by adjoining keys. Match the 
    # incoming and outgoing derivatives by adjusting the first free key.
    fixed=[142,192,463,508]
    near=[143,191,464,507]
    original=Curve(t,v)(t[[142,154,425,470]],1)
    influence=np.zeros((len(grid),len(near)))
    influence[near,np.arange(len(near))]=1.
    m=Curve(grid,influence)(grid[fixed],1)
    camera[near]+=np.linalg.solve(m,original-Curve(grid,camera)(grid[fixed],1))
    return grid,camera.round(9)

def diagnostics(grid,cam,detail=False):
    t,ref=read_track()
    film=Curve(grid,cam)
    orig=Curve(t,ref)
    n=240
    a=np.arange(638*n//10+1)/n
    samples=film(a)
    basis=axes(samples)
    speed=norm(film(a,1)[:,:3])
    rotation=np.degrees(2*np.arcsin(np.linalg.norm(np.diff(basis,axis=0),axis=(1,2))/np.sqrt(8)))*n
    for lo,hi in [(0,63.8),(14.2,18),(18,19.2),(46.3,50.8)]:
        for x,d in [(speed,'m/s'),(rotation,'deg/s')]:
            i=round(lo*n)
            s=x[i:round(hi*n)]
            print('T %.2f..%.2f min %.3f peak %.3f %s at %.4f'%(lo,hi,s.min(),s.max(),d,(i+s.argmax())/n))
    print('T splice velocity errors',np.max(abs(film(np.array([14.2,19.2,46.3,50.8]),1)-orig(np.array([14.2,15.4,42.5,47]),1)),axis=0))
    if detail:
        for k in np.r_[np.arange(14.2,18.1,.25),np.arange(18.2,19.22,.2),np.arange(46.3,50.81,.2)]:
            pts=([[10.5,-.795,8.94],[10.5,-.795,8.55],[10.83,34.51,5.55],[12,0,9]] if k<19.3 else
                 [[-2.41,-.755,8.94],[-2.41,-.755,9.53],[-2.41,-.69,8.56],[-2.95,-1.02,9.5]])
            shot=film(k)
            print('%5.2f %5.2f'%(k-14.2 if k<19.3 else k-3.8,rotation[round(k*n)]), *['%4d %4d'%tuple(project(shot[None],p)[0,:2]) for p in pts])

    assert speed.max()<14 and rotation.max()<42
    # Measure reuse against the prior spline, including subframes.
    prev=np.arange(142*96+1)/960
    old=orig(prev)
    new=film(prev)
    err=1000*norm(old[:,:3]-new[:,:3]).max()
    angle=np.degrees(2*np.arcsin(np.linalg.norm(axes(old)-axes(new),axis=(1,2))/np.sqrt(8))).max()
    print('0-14.2 at 960 Hz: %.9f mm, %.9f degrees, %.9f mm lens'%(err,angle,np.max(abs(old[:,6]-new[:,6]))))
    assert err<.1 and angle<.001 and np.max(abs(old[:,6]-new[:,6]))<.001
    m=np.arange(3601)/60
    other=(m<14.2)|((m>=15.4)&(m<=42.5))|(m>=47.)
    old=orig(m[other])
    new=film((m+3.8*(m>=14.2))[other])
    assert np.max(abs(new-old))<1.e-7
    np.testing.assert_array_equal(film(50.8),ref[470])
    frames=film(np.arange(3828)/60)
    assert np.min(norm(np.diff(frames[:,:3],axis=0)))>0
    assert len(np.unique(frames,axis=0))==len(frames)
    print('3828 distinct frames, approved key at T=50.8 exact.')
    def test(views,points,title,margin=0.):
        q=np.vstack([project(views,pt) for pt in points])
        edge=np.min(np.minimum(q[:,:2],[2560,1440]-q[:,:2]))
        print(title,bounds(q),'min edge %.1f px'%edge)
        assert q[:,3].min()>0 and edge>margin
    # Door of the tall house faces -Y. Its front elevation sits at local
    # y=-2.70, with a six degree turn about Z and floor at world z=.10.
    yaw=np.radians(6)
    def window(x,z):
        return [10.6+x*np.cos(yaw)+2.7*np.sin(yaw),37.2+x*np.sin(yaw)-2.7*np.cos(yaw),z+.1]
    q=film(14.2+np.arange(54,157)/60)
    windows=[window(-.05,5.475),window(-1.30,3.58),window(1.1,3.58)]
    test(q,windows,'u .9-2.6 upper and middle windows',40)
    print('Top window width %.1f px or greater at 2560'%(project(q,windows[0])[:,2].min()*.70))
    q=film(14.2+np.arange(229)/60)
    test(q,list(product([10.16,10.8],[-.97,-.65],[8.52,9.09])),'insert swing allowance',50)
    print('Camera to tower-side house X distance %.2f m'%(14-q[:,0].max()))
    # The pad and pin remain independently animated. Check the nominal fold
    # on each side, narrow bite, and waiting pin against the real crop.
    q=film(3.8+np.arange(44*60,47*60+1)/60)
    test(q,list(product([-2.50,-2.29],[-.82,-.68],[8.555,8.965])),'t 44-47 drape',10)
    q=film(3.8+np.arange(44*60,46*60+1)/60)
    test(q,[[-2.36,-.697,9.532],[-2.36,-.697,9.617]],'t 44-46 waiting peg',80)
    q=film(3.8+np.arange(45*60,46*60+1)/60)
    split=project(q,[-2.41,-.80,8.87])[:,0]-project(q,[-2.41,-.70,8.87])[:,0]
    print('Screen separation of folds 10 cm apart at t 45-46: %.0f to %.0f px'%(abs(split).min(),abs(split).max()))

def save(grid,film):
    def dump(name,clock,values):
        def row(i,v):
            return {clock:i/10,'pos':v[:3].tolist(),'target':v[3:6].tolist(),'lens':float(v[6])}
        lines=[json.dumps(row(i,v)) for i,v in enumerate(values)]
        (ROOT/name).write_text('[\n  '+',\n  '.join(lines)+'\n]\n',encoding='utf8')
    dump('insert.json','u',film[142:181])
    dump('camera2.json','t',np.vstack((film[:143],film[181:])))

def master():
    def load(name):
        return json.loads((ROOT/name).read_text(encoding='utf8'))
    c=load('camera2.json')
    ins=load('insert.json')
    assert [a['u'] for a in ins]==[i/10 for i in range(39)]
    assert [a['t'] for a in c]==[i/10 for i in range(601)]
    assert all(a==b for a,b in zip(c,load('camera.json')) if not (14.2<a['t']<15.4 or 42.5<a['t']<47))
    seq=[(a['t'],a) for a in c if a['t']<14.2]+[(14.2+a['u'],a) for a in ins]+[(a['t']+3.8,a) for a in c if a['t']>14.2]
    return np.array([t for t,_ in seq]),np.array([a['pos']+a['target']+[a['lens']] for _,a in seq])

if __name__=='__main__':
    grid,film=assemble()
    if '--check' not in sys.argv:
        save(grid,film)
    tt,actual=master()
    np.testing.assert_array_equal(film,actual)
    diagnostics(tt,actual,'--detail' in sys.argv)
